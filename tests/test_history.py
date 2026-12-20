# -*- coding: utf-8 -*-
"""Multi-step snapshot history: archive, restore arbitrary step, integrity, retention."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data.backup import SnapshotStore


class History(unittest.TestCase):
    def test_multi_step_restore_and_new_step_archive(self):
        with tempfile.TemporaryDirectory(prefix="dev9-history-") as td:
            root = Path(td) / "skin"; root.mkdir()
            ini = root / "skin.ini"; ini.write_text("v0\n", encoding="utf-8")
            state = Path(td) / "state.json"; state.write_text('{"step":0}', encoding="utf-8")
            st = SnapshotStore(str(Path(td) / "backup"), str(state))
            for i in range(1, 4):
                st.capture(str(root), "op%d" % i, "Step %d" % i)
                ini.write_text("v%d\n" % i, encoding="utf-8")
                state.write_text(json.dumps({"step": i}), encoding="utf-8")
                self.assertIsNotNone(st.commit(str(root)))
            entries = st.history_entries()
            self.assertEqual([e["id"] for e in entries], ["000003", "000002", "000001"])
            self.assertEqual([e["manifest"]["label"] for e in entries], ["Step 3", "Step 2", "Step 1"])
            self.assertEqual(ini.read_text(encoding="utf-8"), "v3\n")
            # Restoring #1 is itself recorded; its pending snapshot holds the pre-restore v3 state.
            st.capture(str(root), "backup.restore", "Restore #1")
            res = st.restore_history(str(root), "000001")
            self.assertEqual(res["state_action"], "written")
            self.assertIsNotNone(st.commit(str(root)))
            self.assertEqual(ini.read_text(encoding="utf-8"), "v0\n")
            self.assertEqual(json.loads(state.read_text(encoding="utf-8")), {"step": 0})
            entries = st.history_entries()
            self.assertEqual([e["id"] for e in entries], ["000004", "000003", "000002", "000001"])
            self.assertEqual(entries[0]["manifest"]["label"], "Restore #1")
            # Latest now restores the pre-restore state: redo goes back to v3.
            st.restore(str(root))
            self.assertEqual(ini.read_text(encoding="utf-8"), "v3\n")
            self.assertEqual(json.loads(state.read_text(encoding="utf-8")), {"step": 3})
            # Arbitrary middle step: #2 captured v1 before step 2.
            st.restore_history(str(root), "000002")
            self.assertEqual(ini.read_text(encoding="utf-8"), "v1\n")
            self.assertEqual(json.loads(state.read_text(encoding="utf-8")), {"step": 1})

    def test_damaged_history_is_rejected_without_writes(self):
        with tempfile.TemporaryDirectory(prefix="dev9-history-dmg-") as td:
            root = Path(td) / "skin"; root.mkdir()
            ini = root / "skin.ini"; ini.write_text("good\n", encoding="utf-8")
            st = SnapshotStore(str(Path(td) / "backup"), str(Path(td) / "state.json"))
            st.capture(str(root), "op", "One"); ini.write_text("current\n", encoding="utf-8"); st.commit(str(root))
            snap = Path(st.history_dir) / "000001" / "files" / "skin.ini"
            snap.write_text("evil!\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                st.restore_history(str(root), "000001")
            self.assertEqual(ini.read_text(encoding="utf-8"), "current\n")
            with self.assertRaises(ValueError):
                st.restore_history(str(root), "../000001")
            self.assertEqual(ini.read_text(encoding="utf-8"), "current\n")

    def test_retention_limit_and_noop(self):
        with tempfile.TemporaryDirectory(prefix="dev9-history-limit-") as td:
            root = Path(td) / "skin"; root.mkdir()
            ini = root / "skin.ini"; ini.write_text("0", encoding="utf-8")
            st = SnapshotStore(str(Path(td) / "backup")); st.history_limit = 3
            for i in range(1, 6):
                st.capture(str(root), "op", "Step %d" % i)
                if i == 3:
                    self.assertIsNone(st.commit(str(root)))  # no-op is not archived
                    continue
                ini.write_text(str(i), encoding="utf-8"); st.commit(str(root))
            ids = [e["id"] for e in st.history_entries()]
            self.assertEqual(len(ids), 3)
            self.assertTrue(all(os.path.isdir(os.path.join(st.history_dir, n)) for n in ids))
            self.assertFalse(os.path.exists(os.path.join(st.history_dir, "000001")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
