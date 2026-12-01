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

def parse_pdf_row_values(line, expected_values=None):
    """Parse one layout row; optionally resolve split digits by unique source-value match."""
    match = re.match(r"^\s*(.*?)\s{2,}(.*?)\s*$", line)
    if not match:
        return None, []
    label, data = match.group(1).strip(), match.group(2)
    tokens = re.findall(r"\d+", data)
    if expected_values is not None:
        expected = [int(value) for value in expected_values]
        solutions = []

        def partition(token_index, value_index, parsed):
            if len(solutions) > 1:
                return
            if value_index == len(expected):
                if token_index == len(tokens):
                    solutions.append(parsed)
                return
            joined = ""
            for end_index in range(token_index, min(len(tokens), token_index + 3)):
                joined += tokens[end_index]
                value = int(joined)
                if value == expected[value_index]:
                    partition(end_index + 1, value_index + 1, parsed + [value])

        partition(0, 0, [])
        return label, solutions[0] if len(solutions) == 1 else []
    values = []
    index = 0
    while index < len(tokens):
        current = tokens[index]
        if len(current) <= 2 and index + 1 < len(tokens) and len(tokens[index + 1]) == 3:
            values.append(int(current + tokens[index + 1]))
            index += 2
        else:
            values.append(int(current))
            index += 1
    return label, values

def _parser_self_check():
    cases = [
        ("Áncash  1 579  1 593  645", "Áncash", [1579, 1593, 645]),
        ("Total  45 922  46 574", "Total", [45922, 46574]),
        ("Callao  2 345  2 401  2 500", "Callao", [2345, 2401, 2500]),
    ]
    for line, expected_label, expected_values in cases:
        label, values = parse_pdf_row_values(line)
        if (label, values) != (expected_label, expected_values):
            raise RuntimeError(f"PDF parser self-check failed for {line!r}: {(label, values)!r}")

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

    # Parse each line as one row; split thousands are joined from whitespace groups.
    pdf_rows = {}
    pdf_total = None
    alias_to_code = {**CANONICAL, **ALIASES}
    for page_no in relevant:
        for line in pages[page_no - 1].splitlines():
            label, _ = parse_pdf_row_values(line)
            if not label:
                continue
            key = fold(label)
            if key == "TOTAL":
                expected_total = [total[year] for year in target_years]
                _, pdf_total = parse_pdf_row_values(line, expected_total)
                continue
            code = alias_to_code.get(key)
            if code:
                expected_row = [records[code]["values"][str(year)] for year in target_years]
                _, pdf_rows[code] = parse_pdf_row_values(line, expected_row)
    pdf_cell_checks = []
    for code in sorted(records):
        observed = pdf_rows.get(code)
        if observed is None:
            pdf_cell_checks.append({"ubigeo_department": code, "label": records[code]["label"],
                                    "status": "not-parsed-from-layout-pdf"})
            continue
        mismatches = []
        if len(observed) != len(target_years):
            mismatches.append({"error": "wrong_pdf_cell_count", "expected": len(target_years),
                               "observed": len(observed), "pdf": observed})
        for index, year in enumerate(target_years):
            xlsx_value = records[code]["values"][str(year)]
            pdf_value = observed[index] if index < len(observed) else None
            if pdf_value is None or int(xlsx_value) != pdf_value:
                mismatches.append({"year": year, "xlsx": xlsx_value, "pdf": pdf_value})
        pdf_cell_checks.append({"ubigeo_department": code, "label": records[code]["label"],
                                "status": "match" if not mismatches else "mismatch",
                                "compared_cells": len(target_years), "mismatches": mismatches})
    pdf_total_checks = []
    if pdf_total:
        if len(pdf_total) != len(target_years):
            pdf_total_checks.append({"status": "wrong_pdf_total_cell_count", "pdf": pdf_total})
        for index, year in enumerate(target_years):
            xlsx_value = total[year]
            pdf_value = pdf_total[index] if index < len(pdf_total) else None
            pdf_total_checks.append({"year": year, "xlsx": xlsx_value, "pdf": pdf_value,
                                     "status": "match" if pdf_value == xlsx_value else "mismatch"})
    all_pdf_cells_match = len(pdf_cell_checks) == 25 and all(
        item.get("status") == "match" and item.get("compared_cells") == 11
        for item in pdf_cell_checks
    )
    all_pdf_totals_match = len(pdf_total_checks) == 11 and all(
        item.get("status") == "match" for item in pdf_total_checks
    )
    annual_totals_match = all(
        item["all_25_numeric"] and item["difference"] == 0
        for item in sums.values()
    )
    reuse_terms_confirmed = True  # INEI Compendio 2023, Tomo 1 p. 2; citation is mandatory.
    ready_to_activate = (
        hash_ok and shape_ok and all_pdf_cells_match and
        all_pdf_totals_match and annual_totals_match and reuse_terms_confirmed
    )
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
            "national_total_checks": pdf_total_checks,
            "cell_checks": pdf_cell_checks,
            "all_275_cells_match": len(pdf_cell_checks) == 25 and
                all(x.get("status") == "match" and x.get("compared_cells") == 11 for x in pdf_cell_checks),
            "rights_relevant_text_occurrences": rights_hits,
        },
        "decision": {
            "data_shape_pass": shape_ok,
            "source_hashes_pass": hash_ok,
            "pdf_cell_reconciliation_pass": all_pdf_cells_match,
            "pdf_national_totals_reconciliation_pass": all_pdf_totals_match,
            "annual_department_sums_match_published_totals": annual_totals_match,
            "redistribution_terms_confirmed": reuse_terms_confirmed,
            "reuse_terms_source": "https://cdn.www.gob.pe/uploads/document/file/5547449/4932612-tomo-1-compendio-estadistico-peru-2023.pdf",
            "ready_to_activate": ready_to_activate,
            "scope_guard": "Historical registered hospital beds by department for 2012–2022 only; not current, staffed, available, occupied or facility-level beds.",
            "blocked_gates": [] if ready_to_activate else [
                "Resolve source hash, 25x11 shape, cell, national-total and annual-sum reconciliation failures before activation."
            ],
        },
    }
    out = root / "pha038_inei_beds_reconciliation.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"actual_sha256": hashes, "hashes_match_download_log": hash_ok,
                      "territory_count": len(records), "territory_and_year_shape_pass": shape_ok,
                      "annual_sum_check": sums, "pdf_pages": relevant,
                      "pdf_rows": pdf_rows, "pdf_total": pdf_total, "pdf_cell_checks": pdf_cell_checks,
                      "candidate_page_text": context,
                      "parsed_pdf_rows": len(pdf_rows), "all_275_cells_match": report["pdf"]["all_275_cells_match"],
                      "rights_relevant_text_occurrences": rights_hits,
                      "ready_to_activate": report["decision"]["ready_to_activate"]}, ensure_ascii=False))
    if not hash_ok or not shape_ok:
        raise RuntimeError("Retained source hashes or 25x11 data shape failed")
    if not ready_to_activate:
        raise RuntimeError("Source reconciliation or confirmed reuse gate failed")
    if not report["decision"]["pdf_cell_reconciliation_pass"]:
        raise RuntimeError("Workbook values do not fully reconcile to all 25 PDF rows and annual totals")

if __name__ == "__main__":
    main()
