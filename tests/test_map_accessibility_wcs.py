import unittest
from urllib.parse import parse_qs, urlsplit

from scripts.audit_map_accessibility_wcs import (
    broad_healthcare_access_candidates,
    coverage_inventory,
    looks_like_exception,
    make_url,
    spatial_axes_from_description,
)


class MapAccessibilityWcsTests(unittest.TestCase):
    def test_inventory_preserves_full_summary_and_broad_candidate(self):
        xml = b"""<wcs:Capabilities xmlns:wcs="http://www.opengis.net/wcs/2.0" xmlns:ows="http://www.opengis.net/ows/2.0">
          <wcs:Contents>
            <wcs:CoverageSummary><ows:Title>Accessibility surface</ows:Title><ows:Abstract>Modelled travel time to the nearest hospital in nominal year 2019.</ows:Abstract><wcs:CoverageId>Accessibility__202001_healthcare_surface</wcs:CoverageId></wcs:CoverageSummary>
            <wcs:CoverageSummary><ows:Title>Accessibility to malaria 2019</ows:Title><wcs:CoverageId>Accessibility__202001_malaria_2019</wcs:CoverageId></wcs:CoverageSummary>
          </wcs:Contents>
        </wcs:Capabilities>"""
        inventory = coverage_inventory(xml)
        self.assertEqual(inventory["root_local_name"], "Capabilities")
        self.assertEqual(inventory["coverage_count"], 2)
        self.assertEqual(inventory["coverages"][0]["coverage_id"], "Accessibility__202001_healthcare_surface")
        hits = broad_healthcare_access_candidates(inventory["coverages"])
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["year_mentions"], ["2019"])

    def test_supports_wcs_11_offering_brief_identifier(self):
        xml = b"""<wcs:Capabilities xmlns:wcs="http://www.opengis.net/wcs/1.1.1" xmlns:ows="http://www.opengis.net/ows/1.1">
          <wcs:Contents><wcs:CoverageOfferingBrief><ows:Title>Healthcare travel time</ows:Title><ows:Abstract>Access to clinics</ows:Abstract><ows:Identifier>Accessibility__legacy_healthcare</ows:Identifier></wcs:CoverageOfferingBrief></wcs:Contents>
        </wcs:Capabilities>"""
        inventory = coverage_inventory(xml)
        self.assertEqual(inventory["coverage_count"], 1)
        self.assertEqual(inventory["coverages"][0]["coverage_id"], "Accessibility__legacy_healthcare")

    def test_detects_ogc_exception_even_when_http_layer_succeeds(self):
        xml = b"""<ows:ExceptionReport xmlns:ows="http://www.opengis.net/ows/2.0"><ows:Exception exceptionCode="InvalidParameterValue"><ows:ExceptionText>unknown coverage</ows:ExceptionText></ows:Exception></ows:ExceptionReport>"""
        self.assertTrue(looks_like_exception(xml))

    def test_reads_axis_labels_without_assuming_epsg4326_order(self):
        xml = b"""<CoverageDescription><domainSet><Envelope srsName="urn:ogc:def:crs:OGC:1.3:CRS84" axisLabels="Lat Long"><lowerCorner>-18 -81</lowerCorner><upperCorner>0 -68</upperCorner></Envelope></domainSet></CoverageDescription>"""
        self.assertEqual(spatial_axes_from_description(xml), {
            "longitude": "Long", "latitude": "Lat", "axis_labels": "Lat Long"
        })

    def test_encodes_repeated_subset_parameters(self):
        url = make_url([("request", "GetCoverage"), ("subset", "Long(-76.0,-75.0)"), ("subset", "Lat(-13.0,-12.0)")])
        self.assertEqual(parse_qs(urlsplit(url).query)["subset"], ["Long(-76.0,-75.0)", "Lat(-13.0,-12.0)"])


if __name__ == "__main__":
    unittest.main()
