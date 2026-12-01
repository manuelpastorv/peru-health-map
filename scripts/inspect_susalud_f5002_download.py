import csv
import json
import re
import zipfile
from datetime import date, datetime
from pathlib import Path

root = Path("candidate")
meta_path = root / "pha021_susalud_catalog_search.json"
result = {"contract": "PHA-021", "source_requeried": False, "row_values_retained": False, "sheets": []}
if meta_path.exists():
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    result["source"] = {
        "search": meta.get("search"),
        "selected": meta.get("selected"),
        "package_show": meta.get("packageShow"),
        "resources": meta.get("resources", []),
        "reference_resources": meta.get("referenceResources", []),
        "selected_resource": meta.get("selectedResource"),
        "download": meta.get("download"),
        "error": meta.get("error")
    }
files = [p for p in root.glob("susalud_f5002_v2.*") if p.is_file()]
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
                sensitive_idx = [i for i, h in enumerate(header) if re.search(r"nombre|responsable|dni|documento|celular|tel[eé]fono|correo|email|personal|contacto", h, re.I)]
                date_idx = [i for i, h in enumerate(header) if re.search(r"fecha|date|corte", h, re.I)]
                ipress_idx = [i for i, h in enumerate(header) if re.search(r"ipress|c[oó]digo.*(?:establec|ipress)|cod.*ipress", h, re.I)]
                operational_idx = [i for i, h in enumerate(header) if re.search(r"cama|disponible|ocupad|operativ|servicio|zona|covid", h, re.I) and i not in sensitive_idx]
                count, min_date, max_date, facilities = 0, None, None, set()
                for row in iterator:
                    if not any(v is not None for v in row):
                        continue
                    count += 1
                    for i in date_idx:
                        if i < len(row) and row[i] is not None:
                            v = row[i].isoformat() if isinstance(row[i], (date, datetime)) else str(row[i]).strip()
                            if v:
                                min_date = v if min_date is None or v < min_date else min_date
                                max_date = v if max_date is None or v > max_date else max_date
                    for i in ipress_idx:
                        if i < len(row) and row[i] not in (None, ""):
                            facilities.add(str(row[i]).strip())
                result["sheets"].append({"name": ws.title, "rows": count, "columns": len(header), "date_fields": [header[i] for i in date_idx], "observed_date_min": min_date, "observed_date_max": max_date, "distinct_ipress": len(facilities) if ipress_idx else None, "capacity_fields": [header[i] for i in operational_idx], "sensitive_columns_redacted": len(sensitive_idx)})
            result["status"] = "xlsx-inspected"
        except Exception as exc:
            result["status"] = "xlsx-inspection-failed"
            result["parse_error"] = str(exc)
    else:
        with f.open("r", encoding="utf-8-sig", errors="replace", newline="") as stream:
            sample = stream.read(8192)
            stream.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;|\t")
            except csv.Error:
                dialect = csv.excel
            reader = csv.reader(stream, dialect)
            header = [str(x).strip() for x in next(reader, [])]
            sensitive_idx = [i for i, h in enumerate(header) if re.search(r"nombre|responsable|dni|documento|celular|tel[eé]fono|correo|email|personal|contacto", h, re.I)]
            date_idx = [i for i, h in enumerate(header) if re.search(r"fecha|date|corte", h, re.I)]
            ipress_idx = [i for i, h in enumerate(header) if re.search(r"ipress|c[oó]digo.*(?:establec|ipress)|cod.*ipress", h, re.I)]
            capacity_idx = [i for i, h in enumerate(header) if re.search(r"cama|disponible|ocupad|operativ|servicio|zona|covid", h, re.I) and i not in sensitive_idx]
            count, min_date, max_date, facilities = 0, None, None, set()
            for row in reader:
                if not row:
                    continue
                count += 1
                for i in date_idx:
                    if i < len(row) and row[i].strip():
                        v = row[i].strip()
                        min_date = v if min_date is None or v < min_date else min_date
                        max_date = v if max_date is None or v > max_date else max_date
                for i in ipress_idx:
                    if i < len(row) and row[i].strip():
                        facilities.add(row[i].strip())
            result["sheets"].append({"name": "CSV", "rows": count, "columns": len(header), "date_fields": [header[i] for i in date_idx], "observed_date_min": min_date, "observed_date_max": max_date, "distinct_ipress": len(facilities) if ipress_idx else None, "capacity_fields": [header[i] for i in capacity_idx], "sensitive_columns_redacted": len(sensitive_idx)})
            result["status"] = "csv-inspected"
(root / "pha021_susalud_data_summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
