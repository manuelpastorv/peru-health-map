import unittest
from scripts.audit_map_accessibility_identity import MODES,WINDOWS,bbox_axes,rank_exact

class IdentityAuditTests(unittest.TestCase):
 def test_root_inventory_selects_exact_explorer_slug_not_accessibility_alias(self):
  records=[
   {"id":"Accessibility__202001_Global_Walking_Only_Travel_Time_To_Healthcare","title":"Walking healthcare travel time"},
   {"id":"Explorer__2020_walking_only_travel_time_to_healthcare","title":"Walking healthcare travel time"},
   {"id":"Explorer__2020_motorized_travel_time_to_healthcare","title":"Motorized healthcare travel time"},
  ]
  self.assertEqual(rank_exact(records,"walking_only"),[records[1]])
  self.assertEqual(rank_exact(records,"motorized"),[records[2]])
  self.assertEqual(rank_exact([], "walking_only"),[])
 def test_mode_and_tile_budget_are_two_by_two(self):
  self.assertEqual(len(MODES),2)
  self.assertEqual(len(WINDOWS),2)
  self.assertEqual(len(MODES)*len(WINDOWS)*2,8)
 def test_axes_must_explicitly_identify_lat_long_and_4326(self):
  self.assertEqual(bbox_axes({"envelopes":[{"crs":"http://www.opengis.net/def/crs/EPSG/0/4326","axis_labels":"Lat Long"}]}),{"lat":"Lat","lon":"Long","crs":"http://www.opengis.net/def/crs/EPSG/0/4326"})
  self.assertIsNone(bbox_axes({"envelopes":[{"crs":"EPSG:3857","axis_labels":"X Y"}]}))
if __name__=="__main__": unittest.main()
