#!/usr/bin/env python3
"""PHA-030: bounded CSW metadata and in-memory WCS tile diagnostics."""
from __future__ import annotations
import hashlib, json, math, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = "https://data.malariaatlas.org/geoserver/Accessibility/ows"
CSW_BASE = "https://data.malariaatlas.org/geoserver/ows"
MAX_METADATA_BYTES = 10 * 1024 * 1024
MAX_TILE_BYTES = 5 * 1024 * 1024
TIMEOUT = 90
MAX_ATTEMPTS = 2
OUT = Path("candidate")
BBOX = {"west": -76.0, "east": -75.0, "south": -13.0, "north": -12.0}
CANDIDATES = [
    {"mode":"walking_only","csw_id":"Explorer:2020_walking_only_travel_time_to_healthcare","coverage_id":"Accessibility__202001_Global_Walking_Only_Travel_Time_To_Healthcare"},
    {"mode":"motorized","csw_id":"Explorer:2020_motorized_travel_time_to_healthcare","coverage_id":"Accessibility__202001_Global_Motorized_Travel_Time_to_Healthcare"},
]

def local_name(tag):
    return tag.rsplit("}",1)[-1].split(":")[-1]

def node_text(node):
    return " ".join(" ".join(node.itertext()).split()) if node is not None else ""

def is_exception(payload):
    try: root=ET.fromstring(payload)
    except ET.ParseError: return None
    for node in root.iter():
        if local_name(node.tag).casefold() in {"exceptionreport","exception","serviceexception","serviceexceptionreport"}:
            return node_text(node)[:2000] or "OGC exception document"
    return None

def make_url(params, base=BASE):
    return base + "?" + urllib.parse.urlencode(params)

