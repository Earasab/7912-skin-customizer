# -*- coding: utf-8 -*-
"""Restoring a snapshot must keep files added after it in quarantine, not delete them."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data.backup import SnapshotStore


class RestoreQuarantine(unittest.TestCase):
    def test_files_added_after_snapshot_are_moved_to_quarantine(self):
        with tempfile.TemporaryDirectory(prefix="restore-quarantine-") as td:
            base = Path(td)
            root = base / "skin"
            root.mkdir()
            (root / "skin.ini").write_text("v0\n", encoding="utf-8")
            (root / "Custom").mkdir()
            (root / "Custom" / "old.bin").write_bytes(b"old")
            store = SnapshotStore(str(base / "backup"))
            store.capture(str(root), "probe", "Probe")
            (root / "skin.ini").write_text("v1\n", encoding="utf-8")
            (root / "my-notes.txt").write_text("keep me\n", encoding="utf-8")
            (root / "Custom" / "new.bin").write_bytes(b"new")
            self.assertIsNotNone(store.commit(str(root)))

            res = store.restore(str(root))
            self.assertEqual((root / "skin.ini").read_text(encoding="utf-8"), "v0\n")
            self.assertFalse((root / "my-notes.txt").exists())
            self.assertFalse((root / "Custom" / "new.bin").exists())
            self.assertEqual(res["removed"], 2)
            self.assertEqual(sorted(res["quarantined"]), ["Custom/new.bin", "my-notes.txt"])
            qdir = Path(res["quarantine_dir"])
            self.assertTrue(qdir.resolve().is_relative_to((base / "backup" / "restored-extras").resolve()))
            self.assertEqual((qdir / "my-notes.txt").read_text(encoding="utf-8"), "keep me\n")
            self.assertEqual((qdir / "Custom" / "new.bin").read_bytes(), b"new")

            # A second restore must use a fresh folder rather than overwrite the first copy.
            (root / "another.txt").write_text("second\n", encoding="utf-8")
            res2 = store.restore(str(root))
            self.assertNotEqual(res2["quarantine_dir"], res["quarantine_dir"])
            self.assertEqual((qdir / "my-notes.txt").read_text(encoding="utf-8"), "keep me\n")
            self.assertEqual((Path(res2["quarantine_dir"]) / "another.txt").read_text(encoding="utf-8"), "second\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
