# -*- coding: utf-8 -*-
"""Current release identifier follows PEP 440 and is exposed by the program."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import skin_customizer as sc
from data import diagnostics, i18n


class VersionTests(unittest.TestCase):
    def test_current_version_is_pep440_internal_b3_dev1(self):
        self.assertEqual(sc.__version__, "1.5.0b3.dev1")
        self.assertEqual(diagnostics._versions()["customizer"], "1.5.0b3.dev1")

    def test_window_title_shows_release_version_in_both_languages(self):
        key = "7912 Skin Customizer — 1.5.0b3.dev1"
        self.assertEqual(i18n.t(key), key)
        i18n.set_lang("zh")
        try:
            self.assertEqual(i18n.t(key), "7912 皮肤定制器 — 1.5.0b3.dev1")
        finally:
            i18n.set_lang("en")


if __name__ == "__main__":
    unittest.main(verbosity=2)
