#!/usr/bin/env python3
"""PHA-035 bounded validation of MAP Explorer WMS rendering and legends."""
from __future__ import annotations
import hashlib,json,struct,urllib.parse,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path
from io import BytesIO
WMS="https://data.malariaatlas.org/geoserver/wms"
CAP=5*1024*1024
PNG_CAP=2*1024*1024
TIMEOUT=60
BBOX=(-76.0,-13.0,-75.0,-12.0)
MODES=[
 {"mode":"walking_only","layer":"Explorer:2020_walking_only_travel_time_to_healthcare"},
 {"mode":"motorized","layer":"Explorer:2020_motorized_travel_time_to_healthcare"},
]
def lname(tag): return tag.rsplit("}",1)[-1].split(":")[-1]
def request(params,cap):
 url=WMS+"?"+urllib.parse.urlencode(params)
 req=urllib.request.Request(url,headers={"User-Agent":"PeruHealthMap-PHA-035/1.0"})
 with urllib.request.urlopen(req,timeout=TIMEOUT) as r:
  body=r.read(cap+1)
  if len(body)>cap: raise ValueError("response exceeds byte cap")
  if not 200<=r.status<300: raise ValueError(f"HTTP {r.status}")
  return body,{"url":r.geturl(),"http_status":r.status,"content_type":r.headers.get("Content-Type",""),
               "bytes":len(body),"sha256":hashlib.sha256(body).hexdigest()}
def layer_styles(payload):
 root=ET.fromstring(payload); out={}
 for node in root.iter():
  if lname(node.tag)!="Layer": continue
  name=next(((" ".join(c.itertext())).strip() for c in node if lname(c.tag)=="Name"),"")
  if not name: continue
  styles=[]
  for child in node:
   if lname(child.tag)!="Style": continue
   style_name=next(((" ".join(c.itertext())).strip() for c in child if lname(c.tag)=="Name"),"")
   if style_name: styles.append(style_name)
  out[name]=styles
 return out
def png_summary(payload):
 from PIL import Image
 if not payload.startswith(b"\x89PNG\r\n\x1a\n"): raise ValueError("response is not PNG")
 with Image.open(BytesIO(payload)) as image:
  image.load()
  rgba=image.convert("RGBA")
  alpha=rgba.getchannel("A")
  amin,amax=alpha.getextrema()
  colors=len(rgba.getcolors(maxcolors=2**24) or [])
  return {"width":image.width,"height":image.height,"mode":image.mode,
          "alpha_min":amin,"alpha_max":amax,"distinct_colors":colors,
          "visible":amax>0 and colors>1}
def main():
 caps,capmeta=request({"service":"WMS","version":"1.1.1","request":"GetCapabilities"},CAP)
 styles=layer_styles(caps)
 report={"contract":"PHA-035","wms":WMS,"capabilities":capmeta,"modes":[],"attempts_per_request":1}
 for mode in MODES:
  layer=mode["layer"]
  if layer not in styles: raise ValueError(f"exact layer missing from GetCapabilities: {layer}")
  style=styles[layer][0] if styles[layer] else ""
  common={"service":"WMS","version":"1.1.1","layers":layer,"styles":style,"format":"image/png","srs":"EPSG:4326"}
  getmap={**common,"request":"GetMap","bbox":",".join(map(str,BBOX)),"width":"256","height":"256","transparent":"true"}
  mapbytes,mapmeta=request(getmap,PNG_CAP); mapsum=png_summary(mapbytes)
  if mapsum["width"]!=256 or mapsum["height"]!=256 or not mapsum["visible"]:
   raise ValueError(f"{layer}: GetMap returned an empty/unexpected image")
  legend,legendmeta=request({"service":"WMS","version":"1.1.1","request":"GetLegendGraphic",
                            "format":"image/png","layer":layer,"style":style},PNG_CAP)
  legsum=png_summary(legend)
  if not legsum["visible"]: raise ValueError(f"{layer}: empty legend")
  report["modes"].append({"mode":mode["mode"],"layer":layer,"style":style or "(default)",
                          "map":{**mapmeta,"image":mapsum},"legend":{**legendmeta,"image":legsum}})
 report["status"]="pass"
 Path("candidate").mkdir(exist_ok=True)
 Path("candidate/pha035_accessibility_wms.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
 print(json.dumps(report,indent=2))
if __name__=="__main__": main()
