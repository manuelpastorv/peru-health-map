import unittest
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs,urlsplit
from scripts.audit_map_accessibility_diagnostic import CANDIDATES,CSW_BASE,is_exception,make_url,summarize_csw

class AccessibilityDiagnosticTests(unittest.TestCase):
 def test_csw_query_uses_catalog_root_not_workspace_wcs(self):
  url=make_url([("request","GetRecordById")],CSW_BASE)
  self.assertEqual(urlsplit(url).path,"/geoserver/ows")
 def test_exact_resource_and_coverage_ids(self):
  self.assertEqual(CANDIDATES[0]["csw_id"],"Explorer:2020_walking_only_travel_time_to_healthcare")
  self.assertEqual(CANDIDATES[0]["coverage_id"],"Accessibility__202001_Global_Walking_Only_Travel_Time_To_Healthcare")
  self.assertEqual(CANDIDATES[1]["csw_id"],"Explorer:2020_motorized_travel_time_to_healthcare")
  self.assertEqual(CANDIDATES[1]["coverage_id"],"Accessibility__202001_Global_Motorized_Travel_Time_to_Healthcare")
 def test_similar_csw_title_does_not_prove_exact_wcs_binding(self):
  xml=b"""<record><identifier>Explorer:2020_walking_only_travel_time_to_healthcare</identifier><title>Travel time in minutes</title><otherConstraints>CC BY 4.0</otherConstraints><URL>https://data.example/resource</URL></record>"""
  s=summarize_csw(ET.fromstring(xml),CANDIDATES[0]["csw_id"],CANDIDATES[0]["coverage_id"])
  self.assertFalse(s["exact_wcs_coverage_id_literal_present"])
  self.assertIn("otherConstraints",s["text_fields"])
  self.assertTrue(s["metadata_references"])
 def test_literal_wcs_id_is_explicit_binding_signal(self):
  xml=b"""<record><identifier>Accessibility__202001_Global_Motorized_Travel_Time_to_Healthcare</identifier></record>"""
  s=summarize_csw(ET.fromstring(xml),CANDIDATES[1]["csw_id"],CANDIDATES[1]["coverage_id"])
  self.assertTrue(s["exact_wcs_coverage_id_literal_present"])
 def test_exception_and_repeated_subsets(self):
  xml=b"""<ows:ExceptionReport xmlns:ows="http://www.opengis.net/ows/2.0"><ows:Exception><ows:ExceptionText>bad tile</ows:ExceptionText></ows:Exception></ows:ExceptionReport>"""
  self.assertIn("bad tile",is_exception(xml))
  url=make_url([("request","GetCoverage"),("subset","Lat(-13,-12)"),("subset","Long(-76,-75)")])
  self.assertEqual(parse_qs(urlsplit(url).query)["subset"],["Lat(-13,-12)","Long(-76,-75)"])

if __name__=="__main__": unittest.main()
