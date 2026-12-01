import csv
import importlib.util
import io
import json
import zipfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("personnel", Path(__file__).resolve().parents[1] / "scripts" / "refresh_personnel.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

FIELDS = ["fecha_proc", "diresa", "red", "microred", "categoria", "cod_ipress", "eess", "profesion", "contrato", "edad", "sexo", "n_prof"]

def archive(rows):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=FIELDS, delimiter=";", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("Trama_PerSalud_Hisminsa.csv", out.getvalue().encode())
    return b.getvalue()

def row(code="0001", prof="MEDICO GENERAL", n="3", date="03/11/2026 10:24:27"):
    return dict(zip(FIELDS, [date, "LIMA", "RED A", "MICRORED A", "I-3", code, "CENTRO A", prof, "NOMBRADO", "30-59", "MUJER", n]))

REGISTRY = {"records": [{"id": "00000001", "department": "LIMA", "province": "LIMA", "district": "LINCE", "ubigeo": "150116", "lat": -12.1, "lng": -77.0}]}

class PersonnelTests(unittest.TestCase):
    def build(self, rows):
        return m.normalize(archive(rows), REGISTRY, min_rows=1, min_linked=1, min_match_rate=0.5, required_departments={"LIMA"})
    def test_aggregates_profession_by_ipress_and_preserves_unmatched_quality(self):
        x = self.build([row(), row(prof="OBSTETRA", n="2"), row(code="9999001", prof="ENFERMERA (O)", n="4")])
        self.assertEqual(x["quality"]["source_rows"], 3)
        self.assertEqual(x["quality"]["professionals_reported"], 9)
        self.assertEqual(x["quality"]["linked_facilities"], 1)
        self.assertEqual(x["quality"]["unlinked_facilities"], 1)
        self.assertEqual(x["quality"]["unmatched_rows"], 1)
        self.assertEqual(x["records"][0]["profession_counts"], {"MEDICO GENERAL": 3, "OBSTETRA": 2})
        self.assertEqual(x["unmatched"][0]["source_code"], "9999001")
        self.assertEqual(x["snapshot_date"], "2026-11-03")
        self.assertEqual(x["registry_snapshot_date"], None)
        self.assertEqual(len(x["raw_sha256"]), 64)
    def test_duplicate_source_dimensions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicada"):
            self.build([row(), row()])
    def test_multiple_dates_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "más de una fecha"):
            self.build([row(), row(prof="OBSTETRA", date="04/11/2026 10:24:27")])
    def test_bad_numeric_count_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "entero"):
            self.build([row(n="1.5")])
    def test_bad_zip_or_schema_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ZIP"):
            m.normalize(b"not a zip", REGISTRY, min_rows=1, min_linked=1, required_departments={"LIMA"})

if __name__ == "__main__":
    unittest.main()
