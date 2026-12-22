# -*- coding: utf-8 -*-
"""Standalone .osk export tests. Real skin access is read-only and uses temp outputs."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from data import osk_export as ox
from data.ini_model import SkinIni

REAL_SKIN = Path(os.environ.get("OSK_EXPORT_TEST_SKIN", str(REPO.parent)))
STABLE = {"width": 1920, "height": 1080}
FORBIDDEN_SUFFIXES = {
    ".py", ".pyc", ".pyo", ".exe", ".dll", ".pyd", ".json", ".md", ".db", ".sqlite",
    ".bak", ".tmp", ".log", ".txt", ".bat", ".cmd", ".ps1", ".js", ".zip", ".osk", ".lnk",
}
FORBIDDEN_DIRS = {".git", "backup", "backups", "previews", "__pycache__", "presets",
                  "7912 skin customizer", "skin customizer"}


def write_bytes(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_text(path, text, encoding="utf-8"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding)


def make_png(path, color, size=(8, 8)):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", size, color).save(path, "PNG")


def make_ini(name="7912 v1.5", *, bom=True, crlf=True):
    newline = "\r\n" if crlf else "\n"
    lines = [
        "// 合成注释：保持此行的编码与格式", "[General]", f"Name: {name}", "Author: Tester",
        "Version: 2.5", "", "[Fonts]", "ComboPrefix: combo", "ComboOverlap: -10", "",
        "[Colours]", "SongSelectActiveText: 8,8,8", "", "[Mania]", "Keys: 4",
        "ColumnWidth: 74,74,74,74", "ColumnStart: 136", "HitPosition: 402",
        "StageHint: Assets/JudgementLine/mania-stage-hint",
        "ColourLight1: 55,255,255,128", "ColourLight2: 55,255,255,128",
        "ColourLight3: 55,255,255,128", "ColourLight4: 55,255,255,128",
        "NoteImage0: Assets/Notes/Old Placeholder/Tap- old/mania-note1",
        "// Colours //", "ColourBarline: 255,0,255,128", "",
    ]
    raw = newline.join(lines).encode("utf-8")
    return (b"\xef\xbb\xbf" if bom else b"") + raw


def digest_tree(root):
    digest = hashlib.sha256()
    root = Path(root)
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def archive_hashes(archive_path):
    with zipfile.ZipFile(archive_path) as archive:
        return {name: hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()}


def assert_safe_entries(testcase, names):
    testcase.assertEqual(len(names), len(set(names)))
    for name in names:
        testcase.assertNotIn("\\", name)
        testcase.assertTrue(name and not name.startswith("/"))
        testcase.assertNotRegex(name, r"^[A-Za-z]:")
        testcase.assertNotIn(":", name)
        parts = name.split("/")
        testcase.assertFalse(any(part in ("", ".", "..") for part in parts), name)
        testcase.assertFalse(PurePosixPath(name).is_absolute())
        testcase.assertFalse(any(part.casefold() in FORBIDDEN_DIRS for part in parts[:-1]), name)
        testcase.assertNotIn(PurePosixPath(name).suffix.casefold(), FORBIDDEN_SUFFIXES, name)
        testcase.assertNotIn(parts[:2], (["Custom", "orig"], ["custom", "Orig"]), name)


class OskExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dev9-osk-export-"))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        self.skin = self.tmp / "skin"
        self.out = self.tmp / "out"
        self._make_skin()

    def _make_skin(self):
        skin = self.skin
        write_bytes(skin / "skin.ini", make_ini())
        write_text(skin / "tweaks.json", json.dumps({
            "stage_light": {"opacity": 0.25}, "private_marker": "never-archive-this",
        }))
        for name in ("button-left.png", "combo-0.png", "combo-0@2x.png", "mania-hit300.png",
                     "score-0.png", "score-dot.png"):
            make_png(skin / name, "red" if name == "combo-0.png" else "white")
        write_bytes(skin / "drum-hitnormal.ogg", b"OggS-synthetic")
        write_bytes(skin / "normal-hitnormal.wav", b"RIFF-synthetic")
        write_bytes(skin / "song.mp3", b"ID3-synthetic")
        make_png(skin / "bg.jpg", "ivory")
        make_png(skin / "mania-stage-light-full.png", "white")

        assets = skin / "Assets"
        notes = assets / "Notes" / "Pastel Palette"
        colors = {"1": "red", "2": "blue", "S": "green"}
        for typ, base in colors.items():
            for suffix in ("", "H", "L"):
                make_png(notes / "Tap- bold" / f"mania-note{typ}{suffix}.png", base)
            make_png(notes / "LN- nail" / f"mania-note{typ}L.png", base)
            for suffix in ("", "H", "L"):
                make_png(notes / "LN&Tap- circle" / f"mania-note{typ}{suffix}.png", "yellow")
        for suffix in ("", "H", "L"):
            make_png(assets / "Notes" / "Mono Palette" / "Tap- light" / f"mania-note1{suffix}.png", "silver")
        make_png(assets / "Notes" / "Mono Palette" / "LN- classic" / "mania-note1L.png", "silver")
        make_png(assets / "score-percent" / "score-percent.png", "orange")
        make_png(assets / "score-percent" / "middle" / "score-percent.png", "purple")
        make_png(assets / "selection-mod" / "Simple" / "selection-mod-autoplay.png", "cyan")
        make_png(assets / "selection-mod" / "Full" / "selection-mod-autoplay.png", "magenta")
        make_png(assets / "selection-mod" / "Full" / "selection-mod-keycoop.png", "magenta")
        make_png(assets / "JudgementLine" / "empty.png", (0, 0, 0, 0), (1, 1))
        make_png(assets / "JudgementLine" / "mania-stage-hint.png", "white")

        make_png(skin / "Custom" / "NoteStudio" / "rendered" / "old" / "mania-note1.png", "gray")
        write_text(skin / "Custom" / "JudgementLine" / "manifest-shape.json", '{"private": true}')
        make_png(skin / "Custom" / "orig" / "combo" / "combo-0.png", "black")
        make_png(skin / "Custom" / "notes" / "old" / "mania-note1.png", "tan")
        write_text(skin / "Custom" / "notes" / "old" / "mapping.json", '{"assets": "private"}')

        for rel, data in {
            "SkinCustomizer.exe": b"MZ-program",
            "skin_customizer.py": b"print('program')",
            "README.md": b"# instructions",
            "settings.json": '{"private": "settings"}',
            "state.json": '{"private": "state"}',
            "lib/helper.PY": b"print('nested program')",
            "7912 Skin Customizer/presets/p_x/preset.json": "{}",
            "7912 Skin Customizer/tool.exe": "program",
            "7912 Skin Customizer/previews/fake.png": "program preview",
            "Skin Customizer/program.dll": "program",
            "backup/latest/old.png": "backup",
            "previews/cover.png": "preview",
            ".git/objects/blob.png": "vcs",
            "__pycache__/cached.png": "cache",
            "Custom/readme.txt": "documentation",
        }.items():
            target = skin.joinpath(*rel.split("/"))
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(data, str):
                target.write_text(data, encoding="utf-8")
            else:
                target.write_bytes(data)

    def _preset(self, preset_id="p_demo", name="演示预设", **overrides):
        preset = self.tmp / "presets" / preset_id
        meta = {
            "id": preset_id, "name": name, "dir": str(preset), "created": "2026-01-01T00:00:00",
            "cover": None,
            "notes": {"palette": "Pastel Palette", "tap": "Tap- bold", "ln": "LN- nail"},
            "columnwidth": {"skin_ini": "skin.ini"}, "score_percent": "default",
            "score_percent_keys": 4, "selection_mod": "Simple", "texture_tweaks": True,
        }
        meta.update(overrides)
        write_text(preset / "preset.json", json.dumps(meta, ensure_ascii=False))
        write_bytes(preset / "skin.ini", make_ini())
        write_text(preset / "tweaks" / "tweaks.json", json.dumps({"stage_light": {"opacity": 0.65}}))
        return meta, preset

    def test_export_applies_categories_and_ships_only_skin_assets(self):
        meta, preset = self._preset()
        before = digest_tree(self.skin)
        destination = self.out / "demo.osk"
        result = ox.export_preset(str(self.skin), meta, destination, stable_config=STABLE)
        self.assertEqual(before, digest_tree(self.skin))
        self.assertEqual(result.path, str(destination.absolute()))
        self.assertEqual(result.preset_id, "p_demo")
        self.assertEqual(result.skin_name, "7912 v1.5 · 演示预设")
        self.assertEqual((result.missing_resources, result.warnings), ((), ()))
        with zipfile.ZipFile(destination) as archive:
            self.assertIsNone(archive.testzip())
            names = archive.namelist()
            self.assertEqual(result.file_count, len(names))
            self.assertEqual(result.byte_count, destination.stat().st_size)
            self.assertEqual(names[0], "skin.ini")
            assert_safe_entries(self, names)
            self.assertEqual({name.split("/")[0] for name in names if "/" in name}, {"Assets", "Custom"})
            for required in ("button-left.png", "drum-hitnormal.ogg", "normal-hitnormal.wav", "bg.jpg",
                             "Assets/Notes/Pastel Palette/Tap- bold/mania-note2H.png",
                             "Assets/score-percent/middle/score-percent.png",
                             "Custom/NoteStudio/rendered/old/mania-note1.png"):
                self.assertIn(required, names)
            for forbidden in ("tweaks.json", "state.json", "settings.json", "README.md",
                              "Custom/notes/old/mapping.json", "Custom/orig/combo/combo-0.png",
                              "Custom/JudgementLine/manifest-shape.json", "previews/cover.png"):
                self.assertNotIn(forbidden, names)
            raw = archive.read("skin.ini")
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            self.assertEqual(raw.count(b"\r\n"), raw.count(b"\n"))
            text = raw.decode("utf-8-sig")
            self.assertIn("// 合成注释：保持此行的编码与格式\r\n[General]\r\nName: 7912 v1.5 · 演示预设\r\n", text)
            self.assertIn("Author: Tester\r\nVersion: 2.5\r\n", text)
            self.assertRegex(text, r"NoteImage0: Custom/NoteStudio/rendered/ns_[^/]+/mania-note1\r?\n")
            self.assertRegex(text, r"NoteImage0H: Custom/NoteStudio/rendered/ns_[^/]+/mania-note1H\r?\n")
            self.assertRegex(text, r"NoteImage0L: Custom/NoteStudio/rendered/ns_[^/]+/mania-note1L\r?\n")
            # Applying a preset's Tap palette also synchronises StageLight
            # colours (Pastel: type 1 white, type 2 light blue).
            clean_text = text.replace("\r", "")
            self.assertIn("ColourLight1: 255,255,255,255", clean_text)
            self.assertIn("ColourLight2: 128,191,255,255", clean_text)
            self.assertIn("ColourLight3: 128,191,255,255", clean_text)
            self.assertIn("ColourLight4: 255,255,255,255", clean_text)
            self.assertIn("StageLight: mania-stage-light-baked", clean_text)
            import io as _io
            with Image.open(_io.BytesIO(archive.read("mania-stage-light-baked.png"))) as exported_light:
                self.assertEqual(exported_light.convert("RGBA").getchannel("A").getextrema(), (166, 166))
            self.assertEqual(archive.read("score-percent.png"), (self.skin / "Assets/score-percent/score-percent.png").read_bytes())
            self.assertEqual(archive.read("selection-mod-autoplay.png"), (self.skin / "Assets/selection-mod/Simple/selection-mod-autoplay.png").read_bytes())
            self.assertEqual(archive.read("combo-0.png"), (self.skin / "combo-0.png").read_bytes())
            self.assertNotIn(b"never-archive-this", raw)

    def test_atomic_write_keeps_existing_target_and_removes_temp_files(self):
        meta, preset = self._preset()
        destination = ox._validate_output(self.out / "existing.osk", (self.skin, preset))
        destination.write_bytes(b"previous-complete-export")

        write_text(preset / "tweaks" / "tweaks.json", "{broken-json")
        with self.assertRaises(ox.OskExportError):
            ox.export_preset(self.skin, meta, destination)
        self.assertEqual(destination.read_bytes(), b"previous-complete-export")

        write_text(preset / "tweaks" / "tweaks.json", json.dumps({"stage_light": {"opacity": 0.5}}))
        with mock.patch.object(ox, "_commit", side_effect=OSError("simulated replace failure")):
            with self.assertRaises(ox.OskExportError):
                ox.export_preset(self.skin, meta, destination)
        self.assertEqual(destination.read_bytes(), b"previous-complete-export")
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["existing.osk"])

        result = ox.export_preset(self.skin, meta, destination, stable_config=STABLE)
        self.assertEqual(result.byte_count, destination.stat().st_size)
        with zipfile.ZipFile(destination) as archive:
            self.assertIsNone(archive.testzip())
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["existing.osk"])

    def test_rejects_output_inside_inputs_or_with_wrong_extension(self):
        meta, preset = self._preset()
        attempts = [
            self.skin / "native.osk", self.skin / "Assets" / "native.osk",
            self.skin / "Assets" / ".." / "native.osk", preset / "native.osk",
            preset / "nested" / "native.osk", self.skin / "skin.ini", self.out / "wrong.zip",
        ]
        before = digest_tree(self.skin)
        for destination in attempts:
            with self.subTest(destination=str(destination)):
                with self.assertRaises(ox.OskExportError):
                    ox.export_preset(self.skin, meta, destination)
        self.assertFalse((self.skin / "native.osk").exists())
        self.assertFalse((preset / "native.osk").exists())
        self.assertFalse(self.out.exists())
        self.assertEqual(before, digest_tree(self.skin))
        fake_dir = self.out / "directory.osk"
        fake_dir.mkdir(parents=True)
        with self.assertRaises(ox.OskExportError):
            ox.export_preset(self.skin, meta, fake_dir)
        with self.assertRaises(ox.OskExportError):
            ox.export_all_presets(self.skin, self.tmp / "presets", self.skin / "exports")
        with self.assertRaises(ox.OskExportError):
            ox.export_all_presets(self.skin, self.tmp / "presets", self.tmp / "presets")
        self.assertFalse((self.skin / "exports").exists())

    def test_missing_resources_and_snapshots_are_reported(self):
        meta, preset = self._preset(score_percent="missing-sp", selection_mod="missing-sm")
        shutil.rmtree(preset / "tweaks")
        result = ox.export_preset(self.skin, meta, self.out / "missing.osk", stable_config=STABLE)
        self.assertEqual(set(result.missing_resources), {
            "tweaks", "score-percent/missing-sp", "selection-mod/missing-sm",
        })
        self.assertTrue(any("score-percent missing-sp" in w for w in result.warnings))
        self.assertTrue(any("selection-mod missing-sm" in w for w in result.warnings))
        self.assertTrue(Path(result.path).is_file())

        meta2, preset2 = self._preset("p_missing", "缺资源", notes=None,
                                     columnwidth={"skin_ini": "skin.ini"}, score_percent=None,
                                     selection_mod=None, texture_tweaks=False)
        (preset2 / "skin.ini").unlink()
        result2 = ox.export_preset(self.skin, preset2, self.out / "missing-cw.osk", stable_config=STABLE)
        self.assertEqual(result2.missing_resources, ("columnwidth/skin.ini",))
        self.assertEqual(result2.warnings, ("column width (snapshot missing)",))

        meta3, _ = self._preset("p_missing_note", "缺音符",
                                notes={"palette": "Pastel Palette", "tap": "Tap- absent", "ln": "LN- nail"},
                                score_percent=None, selection_mod=None, texture_tweaks=False)
        result3 = ox.export_preset(self.skin, meta3, self.out / "missing-note.osk", stable_config=STABLE)
        self.assertIn("notes/Pastel Palette/Tap- absent", result3.missing_resources)
        self.assertTrue(any("Tap- absent" in w for w in result3.warnings))

    def test_texture_tweaks_update_root_art_but_originals_never_ship(self):
        meta, preset = self._preset(notes=None, columnwidth=None, score_percent=None,
                                    selection_mod=None, texture_tweaks=True)
        write_text(preset / "tweaks" / "tweaks.json", json.dumps({"combo": {"color": "#ff0000"}}))
        tuned = preset / "tweaks" / "combo" / "combo-0.png"
        make_png(tuned, "lime")
        result = ox.export_preset(self.skin, meta, self.out / "tuned.osk", stable_config=STABLE)
        self.assertEqual((result.missing_resources, result.warnings), ((), ()))
        with zipfile.ZipFile(result.path) as archive:
            names = archive.namelist()
            assert_safe_entries(self, names)
            self.assertEqual(archive.read("combo-0.png"), tuned.read_bytes())
            self.assertFalse(any(name.startswith("Custom/orig/") for name in names))
            self.assertIn("combo-0@2x.png", names)
            self.assertNotIn("tweaks.json", names)
            self.assertNotIn("private_marker", archive.read("skin.ini").decode("utf-8-sig"))
        self.assertEqual(Image.open(self.skin / "combo-0.png").convert("RGBA").getpixel((0, 0)), (255, 0, 0, 255))

        meta_plain, preset_plain = self._preset("p_plain", "不打包贴图", notes=None, columnwidth=None,
                                                score_percent=None, selection_mod=None, texture_tweaks=False)
        shutil.rmtree(preset_plain / "tweaks")
        shutil.copytree(preset / "tweaks", preset_plain / "tweaks")
        plain = ox.export_preset(self.skin, meta_plain, self.out / "plain.osk", stable_config=STABLE)
        with zipfile.ZipFile(plain.path) as archive:
            self.assertEqual(archive.read("combo-0.png"), (self.skin / "combo-0.png").read_bytes())
            self.assertNotIn("Custom/orig/combo/combo-0.png", archive.namelist())

    def test_legacy_assets_custom_is_kept_for_migration_then_packaged(self):
        legacy_file = self.skin / "Assets" / "Custom" / "notes" / "legacy" / "mania-note1.png"
        make_png(legacy_file, "teal")
        write_text(legacy_file.parent / "mapping.json", '{"rules": "working metadata"}')
        meta, preset = self._preset(notes=None, score_percent=None, selection_mod=None, texture_tweaks=False)
        shutil.rmtree(preset / "tweaks")
        snapshot = make_ini(bom=False, crlf=False).decode("utf-8").replace(
            "Assets/Notes/Old Placeholder/Tap- old/mania-note1",
            "Assets/Custom/notes/legacy/mania-note1").encode("utf-8")
        write_bytes(preset / "skin.ini", snapshot)
        result = ox.export_preset(self.skin, meta, self.out / "legacy.osk", stable_config=STABLE)
        self.assertEqual(result.warnings, ())
        with zipfile.ZipFile(result.path) as archive:
            names = archive.namelist()
            assert_safe_entries(self, names)
            self.assertIn("Custom/notes/legacy/mania-note1.png", names)
            self.assertNotIn("Assets/Custom/notes/legacy/mania-note1.png", names)
            self.assertNotIn("Custom/notes/legacy/mapping.json", names)
            text = archive.read("skin.ini").decode("utf-8")
            self.assertIn("NoteImage0: Custom/notes/legacy/mania-note1", text)
            self.assertNotIn("Assets/Custom/notes", text)
        self.assertTrue(legacy_file.is_file(), "the staged migration must not move the real skin's legacy asset")

    def test_notes_without_snapshot_rewrite_from_assets_and_accept_path(self):
        meta, preset = self._preset("p_fallback", "旧版回退", columnwidth=None,
                                    score_percent=None, selection_mod=None, texture_tweaks=False)
        (preset / "skin.ini").unlink()
        shutil.rmtree(preset / "tweaks")
        result = ox.export_preset(self.skin, str(preset), self.out / "fallback.osk", stable_config=STABLE)
        self.assertEqual((result.missing_resources, result.warnings), ((), ()))
        with zipfile.ZipFile(result.path) as archive:
            names = archive.namelist()
            assert_safe_entries(self, names)
            self.assertIn("Assets/Notes/Pastel Palette/Tap- bold/mania-note1.png", names)
            self.assertIn("Assets/Notes/Pastel Palette/LN- nail/mania-note1L.png", names)
            self.assertNotIn("mania-note1.png", names)
            self.assertEqual(archive.read("Assets/Notes/Pastel Palette/Tap- bold/mania-note1.png"),
                             (self.skin / "Assets/Notes/Pastel Palette/Tap- bold/mania-note1.png").read_bytes())
            text = archive.read("skin.ini").decode("utf-8-sig")
            self.assertIn("Name: 7912 v1.5 · 旧版回退", text)
            self.assertRegex(text, r"NoteImage0: Custom/NoteStudio/rendered/ns_[^/]+/mania-note1\r?\n")
            self.assertRegex(text, r"NoteImage0L: Custom/NoteStudio/rendered/ns_[^/]+/mania-note1L\r?\n")
            self.assertTrue(any("NoteStudio/rendered/" in name and name.endswith(".png") for name in names))
            self.assertNotIn("Old Placeholder", text)

    def test_filenames_are_sanitized_and_batch_names_do_not_collide(self):
        suggested = ox.suggest_export_filename('../../A:B*?<>|"\r\n.. ')
        self.assertEqual(Path(suggested).name, suggested)
        self.assertTrue(suggested.startswith("7912 v1.5 · "))
        self.assertTrue(suggested.endswith(".osk"))
        self.assertNotRegex(suggested, r'[<>:"/\\|?*\x00-\x1f]')
        self.assertFalse(Path(suggested).stem.endswith(" "))
        long_name = ox.suggest_export_filename("音符" * 200)
        self.assertLessEqual(len(long_name.encode("utf-16-le")) // 2, 190)
        self.assertTrue(long_name.endswith(".osk"))

        presets = self.tmp / "batch_presets"
        for number, preset_id in enumerate(("p_a", "p_b"), 1):
            pdir = presets / preset_id
            write_text(pdir / "preset.json", json.dumps({
                "id": preset_id, "name": "Same:Name" if number == 1 else "Same?Name",
                "created": f"2026-01-0{number}T00:00:00", "notes": None,
            }))
        results = ox.export_all_presets(self.skin, presets, self.out / "batch", stable_config=STABLE)
        self.assertEqual(len(results), 2)
        self.assertEqual(len({Path(r.path).name.casefold() for r in results}), 2)
        self.assertEqual([r.preset_name for r in results], ["Same:Name", "Same?Name"])
        self.assertTrue(Path(results[1].path).stem.endswith(" (2)"))
        for result in results:
            with zipfile.ZipFile(result.path) as archive:
                text = archive.read("skin.ini").decode("utf-8-sig")
                self.assertIn("Name: 7912 v1.5 · " + result.preset_name, text)

        injected, injected_dir = self._preset("p_name", "Bad\n[General]\nName: hijacked",
                                              notes=None, columnwidth=None, score_percent=None,
                                              selection_mod=None, texture_tweaks=False)
        shutil.rmtree(injected_dir / "tweaks")
        result = ox.export_preset(self.skin, injected, self.out / "name.osk", stable_config=STABLE)
        self.assertNotIn("\n", result.skin_name)
        self.assertEqual(result.skin_name, "7912 v1.5 · Bad [General] Name: hijacked")
        with zipfile.ZipFile(result.path) as archive:
            text = archive.read("skin.ini").decode("utf-8-sig")
            self.assertTrue(text.startswith("// 合成注释：保持此行的编码与格式\r\n[General]\r\nName: 7912 v1.5 · Bad [General] Name: hijacked\r\n"))
            self.assertEqual(len(re.findall(r"(?m)^\[General\]\s*$", text)), 1)

    def test_name_rewrite_preserves_bom_crlf_utf16_and_legacy_code_page(self):
        name = "7912 v1.5 · 测试"
        original = make_ini(bom=True, crlf=True)
        updated = ox._set_general_name(original, name)
        self.assertTrue(updated.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(updated.count(b"\r\n"), updated.count(b"\n"))
        self.assertIn(("Name: " + name + "\r\n").encode("utf-8"), updated)
        self.assertIn("Author: Tester\r\nVersion: 2.5\r\n".encode("utf-8"), updated)

        utf16_text = "[General]\r\nName: old\r\nAuthor: 保留\r\n\r\n[Mania]\r\nKeys: 4\r\n"
        utf16_original = b"\xff\xfe" + utf16_text.encode("utf-16-le")
        utf16_updated = ox._set_general_name(utf16_original, name)
        self.assertTrue(utf16_updated.startswith(b"\xff\xfe"))
        decoded = utf16_updated[2:].decode("utf-16-le")
        self.assertIn("Name: " + name + "\r\nAuthor: 保留\r\n", decoded)
        self.assertEqual(decoded.count("\r\n"), decoded.count("\n"))

        ansi_text = "[General]\nName: 旧名\nAuthor: 测试\n"
        ansi_updated = ox._set_general_name(ansi_text.encode("gb18030"), name)
        self.assertFalse(ansi_updated.startswith(b"\xef\xbb\xbf"))
        with self.assertRaises(UnicodeDecodeError):
            ansi_updated.decode("utf-8")
        self.assertEqual(ansi_updated.decode("gb18030"), "[General]\nName: " + name + "\nAuthor: 测试\n")

        inserted = ox._set_general_name(b"[Colours]\nName: Keep\r\n", name)
        self.assertEqual(inserted, ("[General]\r\nName: " + name + "\r\n\r\n[Colours]\nName: Keep\r\n").encode("utf-8"))
        no_name = ox._set_general_name(b"[General]\r\nAuthor: Tester\r\n", name)
        self.assertEqual(no_name, ("[General]\r\nName: " + name + "\r\nAuthor: Tester\r\n").encode("utf-8"))

    @unittest.skipUnless(
        (REAL_SKIN / "skin.ini").is_file() and (REAL_SKIN / "Assets" / "Notes").is_dir()
        and (REPO / "presets").is_dir(),
        "requires the deployed 7912 skin for the read-only integration check",
    )
    def test_all_nine_deployed_presets_and_isolated_round_trip(self):
        skin = REAL_SKIN
        presets_dir = REPO / "presets"
        state_paths = (skin / "skin.ini", skin / "tweaks.json", REPO / "settings.json", REPO / "state.json")
        state_before = {str(path): path.read_bytes() for path in state_paths if path.is_file()}
        publishable_before = digest_tree_subset(skin)
        with tempfile.TemporaryDirectory(prefix="dev9-osk-real-") as td:
            out = Path(td) / "exports"
            results = ox.export_all_presets(skin, presets_dir, out, stable_config=STABLE)
            self.assertEqual(len(results), 9)
            sc = ox._runtime()
            metas = sc.load_presets(str(presets_dir))
            self.assertEqual([r.preset_id for r in results], [m["id"] for m in metas])
            self.assertEqual(len({Path(r.path).name.casefold() for r in results}), 9)
            fingerprints = set()
            for result, meta in zip(results, metas):
                self.assertEqual((result.missing_resources, result.warnings), ((), ()))
                expected_skin_name = f"7912 v1.5 · {meta['name']}"
                self.assertEqual(result.skin_name, expected_skin_name)
                with zipfile.ZipFile(result.path) as archive:
                    self.assertIsNone(archive.testzip())
                    names = archive.namelist()
                    assert_safe_entries(self, names)
                    self.assertEqual(result.file_count, len(names))
                    self.assertEqual(result.byte_count, Path(result.path).stat().st_size)
                    self.assertIn("skin.ini", names)
                    self.assertTrue(all("/" not in name or name.split("/")[0] in {"Assets", "Custom"} for name in names))
                    self.assertTrue(all(not any(part.casefold() in FORBIDDEN_DIRS for part in PurePosixPath(name).parts) for name in names))
                    self.assertFalse(any(PurePosixPath(name).suffix.casefold() not in {".ini", ".png", ".ogg", ".wav"} for name in names))
                    raw = archive.read("skin.ini")
                    self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
                    self.assertEqual(raw.count(b"\r\n"), raw.count(b"\n"))
                    text = raw.decode("utf-8-sig")
                    general = re.search(r"(?ms)^\[General\]\s*\n(.*?)(?=^\[)", text).group(1)
                    ini_name = re.search(r"(?im)^\s*Name\s*:\s*(.+?)\s*$", general).group(1)
                    self.assertEqual(ini_name, expected_skin_name)
                    note_values = []
                    for match in re.finditer(r"(?im)^\s*NoteImage\d+[HL]?\s*:\s*(.+?)\s*$", text):
                        value = match.group(1).strip()
                        if value not in note_values:
                            note_values.append(value)
                        self.assertTrue(any((value + ext) in names or (value + "-0" + ext) in names for ext in (".png", ".jpg", ".jpeg")), value)
                    first_block = re.search(r"(?ms)^\[Mania\]\s*\n(.*?)(?=^\[|\Z)", text).group(1)
                    note0 = re.search(r"(?im)^\s*NoteImage0\s*:\s*(.+?)\s*$", first_block).group(1)
                    note0l = re.search(r"(?im)^\s*NoteImage0L\s*:\s*(.+?)\s*$", first_block).group(1)
                    selection = meta["notes"]
                    tap_name = selection.get("tap") or selection.get("ln")
                    if note0.startswith("Custom/NoteStudio/rendered/"):
                        # Mappable old Notes metadata is applied through the
                        # current Note Studio engine and exports its real output.
                        self.assertRegex(note0, r"^Custom/NoteStudio/rendered/ns_[^/]+/mania-note1$")
                        self.assertRegex(note0l, r"^Custom/NoteStudio/rendered/ns_[^/]+/mania-note1L$")
                    else:
                        # O2jam / unmappable legacy packs keep their old path.
                        self.assertIn(f"Assets/Notes/{selection['palette']}/{tap_name}/", note0)
                        self.assertIn(f"Assets/Notes/{selection['palette']}/{selection['ln']}/", note0l)
                    self.assertTrue(note0l.endswith("L"))
                    score_hash = hashlib.sha256(archive.read("score-percent.png")).hexdigest()
                    default_score = hashlib.sha256((skin / "Assets/score-percent/score-percent.png").read_bytes()).hexdigest()
                    if meta.get("score_percent") == "default":
                        self.assertEqual(score_hash, default_score)
                    elif meta.get("score_percent") == "middle":
                        self.assertNotEqual(score_hash, default_score)
                    selected_mod = meta.get("selection_mod")
                    if selected_mod:
                        mod_source = skin / "Assets" / "selection-mod" / selected_mod / "selection-mod-autoplay.png"
                        self.assertEqual(archive.read("selection-mod-autoplay.png"), mod_source.read_bytes())
                    fingerprints.add((tuple(note_values), score_hash, hashlib.sha256(archive.read("selection-mod-autoplay.png")).hexdigest()))
            self.assertEqual(len(fingerprints), 9)

            target = next(r for r in results if r.preset_name == "O2jam style")
            extracted = Path(td) / "extracted"
            with zipfile.ZipFile(target.path) as archive:
                for info in archive.infolist():
                    ox._validate_archive_name(info.filename)
                archive.extractall(extracted)
            self.assertTrue(sc._looks_like_skin_root(str(extracted)))
            loaded_ini = SkinIni.load(str(extracted / "skin.ini"))
            self.assertEqual(loaded_ini.get("General", "Name"), target.skin_name)
            model = sc.SkinModel(str(extracted / "Assets"))
            self.assertIsNotNone(model.scheme_by_name("Vivid Palette", "Tap- o2jam"))
            self.assertIsNotNone(model.scheme_by_name("Vivid Palette", "LN- o2jam"))
            self.assertEqual(sc.current_notes_selection(str(extracted)), ("Vivid Palette", "Tap- o2jam", "LN- o2jam"))
            self.assertFalse((extracted / "7912 Skin Customizer").exists())
            reexport = ox.export_preset(extracted, metas[results.index(target)], out / "roundtrip.osk", stable_config=STABLE)
            self.assertEqual((reexport.missing_resources, reexport.warnings), ((), ()))
            self.assertEqual(archive_hashes(target.path), archive_hashes(reexport.path))

        self.assertEqual(publishable_before, digest_tree_subset(skin))
        self.assertEqual(state_before, {name: Path(name).read_bytes() for name in state_before})


def digest_tree_subset(skin):
    digest = hashlib.sha256()
    skipped = {".git", "7912 Skin Customizer", "Skin Customizer", "backup", "previews", "__pycache__"}
    for dirpath, dirnames, filenames in os.walk(skin):
        dirnames[:] = sorted(name for name in dirnames if name.casefold() not in {d.casefold() for d in skipped})
        for name in sorted(filenames):
            path = Path(dirpath) / name
            digest.update(path.relative_to(skin).as_posix().encode("utf-8") + b"\0")
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


if __name__ == "__main__":
    unittest.main(verbosity=2)
