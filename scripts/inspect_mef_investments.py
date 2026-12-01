#!/usr/bin/env python3
"""Acquire and audit official MEF investment CSV plus dictionary; stage a departmental health snapshot."""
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
RELEVANT = re.compile(r"SECTOR|FUNCION|DEPARTAMENTO|PROVINCIA|DISTRITO|UBIGEO|LATITUD|LONGITUD|COSTO|PIM|DEV|CODIGO_UN|NOMBRE_IN|ANIO_PROCESO", re.I)
FUNCTION = re.compile(r"FUNCION|FUNCIÓN|NOMBRE_FUNCION|DES_FUNCION", re.I)
GEO = re.compile(r"UBIGEO|DEPARTAMENTO|PROVINCIA|DISTRITO|LATITUD|LONGITUD", re.I)
FINANCE = re.compile(r"COSTO|PIM|DEV|EJECUCION|EJECUCIÓN", re.I)
HEALTH_FUNCTION = "SALUD"
FINANCIAL_FIELDS = ("PIM_ANIO_ACTUAL", "DEV_ANIO_ACTUAL")
DEPARTMENTS = {
    "01": "AMAZONAS", "02": "ANCASH", "03": "APURIMAC", "04": "AREQUIPA", "05": "AYACUCHO",
    "06": "CAJAMARCA", "07": "CALLAO", "08": "CUSCO", "09": "HUANCAVELICA", "10": "HUANUCO",
    "11": "ICA", "12": "JUNIN", "13": "LA LIBERTAD", "14": "LAMBAYEQUE", "15": "LIMA",
    "16": "LORETO", "17": "MADRE DE DIOS", "18": "MOQUEGUA", "19": "PASCO", "20": "PIURA",
    "21": "PUNO", "22": "SAN MARTIN", "23": "TACNA", "24": "TUMBES", "25": "UCAYALI"
}

