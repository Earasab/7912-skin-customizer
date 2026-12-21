# -*- coding: utf-8 -*-
"""Read-only health checks and privacy-redacted, atomic diagnostics reports."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data import diagnostics as dg
from data.backup import SnapshotStore
import skin_customizer as sc


def png(path, size=(8, 8), color="red"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", size, color).save(path, format="PNG")


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="dev9-diagnostics-")
        self.addCleanup(self.td.cleanup)
        self.base = Path(self.td.name)
        self.root = self.base / "skin"
        self.root.mkdir()
        png(self.root / "note-1.png")
        png(self.root / "note-1@2x.png", (16, 16))
        png(self.root / "Assets" / "JudgementLine" / "hint.png")
        (self.root / "skin.ini").write_text(
            "[General]\nName: Synthetic\n[Mania]\nKeys: 4\nNoteImage0: note-1\nStageHint: Assets/JudgementLine/hint\n", encoding="utf-8")
        (self.root / "tweaks.json").write_text('{"stage_light":{"opacity":0.5}}', encoding="utf-8")

    def codes(self, health, severity=None):
        return [f["code"] for f in health["findings"] if severity is None or f["severity"] == severity]

    def test_healthy_skin_is_read_only_and_fast(self):
        before = {p.relative_to(self.root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns,
                  hashlib.sha256(p.read_bytes()).hexdigest()) for p in self.root.rglob("*") if p.is_file()}
        h = dg.check_skin(self.root)
        self.assertEqual((h["status"], h["summary"]), ("ok", {"checks": 7, "errors": 0, "warnings": 0}))
        self.assertEqual(h["stats"]["referenced_assets"], 2)
        self.assertEqual(h["stats"]["inspected_image_files"], 3)
        after = {p.relative_to(self.root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns,
                 hashlib.sha256(p.read_bytes()).hexdigest()) for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_missing_wrong_hd_and_generated_assets_are_classified(self):
        (self.root / "skin.ini").write_text(
            "[Mania]\nKeys: 4\nNoteImage0: Custom/NoteStudio/rendered/gone/mania-note1\n"
            "StageLeft: optional-missing\nStageRight: almost-hd\n", encoding="utf-8")
        png(self.root / "almost-hd@2x.png", (12, 12))  # odd-sized HD without 1x
        h = dg.check_skin(self.root)
        self.assertEqual(h["status"], "error")
        self.assertIn("asset.missing", self.codes(h, "error"))
        self.assertIn("asset.hd_without_1x", self.codes(h, "warning"))
        missing = [f for f in h["findings"] if f["code"] == "asset.missing"]
        self.assertTrue(any("StageLeft" in f["message_en"] for f in missing))
        # Add the 1x fallback and make the @2x dimensions wrong -> only mismatch warning.
        png(self.root / "almost-hd.png", (8, 8))
        h = dg.check_skin(self.root)
        self.assertIn("asset.hd_size_mismatch", self.codes(h, "warning"))

    def test_bad_json_hitsound_and_snapshot_are_reported(self):
        (self.root / "tweaks.json").write_text("{broken", encoding="utf-8")
        (self.root / "normal-hitnormal.wav").write_bytes(b"not audio at all")
        st = SnapshotStore(str(self.base / "backup"))
        st.capture(str(self.root), "op", "Step")
        (self.root / "tweaks.json").write_text('{"ok":true}', encoding="utf-8")
        st.commit(str(self.root))
        snap = Path(st.latest_dir) / "files" / "tweaks.json"
        snap.write_bytes(b"tampered")
        (self.root / "tweaks.json").write_text("{broken again", encoding="utf-8")
        h = dg.check_skin(self.root, snapshots=st)
        self.assertEqual(h["status"], "error")
        self.assertIn("json.unreadable", self.codes(h))
        self.assertIn("hitsound.invalid", self.codes(h, "warning"))
        self.assertIn("snapshot.latest_damaged", self.codes(h, "error"))

    def test_report_is_useful_json_and_redacts_personal_paths(self):
        home = str(Path.home())
        secret_line = "failed under %s and %s\nTraceback: boom" % (self.root, str(REPO))
        app = SimpleNamespace(output_root=str(self.root), snapshots=SnapshotStore(str(self.base / "backup")),
                              _runtime_errors=[{"time": "12:00:00", "context": "Test callback", "error": "RuntimeError: boom",
                                                "exc_type": "RuntimeError", "traceback": secret_line}])
        out = self.base / "nested" / "reports" / "report.json"
        result = dg.write_report(app, out, sc=sc)
        text = out.read_text(encoding="utf-8")
        data = json.loads(text)
        self.assertEqual(data["schema"], dg.REPORT_SCHEMA)
        self.assertEqual(data["health"]["status"], "ok")
        self.assertEqual(data["runtime"]["frozen"], False)
        self.assertEqual(len(data["runtime"]["entry_sha256"]), 64)
        self.assertEqual(data["runtime_errors"][0]["context"], "Test callback")
        self.assertIn("<SKIN>", data["runtime_errors"][0]["traceback"])
        self.assertIn("<PROGRAM>", data["runtime_errors"][0]["traceback"])
        self.assertNotIn(str(self.root), text)
        self.assertNotIn(str(REPO), text)
        self.assertNotIn(home.casefold(), text.casefold())
        self.assertEqual(result["bytes"], len(text.encode("utf-8")))
        self.assertFalse(Path(str(out) + ".tmp").exists())
        self.assertFalse((self.root / "report.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
