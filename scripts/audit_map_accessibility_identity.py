#!/usr/bin/env python3
"""PHA-031: bounded discovery and pixel comparison of MAP Explorer/Accessibility rasters."""
from __future__ import annotations
import hashlib,json,time,urllib.error,urllib.parse,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path
BASE="https://data.malariaatlas.org/geoserver/ows"
ACCESS_BASE="https://data.malariaatlas.org/geoserver/Accessibility/ows"
CAP=10*1024*1024; TILE_CAP=5*1024*1024; TIMEOUT=90; ATTEMPTS=2
OUT=Path("candidate")
MODES=[
 {"mode":"walking_only","csw_id":"Explorer:2020_walking_only_travel_time_to_healthcare","access_id":"Accessibility__202001_Global_Walking_Only_Travel_Time_To_Healthcare","terms":["walking","travel","healthcare"]},
 {"mode":"motorized","csw_id":"Explorer:2020_motorized_travel_time_to_healthcare","access_id":"Accessibility__202001_Global_Motorized_Travel_Time_to_Healthcare","terms":["motorized","travel","healthcare"]},
]
WINDOWS=[
 {"name":"Lima-area","lat_min":-13.0,"lat_max":-12.0,"lon_min":-76.0,"lon_max":-75.0},
 {"name":"Amazon-region","lat_min":-4.0,"lat_max":-3.0,"lon_min":-74.0,"lon_max":-73.0},
]

def lname(tag): return tag.rsplit("}",1)[-1].split(":")[-1]
def txt(node): return " ".join(" ".join(node.itertext()).split()) if node is not None else ""
def exception(payload):
 try: root=ET.fromstring(payload)
 except ET.ParseError: return None
 for n in root.iter():
  if lname(n.tag).casefold() in {"exceptionreport","exception","serviceexception","serviceexceptionreport"}: return txt(n)[:2000]
 return None
