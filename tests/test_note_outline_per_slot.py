# -*- coding: utf-8 -*-
"""Custom Note designer outline colour/width applies per selected material; legacy shared palettes still work."""
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data import note_studio as ns


def _count_pure(im, which):
    data = im.convert("RGBA").tobytes()
    n = 0
    for i in range(0, len(data), 4):
        r, g, b, a = data[i:i + 4]
        if a < 200:
            continue
        if which == "red" and r > 235 and g < 20 and b < 20:
            n += 1
        elif which == "green" and g > 235 and r < 20 and b < 20:
            n += 1
        elif which == "blue" and b > 235 and r < 20 and g < 20:
            n += 1
    return n


class NoteOutlinePerSlot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="outline-per-slot-")
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name
        self.state = ns.load_state(self.root)
        self.tap = ns.shape_by_name(self.state, "Tap- bold", "tap")
        self.controls = {k: {"color": "#ffffff", "opacity": 100.0, "width": 100.0, "height": 50.0, "radius": 0.0}
                         for k in ns.COLOR_KEYS}
        self.colors = {k: "#ffffffff" for k in ns.COLOR_KEYS}

    def _maps(self, **widths):
        colors = {k: "#ffffff" for k in ns.COLOR_KEYS}
        pcts = {k: 0.0 for k in ns.COLOR_KEYS}
        for slot, (color, pct) in widths.items():
            colors[slot] = color; pcts[slot] = pct
        return colors, pcts

    def test_only_selected_tap_and_head_cells_receive_their_colour_and_width(self):
        colors, pcts = self._maps(**{"1": ("#ff0000", 8.0), "2": ("#0000ff", 0.0), "S": ("#00ff00", 0.0),
                                     "1H": ("#00ff00", 8.0), "2H": ("#0000ff", 4.0), "SH": ("#ff0000", 0.0)})
        pal = ns.palette_from_design(self.root, "Per Cell", self.controls, outline="#ff0000", outline_pct=8.0,
                                     outlines=colors, outline_pcts=pcts)
        one = ns.render_tap_image(self.tap, pal, "1", "tap")
        two = ns.render_tap_image(self.tap, pal, "2", "tap")
        s_im = ns.render_tap_image(self.tap, pal, "S", "tap")
        self.assertGreater(_count_pure(one, "red"), 100, "Tap 1 has its red stroke")
        self.assertEqual((_count_pure(two, "red"), _count_pure(two, "blue")), (0, 0), "Tap 2 width 0 is not outlined")
        self.assertEqual((_count_pure(s_im, "red"), _count_pure(s_im, "green")), (0, 0), "Tap S is not outlined")
        h1 = ns.render_tap_image(self.tap, pal, "1", "head")
        h2 = ns.render_tap_image(self.tap, pal, "2", "head")
        self.assertGreater(_count_pure(h1, "green"), 100, "H1 independently uses its green stroke")
        self.assertGreater(_count_pure(h2, "blue"), 100, "H2 independently uses its blue stroke")
        self.assertEqual(_count_pure(h2, "red"), 0, "Tap 1 red does not leak into another material")
        self.assertEqual(pal["outline_pcts"]["1"], 8.0)
        self.assertEqual(pal["outline_pcts"]["2"], 0.0)
        self.assertEqual(pal["outlines"]["1H"], "#00ff00")

    def test_saved_custom_tap_shape_keeps_per_slot_widths_for_palette_without_widths(self):
        _, pcts = self._maps(**{"1": ("#ffffff", 8.0), "2": ("#ffffff", 0.0), "1H": ("#ffffff", 6.0)})
        shape = ns.shape_from_tap_design(self.root, "Selective Tap", self.controls, outline_pct=8.0,
                                         outline_pcts=pcts)
        self.assertEqual(shape["outline_pcts"]["1"], 8.0)
        self.assertEqual(shape["outline_pcts"]["2"], 0.0)
        legacy_palette = {"colors": self.colors, "outline": "#ff0000"}
        one = ns.render_tap_image(shape, legacy_palette, "1", "tap")
        two = ns.render_tap_image(shape, legacy_palette, "2", "tap")
        h1 = ns.render_tap_image(shape, legacy_palette, "1", "head")
        self.assertGreater(_count_pure(one, "red"), 100)
        self.assertEqual(_count_pure(two, "red"), 0)
        self.assertGreater(_count_pure(h1, "red"), 100)
        self.assertEqual(ns.effective_outline_pct(shape, legacy_palette, "1"), 8.0)
        self.assertEqual(ns.effective_outline_pct(shape, legacy_palette, "2"), 0.0)

    def test_palette_and_shape_maps_survive_snapshots_update_and_legacy_api_stays_shared(self):
        colors, pcts = self._maps(**{"1": ("#123456", 5.0), "2": ("#abcdef", 2.0)})
        pal = ns.save_custom_palette(self.root, "Mapped", self.colors, outline="#123456", outline_pct=5.0,
                                     outlines=colors, outline_pcts=pcts)
        snap = ns.palette_paint_snapshot(pal)
        self.assertEqual(snap["outlines"]["2"], "#abcdef")
        self.assertEqual(snap["outline_pcts"], pcts)
        edited = ns.update_custom_palette(self.root, pal["id"], self.colors, outline="#abcdef", outline_pct=7.0,
                                          outlines={**colors, "2": "#abcdef"}, outline_pcts={**pcts, "1": 4.0})
        self.assertEqual((edited["outline_pcts"]["1"], edited["outline_pcts"]["2"]), (4.0, 2.0))
        self.assertEqual(edited["outlines"]["1"], "#123456")
        legacy = ns.update_custom_palette(self.root, pal["id"], self.colors, outline="#ff0000", outline_pct=3.0)
        self.assertEqual((legacy["outline"], legacy["outline_pct"]), ("#ff0000", 3.0))
        self.assertNotIn("outlines", legacy); self.assertNotIn("outline_pcts", legacy)
        one = ns.render_tap_image(self.tap, legacy, "1", "tap")
        two = ns.render_tap_image(self.tap, legacy, "2", "tap")
        self.assertGreater(_count_pure(one, "red"), 100)
        self.assertGreater(_count_pure(two, "red"), 100, "legacy API still saves a shared stroke")

    def test_both_shape_keeps_independent_head_widths(self):
        _, pcts = self._maps(**{"1": ("#ffffff", 9.0), "2H": ("#ffffff", 3.0)})
        shape = ns.shape_from_design(self.root, "Both", self.controls, include_head=True, outline_pct=9.0,
                                     outline_pcts=pcts)
        self.assertEqual(shape["outline_pcts"]["1"], 9.0)
        self.assertEqual(shape["outline_pcts"]["2H"], 3.0)
        self.assertEqual(shape["tap"]["outline_pcts"]["2H"], 3.0)
        self.assertEqual(shape["ln"]["outline_pcts"]["2H"], 3.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
