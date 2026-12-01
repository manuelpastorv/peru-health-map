import unittest

from scripts.discover_census_api import script_urls_from_html


class CensusApiDiscoveryTests(unittest.TestCase):
    def test_script_urls_are_resolved_and_deduplicated(self):
        html = '<html><script src="/assets/app.js"></script><script src="chunk.js"></script><script src="/assets/app.js"></script></html>'
        self.assertEqual(
            script_urls_from_html(html, "https://censos2025.inei.gob.pe/page"),
            [
                "https://censos2025.inei.gob.pe/assets/app.js",
                "https://censos2025.inei.gob.pe/chunk.js",
            ],
        )

    def test_non_script_assets_are_ignored(self):
        self.assertEqual(
            script_urls_from_html('<link href="/app.css"><img src="x.png">', "https://example.test/"),
            [],
        )


if __name__ == "__main__":
    unittest.main()
