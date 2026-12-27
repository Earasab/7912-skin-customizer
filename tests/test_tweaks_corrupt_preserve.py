# -*- coding: utf-8 -*-
"""A malformed tweaks.json is preserved before save_tweaks() replaces it."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import tweaks as tw


class TweaksCorruptPreserve(unittest.TestCase):
    def test_corrupt_file_is_quarantined_before_first_save(self):
        with tempfile.TemporaryDirectory(prefix="tweaks-corrupt-") as td:
            root = Path(td)
            p = root / "tweaks.json"
            broken = '{"note_studio": {"custom_palettes": {"mine": {"name": "My palette"}}}, "cut": '
            p.write_text(broken, encoding="utf-8")
            self.assertEqual(tw.load_tweaks(str(root)), {})

            tw.save_tweaks(str(root), {"new": True})

            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), {"new": True})
            copies = list(root.glob("tweaks.corrupt-*.json"))
            self.assertEqual(len(copies), 1)
            self.assertEqual(copies[0].read_text(encoding="utf-8"), broken)

    def test_valid_file_save_creates_no_extra_copy(self):
        with tempfile.TemporaryDirectory(prefix="tweaks-valid-") as td:
            root = Path(td)
            p = root / "tweaks.json"
            p.write_text('{"old": true}', encoding="utf-8")
            tw.save_tweaks(str(root), {"new": True})
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), {"new": True})
            self.assertEqual(list(root.glob("tweaks.corrupt-*.json")), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
