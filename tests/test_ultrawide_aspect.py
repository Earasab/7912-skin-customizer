# -*- coding: utf-8 -*-
"""21:9 preview preset and ultrawide middle-percent calculations."""
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import skin_customizer as sc
from data import preview_pane


class UltrawideAspectTests(unittest.TestCase):
    def test_preview_dropdown_offers_21_9(self):
        self.assertEqual(
            preview_pane.PREVIEW_ASPECTS,
            ("16:9", "16:10", "4:3", "5:4", "5:3", "25:16", "21:9"),
        )
        self.assertIn("21:9", preview_pane.PREVIEW_ASPECTS)

    def test_21_9_preset_parses_to_the_exact_ratio(self):
        self.assertAlmostEqual(sc.parse_preview_aspect("21:9"), 21.0 / 9.0)

    def test_common_ultrawide_panels_are_labelled_21_9(self):
        for w, h in ((21, 9), (2560, 1080), (3440, 1440), (5120, 2160)):
            self.assertEqual(sc._aspect_label(w / float(h)), "21:9", (w, h))

    def test_middle_percent_width_uses_the_real_ultrawide_resolution(self):
        # A 2560x1080 panel is 64:27, not exactly 21:9. The label should say
        # 21:9, while the width formula must keep the real 2.37037 aspect.
        m = sc.score_percent_middle_metrics(
            str(REPO.parent), keys=4,
            stable_config={"width": 2560, "height": 1080},
        )
        self.assertEqual(m["aspect_label"], "21:9")
        self.assertAlmostEqual(m["aspect"], 2560 / 1080.0)
        self.assertEqual((m["width"], m["at2x_width"]), (2157, 4314))
        self.assertEqual((m["height"], m["at2x_height"]), (50, 100))

        exact = sc.score_percent_middle_metrics(
            str(REPO.parent), keys=4,
            stable_config={"width": 21, "height": 9},
        )
        self.assertEqual(exact["aspect_label"], "21:9")
        self.assertEqual((exact["width"], exact["at2x_width"]), (2107, 4214))

        wider = sc.score_percent_middle_metrics(
            str(REPO.parent), keys=4,
            stable_config={"width": 3440, "height": 1440},
        )
        self.assertEqual(wider["aspect_label"], "21:9")
        self.assertEqual((wider["width"], wider["at2x_width"]), (2181, 4362))

    def test_preview_label_accepts_the_21_9_family(self):
        from render.mania_skin_preview import SkinPreview
        for aspect in (21.0 / 9.0, 2560 / 1080.0, 3440 / 1440.0):
            self.assertEqual(SkinPreview(None, None, str(REPO.parent), aspect=aspect).aspect_label, "21:9")


if __name__ == "__main__":
    unittest.main()