def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "peru-health-map-data-validation/1.0"})
    with urllib.request.urlopen(request, timeout=300) as response:
        raw = response.read()
        meta = {"url": url, "http_status": response.status, "content_type": response.headers.get("Content-Type", ""),
                "last_modified": response.headers.get("Last-Modified"), "etag": response.headers.get("ETag"),
                "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    if len(raw) < 32 or raw.lstrip()[:1024].lower().startswith((b"<!doctype html", b"<html")):
        raise SystemExit(f"Source did not return a data file: {meta}")
    return raw, meta

def read_csv(raw, label):
    text = raw.decode("utf-8-sig", errors="replace")
    try:
        dialect = csv.Sniffer().sniff(text[:32768], delimiters=",;|\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    headers = [(h or "").strip() for h in (reader.fieldnames or [])]
    if not headers or (len(headers) == 1 and headers[0].lstrip("<").lower().startswith(("!doctype", "html"))):
        raise SystemExit(f"{label} has no valid CSV header: {headers}")
    return reader, headers, dialect

def decimal_value(raw):
    raw = (raw or "").strip().replace(",", "")
    if not raw:
        return None
    try:
        number = Decimal(raw)
    except InvalidOperation:
        return None
    return number if number.is_finite() else None

def valid_coordinate(lat, lon):
    try:
        return -90 <= float(lat) <= 90 and -180 <= float(lon) <= 180
    except (TypeError, ValueError):
        return False

def acquire_dictionary(url):
    direct_error = None
    try:
        raw, meta = download(url)
        reader, headers, _ = read_csv(raw, "MEF data dictionary")
        return reader, headers, {"file": meta}, None
    except Exception as exc:
        direct_error = f"{type(exc).__name__}: {exc}"
    try:
        metadata_raw, metadata_meta = download(DICTIONARY_API_URL)
        metadata = json.loads(metadata_raw.decode("utf-8"))
        distributions = metadata.get("distribution", [])
        distribution = next((d for d in distributions if "diccionario" in (d.get("title", "") + " " + d.get("downloadURL", "")).casefold()), None)
        if not distribution or not distribution.get("downloadURL"):
            raise ValueError("Official DKAN metadata has no dictionary download URL")
        raw, meta = download(distribution["downloadURL"])
        reader, headers, _ = read_csv(raw, "MEF data dictionary")
        return reader, headers, {"metadata_api": metadata_meta, "distribution": distribution, "file": meta}, None
    except Exception as exc:
        return [], [], {"url": url, "available": False, "metadata_api_url": DICTIONARY_API_URL}, f"direct: {direct_error}; API: {type(exc).__name__}: {exc}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--dictionary-url", default=DEFAULT_DICTIONARY_URL)
    parser.add_argument("--output", default="candidate/mef_investments_schema.json")
    parser.add_argument("--snapshot-output", default="candidate/inversion_salud_mef.json")
    args = parser.parse_args()

    raw, source = download(args.url)
    dictionary_reader, dictionary_headers, dictionary_source, dictionary_error = acquire_dictionary(args.dictionary_url)
    reader, headers, dialect = read_csv(raw, "MEF investment source")
    function_columns = [h for h in headers if FUNCTION.search(h)]
    geography_columns = [h for h in headers if GEO.search(h)]
    financial_columns = [h for h in headers if FINANCE.search(h)]
    if "CODIGO_UNICO" not in headers or not function_columns:
        raise SystemExit(f"Required project/function columns missing: {headers}")
    function_col = "FUNCION" if "FUNCION" in headers else function_columns[0]

    all_function_values = Counter()
    source_department_counts = Counter()
    health_rows = 0
    health_cuis = set()
    geo_coverage = Counter()
    financial = {field: {"nonempty": 0, "positive": 0} for field in FINANCIAL_FIELDS if field in headers}
    financial_sums = {field: Decimal("0") for field in financial}
    process_years = Counter()
    departments = defaultdict(lambda: {"projects": 0, "valid_coordinates": 0, "pim_sum": Decimal("0"), "devengado_sum": Decimal("0"), "pim_rows": 0, "devengado_rows": 0})
    examples = {}
    row_count = 0

    for row in reader:
        row_count += 1
        function = (row.get(function_col) or "").strip()
        if function:
            all_function_values[function] += 1
        if (row.get("DEPARTAMENTO") or "").strip():
            source_department_counts[(row.get("DEPARTAMENTO") or "").strip()] += 1
        if function.upper() != HEALTH_FUNCTION:
            continue

        health_rows += 1
        cui = (row.get("CODIGO_UNICO") or "").strip()
        if cui:
            health_cuis.add(cui)
        ubigeo = (row.get("UBIGEO") or "").strip()
        ubigeo_ok = bool(re.fullmatch(r"\d{6}", ubigeo))
        dept_code = ubigeo[:2] if ubigeo_ok and ubigeo[:2] in DEPARTMENTS else None
        lat, lon = (row.get("LATITUD") or "").strip(), (row.get("LONGITUD") or "").strip()
        coords_ok = bool(lat and lon and valid_coordinate(lat, lon))
        geo_coverage["rows_with_department_name"] += bool((row.get("DEPARTAMENTO") or "").strip())
        geo_coverage["rows_with_6_digit_ubigeo"] += ubigeo_ok
        geo_coverage["rows_with_valid_department_ubigeo"] += bool(dept_code)
        geo_coverage["rows_with_valid_coordinates"] += coords_ok
        geo_coverage["rows_with_valid_department_ubigeo_and_coordinates"] += bool(dept_code and coords_ok)

        if dept_code:
            unit = departments[dept_code]
            unit["projects"] += 1
            unit["valid_coordinates"] += coords_ok
            for field, key in (("PIM_ANIO_ACTUAL", "pim"), ("DEV_ANIO_ACTUAL", "devengado")):
                number = decimal_value(row.get(field)) if field in headers else None
                if number is not None:
                    unit[f"{key}_rows"] += 1
                    unit[f"{key}_sum"] += number
        for field in financial:
            number = decimal_value(row.get(field))
            if number is not None:
                financial[field]["nonempty"] += 1
                financial[field]["positive"] += number > 0
                financial_sums[field] += number
        if "ANIO_PROCESO" in headers and row.get("ANIO_PROCESO"):
            process_years[(row.get("ANIO_PROCESO") or "").strip()] += 1
        if len(examples) < 5:
            examples[str(len(examples) + 1)] = {k: (row.get(k) or "").strip()[:240] for k in headers if RELEVANT.search(k)}

    for field, amount in financial_sums.items():
        financial[field]["sum"] = str(amount)
    aggregates = {
        code: {"department": DEPARTMENTS[code], **{k: (str(v) if isinstance(v, Decimal) else v) for k, v in values.items()}}
        for code, values in sorted(departments.items())
    }
    dictionary_rows = []
    for row in dictionary_reader:
        if len(dictionary_rows) >= 20:
            break
        dictionary_rows.append({(k or "").strip(): (v or "").strip()[:500] for k, v in row.items()})

    gates = {
        "has_explicit_function": bool(function_columns),
        "has_geographic_fields": all(x in headers for x in ("DEPARTAMENTO", "PROVINCIA", "DISTRITO", "UBIGEO", "LATITUD", "LONGITUD")),
        "has_current_year_pim_and_devengado": all(x in headers for x in FINANCIAL_FIELDS),
        "has_health_function_value": health_rows > 0,
        "health_geography_coverage_measured": health_rows > 0,
        "dictionary_downloaded_and_parsed": bool(dictionary_headers) and dictionary_error is None
    }
    mapped_rows = sum(unit["projects"] for unit in aggregates.values())
    output = {
        "status": "candidate-only", "publisher": "Ministerio de Economía y Finanzas (MEF)",
        "dataset": "Detalle de inversiones · información general 2001–2026",
        "catalog_url": "https://datosabiertos.mef.gob.pe/dataset/detalle-de-inversiones",
        "license": "Open Data Commons Attribution License (ODC-By), según catálogo MEF",
        "retrieved_at": datetime.now(timezone.utc).isoformat(), "source": source,
        "dictionary_source": dictionary_source, "dictionary_error": dictionary_error,
        "csv_delimiter": dialect.delimiter, "row_count": row_count, "headers": headers,
        "relevant_columns": [h for h in headers if RELEVANT.search(h)],
        "function_columns": function_columns, "function_value_counts": {function_col: dict(all_function_values.most_common())},
        "geography_columns": geography_columns, "financial_columns": financial_columns,
        "department_row_counts": dict(source_department_counts.most_common()),
        "health_filter": {"field": function_col, "exact_value": HEALTH_FUNCTION, "excluded_similar_values": "SALUD Y SANEAMIENTO"},
        "health_project_count": health_rows, "health_unique_cui_count": len(health_cuis),
        "health_geography_coverage": dict(geo_coverage),
        "health_financial_coverage_and_sums": financial,
        "health_process_year_counts": dict(process_years),
        "health_department_aggregates": aggregates, "first_health_rows": examples,
        "dictionary_headers": dictionary_headers, "dictionary_sample_rows": dictionary_rows,
        "acceptance_gates": gates
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    period_values = list(process_years)
    snapshot_status = "validated" if (
        len(period_values) == 1 and len(aggregates) == 25 and health_rows > 0
        and all(gates[k] for k in ("has_explicit_function", "has_geographic_fields", "has_current_year_pim_and_devengado", "has_health_function_value"))
        and mapped_rows / max(health_rows, 1) >= 0.999
    ) else "candidate"
    snapshot = {
        "schema_version": 1, "status": snapshot_status,
        "publisher": "Ministerio de Economía y Finanzas (MEF)",
        "dataset": "Detalle de inversiones · Banco de Inversiones",
        "source_url": args.url, "catalog_url": "https://datosabiertos.mef.gob.pe/dataset/detalle-de-inversiones",
        "license": "Open Data Commons Attribution License (ODC-By), según catálogo MEF",
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "source_last_modified": source.get("last_modified"), "source_sha256": source["sha256"],
        "period": int(period_values[0]) if len(period_values) == 1 and period_values[0].isdigit() else None,
        "indicator_rule": "FUNCION = SALUD (coincidencia exacta; excluye SALUD Y SANEAMIENTO)",
        "geography_rule": "Agregación por los dos primeros dígitos de UBIGEO, solo códigos departamentales oficiales 01–25; filas sin prefijo válido excluidas.",
        "financial_fields": {"pim": "PIM_ANIO_ACTUAL", "devengado": "DEV_ANIO_ACTUAL", "unit": "S/ nominales reportados por MEF"},
        "units": [{"ubigeo": code, **values} for code, values in sorted(aggregates.items())],
        "coverage": {
            "health_project_rows": health_rows, "health_unique_cui_count": len(health_cuis),
            "mapped_project_rows": mapped_rows, "unmapped_project_rows": health_rows - mapped_rows,
            "rows_with_valid_department_ubigeo": geo_coverage["rows_with_valid_department_ubigeo"],
            "rows_with_valid_coordinates": geo_coverage["rows_with_valid_coordinates"],
            "department_count": len(aggregates), "dictionary_available": gates["dictionary_downloaded_and_parsed"]
        },
        "dictionary_availability": {
            "available": gates["dictionary_downloaded_and_parsed"],
            "error": dictionary_error,
            "handling": "Exact source headers, source hash and official catalog description are retained; dictionary limitation is disclosed."
        },
        "limitations": [
            "PIM and DEV are current-year values in the 2026 source snapshot, not a historical series.",
            "Project location is not necessarily beneficiary location, service coverage, or actual health expenditure at a facility.",
            "Departmental sums are descriptive and are not adjusted by population, need, project progress, or costs.",
            "No ENDES join is made because the MEF snapshot is 2026 and ENDES measures 2025.",
            "The linked MEF dictionary is unavailable at retrieval (404); source headers and official catalog descriptions are retained."
        ]
    }
    snapshot_path = Path(args.snapshot_output)
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "source": source, "dictionary_source": dictionary_source, "dictionary_error": dictionary_error,
        "row_count": row_count, "health_project_count": health_rows, "health_unique_cui_count": len(health_cuis),
        "health_geography_coverage": dict(geo_coverage), "health_financial_coverage_and_sums": financial,
        "health_process_year_counts": dict(process_years), "acceptance_gates": gates,
        "snapshot_status": snapshot_status, "mapped_project_rows": mapped_rows, "department_count": len(aggregates)
    }, ensure_ascii=False))
if __name__ == "__main__":
    main()
