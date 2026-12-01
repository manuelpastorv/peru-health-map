import csv
import json
import re
import zipfile
from datetime import date, datetime
from pathlib import Path

root = Path("candidate")
meta_path = root / "pha022_susalud_archive_audit.json"
result = {"contract": "PHA-022", "source_requeried": False, "row_values_retained": False, "personal_values_retained": False, "sheets": []}
if meta_path.exists():
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    result["source"] = {
        "archivePage": meta.get("archivePage"),
        "resourceCandidate": meta.get("resourceCandidate"),
        "resourcePage": meta.get("resourcePage"),
        "selectedFileLink": meta.get("selectedFileLink"),
        "download": meta.get("download"),
        "status": meta.get("status"),
        "error": meta.get("error")
    }
files = [p for p in root.glob("pha022_f5002_archive.*") if p.is_file()]
if not files:
    result["status"] = "no-source-file-downloaded"
else:
    f = files[0]
    result["file"] = {"name": f.name, "bytes": f.stat().st_size}
    if zipfile.is_zipfile(f):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(f, read_only=True, data_only=True)
            for ws in wb.worksheets:
                iterator = ws.iter_rows(values_only=True)
                header = [str(v or "").strip() for v in next(iterator, ())]
                sensitive = [i for i, h in enumerate(header) if re.search(r"nombre|responsable|dni|documento|celular|tel[eé]fono|correo|email|personal|contacto", h, re.I)]
                date_idx = [i for i, h in enumerate(header) if re.search(r"fecha|date|corte", h, re.I)]
                ipress_idx = [i for i, h in enumerate(header) if re.search(r"ipress|c[oó]digo.*(?:establec|ipress)|cod.*ipress", h, re.I)]
                capacity_idx = [i for i, h in enumerate(header) if re.search(r"cama|disponible|ocupad|operativ|servicio|zona|covid", h, re.I) and i not in sensitive]
                rows, min_date, max_date, facilities = 0, None, None, set()
                for row in iterator:
                    if not any(v is not None for v in row):
                        continue
                    rows += 1
                    for i in date_idx:
                        if i < len(row) and row[i] is not None:
                            value = row[i].isoformat() if isinstance(row[i], (date, datetime)) else str(row[i]).strip()
                            if value:
                                min_date = value if min_date is None or value < min_date else min_date
                                max_date = value if max_date is None or value > max_date else max_date
                    for i in ipress_idx:
                        if i < len(row) and row[i] not in (None, ""):
                            facilities.add(str(row[i]).strip())
                result["sheets"].append({
                    "name": ws.title, "rows": rows, "columns": len(header),
                    "date_fields": [header[i] for i in date_idx],
                    "observed_date_min": min_date, "observed_date_max": max_date,
                    "distinct_ipress": len(facilities) if ipress_idx else None,
                    "capacity_fields": [header[i] for i in capacity_idx],
                    "sensitive_columns_redacted": len(sensitive)
                })
            result["status"] = "xlsx-inspected"
        except Exception as exc:
            result["status"] = "xlsx-inspection-failed"
            result["parse_error"] = str(exc)
    elif f.suffix.lower() == ".csv":
        try:
            with f.open("r", encoding="utf-8-sig", errors="replace", newline="") as stream:
                sample = stream.read(8192)
                stream.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",;|\\t")
                except csv.Error:
                    dialect = csv.excel
                reader = csv.reader(stream, dialect)
                header = [str(x).strip() for x in next(reader, [])]
                sensitive = [i for i, h in enumerate(header) if re.search(r"nombre|responsable|dni|documento|celular|tel[eé]fono|correo|email|personal|contacto", h, re.I)]
                date_idx = [i for i, h in enumerate(header) if re.search(r"fecha|date|corte", h, re.I)]
                ipress_idx = [i for i, h in enumerate(header) if re.search(r"ipress|c[oó]digo.*(?:establec|ipress)|cod.*ipress", h, re.I)]
                capacity_idx = [i for i, h in enumerate(header) if re.search(r"cama|disponible|ocupad|operativ|servicio|zona|covid", h, re.I) and i not in sensitive]
                rows, min_date, max_date, facilities = 0, None, None, set()
                for row in reader:
                    if not row:
                        continue
                    rows += 1
                    for i in date_idx:
                        if i < len(row) and row[i].strip():
                            value = row[i].strip()
                            min_date = value if min_date is None or value < min_date else min_date
                            max_date = value if max_date is None or value > max_date else max_date
                    for i in ipress_idx:
                        if i < len(row) and row[i].strip():
                            facilities.add(row[i].strip())
            result["sheets"].append({
                "name": "CSV", "rows": rows, "columns": len(header),
                "date_fields": [header[i] for i in date_idx],
                "observed_date_min": min_date, "observed_date_max": max_date,
                "distinct_ipress": len(facilities) if ipress_idx else None,
                "capacity_fields": [header[i] for i in capacity_idx],
                "sensitive_columns_redacted": len(sensitive)
            })
            result["status"] = "csv-inspected"
        except Exception as exc:
            result["status"] = "unsupported-or-unparseable-file"
            result["parse_error"] = str(exc)
    else:
        result["status"] = "unsupported-format-not-parsed"
(root / "pha022_susalud_data_summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
