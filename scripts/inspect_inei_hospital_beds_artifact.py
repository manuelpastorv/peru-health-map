#!/usr/bin/env python3
"""Offline PHA-038 reconciliation of the retained official workbook and chapter PDF."""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

EXPECTED_HASHES = {
    "xlsx": "2b6e12f329ac666d35a64d0bee580d3bc84aabb145b297f8568716e72ab0d790",
    "pdf": "31e13f1791b35eb8e36cc46dd1ea5866c927afd81af635e3439f304451bdd8ad",
}
CANONICAL = {
    "AMAZONAS": "01", "ANCASH": "02", "APURIMAC": "03", "AREQUIPA": "04",
    "AYACUCHO": "05", "CAJAMARCA": "06", "CALLAO": "07", "CUSCO": "08",
    "HUANCAVELICA": "09", "HUANUCO": "10", "ICA": "11", "JUNIN": "12",
    "LA LIBERTAD": "13", "LAMBAYEQUE": "14", "LIMA": "15", "LORETO": "16",
    "MADRE DE DIOS": "17", "MOQUEGUA": "18", "PASCO": "19", "PIURA": "20",
    "PUNO": "21", "SAN MARTIN": "22", "TACNA": "23", "TUMBES": "24",
    "UCAYALI": "25",
}
ALIASES = {
    "PROV CONST DEL CALLAO": "07",
    "PROVINCIA CONSTITUCIONAL DEL CALLAO": "07",
    "LIMA 1": "15",
    "LIMA 1/": "15",
}

def fold(value):
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^A-Z0-9]+", " ", text.upper()).strip()

