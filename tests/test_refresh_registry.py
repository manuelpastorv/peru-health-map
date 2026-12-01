import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("refresh", Path(__file__).resolve().parents[1] / "scripts" / "refresh_registry.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

HEADER = "COD_IPRESS;NOMBRE;DEPARTAMENTO;PROVINCIA;DISTRITO;ESTADO;CATEGORIA;LATITUD;LONGITUD\n"
ROW = "000001;Establecimiento prueba;LIMA;LIMA;LINCE;ACTIVO;I-3;-12.1;-77.1\n"

class RegistryTests(unittest.TestCase):
    def normalize(self, data):
        return m.normalize(data.encode(), "https://www.datosabiertos.gob.pe/sites/default/files/RENIPRESS_30-11-2026.csv", "2026-11-30", minimum=1, required_departments={"LIMA"})
    def test_success(self):
        x = self.normalize(HEADER + ROW)
        self.assertEqual(x["records"][0]["id"], "000001")
        self.assertEqual(x["quality"]["valid_coordinates"], 1)
        self.assertEqual(len(x["raw_sha256"]), 64)
    def test_blank_name_is_kept_with_explicit_fallback(self):
        x = self.normalize(HEADER + ROW.replace("Establecimiento prueba", ""))
        record = x["records"][0]
        self.assertEqual(record["id"], "000001")
        self.assertEqual(record["name"], "IPRESS sin nombre publicado (000001)")
        self.assertTrue(record["name_is_generated"])
        self.assertEqual(x["quality"]["generated_name_labels"], 1)
    def test_explicit_coordinate_axis_variant(self):
        x = self.normalize((HEADER + ROW).replace("LATITUD;", "COORDENADA LATITUD (Y);").replace("LONGITUD\n", "COORDENADA LONGITUD (X)\n"))
        self.assertEqual(x["records"][0]["lat"], -12.1)
        self.assertEqual(x["records"][0]["lng"], -77.1)
    def test_real_norte_este_headers_no_guessing(self):
        x = self.normalize((HEADER + ROW).replace("LATITUD;", "NORTE;").replace("LONGITUD\n", "ESTE\n"))
        self.assertEqual(x["records"][0]["lat"], -12.1)
        self.assertEqual(x["records"][0]["lng"], -77.1)
        y = self.normalize((HEADER + ROW).replace("LATITUD;", "NORTE;").replace("LONGITUD\n", "ESTE\n").replace("-12.1;-77.1", "8500000;300000"))
        self.assertIsNone(y["records"][0]["lat"])
        self.assertIsNone(y["records"][0]["lng"])
    def test_malformed_row_quarantined_only_within_bound(self):
        rows = "".join(ROW.replace("000001", str(i+1).zfill(6)) for i in range(1000))
        x = self.normalize(HEADER + rows + "bad;row\n")
        self.assertEqual(len(x["records"]), 1000)
        self.assertEqual(x["quality"]["source_rows"], 1001)
        self.assertEqual(x["quality"]["quarantined_rows"], [{"row": 1002, "reason": "field_count_mismatch"}])
        with self.assertRaises(ValueError):
            self.normalize(HEADER + ROW + "bad;row\n")
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            self.normalize(HEADER + ROW + ROW.replace("000001", "1"))
    def test_invalid_point_preserved(self):
        x = self.normalize(HEADER + ROW.replace("-12.1", "999"))
        self.assertIsNone(x["records"][0]["lat"])
        self.assertEqual(x["quality"]["missing_or_invalid_coordinates"], 1)
    def test_schema_fail_closed(self):
        with self.assertRaises(ValueError):
            self.normalize((HEADER + ROW).replace("COD_IPRESS", "UNKNOWN"))
    def test_small_snapshot_rejected(self):
        with self.assertRaises(ValueError):
            m.normalize((HEADER + ROW).encode(), m.CATALOG, "2026-11-30")
    def test_allowlist_and_date(self):
        with self.assertRaises(ValueError):
            m.trusted("https://evil.example/RENIPRESS_30-11-2026.csv")
        self.assertEqual(m.date_from_url("https://www.datosabiertos.gob.pe/sites/default/files/RENIPRESS_30-11-2026.csv"), "2026-11-30")
    def test_missing_territory_rejected(self):
        with self.assertRaises(ValueError):
            self.normalize(HEADER + ROW.replace(";LINCE;", ";;"))

if __name__ == "__main__":
    unittest.main()
