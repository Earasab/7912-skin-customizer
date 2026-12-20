# -*- coding: utf-8 -*-
"""Synthetic regressions for the audit fixes after v1.5_dev9 (no real skin access)."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import skin_customizer as sc
from data import tweaks as tw
from data.backup import SnapshotStore
from data.commands import NOTE_LAYOUT


def write(path, text):
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


class Dev9Regressions(unittest.TestCase):
    def test_note_layout_matches_writer_for_every_key_count(self):
        for keys in range(1, 19):
            self.assertEqual([str(c) for c in sc._column_colors(keys)], NOTE_LAYOUT[keys], keys)

    def test_rewrite_keeps_tails_including_custom_tints(self):
        with tempfile.TemporaryDirectory(prefix="dev9-tails-") as td:
            root = Path(td)
            notes = root / "Assets" / "Notes" / "Pastel Palette"
            (notes / "Tap- bold").mkdir(parents=True)
            (notes / "LN- nail").mkdir(parents=True)
            tails = ["Assets/Notes/mine/tail0.png", "Custom/notes/sid/tail1", "tail-two.png", ""]
            tail_lines = ["   NoteImage%dT: %s" % (i, v) for i, v in enumerate(tails[:3])]
            body = ["[General]", "Name: synthetic", "", "[Mania]", "Keys: 4", "ColumnWidth: 74,74,74,74",
                    "NoteImage0: old/0", "NoteImage0L: old/0L", tail_lines[0],
                    "NoteImage1: old/1", tail_lines[1],
                    "NoteImage2: old/2", tail_lines[2], "NoteImage3: old/3", "", "// Colours //"]
            write(root / "skin.ini", "\n".join(body) + "\n")
            for keep in (False, True):
                before = (root / "skin.ini").read_text(encoding="utf-8")
                old_tail_lines = [l for l in before.splitlines() if "T: " in l]
                result = sc.rewrite_notes(str(root), "Pastel Palette", "Tap- bold", "LN- nail",
                                          head_mode="preserve", keep_custom=keep)
                self.assertTrue(result["ok"])
                after = (root / "skin.ini").read_text(encoding="utf-8").splitlines()
                self.assertEqual([l for l in after if "T:" in l], old_tail_lines)
                self.assertEqual(len([l for l in after if l.strip().startswith("NoteImage") and l.strip().split(":")[0].endswith("L")]), 4)

    def test_width_rule_keeps_10k_tails_when_toggling_4_plus_6(self):
        with tempfile.TemporaryDirectory(prefix="dev9-tailtoggle-") as td:
            root = Path(td)
            for sub in ("Pastel Palette/Tap- bold", "Pastel Palette/LN- nail", "Pastel Palette/4+6K"):
                (root / "Assets" / "Notes" / sub).mkdir(parents=True)
            lines = ["[General]", "Name: synthetic", "", "[Mania]", "Keys: 10", "ColumnWidth: 20,20,20,20,20,20,20,20,20,20",
                     "ColumnStart: 100"]
            for i in range(10):
                lines += ["NoteImage%d: old/%d" % (i, i), "NoteImage%dT: Assets/tails/t%d.png // keep %d" % (i, i, i)]
            write(root / "skin.ini", "\n".join(lines) + "\n")
            expected = ["NoteImage%dT: Assets/tails/t%d.png // keep %d" % (i, i, i) for i in range(10)]
            self.assertTrue(sc.apply_width_rule(str(root), "playfield", four_six=True)["ok"])
            text = (root / "skin.ini").read_text(encoding="utf-8")
            self.assertIn("mania-note11", text)
            self.assertEqual([l.strip() for l in text.splitlines() if l.strip().startswith("NoteImage") and "T:" in l], expected)
            self.assertTrue(sc.apply_width_rule(str(root), "playfield", four_six=False)["ok"])
            text = (root / "skin.ini").read_text(encoding="utf-8")
            self.assertNotIn("mania-note11", text)
            self.assertEqual([l.strip() for l in text.splitlines() if l.strip().startswith("NoteImage") and "T:" in l], expected)

    def test_score_percent_without_hd_source_removes_stale_at2x(self):
        with tempfile.TemporaryDirectory(prefix="dev9-scorepair-") as td:
            root = Path(td) / "skin"
            src = Path(td) / "src"
            root.mkdir()
            src.mkdir()
            for name, color in (("score-percent.png", "red"), ("score-percent@2x.png", "red")):
                Image.new("RGBA", (10, 10), color).save(root / name)
            Image.new("RGBA", (48, 50), "blue").save(src / "score-percent.png")
            info = sc.apply_score_percent(str(root), {"name": "default", "file": str(src / "score-percent.png")})
            self.assertIn("score-percent@2x.png", info["deleted"])
            self.assertFalse((root / "score-percent@2x.png").exists())
            self.assertEqual(Image.open(root / "score-percent.png").size, (48, 50))
            Image.new("RGBA", (96, 100), "green").save(src / "score-percent@2x.png")
            info = sc.apply_score_percent(str(root), {"name": "default", "file": str(src / "score-percent.png")})
            self.assertEqual(info["written"], ["score-percent.png", "score-percent@2x.png"])
            self.assertEqual(Image.open(root / "score-percent@2x.png").size, (96, 100))

    def test_corrupt_snapshot_copy_is_rejected_before_any_write(self):
        with tempfile.TemporaryDirectory(prefix="dev9-backup-") as td:
            root = Path(td) / "skin"
            root.mkdir()
            write(root / "skin.ini", "original\n")
            write(root / "keep.txt", "keep\n")
            state = Path(td) / "state.json"
            write(state, '{"v": 1}\n')
            store = SnapshotStore(str(Path(td) / "backup"), str(state))
            store.capture(str(root), "op", "synthetic")
            write(root / "skin.ini", "modified\n")
            self.assertIsNotNone(store.commit(str(root)))
            write(root / "skin.ini", "current\n")
            snap_ini = Path(store.files_dir) / "skin.ini"
            snap_ini.write_text("ORIGINAL\n", encoding="utf-8")
            self.assertEqual(store.corrupt_copies(), ["skin.ini"])
            with self.assertRaises(ValueError):
                store.restore(str(root))
            self.assertEqual((root / "skin.ini").read_text(encoding="utf-8"), "current\n")
            snap_ini.write_text("original\n", encoding="utf-8")
            (Path(store.latest_dir) / "state.json").write_text('{"v": 2}\n', encoding="utf-8")
            self.assertEqual(store.corrupt_copies(), ["state.json"])
            with self.assertRaises(ValueError):
                store.restore(str(root))
            self.assertEqual((root / "skin.ini").read_text(encoding="utf-8"), "current\n")

    def test_ring_roundtrip_preserves_unmanaged_key_images(self):
        with tempfile.TemporaryDirectory(prefix="dev9-keyimages-") as td:
            root = Path(td)
            owned = ["   KeyImage0: Custom/keys/mine", "   KeyImage0D: Custom/keys/mine-pressed",
                     "   KeyImage2: Assets/alt/bar // hand-edited"]
            body = "[General]\nName: synthetic\n\n[Mania]\nKeys: 4\nColumnWidth: 74,74,74,74\n"
            body += "ColumnStart: 178\nHitPosition: 475\nKeysUnderNotes: 1\nStageHint: Assets/JudgementLine/mania-stage-hint\n"
            body += "\n".join(owned) + "\n"
            write(root / "skin.ini", body)
            generated = {"columns": {0: ["Custom/JudgementLine/test-base"] * 4}, "generated": [], "reused": [], "circle_ball": True}
            with mock.patch.object(sc._jo, "ensure_outline_assets", return_value=generated), \
                    mock.patch.object(sc._sl, "sync_for_judge_mode", return_value={"written": []}):
                self.assertTrue(sc.apply_judge_style(str(root), "ring")["ok"])
                ring_text = (root / "skin.ini").read_text(encoding="utf-8")
                self.assertIn(sc.JUDGE_RING_START, ring_text)
                self.assertEqual(sc._ring_saved_keys(ring_text), owned)
                active = [l for l in ring_text.splitlines() if sc._is_key_image_line(l)]
                self.assertEqual(len(active), 8)
                self.assertTrue(all("Custom/JudgementLine/test-base" in l for l in active))
                self.assertTrue(sc.apply_judge_style(str(root), "ring")["ok"])
                ring_again = (root / "skin.ini").read_text(encoding="utf-8")
                self.assertEqual(sc._ring_saved_keys(ring_again), owned)
                active = [l for l in ring_again.splitlines() if sc._is_key_image_line(l)]
                self.assertEqual(len(active), 8)
                self.assertTrue(all("Custom/JudgementLine/test-base" in l for l in active))
                self.assertTrue(sc.apply_judge_style(str(root), "line")["ok"])
                restored = (root / "skin.ini").read_text(encoding="utf-8")
                self.assertNotIn(sc.JUDGE_RING_START, restored)
                active = [l for l in restored.splitlines() if sc._is_key_image_line(l)]
                self.assertEqual(active, owned)
                before = restored
                self.assertTrue(sc.apply_judge_style(str(root), "line")["ok"])
                self.assertEqual((root / "skin.ini").read_text(encoding="utf-8"), before)

    def test_save_tweaks_failure_keeps_previous_file_and_cleans_temp(self):
        with tempfile.TemporaryDirectory(prefix="dev9-tweak-atomic-") as td:
            root = Path(td)
            write(root / "tweaks.json", '{"old": true}\n')
            with mock.patch.object(tw.json, "dump", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    tw.save_tweaks(str(root), {"new": True})
            self.assertEqual((root / "tweaks.json").read_text(encoding="utf-8"), '{"old": true}\n')
            self.assertFalse((root / "tweaks.json.tmp").exists())

    def test_damaged_or_unwritable_preset_tweaks_does_not_report_success(self):
        with tempfile.TemporaryDirectory(prefix="dev9-preset-") as td:
            root = Path(td) / "skin"
            preset = Path(td) / "preset"
            root.mkdir()
            src = preset / "tweaks"
            (src / "hit").mkdir(parents=True)
            write(root / "mania-hit300.png", "factory")
            (src / "hit" / "mania-hit300.png").write_text("preset image", encoding="utf-8")
            write(src / "tweaks.json", '{broken json')
            with self.assertRaises(ValueError):
                sc.apply_preset_tweaks(str(root), str(preset), dry_run=True)
            with self.assertRaises(ValueError):
                sc._apply_preset_tweaks(str(root), str(preset))
            self.assertEqual((root / "mania-hit300.png").read_text(encoding="utf-8"), "factory")
            write(src / "tweaks.json", json.dumps({"hit": {"300": {"alpha": 0.5}}}))
            with mock.patch.object(tw, "save_tweaks", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    sc._apply_preset_tweaks(str(root), str(preset))
            self.assertEqual((root / "mania-hit300.png").read_text(encoding="utf-8"), "preset image")


if __name__ == "__main__":
    unittest.main(verbosity=2)