def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "candidate")
    xlsx = root / "inei_compendio2023_cuadro_6_4_camas.xlsx"
    pdf_path = root / "inei_compendio2023_capitulo_6_salud.pdf"
    hashes = {"xlsx": sha256(xlsx), "pdf": sha256(pdf_path)}
    hash_ok = hashes == EXPECTED_HASHES

    from openpyxl import load_workbook
    from pypdf import PdfReader
    workbook = load_workbook(xlsx, data_only=True)
    sheet = workbook["Cuadro 6.4"]
    target_years = list(range(2012, 2023))
    header_row = None
    years = {}
    for row_no in range(1, sheet.max_row + 1):
        candidate = {}
        for col in range(1, sheet.max_column + 1):
            value = sheet.cell(row_no, col).value
            match = re.search(r"20[0-9]{2}", str(value or "").strip())
            if match and int(match.group(0)) in range(2007, 2023):
                candidate[int(match.group(0))] = col
        if set(target_years).issubset(candidate):
            header_row, years = row_no, candidate
            break
    if header_row is None:
        raise RuntimeError("Could not identify a row containing all target year headers")
    if not set(target_years).issubset(years):
        raise RuntimeError("Workbook header row 2 is missing one or more target years")

    records, seen = {}, {}
    total = None
    source_note = []
    for row_no in range(header_row + 1, sheet.max_row + 1):
        label = sheet.cell(row_no, 1).value
        if label is None:
            continue
        label_text = str(label).strip()
        key = fold(label_text)
        if key == "TOTAL":
            total = {year: sheet.cell(row_no, years[year]).value for year in target_years}
            continue
        code = ALIASES.get(key) or CANONICAL.get(key)
        if code:
            if code in seen:
                raise RuntimeError(f"Duplicate territory code {code}: {seen[code]} and {label_text}")
            seen[code] = label_text
            records[code] = {
                "label": label_text,
                "values": {str(year): sheet.cell(row_no, years[year]).value for year in target_years},
            }
        elif "EL SECTOR ASI LO REMITE" in key or "NOTA" in key:
            source_note.append(label_text)

    expected_codes = {f"{i:02d}" for i in range(1, 26)}
    shape_ok = set(records) == expected_codes and total is not None
    sums = {}
    for year in target_years:
        values = [records[code]["values"][str(year)] for code in sorted(records)]
        numeric = [float(v) for v in values if isinstance(v, (int, float))]
        sums[str(year)] = {
            "sum_of_25_units": int(sum(numeric)) if len(numeric) == 25 else None,
            "published_total": total[year],
            "difference": int(sum(numeric) - total[year])
                         if len(numeric) == 25 and isinstance(total[year], (int, float)) else None,
            "all_25_numeric": len(numeric) == 25,
        }

    reader = PdfReader(str(pdf_path))
    pages = []
    relevant = []
    full_text = []
    for page_no, page in enumerate(reader.pages, start=1):
        text = page.extract_text(extraction_mode="layout") or ""
        pages.append(text)
        full_text.append(text)
        folded = fold(text)
        if "6 4" in folded and "CAMAS HOSPITALARIAS" in folded:
            relevant.append(page_no)
    # Some PDF extractors separate the table number and title across lines; retain wider search evidence.
    if not relevant:
        for page_no, text in enumerate(pages, start=1):
            folded = fold(text)
            if "CAMAS HOSPITALARIAS" in folded and ("2012 2022" in folded or "2012" in folded):
                relevant.append(page_no)
    text_all = "\n".join(full_text)
    context = []
    for page_no in relevant:
        lines = pages[page_no - 1].splitlines()
        context.append({"page": page_no, "text": "\n".join(lines[:45])[:10000]})

    # Use the actual year-column positions from the table heading; thousands are spaced in PDF layout.
    pdf_rows = {}
    pdf_total = None
    pdf_header_positions = None
    for page_no in relevant:
        lines = pages[page_no - 1].splitlines()
        header_line = next((line for line in lines
                            if "DEPARTAMENTO" in fold(line) and
                            all(str(year) in line for year in target_years)), None)
        if header_line:
            pdf_header_positions = [header_line.find(str(year)) for year in target_years]
            break
    if pdf_header_positions and all(pos >= 0 for pos in pdf_header_positions):
        centers = [pos + 2 for pos in pdf_header_positions]
        boundaries = [round(centers[0] - (centers[1] - centers[0]) / 2)]
        boundaries.extend(round((left + right) / 2) for left, right in zip(centers, centers[1:]))
        boundaries.append(round(centers[-1] + (centers[-1] - centers[-2]) / 2))
        aliases = sorted({**CANONICAL, **ALIASES}.items(), key=lambda item: len(item[0]), reverse=True)
        for page_no in relevant:
            for line in pages[page_no - 1].splitlines():
                key = fold(line)
                values = []
                for index in range(len(target_years)):
                    raw = line[boundaries[index]:boundaries[index + 1]]
                    digits = re.sub(r"[^0-9]", "", raw)
                    values.append(int(digits) if digits else None)
                if key.startswith("TOTAL"):
                    pdf_total = values
                    continue
                for alias, code in aliases:
                    if key.startswith(alias + " ") or key == alias:
                        pdf_rows[code] = values
                        break
    pdf_cell_checks = []
    for code in sorted(records):
        observed = pdf_rows.get(code)
        if observed is None:
            pdf_cell_checks.append({"ubigeo_department": code, "label": records[code]["label"],
                                    "status": "not-parsed-from-layout-pdf"})
            continue
        mismatches = []
        for index, year in enumerate(target_years):
            xlsx_value = records[code]["values"][str(year)]
            if index >= len(observed) or observed[index] is None or int(xlsx_value) != observed[index]:
                mismatches.append({"year": year, "xlsx": xlsx_value,
                                   "pdf": observed[index] if index < len(observed) else None})
        pdf_cell_checks.append({"ubigeo_department": code, "label": records[code]["label"],
                                "status": "match" if not mismatches else "mismatch",
                                "compared_cells": len(target_years), "mismatches": mismatches})
    pdf_total_checks = []
    if pdf_total:
        for index, year in enumerate(target_years):
            xlsx_value = total[year]
            pdf_value = pdf_total[index] if index < len(pdf_total) else None
            pdf_total_checks.append({"year": year, "xlsx": xlsx_value, "pdf": pdf_value,
                                     "status": "match" if pdf_value == xlsx_value else "mismatch"})

    normalized_all = fold(text_all)
    rights_terms = ["LICENCIA", "DERECHOS", "REPRODUCCION", "CITAR LA FUENTE",
                    "FUENTE: INEI", "FUENTE INEI"]
    rights_hits = {term: normalized_all.count(fold(term)) for term in rights_terms}
    report = {
        "contract": "PHA-038",
        "artifact_provenance": {
            "source_download_run_id": 46677498933,
            "artifact_id": 15504970197,
            "actual_sha256": hashes,
            "expected_sha256": EXPECTED_HASHES,
            "hashes_match_download_log": hash_ok,
            "source_urls": [
                "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Compendio2023/cap06/cap06004.xlsx",
                "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Compendio2023/cap06/cap06.pdf",
            ],
        },
        "workbook": {
            "sheet": sheet.title,
            "header_row": header_row,
            "years_available": sorted(years),
            "target_years": target_years,
            "territory_count": len(records),
            "territories": [{"ubigeo_department": code, **records[code]} for code in sorted(records)],
            "national_total": total,
            "source_notes": source_note,
            "territory_and_year_shape_pass": shape_ok,
            "annual_sum_check": sums,
        },
        "pdf": {
            "page_count": len(reader.pages),
            "candidate_pages": relevant,
            "layout_text_evidence": context,
            "parsed_department_rows": len(pdf_rows),
            "year_header_column_positions": pdf_header_positions,
            "national_total_checks": pdf_total_checks,
            "cell_checks": pdf_cell_checks,
            "all_275_cells_match": len(pdf_cell_checks) == 25 and
                all(x.get("status") == "match" and x.get("compared_cells") == 11 for x in pdf_cell_checks),
            "rights_relevant_text_occurrences": rights_hits,
        },
        "decision": {
            "data_shape_pass": shape_ok,
            "source_hashes_pass": hash_ok,
            "pdf_cell_reconciliation_pass": len(pdf_cell_checks) == 25 and
                all(x.get("status") == "match" for x in pdf_cell_checks),
            "redistribution_terms_confirmed": False,
            "ready_to_activate": False,
            "blocked_gates": [
                "Review PDF layout evidence and resolve all unmatched PDF cells.",
                "Confirm applicable reuse terms for the 2023 Compendio table before redistribution.",
                "Keep indicator historical and departmental; do not imply current, staffed, occupied, available or facility-level beds.",
            ],
        },
    }
    out = root / "pha038_inei_beds_reconciliation.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"actual_sha256": hashes, "hashes_match_download_log": hash_ok,
                      "territory_count": len(records), "territory_and_year_shape_pass": shape_ok,
                      "annual_sum_check": sums, "pdf_pages": relevant,
                      "pdf_rows": pdf_rows, "pdf_cell_checks": pdf_cell_checks,
                      "candidate_page_text": context,
                      "parsed_pdf_rows": len(pdf_rows), "all_275_cells_match": report["pdf"]["all_275_cells_match"],
                      "rights_relevant_text_occurrences": rights_hits,
                      "ready_to_activate": False}, ensure_ascii=False))
    if not hash_ok or not shape_ok:
        raise RuntimeError("Retained source hashes or 25x11 data shape failed")

if __name__ == "__main__":
    main()
