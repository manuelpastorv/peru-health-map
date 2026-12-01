import unittest
from scripts.audit_map_accessibility_wms import BBOX,MODES,layer_styles,png_summary

class WmsAccessibilityTests(unittest.TestCase):
 def test_exact_layers_are_explorer_products(self):
  self.assertEqual([x["layer"] for x in MODES],[
   "Explorer:2020_walking_only_travel_time_to_healthcare",
   "Explorer:2020_motorized_travel_time_to_healthcare"])
 def test_capabilities_parser_finds_default_styles(self):
  xml=b'<WMS_Capabilities><Capability><Layer><Name>root</Name><Layer><Name>Explorer:walk</Name><Style><Name>default</Name></Style></Layer></Layer></Capability></WMS_Capabilities>'
  self.assertEqual(layer_styles(xml),{"root":[],"Explorer:walk":["default"]})
 def test_lima_bbox(self):
  self.assertEqual(BBOX,(-76,-13,-75,-12))
  self.assertAlmostEqual(BBOX[2]-BBOX[0],1)
 def test_png_rejects_non_png(self):
  with self.assertRaises(ValueError): png_summary(b"not a png")
if __name__=="__main__": unittest.main()
