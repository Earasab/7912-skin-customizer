# -*- coding: utf-8 -*-
"""Mania Hit textures default to 75% maximum opacity; explicitly saved values stay intact."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import skin_customizer as sc
from data import tweaks as tw


class HitDefaultOpacity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hit-default-opacity-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fn = "mania-hit300.png"
        Image.new("RGBA", (4, 4), (255, 255, 255, 255)).save(self.root / self.fn)

    def _max_alpha(self, path=None):
        with Image.open(path or (self.root / self.fn)) as im:
            return im.convert("RGBA").getchannel("A").getextrema()[1]

    def test_new_hit_defaults_are_75_percent_white_and_unscaled(self):
        for key in tw.HIT_FILES:
            p = sc.TweaksTab._default_hit_params()
            self.assertEqual(p, {"color": "#ffffff", "alpha": 0.75, "scale": 100.0})
            self.assertTrue(sc.TweaksTab._is_default_hit(p), key)
        self.assertFalse(sc.TweaksTab._is_default_hit({"color": "#ffffff", "alpha": 1.0, "scale": 100.0}))

    def test_apply_hit_without_explicit_alpha_targets_max_191_and_restores_original(self):
        self.assertEqual(tw.apply_hit(str(self.root), "300", {}), 1)
        self.assertEqual(self._max_alpha(), 191)
        self.assertEqual(tw.restore_hit(str(self.root), "300"), 1)
        self.assertEqual(self._max_alpha(), 255)

    def test_explicit_old_100_percent_value_is_preserved_not_replaced_by_default(self):
        legacy = {"hit": {"300": {"color": "#ffffff", "alpha": 1.0, "scale": 100.0}}}
        tw.save_tweaks(str(self.root), legacy)
        tab = object.__new__(sc.TweaksTab)
        tab.app = SimpleNamespace(output_root=str(self.root))
        params = tab._load_params()
        self.assertEqual(params["hit"]["300"]["alpha"], 1.0)
        self.assertEqual(params["hit"]["200"]["alpha"], 0.75)
        self.assertFalse(sc.TweaksTab._is_default_hit(params["hit"]["300"]))
        self.assertTrue(sc.TweaksTab._is_default_hit(params["hit"]["200"]))
        tab._tp = params
        tab._save_params()
        saved = tw.load_tweaks(str(self.root)).get("hit") or {}
        self.assertEqual(list(saved), ["300"])
        self.assertEqual(saved["300"]["alpha"], 1.0)
        self.assertEqual(tw.apply_hit(str(self.root), "300", saved["300"]), 1)
        self.assertEqual(self._max_alpha(), 255)

    def test_weighted_alpha_uses_target_max_not_repeated_multiplication(self):
        # Semi-transparent source at max 128 is normalized to the requested target maximum.
        Image.new("RGBA", (4, 4), (255, 255, 255, 128)).save(self.root / self.fn, dpi=(96, 96))
        self.assertEqual(tw.apply_hit(str(self.root), "300", {"alpha": 0.75}), 1)
        self.assertEqual(self._max_alpha(), 191)
        self.assertEqual(tw.apply_hit(str(self.root), "300", {"alpha": 0.75}), 1)
        self.assertEqual(self._max_alpha(), 191)


if __name__ == "__main__":
    unittest.main(verbosity=2)
