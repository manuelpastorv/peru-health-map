import csv
import json
import re
import zipfile
from datetime import date, datetime
from pathlib import Path

root = Path("candidate")
meta_path = root / "pha024_reunis_jurisdictional_audit.json"
meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
result = {
    "contract": "PHA-024",
    "row_values_retained": False,
    "personal_values_retained": False,
    "report": meta.get("report"),
    "frames": meta.get("frames", []),
    "exportMenuOpened": meta.get("exportMenuOpened", False),
    "download": meta.get("download"),
    "files": []
}
files = [p for p in root.glob("pha024_reunis_jurisdictional.*") if p.is_file()]
for f in files:
    entry = {"name": f.name, "bytes": f.stat().st_size, "sheets": []}
    if zipfile.is_zipfile(f):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(f, read_only=True, data_only=True)
            for ws in wb.worksheets:
                rows = ws.iter_rows(values_only=True)
                header = [str(v or "").strip() for v in next(rows, ())]
                sensitive = [i for i,h in enumerate(header) if re.search(r"nombre.*responsable|dni|documento|celular|tel[eé]fono|correo|email|contacto", h, re.I)]
                dates_idx = [i for i,h in enumerate(header) if re.search(r"fecha|date|mes|periodo|per[ií]odo|corte", h, re.I)]
                territory_idx = [i for i,h in enumerate(header) if re.search(r"disa|diresa|geresa|regi[oó]n|jurisdic|territorio", h, re.I) and i not in sensitive]
                count, dates, territories = 0, [], set()
                for row in rows:
                    if not any(v is not None and str(v).strip() for v in row):
                        continue
                    count += 1
                    for i in dates_idx:
                        if i < len(row) and row[i] is not None:
                            dates.append(row[i].isoformat() if isinstance(row[i], (date, datetime)) else str(row[i]).strip())
                    for i in territory_idx:
                        if i < len(row) and row[i] not in (None, ""):
                            territories.add(str(row[i]).strip())
                entry["sheets"].append({
                    "name": ws.title, "rows": count, "columns": len(header),
                    "date_fields": [header[i] for i in dates_idx],
                    "period_min": min(dates) if dates else None,
                    "period_max": max(dates) if dates else None,
                    "territory_fields": [header[i] for i in territory_idx],
                    "territories": sorted(territories),
                    "sensitive_columns_redacted": len(sensitive)
                })
            entry["format"] = "xlsx"
        except Exception as exc:
            entry["format"] = "xlsx-unparsed"
            entry["parse_error"] = str(exc)
    elif f.suffix.lower() == ".csv":
        try:
            with f.open("r", encoding="utf-8-sig", errors="replace", newline="") as stream:
                sample = stream.read(8192); stream.seek(0)
                try: dialect = csv.Sniffer().sniff(sample, delimiters=",;|\\t")
                except csv.Error: dialect = csv.excel
                rows = csv.reader(stream, dialect)
                header = [str(x).strip() for x in next(rows, [])]
                sensitive = [i for i,h in enumerate(header) if re.search(r"nombre.*responsable|dni|documento|celular|tel[eé]fono|correo|email|contacto", h, re.I)]
                dates_idx = [i for i,h in enumerate(header) if re.search(r"fecha|date|mes|periodo|per[ií]odo|corte", h, re.I)]
                territory_idx = [i for i,h in enumerate(header) if re.search(r"disa|diresa|geresa|regi[oó]n|jurisdic|territorio", h, re.I) and i not in sensitive]
                count, dates, territories = 0, [], set()
                for row in rows:
                    if not row: continue
                    count += 1
                    for i in dates_idx:
                        if i < len(row) and row[i].strip(): dates.append(row[i].strip())
                    for i in territory_idx:
                        if i < len(row) and row[i].strip(): territories.add(row[i].strip())
            entry["format"] = "csv"
            entry["sheets"].append({
                "name": "CSV", "rows": count, "columns": len(header),
                "date_fields": [header[i] for i in dates_idx],
                "period_min": min(dates) if dates else None,
                "period_max": max(dates) if dates else None,
                "territory_fields": [header[i] for i in territory_idx],
                "territories": sorted(territories),
                "sensitive_columns_redacted": len(sensitive)
            })
        except Exception as exc:
            entry["format"] = "csv-unparsed"
            entry["parse_error"] = str(exc)
    else:
        entry["format"] = "unsupported-not-parsed"
    result["files"].append(entry)
result["row_values_retained"] = False
result["personal_values_retained"] = False
result["status"] = "summary-inspected" if files else meta.get("status", "no-summarized-export-downloaded")
(root / "pha024_reunis_jurisdictional_summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
