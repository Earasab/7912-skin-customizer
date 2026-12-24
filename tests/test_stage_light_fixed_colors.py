# -*- coding: utf-8 -*-
"""Stage-light Tap colours follow applied fixed artwork as well as ordinary palettes."""
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data import note_studio as ns
from data import stage_light as sl
import skin_customizer as sc


class StageLightFixedArtColours(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="stage-fixed-colours-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fid = "fx_dark_test"
        render = self.root / ns.RENDER_DIR / self.fid
        render.mkdir(parents=True)
        pixels = {
            "1": [(255, 0, 0, 255), (0, 0, 255, 255)],
            "2": [(0, 255, 0, 255), (0, 255, 0, 64), (250, 250, 250, 0)],
            "S": [(255, 255, 255, 0), (255, 200, 100, 128)],
        }
        for typ, values in pixels.items():
            im = Image.new("RGBA", (len(values), 1))
            im.putdata(values)
            im.save(render / (ns.NOTE_BASE[typ] + ".png"))
        state = ns.load_state(str(self.root))
        state["fixed_schemes"].append({"id": self.fid, "name": "Dark Test", "kind": "fixed", "fixed": "external"})
        state["applied"] = {"tap": self.fid, "ln": self.fid, "files": []}
        ns.save_state(str(self.root), state)

    def test_visible_alpha_weighted_average_ignores_transparent_pixels(self):
        colors = sl.current_tap_colors(str(self.root))
        self.assertEqual(colors, {"1": (128, 0, 128), "2": (0, 255, 0), "S": (255, 200, 100)})
        self.assertEqual(sl.colors_from_palette({"colors": {}}), None)

    def test_applied_studio_palette_still_wins_over_fixed_artwork(self):
        state = ns.load_state(str(self.root))
        pal = ns.palette_by_id(state, "pastel")
        scheme = ns._make_scheme(str(self.root), "tap", ns.shape_by_name(state, "Tap- bold", "tap"), pal)
        state = ns.load_state(str(self.root))
        state["applied"] = {"tap": scheme["id"], "ln": scheme["id"], "files": []}
        ns.save_state(str(self.root), state)
        self.assertEqual(sl.current_tap_colors(str(self.root)), sl.colors_from_palette(pal))

    def test_judge_mode_sync_writes_artwork_colours_for_ring_and_line(self):
        baseline = Image.new("RGBA", (8, 8), (255, 255, 255, 255))
        baseline.save(self.root / (sl.STAGE_LIGHT_FULL + ".png"))
        (self.root / "skin.ini").write_text(
            "[Mania]\nKeys: 4\nColourLight1: 163,245,177,255\nColourLight2: 179,230,187,255\n"
            "ColourLight3: 179,230,187,255\nColourLight4: 163,245,177,255\nStageLight: mania-stage-light-full\n",
            encoding="utf-8")
        colors = {"1": (128, 0, 128), "2": (0, 255, 0), "S": (255, 200, 100)}
        expected = ["%d,%d,%d,255" % colors[str(typ)] for typ in sc._column_colors(4, None)]
        self.assertTrue(sl.applied_colours_need_sync(str(self.root)), "old leaf-green ini values are detected as stale")
        ring = sl.sync_for_judge_mode(str(self.root), "ring")
        self.assertFalse(sl.applied_colours_need_sync(str(self.root)), "sync marks the artwork colours as current")
        self.assertEqual(ring["alpha"], 0)
        ini = sl.SkinIni.load(str(self.root / "skin.ini"))
        sec = ini.mania_for(4)
        self.assertEqual([sec.get("ColourLight%d" % i) for i in range(1, 5)], expected)
        self.assertNotIn("163,245,177,255", [sec.get("ColourLight%d" % i) for i in range(1, 5)])
        with Image.open(self.root / (sl.STAGE_LIGHT_IMAGE + ".png")) as im:
            self.assertEqual(im.getchannel("A").getextrema(), (0, 0))
        line = sl.sync_for_judge_mode(str(self.root), "line")
        self.assertEqual(line["alpha"], 128)
        with Image.open(self.root / (sl.STAGE_LIGHT_IMAGE + ".png")) as im:
            self.assertEqual(im.getchannel("A").getextrema(), (128, 128))
        sec = sl.SkinIni.load(str(self.root / "skin.ini")).mania_for(4)
        self.assertEqual([sec.get("ColourLight%d" % i) for i in range(1, 5)], expected)

    def test_missing_or_fully_transparent_fixed_art_returns_no_colours(self):
        render = self.root / ns.RENDER_DIR / self.fid
        Image.new("RGBA", (2, 2), (255, 0, 0, 0)).save(render / "mania-note1.png")
        self.assertIsNone(sl.current_tap_colors(str(self.root)))
        (render / "mania-note1.png").unlink()
        self.assertIsNone(sl.current_tap_colors(str(self.root)))
        self.assertIsNone(sl.colors_from_fixed_art(str(self.root), self.fid))


if __name__ == "__main__":
    unittest.main(verbosity=2)
