#!/usr/bin/env python3
"""Inspect the official MEF investment CSV without publishing unvalidated data."""
import argparse
import csv
import hashlib
import io
import json
import re
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_URL = "https://datosabiertos.mef.gob.pe/datasetfiles/DETALLE_INVERSIONES.csv"
RELEVANT = re.compile(r"SECTOR|FUNCION|DEPARTAMENTO|PROVINCIA|DISTRITO|UBIGEO|LATITUD|LONGITUD|COSTO|PIM|DEVEN|CODIGO_UN|CUI|NOMBRE_IN", re.I)
FUNCTION = re.compile(r"FUNCION|FUNCIÓN|NOMBRE_FUNCION|DES_FUNCION", re.I)
GEO = re.compile(r"UBIGEO|DEPARTAMENTO|PROVINCIA|DISTRITO|LATITUD|LONGITUD", re.I)
FINANCE = re.compile(r"COSTO|PIM|DEVEN|EJECUCION|EJECUCIÓN", re.I)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--url",default=DEFAULT_URL)
    parser.add_argument("--output",default="candidate/mef_investments_schema.json")
    args=parser.parse_args()
    request=urllib.request.Request(args.url,headers={"User-Agent":"peru-health-map-data-validation/1.0"})
    with urllib.request.urlopen(request,timeout=120) as response:
        content_type=response.headers.get("Content-Type","")
        raw=response.read()
    if len(raw)<1024 or raw.lstrip().startswith(b"<!DOCTYPE html") or raw.lstrip().startswith(b"<html"):
        raise SystemExit(f"Source did not return a CSV: content-type={content_type}, bytes={len(raw)}")
    digest=hashlib.sha256(raw).hexdigest()
    text=raw.decode("utf-8-sig",errors="replace")
    sample=text[:16384]
    try:
        dialect=csv.Sniffer().sniff(sample,delimiters=",;|\t")
    except csv.Error:
        dialect=csv.excel
    reader=csv.DictReader(io.StringIO(text),dialect=dialect)
    headers=[(h or "").strip() for h in (reader.fieldnames or [])]
    if not headers:
        raise SystemExit("CSV has no header")
    counts=Counter()
    examples={}
    records=0
    locations=0
    coordinate_rows=0
    function_collections={}
    for row in reader:
        records+=1
        if records<=5:
            examples[str(records)]={k:(row.get(k) or "").strip()[:240] for k in headers if RELEVANT.search(k)}
        department=next((v for k,v in row.items() if re.search(r"^DEPARTAMENTO$|NOMBRE_DEPARTAMENTO|DESC_DEPARTAMENTO",k or "",re.I) and v),None)
        if department:
            locations+=1
            counts[department.strip()]+=1
        lat=next((v for k,v in row.items() if re.search(r"LATITUD|LAT$",k or "",re.I) and v),None)
        lon=next((v for k,v in row.items() if re.search(r"LONGITUD|LON$",k or "",re.I) and v),None)
        if lat and lon:
            try:
                if -90<=float(lat.replace(",","."))<=90 and -180<=float(lon.replace(",","."))<=180:
                    coordinate_rows+=1
            except ValueError: pass
        for key,value in row.items():
            if key and FUNCTION.search(key) and value:
                bucket=function_collections.setdefault(key,Counter())
                bucket[value.strip()]+=1
    function_columns=[h for h in headers if FUNCTION.search(h)]
    geography_columns=[h for h in headers if GEO.search(h)]
    finance_columns=[h for h in headers if FINANCE.search(h)]
    health_counts={}
    for name,bucket in function_collections.items():
        health_counts[name]={label:count for label,count in bucket.most_common(60)}
    gates={
      "has_function":bool(function_columns),
      "has_geography":bool(geography_columns),
      "has_financial_measure":bool(finance_columns),
      "has_department_coverage":locations>0,
      "has_health_function_value":any("salud" in label.casefold() and count>0 for values in health_counts.values() for label,count in values.items())
    }
    output={
      "status":"candidate-only","publisher":"Ministerio de Economía y Finanzas (MEF)",
      "dataset":"Detalle de inversiones · información general 2001–2026",
      "source_url":args.url,"catalog_url":"https://datosabiertos.mef.gob.pe/dataset/detalle-de-inversiones",
      "license":"Open Data Commons Attribution License (ODC-By), catálogo MEF",
      "retrieved_at":datetime.now(timezone.utc).isoformat(),"http_content_type":content_type,
      "raw_bytes":len(raw),"raw_sha256":digest,"csv_delimiter":dialect.delimiter,
      "row_count":records,"headers":headers,"relevant_columns":[h for h in headers if RELEVANT.search(h)],
      "function_columns":function_columns,"function_value_counts":health_counts,
      "geography_columns":geography_columns,"financial_columns":finance_columns,
      "department_rows":locations,"valid_coordinate_rows":coordinate_rows,
      "department_row_counts":dict(counts.most_common()),"first_rows":examples,"acceptance_gates":gates
    }
    path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:output[k] for k in ["raw_bytes","raw_sha256","row_count","headers","function_columns","geography_columns","financial_columns","acceptance_gates"]},ensure_ascii=False))
    if not all(gates.values()):
        raise SystemExit("Candidate is not eligible for integration; see acceptance_gates.")
if __name__=="__main__":
    main()
