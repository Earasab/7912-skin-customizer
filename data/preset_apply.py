# -*- coding: utf-8 -*-
"""Plan a preset application once; App and .osk export execute the same operations.

Planning is read-only: it resolves the preset's categories and returns deferred operations.
The caller supplies the transaction: App wraps them in one rollback-capable snapshot, while
export runs them against a disposable skin copy and reports missing resources as warnings.
"""
from collections.abc import Mapping
from dataclasses import dataclass, field
import json
import os
import re

LEGACY_POLLUTED_16K_COLOUR1 = "159,255,255,204"
LEGACY_DEFAULT_TRACK_COLOUR = "0,0,0,204"


def sanitize_legacy_column_colours(path, dry_run=False):
    """Repair the old snapshot pollution ``16K Colour1: 159,255,255,204``.

    Only the known all-black 16 columns pattern is touched; a deliberately
    coloured 16K track is left alone. Other lines, spacing, comments, BOM and
    line endings stay byte-for-byte intact.
    """
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return {"ok": False, "changed": 0, "written": []}
    bom = raw.startswith(b"\xef\xbb\xbf")
    try:
        text = raw[3 if bom else 0:].decode("utf-8")
    except UnicodeDecodeError:
        return {"ok": False, "changed": 0, "written": []}
    lines = text.splitlines(keepends=True)
    field = re.compile(r"^([ \t]*)(Keys|Colour\d+)[ \t]*:[ \t]*([^/\r\n]*?)([ \t]*(?://[^\r\n]*)?)(\r?\n?)$")
    changed = 0
    i = 0
    while i < len(lines):
        header = re.match(r"^[ \t]*\[([^\]]+)\][ \t]*\r?\n?$", lines[i])
        if not header:
            i += 1
            continue
        is_mania = header.group(1).strip().lower() == "mania"
        j = i + 1
        while j < len(lines) and not re.match(r"^[ \t]*\[[^\]]+\][ \t]*\r?\n?$", lines[j]):
            j += 1
        if is_mania:
            found = {}
            for k in range(i + 1, j):
                m = field.match(lines[k])
                if m:
                    found[m.group(2).lower()] = (k, m)
            def value(key):
                item = found.get(key)
                return item[1].group(3).replace(" ", "") if item else None
            colours = [value("colour%d" % n) for n in range(1, 17)]
            if (value("keys") == "16" and colours[0] == LEGACY_POLLUTED_16K_COLOUR1
                    and all(v == LEGACY_DEFAULT_TRACK_COLOUR for v in colours[1:])):
                k, m = found["colour1"]
                lines[k] = lines[k][:m.start(3)] + LEGACY_DEFAULT_TRACK_COLOUR + m.group(4) + m.group(5)
                changed += 1
        i = j
    if changed and not dry_run:
        out = "".join(lines).encode("utf-8")
        if bom:
            out = b"\xef\xbb\xbf" + out
        tmp = path + ".colour-repair.tmp"
        with open(tmp, "wb") as f:
            f.write(out)
        os.replace(tmp, path)
    return {"ok": True, "changed": changed, "written": [os.path.basename(path)] if changed and not dry_run else []}


@dataclass(frozen=True)
class PresetOp:
    label: str
    func: object
    args: tuple = ()
    kwargs: dict = field(default_factory=dict)

    def run(self, dry_run=False):
        return self.func(*self.args, dry_run=dry_run, **self.kwargs)


@dataclass
class PresetPlan:
    ops: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    missing_resources: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


def _add_once(items, message):
    if message not in items:
        items.append(message)