def bounded_get(params, cap, base=BASE):
    url=make_url(params,base); last_error=None
    for attempt in range(1,MAX_ATTEMPTS+1):
        req=urllib.request.Request(url,headers={"User-Agent":"PeruHealthMap-PHA-030/1.0"})
        try:
            with urllib.request.urlopen(req,timeout=TIMEOUT) as response:
                body=response.read(cap+1); status=response.status; content_type=response.headers.get("Content-Type","")
            if len(body)>cap: raise ValueError(f"response exceeded {cap} byte cap")
            if not 200<=status<300: raise ValueError(f"HTTP {status}")
            reason=is_exception(body)
            if reason: raise ValueError(f"OGC exception: {reason}")
            return {"url":url,"attempts":attempt,"http_status":status,"content_type":content_type,"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),"body":body,"error":None}
        except (urllib.error.URLError,TimeoutError,ValueError) as exc:
            last_error=str(exc)
            if attempt<MAX_ATTEMPTS: time.sleep(attempt)
    return {"url":url,"attempts":MAX_ATTEMPTS,"http_status":None,"content_type":"","bytes":0,"sha256":"","body":b"","error":last_error}

def summarize_csw(root, csw_id, coverage_id):
    joined=" ".join(node_text(n) for n in root.iter())
    wanted={"title","abstract","date","datestamp","identifier","code","otherconstraints","useconstraints","accessconstraints","statement","units","uom","license","licence","citation","language","version","edition"}
    fields={}
    refs=[]
    for node in root.iter():
        name=local_name(node.tag); value=node_text(node); attrs={local_name(k):v for k,v in node.attrib.items()}
        if name.casefold() in wanted and value:
            fields.setdefault(name,[])
            if value not in fields[name]: fields[name].append(value[:2500])
        if any(k.casefold() in {"href","url"} for k in attrs) or name.casefold() in {"linkage","onlineresource","url","anchor"}:
            refs.append({"element":name,"attributes":attrs,"text":value[:1000]})
    return {"root_local_name":local_name(root.tag),"root_namespace":root.tag[1:].split("}",1)[0] if root.tag.startswith("{") else "",
      "requested_resource_id":csw_id,"record_present":any(local_name(n.tag).casefold() in {"md_metadata","record","dataset","briefrecord"} for n in root.iter()),"exact_wcs_coverage_id_literal_present":coverage_id in joined,
      "text_fields":fields,"metadata_references":refs[:200],"record_text_excerpt":joined[:10000]}

def quantile(values,fraction):
    if not values: return None
    ordered=sorted(values); pos=(len(ordered)-1)*fraction; lo=math.floor(pos); hi=math.ceil(pos)
    return round(ordered[lo] if lo==hi else ordered[lo]*(hi-pos)+ordered[hi]*(pos-lo),6)

def inspect_geotiff(payload,mode):
    if not (payload.startswith(b"II*\x00") or payload.startswith(b"MM\x00*") or payload.startswith(b"II+\x00") or payload.startswith(b"MM\x00+")):
        raise ValueError("response does not have a TIFF/BigTIFF signature")
    import numpy as np
    import rasterio
    from rasterio.io import MemoryFile
    with MemoryFile(payload) as mem:
      with mem.open() as ds:
        array=ds.read(1,masked=True); data=np.asarray(array.data,dtype="float64")
        mask_valid=~np.ma.getmaskarray(array); finite=np.isfinite(data); valid=mask_valid & finite
        values=data[valid].tolist(); nonnegative=[v for v in values if v>=0]
        tr=ds.transform; bounds=ds.bounds; step=1/120
        bboxerr=max(abs(float(bounds.left)-BBOX["west"]),abs(float(bounds.right)-BBOX["east"]),abs(float(bounds.bottom)-BBOX["south"]),abs(float(bounds.top)-BBOX["north"]))
        transform_matches=abs(abs(float(tr.a))-step)<=1e-9 and abs(abs(float(tr.e))-step)<=1e-9 and abs(float(tr.b))<=1e-12 and abs(float(tr.d))<=1e-12
        mask=np.ma.getmaskarray(array); samples=[]
        for row,col in [(0,0),(0,ds.width-1),(ds.height//2,ds.width//2),(ds.height-1,0),(ds.height-1,ds.width-1)]:
          x,y=rasterio.transform.xy(tr,row,col,offset="center"); bad=bool(mask[row,col]) or not bool(finite[row,col])
          samples.append({"row":row,"column":col,"center_lon":round(float(x),8),"center_lat":round(float(y),8),"masked_or_nonfinite":bad,"value":None if bad else round(float(data[row,col]),6)})
        return {"sha256":hashlib.sha256(payload).hexdigest(),"bytes":len(payload),"mode":mode,
          "crs":str(ds.crs) if ds.crs else None,"epsg":ds.crs.to_epsg() if ds.crs else None,
          "bounds":{"left":round(float(bounds.left),8),"bottom":round(float(bounds.bottom),8),"right":round(float(bounds.right),8),"top":round(float(bounds.top),8)},
          "requested_bbox":BBOX,"maximum_bbox_edge_difference_degrees":round(bboxerr,10),"within_half_cell_bbox_tolerance":bboxerr<=step/2+1e-8,
          "width":ds.width,"height":ds.height,"band_count":ds.count,"dtype":ds.dtypes[0],"nodata_declared_by_tiff":ds.nodata,
          "transform":[round(float(v),12) for v in tr[:6]],"pixel_step_x":float(tr.a),"pixel_step_y":float(tr.e),"transform_matches_1_over_120_degree_grid":transform_matches,
          "total_cells":int(data.size),"masked_cells":int((~mask_valid).sum()),"nonfinite_unmasked_cells":int((mask_valid&~finite).sum()),
          "finite_unmasked_cells":len(values),"negative_finite_unmasked_cells":len(values)-len(nonnegative),"nonnegative_finite_unmasked_cells":len(nonnegative),
          "value_quantiles":{"min":round(min(values),6) if values else None,"p05":quantile(values,.05),"p25":quantile(values,.25),"median":quantile(values,.5),"p75":quantile(values,.75),"p95":quantile(values,.95),"max":round(max(values),6) if values else None},
          "diagnostic_cell_samples":samples,"interpretation":"raw raster values only; not asserted to be minutes"}

def main():
    OUT.mkdir(parents=True,exist_ok=True); reports=[]
    for item in CANDIDATES:
      mode=item["mode"]
      csw=bounded_get([("service","CSW"),("version","2.0.1"),("request","GetRecordById"),("id",item["csw_id"]),("elementSetName","full")],MAX_METADATA_BYTES,CSW_BASE)
      cr={k:csw[k] for k in ("url","attempts","http_status","content_type","bytes","sha256","error")}
      if csw["body"]:
        path=OUT/f"pha030_csw_{mode}.xml"; path.write_bytes(csw["body"]); cr["raw_xml_artifact"]=str(path)
        try: cr["metadata"]=summarize_csw(ET.fromstring(csw["body"]),item["csw_id"],item["coverage_id"])
        except ET.ParseError as exc: cr["parse_error"]=str(exc)
      tile=bounded_get([("service","WCS"),("version","2.0.1"),("request","GetCoverage"),("coverageId",item["coverage_id"]),("format","image/tiff;application=geotiff"),("subset","Lat(-13,-12)"),("subset","Long(-76,-75)")],MAX_TILE_BYTES)
      tr={k:tile[k] for k in ("url","attempts","http_status","content_type","bytes","sha256","error")}; tr["raster_retained"]=False
      if tile["body"]:
        try: tr["diagnostic"]=inspect_geotiff(tile["body"],mode)
        except Exception as exc: tr["validation_error"]=f"{type(exc).__name__}: {exc}"
      reports.append({"mode":mode,"csw_resource_id":item["csw_id"],"wcs_coverage_id":item["coverage_id"],"csw":cr,"tile":tr})
    grids=[x.get("tile",{}).get("diagnostic") for x in reports]
    comparison={"comparison":"not possible; at least one tile failed validation"}
    if all(grids):
      a,b=grids
      comparison={"same_grid_dimensions_transform_bounds":a["width"]==b["width"] and a["height"]==b["height"] and a["transform"]==b["transform"] and a["bounds"]==b["bounds"],"same_number_of_cells":a["total_cells"]==b["total_cells"],"masks_or_values_not_compared_for_inference":True}
    report={"contract":"PHA-030","status":"diagnostic-complete-layer-blocked-until-identity-units-and-terms-are-verified","probe_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"service":BASE,"protocols":{"metadata":"CSW 2.0.1","raster":"WCS 2.0.1"},"limits":{"max_attempts_per_request":MAX_ATTEMPTS,"timeout_seconds":TIMEOUT,"metadata_cap_bytes":MAX_METADATA_BYTES,"tile_cap_bytes":MAX_TILE_BYTES,"tile_bbox":BBOX},"modes":reports,"grid_comparison":comparison,"activation":"blocked; no unit, identity or reuse-right conclusion is derived from raster magnitudes","raster_policy":"TIFF bytes held only in memory; no raster was written or attached."}
    path=OUT/"pha030_accessibility_diagnostic.json"; path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=False)); return 0

if __name__=="__main__": raise SystemExit(main())
