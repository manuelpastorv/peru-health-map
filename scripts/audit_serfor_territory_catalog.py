#!/usr/bin/env python3
"""Audit SERFOR's 2024 district catalog against the official INEI 2018-2026 workbook.
Reports structural coverage only; it does not publish geometries, boundaries or data."""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path
from openpyxl import load_workbook

OUT = Path("artifacts")
OUT.mkdir(exist_ok=True)
SERFOR = (
    "https://geo.serfor.gob.pe/geoservicios/rest/services/Visor/"
    "Limites_Politicos_Administrativos/MapServer/2/query"
)
INEI = (
    "https://cdn.www.gob.pe/uploads/document/file/8261096/"
    "6894980-peru-poblacion-total-proyectada-al-30-de-junio-de-cada-ano-"
    "segun-departamento-provincia-y-distrito-2018-2026.xlsx?v=1768402069"
)
EXPECTED_INEI_SHA256 = "9436df29b883fd4a9db3705040a6668ff4efe7047c2643249b6b6bedd90d5c8b"
FIELDS = "IDDPTO,IDPROV,IDDIST,NOMBDEP,NOMBPROV,NOMBDIST"

def get(url: str, limit: int):
    req = urllib.request.Request(url, headers={"User-Agent": "PeruHealthMap-TerritoryAudit/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise RuntimeError(f"response exceeded {limit} bytes")
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        return raw, response.geturl(), response.headers.get("Content-Type")

def code_part(value, width):
    value = str(value or "").strip()
    if value.endswith(".0"):
        value = value[:-2]
    if not value.isdigit() or len(value) > width:
        return None
    return value.zfill(width)

def inei_district_codes(raw):
    book = load_workbook(filename=__import__("io").BytesIO(raw), read_only=True, data_only=True)
    sheet = book.worksheets[0]
    codes = set()
    for row in sheet.iter_rows(min_col=1, max_col=1, values_only=True):
        value = row[0]
        if value is None:
            continue
        s = re.sub(r"\.0$", "", str(value).strip())
        if re.fullmatch(r"\d{6}", s) and s[4:] != "00":
            codes.add(s)
    book.close()
    return codes

def serfor_district_codes():
    params = urllib.parse.urlencode({
        "where": "1=1",
        "outFields": FIELDS,
        "returnGeometry": "false",
        "f": "json",
        "resultRecordCount": "3000",
        "resultOffset": "0",
        "orderByFields": "IDDPTO,IDPROV,IDDIST",
    })
    raw, final_url, content_type = get(SERFOR + "?" + params, 8 * 1024 * 1024)
    payload = json.loads(raw)
    if payload.get("error"):
        raise RuntimeError("SERFOR query error: " + json.dumps(payload["error"], ensure_ascii=False))
    features = payload.get("features")
    if not isinstance(features, list):
        raise RuntimeError("SERFOR query did not return a features array")
    codes, invalid = [], 0
    for feature in features:
        attrs = feature.get("attributes") or {}
        parts = [code_part(attrs.get(k), w) for k, w in (("IDDPTO", 2), ("IDPROV", 2), ("IDDIST", 2))]
        if any(part is None for part in parts):
            invalid += 1
            continue
        codes.append("".join(parts))
    return codes, {
        "status": 200,
        "final_url": final_url,
        "content_type": content_type,
        "features": len(features),
        "invalid_ubigeo_rows": invalid,
        "exceeded_transfer_limit": payload.get("exceededTransferLimit", False),
        "fields_requested": FIELDS.split(","),
        "copyright_text_present": bool(payload.get("copyrightText")),
    }

report = {
    "schema_version": 1,
    "purpose": "Read-only catalog audit; no geometry or source rows are published.",
    "sources": {},
    "redistribution": "Not assessed or granted. SERFOR copyrightText was blank in prior service metadata; no geometries are retained.",
}
try:
    raw, final_url, content_type = get(INEI, 2 * 1024 * 1024)
    digest = hashlib.sha256(raw).hexdigest()
    report["sources"]["inei"] = {
        "status": 200,
        "final_url": final_url,
        "content_type": content_type,
        "bytes": len(raw),
        "sha256": digest,
        "matches_independent_reference_sha256": digest == EXPECTED_INEI_SHA256,
    }
    inei = inei_district_codes(raw)
    report["sources"]["inei"]["unique_district_ubigeos"] = len(inei)
    serfor_rows, meta = serfor_district_codes()
    serfor = set(serfor_rows)
    report["sources"]["serfor"] = meta
    report["comparison"] = {
        "serfor_unique_district_ubigeos": len(serfor),
        "serfor_duplicate_rows": len(serfor_rows) - len(serfor),
        "serfor_duplicates": sorted(code for code in set(serfor_rows) if serfor_rows.count(code) > 1)[:100],
        "inei_only_count": len(inei - serfor),
        "serfor_only_count": len(serfor - inei),
        "inei_only_sample": sorted(inei - serfor)[:100],
        "serfor_only_sample": sorted(serfor - inei)[:100],
        "exact_set_match": inei == serfor,
        "catalog_complete_against_current_inei": len(serfor) == 1892 and inei == serfor,
    }
except Exception as exc:
    report["error"] = f"{type(exc).__name__}: {exc}"

path = OUT / "territory-catalog-audit.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
if "error" in report:
    raise SystemExit(1)
