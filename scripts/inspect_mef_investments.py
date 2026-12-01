#!/usr/bin/env python3
"""Acquire and audit official MEF investment CSV plus dictionary; never publish unvalidated records."""
import argparse
import csv
import hashlib
import io
import json
import re
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

DEFAULT_URL = "https://fs.datosabiertos.mef.gob.pe/datastorefiles/DETALLE_INVERSIONES.csv"
DEFAULT_DICTIONARY_URL = "https://fs.datosabiertos.mef.gob.pe/datastorefiles/Detalle_Inversiones_Diccionario.csv"
DICTIONARY_API_URL = "https://www.datosabiertos.gob.pe/api/1/metastore/schemas/dataset/items/f33a5e73-a444-40d8-906e-0fb156e1af78?show-reference-ids"
RELEVANT = re.compile(r"SECTOR|FUNCION|DEPARTAMENTO|PROVINCIA|DISTRITO|UBIGEO|LATITUD|LONGITUD|COSTO|PIM|DEV|CODIGO_UN|CUI|NOMBRE_IN|ANIO_PROCESO", re.I)
FUNCTION = re.compile(r"FUNCION|FUNCIÓN|NOMBRE_FUNCION|DES_FUNCION", re.I)
GEO = re.compile(r"UBIGEO|DEPARTAMENTO|PROVINCIA|DISTRITO|LATITUD|LONGITUD", re.I)
FINANCE = re.compile(r"COSTO|PIM|DEV|EJECUCION|EJECUCIÓN", re.I)
HEALTH_FUNCTION = "SALUD"
FINANCIAL_FIELDS = ("PIM_ANIO_ACTUAL", "DEV_ANIO_ACTUAL")
HEALTH_NAMING_LIMIT = "Solo FUNCION exactamente igual a SALUD. SALUD Y SANEAMIENTO se mantiene fuera porque mezcla funciones."

def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "peru-health-map-data-validation/1.0"})
    with urllib.request.urlopen(request, timeout=300) as response:
        raw = response.read()
        meta = {
            "url": url,
            "http_status": response.status,
            "content_type": response.headers.get("Content-Type", ""),
            "last_modified": response.headers.get("Last-Modified"),
            "etag": response.headers.get("ETag"),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()
        }
    if len(raw) < 32 or raw.lstrip()[:1024].lower().startswith((b"<!doctype html", b"<html")):
        raise SystemExit(f"Source did not return a CSV: {meta}")
    return raw, meta

def read_csv(raw, label):
    text = raw.decode("utf-8-sig", errors="strict")
    sample = text[:32768]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;|\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    headers = [(h or "").strip() for h in (reader.fieldnames or [])]
    if not headers or (len(headers) == 1 and headers[0].lstrip("<").lower().startswith(("!doctype", "html"))):
        raise SystemExit(f"{label} has no valid CSV header: {headers}")
    return reader, headers, dialect

def decimal_value(value):
    raw = (value or "").strip().replace(",", "")
    if not raw:
        return None
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None

