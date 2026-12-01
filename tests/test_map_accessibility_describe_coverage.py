import unittest

from scripts.audit_map_accessibility_describe_coverage import (
    COVERAGES,
    exception_reason,
    inventory,
    summarize_description,
)


class DescribeCoverageTests(unittest.TestCase):
    def test_contract_uses_only_exact_discovered_ids(self):
        self.assertEqual(
            [item["id"] for item in COVERAGES],
            [
                "Accessibility__202001_Global_Walking_Only_Travel_Time_To_Healthcare",
                "Accessibility__202001_Global_Motorized_Travel_Time_to_Healthcare",
            ],
        )

    def test_capabilities_inventory_matches_exact_coverage_id(self):
        xml = b"""<wcs:Capabilities xmlns:wcs="http://www.opengis.net/wcs/2.0" xmlns:ows="http://www.opengis.net/ows/2.0"><wcs:Contents><wcs:CoverageSummary><ows:Title>Walking</ows:Title><wcs:CoverageId>Accessibility__202001_Global_Walking_Only_Travel_Time_To_Healthcare</wcs:CoverageId></wcs:CoverageSummary></wcs:Contents></wcs:Capabilities>"""
        self.assertEqual(inventory(__import__("xml.etree.ElementTree", fromlist=["ElementTree"]).fromstring(xml))[0]["id"], COVERAGES[0]["id"])

    def test_describe_preserves_crs_axes_units_grid_and_range(self):
        xml = b"""<wcs:CoverageDescription xmlns:wcs="http://www.opengis.net/wcs/2.0" xmlns:ows="http://www.opengis.net/ows/2.0" xmlns:gml="http://www.opengis.net/gml/3.2"><wcs:CoverageId>Accessibility__202001_Global_Walking_Only_Travel_Time_To_Healthcare</wcs:CoverageId><ows:Title>Walking time</ows:Title><wcs:boundedBy><gml:Envelope srsName="urn:ogc:def:crs:OGC:1.3:CRS84" axisLabels="Long Lat" uomLabels="deg deg"><gml:lowerCorner>-81 -18</gml:lowerCorner><gml:upperCorner>-68 0</gml:upperCorner></gml:Envelope></wcs:boundedBy><wcs:domainSet><gml:RectifiedGrid><gml:limits><gml:GridEnvelope><gml:low>0 0</gml:low><gml:high>100 200</gml:high></gml:GridEnvelope></gml:limits><gml:origin><gml:Point><gml:pos>-81 0</gml:pos></gml:Point></gml:origin><gml:offsetVector>0.01 0</gml:offsetVector></gml:RectifiedGrid></wcs:domainSet><wcs:rangeType><swe:DataRecord xmlns:swe="http://www.opengis.net/swe/2.0"><swe:field name="travel_time"><swe:Quantity definition="urn:ogc:def:property:OGC:GridCoverage:value"><swe:uom code="minute"/><swe:nilValues><swe:NilValue reason="missing">-9999</swe:NilValue></swe:nilValues></swe:Quantity></swe:field></swe:DataRecord></wcs:rangeType></wcs:CoverageDescription>"""
        summary = summarize_description(__import__("xml.etree.ElementTree", fromlist=["ElementTree"]).fromstring(xml), COVERAGES[0]["id"])
        self.assertTrue(summary["expected_id_match"])
        self.assertEqual(summary["envelopes"][0]["axis_labels"], "Long Lat")
        self.assertEqual(summary["grids"][0]["high"], "100 200")
        self.assertTrue(summary["range_fields"])
        self.assertEqual(summary["license_status"], "not stated in this response")

    def test_detects_ogc_exception_document(self):
        xml = b"""<ows:ExceptionReport xmlns:ows="http://www.opengis.net/ows/2.0"><ows:Exception><ows:ExceptionText>invalid CoverageId</ows:ExceptionText></ows:Exception></ows:ExceptionReport>"""
        self.assertIn("invalid CoverageId", exception_reason(xml))


if __name__ == "__main__":
    unittest.main()