def url_for(base,params): return base+"?"+urllib.parse.urlencode(params)
def get(base,params,cap):
 url=url_for(base,params); last=None
 for attempt in range(1,ATTEMPTS+1):
  try:
   req=urllib.request.Request(url,headers={"User-Agent":"PeruHealthMap-PHA-031/1.0"})
   with urllib.request.urlopen(req,timeout=TIMEOUT) as r: body=r.read(cap+1); status=r.status; ctype=r.headers.get("Content-Type","")
   if len(body)>cap: raise ValueError("response exceeds byte cap")
   if not 200<=status<300: raise ValueError(f"HTTP {status}")
   err=exception(body)
   if err: raise ValueError("OGC exception "+err)
   return {"url":url,"attempts":attempt,"http_status":status,"content_type":ctype,"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),"body":body,"error":None}
  except (urllib.error.URLError,TimeoutError,ValueError) as e:
   last=str(e)
   if attempt<ATTEMPTS: time.sleep(attempt)
 return {"url":url,"attempts":ATTEMPTS,"http_status":None,"content_type":"","bytes":0,"sha256":"","body":b"","error":last}
def inventory(xml):
 root=ET.fromstring(xml); out=[]
 for n in root.iter():
  if lname(n.tag) not in {"CoverageSummary","CoverageOfferingBrief","CoverageOffering"}: continue
  rec={}
  for c in n.iter():
   key=lname(c.tag).casefold(); val=txt(c)
   if key in {"coverageid","identifier","name"} and val: rec.setdefault("id",val)
   elif key in {"title","label"} and val: rec.setdefault("title",val)
   elif key in {"abstract","description"} and val: rec.setdefault("abstract",val[:4000])
  if rec.get("id"): out.append(rec)
 dedup={x["id"]:x for x in out}
 return root,list(dedup.values())
def rank_exact(records,mode):
 tokens=next(x["terms"] for x in MODES if x["mode"]==mode)
 hits=[]
 for rec in records:
  s=(rec.get("id","")+" "+rec.get("title","")+" "+rec.get("abstract","")).casefold()
  if all(token in s for token in tokens): hits.append(rec)
 return hits
def describe(base,cov_id):
 r=get(base,[("service","WCS"),("version","2.0.1"),("request","DescribeCoverage"),("coverageId",cov_id)],CAP)
 if not r["body"]: return r,{}
 root=ET.fromstring(r["body"])
 ids=[txt(n) for n in root.iter() if lname(n.tag).casefold() in {"coverageid","identifier"} and txt(n)]
 env=[]
 for n in root.iter():
  if lname(n.tag).casefold() not in {"envelope","envelopewithtimeperiod"}: continue
  ch={lname(c.tag).casefold():txt(c) for c in n}
  env.append({"crs":n.attrib.get("srsName") or n.attrib.get("crs"),"axis_labels":n.attrib.get("axisLabels") or n.attrib.get("axislabels"),"lower":ch.get("lowercorner"),"upper":ch.get("uppercorner")})
 metadata=[]
 for n in root.iter():
  if "metadata" in lname(n.tag).casefold() or lname(n.tag).casefold() in {"onlineresource","link"}:
   attrs={lname(k):v for k,v in n.attrib.items()}
   if attrs or txt(n): metadata.append({"element":lname(n.tag),"attributes":attrs,"text":txt(n)[:1200]})
 summary={"root":lname(root.tag),"returned_ids":ids,"id_match":cov_id in ids,"titles":[txt(n) for n in root.iter() if lname(n.tag).casefold()=="title" and txt(n)],"abstracts":[txt(n) for n in root.iter() if lname(n.tag).casefold() in {"abstract","description"} and txt(n)],"envelopes":env,"metadata_links":metadata[:100],"text_excerpt":txt(root)[:5000]}
 return r,summary
def subset_axis(axis,lo,hi): return f"{axis}({lo:g},{hi:g})"
def bbox_axes(desc):
 env=desc.get("envelopes",[])
 if not env: return None
 labels=(env[0].get("axis_labels") or "").split()
 lat=next((x for x in labels if "lat" in x.casefold() or x.casefold()=="y"),None)
 lon=next((x for x in labels if "long" in x.casefold() or "lon" in x.casefold() or x.casefold()=="x"),None)
 if not lat or not lon or lat==lon: return None
 crs=env[0].get("crs") or ""
 if "4326" not in crs and "CRS84" not in crs.upper(): return None
 return {"lat":lat,"lon":lon,"crs":crs}
def tile(base,cov_id,axes,window):
 if not axes: return {"error":"no verified EPSG:4326 latitude/longitude axis labels","request_url":None}
 params=[("service","WCS"),("version","2.0.1"),("request","GetCoverage"),("coverageId",cov_id),("format","image/tiff;application=geotiff"),("subset",subset_axis(axes["lat"],window["lat_min"],window["lat_max"])),("subset",subset_axis(axes["lon"],window["lon_min"],window["lon_max"]))]
 return get(base,params,TILE_CAP)
def inspect(payload):
 import numpy as np, rasterio
 from rasterio.io import MemoryFile
 if not (payload.startswith(b"II*\x00") or payload.startswith(b"MM\x00*") or payload.startswith(b"II+\x00") or payload.startswith(b"MM\x00+")): raise ValueError("not a TIFF/BigTIFF")
 with MemoryFile(payload) as mem:
  with mem.open() as ds:
   a=ds.read(1,masked=True); arr=np.asarray(a.data); mask=np.ma.getmaskarray(a)
   return {"sha256":hashlib.sha256(payload).hexdigest(),"bytes":len(payload),"crs":str(ds.crs) if ds.crs else None,"epsg":ds.crs.to_epsg() if ds.crs else None,"bounds":[round(float(v),8) for v in ds.bounds],"width":ds.width,"height":ds.height,"bands":ds.count,"dtype":ds.dtypes[0],"nodata":ds.nodata,"transform":[round(float(v),12) for v in ds.transform[:6]],"masked_cells":int(mask.sum()),"finite_cells":int(np.isfinite(arr[~mask]).sum()),"array":np.ma.array(arr,mask=mask)}
def compare(a,b):
 import numpy as np
 if "array" not in a or "array" not in b: return {"comparable":False}
 x=a["array"]; y=b["array"]
 same_shape=x.shape==y.shape
 same_crs=a["crs"]==b["crs"]; same_transform=a["transform"]==b["transform"]; same_bounds=a["bounds"]==b["bounds"]
 if not same_shape: return {"comparable":False,"same_shape":False,"same_crs":same_crs,"same_transform":same_transform,"same_bounds":same_bounds}
 mx=np.ma.getmaskarray(x); my=np.ma.getmaskarray(y); masks_equal=bool(np.array_equal(mx,my))
 valid=~(mx|my); xv=np.asarray(x.data)[valid].astype("float64"); yv=np.asarray(y.data)[valid].astype("float64")
 delta=np.abs(xv-yv); exact=bool(np.array_equal(xv,yv))
 return {"comparable":True,"same_shape":same_shape,"same_crs":same_crs,"same_transform":same_transform,"same_bounds":same_bounds,"same_mask":masks_equal,"valid_compared_cells":int(valid.sum()),"exact_value_match":exact,"equal_value_fraction":float(np.mean(delta==0)) if len(delta) else None,"max_absolute_difference":float(delta.max()) if len(delta) else None,"median_absolute_difference":float(np.median(delta)) if len(delta) else None}
def public_tile(t):
 return {k:v for k,v in t.items() if k!="array"}

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 caps=get(BASE,[("service","WCS"),("version","2.0.1"),("request","GetCapabilities")],CAP)
 report={"contract":"PHA-031","status":"identity-and-terms-review-required","root_capabilities":{k:caps[k] for k in ("url","attempts","http_status","content_type","bytes","sha256","error")},"modes":[],"tile_ceiling":8}
 records=[]
 if caps["body"]:
  (OUT/"pha031_root_capabilities.xml").write_bytes(caps["body"])
  try:
   root,records=inventory(caps["body"]); report["root_capabilities"]["root"]=lname(root.tag); report["root_capabilities"]["inventory_count"]=len(records); report["root_capabilities"]["raw_xml_artifact"]="candidate/pha031_root_capabilities.xml"; report["root_capabilities"]["inventory"]=records
  except ET.ParseError as e: report["root_capabilities"]["parse_error"]=str(e)
 else: report["root_capabilities"]["parse_error"]="no capabilities XML"
 for mode in MODES:
  hits=rank_exact(records,mode["mode"])
  item={"mode":mode["mode"],"csw_resource_id":mode["csw_id"],"accessibility_coverage_id":mode["access_id"],"explorer_candidates":hits,"explorer_coverage_id":hits[0]["id"] if len(hits)==1 else None,"identity_discovery":"unique exact coverage from GetCapabilities" if len(hits)==1 else "not uniquely discoverable"}
  item["descriptions"]={}
  item["tiles"]={}
  if len(hits)==1:
   explorer_id=hits[0]["id"]
   for label,base,cov in [("explorer",BASE,explorer_id),("accessibility",ACCESS_BASE,mode["access_id"])]:
    r,d=describe(base,cov); rawpath=OUT/f"pha031_describe_{mode['mode']}_{label}.xml"
    if r["body"]: rawpath.write_bytes(r["body"])
    item["descriptions"][label]={"request_url":r["url"],"http_status":r["http_status"],"content_type":r["content_type"],"bytes":r["bytes"],"sha256":r["sha256"],"error":r["error"],"raw_xml_artifact":str(rawpath) if r["body"] else None,"metadata":d}
   expl_axes=bbox_axes(item["descriptions"]["explorer"].get("metadata") or {})
   acc_axes=bbox_axes(item["descriptions"]["accessibility"].get("metadata") or {})
   for window in WINDOWS:
    item["tiles"][window["name"]]={}
    rasters={}
    for label,base,cov,axes in [("explorer",BASE,explorer_id,expl_axes),("accessibility",ACCESS_BASE,mode["access_id"],acc_axes)]:
     r=tile(base,cov,axes,window)
     entry={k:r.get(k) for k in ("url","attempts","http_status","content_type","bytes","sha256","error")}
     if r.get("body"):
      try:
       diag=inspect(r["body"]); rasters[label]=diag; entry["raster"]=public_tile(diag)
      except Exception as e: entry["validation_error"]=f"{type(e).__name__}: {e}"
     item["tiles"][window["name"]][label]=entry
    item["tiles"][window["name"]]["comparison"]=compare(rasters.get("explorer",{}),rasters.get("accessibility",{}))
  report["modes"].append(item)
 report["activation"]="blocked pending exact producer identity, resolution of WCS unit conflict and exact-layer reuse terms"
 report["retention"]="GeoTIFF bytes and arrays processed in memory only; XML metadata and hashes/summary are retained."
 path=OUT/"pha031_identity_comparison.json"; path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8"); print(json.dumps(report,indent=2,ensure_ascii=False)); return 0
if __name__=="__main__": raise SystemExit(main())
