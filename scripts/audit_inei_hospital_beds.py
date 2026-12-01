#!/usr/bin/env python3
"""Bounded audit of INEI Compendio 2023 table 6.4; one XLSX and one PDF request."""
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

XLSX_URL = "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Compendio2023/cap06/cap06004.xlsx"
PDF_URL = "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Compendio2023/cap06/cap06.pdf"
DEPARTMENTS = {
    "AMAZONAS", "ANCASH", "APURIMAC", "AREQUIPA", "AYACUCHO", "CAJAMARCA",
    "CALLAO", "CUSCO", "HUANCAVELICA", "HUANUCO", "ICA", "JUNIN", "LA LIBERTAD",
    "LAMBAYEQUE", "LIMA", "LORETO", "MADRE DE DIOS", "MOQUEGUA", "PASCO", "PIURA",
    "PUNO", "SAN MARTIN", "TACNA", "TUMBES", "UCAYALI",
}

def download_once(url: str, output: Path) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "PeruHealthMap-PHA038/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        body = response.read()
        meta = {
            "requested_url": url,
            "final_url": response.geturl(),
            "http_status": response.status,
            "content_type": response.headers.get("Content-Type", ""),
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
        }
    if not body:
        raise RuntimeError(f"Empty response from {url}")
    output.write_bytes(body)
    return meta

def normalized(value):
    return re.sub(r"[^A-Z0-9]+", " ", str(value or "").upper()).strip()

def main():
    output_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "candidate")
    output_dir.mkdir(parents=True, exist_ok=True)
    xlsx_path = output_dir / "inei_compendio2023_cuadro_6_4_camas.xlsx"
    pdf_path = output_dir / "inei_compendio2023_capitulo_6_salud.pdf"

    sources = {
        "xlsx": download_once(XLSX_URL, xlsx_path),
        "pdf": download_once(PDF_URL, pdf_path),
    }

    try:
        from openpyxl import load_workbook
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Install openpyxl and pypdf before running audit") from exc

    workbook = load_workbook(xlsx_path, data_only=True, read_only=False)
    sheets = []
    all_values = []
    department_values = set()
    years_found = set()
    numeric_values = []
    for sheet in workbook.worksheets:
        rows = list(sheet.iter_rows(values_only=True))
        nonempty = [[str(v).strip() if v is not None else None for v in row]
                    for row in rows if any(v is not None for v in row)]
        sheets.append({
            "name": sheet.title,
            "max_row": sheet.max_row,
            "max_column": sheet.max_column,
            "merged_ranges": [str(rng) for rng in sheet.merged_cells.ranges],
            "preview": nonempty[:30],
        })
        for row in rows:
            for value in row:
                if value is None:
                    continue
                text = str(value).strip()
                all_values.append(text)
                key = normalized(text)
                if key in DEPARTMENTS:
                    department_values.add(key)
                if re.fullmatch(r"20(?:1[2-9]|2[0-2])", text):
                    years_found.add(int(text))
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    numeric_values.append(value)

    pdf = PdfReader(str(pdf_path))
    pdf_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    pdf_norm = normalized(pdf_text)
    pdf_digit_tokens = set(re.findall(r"(?<!\d)\d+(?:[.,]\d+)?(?!\d)", pdf_text))
    workbook_numeric_tokens = set()
    for value in numeric_values:
        token = f"{value:g}" if isinstance(value, float) else str(value)
        workbook_numeric_tokens.add(token.replace(",", ""))
    matched = sorted(token for token in workbook_numeric_tokens
                     if token in pdf_digit_tokens or token.replace(".", ",") in pdf_digit_tokens)
    unmatched = sorted(workbook_numeric_tokens - set(matched))
    title_present = "NUMERO DE CAMAS HOSPITALARIAS" in pdf_norm
    year_coverage = sorted(years_found)
    report = {
        "contract": "PHA-038",
        "sources": sources,
        "workbook": {
            "sheetnames": workbook.sheetnames,
            "sheets": sheets,
            "department_labels_found": sorted(department_values),
            "department_label_count": len(department_values),
            "years_found": year_coverage,
            "numeric_cell_count": len(numeric_values),
            "numeric_token_count": len(workbook_numeric_tokens),
        },
        "pdf": {
            "page_count": len(pdf.pages),
            "bed_table_title_found": title_present,
            "year_tokens_found": [year for year in range(2012, 2023)
                                  if str(year) in pdf_text],
            "numeric_token_count": len(pdf_digit_tokens),
        },
        "workbook_pdf_numeric_token_check": {
            "matched_distinct_tokens": len(matched),
            "unmatched_distinct_tokens": len(unmatched),
            "match_fraction": round(len(matched) / len(workbook_numeric_tokens), 6)
                              if workbook_numeric_tokens else 0,
            "unmatched_preview": unmatched[:100],
            "note": "Token presence is a screening check, not cell-by-cell row/column reconciliation.",
        },
        "decision": {
            "source_files_downloaded": True,
            "department_year_shape_candidate": len(department_values) == 25 and
                set(range(2012, 2023)).issubset(years_found),
            "pdf_title_found": title_present,
            "ready_to_activate": False,
            "blocked_gates": [
                "Confirm row/column semantics and reconcile totals/selected cells to PDF.",
                "Confirm exact UBIGEO mapping and whether Lima/Callao are separate.",
                "Confirm redistribution/reuse terms.",
            ],
        },
    }
    (output_dir / "pha038_inei_beds_source_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("sources", "workbook", "pdf",
                                             "workbook_pdf_numeric_token_check", "decision")},
                     ensure_ascii=False))
    if not title_present:
        raise RuntimeError("PDF does not contain expected hospital bed table title")
    if not workbook.sheetnames or not numeric_values:
        raise RuntimeError("Workbook has no identifiable worksheet/numeric observations")

if __name__ == "__main__":
    main()
