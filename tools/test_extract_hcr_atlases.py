#!/usr/bin/env python3
"""Small regression tests for the XAPK atlas extractor."""
import unittest
from PIL import Image

from extract_hcr_atlases import rect, size_pair, restore_trimmed_canvas, plist_bool


class AtlasExtractorTests(unittest.TestCase):
    def test_rect_parses_cocos_string(self):
        self.assertEqual(rect("{{12, 34}, {56, 78}}"), (12, 34, 56, 78))

    def test_rect_parses_dictionary(self):
        self.assertEqual(rect({
            "origin": {"x": 3, "y": 4},
            "size": {"width": 15, "height": 16},
        }), (3, 4, 15, 16))

    def test_size_parses_cocos_string(self):
        self.assertEqual(size_pair("{120, 80}"), (120, 80))

    def test_boolean_string(self):
        self.assertFalse(plist_bool("false"))
        self.assertTrue(plist_bool("true"))

    def test_restores_trimmed_canvas(self):
        sprite = Image.new("RGBA", (2, 2), (255, 0, 0, 255))
        restored = restore_trimmed_canvas(sprite, {
            "spriteSourceSize": "{{1, 2}, {2, 2}}",
            "sourceSize": "{5, 6}",
        })
        self.assertEqual(restored.size, (5, 6))
        self.assertEqual(restored.getpixel((1, 2)), (255, 0, 0, 255))
        self.assertEqual(restored.getpixel((0, 0)), (0, 0, 0, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
