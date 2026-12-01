#!/usr/bin/env python3
"""Schema-only audit of the aggregate INEI CPV2025 district insurance export."""
from __future__ import annotations
import argparse, hashlib, json, re, unicodedata
from datetime import datetime, timezone
from pathlib import Path

def norm(value):
    plain = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode("ascii").casefold()
    return re.sub(r"[^a-z0-9]+", "", plain)

def audit(path: Path, output: Path) -> dict:
    import openpyxl
    raw = path.read_bytes()
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sheets = []
    code_samples = []
    for ws in book.worksheets:
        rows = ws.iter_rows(values_only=True)
        preview = []
        header_row = []
        for row in rows:
            values = list(row)
            if any(v is not None for v in values):
                preview.append(values)
            if len(preview) >= 15:
                break
        # Find the first row with recognizable table headers.
        for row_index, values in enumerate(preview, start=1):
            labels = [str(v or "").strip() for v in values]
            joined = " ".join(labels).casefold()
            if any(k in joined for k in ("distrito", "ubigeo", "seguro", "ninguno")):
                header_row = labels
                header_number = row_index
                break
        if not header_row:
            header_row, header_number = ([str(v or "").strip() for v in (preview[0] if preview else [])], 1)
        normalized = [norm(v) for v in header_row]
        code_idx = next((i for i,v in enumerate(normalized) if v in {"ubigeo","codubigeo","codigoubigeo","codigo"}), None)
        district_idx = next((i for i,v in enumerate(normalized) if v in {"distrito","nombredeldistrito"}), None)
        total_idx = next((i for i,v in enumerate(normalized) if v in {"total","poblaciontotal","totalpoblacion"}), None)
        none_idx = next((i for i,v in enumerate(normalized) if v in {"ninguno","ningunseguro","ningunaafiliacion"}), None)
        codes, duplicates, district_rows = [], [], 0
        if code_idx is not None:
            for row in ws.iter_rows(min_row=header_number + 1, values_only=True):
                if code_idx >= len(row): continue
                code = str(row[code_idx] or "").strip()
                if re.fullmatch(r"\d{6}", code):
                    district_rows += 1
                    codes.append(code)
            seen=set()
            for code in codes:
                if code in seen: duplicates.append(code)
                seen.add(code)
            code_samples=codes[:5]
        sheets.append({
            "name": ws.title,
            "dimensions": [ws.max_row, ws.max_column],
            "header_row": header_number,
            "headers": header_row,
            "ubigeo_column": code_idx,
            "district_name_column": district_idx,
            "population_total_column": total_idx,
            "no_insurance_column": none_idx,
            "six_digit_code_rows": district_rows,
            "unique_six_digit_codes": len(set(codes)),
            "duplicate_ubigeos": sorted(set(duplicates)),
            "code_examples": code_samples,
            "has_required_denominator_fields": total_idx is not None and none_idx is not None
        })
    report = {
      "contract":"PHA-017",
      "publisher":"INEI",
      "source_file":path.name,
      "retrieved_at_utc":datetime.now(timezone.utc).isoformat(),
      "raw_sha256":hashlib.sha256(raw).hexdigest(),
      "raw_bytes":len(raw),
      "sheet_count":len(sheets),
      "sheets":sheets,
      "license":"No explicit reuse license is assumed by this audit; verify source terms separately before publication.",
      "decision":"schema audit only; no normalized values or layer published"
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="sheets"} | {"sheets":[{k:v for k,v in s.items() if k not in {"headers","duplicate_ubigeos"}} for s in sheets]},ensure_ascii=False))
    return report

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",default="candidate/inei_cpv2025_insurance_district.xlsx")
    parser.add_argument("--output",default="candidate/pha017_source_audit.json")
    args=parser.parse_args()
    audit(Path(args.source),Path(args.output))
