# -*- coding: utf-8 -*-
"""Synthetic tests for hitsound replacement (only system tempfiles; never plays audio)."""
import array
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import types
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from data import hitsounds as hs
from data import tweaks as tw


def wav(tag=b"factory"):
    return b"RIFF" + struct.pack("<I", 36) + b"WAVEfmt " + b"\x00" * 8 + tag


def ogg(tag=b"factory"):
    return b"OggS\x00\x02" + b"\x00" * 18 + tag


def mp3_id3(tag=b"factory"):
    return b"ID3\x04\x00\x00\x00\x00\x00\x00" + tag


def mp3_sync(tag=b"factory"):
    return b"\xff\xfb\x90\x64" + b"\x00" * 28 + tag


def digest(data):
    return hashlib.sha256(data).hexdigest()


class HitsoundFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hitsounds-test-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "skin"
        self.root.mkdir()

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def source(self, name, data):
        path = self.base / "sources" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def tweaks(self):
        return json.loads((self.root / "tweaks.json").read_text(encoding="utf-8"))

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes()
                for p in sorted(self.root.rglob("*")) if p.is_file()}

    def setup_tweaks(self):
        self.put("tweaks.json", json.dumps({"theme": "keep", "hit": {"300": {"color": "#fff"}}}).encode("utf-8"))

    def archive(self, name):
        return self.root / "Custom" / "orig" / "hitsounds" / name

    def test_list_standard_groups_uppercase_extras_and_filter(self):
        normal = wav(b"wav-normal")
        self.put("normal-hitnormal.wav", normal)
        self.put("normal-hitclap.OGG", ogg(b"ogg-clap"))
        self.put("soft-hitfinish.MP3", mp3_id3(b"mp3-finish"))
        self.put("Soft-HitWhistle.Mp3", mp3_sync(b"mp3-whistle"))
        self.put("normal-hitnormal2.WaV", wav(b"extra"))
        self.put("normal-hitnormal.txt", b"not managed")
        self.put("drum-hitnormal.wav.bak", wav(b"not managed either"))
        entries = hs.list_hitsounds(str(self.root))
        self.assertEqual([e["key"] for e in entries[:12]], list(hs.STANDARD_BASES))
        self.assertEqual(len(entries), 13)
        self.assertEqual(len(hs.list_hitsounds(self.root, preset="normal")), 5)
        self.assertEqual([e["key"] for e in hs.list_hitsounds(self.root, preset="drum")],
                         ["drum-%s" % kind for kind in hs.HITSOUND_TYPES])
        self.assertEqual(hs.list_hitsounds(self.root, preset="invalid"), [])
        by_key = {e["key"]: e for e in entries}
        wav_entry = by_key["normal-hitnormal"]
        self.assertEqual((wav_entry["group"], wav_entry["extra"], wav_entry["filename"]),
                         ("normal", False, "normal-hitnormal.wav"))
        self.assertEqual((wav_entry["format"], wav_entry["size"], wav_entry["missing"],
                          wav_entry["replaced"]), ("wav", len(normal), False, False))
        self.assertEqual(wav_entry["files"][0]["valid"], True)
        self.assertEqual(by_key["normal-hitclap"]["format"], "ogg")
        self.assertEqual(by_key["soft-hitfinish"]["format"], "mp3")
        self.assertEqual(by_key["soft-hitwhistle"]["format"], "mp3")
        self.assertEqual(by_key["soft-hitwhistle"]["filename"], "Soft-HitWhistle.Mp3")
        extra = by_key["normal-hitnormal2"]
        self.assertEqual((extra["extra"], extra["group"], extra["format"]), (True, "normal", "wav"))
        missing = by_key["drum-hitclap"]
        self.assertEqual((missing["files"], missing["filename"], missing["format"], missing["size"],
                          missing["missing"], missing["replaced"]), ([], None, None, 0, True, False))

    def test_validate_import_all_formats_and_rejections(self):
        good = [("a.wav", wav(), "wav"), ("b.WAV", wav(b"x"), "wav"), ("c.ogg", ogg(), "ogg"),
                ("d.OGG", ogg(b"x"), "ogg"), ("e.mp3", mp3_id3(), "mp3"),
                ("f.MP3", mp3_sync(b"frame"), "mp3")]
        for name, data, fmt in good:
            with self.subTest(name=name):
                path = self.source(name, data)
                info = hs.validate_import(path)
                self.assertEqual((info["ok"], info["format"], info["size"], info["error"]),
                                 (True, fmt, len(data), None))
        bad_cases = [
            ("missing.wav", None, None, "不存在"),
            ("empty.wav", b"", None, "为空"),
            ("fake.wav", b"not audio at all", None, "无法识别"),
            ("riff.wav", b"RIFF\x00\x00\x00\x00AVI " + b"\x00" * 20, None, "无法识别"),
            ("mismatch.wav", ogg(), "ogg", "不符"),
            ("mismatch.mp3", wav(), "wav", "不符"),
            ("valid.wav.txt", wav(), None, "仅支持"),
        ]
        for name, data, fmt, message in bad_cases:
            with self.subTest(name=name):
                path = self.base / "sources" / name
                if data is not None:
                    path = self.source(name, data)
                info = hs.validate_import(path)
                self.assertFalse(info["ok"])
                self.assertEqual(info["format"], fmt)
                self.assertIn(message, info["error"])
        directory = self.base / "sources" / "folder.wav"
        directory.mkdir(parents=True, exist_ok=True)
        self.assertFalse(hs.validate_import(directory)["ok"])
        self.assertFalse(hs.validate_import(self.base / "sources" / "valid.wav.txt")["ok"])
        with mock.patch.object(hs, "MAX_AUDIO_BYTES", 16):
            info = hs.validate_import(self.source("big.ogg", ogg()))
        self.assertFalse(info["ok"])
        self.assertIn("上限", info["error"])
        self.assertEqual(hs.validate_import(None)["ok"], False)

    def test_replace_path_bytes_replacement_keeps_single_factory_original(self):
        self.setup_tweaks()
        original = wav(b"FACTORY-BYTES")
        self.put("normal-hitnormal.WAV", original)
        untouched = ogg(b"other-hit")
        self.put("soft-hitnormal.ogg", untouched)
        src = self.source("new.OGG", ogg(b"IMPORT-1"))
        info = hs.replace_hitsound(str(self.root), "normal-hitnormal", str(src))
        self.assertEqual((info["ok"], info["key"], info["format"], info["size"], info["changed"],
                          info["written"], info["deleted"], info["saved_originals"], info["error"]),
                         (True, "normal-hitnormal", "ogg", len(ogg(b"IMPORT-1")), True,
                          ["normal-hitnormal.ogg"], ["normal-hitnormal.WAV"],
                          ["normal-hitnormal.WAV"], None))
        self.assertEqual((self.root / "normal-hitnormal.ogg").read_bytes(), ogg(b"IMPORT-1"))
        self.assertFalse((self.root / "normal-hitnormal.WAV").exists())
        self.assertEqual(self.archive("normal-hitnormal.WAV").read_bytes(), original)
        data = self.tweaks()
        record = data["hitsounds"]["normal-hitnormal"]
        self.assertEqual(record["originals"], [{"name": "normal-hitnormal.WAV", "size": len(original),
                                                "sha256": digest(original)}])
        self.assertEqual(record["current"], {"name": "normal-hitnormal.ogg", "format": "ogg",
                                             "size": len(ogg(b"IMPORT-1")), "sha256": digest(ogg(b"IMPORT-1"))})
        self.assertEqual(data["theme"], "keep")
        self.assertEqual(data["hit"], {"300": {"color": "#fff"}})
        listed = {e["key"]: e for e in hs.list_hitsounds(self.root)}["normal-hitnormal"]
        self.assertEqual((listed["format"], listed["replaced"], listed["missing"],
                          [f["name"] for f in listed["files"]]), ("ogg", True, False, ["normal-hitnormal.ogg"]))
        self.assertEqual((self.root / "soft-hitnormal.ogg").read_bytes(), untouched)
        self.assertFalse(hs.list_hitsounds(self.root, "normal")[-1]["replaced"])

        second = mp3_sync(b"IMPORT-2-FRAME")
        info2 = hs.replace_hitsound(self.root, "normal-hitnormal", second)
        self.assertTrue(info2["ok"], info2)
        self.assertEqual((info2["written"], info2["deleted"], info2["saved_originals"], info2["format"]),
                         (["normal-hitnormal.mp3"], ["normal-hitnormal.ogg"], [], "mp3"))
        self.assertEqual((self.root / "normal-hitnormal.mp3").read_bytes(), second)
        self.assertFalse((self.root / "normal-hitnormal.ogg").exists())
        self.assertEqual(self.archive("normal-hitnormal.WAV").read_bytes(), original)
        record = self.tweaks()["hitsounds"]["normal-hitnormal"]
        self.assertEqual(len(record["originals"]), 1)
        self.assertEqual(record["originals"][0]["sha256"], digest(original))
        self.assertEqual(record["current"]["format"], "mp3")
        listed = {e["key"]: e for e in hs.list_hitsounds(self.root)}["normal-hitnormal"]
        self.assertEqual((listed["format"], listed["replaced"]), ("mp3", True))
        stored = self.root / "normal-hitnormal.mp3"
        stored.write_bytes(mp3_sync(b"EXTERNALLY-EDITED"))
        edited = {e["key"]: e for e in hs.list_hitsounds(self.root)}["normal-hitnormal"]
        self.assertFalse(edited["replaced"])
        refused = hs.restore_hitsound(self.root, "normal-hitnormal")
        self.assertFalse(refused["ok"])
        self.assertIn("外部修改", refused["error"])
        self.assertEqual(stored.read_bytes(), mp3_sync(b"EXTERNALLY-EDITED"))
        self.assertEqual(self.archive("normal-hitnormal.WAV").read_bytes(), original)

    def test_multi_format_original_restore_one_all_and_keep_other_tweaks(self):
        self.setup_tweaks()
        wav_orig, ogg_orig, soft_orig = wav(b"wav-orig"), ogg(b"ogg-orig"), wav(b"soft-orig")
        self.put("normal-hitclap.wav", wav_orig)
        self.put("normal-hitclap.OGG", ogg_orig)
        self.put("soft-hitnormal.wav", soft_orig)
        info = hs.replace_hitsound(self.root, "normal-hitclap", mp3_id3(b"clap-new"))
        self.assertTrue(info["ok"], info)
        self.assertEqual(set(info["saved_originals"]), {"normal-hitclap.wav", "normal-hitclap.OGG"})
        self.assertEqual(set(info["deleted"]), {"normal-hitclap.wav", "normal-hitclap.OGG"})
        self.assertEqual(self.archive("normal-hitclap.wav").read_bytes(), wav_orig)
        self.assertEqual(self.archive("normal-hitclap.OGG").read_bytes(), ogg_orig)
        self.assertTrue(hs.replace_hitsound(self.root, "soft-hitnormal", ogg(b"soft-new"))["ok"])
        self.assertIn("hitsounds", self.tweaks())
        restored = hs.restore_hitsound(self.root, "normal-hitclap")
        self.assertEqual((restored["ok"], restored["restored"], restored["deleted"], restored["changed"], restored["error"]),
                         (True, ["normal-hitclap"], ["normal-hitclap.mp3"], True, None))
        self.assertEqual(set(restored["written"]), {"normal-hitclap.wav", "normal-hitclap.OGG"})
        self.assertFalse((self.root / "normal-hitclap.mp3").exists())
        self.assertEqual((self.root / "normal-hitclap.wav").read_bytes(), wav_orig)
        self.assertEqual((self.root / "normal-hitclap.OGG").read_bytes(), ogg_orig)
        self.assertEqual((self.root / "soft-hitnormal.ogg").read_bytes(), ogg(b"soft-new"))
        self.assertEqual(list(self.tweaks()["hitsounds"]), ["soft-hitnormal"])
        self.assertEqual(self.tweaks()["theme"], "keep")
        self.assertTrue(self.archive("normal-hitclap.wav").exists())
        all_info = hs.restore_all_hitsounds(self.root)
        self.assertEqual((all_info["ok"], all_info["restored"], all_info["deleted"], all_info["written"]),
                         (True, ["soft-hitnormal"], ["soft-hitnormal.ogg"], ["soft-hitnormal.wav"]))
        self.assertEqual((self.root / "soft-hitnormal.wav").read_bytes(), soft_orig)
        self.assertFalse((self.root / "soft-hitnormal.ogg").exists())
        data = self.tweaks()
        self.assertNotIn("hitsounds", data)
        self.assertEqual(set(data), {"theme", "hit"})
        again = hs.restore_all_hitsounds(self.root)
        self.assertEqual((again["ok"], again["changed"], again["restored"], again["written"]), (True, False, [], []))

    def test_first_missing_has_no_factory_original_and_restores_to_missing(self):
        self.assertFalse((self.root / "drum-hitfinish.ogg").exists())
        first = hs.replace_hitsound(self.root, "drum-hitfinish", ogg(b"first-added"))
        self.assertTrue(first["ok"], first)
        self.assertEqual((first["saved_originals"], first["deleted"], first["written"]),
                         ([], [], ["drum-hitfinish.ogg"]))
        record = self.tweaks()["hitsounds"]["drum-hitfinish"]
        self.assertEqual(record["originals"], [])
        self.assertFalse(self.archive("drum-hitfinish.ogg").exists())
        self.assertTrue({e["key"]: e for e in hs.list_hitsounds(self.root, "drum")}["drum-hitfinish"]["replaced"])
        second = hs.replace_hitsound(self.root, "drum-hitfinish", wav(b"second-added"))
        self.assertTrue(second["ok"], second)
        self.assertEqual(self.tweaks()["hitsounds"]["drum-hitfinish"]["originals"], [])
        self.assertEqual((self.root / "drum-hitfinish.wav").read_bytes(), wav(b"second-added"))
        restored = hs.restore_hitsound(self.root, "drum-hitfinish")
        self.assertEqual((restored["ok"], restored["restored"], restored["written"], restored["deleted"]),
                         (True, ["drum-hitfinish"], [], ["drum-hitfinish.wav"]))
        self.assertFalse((self.root / "drum-hitfinish.wav").exists())
        self.assertNotIn("hitsounds", self.tweaks())
        self.assertTrue({e["key"]: e for e in hs.list_hitsounds(self.root, "drum")}["drum-hitfinish"]["missing"])
        self.assertEqual(hs.restore_hitsound(self.root, "drum-hitfinish")["changed"], False)

    def test_existing_factory_archive_is_reused_never_overwritten(self):
        original = wav(b"FACTORY-ONE")
        self.put("normal-hitnormal.wav", original)
        self.assertTrue(hs.replace_hitsound(self.root, "normal-hitnormal", ogg(b"new-one"))["ok"])
        self.assertTrue(hs.restore_hitsound(self.root, "normal-hitnormal")["ok"])
        self.assertEqual((self.root / "normal-hitnormal.wav").read_bytes(), original)
        info = hs.replace_hitsound(self.root, "normal-hitnormal", mp3_id3(b"new-two"))
        self.assertTrue(info["ok"], info)
        self.assertEqual(info["saved_originals"], [])
        self.assertEqual(self.archive("normal-hitnormal.wav").read_bytes(), original)
        record = self.tweaks()["hitsounds"]["normal-hitnormal"]
        self.assertEqual(record["originals"][0]["sha256"], digest(original))
        self.assertTrue(hs.restore_hitsound(self.root, "normal-hitnormal")["ok"])
        self.assertEqual((self.root / "normal-hitnormal.wav").read_bytes(), original)

    def test_invalid_sources_never_touch_skin_or_metadata(self):
        self.setup_tweaks()
        self.put("normal-hitnormal.wav", wav(b"KEEP-FACTORY"))
        before = self.snapshot()
        bad_paths = [self.source("x.txt", wav()), self.source("empty.wav", b""),
                     self.source("fake.wav", b"not audio"), self.source("wrong.wav", ogg()),
                     self.source("valid.wav.txt", wav())]
        for source in bad_paths:
            with self.subTest(source=source.name):
                info = hs.replace_hitsound(self.root, "normal-hitnormal", source)
                self.assertFalse(info["ok"])
                self.assertEqual(info["written"], [])
                self.assertEqual(self.snapshot(), before)
                self.assertFalse((self.root / "Custom").exists())
        for source in (b"", b"not audio", b"\xff\xfb\x00"):
            info = hs.replace_hitsound(self.root, "normal-hitnormal", source)
            self.assertFalse(info["ok"])
            self.assertEqual(self.snapshot(), before)
        self.assertFalse(hs.replace_hitsound(self.root, "normal-hitnormal", 123)["ok"])
        too_big = ogg(b"too-big-for-limit-123456")
        self.assertGreater(len(too_big), 32)
        with mock.patch.object(hs, "MAX_AUDIO_BYTES", 32):
            info = hs.replace_hitsound(self.root, "normal-hitnormal", too_big)
        self.assertFalse(info["ok"])
        self.assertIn("上限", info["error"])
        self.assertEqual(self.snapshot(), before)
        same = hs.replace_hitsound(self.root, "normal-hitnormal", self.root / "normal-hitnormal.wav")
        self.assertTrue(same["ok"], same)
        self.assertEqual((self.root / "normal-hitnormal.wav").read_bytes(), wav(b"KEEP-FACTORY"))
        self.assertEqual(self.archive("normal-hitnormal.wav").read_bytes(), wav(b"KEEP-FACTORY"))

    def test_failed_replace_rolls_back_root_archive_metadata_and_staging(self):
        self.setup_tweaks()
        self.put("normal-hitnormal.wav", wav(b"FACTORY"))
        self.put("normal-hitnormal.ogg", ogg(b"SECOND-FACTORY"))
        before = self.snapshot()
        with mock.patch.object(hs._tw, "save_tweaks", side_effect=OSError("disk full")):
            info = hs.replace_hitsound(self.root, "normal-hitnormal", mp3_id3(b"NEW"))
        self.assertFalse(info["ok"])
        self.assertIn("已回滚", info["error"])
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.root / "Custom").exists())
        self.assertFalse((self.root / "normal-hitnormal.mp3").exists())
        real_publish = hs._publish_temp

        def fail_new(tmp, destination):
            if destination.endswith("normal-hitnormal.mp3"):
                raise OSError("publish failed")
            return real_publish(tmp, destination)

        with mock.patch.object(hs, "_publish_temp", side_effect=fail_new):
            info = hs.replace_hitsound(self.root, "normal-hitnormal", mp3_id3(b"NEW"))
        self.assertFalse(info["ok"])
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.root / "Custom").exists())
        self.assertTrue(hs.replace_hitsound(self.root, "normal-hitnormal", ogg(b"GOOD-TOOL"))["ok"])
        before_retry = self.snapshot()
        with mock.patch.object(hs._tw, "save_tweaks", side_effect=OSError("disk full again")):
            info = hs.replace_hitsound(self.root, "normal-hitnormal", mp3_sync(b"ANOTHER"))
        self.assertFalse(info["ok"])
        self.assertEqual(self.snapshot(), before_retry)
        self.assertEqual((self.root / "normal-hitnormal.ogg").read_bytes(), ogg(b"GOOD-TOOL"))
        self.assertEqual(self.archive("normal-hitnormal.wav").read_bytes(), wav(b"FACTORY"))
        self.assertEqual(self.tweaks()["hitsounds"]["normal-hitnormal"]["current"]["format"], "ogg")

    def test_restore_never_uses_backup_latest_and_rejects_bad_snapshots(self):
        original = wav(b"TRUE-FACTORY")
        self.put("normal-hitnormal.wav", original)
        self.assertTrue(hs.replace_hitsound(self.root, "normal-hitnormal", ogg(b"TOOL"))["ok"])
        decoy = self.put("backup/latest/files/normal-hitnormal.wav", wav(b"FAKE-LATEST"))
        archived = self.archive("normal-hitnormal.wav")
        archived.unlink()
        before_missing = self.snapshot()
        missing = hs.restore_hitsound(self.root, "normal-hitnormal")
        self.assertFalse(missing["ok"])
        self.assertIn("backup/latest", missing["error"])
        self.assertEqual(self.snapshot(), before_missing)
        self.assertEqual((self.root / "normal-hitnormal.ogg").read_bytes(), ogg(b"TOOL"))
        self.assertFalse((self.root / "normal-hitnormal.wav").exists())
        archived.write_bytes(wav(b"CORRUPT-FACTORY"))
        before_corrupt = self.snapshot()
        corrupt = hs.restore_hitsound(self.root, "normal-hitnormal")
        self.assertFalse(corrupt["ok"])
        self.assertIn("损坏", corrupt["error"])
        self.assertEqual(self.snapshot(), before_corrupt)
        self.assertEqual((self.root / "normal-hitnormal.ogg").read_bytes(), ogg(b"TOOL"))
        self.assertEqual(decoy.read_bytes(), wav(b"FAKE-LATEST"))
        self.assertEqual(self.tweaks()["hitsounds"]["normal-hitnormal"]["current"]["format"], "ogg")
        self.assertFalse(hs.restore_all_hitsounds(self.root)["ok"])
        self.assertEqual(self.snapshot(), before_corrupt)

    def test_failed_restore_is_atomic(self):
        first, second = wav(b"WAV-ORIG"), ogg(b"OGG-ORIG")
        self.put("normal-hitclap.wav", first)
        self.put("normal-hitclap.ogg", second)
        self.assertTrue(hs.replace_hitsound(self.root, "normal-hitclap", mp3_id3(b"TOOL"))["ok"])
        before = self.snapshot()
        with mock.patch.object(hs._tw, "save_tweaks", side_effect=OSError("metadata write failed")):
            failed = hs.restore_hitsound(self.root, "normal-hitclap")
        self.assertFalse(failed["ok"])
        self.assertIn("已回滚", failed["error"])
        self.assertEqual(self.snapshot(), before)
        real_publish = hs._publish_temp
        calls = []

        def fail_second(tmp, destination):
            calls.append(destination)
            if len(calls) == 2:
                raise OSError("second original failed")
            return real_publish(tmp, destination)

        with mock.patch.object(hs, "_publish_temp", side_effect=fail_second):
            failed = hs.restore_all_hitsounds(self.root)
        self.assertFalse(failed["ok"])
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual((self.root / "normal-hitclap.mp3").read_bytes(), mp3_id3(b"TOOL"))
        self.assertTrue(hs.restore_hitsound(self.root, "normal-hitclap")["ok"])
        self.assertEqual((self.root / "normal-hitclap.wav").read_bytes(), first)
        self.assertEqual((self.root / "normal-hitclap.ogg").read_bytes(), second)

    def test_path_traversal_names_metadata_and_unmanaged_files_are_safe(self):
        outside = self.base / "escape.wav"
        outside.write_bytes(wav(b"OUTSIDE"))
        self.setup_tweaks()
        orig = wav(b"FACTORY")
        self.put("normal-hitnormal.wav", orig)
        self.put("normal-hitnormal.txt", b"decoy text")
        self.put("normal-hitnormal.mp3.bak", b"decoy bak")
        before = self.snapshot()
        for bad in ("../escape", "normal-hitnormal/../escape", "..\\escape.wav", "normal-hitnormal.wav",
                    "normal-hitevil", "", "normal-hitnormal\x00"):
            with self.subTest(bad=bad):
                info = hs.replace_hitsound(self.root, bad, ogg(b"NEW"))
                self.assertFalse(info["ok"])
                self.assertFalse(hs.restore_hitsound(self.root, bad)["ok"])
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(outside.read_bytes(), wav(b"OUTSIDE"))
        valid = hs.replace_hitsound(self.root, "normal-hitnormal", ogg(b"NEW"))
        self.assertTrue(valid["ok"], valid)
        self.assertEqual((self.root / "normal-hitnormal.txt").read_bytes(), b"decoy text")
        self.assertEqual((self.root / "normal-hitnormal.mp3.bak").read_bytes(), b"decoy bak")
        self.assertEqual(outside.read_bytes(), wav(b"OUTSIDE"))
        self.assertTrue(hs.restore_hitsound(self.root, "normal-hitnormal")["ok"])
        current_record = {"name": "../escape.wav", "format": "wav", "size": outside.stat().st_size,
                          "sha256": digest(outside.read_bytes())}
        bad_records = [
            {"originals": [], "current": current_record},
            {"originals": [{"name": "../escape.wav", "size": outside.stat().st_size,
                            "sha256": digest(outside.read_bytes())}],
             "current": {"name": "normal-hitnormal.wav", "format": "wav", "size": 1, "sha256": "0" * 64}},
        ]
        for record in bad_records:
            with self.subTest(record=record):
                self.put("tweaks.json", json.dumps({"hitsounds": {"normal-hitnormal": record}}).encode("utf-8"))
                before_bad = self.snapshot()
                refused = hs.restore_hitsound(self.root, "normal-hitnormal")
                self.assertFalse(refused["ok"])
                self.assertEqual(self.snapshot(), before_bad)
                self.assertEqual(outside.read_bytes(), wav(b"OUTSIDE"))
        malicious = {"theme": "keep", "hitsounds": {"../escape": {"originals": [], "current": current_record}}}
        self.put("tweaks.json", json.dumps(malicious).encode("utf-8"))
        before_bad = self.snapshot()
        info = hs.restore_all_hitsounds(self.root)
        self.assertEqual((info["ok"], info["changed"]), (True, False))
        self.assertEqual(self.snapshot(), before_bad)
        self.assertEqual(outside.read_bytes(), wav(b"OUTSIDE"))
        self.put("tweaks.json", json.dumps({"hitsounds": []}).encode("utf-8"))
        before_bad = self.snapshot()
        self.assertFalse(hs.replace_hitsound(self.root, "normal-hitnormal", ogg(b"NEW"))["ok"])
        self.assertFalse(hs.restore_hitsound(self.root, "normal-hitnormal")["ok"])
        self.assertEqual(self.snapshot(), before_bad)

    def test_existing_nonstandard_same_pattern_audio_is_listed_and_editable(self):
        extra_orig = wav(b"EXTRA-FACTORY")
        self.put("normal-hitclap2.WAV", extra_orig)
        extra = hs.list_hitsounds(self.root, "normal")[-1]
        self.assertEqual((extra["key"], extra["base"], extra["group"], extra["extra"], extra["format"]),
                         ("normal-hitclap2", "normal-hitclap2", "normal", True, "wav"))
        self.assertFalse(hs.replace_hitsound(self.root, "normal-hitclap99", ogg(b"NEW"))["ok"])
        info = hs.replace_hitsound(self.root, "normal-hitclap2", ogg(b"EXTRA-NEW"))
        self.assertTrue(info["ok"], info)
        self.assertEqual(info["saved_originals"], ["normal-hitclap2.WAV"])
        self.assertEqual(self.archive("normal-hitclap2.WAV").read_bytes(), extra_orig)
        self.assertEqual((self.root / "normal-hitclap2.ogg").read_bytes(), ogg(b"EXTRA-NEW"))
        self.assertEqual(hs.restore_hitsound(self.root, "normal-hitclap2")["deleted"], ["normal-hitclap2.ogg"])
        self.assertEqual((self.root / "normal-hitclap2.WAV").read_bytes(), extra_orig)
        self.assertFalse((self.root / "normal-hitclap2.ogg").exists())


