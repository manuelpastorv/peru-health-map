import unittest
from scripts.audit_map_accessibility_national import BBOX,MODES,department_geometries,coverage_url

class NationalAccessibilityTests(unittest.TestCase):
 def test_bbox_encloses_peru_and_is_1_over_120_grid_sized(self):
  self.assertEqual(BBOX,(-81.5,-18.5,-68.5,0.1))
  self.assertAlmostEqual((BBOX[2]-BBOX[0])*120,1560)
  self.assertAlmostEqual((BBOX[3]-BBOX[1])*120,2232)
 def test_exact_explorer_products_only(self):
  self.assertEqual([m["coverage_id"] for m in MODES],[
   "Explorer__2020_walking_only_travel_time_to_healthcare",
   "Explorer__2020_motorized_travel_time_to_healthcare"])
  self.assertNotIn("Accessibility",coverage_url(MODES[0]["coverage_id"]))
 def test_requires_25_department_polygons(self):
  with self.assertRaises(ValueError):
   department_geometries(b'{"type":"FeatureCollection","features":[]}')
if __name__=="__main__": unittest.main()
