import unittest
from scripts.audit_census_insurance_xlsx import norm

class CensusInsuranceAuditTests(unittest.TestCase):
    def test_normalizes_headers_without_punctuation(self):
        self.assertEqual(norm("Código UBIGEO"), "codigoubigeo")
    def test_normalizes_accents_and_spaces_for_matching(self):
        self.assertEqual(norm("Población total"), "poblaciontotal")

if __name__ == "__main__":
    unittest.main()
