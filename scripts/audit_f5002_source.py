#!/usr/bin/env python3
"""Download SUSALUD F500.2 from the official open-data catalog and report schema/coverage."""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

API = "https://www.datosabiertos.gob.pe/api/3/action/package_search?q=F500.2&rows=100"
MAX_BYTES = 750_000_000

def choose_resource(packages):
    candidates = []
    for package in packages:
        title = str(package.get("title", "")).casefold()
        if "cama" not in title or not ("susalud" in str(package.get("organization", {}).get("title", "")).casefold() or "camas" in title):
            continue
        for resource in package.get("resources", []):
            label = (str(resource.get("name", "")) + " " + str(resource.get("description", ""))).casefold()
            if "f500.2" in label or "camas diarias disponibles" in label:
                candidates.append((package, resource))
    if not candidates:
        raise ValueError("Official package search returned no F500.2 bed resource")
    candidates.sort(key=lambda item: ("v.2" not in (item[1].get("name", "") + item[1].get("description", "")).casefold(), item[0].get("metadata_modified", "")), reverse=False)
    return candidates[0]

def parse_date(value):
    value = str(value).strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y", "%d-%m-%Y", "%Y%m%d"):
        try:
            return dt.datetime.strptime(value[:19], fmt).date().isoformat()
        except ValueError:
            pass
    return None

def summarize_rows(headers, rows):
    normalized = [str(h or "").strip() for h in headers]
    lower = [h.casefold() for h in normalized]
    date_cols = [i for i, h in enumerate(lower) if any(k in h for k in ("fecha", "date", "corte", "dia"))]
    facility_cols = [i for i, h in enumerate(lower) if any(k in h for k in ("ipress", "cod_estab", "codigo_establecimiento", "codipress"))]
    ubigeo_cols = [i for i, h in enumerate(lower) if "ubigeo" in h or "cod_distrito" in h]
    value_cols = [h for h in normalized if any(k in h.casefold() for k in ("disponible", "ocupada", "total", "cama"))]
    parsed_dates, facility_codes, ubigeos = [], set(), set()
    row_count = 0
    for row in rows:
        row_count += 1
        for i in date_cols:
            if i < len(row):
                parsed = parse_date(row[i])
                if parsed:
                    parsed_dates.append(parsed)
        for i in facility_cols:
            if i < len(row) and str(row[i]).strip():
                facility_codes.add(str(row[i]).strip())
        for i in ubigeo_cols:
            if i < len(row) and str(row[i]).strip():
                ubigeos.add(str(row[i]).strip())
    return {
        "columns": normalized,
        "row_count": row_count,
        "date_columns": [normalized[i] for i in date_cols],
        "observed_date_min": min(parsed_dates) if parsed_dates else None,
        "observed_date_max": max(parsed_dates) if parsed_dates else None,
        "facility_code_columns": [normalized[i] for i in facility_cols],
        "unique_facility_codes": len(facility_codes) if facility_cols else None,
        "ubigeo_columns": [normalized[i] for i in ubigeo_cols],
        "unique_ubigeos": len(ubigeos) if ubigeo_cols else None,
        "capacity_value_columns": value_cols,
    }

def request_bytes(url, max_bytes=MAX_BYTES):
    req = urllib.request.Request(url, headers={"User-Agent": "PeruHealthMap-data-audit/1.0", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=90) as response:
        chunks, total = [], 0
        while True:
            part = response.read(1024 * 1024)
            if not part:
                break
            total += len(part)
            if total > max_bytes:
                raise ValueError(f"Official resource exceeds audit limit ({max_bytes} bytes)")
            chunks.append(part)
        return b"".join(chunks), dict(response.headers.items()), response.geturl()

def read_table(payload, resource_name, content_type):
    bio = io.BytesIO(payload)
    if zipfile.is_zipfile(bio):
        with zipfile.ZipFile(bio) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".xlsx"))]
            if not names:
                raise ValueError("ZIP contains no CSV/TXT/XLSX table")
            chosen = names[0]
            if chosen.lower().endswith(".xlsx"):
                return read_xlsx(zf.read(chosen))
            data = zf.read(chosen)
            return read_csv(data)
    if payload[:2] == b"\\x1f\\x8b":
        import gzip
        return read_csv(gzip.decompress(payload))
    if payload[:2] == b"PK" and resource_name.lower().endswith(".xlsx"):
        return read_xlsx(payload)
    if "spreadsheetml" in content_type or resource_name.lower().endswith(".xlsx"):
        return read_xlsx(payload)
    return read_csv(payload)

def read_csv(payload):
    text = None
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = payload.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    headers = next(reader, [])
    return summarize_rows(headers, reader), "csv"

def read_xlsx(payload):
    try:
        import openpyxl
    except ImportError as error:
        raise RuntimeError("Install openpyxl to inspect this official XLSX resource") from error
    book = openpyxl.load_workbook(io.BytesIO(payload), read_only=True, data_only=True)
    sheet = book[book.sheetnames[0]]
    iterator = sheet.iter_rows(values_only=True)
    headers = next(iterator, ())
    return summarize_rows(headers, iterator) | {"sheet_name": sheet.title, "sheet_names": book.sheetnames}, "xlsx"

def main():
    api_bytes, _, _ = request_bytes(API, 25_000_000)
    api = json.loads(api_bytes)
    if not api.get("success"):
        raise RuntimeError("CKAN package_search did not return success")
    package, resource = choose_resource(api.get("result", {}).get("results", []))
    resource_url = resource.get("url")
    if not resource_url:
        raise ValueError("Official catalog resource has no URL")
    payload, headers, resolved_url = request_bytes(resource_url)
    digest = hashlib.sha256(payload).hexdigest()
    report, detected_format = read_table(payload, resource.get("name", ""), headers.get("Content-Type", ""))
    summary = {
        "publisher": "SUSALUD",
        "catalog_title": package.get("title"),
        "catalog_url": "https://www.datosabiertos.gob.pe/dataset/data-hist%C3%B3rica-del-registro-de-camas-diarias-disponibles-y-ocupadas",
        "catalog_modified": package.get("metadata_modified"),
        "license": package.get("license_title"),
        "resource_title": resource.get("name"),
        "resource_format_catalog": resource.get("format"),
        "resource_url": resolved_url,
        "retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "http_last_modified": headers.get("Last-Modified"),
        "http_content_type": headers.get("Content-Type"),
        "bytes": len(payload),
        "sha256": digest,
        "detected_format": detected_format,
        "inspection": report,
        "interpretation_gate": "Do not enable capacity layer until observation date, COVID/non-COVID definitions, reporting coverage, IPRESS key linkage and general/non-pandemic scope are reviewed.",
    }
    out = os.environ.get("OUTPUT", "candidate/f5002_audit.json")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"audit_error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False), file=sys.stderr)
        raise