class FakeWinsound(types.ModuleType):
    SND_FILENAME = 0x20000
    SND_ASYNC = 0x1

    def __init__(self, error=None):
        super().__init__("winsound")
        self.calls = []
        self.error = error

    def PlaySound(self, sound, flags):
        self.calls.append((sound, flags))
        if self.error:
            raise self.error


class HitsoundPreview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hitsounds-preview-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        hs._preview_state["backend"] = None
        self.addCleanup(hs._preview_state.update, backend=None, device=None, stream=None)

    def put(self, name, data):
        path = self.base / name
        path.write_bytes(data)
        return path

    def test_non_windows_declines_without_calling_backend(self):
        path = self.put("a.wav", wav())
        with mock.patch.object(hs, "_on_windows", return_value=False), \
                mock.patch.object(hs, "_load_miniaudio", side_effect=AssertionError("must not be called")) as loader:
            info = hs.preview_audio(path)
        self.assertEqual((info["ok"], info["available"], info["backend"], info["format"]),
                         (False, False, None, "wav"))
        self.assertIn("Windows", info["error"])
        loader.assert_not_called()
        self.assertEqual(hs.stop_preview(), {"ok": True, "stopped": False, "error": None})

    def test_wav_uses_async_winsound_and_stop_is_idempotent(self):
        path = self.put("wave.wav", wav())
        fake = FakeWinsound()
        with mock.patch.object(hs, "_on_windows", return_value=True), \
                mock.patch.dict(sys.modules, {"winsound": fake}):
            info = hs.preview_audio(path)
            self.assertEqual((info["ok"], info["available"], info["backend"], info["format"], info["error"]),
                             (True, True, "winsound", "wav", None))
            self.assertEqual(fake.calls, [(os.path.abspath(str(path)), fake.SND_FILENAME | fake.SND_ASYNC)])
            stopped = hs.stop_preview()
            self.assertEqual((stopped["ok"], stopped["stopped"], stopped["error"]), (True, True, None))
            self.assertEqual(fake.calls[-1], (None, 0))
            self.assertEqual(hs.stop_preview(), {"ok": True, "stopped": False, "error": None})

    def test_wav_backend_missing_or_play_error_has_flags_and_reason(self):
        path = self.put("wave.wav", wav())
        with mock.patch.object(hs, "_on_windows", return_value=True), \
                mock.patch.dict(sys.modules, {"winsound": None}):
            info = hs.preview_audio(path)
        self.assertEqual((info["ok"], info["available"], info["backend"], info["format"]),
                         (False, False, "winsound", "wav"))
        self.assertIn("winsound", info["error"])
        fake = FakeWinsound(error=RuntimeError("device busy"))
        with mock.patch.object(hs, "_on_windows", return_value=True), \
                mock.patch.dict(sys.modules, {"winsound": fake}):
            info = hs.preview_audio(path)
        self.assertEqual((info["ok"], info["available"], info["backend"]), (False, True, "winsound"))
        self.assertIn("device busy", info["error"])
        self.assertEqual(hs.stop_preview()["stopped"], False)

    def test_ogg_and_mp3_decode_to_pcm_and_play_via_bundled_device(self):
        for name, payload in (("voice.ogg", ogg()), ("tag.mp3", mp3_id3()), ("sync.mp3", mp3_sync())):
            with self.subTest(name=name):
                path = self.put(name, payload)
                class SampleFormat:
                    SIGNED16 = "s16"
                class Device:
                    instances = []
                    def __init__(self, fmt, nchannels, sample_rate, app_name=""):
                        self.args = (fmt, nchannels, sample_rate, app_name); self.backend = "wasapi"
                        self.closed = False; self.frames = []; self.stream = None; Device.instances.append(self)
                    def start(self, stream):
                        self.stream = stream
                        try:
                            while True: self.frames.append(next(stream))
                        except StopIteration:
                            pass
                    def close(self):
                        self.closed = True
                calls = []
                def decode_file(filename, **kwargs):
                    calls.append((filename, kwargs))
                    return types.SimpleNamespace(samples=array.array("h", range(1000)))
                fake = types.SimpleNamespace(SampleFormat=SampleFormat, PlaybackDevice=Device, decode_file=decode_file)
                with mock.patch.object(hs, "_on_windows", return_value=True), \
                        mock.patch.object(hs, "_load_miniaudio", return_value=fake):
                    info = hs.preview_audio(path)
                    self.assertEqual((info["ok"], info["available"], info["backend"], info["format"], info["error"]),
                                     (True, True, "miniaudio", name.rsplit(".", 1)[1], None))
                    self.assertEqual(calls, [(os.path.abspath(str(path)), {"output_format": "s16", "nchannels": 2, "sample_rate": 44100})])
                    dev = Device.instances[-1]
                    self.assertEqual(dev.backend, "wasapi")
                    self.assertEqual(b"".join(dev.frames), array.array("h", range(1000)).tobytes())
                    self.assertEqual(dev.args[:3], ("s16", 2, 44100))
                    stopped = hs.stop_preview()
                    self.assertEqual((stopped["ok"], stopped["stopped"], stopped["error"]), (True, True, None))
                    self.assertTrue(dev.closed)
                self.assertEqual(hs.stop_preview()["stopped"], False)

    def test_decoder_missing_or_bad_audio_reports_reason_without_starting_device(self):
        ogg_path = self.put("voice.ogg", ogg())
        with mock.patch.object(hs, "_on_windows", return_value=True), \
                mock.patch.object(hs, "_load_miniaudio", side_effect=ImportError("missing _miniaudio")):
            unavailable = hs.preview_audio(ogg_path)
        self.assertEqual((unavailable["ok"], unavailable["available"], unavailable["backend"]),
                         (False, False, "miniaudio"))
        self.assertIn("missing _miniaudio", unavailable["error"])
        class SampleFormat:
            SIGNED16 = "s16"
        class Device:
            started = False
            def __init__(self, *a, **k): raise AssertionError("no device after decode error")
        def bad_decode(*a, **k):
            raise RuntimeError("bad vorbis data")
        fake = types.SimpleNamespace(SampleFormat=SampleFormat, PlaybackDevice=Device, decode_file=bad_decode)
        with mock.patch.object(hs, "_on_windows", return_value=True), \
                mock.patch.object(hs, "_load_miniaudio", return_value=fake):
            failed = hs.preview_audio(ogg_path)
        self.assertEqual((failed["ok"], failed["available"], failed["backend"]), (False, True, "miniaudio"))
        self.assertIn("bad vorbis data", failed["error"])
        self.assertEqual(hs.stop_preview()["stopped"], False)

    def test_output_device_failure_closes_partial_resources(self):
        path = self.put("voice.ogg", ogg())
        class SampleFormat:
            SIGNED16 = "s16"
        class Device:
            closed = False; created = 0
            def __init__(self, *a, **k):
                Device.created += 1; self.backend = "wasapi"; self.closed = False
            def start(self, stream): raise RuntimeError("output unplugged")
            def close(self): self.closed = True
        def ok_decode(*a, **k):
            return types.SimpleNamespace(samples=array.array("h", [1, 2, 3, 4]))
        fake = types.SimpleNamespace(SampleFormat=SampleFormat, PlaybackDevice=Device, decode_file=ok_decode)
        with mock.patch.object(hs, "_on_windows", return_value=True), \
                mock.patch.object(hs, "_load_miniaudio", return_value=fake):
            failed = hs.preview_audio(path)
        self.assertEqual((failed["ok"], failed["available"], failed["backend"]), (False, True, "miniaudio"))
        self.assertIn("output unplugged", failed["error"])
        self.assertEqual(Device.created, 1)
        self.assertEqual(hs.stop_preview()["stopped"], False)

    def test_vendored_miniaudio_decodes_real_ogg_and_mp3_fixtures(self):
        mm = hs._load_miniaudio()
        for name in ("preview-tone.ogg", "preview-tone.mp3"):
            path = Path(__file__).parent / "fixtures" / name
            decoded = mm.decode_file(str(path), output_format=mm.SampleFormat.SIGNED16, nchannels=2, sample_rate=44100)
            self.assertGreater(decoded.num_frames, 1000, name)
            self.assertGreater(len(decoded.samples.tobytes()), 4000, name)

    def test_preview_rejects_invalid_file_before_platform_backend(self):
        path = self.put("fake.mp3", b"not mp3")
        with mock.patch.object(hs, "_on_windows", side_effect=AssertionError("must not check backend")):
            info = hs.preview_audio(path)
        self.assertEqual((info["ok"], info["available"], info["backend"], info["format"]),
                         (False, False, None, None))
        self.assertIn("无法识别", info["error"])


if __name__ == "__main__":
    unittest.main()
