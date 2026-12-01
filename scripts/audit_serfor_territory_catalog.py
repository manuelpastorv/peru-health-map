#!/usr/bin/env python3
"""Audit and export SERFOR district names/UBIGEO against INEI; never export geometries."""
from __future__ import annotations

import hashlib
import io
import json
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

def inei_district_codes(raw):
    book = load_workbook(filename=io.BytesIO(raw), read_only=True, data_only=True)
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

def serfor_district_codes(inei_codes):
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
    codes, catalog, invalid = [], [], 0
    samples = []
    for feature in features:
        attrs = feature.get("attributes") or feature.get("properties") or {}
        if len(samples) < 5:
            samples.append({k: attrs.get(k) for k in FIELDS.split(",")})
        dpto = str(attrs.get("IDDPTO") or "").strip()
        prov = str(attrs.get("IDPROV") or "").strip()
        dist = str(attrs.get("IDDIST") or "").strip()
        if dist.endswith(".0"):
            dist = dist[:-2]
        if prov.endswith(".0"):
            prov = prov[:-2]
        if dpto.endswith(".0"):
            dpto = dpto[:-2]
        if (
            re.fullmatch(r"\d{2}", dpto)
            and re.fullmatch(r"\d{4}", prov)
            and re.fullmatch(r"\d{6}", dist)
            and prov == dist[:4]
            and dpto == dist[:2]
            and dist in inei_codes
        ):
            codes.append(dist)
            catalog.append({"ubigeo": dist, "department": str(attrs.get("NOMBDEP") or "").strip(), "province": str(attrs.get("NOMBPROV") or "").strip(), "district": str(attrs.get("NOMBDIST") or "").strip()})
        else:
            invalid += 1
    meta = {
        "status": 200,
        "final_url": final_url,
        "content_type": content_type,
        "features": len(features),
        "invalid_ubigeo_rows": invalid,
        "exceeded_transfer_limit": payload.get("exceededTransferLimit", False),
        "fields_requested": FIELDS.split(","),
        "copyright_text_present": bool(payload.get("copyrightText")),
        "attribute_samples_without_geometry": samples,
    }
    return codes, meta, catalog

report = {
    "schema_version": 2,
    "purpose": "Read-only source reconciliation and candidate code/name catalog; no geometries are retained.",
    "sources": {},
    "redistribution": "No specific service license is stated in copyrightText. Only public administrative code/name facts are included with source attribution; no geometries or original dataset are redistributed.",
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
    serfor_rows, meta, catalog = serfor_district_codes(inei)
    serfor = set(serfor_rows)
    report["sources"]["serfor"] = meta
    report["territory_catalog"] = catalog
    if meta["invalid_ubigeo_rows"]:
        raise RuntimeError("SERFOR returned rows that do not satisfy the validated six-digit UBIGEO hierarchy")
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
    if not report["comparison"]["catalog_complete_against_current_inei"]:
        raise RuntimeError("SERFOR and current INEI district UBIGEO sets do not match exactly")
except Exception as exc:
    report["error"] = f"{type(exc).__name__}: {exc}"

path = OUT / "territory-catalog-audit.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
if "error" in report:
    raise SystemExit(1)
