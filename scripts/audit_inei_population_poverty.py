#!/usr/bin/env python3
"""Download and structurally inspect official INEI candidate files. Does not activate map layers."""
from __future__ import annotations
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path
from openpyxl import load_workbook

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "source-audit")
OUT.mkdir(parents=True, exist_ok=True)
SOURCES = {
    "population": {
        "url": "https://cdn.www.gob.pe/uploads/document/file/8261096/6894980-peru-poblacion-total-proyectada-al-30-de-junio-de-cada-ano-segun-departamento-provincia-y-distrito-2018-2026.xlsx?v=1768402069",
        "filename": "inei-population-2018-2026.xlsx",
        "expected_reference_sha256": "9436df29b883fd4a9db3705040a6668ff4efe7047c2643249b6b6bedd90d5c8b",
    },
    "poverty": {
        "url": "https://cdn.www.gob.pe/uploads/document/file/8058555/6763186-anexo-estadistico-excel.zip",
        "filename": "inei-poverty-annex-2015-2024.zip",
        "expected_reference_sha256": None,
    },
}

def download(name, spec):
    request = urllib.request.Request(spec["url"], headers={"User-Agent": "PeruHealthMap-SourceAudit/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status != 200:
            raise RuntimeError(f"{name}: HTTP {response.status}")
        raw = response.read(25 * 1024 * 1024 + 1)
        if len(raw) > 25 * 1024 * 1024:
            raise RuntimeError(f"{name}: exceeded 25 MiB guard")
        result = {
            "status": response.status,
            "final_url": response.geturl(),
            "content_type": response.headers.get("Content-Type"),
            "content_length_header": response.headers.get("Content-Length"),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "url": spec["url"],
        }
    if spec["expected_reference_sha256"]:
        result["independent_reference_sha256"] = spec["expected_reference_sha256"]
        result["matches_independent_reference_sha256"] = result["sha256"] == spec["expected_reference_sha256"]
    path = OUT / spec["filename"]
    path.write_bytes(raw)
    result["artifact_path"] = path.name
    return raw, result

def value(v):
    if v is None:
        return None
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return str(v).strip()

def workbook_summary(raw, filename):
    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    out = {"filename": filename, "sheets": []}
    for sheet in book.worksheets:
        rows = []
        ubigeos = set()
        for row in sheet.iter_rows(values_only=True):
            vals = [value(cell) for cell in row]
            if vals and vals[0]:
                raw_code = re.sub(r"\\.0$", "", str(vals[0]).strip())
                if raw_code.isdigit():
                    code = raw_code.zfill(6) if len(raw_code) <= 6 else raw_code
                    if len(code) == 6:
                        ubigeos.add(code)
            if len(rows) < 12:
                rows.append(vals[:16])
        out["sheets"].append({
            "name": sheet.title,
            "dimensions": sheet.calculate_dimension(),
            "sample_first_rows": rows,
            "unique_six_digit_codes_in_first_column": len(ubigeos),
            "sample_codes": sorted(ubigeos)[:8],
        })
    book.close()
    return out

report = {
    "schema_version": 1,
    "purpose": "Candidate source audit only; outputs are not yet published map data.",
    "sources": {},
    "license_review": "The public catalog pages do not yet establish a specific redistribution license for these workbook files; review before committing derived data.",
}
errors = []
try:
    population, metadata = download("population", SOURCES["population"])
    metadata["workbook"] = workbook_summary(population, SOURCES["population"]["filename"])
    report["sources"]["population"] = metadata
except Exception as error:
    errors.append("population: " + repr(error))
    report["sources"]["population"] = {"error": repr(error), "url": SOURCES["population"]["url"]}

try:
    poverty, metadata = download("poverty", SOURCES["poverty"])
    with zipfile.ZipFile(io.BytesIO(poverty)) as archive:
        members = []
        for name in archive.namelist():
            if name.endswith("/"):
                continue
            member = {"name": name, "bytes": archive.getinfo(name).file_size}
            if name.lower().endswith((".xlsx", ".xlsm")):
                try:
                    member["workbook"] = workbook_summary(archive.read(name), name)
                except Exception as error:
                    member["workbook_error"] = repr(error)
            members.append(member)
    metadata["archive_members"] = members
    report["sources"]["poverty"] = metadata
except Exception as error:
    errors.append("poverty: " + repr(error))
    report["sources"]["poverty"] = {"error": repr(error), "url": SOURCES["poverty"]["url"]}

report["errors"] = errors
(OUT / "audit-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
if errors:
    sys.exit(1)
