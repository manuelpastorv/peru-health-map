import unittest
from urllib.parse import parse_qs, urlsplit

from scripts.audit_map_accessibility_wcs import (
    discover_healthcare_2019_coverages,
    looks_like_exception,
    make_url,
    spatial_axes_from_description,
)


class MapAccessibilityWcsTests(unittest.TestCase):
    def test_discovers_only_unambiguous_healthcare_2019_coverage(self):
        xml = b"""<wcs:Capabilities xmlns:wcs="http://www.opengis.net/wcs/2.0" xmlns:ows="http://www.opengis.net/ows/2.0">
          <wcs:Contents>
            <wcs:CoverageSummary><ows:Title>Accessibility to healthcare 2019</ows:Title><wcs:CoverageId>Accessibility__202001_healthcare_2019</wcs:CoverageId></wcs:CoverageSummary>
            <wcs:CoverageSummary><ows:Title>Accessibility to malaria 2019</ows:Title><wcs:CoverageId>Accessibility__202001_malaria_2019</wcs:CoverageId></wcs:CoverageSummary>
          </wcs:Contents>
        </wcs:Capabilities>"""
        self.assertEqual(discover_healthcare_2019_coverages(xml), [{
            "coverage_id": "Accessibility__202001_healthcare_2019",
            "title": "Accessibility to healthcare 2019",
        }])

    def test_does_not_guess_a_coverage_without_2019(self):
        xml = b"""<Capabilities><CoverageSummary><Title>Travel time to healthcare facilities</Title><CoverageId>Accessibility__latest_healthcare</CoverageId></CoverageSummary></Capabilities>"""
        self.assertEqual(discover_healthcare_2019_coverages(xml), [])

    def test_detects_ogc_exception_even_when_http_layer_succeeds(self):
        xml = b"""<ows:ExceptionReport xmlns:ows="http://www.opengis.net/ows/2.0"><ows:Exception exceptionCode="InvalidParameterValue"><ows:ExceptionText>unknown coverage</ows:ExceptionText></ows:Exception></ows:ExceptionReport>"""
        self.assertTrue(looks_like_exception(xml))
        self.assertEqual(discover_healthcare_2019_coverages(xml), [])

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