def valid_coordinate(lat, lon):
    try:
        return -90 <= float(lat) <= 90 and -180 <= float(lon) <= 180
    except (TypeError, ValueError):
        return False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--dictionary-url", default=DEFAULT_DICTIONARY_URL)
    parser.add_argument("--output", default="candidate/mef_investments_schema.json")
    args = parser.parse_args()

    raw, source = download(args.url)
    dictionary_error = None
    try:
        dictionary_raw, dictionary_source = download(args.dictionary_url)
        dictionary_reader, dictionary_headers, dictionary_dialect = read_csv(dictionary_raw, "data dictionary")
    except Exception as direct_exc:
        try:
            api_raw, api_meta = download(DICTIONARY_API_URL)
            api_payload = json.loads(api_raw.decode("utf-8"))
            distributions = api_payload.get("distribution", [])
            dist = next((item for item in distributions if "diccionario" in (item.get("title", "") + " " + item.get("downloadURL", "")).casefold()), None)
            if not dist or not dist.get("downloadURL"):
                raise ValueError("Official DKAN metadata has no downloadable dictionary distribution")
            dictionary_raw, dictionary_file_meta = download(dist["downloadURL"])
            dictionary_reader, dictionary_headers, dictionary_dialect = read_csv(dictionary_raw, "data dictionary")
            dictionary_source = {"metadata_api": api_meta, "distribution": dist, "file": dictionary_file_meta}
            dictionary_error = None
        except Exception as api_exc:
            dictionary_raw = b""
            dictionary_source = {"url": args.dictionary_url, "available": False, "api_fallback_url": DICTIONARY_API_URL}
            dictionary_headers = []
            dictionary_reader = []
            dictionary_error = f"direct: {type(direct_exc).__name__}: {direct_exc}; API: {type(api_exc).__name__}: {api_exc}"
    reader, headers, dialect = read_csv(raw, "investment source")
    function_columns = [h for h in headers if FUNCTION.search(h)]
    geography_columns = [h for h in headers if GEO.search(h)]
    financial_columns = [h for h in headers if FINANCE.search(h)]
    if "CODIGO_UNICO" not in headers or not function_columns:
        raise SystemExit(f"Required project/function columns missing: {headers}")
    function_col = "FUNCION" if "FUNCION" in headers else function_columns[0]
    counts = Counter()
    all_function_values = Counter()
    department_rows = 0
    coordinate_rows = 0
    health_rows = 0
    health_unique_cui = set()
    health_geo = Counter()
    health_financial = {key: {"nonempty": 0, "positive": 0, "sum": "0"} for key in FINANCIAL_FIELDS if key in headers}
    health_sums = {key: Decimal("0") for key in FINANCIAL_FIELDS if key in headers}
    health_years = Counter()
    health_departments = defaultdict(lambda: {"projects": 0, "valid_ubigeo6": 0, "valid_coordinates": 0, "pim_sum": Decimal("0"), "devengado_sum": Decimal("0"), "pim_rows": 0, "devengado_rows": 0})
    examples = {}
    records = 0
    for row in reader:
        records += 1
        department = (row.get("DEPARTAMENTO") or "").strip()
        if row.get(function_col):
            all_function_values[(row.get(function_col) or "").strip()] += 1
        if department:
            department_rows += 1
            counts[department] += 1
        lat, lon = (row.get("LATITUD") or "").strip(), (row.get("LONGITUD") or "").strip()
        coords_ok = bool(lat and lon and valid_coordinate(lat, lon))
        if coords_ok:
            coordinate_rows += 1
        if (row.get(function_col) or "").strip().upper() != HEALTH_FUNCTION:
            continue
        health_rows += 1
        cui = (row.get("CODIGO_UNICO") or "").strip()
        if cui:
            health_unique_cui.add(cui)
        ubigeo = (row.get("UBIGEO") or "").strip()
        ubigeo_ok = bool(re.fullmatch(r"\d{6}", ubigeo))
        health_geo["rows_with_department"] += bool(department)
        health_geo["rows_with_6_digit_ubigeo"] += ubigeo_ok
        health_geo["rows_with_valid_coordinates"] += coords_ok
        health_geo["rows_with_both_ubigeo_and_coordinates"] += ubigeo_ok and coords_ok
        if department:
            d = health_departments[department]
            d["projects"] += 1
            d["valid_ubigeo6"] += ubigeo_ok
            d["valid_coordinates"] += coords_ok
            for field, key in (("PIM_ANIO_ACTUAL", "pim"), ("DEV_ANIO_ACTUAL", "devengado")):
                value = decimal_value(row.get(field)) if field in headers else None
                if value is not None:
                    d[f"{key}_rows"] += 1
                    d[f"{key}_sum"] += value
                    health_sums[field] += Decimal("0")
        for field in health_financial:
            value = decimal_value(row.get(field))
            if value is not None:
                health_financial[field]["nonempty"] += 1
                if value > 0:
                    health_financial[field]["positive"] += 1
                health_sums[field] += value
        if "ANIO_PROCESO" in headers and row.get("ANIO_PROCESO"):
            health_years[(row["ANIO_PROCESO"] or "").strip()] += 1
        if len(examples) < 5:
            examples[str(len(examples)+1)] = {k: (row.get(k) or "").strip()[:240] for k in headers if RELEVANT.search(k)}
    for field, amount in health_sums.items():
        health_financial[field]["sum"] = str(amount)
    aggregates = {
        name: {k: (str(v) if isinstance(v, Decimal) else v) for k, v in values.items()}
        for name, values in sorted(health_departments.items())
    }
    dictionary_rows = []
    for row in dictionary_reader:
        if len(dictionary_rows) == 20:
            break
        dictionary_rows.append({(k or "").strip(): (v or "").strip()[:500] for k, v in row.items()})
    gates = {
        "has_explicit_function": bool(function_columns),
        "has_geographic_fields": all(x in headers for x in ("DEPARTAMENTO", "PROVINCIA", "DISTRITO", "UBIGEO", "LATITUD", "LONGITUD")),
        "has_current_year_pim_and_devengado": all(x in headers for x in FINANCIAL_FIELDS),
        "has_health_function_value": health_rows > 0,
        "health_geography_coverage_measured": health_rows > 0,
        "dictionary_downloaded_and_parsed": len(dictionary_headers) > 0 and dictionary_error is None
    }
    output = {
        "status": "candidate-only",
        "publisher": "Ministerio de Economía y Finanzas (MEF)",
        "dataset": "Detalle de inversiones · información general 2001–2026",
        "catalog_url": "https://datosabiertos.mef.gob.pe/dataset/detalle-de-inversiones",
        "license": "Open Data Commons Attribution License (ODC-By), según catálogo oficial",
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "dictionary_source": dictionary_source,
        "dictionary_error": dictionary_error,
        "csv_delimiter": dialect.delimiter,
        "row_count": records,
        "headers": headers,
        "relevant_columns": [h for h in headers if RELEVANT.search(h)],
        "function_columns": function_columns,
        "function_value_counts": {function_col: dict(all_function_values.most_common())},
        "geography_columns": geography_columns,
        "financial_columns": financial_columns,
        "department_rows": department_rows,
        "valid_coordinate_rows": coordinate_rows,
        "department_row_counts": dict(counts.most_common()),
        "first_health_rows": examples,
        "health_filter": {"field": function_col, "exact_value": HEALTH_FUNCTION, "excluded_similar_values": HEALTH_NAMING_LIMIT},
        "health_project_count": health_rows,
        "health_unique_cui_count": len(health_unique_cui),
        "health_geography_coverage": dict(health_geo),
        "health_financial_coverage_and_sums": health_financial,
        "health_process_year_counts": dict(health_years),
        "health_department_aggregates": aggregates,
        "dictionary_headers": dictionary_headers,
        "dictionary_sample_rows": dictionary_rows,
        "dictionary_definition_method": "Downloaded CSV linked from official DKAN dataset metadata; unavailable blocks layer activation.",
        "acceptance_gates": gates
    }
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"source": source, "dictionary_source": dictionary_source, "row_count": records,
      "health_project_count": health_rows, "health_unique_cui_count": len(health_unique_cui),
      "health_geography_coverage": dict(health_geo), "health_financial_coverage_and_sums": health_financial,
      "health_process_year_counts": dict(health_years), "acceptance_gates": gates}, ensure_ascii=False))
if __name__ == "__main__":
    main()
