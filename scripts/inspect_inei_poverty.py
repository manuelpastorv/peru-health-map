#!/usr/bin/env python3
"""Acquire and inspect INEI's official 2018 district poverty statistical annex.

This is source discovery only: it never publishes or transforms values for the map.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE_URL = "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1718/Anexos.xlsx"
MAX_BYTES = 100 * 1024 * 1024


def clean(value):
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text[:160] if text else None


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


def inspect(path: Path) -> dict:
    from openpyxl import load_workbook

    wb = load_workbook(path, read_only=True, data_only=True)
    sheets = []
    for ws in wb.worksheets:
        sample = []
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row or 0, 8), values_only=True):
            sample.append([clean(value) for value in row[:20]])
        headers = []
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row or 0, 10), values_only=True):
            cells = [clean(value) for value in row]
            if any(value and "ubigeo" in value.casefold() for value in cells):
                headers.append(cells[:40])
        sheets.append({
            "name": ws.title,
            "dimensions": ws.calculate_dimension(),
            "rows": ws.max_row,
            "columns": ws.max_column,
            "first_rows": sample,
            "rows_containing_ubigeo": headers[:5],
        })
    wb.close()
    return {"sheet_count": len(sheets), "sheets": sheets}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=SOURCE_URL)
    parser.add_argument("--output-dir", default="candidate")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    workbook = out_dir / "inei_poverty_map_2018_annex.xlsx"
    digest, size, content_type = download(args.url, workbook)
    report = {
        "contract": "PHA-015",
        "publisher": "Instituto Nacional de Estadística e Informática (INEI)",
        "dataset": "Mapa de Pobreza Monetaria Provincial y Distrital 2018 — Anexo estadístico",
        "source_url": args.url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "http_content_type": content_type,
        "bytes": size,
        "sha256": digest,
        "workbook_inspection": inspect(workbook),
        "decision": "source-discovery-only; no values integrated",
    }
    (out_dir / "pha015_source_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    sheets = report["workbook_inspection"]["sheets"]
    print(json.dumps({
        "source_url": args.url,
        "bytes": size,
        "sha256": digest,
        "sheet_count": len(sheets),
        "key_sheet_previews": [
            {
                "name": sheet["name"],
                "dimensions": sheet["dimensions"],
                "first_rows": sheet["first_rows"][:6],
                "rows_containing_ubigeo": sheet["rows_containing_ubigeo"],
            }
            for sheet in sheets if sheet["name"] in {"Anexo1", "Anexo2", "A3.1"}
        ],
        "all_ubigeo_header_rows": [
            {"sheet": sheet["name"], "rows": sheet["rows_containing_ubigeo"]}
            for sheet in sheets if sheet["rows_containing_ubigeo"]
        ],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