def _tweaks_hints(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return (bool(((data.get("note_custom") or {}).get("applied") or {})),
                bool(data.get("stage_light")))
    except (OSError, ValueError, TypeError, AttributeError):
        return False, False


def _plan_notes(sc, plan, root, model, notes, legacy_fallback):
    ns = sc._ns
    studio = notes.get("studio")
    if isinstance(studio, Mapping) and (studio.get("tap") or studio.get("ln")):
        plan.ops.append(PresetOp("Note Studio", ns.apply_schemes,
                                 (root, studio.get("tap"), studio.get("ln"))))
        return
    draft = notes.get("studio_draft")
    label = "Note Studio draft"
    if not isinstance(draft, Mapping):
        from data import preset_notes
        draft = preset_notes.legacy_studio_draft(notes)
        label = "Note Studio migrated"
    if isinstance(draft, Mapping) and draft.get("tap_shape") and draft.get("ln_shape"):
        def draft_op(r, dry_run=False):
            if dry_run:
                return {"ok": True, "dry_run": True}
            gen = ns.generate_schemes(r, draft.get("tap_shape"), draft.get("ln_shape"),
                                      draft.get("palette"), tap=True, ln=True)
            return ns.apply_schemes(r, gen["tap"]["id"], gen["ln"]["id"])
        plan.ops.append(PresetOp(label, draft_op, (root,)))
        return
    pal = notes.get("palette")
    tap_name, ln_name = notes.get("tap"), notes.get("ln")
    root_ini = os.path.join(root, "skin.ini")
    has_notes_dir = (os.path.isdir(os.path.join(root, "Assets", "Notes"))
                     or os.path.isdir(os.path.join(root, "Notes")))
    if os.path.isfile(root_ini) and has_notes_dir and pal:
        cur_sel = sc.current_notes_selection(root)
        eff_tap, eff_ln = tap_name, ln_name
        if not eff_tap and eff_ln:
            s_ln = model.scheme_by_name(pal, eff_ln)
            eff_tap = eff_ln if (s_ln and s_ln.provides_tap) else (cur_sel[1] if cur_sel else None)
        if not eff_ln and eff_tap:
            s_tap = model.scheme_by_name(pal, eff_tap)
            eff_ln = eff_tap if (s_tap and s_tap.provides_ln) else (cur_sel[2] if cur_sel else None)
        if eff_tap and eff_ln:
            s_ln = model.scheme_by_name(pal, eff_ln)
            hmode = "ln" if (s_ln and s_ln.has_head) else "tap"
            for chosen in dict.fromkeys((eff_tap, eff_ln)):
                if model.scheme_by_name(pal, chosen) is None:
                    _add_once(plan.missing_resources, f"notes/{pal}/{chosen}")
                    _add_once(plan.warnings, f"notes {pal}/{chosen} (not found in source)")
            plan.ops.append(PresetOp("Notes", sc.rewrite_notes, (root, pal, eff_tap, eff_ln),
                                     {"head_mode": hmode, "keep_custom": True}))
        else:
            plan.skipped.append(f"notes {pal}/{tap_name}/{ln_name} (incomplete)")
            _add_once(plan.missing_resources, f"notes/{pal}/{tap_name or ''}/{ln_name or ''}")
            _add_once(plan.warnings, f"notes {pal}/{tap_name}/{ln_name} (incomplete)")
    elif legacy_fallback:
        for name, kind in ((tap_name, "tap"), (ln_name, "ln")):
            if not name:
                continue
            scheme = model.scheme_by_name(pal, name)
            if scheme:
                plan.ops.append(PresetOp("Notes", sc.apply_scheme, (root, scheme)))
            else:
                plan.skipped.append(f"{kind} {pal}/{name} (not found in source)")
                _add_once(plan.missing_resources, f"notes/{pal}/{name}")
                _add_once(plan.warnings, f"notes {pal}/{name} (not found in source)")
    else:
        _add_once(plan.missing_resources, f"notes/{pal or ''}/{tap_name or ''}/{ln_name or ''}")
        _add_once(plan.warnings, f"notes {pal}/{tap_name}/{ln_name} (source notes missing)")


def build_preset_plan(root, meta, model, runtime=None, stable_config=None):
    """Resolve all preset categories into ordered operations and diagnostics."""
    if runtime is None:
        import skin_customizer as runtime
    sc = runtime
    root = os.fspath(root)
    preset_dir = os.fspath(meta.get("dir") or "")
    plan = PresetPlan()
    tweaks_dir = os.path.join(preset_dir, "tweaks")
    tweaks_file = os.path.join(tweaks_dir, "tweaks.json")
    include_textures = meta.get("texture_tweaks") is not False

    if os.path.isdir(tweaks_dir):
        if include_textures and meta.get("texture_tweaks") is True and not os.path.isfile(tweaks_file):
            _add_once(plan.missing_resources, "tweaks/tweaks.json")
            _add_once(plan.warnings, "texture tweaks snapshot missing")
        plan.ops.append(PresetOp("Tweaks", sc.apply_preset_tweaks, (root, preset_dir),
                                 {"include_textures": include_textures}))
    elif meta.get("texture_tweaks") is True:
        _add_once(plan.missing_resources, "tweaks")
        _add_once(plan.warnings, "texture tweaks snapshot missing")

    notes, columnwidth = meta.get("notes"), meta.get("columnwidth")
    if notes is not None and not isinstance(notes, Mapping):
        raise ValueError("invalid preset notes metadata")
    preset_ini = os.path.join(preset_dir, sc.PRESET_INI)
    has_snapshot = os.path.isfile(preset_ini)
    if (notes or columnwidth) and has_snapshot:
        variant = {"name": f"preset:{meta.get('name', '')}", "file": preset_ini}
        plan.ops.append(PresetOp("skin.ini snapshot", sc.apply_ini_snapshot, (root, variant)))
        if notes:
            _plan_notes(sc, plan, root, model, notes, legacy_fallback=False)
    elif notes:
        if columnwidth:
            _add_once(plan.missing_resources, "columnwidth/skin.ini")
            _add_once(plan.warnings, "column width (snapshot missing)")
        _plan_notes(sc, plan, root, model, notes, legacy_fallback=True)
    elif columnwidth:
        _add_once(plan.missing_resources, "columnwidth/skin.ini")
        _add_once(plan.warnings, "column width (snapshot missing)")

    baseline_restored = bool(notes or (columnwidth and has_snapshot))
    has_custom_note, has_stage_snapshot = _tweaks_hints(tweaks_file)
    if baseline_restored or has_custom_note:
        plan.ops.append(PresetOp("Custom Notes", sc.apply_preset_note_custom,
                                 (root, preset_dir, baseline_restored)))
    if notes and not notes.get("studio") and not notes.get("studio_draft"):
        from data import preset_notes
        if preset_notes.legacy_studio_draft(notes) is None:
            plan.ops.append(PresetOp("Note Studio state", sc.clear_note_studio_applied, (root,)))

    score = meta.get("score_percent")
    if score:
        variant = next((s for s in model.score_percent if s["name"] == score), None)
        if variant:
            plan.ops.append(PresetOp("Score Percent", sc.apply_score_percent_preset,
                                     (root, variant, sc._norm_score_percent_keys(meta.get("score_percent_keys"), 4)),
                                     {"stable_config": stable_config}))
        else:
            _add_once(plan.missing_resources, f"score-percent/{score}")
            _add_once(plan.warnings, f"score-percent {score} (not found in source)")

    selection = meta.get("selection_mod")
    if selection:
        variant = next((s for s in model.selection_mods if s["name"] == selection), None)
        if variant:
            plan.ops.append(PresetOp("Selection Mod", sc.apply_selection_mod, (root, variant)))
        else:
            _add_once(plan.missing_resources, f"selection-mod/{selection}")
            _add_once(plan.warnings, f"selection-mod {selection} (not found in source)")

    plan.ops.append(PresetOp("Judgment line", sc.refresh_ring_after_change, (root,)))
    if has_stage_snapshot:
        plan.ops.append(PresetOp("Stage light", sc.sync_stage_light_after_change, (root,)))
    return plan


def ring_fallback_messages(infos):
    """Human-readable warnings when ring post-processing fell back to line mode."""
    out = []
    for info in infos:
        if isinstance(info, Mapping) and info.get("auto_line"):
            error = info.get("auto_line_error") or info.get("error") or ""
            if "circle" in error:
                _add_once(out, "judgment line: ring mode needs circle notes — switched to line mode")
            else:
                _add_once(out, "judgment line: ring textures could not be regenerated — switched to line mode (%s)" % error)
    return out
