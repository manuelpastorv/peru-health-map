import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("audit_f5002_source", Path(__file__).parents[1] / "scripts" / "audit_f5002_source.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class F5002AuditTests(unittest.TestCase):
    def test_selects_f5002_resource_not_dictionary(self):
        packages = [{
            "title": "Data histórica del Registro de Camas diarias disponibles y ocupadas",
            "metadata_modified": "2026-09-15",
            "organization": {"title": "Superintendencia Nacional de Salud - SUSALUD"},
            "resources": [
                {"name": "Diccionario de datos - camas", "url": "https://example/dictionary.xlsx", "format": "XLSX"},
                {"name": "Data histórica del Registro de Camas diarias disponibles y ocupadas del formato F500.2 - V.2", "url": "https://example/beds.csv", "format": "CSV"}
            ]
        }]
        _, resource = MODULE.choose_resource(packages)
        self.assertEqual(resource["url"], "https://example/beds.csv")

    def test_reports_dates_facilities_and_ubigeos(self):
        summary = MODULE.summarize_rows(
            ["FECHA", "COD_IPRESS", "UBIGEO", "CAMAS DISPONIBLES"],
            [["2022-03-01", "100", "090101", "4"], ["2022-03-02", "100", "090102", "3"], ["2022-03-03", "200", "090101", "7"]]
        )
        self.assertEqual(summary["row_count"], 3)
        self.assertEqual(summary["observed_date_min"], "2022-03-01")
        self.assertEqual(summary["observed_date_max"], "2022-03-03")
        self.assertEqual(summary["unique_facility_codes"], 2)
        self.assertEqual(summary["unique_ubigeos"], 2)

if __name__ == "__main__":
    unittest.main()
