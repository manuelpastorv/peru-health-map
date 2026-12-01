import csv
import json
import re
import zipfile
from datetime import date, datetime
from pathlib import Path

root = Path("candidate")
meta_path = root / "pha023_digemid_report_audit.json"
result = {"contract": "PHA-023", "row_values_retained": False, "personal_values_retained": False, "files": []}
meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
result["source"] = {
    "reportPage": meta.get("reportPage"),
    "heading": meta.get("heading"),
    "resourceCount": meta.get("resourceCount"),
    "status": meta.get("status"),
    "error": meta.get("error")
}

def inspect_rows(rows, sheet_name, file_item):
    header = [str(v or "").strip() for v in next(rows, ())]
    sensitive = [i for i, h in enumerate(header) if re.search(r"nombre|responsable|dni|documento|celular|tel[eé]fono|correo|email|personal|contacto", h, re.I)]
    date_idx = [i for i, h in enumerate(header) if re.search(r"fecha|date|mes|periodo|per[ií]odo|corte", h, re.I)]
    jurisdiction_idx = [i for i, h in enumerate(header) if re.search(r"disa|diresa|geresa|regi[oó]n|jurisdic|unidad ejecutora", h, re.I) and i not in sensitive]
    product_idx = [i for i, h in enumerate(header) if re.search(r"c[oó]digo.*(?:producto|sismed|medicamento)|producto farmac[eé]utico", h, re.I) and i not in sensitive]
    indicator_fields = [header[i] for i, h in enumerate(header) if re.search(r"disponib|abastec|stock|desabast|porcent|%|medicamento|producto", h, re.I) and i not in sensitive]
    rows_count, dates, jurisdictions, products = 0, [], set(), set()
    for row in rows:
        if not any(v is not None and str(v).strip() for v in row):
            continue
        rows_count += 1
        for i in date_idx:
            if i < len(row) and row[i] is not None:
                value = row[i].isoformat() if isinstance(row[i], (date, datetime)) else str(row[i]).strip()
                if value:
                    dates.append(value)
        for i in jurisdiction_idx:
            if i < len(row) and row[i] not in (None, ""):
                jurisdictions.add(str(row[i]).strip())
        for i in product_idx:
            if i < len(row) and row[i] not in (None, ""):
                products.add(str(row[i]).strip())
    return {
        "name": sheet_name,
        "rows": rows_count,
        "columns": len(header),
        "date_fields": [header[i] for i in date_idx],
        "observed_period_min": min(dates) if dates else None,
        "observed_period_max": max(dates) if dates else None,
        "jurisdiction_fields": [header[i] for i in jurisdiction_idx],
        "distinct_jurisdictions": len(jurisdictions) if jurisdiction_idx else None,
        "product_code_fields": [header[i] for i in product_idx],
        "distinct_product_codes": len(products) if product_idx else None,
        "indicator_fields": indicator_fields,
        "sensitive_columns_redacted": len(sensitive),
        "source_jurisdiction_label": file_item.get("row")
    }

source_files = [p for p in root.glob("pha023_digemid_*.*") if p.is_file() and p.name not in {"pha023_digemid_report_audit.json", "pha023_digemid_summary.json"}]
for f in source_files:
    item = next((x for x in meta.get("files", []) if x.get("fileName") == str(f)), {})
    entry = {"name": f.name, "bytes": f.stat().st_size, "sha256": item.get("sha256"), "contentType": item.get("contentType"), "sheets": []}
    if zipfile.is_zipfile(f):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(f, read_only=True, data_only=True)
            for ws in wb.worksheets:
                entry["sheets"].append(inspect_rows(ws.iter_rows(values_only=True), ws.title, item))
            entry["format"] = "xlsx"
        except Exception as exc:
            entry["format"] = "zip-unparsed"
            entry["parse_error"] = str(exc)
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
                entry["sheets"].append(inspect_rows(reader, "CSV", item))
            entry["format"] = "csv"
        except Exception as exc:
            entry["format"] = "csv-unparsed"
            entry["parse_error"] = str(exc)
    elif f.suffix.lower() == ".pdf":
        entry["format"] = "pdf-metadata-only"
        entry["page_count"] = None
        entry["notes"] = "Raw PDF not retained in artifact; no row values extracted."
    else:
        entry["format"] = "unsupported"
    result["files"].append(entry)

result["downloaded_file_count"] = len(source_files)
result["source_jurisdictions"] = sorted({str(x.get("row", "")).strip() for x in meta.get("files", []) if x.get("downloaded") and x.get("row")})
result["status"] = "metadata-inspected" if source_files else meta.get("status", "no-report-file-downloaded")
(root / "pha023_digemid_summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
