import unittest

from scripts.inspect_inei_poverty import clean


class PovertySourceInspectorTests(unittest.TestCase):
    def test_clean_normalizes_whitespace_and_keeps_empty_as_none(self):
        self.assertEqual(clean("  Distrito\n  Huancavelica "), "Distrito Huancavelica")
        self.assertIsNone(clean(None))
        self.assertIsNone(clean("  "))

    def test_clean_bounds_cell_text(self):
        self.assertEqual(len(clean("x" * 200)), 160)


if __name__ == "__main__":
    unittest.main()
