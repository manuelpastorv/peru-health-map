#!/usr/bin/env python3
"""Acquire and cross-check INEI's 2018 district poverty annex against its public map service.

Outputs are audit artifacts only. This script does not enable or publish a map layer.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SOURCE_URL = "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1718/Anexos.xlsx"
SERVICE_URL = "https://www.idep.gob.pe/geoportal/rest/services/INSTITUCIONALES/MAPA_POBREZA/MapServer/0"
MAX_BYTES = 100 * 1024 * 1024


def clean(value):
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text[:160] if text else None


def norm_code(value):
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    digits = str(value).strip()
    if digits.endswith(".0"):
        digits = digits[:-2]
    if not digits.isdigit() or len(digits) > 6:
        return None
    digits = digits.zfill(6)
    return digits if len(digits) == 6 else None


def number(value):
    if value is None or value == "":
        return None
    if isinstance(value, str):
        value = value.replace(",", ".").replace(" ", "")
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def download(url: str, destination: Path) -> tuple[str, int, str]:
    req = Request(url, headers={"User-Agent": "PeruHealthMap-PHA015/1.0"})
    digest = hashlib.sha256()
    size = 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(req, timeout=60) as response, destination.open("wb") as out:
        status = getattr(response, "status", 200)
        if status != 200:
            raise RuntimeError(f"Source returned HTTP {status}")
        content_type = response.headers.get("Content-Type", "")
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_BYTES:
                raise RuntimeError(f"Source exceeds {MAX_BYTES} bytes")
            digest.update(chunk)
            out.write(chunk)
    if size == 0:
        raise RuntimeError("Downloaded source is empty")
    with destination.open("rb") as stream:
        if stream.read(2) != b"PK":
            raise RuntimeError("Downloaded source does not have an XLSX/ZIP signature")
    return digest.hexdigest(), size, content_type


def workbook_rows(path: Path) -> tuple[dict, dict]:
    from openpyxl import load_workbook

    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb["Anexo1"]
    rows = list(ws.iter_rows(values_only=True))
    header_index = next(
        index for index, row in enumerate(rows[:20])
        if row and clean(row[0]) and clean(row[0]).casefold() == "ubigeo"
    )
    records = {}
    for row in rows[header_index + 1:]:
        if not row:
            continue
        code = norm_code(row[0] if len(row) > 0 else None)
        if not code:
            continue
        records[code] = {
            "department": clean(row[1] if len(row) > 1 else None),
            "province": clean(row[2] if len(row) > 2 else None),
            "district": clean(row[3] if len(row) > 3 else None),
            "population_2020": number(row[4] if len(row) > 4 else None),
            "ci95_lower": number(row[5] if len(row) > 5 else None),
            "ci95_upper": number(row[6] if len(row) > 6 else None),
            "robust_group": number(row[7] if len(row) > 7 else None),
            "poverty_rank": number(row[8] if len(row) > 8 else None),
        }
    headers = [clean(value) for value in rows[header_index][:12]]
    wb.close()
    return records, {"sheet": "Anexo1", "header_row_1based": header_index + 1, "headers": headers}


def request_json(url: str, params: dict | None = None) -> dict:
    full_url = url + (("?" + urlencode(params)) if params else "")
    req = Request(full_url, headers={"User-Agent": "PeruHealthMap-PHA015/1.0", "Accept": "application/json"})
    with urlopen(req, timeout=60) as response:
        if getattr(response, "status", 200) != 200:
            raise RuntimeError(f"Service returned HTTP {response.status}")
        payload = json.loads(response.read().decode("utf-8"))
    if "error" in payload:
        raise RuntimeError(f"ArcGIS service error: {payload['error']}")
    return payload


def fetch_service_features() -> tuple[dict, list[dict]]:
    metadata = request_json(SERVICE_URL, {"f": "json"})
    count_result = request_json(
        SERVICE_URL + "/query",
        {"where": "1=1", "returnCountOnly": "true", "f": "json"},
    )
    count = int(count_result.get("count", -1))
    features = []
    offset = 0
    batch_size = min(int(metadata.get("maxRecordCount", 1000)), 1000)
    fields = "ubigeo,promedio,l_inf,l_sup,cv,pob_2020,grupo,nivel,fuente,fecha_doc"
    while offset < count:
        page = request_json(
            SERVICE_URL + "/query",
            {
                "where": "1=1",
                "outFields": fields,
                "returnGeometry": "false",
                "resultOffset": offset,
                "resultRecordCount": batch_size,
                "orderByFields": "ubigeo ASC",
                "f": "json",
            },
        )
        batch = page.get("features", [])
        if not batch:
            break
        features.extend(item.get("attributes", {}) for item in batch)
        offset += len(batch)
        if offset < count:
            time.sleep(0.2)
    return {
        "url": SERVICE_URL,
        "name": metadata.get("name"),
        "description": metadata.get("description"),
        "geometry_type": metadata.get("geometryType"),
        "max_record_count": metadata.get("maxRecordCount"),
        "supported_query_formats": metadata.get("supportedQueryFormats"),
        "field_names": [field.get("name") for field in metadata.get("fields", [])],
        "reported_count": count,
    }, features


def audit(official: dict, service_metadata: dict, features: list[dict]) -> tuple[dict, dict]:
    service_by_code = {}
    invalid_codes = []
    duplicates = []
    for attrs in features:
        code = norm_code(attrs.get("ubigeo"))
        if not code:
            invalid_codes.append(attrs.get("ubigeo"))
            continue
        if code in service_by_code:
            duplicates.append(code)
        service_by_code[code] = attrs

    compare_fields = {
        "pob_2020": "population_2020",
        "l_inf": "ci95_lower",
        "l_sup": "ci95_upper",
        "grupo": "robust_group",
    }
    mismatches = []
    missing_in_service = sorted(set(official) - set(service_by_code))
    extra_in_service = sorted(set(service_by_code) - set(official))
    matched = sorted(set(official) & set(service_by_code))
    for code in matched:
        attrs = service_by_code[code]
        for source_field, workbook_field in compare_fields.items():
            left = number(attrs.get(source_field))
            right = official[code].get(workbook_field)
            if left is None or right is None or abs(left - right) > 0.11:
                mismatches.append({
                    "ubigeo": code,
                    "field": source_field,
                    "service": left,
                    "inei_annex": right,
                })
                if len(mismatches) >= 20:
                    break
        if len(mismatches) >= 20:
            break

    level_counts = Counter(str(item.get("nivel")) for item in service_by_code.values())
    group_counts = Counter(str(item.get("grupo")) for item in service_by_code.values())
    passed = (
        len(official) == 1874
        and service_metadata["reported_count"] == 1874
        and len(service_by_code) == 1874
        and not invalid_codes
        and not duplicates
        and not missing_in_service
        and not extra_in_service
        and not mismatches
    )
    sample = []
    for code in matched[:5]:
        attrs = service_by_code[code]
        sample.append({
            "ubigeo": code,
            "district": official[code]["district"],
            "inei_annex": official[code],
            "service": {key: attrs.get(key) for key in ("promedio", "l_inf", "l_sup", "cv", "pob_2020", "grupo", "nivel", "fuente", "fecha_doc")},
        })
    normalized = []
    for code in matched:
        attrs = service_by_code[code]
        normalized.append({
            "ubigeo": code,
            "department": official[code]["department"],
            "province": official[code]["province"],
            "district": official[code]["district"],
            "population_2020": official[code]["population_2020"],
            "ci95_lower": number(attrs.get("l_inf")),
            "ci95_upper": number(attrs.get("l_sup")),
            "robust_group": number(attrs.get("grupo")),
            "poverty_rank": official[code]["poverty_rank"],
            "map_class": attrs.get("nivel"),
            "point_estimate_source_field": attrs.get("promedio"),
            "cv": attrs.get("cv"),
            "source_label": attrs.get("fuente"),
            "source_date": attrs.get("fecha_doc"),
        })
    return ({
        "passed_exact_source_crosscheck": passed,
        "inei_records": len(official),
        "service_features_reported": service_metadata["reported_count"],
        "service_features_downloaded": len(features),
        "unique_service_ubigeos": len(service_by_code),
        "matched_ubigeos": len(matched),
        "missing_in_service": missing_in_service[:20],
        "extra_in_service": extra_in_service[:20],
        "invalid_service_codes": invalid_codes[:20],
        "duplicate_service_codes": duplicates[:20],
        "field_mismatch_examples": mismatches,
        "map_class_counts": dict(sorted(level_counts.items())),
        "robust_group_counts": dict(sorted(group_counts.items())),
        "sample_records": sample,
        "notes": [
            "Comparison is limited to the four named fields and exact six-digit district UBIGEO.",
            "A service field named 'promedio' is not interpreted as a published point estimate without a method definition.",
            "Map classes must be interpreted using their source labels, not derived from district names or geometry."
        ],
    }, {"records": normalized})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=SOURCE_URL)
    parser.add_argument("--output-dir", default="candidate")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    workbook = out_dir / "inei_poverty_map_2018_annex.xlsx"
    digest, size, content_type = download(args.url, workbook)
    official, workbook_metadata = workbook_rows(workbook)
    service_metadata, features = fetch_service_features()
    crosscheck, normalized = audit(official, service_metadata, features)
    report = {
        "contract": "PHA-015",
        "publisher": "Instituto Nacional de Estadística e Informática (INEI)",
        "dataset": "Mapa de Pobreza Monetaria Provincial y Distrital 2018 — Anexo estadístico",
        "source_url": args.url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "http_content_type": content_type,
        "workbook_bytes": size,
        "workbook_sha256": digest,
        "workbook": workbook_metadata,
        "service": service_metadata,
        "crosscheck": crosscheck,
        "decision": "source-audit-only; no values enabled",
    }
    (out_dir / "pha015_source_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "inei_poverty_2018_district_candidate.json").write_text(
        json.dumps({
            "source": args.url,
            "service": SERVICE_URL,
            "year": 2018,
            "source_retrieved_at_utc": report["retrieved_at_utc"],
            "source_sha256": digest,
            "crosscheck_passed": crosscheck["passed_exact_source_crosscheck"],
            **normalized,
        }, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "source_url": args.url,
        "workbook_bytes": size,
        "workbook_sha256": digest,
        "service": service_metadata,
        "crosscheck": crosscheck,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
