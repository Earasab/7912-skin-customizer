# -*- coding: utf-8 -*-
"""Pure tests for the switchable 4K lane layout (inside/outside default vs left/right)."""
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data import column_colors as cc
from data.ini_model import SkinIni

SAMPLE = """[General]
Name: Demo

[Mania]
Keys: 4
NoteImage0: rendered/left/mania-note1
NoteImage0H: rendered/left/mania-note1H
NoteImage0L: rendered/left/mania-note1L
NoteImage0T: tails/note1T
NoteImage1: rendered/left/mania-note1
NoteImage1H: rendered/left/mania-note1H
NoteImage1L: rendered/left/mania-note1L
NoteImage1T: tails/note1T
NoteImage2: rendered/left/mania-note2
NoteImage2H: rendered/left/mania-note2H
NoteImage2L: rendered/left/mania-note2L
NoteImage2T: tails/note2T
NoteImage3: rendered/left/mania-note2
NoteImage3H: rendered/left/mania-note2H
NoteImage3L: rendered/left/mania-note2L
NoteImage3T: tails/note2T
KeyImage0: ring-a
KeyImage1: ring-a
KeyImage2: ring-b
KeyImage3: ring-b
KeyImage0D: glow-a
KeyImage1D: glow-a
KeyImage2D: glow-b
KeyImage3D: glow-b
Colour1: 1,2,3,4
Colour2: 1,2,3,4
Colour3: 5,6,7,8
Colour4: 5,6,7,8
ColourLight1: 10,20,30,128
ColourLight2: 10,20,30,128
ColourLight3: 40,50,60,128
ColourLight4: 40,50,60,128
ColumnWidth: 70,70,70,70

[Mania]
Keys: 2
NoteImage0: left/note1
NoteImage1: left/note2
ColourLight1: 10,20,30,128
ColourLight2: 40,50,60,128
"""


class ColumnColors(unittest.TestCase):
    def test_default_is_inside_outside_and_left_right_is_opt_in(self):
        self.assertEqual(cc.pattern(4), ["1", "2", "2", "1"])
        self.assertEqual(cc.pattern(4, cc.LEFT_RIGHT), ["1", "1", "2", "2"])
        self.assertEqual(cc.pattern(4, cc.INSIDE_OUTSIDE), ["1", "2", "2", "1"])
        self.assertEqual(cc.pattern(4, "garbage"), ["1", "2", "2", "1"])
        self.assertEqual(cc.pattern(3), ["1", "S", "2"])
        self.assertEqual(cc.pattern(5), ["1", "2", "S", "2", "1"])
        self.assertEqual(cc.label(cc.LEFT_RIGHT, True), "左右分色")
        self.assertEqual(cc.label(cc.INSIDE_OUTSIDE, False), "Inside / Outside")

    def test_detects_note_image_pattern_then_lights_and_unknown(self):
        left = {"NoteImage%d" % i: n for i, n in enumerate(("mania-note1", "mania-note1", "mania-note2", "Custom/x/mania-note2"))}
        self.assertEqual(cc.mode_from_values(left), cc.LEFT_RIGHT)
        inside = {"NoteImage%d" % i: n for i, n in enumerate(("mania-note1", "mania-note2", "rendered/mania-note2", "mania-note1@2x"))}
        self.assertEqual(cc.mode_from_values(inside), cc.INSIDE_OUTSIDE)
        lights = {k: v for k, v in zip(("ColourLight1", "ColourLight2", "ColourLight3", "ColourLight4"), ("10,20,30,0", "40,50,60,0", "40,50,60,0", "10,20,30,0"))}
        self.assertEqual(cc.mode_from_values(lights), cc.INSIDE_OUTSIDE)
        self.assertIsNone(cc.mode_from_values({"NoteImage0": "ring-a", "NoteImage1": "ring-b", "NoteImage2": "ring-a", "NoteImage3": "ring-b"}))

    def test_toggle_swaps_lanes_two_and_four_and_round_trips_exactly(self):
        ini = SkinIni.parse(SAMPLE)
        original = ini.serialize()
        self.assertEqual(cc.mode_for_ini(ini), cc.LEFT_RIGHT)
        result = cc.toggle_ini(ini)
        self.assertTrue(result["ok"], result)
        self.assertEqual((result["before"], result["after"]), (cc.LEFT_RIGHT, cc.INSIDE_OUTSIDE))
        sec = ini.mania_for(4)
        self.assertEqual(cc.mode_from_values({"NoteImage%d" % i: sec.get("NoteImage%d" % i) for i in range(4)}), cc.INSIDE_OUTSIDE)
        for suffix in ("", "H", "L"):
            got = []
            for i in range(4):
                val = sec.get("NoteImage%d%s" % (i, suffix)).split("/")[-1]
                got.append("1" if val.startswith("mania-note1") else "2")
            self.assertEqual(got, ["1", "2", "2", "1"], suffix)
        self.assertEqual([sec.get("NoteImage%dT" % i) for i in range(4)], ["tails/note1T", "tails/note2T", "tails/note2T", "tails/note1T"])
        self.assertEqual([sec.get("KeyImage%d" % i) for i in range(4)], ["ring-a", "ring-b", "ring-b", "ring-a"])
        self.assertEqual([sec.get("KeyImage%dD" % i) for i in range(4)], ["glow-a", "glow-b", "glow-b", "glow-a"])
        self.assertEqual([sec.get("Colour%d" % i) for i in range(1, 5)], ["1,2,3,4", "5,6,7,8", "5,6,7,8", "1,2,3,4"])
        self.assertEqual([sec.get("ColourLight%d" % i) for i in range(1, 5)], ["10,20,30,128", "40,50,60,128", "40,50,60,128", "10,20,30,128"])
        self.assertEqual(cc.mode_for_ini(ini), cc.INSIDE_OUTSIDE)
        self.assertEqual([ini.mania_for(2).get("NoteImage%d" % i) for i in (0, 1)], ["left/note1", "left/note2"])
        self.assertEqual([ini.mania_for(2).get("ColourLight%d" % i) for i in (1, 2)], ["10,20,30,128", "40,50,60,128"])
        again = cc.toggle_ini(ini)
        self.assertTrue(again["ok"])
        self.assertEqual(again["after"], cc.LEFT_RIGHT)
        self.assertEqual(ini.serialize(), original)

    def test_unknown_or_missing_layout_is_refused_without_edits(self):
        ini = SkinIni.parse("[Mania]\nKeys: 4\nNoteImage0: a\nNoteImage1: b\nNoteImage2: a\nNoteImage3: b\n")
        before = ini.serialize()
        result = cc.toggle_ini(ini)
        self.assertFalse(result["ok"])
        self.assertIn("不是标准", result["error"])
        self.assertEqual(ini.serialize(), before)
        missing = cc.toggle_ini(SkinIni.parse("[Mania]\nKeys: 2\nColourLight1: 1,2,3,4\n"))
        self.assertFalse(missing["ok"])
        self.assertIn("没有找到", missing["error"])


if __name__ == "__main__":
    unittest.main()
