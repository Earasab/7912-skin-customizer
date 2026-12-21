# -*- coding: utf-8 -*-
"""4K per-column colour layout: inner/outer (osu default) or left/right halves.

The current skin.ini is the source of truth. Generators read the detected mode so a later
palette/shape/stage-light apply keeps the chosen layout; the toolbar button swaps lanes 2 and 4.
"""
from __future__ import annotations

import os
import re

from data.commands import NOTE_LAYOUT
from data.ini_model import SkinIni

LEFT_RIGHT = "left_right"
INSIDE_OUTSIDE = "inside_outside"
DEFAULT_MODE = INSIDE_OUTSIDE
PATTERNS = {
    LEFT_RIGHT: ["1", "1", "2", "2"],
    INSIDE_OUTSIDE: ["1", "2", "2", "1"],
}
_LABELS = {LEFT_RIGHT: ("左右分色", "Left / Right"), INSIDE_OUTSIDE: ("内外分色", "Inside / Outside")}
_NOTE_RE = re.compile(r"(?:^|[-_])(?:mania-)?note([12s])(?:@2x)?$", re.IGNORECASE)


def normalize_mode(mode):
    return mode if mode in PATTERNS else DEFAULT_MODE


def pattern(keys, mode=DEFAULT_MODE):
    """Return the note-colour type ('1', '2' or 'S') for each lane."""
    if int(keys) == 4:
        return list(PATTERNS[normalize_mode(mode)])
    return list(NOTE_LAYOUT.get(int(keys), ["1"] * int(keys)))


def label(mode, zh=True):
    return _LABELS.get(mode, ("自定义", "Custom"))[0 if zh else 1]


def _mode_from_pattern(items):
    if len(items) != 4:
        return None
    for mode, want in PATTERNS.items():
        if list(items) == want:
            return mode
    return None


def mode_from_values(values):
    """Detect from NoteImage0..3 first, then ColourLight1..4 RGB (alpha ignored)."""
    notes = []
    for i in range(4):
        raw = str(values.get("NoteImage%d" % i) or "").replace("\\", "/").rstrip("/")
        stem = os.path.splitext(raw.rsplit("/", 1)[-1])[0]
        match = _NOTE_RE.search(stem)
        notes.append(match.group(1).upper() if match else None)
    mode = _mode_from_pattern(notes)
    if mode:
        return mode
    lights = []
    for i in range(1, 5):
        parts = [p.strip() for p in str(values.get("ColourLight%d" % i) or "").split(",")]
        if len(parts) < 3:
            return None
        lights.append(tuple(int(float(p)) for p in parts[:3]))
    if lights[0] == lights[3] and lights[1] == lights[2] and lights[0] != lights[1]:
        return INSIDE_OUTSIDE
    if lights[0] == lights[1] and lights[2] == lights[3] and lights[0] != lights[2]:
        return LEFT_RIGHT
    return None


def mode_for_ini(ini):
    sec = ini.mania_for(4) if ini is not None else None
    if sec is None:
        return None
    return mode_from_values({key: sec.get(key) for key in sec.keys()})


def mode_for_root(root):
    try:
        return mode_for_ini(SkinIni.load(os.path.join(root, "skin.ini")))
    except Exception:
        return None


def other_mode(mode):
    return LEFT_RIGHT if mode == INSIDE_OUTSIDE else INSIDE_OUTSIDE


def toggle_ini(ini):
    """Swap lane 2 and lane 4 values in every per-column field of the 4K section."""
    result = {"ok": False, "before": None, "after": None, "changed": [], "error": None}
    sec = ini.mania_for(4) if ini is not None else None
    if sec is None:
        result["error"] = "没有找到 [Mania] Keys=4 段"
        return result
    before = mode_for_ini(ini)
    result["before"] = before
    if before is None:
        result["error"] = "当前 4K 分轨设色不是标准的左右分色或内外分色，未改动"
        return result
    target = other_mode(before)
    keys = sec.keys()
    names = []
    for suffix in ("", "H", "L", "T"):
        names += ["NoteImage%d%s" % (i, suffix) for i in (1, 3)]
    names += ["KeyImage1", "KeyImage3", "KeyImage1D", "KeyImage3D"]
    for base in ("Colour", "ColourLight"):
        names += ["%s%d" % (base, i) for i in (2, 4)]
    for a, b in zip(names[::2], names[1::2]):
        in_a, in_b = a in keys, b in keys
        if not in_a and not in_b:
            continue
        va, vb = sec.get(a), sec.get(b)
        if in_a and in_b:
            sec.set(a, vb)
            sec.set(b, va)
            result["changed"] += [a, b]
        elif in_a:
            sec.remove(a)
            sec.set(b, va)
            result["changed"] += [a, b]
        else:
            sec.remove(b)
            sec.set(a, vb)
            result["changed"] += [a, b]
    after = mode_for_ini(ini)
    result["after"] = after
    if after != target:
        result["error"] = "切换后无法确认新的分轨设色，已取消"
        return result
    result["ok"] = True
    return result
