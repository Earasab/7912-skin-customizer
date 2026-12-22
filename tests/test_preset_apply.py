# -*- coding: utf-8 -*-
"""Shared preset planner: ordering, dry-run forwarding, diagnostics and fallback messages."""
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data.preset_apply import PresetOp, build_preset_plan, ring_fallback_messages


class Scheme:
    def __init__(self, provides_tap=False, provides_ln=False, has_head=False):
        self.provides_tap = provides_tap
        self.provides_ln = provides_ln
        self.has_head = has_head


class Model:
    score_percent = [{"name": "default", "assets": ["sp"]}]
    selection_mods = [{"name": "Simple", "assets": ["sm"]}]

    def __init__(self):
        self.schemes = {"Tap- bold": Scheme(provides_tap=True, has_head=True), "LN- nail": Scheme(provides_ln=True, has_head=True)}

    def scheme_by_name(self, palette, name):
        return self.schemes.get(name) if palette == "Pastel Palette" else None


class Planner(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="dev9-plan-")
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root, self.preset = base / "skin", base / "preset"
        (self.root / "Assets" / "Notes").mkdir(parents=True)
        (self.root / "skin.ini").write_text("[Mania]\nKeys: 4\n", encoding="utf-8")
        (self.preset / "tweaks").mkdir(parents=True)
        (self.preset / "tweaks" / "tweaks.json").write_text(json.dumps({
            "stage_light": {"opacity": 0.5}, "note_custom": {"applied": {"1": {}}},
        }), encoding="utf-8")
        (self.preset / "skin.ini").write_text("[Mania]\nKeys: 4\n", encoding="utf-8")
        self.calls = []
        planner = self

        def recorder(label, result=None):
            def call(*args, **kwargs):
                planner.calls.append((label, args, kwargs))
                return {"ok": True} if result is None else result
            return call
        ns = SimpleNamespace(
            generate_schemes=recorder("studio_generate", {"tap": {"id": "t1"}, "ln": {"id": "l1"}}),
            apply_schemes=recorder("studio"),
        )
        self.runtime = SimpleNamespace(
            PRESET_INI="skin.ini", _ns=ns,
            current_notes_selection=lambda root: ("Pastel Palette", "Tap- bold", "LN- nail"),
            _norm_score_percent_keys=lambda value, default: value or default,
            refresh_ring_after_change=recorder("ring"), sync_stage_light_after_change=recorder("stage"),
            assign=None,
        )
        for name in ("apply_preset_tweaks", "apply_ini_snapshot", "rewrite_notes", "apply_scheme",
                     "apply_preset_note_custom", "clear_note_studio_applied", "apply_score_percent_preset",
                     "apply_selection_mod"):
            setattr(self.runtime, name, recorder(name))

    def meta(self, **extra):
        m = {"name": "Demo", "dir": str(self.preset), "texture_tweaks": True,
             "notes": {"palette": "Pastel Palette", "tap": "Tap- bold", "ln": "LN- nail"},
             "columnwidth": {"skin_ini": "skin.ini"}, "score_percent": "default", "score_percent_keys": 7,
             "selection_mod": "Simple"}
        m.update(extra)
        return m

    def test_full_plan_order_arguments_and_dry_run(self):
        plan = build_preset_plan(self.root, self.meta(), Model(), runtime=self.runtime, stable_config={"width": 1920, "height": 1080})
        self.assertEqual([op.label for op in plan.ops], [
            "Tweaks", "skin.ini snapshot", "Note Studio migrated", "Custom Notes",
            "Score Percent", "Selection Mod", "Judgment line", "Stage light"])
        self.assertTrue(all(isinstance(op, PresetOp) for op in plan.ops))
        self.assertEqual((plan.skipped, plan.missing_resources, plan.warnings), ([], [], []))
        # Planning alone performs no writes.
        self.assertEqual(self.calls, [])
        results = [op.run(dry_run=False) for op in plan.ops]
        self.assertTrue(all(r == {"ok": True} for r in results))
        self.assertEqual(len(self.calls), len(plan.ops) + 1)
        self.assertTrue(all(kw["dry_run"] is False for label, _args, kw in self.calls if label not in ("studio_generate", "studio")))
        by_name = {label: (args, kw) for label, args, kw in self.calls}
        self.assertEqual(by_name["apply_preset_tweaks"][1]["include_textures"], True)
        self.assertEqual(by_name["studio_generate"][0][1:], ("Tap- bold", "LN- nail", "pastel"))
        self.assertEqual(by_name["studio"][0][1:], ("t1", "l1"))
        self.assertEqual(by_name["apply_score_percent_preset"][0][2], 7)
        self.assertEqual(by_name["apply_score_percent_preset"][1]["stable_config"], {"width": 1920, "height": 1080})
        self.assertEqual(by_name["apply_preset_note_custom"][0][1:], (str(self.preset), True))

    def test_missing_resources_and_legacy_fallback_diagnostics(self):
        os.unlink(self.preset / "skin.ini")
        os.unlink(self.root / "skin.ini")  # force the old no-snapshot scheme-copy fallback
        (self.preset / "tweaks" / "tweaks.json").unlink()
        meta = self.meta(columnwidth={"skin_ini": "skin.ini"}, notes={"palette": "Pastel Palette", "tap": "Tap- bold", "ln": "LN- absent"},
                         score_percent="missing-sp", selection_mod="missing-sm", texture_tweaks=False)
        plan = build_preset_plan(self.root, meta, Model(), runtime=self.runtime)
        self.assertEqual(plan.missing_resources, ["columnwidth/skin.ini", "notes/Pastel Palette/LN- absent",
                                                  "score-percent/missing-sp", "selection-mod/missing-sm"])
        self.assertIn("column width (snapshot missing)", plan.warnings)
        self.assertIn("notes Pastel Palette/LN- absent (not found in source)", plan.warnings)
        self.assertIn("ln Pastel Palette/LN- absent (not found in source)", plan.skipped)
        self.assertIn("score-percent missing-sp (not found in source)", plan.warnings)
        self.assertEqual([op.label for op in plan.ops], ["Tweaks", "Notes", "Custom Notes", "Note Studio state", "Judgment line"])
        self.assertEqual(plan.ops[1].func, self.runtime.apply_scheme)

    def test_draft_and_studio_snapshots_short_circuit_legacy_paths(self):
        meta = self.meta(notes={"studio": {"tap": "t1", "ln": "l1"}}, texture_tweaks=False, score_percent=None, selection_mod=None, columnwidth=None)
        plan = build_preset_plan(self.root, meta, Model(), runtime=self.runtime)
        self.assertEqual([op.label for op in plan.ops], ["Tweaks", "skin.ini snapshot", "Note Studio", "Custom Notes", "Judgment line", "Stage light"])
        self.assertIs(plan.ops[2].func, self.runtime._ns.apply_schemes)
        self.assertEqual(plan.ops[0].kwargs["include_textures"], False)
        meta["notes"] = {"studio_draft": {"tap_shape": {"name": "t"}, "ln_shape": {"name": "l"}, "palette": {"colors": {}}}}
        plan = build_preset_plan(self.root, meta, Model(), runtime=self.runtime)
        self.assertEqual([op.label for op in plan.ops], ["Tweaks", "skin.ini snapshot", "Note Studio draft", "Custom Notes", "Judgment line", "Stage light"])
        self.assertEqual(plan.ops[2].run(dry_run=True), {"ok": True, "dry_run": True})
        with self.assertRaises(ValueError):
            build_preset_plan(self.root, self.meta(notes="broken"), Model(), runtime=self.runtime)

    def test_ring_fallback_messages_are_deduplicated(self):
        infos = [{"auto_line": True, "auto_line_error": "needs circle note texture"},
                 {"auto_line": True, "auto_line_error": "needs circle note texture"},
                 {"auto_line": True, "error": "disk full"}, {"ok": True}, None]
        self.assertEqual(ring_fallback_messages(infos), [
            "judgment line: ring mode needs circle notes — switched to line mode",
            "judgment line: ring textures could not be regenerated — switched to line mode (disk full)"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
