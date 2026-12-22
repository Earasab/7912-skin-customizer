# -*- coding: utf-8 -*-
"""Regressions for two effects observed in real osu! stable, not in the Tk preview."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from PIL import Image
from data import judge_outline as jo
from data import judge_rings as jr
from data import stage_light as sl
from data.ini_model import SkinIni


class OsuStableRuntimeTruth(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="osu-runtime-truth-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_hit_position_and_width_ignore_inline_comments(self):
        block = "[Mania]\nKeys: 4\nColumnWidth: 74,74,74,74 // 四轨\nHitPosition: 475 // 默认同 LightPosition；改这里它也同步。\n"
        self.assertEqual(jr.section_hit(block), 475.0)
        self.assertEqual(jr.section_widths(block, 4), [74.0, 74.0, 74.0, 74.0])
        self.assertEqual(jr.section_hit("[Mania]\nHitPosition: 413\n"), 413.0)
        self.assertEqual(jr.section_hit("[Mania]\nHitPosition: nope\n"), 402.0)

    def test_generated_shape_ends_at_stage_bottom_for_current_hit(self):
        source = self.root / "tap.png"
        im = Image.new("RGBA", (237, 214), (255, 255, 255, 0))
        for y in range(8, 207):
            for x in range(18, 219):
                im.putpixel((x, y), (255, 255, 255, 255))
        im.save(source)
        normal, glow, _sig = jo._shape_pair(str(source), 74.0, 475.0)
        # At W=74/HIT=475 the @2x canvas is 238x258 (even dimensions), exactly twice the 1x fallback.
        self.assertEqual(normal.size, (238, 258))
        self.assertEqual(glow.size, (238, 258))
        self.assertEqual(jr.half_image(normal).size, (119, 129))
        self.assertEqual(jr.half_image(glow).size, (119, 129))
        import numpy as np
        self.assertTrue(all(v == 0 or v == 255 for v in np.unique(np.asarray(jr.half_image(normal).getchannel("R")))))
        nb = normal.getchannel("A").getbbox()
        gb = glow.getchannel("A").getbbox()
        self.assertTrue(nb and gb)
        self.assertLessEqual(normal.height - nb[3], 20, "visible ring must reach the bottom of the hit line, not float above it")
        self.assertLessEqual(glow.height - gb[3], 20, "pressed halo must be included at the bottom")
        self.assertGreater(nb[1], 8, "top breathing room stays intact")

    def test_shape_cache_identity_uses_alpha_silhouette_not_tap_colour_path(self):
        a = Image.new("RGBA", (64, 48), (255, 0, 0, 0))
        b = Image.new("RGBA", (64, 48), (0, 0, 255, 0))
        c = Image.new("RGBA", (64, 48), (0, 255, 0, 0))
        for y in range(8, 40):
            for x in range(10, 54):
                a.putpixel((x, y), (255, 0, 0, 255))
                b.putpixel((x, y), (0, 0, 255, 255))
                c.putpixel((x, y), (0, 255, 0, 255))
        c.putpixel((10, 8), (0, 255, 0, 0))
        files = []
        for im in (a, b, c):
            p = self.root / ("tap-%d.png" % len(files)); im.save(p); files.append(p)
        ra = jo._shape_source_mask(str(files[0]), 40.0, 475.0)
        rb = jo._shape_source_mask(str(files[1]), 40.0, 475.0)
        rc = jo._shape_source_mask(str(files[2]), 40.0, 475.0)
        self.assertEqual(ra[4], rb[4], "tap1/tap2 with identical alpha must share one ring")
        self.assertNotEqual(ra[4], rc[4], "a real silhouette change must still generate a distinct ring")
        self.assertEqual(ra[4], jo._shape_pair(str(files[0]), 40.0, 475.0)[2])

    def _skin(self):
        baseline = Image.new("RGBA", (8, 8))
        for y in range(8):
            for x in range(8):
                baseline.putpixel((x, y), (255, 255, 255, 255 if y == 7 else 32 * y))
        self.baseline = self.root / "mania-stage-light-full.png"
        baseline.save(self.baseline)
        (self.root / "skin.ini").write_text(
            "[Mania]\nKeys: 4\nColourLight1: 10,20,30,0\nColourLight2: 40,50,60,0\nColourLight3: 40,50,60,0\nColourLight4: 10,20,30,0\nStageLight: mania-stage-light-full\n",
            encoding="utf-8")
        return hashlib.sha256(self.baseline.read_bytes()).hexdigest()

    def test_ring_mode_bakes_fully_transparent_texture_and_line_restores_opacity(self):
        baseline_hash = self._skin()
        result = sl.sync_for_judge_mode(str(self.root), "ring")
        self.assertEqual(result["alpha"], 0)
        baked = self.root / (sl.STAGE_LIGHT_IMAGE + ".png")
        with Image.open(baked) as im:
            rgba = im.convert("RGBA")
            self.assertEqual(rgba.getchannel("A").getextrema(), (0, 0))
            self.assertEqual(rgba.getpixel((0, 7)), (255, 255, 255, 0))
        ini = SkinIni.load(str(self.root / "skin.ini"))
        self.assertEqual(ini.mania_for(4).get("StageLight"), "mania-stage-light-baked")
        self.assertEqual([ini.mania_for(4).get("ColourLight%d" % i) for i in range(1, 5)],
                         ["10,20,30,255", "40,50,60,255", "40,50,60,255", "10,20,30,255"])
        self.assertAlmostEqual(sl.get_saved_opacity(str(self.root)), 0.5)
        self.assertEqual(sl.current_opacity(str(self.root)), 0.0)
        self.assertEqual(hashlib.sha256(self.baseline.read_bytes()).hexdigest(), baseline_hash)

        result = sl.sync_for_judge_mode(str(self.root), "line")
        self.assertEqual(result["alpha"], 128)
        with Image.open(baked) as im:
            self.assertEqual(im.convert("RGBA").getchannel("A").getextrema(), (0, 128))
        self.assertAlmostEqual(sl.current_opacity(str(self.root)), 128 / 255.0, places=3)
        raw = (self.root / "skin.ini").read_text(encoding="utf-8")
        self.assertIn("StageLight: mania-stage-light-baked", raw)
        self.assertNotIn("ColourLight1: 10,20,30,0", raw)
        self.assertEqual(hashlib.sha256(self.baseline.read_bytes()).hexdigest(), baseline_hash)

    def test_apply_stage_light_colours_and_baked_levels_stay_independent(self):
        baseline_hash = self._skin()
        colors = {"1": (11, 22, 33), "2": (44, 55, 66), "S": (77, 88, 99)}
        ring = sl.apply_stage_light(str(self.root), 0.5, colors, mode="ring")
        self.assertTrue(ring["ok"])
        with Image.open(self.root / (sl.STAGE_LIGHT_IMAGE + ".png")) as im:
            self.assertEqual(im.getchannel("A").getextrema(), (0, 0))
        ini = SkinIni.load(str(self.root / "skin.ini"))
        self.assertEqual([ini.mania_for(4).get("ColourLight%d" % i) for i in range(1, 5)],
                         ["11,22,33,255", "44,55,66,255", "44,55,66,255", "11,22,33,255"])
        line = sl.apply_stage_light(str(self.root), 1.0, colors, mode="line")
        self.assertEqual(line["alpha"], 255)
        with Image.open(self.root / (sl.STAGE_LIGHT_IMAGE + ".png")) as im:
            self.assertEqual(im.getchannel("A").getextrema(), (0, 255))
        self.assertAlmostEqual(sl.current_opacity(str(self.root)), 1.0)
        self.assertEqual(hashlib.sha256(self.baseline.read_bytes()).hexdigest(), baseline_hash)

    def test_missing_baseline_is_an_error_not_a_false_off(self):
        self._skin()
        self.baseline.unlink()
        with self.assertRaises(OSError):
            sl.sync_for_judge_mode(str(self.root), "ring")


if __name__ == "__main__":
    unittest.main()
