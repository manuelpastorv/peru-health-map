import csv
import json
import os
import re
import zipfile
from collections import Counter
from datetime import date, datetime
from pathlib import Path

ROOT = Path("candidate")
source_meta = ROOT / "pha020_susalud_source_audit.json"
result = {"contract": "PHA-020", "source_run_id": 46609551241, "source_requeried": False, "sheets": []}

if not source_meta.exists():
    result["status"] = "artifact-json-missing"
else:
    meta = json.loads(source_meta.read_text(encoding="utf-8"))
    result["source_audit"] = {
        "catalog": meta.get("catalog"),
        "catalog_api": meta.get("catalogApi"),
        "resources": [{k: r.get(k) for k in ("name", "format", "size", "mimetype", "last_modified")} for r in meta.get("resources", [])],
        "download": {k: v for k, v in (meta.get("download") or {}).items() if k != "finalUrl"},
        "error": meta.get("error"),
        "selected_resource": (meta.get("selectedResource") or {}).get("name")
    }

files = [p for p in ROOT.glob("susalud_f5002_v2.*") if p.is_file()]
if not files:
    result["status"] = "no-source-file-downloaded"
else:
    file = files[0]
    result["file"] = {"name": file.name, "bytes": file.stat().st_size}
    with file.open("rb") as stream:
        magic = stream.read(8)
    if zipfile.is_zipfile(file):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(file, read_only=True, data_only=True)
            for ws in wb.worksheets:
                rows = ws.iter_rows(values_only=True)
                header = next(rows, ())
                names = [str(x or "").strip() for x in header]
                sensitive = [i for i, name in enumerate(names) if re.search(r"nombre|responsable|dni|documento|celular|tel[eé]fono|correo|email|personal|contacto", name, re.I)]
                safe_headers = [("REDACTED_SENSITIVE_COLUMN" if i in sensitive else name) for i, name in enumerate(names)]
                date_cols = [i for i, name in enumerate(names) if re.search(r"fecha|date|corte", name, re.I)]
                ipress_cols = [i for i, name in enumerate(names) if re.search(r"ipress|c[oó]digo.*(?:establec|ipress)|cod.*ipress", name, re.I)]
                row_count = 0
                min_date = None
                max_date = None
                ipress = set()
                for row in rows:
                    if not any(v is not None for v in row):
                        continue
                    row_count += 1
                    for i in date_cols:
                        if i < len(row) and row[i] is not None:
                            value = row[i]
                            if isinstance(value, (datetime, date)):
                                value = value.isoformat()
                            else:
                                value = str(value).strip()
                            if value:
                                min_date = value if min_date is None or value < min_date else min_date
                                max_date = value if max_date is None or value > max_date else max_date
                    for i in ipress_cols:
                        if i < len(row) and row[i] not in (None, ""):
                            ipress.add(str(row[i]).strip())
                result["sheets"].append({"name": ws.title, "rows": row_count, "columns": len(names), "headers": safe_headers, "sensitive_column_count_redacted": len(sensitive), "date_fields": [names[i] for i in date_cols], "observed_date_lexical_min": min_date, "observed_date_lexical_max": max_date, "distinct_ipress_codes": len(ipress) if ipress_cols else None})
            result["status"] = "xlsx-inspected-no-row-values-retained"
        except Exception as exc:
            result["status"] = "zip-format-unparsed"
            result["parse_error"] = str(exc)
    elif file.suffix.lower() == ".csv" or magic[:3] in (b"COD", b"FEF"):
        with file.open("r", encoding="utf-8-sig", errors="replace", newline="") as stream:
            sample = stream.read(8192)
            stream.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;|\t")
            except csv.Error:
                dialect = csv.excel
            reader = csv.reader(stream, dialect)
            header = next(reader, [])
            sensitive = [i for i, name in enumerate(header) if re.search(r"nombre|responsable|dni|documento|celular|tel[eé]fono|correo|email|personal|contacto", name, re.I)]
            date_cols = [i for i, name in enumerate(header) if re.search(r"fecha|date|corte", name, re.I)]
            ipress_cols = [i for i, name in enumerate(header) if re.search(r"ipress|c[oó]digo.*(?:establec|ipress)|cod.*ipress", name, re.I)]
            row_count, min_date, max_date, ipress = 0, None, None, set()
            for row in reader:
                if not row:
                    continue
                row_count += 1
                for i in date_cols:
                    if i < len(row) and row[i].strip():
                        value = row[i].strip()
                        min_date = value if min_date is None or value < min_date else min_date
                        max_date = value if max_date is None or value > max_date else max_date
                for i in ipress_cols:
                    if i < len(row) and row[i].strip():
                        ipress.add(row[i].strip())
            result["sheets"].append({"name": "CSV", "rows": row_count, "columns": len(header), "headers": [("REDACTED_SENSITIVE_COLUMN" if i in sensitive else str(x)) for i, x in enumerate(header)], "sensitive_column_count_redacted": len(sensitive), "date_fields": [header[i] for i in date_cols], "observed_date_lexical_min": min_date, "observed_date_lexical_max": max_date, "distinct_ipress_codes": len(ipress) if ipress_cols else None})
            result["status"] = "csv-inspected-no-row-values-retained"
    else:
        result["status"] = "downloaded-file-format-not-supported-for-safe-inspection"
        result["magic_hex"] = magic.hex()
ROOT.mkdir(parents=True, exist_ok=True)
(ROOT / "pha020_susalud_data_summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
