#!/usr/bin/env python3
"""PHA-034 bounded in-memory national coverage audit for MAP Explorer WCS."""
from __future__ import annotations
import hashlib, json, urllib.parse, urllib.request
from pathlib import Path

WCS="https://data.malariaatlas.org/geoserver/ows"
BOUNDARY=("https://geo.serfor.gob.pe/geoservicios/rest/services/Visor/"
          "Limites_Politicos_Administrativos/MapServer/0/query?"
          "where=1%3D1&outFields=IDDPTO%2CNOMBDEP&outSR=4326&"
          "returnGeometry=true&geometryPrecision=4&f=geojson")
BBOX=(-81.5,-18.5,-68.5,0.1)
TIMEOUT=90
POLYGON_CAP=8*1024*1024
RASTER_CAP=24*1024*1024
MODES=[
 {"mode":"walking_only","coverage_id":"Explorer__2020_walking_only_travel_time_to_healthcare"},
 {"mode":"motorized","coverage_id":"Explorer__2020_motorized_travel_time_to_healthcare"},
]

def fetch(url,cap):
 req=urllib.request.Request(url,headers={"User-Agent":"PeruHealthMap-PHA-034/1.0"})
 with urllib.request.urlopen(req,timeout=TIMEOUT) as response:
  body=response.read(cap+1)
  if len(body)>cap: raise ValueError("response exceeds declared byte cap")
  if not 200<=response.status<300: raise ValueError(f"HTTP {response.status}")
  meta={"url":response.geturl(),"http_status":response.status,
        "content_type":response.headers.get("Content-Type",""),
        "bytes":len(body),"sha256":hashlib.sha256(body).hexdigest()}
 return body,meta

def department_geometries(payload):
 data=json.loads(payload)
 if data.get("type")!="FeatureCollection": raise ValueError("boundary is not a GeoJSON FeatureCollection")
 feats=data.get("features",[])
 codes=[]
 shapes=[]
 for feature in feats:
  props=feature.get("properties") or {}
  code=str(props.get("IDDPTO") or props.get("iddpto") or "").zfill(2)
  geom=feature.get("geometry")
  if code and geom and geom.get("type") in {"Polygon","MultiPolygon"}:
   codes.append(code); shapes.append(geom)
 if len(set(codes))!=25 or len(shapes)!=25:
  raise ValueError(f"expected 25 distinct department polygons; got {len(set(codes))} codes and {len(shapes)} shapes")
 return shapes,sorted(set(codes))

def coverage_url(cov):
 params=[
  ("service","WCS"),("version","2.0.1"),("request","GetCoverage"),
  ("coverageId",cov),("format","image/tiff;application=geotiff"),
  ("subset",f"Lat({BBOX[1]},{BBOX[3]})"),
  ("subset",f"Long({BBOX[0]},{BBOX[2]})")]
 return WCS+"?"+urllib.parse.urlencode(params)

def summarize(payload,meta,cov,shapes):
 import numpy as np
 import rasterio
 from rasterio.features import geometry_mask
 from rasterio.io import MemoryFile
 with MemoryFile(payload) as memory:
  with memory.open() as ds:
   if ds.count!=1: raise ValueError(f"{cov}: expected one band, got {ds.count}")
   if ds.crs is None or ds.crs.to_epsg()!=4326: raise ValueError(f"{cov}: expected EPSG:4326, got {ds.crs}")
   if abs(abs(ds.transform.a)-1/120)>1e-9 or abs(abs(ds.transform.e)-1/120)>1e-9:
    raise ValueError(f"{cov}: expected 1/120 degree grid, got {ds.transform}")
   if ds.nodata is None: raise ValueError(f"{cov}: missing declared NoData")
   if any(abs(a-b)>1e-6 for a,b in zip(ds.bounds,(BBOX[0],BBOX[1],BBOX[2],BBOX[3]))):
    raise ValueError(f"{cov}: raster bounds differ from requested Peru bbox: {ds.bounds}")
   arr=ds.read(1,masked=False)
   land=geometry_mask(shapes,out_shape=arr.shape,transform=ds.transform,invert=True,all_touched=False)
   finite=np.isfinite(arr)
   nodata=(arr==ds.nodata)
   nonfinite=~finite
   negative=finite & ~nodata & (arr<0)
   valid=land & finite & ~nodata & (arr>=0)
   land_count=int(land.sum()); valid_count=int(valid.sum())
   if land_count==0: raise ValueError(f"{cov}: department mask contains no grid cells")
   if valid_count==0: raise ValueError(f"{cov}: no valid cells inside department mask")
   values=arr[valid].astype("float64",copy=False)
   qs=np.percentile(values,[0,50,95,99,100])
   result={
    "coverage_id":cov,"raster_sha256":meta["sha256"],"response_bytes":meta["bytes"],
    "crs":ds.crs.to_string(),"bounds":[float(x) for x in ds.bounds],
    "width":ds.width,"height":ds.height,"dtype":ds.dtypes[0],"nodata":float(ds.nodata),
    "transform":[float(ds.transform.a),float(ds.transform.b),float(ds.transform.c),
                 float(ds.transform.d),float(ds.transform.e),float(ds.transform.f)],
    "department_codes":25,"land_mask_pixels":land_count,"valid_land_pixels":valid_count,
    "valid_fraction":valid_count/land_count,
    "nodata_land_pixels":int((land & nodata).sum()),
    "nonfinite_land_pixels":int((land & nonfinite).sum()),
    "negative_land_pixels":int((land & negative).sum()),
    "minutes_percentiles":{"min":float(qs[0]),"p50":float(qs[1]),"p95":float(qs[2]),"p99":float(qs[3]),"max":float(qs[4])},
    "passes_99_percent_gate":valid_count/land_count>=0.99}
 return result

def main():
 shapes,codes=department_geometries(fetch(BOUNDARY,POLYGON_CAP)[0])
 report={"contract":"PHA-034","runtime":"Agent Runtime Spec 1.3","bbox_wgs84":list(BBOX),
         "department_codes":codes,"attempts_per_request":1,"modes":[]}
 for mode in MODES:
  payload,meta=fetch(coverage_url(mode["coverage_id"]),RASTER_CAP)
  item=summarize(payload,meta,mode["coverage_id"],shapes)
  item["mode"]=mode["mode"]; item["request"]=meta
  report["modes"].append(item)
 report["activation_gate"]="pass" if all(x["passes_99_percent_gate"] for x in report["modes"]) else "blocked"
 Path("candidate").mkdir(exist_ok=True)
 Path("candidate/pha034_accessibility_national.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
 print(json.dumps(report,indent=2))
if __name__=="__main__": main()
