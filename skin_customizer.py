#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
7912 Skin Customizer
====================
A small, fool-proof GUI to swap customizable parts of the "7912 v1.5" osu!mania
skin without manually copying folders into the skin root.

All UI text is in English. The program normally lives inside the skin folder
(e.g. <skin root>/Skin Customizer/skin_customizer.py) and uses its parent
directory as the OUTPUT skin root, while reading the four material categories
(Notes/, columnwidth/, score-percent/, selection-mod/) from a separate SOURCE
folder (the skin root itself, or its "Assets" subfolder). Both folders can be
changed independently in Settings; they are remembered between launches.

Key ideas
---------
* "Apply" never directly overwrites. Before copying a scheme's files we first
  delete the matching files in the skin root. This is required to clean up
  leftovers such as o2jam's animated LN frames (mania-note1L-0.png ... L-11.png)
  whose names are NOT part of a plain LN scheme, so a plain scheme could never
  overwrite them and the animation would be stuck forever.
* For Notes we expose a Tap-note style and a Long-note style with two separate
  Apply buttons. Some long-note schemes ("sticky" ones, e.g. classic/gradient on
  Monochrome, classic on Pastel, o2jam on Vivid) ship their OWN head images, which
  survive a later tap-note style that does not set a head. Two conflicts are
  detected:
    - Case 1 (Apply Tap): a sticky ln- head is still active and the user applies a
      tap-type style -> warn, offering "Apply tap only" (keep the sticky head) or
      "Tap + LN head" (full overwrite).
    - Case 2 (Apply Long): a sticky ln- head is still active (no tap-type applied
      since) and the user switches to a NON-sticky ln- -> warn that the head lingers
      with a new body, suggesting to apply a tap style first. (sticky->sticky,
      non-sticky->non-sticky and non-sticky->sticky switches do NOT warn.)
* Every apply auto-backs up the files it is about to replace, with a one-click
  "Restore last" button.
* The first tab, "Preset", bundles the current choices of all four other tabs
  (Notes / Column Width / Score Percent / Selection Mod) into one named combo
  with an optional cover image and a free-text description/note. Presets can be
  created, applied, edited and deleted, and live in a user-changeable folder
  (default: <Skin Customizer>/presets/). Any category can be skipped in a preset;
  applying a preset only touches the categories it actually stores. The Column
  Width part of a preset is a whole copy of the skin root's effective skin.ini at
  creation time, so it faithfully reproduces whatever was in effect (a preset
  variant OR custom-edited values). Editing a preset keeps its stored category
  contents unless a category is unticked (dropped) or newly ticked (then it
  captures the current tab selection).

Author: built for skin "7912 v1.5" by 7912.
"""

import argparse
import contextlib
import glob
import json
import math
import os
import re
import shutil
import sys
import uuid
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from datetime import datetime

from data.i18n import t, set_lang, get_lang, t_pair, t_pair_lang

from PIL import Image, ImageDraw, ImageTk

__version__ = "1.5.0b4"

# 新数据层（skin.ini 结构化模型 + 元素目录）与渲染器。缺失时新页签自动隐藏，
# 不影响其余功能（打包漏带文件时也不会整程序起不来）。
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
try:
    from data.ini_model import SkinIni
    from data.commands import NOTE_LAYOUT
    from data.param_help import WIKI_URL, help_for
    from data import tweaks as _tw
    from data import judge_rings as _jr
    from data import judge_outline as _jo
    from data import note_custom as _nc
    from data import note_studio as _ns
    from data import note_studio_ui as _ns_ui
    from data import preset_notes as _pn
    from data import stage_light as _sl
    from data.backup import SnapshotStore, same_root, format_log, format_empty_log
    from data.preset_apply import PresetOp, build_preset_plan, ring_fallback_messages, sanitize_legacy_column_colours
    from data.autohide import AutoHideScrollbar
    from data.preview_pane import PreviewPane
    from data.scale_controls import HSL_ENTRY_WIDTH, bind_scale_keys, make_hsl_slider
    from data.wrapping_label import WrappingLabel
    from data import column_colors as _cc
    from render.mania_skin_preview import SkinPreview
    _HAS_SKIN_EDITOR = True
except ImportError:
    _HAS_SKIN_EDITOR = False


def parse_preview_aspect(text):
    """Shared preview ratio: 16:9, 16:10, custom WxH or a plain number."""
    s = str(text or "").strip().replace(" ", "")
    try:
        if ":" in s:
            w, h = s.split(":", 1)
            val = float(w) / float(h)
        elif "x" in s.lower():
            w, h = s.lower().split("x", 1)
            val = float(w) / float(h)
        else:
            val = float(s)
        if not math.isfinite(val) or val <= 0.1 or val > 10.0:
            return 16 / 9
        return val
    except (ValueError, ZeroDivisionError):
        return 16 / 9


# --------------------------------------------------------------------------- #
# Paths / skin root detection
# --------------------------------------------------------------------------- #
def _has_categories(folder):
    """True if `folder` looks like a skin-material (SOURCE) folder.

    The old ColumnWidth assets (columnwidth/) were removed in v1.5, so don't
    require that folder: Notes/ (or any of the surviving material categories)
    is enough.
    """
    if not folder or not os.path.isdir(folder):
        return False
    if os.path.isdir(os.path.join(folder, "Notes")):
        return True
    for sub in ("columnwidth", "score-percent", "selection-mod"):
        if os.path.isdir(os.path.join(folder, sub)):
            return True
    return False


def _looks_like_skin_root(folder):
    """True if `folder` plausibly IS an osu! skin root (the OUTPUT target).

    Used to validate a REMEMBERED skin_root: a bare os.path.isdir() check is
    vacuous here, because a relative entry like ".." always resolves to an
    existing directory (every folder has a parent) — so a stale path would be
    accepted silently and edited files would be written to the wrong place.
    A folder qualifies when it holds a skin.ini, the material categories
    (directly or under Assets/), or any mania-*.png at its top level.
    """
    if not folder or not os.path.isdir(folder):
        return False
    if os.path.isfile(os.path.join(folder, "skin.ini")):
        return True
    if _has_categories(folder) or _has_categories(os.path.join(folder, "Assets")):
        return True
    try:
        for name in os.listdir(folder):
            if name.lower().startswith("mania-") and name.lower().endswith(".png"):
                return True
    except OSError:
        return False
    return False


def _pick_folder(title, parent=None, allow_cancel=False):
    try:
        if parent is not None:
            d = filedialog.askdirectory(title=title, parent=parent)
        else:
            root = tk.Tk()
            root.withdraw()
            d = filedialog.askdirectory(title=title)
            root.destroy()
    except Exception:
        d = ""
    if not d:
        if allow_cancel:
            return None
        raise SystemExit("Could not locate the required folder.")
    return d


def _program_dir():
    """Directory the program lives in, robust to how it is launched.

    * Running as a normal script: the folder containing this .py file.
    * Running as a PyInstaller one-file .exe (sys.frozen is set): the folder
      containing the .exe — which is where settings.json / presets / backup /
      state.json must live, and (for the in-skin deployment) the "Skin
      Customizer" subfolder whose parent is the skin root.  Using __file__ here
      would resolve to PyInstaller's temp extraction dir and break everything.
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def score_percent_draft_image(root, variant, keys=4, stable_config=None, ini=None):
    """Build the selected placement as an in-memory Pillow glyph; never writes skin files."""
    if not isinstance(variant, dict):
        return None
    try:
        if variant.get("name") == "middle":
            m = score_percent_middle_metrics(root, keys=keys, stable_config=stable_config, ini=ini)
            return Image.new("RGBA", (int(m["width"]), int(m["height"])), (0, 0, 0, 0))
        with Image.open(variant["file"]) as raw:
            return raw.convert("RGBA")
    except Exception:
        return None


def _abspath_from_base(stored, base):
    """Resolve a stored settings path to an absolute path.

    Relative values are resolved against `base` (the program folder), which is
    what makes settings.json portable: the "Skin Customizer" folder lives
    inside the skin folder, so a relative entry stays valid after the skin is
    copied to another machine (osu! installed elsewhere). Absolute values are
    returned unchanged (legacy settings, or folders on a different drive).
    """
    if not stored:
        return stored
    if os.path.isabs(stored):
        return stored
    return os.path.abspath(os.path.join(base, stored))


def _valid_hex_color(text):
    """True for #rgb / #rrggbb / rgb / rrggbb (case-insensitive)."""
    s = (text or "").strip().lstrip("#")
    return len(s) in (3, 6) and all(c in "0123456789abcdefABCDEF" for c in s)


def _hsl_pct_text(value):
    """HSL 输入框统一显示 0–100 的百分比数字（最多两位小数，不带 % 字符）。"""
    return ("%.2f" % max(0.0, min(100.0, float(value)))).rstrip("0").rstrip(".")


def _hue_deg_text(value):
    return ("%.2f" % (float(value) % 360.0)).rstrip("0").rstrip(".")


def _relpath_to_base(path, base):
    """Express `path` relative to `base` for storage, when possible.

    Returns the path unchanged when it lives on a different drive (relpath
    raises ValueError) so nothing is ever silently mangled.
    """
    try:
        return os.path.relpath(path, base)
    except ValueError:
        return path


# --------------------------------------------------------------------------- #
# osu! installation / 7912 skin detection
# --------------------------------------------------------------------------- #
def _skin_name_matches_7912(name):
    """True if `name` is a 7912 skin of version >= 1.5.

    Older versions (1.4.x) have an incompatible architecture and are rejected.
    A name without any version number (e.g. "7912") is accepted as a fuzzy match.
    """
    low = (name or "").lower()
    if "7912" not in low:
        return False
    m = re.search(r"v?\s*(\d+(?:\.\d+)+)", low)
    if not m:
        return True
    try:
        ver = tuple(int(x) for x in m.group(1).split("."))
    except ValueError:
        return True
    return ver >= (1, 5)


_LAZER_EXPORT_NAME_RE = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)


def _lazer_export_root():
    """lazer「外部编辑」导出的临时皮肤根，没有则返回 None。

    位置：%LOCALAPPDATA%\\Temp\\<64 位十六进制哈希>\\（lazer 每次外部编辑都会
    重新导出成一个新的临时文件夹）。只认这一级目录，并校验：
      - 目录名是 64 位十六进制哈希；
      - 里面 skin.ini 的 Name 是 7912 皮肤（版本 >= 1.5）；
      - 带素材类别（Assets/Notes 等）。
    多个候选时取 skin.ini 最新的一个。
    """
    cands = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        cands.append(os.path.join(local, "Temp"))
    for key in ("TEMP", "TMP"):
        v = os.environ.get(key)
        if v:
            cands.append(v)
    seen = set()
    best = None
    for temp in cands:
        if not os.path.isdir(temp):
            continue
        norm = os.path.normcase(os.path.abspath(temp))
        if norm in seen:
            continue
        seen.add(norm)
        try:
            names = os.listdir(temp)
        except OSError:
            continue
        for name in names:
            if not _LAZER_EXPORT_NAME_RE.match(name):
                continue
            root = os.path.join(temp, name)
            ini = os.path.join(root, "skin.ini")
            if not os.path.isfile(ini):
                continue
            try:
                with open(ini, "r", encoding="utf-8-sig", errors="ignore") as f:
                    head = f.read(2000)
            except OSError:
                continue
            m = re.search(r"(?im)^\s*Name\s*:\s*(.+?)\s*$", head)
            if not m or not _skin_name_matches_7912(m.group(1)):
                continue
            if not (_has_categories(os.path.join(root, "Assets")) or _has_categories(root)):
                continue
            try:
                mt = os.path.getmtime(ini)
            except OSError:
                mt = 0.0
            if best is None or mt > best[0]:
                best = (mt, root)
    return best[1] if best else None


def _osu_candidate_roots():
    """Likely osu! install/data folders (stable and lazer), best first."""
    cands = []

    def add(p):
        if p and os.path.isdir(p):
            ap = os.path.abspath(p)
            if ap not in cands:
                cands.append(ap)

    if os.name == "nt":
        try:
            import winreg
            # stable registers the osu!:// protocol handler -> osu!.exe path
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,
                                    r"osu\shell\open\command") as k:
                    v = winreg.QueryValueEx(k, "")[0]
                m = (re.search(r'"([^"]+\.exe)"', v)
                     or re.search(r"([A-Za-z]:\\[^ ]+\.exe)", v))
                if m:
                    add(os.path.dirname(m.group(1)))
            except Exception:
                pass
            # uninstall entries (stable + lazer installers)
            for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                for sub in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\osu!",
                            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\osu!"):
                    try:
                        with winreg.OpenKey(root, sub) as k:
                            loc = winreg.QueryValueEx(k, "InstallLocation")[0]
                            add(loc)
                    except Exception:
                        pass
        except Exception:
            pass

    # common install / data folders: stable installs under LOCALAPPDATA\osu!,
    # lazer keeps its data (incl. Skins/) under APPDATA\osu.
    for key in ("LOCALAPPDATA", "APPDATA", "ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(key)
        if base:
            for name in ("osu!", "osu", "osu-lazer"):
                add(os.path.join(base, name))
    for drive in "CDEFGHIJ":
        for name in ("osu!", "osu", "osu-lazer"):
            add("%s:\\%s" % (drive, name))
    return cands


def _find_7912_skin():
    """Locate <osu!>/Skins/7912* (>= 1.5). Returns (skin_root, osu_root) or (None, None)."""
    best = None
    for root in _osu_candidate_roots():
        skins = os.path.join(root, "Skins")
        if not os.path.isdir(skins):
            continue
        try:
            names = os.listdir(skins)
        except OSError:
            continue
        for name in names:
            p = os.path.join(skins, name)
            if not os.path.isdir(p) or not _skin_name_matches_7912(name):
                continue
            if not _looks_like_skin_root(p):
                continue
            try:
                mtime = os.path.getmtime(p)
            except OSError:
                mtime = 0
            if best is None or mtime > best[0]:
                best = (mtime, p, root)
    if best is None:
        return None, None
    return best[1], best[2]


def resolve_roots(settings, override=None, force=False, parent=None, allow_cancel=False):
    """Resolve the two distinct folders the program needs:

    * source_root — where the four material categories (Notes/, columnwidth/,
                    score-percent/, selection-mod/) are READ from.
    * output_root — the skin root where skin.ini and the active skin files are
                    WRITTEN (so the skin actually takes effect).

    Priority for output_root:
      1. --skin-root override (testing)            -> both roots = override
      2. A previously saved skin_root (output) that still looks like a skin
         root (see _looks_like_skin_root — a bare isdir() check is vacuous for
         relative entries like "..", which always resolve to an existing
         folder and would silently send writes to the wrong place).
      3. Auto-detect from the program's location (first run / saved lost /
         force=True): the program's parent folder (or parent/Assets).
      4. Manual picker for the output (skin) root.

    Source_root is then decided (highest priority first):
      - a saved source_root that still has the categories
      - output_root itself (if it has the categories)
      - output_root/Assets (material categories layout)
      - manual picker for the source/asset folder.

    Both values are remembered in `settings`.

    `force=True` skips the saved values entirely (used by the "Relocate /
    re-detect" button): resolution restarts from auto-detection.

    Returns (source_root, output_root, relocated), where `relocated` is a list
    of (key, old_path, new_path) tuples — one per remembered path that failed
    validation and had to be re-resolved. Empty when nothing moved.
    """
    relocated = []

    if override:
        override = os.path.abspath(override)
        # Even in override (testing) mode, detect the Assets/ layout so the
        # source root points at the material categories, not the skin root.
        if _has_categories(override):
            src = override
        elif _has_categories(os.path.join(override, "Assets")):
            src = os.path.join(override, "Assets")
        else:
            src = override
        return src, override, relocated

    here = _program_dir()
    parent = os.path.dirname(here)

    # Priority: saved settings take precedence over auto-detection, so that
    # user-chosen folders survive a restart when the program lives inside a
    # skin folder (the auto-detection would otherwise always override them).
    # force=True (Relocate button) deliberately ignores them.
    saved_out = None if force else settings.get("skin_root")
    saved_src = None if force else settings.get("source_root")

    out, src = None, None

    # 0) lazer「外部编辑」导出的临时皮肤（%LOCALAPPDATA%\Temp\<哈希>\）优先命中：
    #    每次外部编辑都会重新导出成一个新的哈希目录，输出与素材都指向它，
    #    这样不用每次手动改路径；temp 里没有这样的导出时，再走下面的常规校验。
    tmp_root = _lazer_export_root()
    if tmp_root:
        out = tmp_root
        if _has_categories(os.path.join(tmp_root, "Assets")):
            src = os.path.join(tmp_root, "Assets")
        elif _has_categories(tmp_root):
            src = tmp_root

    # 1) Use saved output root only if it still LOOKS like a skin root
    if out is None and saved_out and _looks_like_skin_root(saved_out):
        out = saved_out

    # 2) Use saved source root if it still has the categories
    if src is None and saved_src and _has_categories(saved_src):
        src = saved_src

    # 3) osu! auto-detection: find <osu!>/Skins/7912* (version >= 1.5, stable or
    #    lazer). Works when the program is published separately from the skin
    #    and osu! is installed anywhere.
    if out is None:
        det_out, _det_root = _find_7912_skin()
        if det_out:
            out = det_out

    # 4) Program-location fallback (program placed inside the skin folder —
    #    the dev / in-skin deployment; also the last automatic resort)
    if out is None or src is None:
        if _has_categories(parent):
            if out is None:
                out = parent
            if src is None:
                src = parent
        elif _has_categories(os.path.join(parent, "Assets")):
            if out is None:
                out = parent
            if src is None:
                src = os.path.join(parent, "Assets")

    # 5) Last resort: manual picker
    if out is None:
        out = _pick_folder("Select the skin root (output) folder — where "
                           "skin.ini lives and edited files are written",
                           parent=parent, allow_cancel=allow_cancel)
        if out is None:
            return None, None, []

    if src is None:
        if _has_categories(out):
            src = out
        elif _has_categories(os.path.join(out, "Assets")):
            src = os.path.join(out, "Assets")
        else:
            src = _pick_folder("Select the assets/source folder — where Notes/, "
                               "score-percent/, selection-mod/ are read",
                               parent=parent, allow_cancel=allow_cancel)
            if src is None:
                return None, None, []

    settings.set("skin_root", out)
    settings.set("source_root", src)

    # Record what got re-oriented (only meaningful when a remembered path was
    # rejected/replaced — first run has nothing "old" to report).  A lazer
    # temp-export hit is not a relocation but the intended priority, so it
    # does not pop the "paths re-located" notice (the bottom bar shows it).
    if not tmp_root:
        for key, old, new in (("skin_root", saved_out, out),
                              ("source_root", saved_src, src)):
            if old and new and os.path.abspath(old) != os.path.abspath(new):
                relocated.append((key, old, new))
    return src, out, relocated


# --------------------------------------------------------------------------- #
# Data model
# --------------------------------------------------------------------------- #
TAP_BODIES = {"mania-note1.png", "mania-note2.png", "mania-noteS.png"}
HEADS = {"mania-note1H.png", "mania-note2H.png", "mania-noteSH.png"}
LN_BODY_RE = re.compile(r"mania-note[12S]L.*\.png$", re.IGNORECASE)


def classify_scheme(name):
    """Classify a Notes scheme folder by its name prefix.

    Tap-style   : 'Tap-'  (or legacy 'Note-')
    Long-note   : 'LN-'
    Combined    : 'LN&Tap-' / 'LN&Note-' (carries both tap + ln sprites)
    """
    low = name.lower()
    if low.startswith("ln&tap-") or low.startswith("ln&note-"):
        return "combined"
    if low.startswith("ln-"):
        return "ln"
    if low.startswith("tap-") or low.startswith("note-"):
        return "note"
    return "unknown"


def is_sticky_ln(scheme):
    """A 'sticky' long-note scheme carries its OWN head files (mania-note{K}H.png),
    so its head images survive even when a later tap scheme does not set one.
    This is structurally detectable (no hard-coded names): ln- type + has_head.
    Examples: Monochrome {classic, gradient}, Pastel {classic}, Vivid {o2jam}."""
    return scheme is not None and scheme.type == "ln" and scheme.has_head


def tap_over_sticky_warn(last_ln_scheme, tap_since_ln):
    """Case 1: a tap-type scheme is about to overwrite a sticky ln-'s head
    that is STILL active (no tap-type applied since the sticky ln- was set)."""
    return is_sticky_ln(last_ln_scheme) and not tap_since_ln


def ln_switch_warn(last_ln_scheme, target_scheme, tap_since_ln):
    """Case 2: a sticky ln- head is still active (no tap-type applied since),
    and the user switches to a NON-sticky ln- (one without its own head files).
    The sticky head lingers while the body changes -> visual mismatch.
    No popup for: sticky->sticky, non-sticky->non-sticky, non-sticky->sticky."""
    return (is_sticky_ln(last_ln_scheme) and not is_sticky_ln(target_scheme)
            and not tap_since_ln)


class Scheme:
    def __init__(self, palette, name, path):
        self.palette = palette
        self.name = name
        self.path = path
        self.type = classify_scheme(name)
        self.files = sorted(os.listdir(path))
        self.has_head = any(f in HEADS for f in self.files)
        self.has_anim = any(LN_BODY_RE.match(f) and "-0." in f for f in self.files)
        self.provides_tap = self.type in ("note", "combined")
        self.provides_ln = self.type in ("ln", "combined")

    def __repr__(self):
        return f"<Scheme {self.palette}/{self.name} ({self.type})>"


class SkinModel:
    def __init__(self, root):
        self.root = root
        self.columnwidths = []          # list of {name, path, file}
        self.palettes = []              # list of palette names
        self.schemes = []               # list of Scheme
        self.score_percent = []         # list of {name, label, path, file}
        self.selection_mods = []        # list of {name, label, path}
        self.scan()

    # -- column width ------------------------------------------------------- #
    def scan(self):
        cw_dir = os.path.join(self.root, "columnwidth")
        if os.path.isdir(cw_dir):
            for name in sorted(os.listdir(cw_dir)):
                p = os.path.join(cw_dir, name)
                if os.path.isdir(p) and os.path.isfile(os.path.join(p, "skin.ini")):
                    self.columnwidths.append({
                        "name": name,
                        "path": p,
                        "file": os.path.join(p, "skin.ini"),
                        "method": _detect_cw_method(os.path.join(p, "skin.ini")),
                    })

        notes_dir = os.path.join(self.root, "Notes")
        if os.path.isdir(notes_dir):
            for pal in sorted(os.listdir(notes_dir)):
                pp = os.path.join(notes_dir, pal)
                if not os.path.isdir(pp):
                    continue
                self.palettes.append(pal)
                for sname in sorted(os.listdir(pp)):
                    sp = os.path.join(pp, sname)
                    if os.path.isdir(sp):
                        self.schemes.append(Scheme(pal, sname, sp))

        self._scan_score_percent()
        self._scan_selection_mod()

    def _scan_score_percent(self):
        sp_dir = os.path.join(self.root, "score-percent")
        if not os.path.isdir(sp_dir):
            return
        # default variant sits directly in score-percent/
        default_file = os.path.join(sp_dir, "score-percent.png")
        if os.path.isfile(default_file):
            self.score_percent.append({
                "name": "default", "label": "Default (top-right)",
                "path": sp_dir, "file": default_file,
            })
        # alternative variants live in subfolders, e.g. middle/
        for sub in sorted(os.listdir(sp_dir)):
            subp = os.path.join(sp_dir, sub)
            if os.path.isdir(subp) and os.path.isfile(os.path.join(subp, "score-percent.png")):
                self.score_percent.append({
                    "name": sub, "label": f"{sub.capitalize()} (wide transparent bar)",
                    "path": subp, "file": os.path.join(subp, "score-percent.png"),
                })

    def _scan_selection_mod(self):
        sm_dir = os.path.join(self.root, "selection-mod")
        if not os.path.isdir(sm_dir):
            return
        for name in sorted(os.listdir(sm_dir)):
            p = os.path.join(sm_dir, name)
            if os.path.isdir(p) and glob.glob(os.path.join(p, "selection-mod-*.png")):
                self.selection_mods.append({
                    "name": name,
                    "label": name,
                    "path": p,
                })

    # -- helpers ------------------------------------------------------------ #
    def tap_schemes(self, palette=None):
        return [s for s in self.schemes
                if s.provides_tap and (palette is None or s.palette == palette)
                and s.type != "ln"]

    def ln_schemes(self, palette=None):
        return [s for s in self.schemes
                if s.provides_ln and (palette is None or s.palette == palette)
                and s.type != "note"]

    def scheme_by_name(self, palette, name):
        for s in self.schemes:
            if s.palette == palette and s.name == name:
                return s
        return None


# --------------------------------------------------------------------------- #
# Apply engine
# --------------------------------------------------------------------------- #
class ApplyError(Exception):
    pass


def _root_ln_family(root):
    return [os.path.basename(p) for p in glob.glob(os.path.join(root, "mania-note?L*.png"))]


def plan_delete(root, scheme):
    """Files in the skin root that must be removed before copying this scheme."""
    del_set = set()
    files = set(scheme.files)
    if files & TAP_BODIES:
        del_set |= TAP_BODIES
    if files & HEADS:
        del_set |= HEADS
    if any(LN_BODY_RE.match(f) for f in files):
        del_set |= set(_root_ln_family(root))
    return del_set


# Preset folder layout constants (presets/<id>/preset.json + skin.ini)
PRESET_META = "preset.json"
PRESET_INI = "skin.ini"
PRESET_COVER = "cover"


def apply_scheme(root, scheme, dry_run=False, exclude_heads=False):
    """Apply a Notes scheme. Returns a dict describing actions taken.

    `exclude_heads=True` copies every file EXCEPT the head images
    (mania-note{K}H.png). Used by the 'Apply tap only' choice so a sticky
    long-note head already on the skin is preserved instead of being overwritten.
    """
    del_set = plan_delete(root, scheme)
    if exclude_heads:
        # never touch the head files when excluding them
        del_set = {n for n in del_set if n not in HEADS}
        write_set = {n for n in scheme.files if n not in HEADS}
    else:
        write_set = set(scheme.files)
    info = {"scheme": f"{scheme.palette}/{scheme.name}", "deleted": [], "written": [],
            "dry_run": dry_run}

    if dry_run:
        info["deleted"] = sorted(del_set)
        info["written"] = sorted(write_set)
        return info

    for name in sorted(del_set):
        p = os.path.join(root, name)
        if os.path.isfile(p):
            os.remove(p)
            info["deleted"].append(name)
    for name in scheme.files:
        if exclude_heads and name in HEADS:
            continue
        shutil.copy2(os.path.join(scheme.path, name), os.path.join(root, name))
        info["written"].append(name)
    return info


def _column_colors(k, mode_4k=None):
    """Column -> note colour index (1 / 2 / 'S'). 4K follows mode_4k (default inner/outer)."""
    out = []
    for c in _cc.pattern(k, _cc.normalize_mode(mode_4k)):
        out.append(int(c) if str(c).isdigit() else c)
    return out


_NOTE_NAMES = {1: "mania-note1", 2: "mania-note2", "S": "mania-noteS"}


def _notes_prefix_and_dir(root):
    """Return (ini path prefix, filesystem folder) for the Notes materials."""
    for prefix in ("Assets/Notes", "Notes"):
        d = os.path.join(root, *prefix.split("/"))
        if os.path.isdir(d):
            return prefix, d
    return "Assets/Notes", os.path.join(root, "Assets", "Notes")


def _notes_block(k, palette, tap, ln, notes_prefix, notes_dir,
                 head_mode="preserve", old_heads=None, mode_4k=None):
    """Build the NoteImage lines for one key count (v1.5 path form).

    L (hold body) uses the single per-scheme image (same as v1.4): the game
    scales the body to the column width itself, so no per-width drawers are
    needed.

    H (hold head) comes from whichever scheme actually ships that head:
    head_mode "tap"/"ln" uses that scheme's head when present, otherwise the
    existing head path (old_heads) is kept. "preserve" always keeps it.
    """
    old_heads = old_heads or {}
    lines = []
    for i, c in enumerate(_column_colors(k, mode_4k)):
        n = _NOTE_NAMES[c]
        lines.append("   NoteImage%d: %s/%s/%s/%s" % (i, notes_prefix, palette, tap, n))
        head = None
        if head_mode in ("tap", "ln"):
            head_scheme = tap if head_mode == "tap" else ln
            head_dir = os.path.join(notes_dir, palette, head_scheme)
            if os.path.isfile(os.path.join(head_dir, n + "H.png")):
                head = "%s/%s/%s/%sH" % (notes_prefix, palette, head_scheme, n)
        if head is None:
            old_h = old_heads.get(i)
            # Only preserve an old head if it belongs to the same palette (or Custom/notes)
            # or when head_mode == "preserve". Cross-palette switches (e.g. to Vivid/Tap- o2jam
            # which ships no H files) must not keep a stale head from the previous palette.
            if old_h:
                old_norm = old_h.replace("\\", "/")
                same_pal = (head_mode == "preserve"
                            or _tw.is_custom_note_value(old_norm)
                            or ("/" + palette + "/") in ("/" + old_norm))
                if same_pal:
                    head = old_h
                elif ln:
                    ln_head = os.path.join(notes_dir, palette, ln, n + "H.png")
                    if os.path.isfile(ln_head):
                        head = "%s/%s/%s/%sH" % (notes_prefix, palette, ln, n)
        if head:
            lines.append("   NoteImage%dH: %s" % (i, head))
        lines.append("   NoteImage%dL: %s/%s/%s/%sL" % (i, notes_prefix, palette, ln, n))
    return "\n".join(lines)


def _with_preserved_tails(block_lines, old_tails):
    """Keep existing NoteImage{T}T lines after their column's regenerated body."""
    if not old_tails:
        return block_lines
    out = []
    for line in block_lines:
        out.append(line)
        m = re.match(r"(?i)^\s*NoteImage(\d+)L\s*:", line)
        if m:
            tail = old_tails.get(int(m.group(1)))
            if tail:
                out.append(tail)
    return out


def _read_ini(path):
    with open(path, "rb") as f:
        raw = f.read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig" if bom else "utf-8", errors="replace")
    crlf = "\r\n" in text
    return text.replace("\r\n", "\n"), bom, crlf


def _write_ini(path, text, bom, crlf):
    data = text.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    if crlf:
        data = data.replace(b"\n", b"\r\n")
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _section_key(block):
    m = re.search(r"(?m)^\s*Keys:\s*(\d+)\s*$", block)
    return int(m.group(1)) if m else None


def _section_field(block, key):
    m = re.search(r"(?im)^\s*%s:\s*(.+)$" % key, block)
    return m.group(1).strip() if m else None


def current_notes_selection(root):
    """(palette, tap, ln) parsed from the ROOT ini's NoteImage lines, or None.

    Ignores special 10K 4+6K sections so their '4+6K' folder name never pollutes
    the global tap/ln selection. Prefers 4K, falling back to any non-4+6K section.
    """
    ini = os.path.join(root, "skin.ini")
    if not os.path.isfile(ini):
        return None
    text, _, _ = _read_ini(ini)
    sections = re.split(r"(?m)(?=^\[Mania\]\s*$)", text)[1:]
    # Check 4K first, then remaining sections
    ordered = sorted(sections, key=lambda b: 0 if _section_key(b) == 4 else 1)
    palette = tap = ln = None
    for b in ordered:
        n0 = _section_field(b, "NoteImage0") or ""
        n0l = _section_field(b, "NoteImage0L") or ""
        if "/4+6k/" in n0.replace("\\", "/").lower():
            continue
        m = re.match(r"(?i)^(?:Assets/)?Notes/([^/]+)/([^/]+)/", n0.replace("\\", "/"))
        if m and not tap:
            palette = palette or m.group(1)
            tap = m.group(2)
        m2 = re.match(r"(?i)^(?:Assets/)?Notes/([^/]+)/([^/]+)/", n0l.replace("\\", "/"))
        if m2 and not ln:
            palette = palette or m2.group(1)
            ln = m2.group(2)
        if palette and tap and ln:
            break
    if not (palette and tap and ln):
        # A recolored note set points every NoteImage at Custom/notes/...; the
        # palette/tap/ln it was derived from is recorded in tweaks.json.
        # 自定义 Note 覆盖后同理，基准记在 tweaks.json["note_custom"]["baseline"]。
        try:
            with open(os.path.join(root, "tweaks.json"), "r", encoding="utf-8") as f:
                _td = json.load(f)
                notes = (_td.get("notes") or {})
                if not notes:
                    notes = ((_td.get("note_custom") or {}).get("baseline") or {})
            palette = palette or notes.get("palette") or None
            tap = tap or notes.get("tap") or None
            ln = ln or notes.get("ln") or None
        except Exception:
            pass
    if not (palette and tap and ln):
        # 最后的兜底：tweaks.json["notes"] 缺失/被清（例如旧版备份/手动删过）时，
        # 从 ini 当前指向的染色方案目录（meta.json / mapping.json）反推配色与方案。
        try:
            custom_sid = None
            for raw_val in re.findall(r"(?im)^\s*NoteImage\d+[HL]?\s*:\s*(.+?)\s*$", text):
                custom_sid = _tw.custom_note_scheme(raw_val)
                if custom_sid:
                    break
            rec = _tw.notes_meta_from_custom(root, custom_sid)
            if rec:
                palette = palette or rec[0]
                tap = tap or rec[1]
                ln = ln or rec[2]
        except Exception:
            pass
    if palette and tap and ln:
        return palette, tap, ln
    return None


# --------------------------------------------------------------------------- #
# --------------------------------------------------------------------------- #
# Judgement-line style: horizontal line (default) <-> hollow ring (KeyImage)
# --------------------------------------------------------------------------- #
# 只读素材在 <skin>/Assets/JudgementLine/：
#   mania-stage-hint.png  横线模式（line）的判定线贴图
#   empty.png             1x1 透明（ring 模式：隐藏横线）
#   ring-circle-*.png     中间版本保留的静态烘焙图 —— 只作动态生成的校验基准与
#                         生成失败时的兜底；正常 ring 模式引用的是动态生成物。
# 圆环模式的可写生成物在 <skin>/Custom/JudgementLine/（data/judge_rings.py）：
#   每次按当前根 skin.ini 的全部 [Mania] 段（ColumnWidth / HitPosition）和当前圆球
#   贴图的 alpha 轮廓按需烘焙；程序只负责生成 PNG + 写 StageHint / KeyImageN / ND。
JUDGE_RING_DIR = _jr.STATIC_DIR
JUDGE_GEN_DIR = _jr.GEN_DIR
JUDGE_LINE_HINT = "Assets/JudgementLine/mania-stage-hint"   # 横线模式 StageHint
JUDGE_EMPTY_HINT = "Assets/JudgementLine/empty"             # 圆环模式 StageHint（透明）
JUDGE_RING_START = "// >>> Judge ring >>>"
JUDGE_RING_END = "// <<< Judge ring <<<"
JUDGE_SAVED_KEY_PREFIX = "// ring-saved-key: "


def is_circle_ring_style(scheme_name):
    """Only the circle note style supports the hollow-ring judgement line."""
    return bool(scheme_name) and "circle" in str(scheme_name).lower()


def current_judge_style(root):
    """'ring' when the root ini has the ring block, else 'line'."""
    ini = os.path.join(root, "skin.ini")
    if not os.path.isfile(ini):
        return "line"
    try:
        text, _, _ = _read_ini(ini)
    except Exception:
        return "line"
    return "ring" if JUDGE_RING_START in text else "line"


def sync_judge_state(state, root, save=True):
    """把判定线样式同步进 state.json，但只在确有变化时写入。

    出厂 state.json 没有 judge_style 键；不能因为默认横线就补写 "line"，
    否则空操作（默认 Apply / 恢复默认）会凭空改 state，让快照误判有变化并
    顶掉上一次操作的撤销槽。返回是否改动了 state.data。
    """
    cur = current_judge_style(root)
    old = state.data.get("judge_style")
    if old == cur or (old is None and cur == "line"):
        return False
    state.data["judge_style"] = cur
    if save:
        state.save()
    return True


def ring_asset_base(W, HIT):
    """当前圆环模式下 KeyImage 引用的可写生成物路径（Custom/JudgementLine/...）。"""
    return _jr.gen_base(W, HIT)


def _judge_asset_exists(root, base):
    """静态烘焙图（只读、校验/兜底用）是否存在。"""
    return (os.path.isfile(os.path.join(root, base + "@2x.png"))
            or os.path.isfile(os.path.join(root, base + ".png")))


def missing_ring_assets(root):
    """静态烘焙库没覆盖的 (W, HitPosition) 组合；只用于提示/测试（动态模式不再必需）。"""
    missing = set()
    for sec in _jr.parse_sections(root):
        for w in sorted(set(sec["widths"])):
            if not _judge_asset_exists(root, _jr.static_base(w, sec["hit"])):
                missing.add("w%g-h%g" % (w, sec["hit"]))
    return sorted(missing)


def _strip_judge_block(text):
    """Drop the marker-delimited ring block (inclusive) from one section."""
    out = []
    skip = False
    for line in text.split("\n"):
        st = line.strip()
        if st == JUDGE_RING_START:
            skip = True
            continue
        if st == JUDGE_RING_END:
            skip = False
            continue
        if not skip:
            out.append(line)
    return "\n".join(out)


def _set_section_value(lines, key, value):
    """Replace `key: ...` inside a section, keeping indent; insert if missing."""
    pat = re.compile(r"(?i)^(\s*)%s\s*:\s*(.*?)\s*$" % re.escape(key))
    for i, line in enumerate(lines):
        m = pat.match(line)
        if m:
            lines[i] = "%s%s: %s" % (m.group(1), key, value)
            return lines
    if key.lower() in ("stagehint", "keysundernotes"):
        for i, l in enumerate(lines):
            if re.match(r"(?i)^\s*(JudgementLine|KeysUnderNotes)\s*:", l):
                lines.insert(i + 1, "   %s: %s" % (key, value))
                return lines
    idx = next((i for i, l in enumerate(lines) if "// Colours //" in l), len(lines))
    lines.insert(idx, "   %s: %s" % (key, value))
    return lines


def _is_key_image_line(line):
    return bool(re.match(r"(?i)^\s*KeyImage\d+D?\s*:", line))


def _ring_saved_keys(text):
    """Original user KeyImage lines stashed inside an existing managed ring block."""
    saved = []
    inside = False
    for line in text.split("\n"):
        st = line.strip()
        if st == JUDGE_RING_START:
            inside = True
            continue
        if st == JUDGE_RING_END:
            inside = False
            continue
        raw = line.lstrip()
        if inside and raw.startswith(JUDGE_SAVED_KEY_PREFIX):
            saved.append(raw[len(JUDGE_SAVED_KEY_PREFIX):])
    return saved


def _judge_ring_block(k, widths, hit, base_list, saved_keys=()):
    """Managed KeyImage block; user KeyImage lines ride along as ignored comments."""
    lines = [JUDGE_RING_START,
             "=======================",
             "// Key Images (outline judge) //",
             "======================="]
    for raw in saved_keys:
        lines.append("   " + JUDGE_SAVED_KEY_PREFIX + raw)
    for i, w in enumerate(widths):
        base = base_list[i] if i < len(base_list) else None
        if not base:
            continue
        lines.append("   KeyImage%d: %s" % (i, base))
        lines.append("   KeyImage%dD: %s-glow" % (i, base))
    lines.append(JUDGE_RING_END)
    return "\n".join(lines)


def validate_ring_geometry(root):
    """Validate ColumnWidth for every [Mania] section before ring generation.

    Invalid/missing widths or absurd values must be treated as ring generation
    failure (the caller switches back to the line style and reports it), not
    silently leave a key count with neither line nor rings, nor attempt huge
    numpy allocations (e.g. ColumnWidth: 9999).
    """
    ini = os.path.join(root, "skin.ini")
    if not os.path.isfile(ini):
        raise ValueError(t("Could not generate ring textures: %s") % "skin.ini not found")
    text, _bom, _crlf = _read_ini(ini)
    for b in re.split(r"(?m)(?=^\[Mania\]\s*$)", text)[1:]:
        k = _section_key(b)
        if k is None:
            continue
        widths = _jr.section_widths(b, k)
        if not widths:
            raise ValueError(t("Could not generate ring textures: invalid or missing ColumnWidth in the %dK section") % k)
        for w in widths:
            if not math.isfinite(w) or w < 1 or w > 480:
                raise ValueError(t("Could not generate ring textures: ColumnWidth %s in the %dK section is out of range (must be 1-480)") % (w, k))


def apply_judge_style(root, mode, dry_run=False):
    """Switch the judgement line between the default horizontal line and the
    hollow-ring (KeyImage) style by editing the ROOT skin.ini.

    ring : 按当前 ini + 当前圆球 alpha 轮廓动态生成/复用 Custom/JudgementLine/ 贴图，
           再写 KeyImageN / KeyImageND、StageHint=empty、KeysUnderNotes=0；
           中间版本仅当动态生成失败且静态烘焙库齐全（球仍默认轮廓）时回退只读静态图。
    line : remove the ring block, set StageHint back to the horizontal line,
           KeysUnderNotes -> 1.
    ColumnWidth / HitPosition 不在这里改：按 ini 现有值生成/匹配。
    """
    ini = os.path.join(root, "skin.ini")
    info = {"ok": True, "scheme": "judge/%s" % mode, "deleted": [],
            "written": [], "dry_run": dry_run, "sections": 0}
    if not os.path.isfile(ini):
        info.update(ok=False, error="skin.ini not found")
        return info
    if mode not in ("line", "ring"):
        raise ValueError("unknown judge style: %r" % (mode,))
    if dry_run:
        return info
    base_by_sec = None
    if mode == "ring":
        validate_ring_geometry(root)
        try:
            res = _jo.ensure_outline_assets(root)
            base_by_sec = res["columns"]
            info.update(generated=res["generated"], reused=res["reused"],
                        ball=res.get("circle_ball"), ring_source="generated")
        except Exception as e:
            # 中间版本兜底：只有所有列仍是默认圆球、且静态库覆盖全部组合时才用只读烘焙图。
            fb = None
            try:
                fb = _jo.static_columns(root)
            except Exception:
                fb = None
            if not fb:
                raise ValueError(t("Could not generate ring textures: %s") % e)
            base_by_sec = fb
            info.update(ring_source="static_fallback", fallback_reason=str(e),
                        generated=[], reused=[])
    text, bom, crlf = _read_ini(ini)
    parts = re.split(r"(?m)(?=^\[Mania\]\s*$)", text)
    head, sections = parts[0], parts[1:]
    out = []
    changed = 0
    for sec_i, b in enumerate(sections):
        k = _section_key(b)
        if k is None:
            out.append(b.strip("\n"))
            continue
        saved_keys = _ring_saved_keys(b)
        lines = _strip_judge_block(b).split("\n")
        if mode == "ring":
            # Ring mode temporarily owns KeyImageN/D. Preserve hand-written or
            # external mappings as comments so switching back to line restores them.
            active_keys = [l for l in lines if _is_key_image_line(l)]
            if active_keys:
                saved_keys = active_keys
            lines = [l for l in lines if not _is_key_image_line(l)]
            widths = _jr.section_widths(b, k)
            if not widths:
                out.append("\n".join(lines).strip("\n"))
                continue
            hit = round(_jr.section_hit(b), 3)
            lines = _set_section_value(lines, "KeysUnderNotes", "0")
            lines = _set_section_value(lines, "StageHint", JUDGE_EMPTY_HINT)
            block = _judge_ring_block(k, widths, hit, (base_by_sec or {}).get(sec_i) or [], saved_keys)
            idx = next((i for i, l in enumerate(lines) if l.strip() == "// Notes //"), None)
            if idx is None:
                idx = next((i for i, l in enumerate(lines) if re.match(r"(?i)^\s*NoteImage\d+", l)), None)
            if idx is None:
                idx = next((i for i, l in enumerate(lines) if "// Colours //" in l), len(lines))
            lines[idx:idx] = block.split("\n")
            changed += 1
        else:
            if saved_keys:
                lines.extend(saved_keys)
            lines = _set_section_value(lines, "KeysUnderNotes", "1")
            lines = _set_section_value(lines, "StageHint", JUDGE_LINE_HINT)
        out.append("\n".join(lines).strip("\n"))
    new = head.rstrip("\n") + "\n\n" + "\n\n".join(out) + "\n"
    info["sections"] = changed
    if new != text:
        _write_ini(ini, new, bom, crlf)
        info["written"] = ["skin.ini"]
    sl_info = _sl.sync_for_judge_mode(root, mode)
    info["stage_light"] = sl_info
    if sl_info.get("written") and "skin.ini" not in info.get("written", []):
        info.setdefault("written", []).append("skin.ini")
    return info


def refresh_ring_after_change(root, dry_run=False):
    """圆环模式开着时，几何/球贴图相关写入之后调用：按最新 ini/球轮廓重生成并重写引用。

    不是 ring 模式 → None。动态生成/写 ini 成功 → apply_judge_style 的 info。
    生成失败 → 自动切回横线（不引用缺失或错位的环图），返回 {"auto_line": True, "error": ...}。
    """
    if dry_run or current_judge_style(root) != "ring":
        return None
    try:
        return apply_judge_style(root, "ring")
    except Exception as e:
        try:
            apply_judge_style(root, "line")
        except Exception:
            pass
        return {"ok": True, "auto_line": True, "error": str(e)}


def sync_stage_light_after_change(root, dry_run=False):
    """Keep stage-light colours in sync with the applied Tap palette (line mode)."""
    mode = current_judge_style(root)
    if dry_run:
        return {"ok": True, "mode": mode, "written": []}
    try:
        colors = _sl.current_tap_colors(root)
        if colors:
            opacity = 0.0 if mode == "ring" else _sl.get_saved_opacity(root)
            if opacity is None:
                opacity = _sl.DEFAULT_OPACITY
            return _sl.apply_stage_light(root, opacity, colors, mode=mode)
        return _sl.sync_for_judge_mode(root, mode)
    except Exception as e:
        return {"ok": True, "mode": mode, "written": [], "error": str(e)}


def rewrite_notes(root, palette, tap, ln, exclude_heads=False, skip_special=True,
                  dry_run=False, head_mode="preserve", keep_custom=False):
    """Rewrite NoteImage lines in the ROOT skin.ini to point at the shared
    texture library (no files are copied).

    `head_mode` selects which scheme may supply the H (long-note head):
    "tap" when a tap style is applied, "ln" when a long-note style is applied,
    "preserve" when only geometry/other state is refreshed. If the chosen
    scheme has no head file for a note, the existing head path is kept.
    `exclude_heads=True` ("Apply tap only") always preserves existing heads.
    `keep_custom=True` keeps columns currently pointing at a Tweaks tint
    (Custom/notes/...) — only for preset apply, where the preset's own tint
    images are restored first and must survive the Notes rewrite. Manual
    "Apply Tap / Apply Long" replaces the whole note look, tint included.
    """
    ini = os.path.join(root, "skin.ini")
    if not os.path.isfile(ini):
        return {"ok": False, "error": "skin.ini not found"}
    if dry_run:
        return {"ok": True, "dry_run": True, "palette": palette, "tap": tap, "ln": ln,
                "deleted": [], "written": ["skin.ini"]}
    if exclude_heads:
        head_mode = "preserve"
    text, bom, crlf = _read_ini(ini)
    parts = re.split(r"(?m)(?=^\[Mania\]\s*$)", text)
    head, sections = parts[0], parts[1:]
    notes_prefix, notes_dir = _notes_prefix_and_dir(root)
    changed = 0
    out = []
    for b in sections:
        k = _section_key(b)
        cw = _section_field(b, "ColumnWidth")
        if k is None or cw is None:
            out.append(b)
            continue
        if skip_special and k == 10 and _four_six_block(b):
            out.append(b)                       # 4+6K special 10K keeps its own mapping
            continue
        first = cw.split(",")[0].strip()
        try:
            column_width = float(first)
        except ValueError:
            out.append(b)
            continue
        old_heads = {}
        old_tails = {}
        old_custom = {}
        for line in b.split("\n"):
            m = re.match(r"(?i)^\s*NoteImage(\d+)H\s*:\s*(.+?)\s*$", line)
            if m:
                old_heads[int(m.group(1))] = m.group(2)
            m = re.match(r"(?i)^\s*NoteImage(\d+)T\s*:\s*(.+?)\s*$", line)
            if m:
                old_tails[int(m.group(1))] = line
            if not keep_custom:
                continue
            m = re.match(r"(?i)^\s*NoteImage(\d+)([HLT]?)\s*:\s*(.+?)\s*$", line)
            if m and _tw.is_custom_note_value(m.group(3)):
                old_custom[(int(m.group(1)), m.group(2).upper())] = line
        cleaned = "\n".join(l for l in b.split("\n")
                            if not re.match(r"(?i)^\s*NoteImage\d+", l))
        block = _notes_block(k, palette, tap, ln, notes_prefix, notes_dir,
                             head_mode=head_mode, old_heads=old_heads,
                             mode_4k=_cc.mode_for_root(root))
        blines = block.split("\n")
        if old_custom:
            # 预设应用专用：预设自带的 Tweaks 染色列（Custom/notes/...）保持不动，
            # 避免染色路径被方案重写抹回 Assets/Notes。
            for bi, bl in enumerate(blines):
                m = re.match(r"(?i)^\s*NoteImage(\d+)([HLT]?)\s*:", bl)
                if m and (int(m.group(1)), m.group(2).upper()) in old_custom:
                    blines[bi] = old_custom[(int(m.group(1)), m.group(2).upper())]
        block = "\n".join(_with_preserved_tails(blines, old_tails))
        if "// Colours //" in cleaned:
            cleaned = cleaned.replace("// Colours //", block + "\n// Colours //", 1)
        else:
            cleaned = cleaned.rstrip("\n") + "\n" + block
        out.append(cleaned.strip("\n"))
        changed += 1
    new = head.rstrip("\n") + "\n\n" + "\n\n".join(out) + "\n"
    _write_ini(ini, new, bom, crlf)
    return {"ok": True, "sections": changed, "palette": palette, "tap": tap, "ln": ln,
            "scheme": "notes/%s/%s/%s" % (palette, tap, ln),
            "deleted": [], "written": ["skin.ini"]}


GEOM_FIELDS = ("ColumnWidth", "ColumnStart", "ColumnSpacing", "SplitStages",
               "ColumnLineWidth")


def apply_columnwidth_fields(root, template_path):
    """Copy only the geometry fields from a ColumnWidth template into the ROOT
    skin.ini, keeping the user's current NoteImage paths and colours."""
    ini = os.path.join(root, "skin.ini")
    if not os.path.isfile(ini) or not os.path.isfile(template_path):
        return {"ok": False, "error": "skin.ini or template missing"}
    tpl_text, _, _ = _read_ini(template_path)
    tpl = {}
    for b in re.split(r"(?m)(?=^\[Mania\]\s*$)", tpl_text)[1:]:
        k = _section_key(b)
        if k is not None:
            tpl[k] = b
    text, bom, crlf = _read_ini(ini)
    parts = re.split(r"(?m)(?=^\[Mania\]\s*$)", text)
    head, sections = parts[0], parts[1:]
    out = []
    for b in sections:
        k = _section_key(b)
        src = tpl.get(k)
        if src is None:
            out.append(b)
            continue
        lines = b.split("\n")
        result = []
        present = set()
        for line in lines:
            m = re.match(r"(?i)^\s*(%s)\s*:" % "|".join(GEOM_FIELDS), line)
            if not m:
                result.append(line)
                continue
            key = m.group(1)
            val = _section_field(src, key)
            present.add(key.lower())
            if val is not None:
                result.append("   %s: %s" % (key, val))
        # fields the target did not have -> insert after its ColumnWidth line
        insert_at = next((i + 1 for i, l in enumerate(result)
                          if re.match(r"(?i)^\s*ColumnWidth\s*:", l)), len(result))
        missing = []
        for key in GEOM_FIELDS:
            if key.lower() in present:
                continue
            val = _section_field(src, key)
            if val is not None:
                missing.append("   %s: %s" % (key, val))
        result[insert_at:insert_at] = missing
        out.append("\n".join(result).strip("\n"))
    new = head.rstrip("\n") + "\n\n" + "\n\n".join(out) + "\n"
    _write_ini(ini, new, bom, crlf)
    return {"ok": True, "sections": len(out)}


def apply_columnwidth(root, variant, dry_run=False):
    dest = os.path.join(root, "skin.ini")
    info = {"scheme": f"columnwidth/{variant['name']}", "deleted": [], "written": [],
            "dry_run": dry_run}
    if dry_run:
        info["written"] = ["skin.ini"]
        if os.path.isfile(dest):
            info["deleted"] = ["skin.ini"]
        return info
    # v1.5: only the geometry fields are taken from the variant; the root ini's
    # NoteImage paths and colours stay, then the LN drawers are re-pointed to
    # whatever width the new ColumnWidth implies.
    sel = current_notes_selection(root)
    res = apply_columnwidth_fields(root, variant["file"])
    if sel:
        rewrite_notes(root, sel[0], sel[1], sel[2])
    info["written"].append("skin.ini")
    info["sections"] = res.get("sections", 0)
    return info


def _rnd(x):
    return int(x + 0.5)


def _spacing_has_negative(raw):
    """True when a ColumnSpacing value contains at least one negative entry."""
    for part in str(raw or "").split(","):
        try:
            if float(part.strip()) < 0:
                return True
        except ValueError:
            pass
    return False


def _four_six_block(block):
    """A 10K section is in 4+6K mode only when its ColumnSpacing has a negative entry."""
    m = re.search(r'(?mi)^\s*ColumnSpacing\s*:\s*(.*?)\s*$', block)
    return bool(m and _spacing_has_negative(m.group(1)))


def geometry_for(mode, k, four_six=False, lane_width=None, total_width=None):
    """Geometry fields for one key count, generated by rule instead of an ini.

    mode = 'lane'      -> Fixed Lane / For NEW players: ColumnStart 固定 85，
                          轨宽 57（9K 总宽 513，右缘 85+513 = 598，
                          接近最窄 5:4 屏的右缘 600；10-18K 同样填 57，交给 osu 缩放）
    mode = 'playfield' -> total width stays ~281.8 (single stage) or ~563.6
                          (10K+, two stages), lanes narrow as keys increase
    four_six           -> 10K becomes the 4+6 layout (100-wide overlapped lanes)
    lane_width         -> ColumnWidth 生成器：Fixed Lane 的自定义每轨宽
    total_width        -> ColumnWidth 生成器：Fixed Playfield 的自定义面板总宽
                          （1–9K 用该总宽；10–18K 双舞台用 2×；1–3K 轨宽=4K 轨宽）
    """
    # 16:9 golden-ratio axis (x centre 326 in 480-high playfield coords).
    # Single-stage playfields span 281.8 (4K = 70 wide, ColumnStart = 186);
    # 10K+ co-op uses two stages (2 x 281.8).
    COL_WIDTH_BASE = 281.8
    PLAYFIELD_CENTER = 326
    if four_six and k == 10:
        return {
            'ColumnWidth': ','.join(['100'] * 10),
            'ColumnStart': '226',
            'ColumnSpacing': '-100,-100,-100,-100,0,-100,-100,-100,-100',
            'SplitStages': '0',
            'ColumnLineWidth': ','.join(['0'] * 11),
        }
    if mode == 'lane':
        w = int(lane_width) if lane_width is not None else 57
        return {
            'ColumnWidth': ','.join([str(w)] * k),
            'ColumnStart': '85',
            'SplitStages': '0' if k >= 10 else None,
            'ColumnLineWidth': ','.join(['0'] * (k + 1)),
        }
    base = float(total_width) if total_width is not None else COL_WIDTH_BASE
    if k <= 3:
        w = max(1, _rnd(base / 4))
    elif k < 10:
        w = max(1, _rnd(base / k))
    else:
        w = max(1, _rnd(base * 2 / k))
    total = w * k
    return {
        'ColumnWidth': ','.join([str(w)] * k),
        'ColumnStart': str(max(0, _rnd(PLAYFIELD_CENTER - total / 2))),
        'SplitStages': '0' if k >= 10 else None,
        'ColumnLineWidth': ','.join(['0'] * (k + 1)),
    }


def apply_width_rule(root, mode, four_six=False, dry_run=False,
                     lane_width=None, total_width=None, skip_existing_four_six=False):
    """Rewrite the geometry of the ROOT skin.ini from the rule (no ini template).

    Preserves existing NoteImage paths (including Custom/notes/... custom colors)
    across all key counts. Only touches 10K NoteImage lines when toggling 4+6K
    on or off.
    """
    ini = os.path.join(root, 'skin.ini')
    if not os.path.isfile(ini):
        return {'ok': False, 'error': 'skin.ini not found'}
    if dry_run:
        return {'ok': True, 'dry_run': True, 'deleted': [], 'written': ['skin.ini']}
    # Snapshot current standard note selection & any active custom-note scheme BEFORE edits
    sel_before = current_notes_selection(root)
    text, bom, crlf = _read_ini(ini)
    parts = re.split(r'(?m)(?=^\[Mania\]\s*$)', text)
    head, sections = parts[0], parts[1:]
    # Collect active NoteImage template per color token ('1','2','S' x '','H','L') from 4K/3K
    # so leaving 10K 4+6K restores whatever is actually active (incl. Custom/notes/...).
    active_by_stem = {}
    for b in sections:
        bk = _section_key(b)
        if bk == 10 and '/4+6k/' in b.replace('\\', '/').lower():
            continue
        for line in b.split('\n'):
            m = re.match(r'(?i)^\s*NoteImage\d+([HL]?)\s*:\s*(.+?)\s*$', line)
            if m:
                val = m.group(2).strip()
                bn = os.path.splitext(os.path.basename(val.replace('\\', '/')))[0]
                if bn.startswith('mania-note') and bn not in active_by_stem:
                    active_by_stem[bn] = val
    out = []
    for b in sections:
        k = _section_key(b)
        if k is None:
            out.append(b)
            continue
        if four_six and k == 10 and skip_existing_four_six and _four_six_block(b):
            # 生成器在 4+6K 已启用时保留现有 10K 特殊布局（不重写 10K）。
            out.append(b.strip('\n'))
            continue
        geom = geometry_for(mode, k, four_six, lane_width=lane_width, total_width=total_width)
        geom_ci = {gk.lower(): (gk, gv) for gk, gv in geom.items()}
        lines = b.split('\n')
        old_tails = {}
        for line in lines:
            m = re.match(r'(?i)^\s*NoteImage(\d+)T\s*:', line)
            if m:
                old_tails[int(m.group(1))] = line
        result = []
        written = set()
        for line in lines:
            m = re.match(r'(?i)^\s*(ColumnWidth|ColumnStart|ColumnSpacing|SplitStages|ColumnLineWidth)\s*:', line)
            if not m:
                result.append(line)
                continue
            low = m.group(1).lower()
            if low == 'columnspacing':
                continue                     # dropped; re-inserted only when the rule wants it
            canon_key, val = geom_ci.get(low, (m.group(1), None))
            written.add(low)
            if val is None:
                continue                     # rule has no such field -> drop the line
            result.append('   %s: %s' % (canon_key, val))
        idx = next((i for i, l in enumerate(result) if re.match(r'(?i)^\s*ColumnWidth\s*:', l)), None)
        insert_at = (idx + 1) if idx is not None else len(result)
        missing_lines = []
        for gk in ('ColumnStart', 'ColumnWidth', 'ColumnSpacing', 'SplitStages', 'ColumnLineWidth'):
            gv = geom.get(gk)
            if gv is not None and gk.lower() not in written:
                missing_lines.append('   %s: %s' % (gk, gv))
        if missing_lines:
            result[insert_at:insert_at] = missing_lines
        if four_six and k == 10:
            # the 10K block also needs its five-colour 4+6K sprite mapping
            pal = sel_before[0] if sel_before else 'Pastel Palette'
            notes_prefix, notes_dir = _notes_prefix_and_dir(root)
            if not os.path.isdir(os.path.join(notes_dir, pal, '4+6K')):
                pal = next((p for p in sorted(os.listdir(notes_dir))
                            if os.path.isdir(os.path.join(notes_dir, p, '4+6K'))),
                           'Pastel Palette')
            order = ['11', '12', '13', '21', '22', '21', '22', '11', '12', '13']
            body = [l for l in result if not re.match(r'(?i)^\s*NoteImage\d+', l)]
            block = []
            for i, code in enumerate(order):
                block.append('   NoteImage%d: %s/%s/4+6K/mania-note%s' % (i, notes_prefix, pal, code))
                block.append('   NoteImage%dH: %s/%s/4+6K/mania-note%sH' % (i, notes_prefix, pal, code))
                block.append('   NoteImage%dL: %s/%s/4+6K/mania-note%sL' % (i, notes_prefix, pal, code))
            block = _with_preserved_tails(block, old_tails)
            if '// Colours //' in body:
                at = body.index('// Colours //')
                body[at:at] = block
            else:
                body.extend(block)
            result = body
        elif (not four_six) and k == 10 and '/4+6k/' in b.replace('\\', '/').lower():
            # Leaving 4+6K: restore ONLY the 10K block back to standard note sprites
            # (preserving any Custom/notes/... entries seen in other sections).
            body = [l for l in result if not re.match(r'(?i)^\s*NoteImage\d+', l)]
            block = []
            notes_prefix, notes_dir = _notes_prefix_and_dir(root)
            pal, tap, ln = sel_before or ('Pastel Palette', 'Tap- bold', 'LN- nail')
            for i, c in enumerate(_column_colors(10)):
                n = _NOTE_NAMES[c]
                tap_p = active_by_stem.get(n) or ('%s/%s/%s/%s' % (notes_prefix, pal, tap, n))
                head_p = active_by_stem.get(n + 'H')
                if not head_p:
                    for hs in (ln, tap):
                        if os.path.isfile(os.path.join(notes_dir, pal, hs, n + 'H.png')):
                            head_p = '%s/%s/%s/%sH' % (notes_prefix, pal, hs, n)
                            break
                ln_p = active_by_stem.get(n + 'L') or ('%s/%s/%s/%sL' % (notes_prefix, pal, ln, n))
                block.append('   NoteImage%d: %s' % (i, tap_p))
                if head_p:
                    block.append('   NoteImage%dH: %s' % (i, head_p))
                block.append('   NoteImage%dL: %s' % (i, ln_p))
            block = _with_preserved_tails(block, old_tails)
            if '// Colours //' in body:
                at = body.index('// Colours //')
                body[at:at] = block
            else:
                body.extend(block)
            result = body
        out.append('\n'.join(result).strip('\n'))
    new = head.rstrip('\n') + '\n\n' + '\n\n'.join(out) + '\n'
    _write_ini(ini, new, bom, crlf)
    info = {'ok': True, 'scheme': 'columnwidth/%s%s' % (mode, '+4&6K' if four_six else ''),
            'deleted': [], 'written': ['skin.ini']}
    # 圆环模式开着时，列宽/布局变了 → 环图与 KeyImage/Hit 一起跟着重算（同一快照事务内）
    rinfo = refresh_ring_after_change(root)
    if isinstance(rinfo, dict) and rinfo.get("auto_line"):
        info["auto_line"] = True
        info["auto_line_error"] = rinfo.get("error") or ""
    return info


_NOTES_TWEAK_KEYS = ("notes", "note_custom", "note_studio")
_TEXTURE_TWEAK_KEYS = ("combo", "hit", "stage_light")


def _preset_tweak_subset(tdata, include_notes=True, include_textures=True):
    """Split tweaks.json into the Notes-owned part and the Texture-tweaks part."""
    out = {}
    if include_notes:
        for key in _NOTES_TWEAK_KEYS:
            if (tdata or {}).get(key):
                out[key] = tdata[key]
    if include_textures:
        for key in _TEXTURE_TWEAK_KEYS:
            if (tdata or {}).get(key):
                out[key] = tdata[key]
    return out


def _preset_texture_summary(tdata):
    """Short description of the texture tweaks stored in a tweaks.json dict."""
    bits = []
    if (tdata or {}).get("combo"):
        bits.append("Combo")
    hits = (tdata or {}).get("hit") or {}
    if hits:
        bits.append("Hit (%d)" % len(hits))
    stage = (tdata or {}).get("stage_light") or {}
    if "opacity" in stage:
        try:
            pct = int(round(float(stage["opacity"]) * 100.0))
        except (TypeError, ValueError):
            pct = 0
        bits.append("%s %d%%" % (t("Stage light"), pct))
    return ", ".join(bits) if bits else "—"


def _snapshot_preset_tweaks(root, preset_dir, include_notes=True, include_textures=True):
    """把当前根目录的 tweaks（参数 + 自定义图）按类别复制进预设目录。返回快照的文件数。"""
    dst = os.path.join(preset_dir, "tweaks")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    tdata = _preset_tweak_subset(_tw.load_tweaks(root), include_notes, include_textures)
    if not tdata:
        return 0
    os.makedirs(dst, exist_ok=True)
    n = 0
    with open(os.path.join(dst, "tweaks.json"), "w", encoding="utf-8") as f:
        json.dump(tdata, f, indent=2, ensure_ascii=False)
    # 新 Note 模型的专用方案源位图（设计器导入/外部导入）：随预设打包，保证换皮肤/换机器仍可再应用
    if include_notes:
        for fx in (tdata.get("note_studio") or {}).get("fixed_schemes") or []:
            if not isinstance(fx, dict) or fx.get("fixed") == "o2jam":
                continue
            srcf = os.path.join(root, *((fx.get("dir_rel") or ("%s/fixed/%s" % (_ns.STUDIO_DIR, fx.get("id")))).split("/")))
            if not os.path.isdir(srcf):
                continue
            for dp, _dn, fns in os.walk(srcf):
                for fn in fns:
                    sf = os.path.join(dp, fn)
                    tf = os.path.join(dst, "note_studio", "fixed", fx["id"], os.path.relpath(sf, srcf))
                    os.makedirs(os.path.dirname(tf), exist_ok=True)
                    shutil.copy2(sf, tf)
                    n += 1
        notes = tdata.get("notes") or {}
        sid = notes.get("scheme")
        if sid:
            src = os.path.join(root, *_tw.NOTES_DIR.split("/"), sid)
            if os.path.isdir(src):
                for dp, _dn, fns in os.walk(src):
                    for fn in fns:
                        sf = os.path.join(dp, fn)
                        tf = os.path.join(dst, "notes", sid, os.path.relpath(sf, src))
                        os.makedirs(os.path.dirname(tf), exist_ok=True)
                        shutil.copy2(sf, tf)
                        n += 1
        # 自定义 Note：打包被覆盖格子的生成图（tap/H 与 LN 身体）
        for rel in _nc.custom_files(root):
            src_f = os.path.join(root, *rel.split("/"))
            if not os.path.isfile(src_f):
                continue
            sub = rel
            if sub.startswith(_nc.CUSTOM_DIR + "/"):
                sub = sub[len(_nc.CUSTOM_DIR) + 1:]
            tf = os.path.join(dst, "note_custom", *sub.split("/"))
            os.makedirs(os.path.dirname(tf), exist_ok=True)
            shutil.copy2(src_f, tf)
            n += 1
    if include_textures:
        for group in ("combo", "hit"):
            if tdata.get(group):
                gdir = os.path.join(dst, group)
                os.makedirs(gdir, exist_ok=True)
                for fn in _tw._file_list(root, group):
                    sf = os.path.join(root, fn)
                    if os.path.isfile(sf):
                        shutil.copy2(sf, os.path.join(gdir, fn))
                        n += 1
    return n


def _sync_preset_tweaks(root, preset_dir, editing, refresh_tweaks=False,
                        include_notes=True, include_textures=True):
    """保存预设后同步 tweaks 快照。

    - 新建：把当前非空 tweaks 快照进预设；
    - 编辑：仅当 refresh_tweaks=True（用户主动重选了 Notes/skin.ini 类别）且当前
      皮肤有 tweaks 时才更新快照；只改名称/备注/封面时绝不把当前皮肤的 tweaks
      静默塞进无关预设。
    返回快照的文件数（未变动时为 0）。
    """
    if editing and not refresh_tweaks:
        return 0
    tdata = _preset_tweak_subset(_tw.load_tweaks(root), include_notes, include_textures)
    tw_dir = os.path.join(preset_dir, "tweaks")
    if not tdata:
        if refresh_tweaks and os.path.isdir(tw_dir):
            shutil.rmtree(tw_dir)
        return 0
    return _snapshot_preset_tweaks(root, preset_dir, include_notes, include_textures)


def _read_preset_tweaks(src):
    """Load a preset's tweaks.json strictly: a damaged preset must abort, not half-apply."""
    tp = os.path.join(src, "tweaks.json")
    if not os.path.isfile(tp):
        return {}
    try:
        with open(tp, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError("invalid preset tweaks.json: %s" % e)
    if not isinstance(data, dict):
        raise ValueError("invalid preset tweaks.json: expected an object")
    return data


def _apply_preset_tweaks(root, preset_dir, include_textures=True):
    """把预设目录里的 tweaks（图 + 参数）按类别复制回根目录。返回写入的文件数。"""
    src = os.path.join(preset_dir, "tweaks")
    if not os.path.isdir(src):
        return 0
    tdata = _read_preset_tweaks(src)
    note_data = _preset_tweak_subset(tdata, include_notes=True, include_textures=False)
    tex_data = _preset_tweak_subset(tdata, include_notes=False,
                                    include_textures=include_textures)
    n = 0
    if note_data:
        nsdir = os.path.join(src, "note_studio", "fixed")
        if os.path.isdir(nsdir):
            for dp, _dn, fns in os.walk(nsdir):
                for fn in fns:
                    sf = os.path.join(dp, fn)
                    tf = os.path.join(root, *_ns.STUDIO_DIR.split("/"), "fixed", os.path.relpath(sf, nsdir))
                    os.makedirs(os.path.dirname(tf), exist_ok=True)
                    shutil.copy2(sf, tf)
                    n += 1
        ndir = os.path.join(src, "notes")
        if os.path.isdir(ndir):
            for dp, _dn, fns in os.walk(ndir):
                for fn in fns:
                    sf = os.path.join(dp, fn)
                    tf = os.path.join(root, *_tw.NOTES_DIR.split("/"),
                                      os.path.relpath(sf, ndir))
                    os.makedirs(os.path.dirname(tf), exist_ok=True)
                    shutil.copy2(sf, tf)
                    n += 1
        ncdir = os.path.join(src, "note_custom")
        if os.path.isdir(ncdir):
            for dp, _dn, fns in os.walk(ncdir):
                for fn in fns:
                    sf = os.path.join(dp, fn)
                    tf = os.path.join(root, *_nc.CUSTOM_DIR.split("/"),
                                      os.path.relpath(sf, ncdir))
                    os.makedirs(os.path.dirname(tf), exist_ok=True)
                    shutil.copy2(sf, tf)
                    n += 1
    if tex_data:
        for group in ("combo", "hit"):
            gdir = os.path.join(src, group)
            if os.path.isdir(gdir):
                # Snapshot factory originals into Custom/orig/<group>/ BEFORE
                # overwriting root files with preset's tweaked images!
                _tw.ensure_group_orig(root, group)
                for fn in os.listdir(gdir):
                    sf = os.path.join(gdir, fn)
                    if os.path.isfile(sf):
                        shutil.copy2(sf, os.path.join(root, fn))
                        n += 1
    if note_data or tex_data:
        cur = _tw.load_tweaks(root)
        if note_data:
            cur.update(note_data)
            if "note_custom" not in tdata:
                cur.pop("note_custom", None)
            if "note_studio" not in tdata and isinstance(cur.get("note_studio"), dict):
                # 旧预设不含新模型：保留玩家的配色/形状库，但清掉 applied 标记
                st = cur["note_studio"]
                st.pop("applied", None)
                if not any(st.get(k) for k in ("custom_palettes", "custom_shapes", "schemes", "fixed_schemes")):
                    cur.pop("note_studio", None)
        if tex_data:
            cur.update(tex_data)
        _tw.save_tweaks(root, cur)
    return n


def apply_preset_tweaks(root, preset_dir, dry_run=False, include_textures=True):
    """Apply a preset's tweaks snapshot (images + tweaks.json) to the skin root."""
    src = os.path.join(preset_dir, "tweaks")
    info = {"scheme": "tweaks", "deleted": [], "written": [], "dry_run": dry_run}
    if not os.path.isdir(src):
        return info
    tdata = _read_preset_tweaks(src)
    note_data = _preset_tweak_subset(tdata, include_notes=True, include_textures=False)
    tex_data = _preset_tweak_subset(tdata, include_notes=False,
                                    include_textures=include_textures)
    targets = set()
    if os.path.isfile(os.path.join(src, "tweaks.json")) and (note_data or tex_data):
        targets.add("tweaks.json")
    if note_data:
        ndir = os.path.join(src, "notes")
        if os.path.isdir(ndir):
            for dp, _dn, fns in os.walk(ndir):
                for fn in fns:
                    rel = os.path.relpath(os.path.join(dp, fn), ndir)
                    targets.add((_tw.NOTES_DIR + "/" + rel).replace("\\", "/"))
        nsdir = os.path.join(src, "note_studio")
        if os.path.isdir(nsdir):
            for dp, _dn, fns in os.walk(nsdir):
                for fn in fns:
                    rel = os.path.relpath(os.path.join(dp, fn), nsdir)
                    targets.add((_ns.STUDIO_DIR + "/" + rel).replace("\\", "/"))
    if tex_data:
        for group in ("combo", "hit"):
            gdir = os.path.join(src, group)
            if os.path.isdir(gdir):
                for fn in os.listdir(gdir):
                    if os.path.isfile(os.path.join(gdir, fn)):
                        targets.add(fn)
    info["written"] = sorted(targets)
    if dry_run:
        return info
    _apply_preset_tweaks(root, preset_dir, include_textures=include_textures)
    return info


def apply_preset_note_custom(root, preset_dir, baseline_restored=False, dry_run=False):
    """预设应用的最后一步：对齐自定义 Note。

    - 预设保存时带自定义覆盖 → 把状态/生成图重新应用到根 ini（Notes 重写/快照之后可覆盖回自定义）；
    - 预设保存时是 Notes 基准 → 清掉当前自定义覆盖（ini 快照/Notes 重写已经给了基线；
      如果预设既没带 ini 也没带 Notes，则按当前自定义记录还原基线字段）。
    """
    if dry_run:
        return {"scheme": "note_custom/preset", "deleted": [], "written": [],
                "dry_run": True}
    want = None
    tp = os.path.join(preset_dir, "tweaks", "tweaks.json")
    if os.path.isfile(tp):
        try:
            with open(tp, "r", encoding="utf-8") as f:
                want = ((json.load(f).get("note_custom") or {}).get("applied") or None)
        except Exception:
            want = None
    st = _nc.load_state(root)
    if want:
        inf = _nc.reapply_state(root)
        inf["ok"] = True
        return inf
    if st.get("applied"):
        if baseline_restored:
            return _nc.drop_state_only(root)
        return _nc.revert_all(root)
    return {"ok": True, "changed": [], "reverted": [], "skipped": [], "ini_written": False}


def clear_note_studio_applied(root, dry_run=False):
    """旧预设恢复 Notes 后清掉新模型的 applied 标记（保留玩家配色/形状/方案库）。"""
    if dry_run:
        return {"scheme": "note_studio/preset_clear_applied", "deleted": [], "written": [],
                "dry_run": True}
    try:
        data = _tw.load_tweaks(root)
    except Exception:
        return {"scheme": "note_studio/preset_clear_applied", "ok": True, "changed": [],
                "deleted": [], "written": []}
    st = data.get("note_studio")
    if not isinstance(st, dict) or not st.get("applied"):
        return {"scheme": "note_studio/preset_clear_applied", "ok": True, "changed": [],
                "deleted": [], "written": []}
    st.pop("applied", None)
    if not any(st.get(k) for k in ("custom_palettes", "custom_shapes", "schemes", "fixed_schemes")):
        data.pop("note_studio", None)
    _tw.save_tweaks(root, data)
    return {"scheme": "note_studio/preset_clear_applied", "ok": True, "changed": ["tweaks.json"],
            "deleted": [], "written": ["tweaks.json"]}


def preset_ring_without_ini(root, presets_dir, editing, meta, skin_ticked):
    """预设保存确认：将保存环形样式但未勾 skin.ini 时返回 True。"""
    if skin_ticked:
        return False
    try:
        if editing:
            pdir = (meta or {}).get("dir") or os.path.join(presets_dir, (meta or {}).get("id", ""))
            return (os.path.isfile(os.path.join(pdir, PRESET_INI))
                    and current_judge_style(pdir) == "ring")
        return current_judge_style(root) == "ring"
    except Exception:
        return False


def confirm_preset_ring_without_ini(root, presets_dir, editing, meta, skin_ticked, title=""):
    """点保存前的确认：环形样式 + 未勾 skin.ini → askokcancel；取消返回 False。"""
    if not preset_ring_without_ini(root, presets_dir, editing, meta, skin_ticked):
        return True
    return bool(messagebox.askokcancel(
        title or t("Save preset"),
        t("With the ring judgement line style, you should tick the current skin.ini. "
          "Are you sure you want to leave it unticked?")))


def apply_ini_snapshot(root, variant, dry_run=False):
    """用预设保存的完整 skin.ini 快照覆盖根目录（整份复制，不做字段级合并）。

    预设的 ini 是完整文件快照：NoteImage 路径、各 K 的列宽/ColumnStart、判定线
    位置全部在内，一次替换保证数据稳定、不会出现字段漏改。
    """
    dest = os.path.join(root, "skin.ini")
    info = {"scheme": "skin.ini/%s" % variant.get("name", "preset"),
            "deleted": [], "written": ["skin.ini"], "dry_run": dry_run}
    src = variant.get("file", "")
    if not os.path.isfile(src):
        return {"ok": False, "error": "preset skin.ini missing", "deleted": [],
                "written": [], "scheme": "skin.ini"}
    if dry_run:
        return info
    shutil.copy2(src, dest)
    # 旧快照可能把16K第一轨写成159,255,255,204；复制后立即清掉该已知污染。
    sanitize_legacy_column_colours(dest)
    # 旧预设的 ini 快照可能仍写着 Assets/Custom/notes/...；迁到 Custom/notes/...
    try:
        _tw.migrate_legacy_custom(root)
    except Exception:
        import traceback
        traceback.print_exc()
    return info


# ---- Stable score-percent "middle" dynamic bar ----------------------------- #
# Stable draws accuracy with the legacy HUD scale 0.6 * 0.96 = 0.576 relative
# to an x768 skin canvas (the mania playfield itself uses x480, hence *1.6).
# The accuracy text ("digits + score-percent.png") is right-anchored 10 units
# from the right screen edge. Making score-percent.png wider pushes the digits
# left by 0.576 * width; these constants reproduce the community centring
# formula ((screen_width - dot - digits) / 1.14) and were checked against the
# bundled 16:9 screenshot (a 1320px bar leaves the six-digit 100.00 ~18px right
# of the 4K playfield centre; 1355px centres that test string). Production uses
# the four-digit 96.38 baseline instead, which makes the bar a little wider so
# common accuracies such as 96.38% are centred.
STABLE_HUD_HEIGHT = 768.0
STABLE_ACC_SCALE = 0.576
STABLE_ACC_RIGHT_MARGIN = 10.0
STABLE_MANIA_TO_HUD = 1.6
STABLE_ACC_REFERENCE = "96.38"       # four-digit accuracy baseline (not 100.00)
_STABLE_ACC_FALLBACK_WIDTH = 162.0   # logical px, based on the bundled score font


def _stable_number(value, default=None):
    try:
        v = float(str(value).strip())
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _parse_osu_stable_display(cfg_path):
    """Read only the display fields of a stable osu!.<user>.cfg (never log it)."""
    kv = {}
    try:
        with open(cfg_path, "r", encoding="utf-8-sig", errors="replace") as f:
            for raw in f:
                if "=" not in raw:
                    continue
                k, v = raw.split("=", 1)
                k = k.strip()
                if k:
                    kv[k] = v.strip()
    except OSError:
        return None

    def dim(keys):
        for k in keys:
            v = _stable_number(kv.get(k))
            if v is not None and v > 0:
                return int(round(v))
        return None

    full = str(kv.get("Fullscreen", "0")).strip().lower() not in ("", "0", "false", "no")
    if full:
        w = dim(("WidthFullscreen", "Width"))
        h = dim(("HeightFullscreen", "Height"))
        mode = "fullscreen"
    else:
        w = dim(("Width", "WidthFullscreen"))
        h = dim(("Height", "HeightFullscreen"))
        mode = "windowed"
    if not w or not h:
        return None
    return {"width": w, "height": h, "aspect": w / float(h),
            "mode": mode, "path": os.path.abspath(cfg_path)}


def _stable_config_dirs(root):
    seen = set()
    starts = [root]
    try:
        starts.append(os.path.dirname(os.path.abspath(__file__)))
    except Exception:
        pass
    try:
        starts.append(os.path.dirname(os.path.abspath(sys.executable)))
    except Exception:
        pass
    try:
        starts.append(os.getcwd())
    except Exception:
        pass
    for start in starts:
        if not start:
            continue
        cur = os.path.abspath(start)
        for _ in range(8):
            if cur not in seen:
                seen.add(cur)
                yield cur
            nxt = os.path.dirname(cur)
            if nxt == cur:
                break
            cur = nxt
    for env in ("LOCALAPPDATA", "APPDATA"):
        base = os.environ.get(env)
        if base:
            for name in ("osu!", "osu"):
                p = os.path.join(base, name)
                if p not in seen:
                    seen.add(p)
                    yield p


def detect_osu_stable_display(root=None, stable_config=None):
    """Return {'width','height','aspect','mode','path'} for active stable display.

    Windowed mode uses Width/Height; fullscreen uses WidthFullscreen/
    HeightFullscreen, so switching mode uses the running game's aspect ratio.
    ``stable_config`` may be a path or an already parsed dict (used by tests).
    """
    if isinstance(stable_config, dict):
        if stable_config.get("width") and stable_config.get("height"):
            out = dict(stable_config)
            out.setdefault("aspect", float(out["width"]) / float(out["height"]))
            return out
    if isinstance(stable_config, str) and os.path.isfile(stable_config):
        parsed = _parse_osu_stable_display(stable_config)
        if parsed:
            return parsed
    for d in _stable_config_dirs(root):
        cands = glob.glob(os.path.join(d, "osu!.*.cfg"))
        cands = [p for p in cands if not re.search(r"\.cfg\.\d+$", p, re.I)]
        cands.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        for p in cands:
            parsed = _parse_osu_stable_display(p)
            if parsed:
                return parsed
    return None


def _aspect_label(aspect):
    for label, (aw, ah) in (("16:9", (16, 9)), ("16:10", (16, 10)),
                            ("4:3", (4, 3)), ("5:4", (5, 4)), ("21:9", (21, 9)),
                            ("5:3", (5, 3)), ("25:16", (25, 16)), ("3:2", (3, 2))):
        if abs(aspect - aw / float(ah)) < 0.008:
            return label
    # Most monitors sold as 21:9 are 64:27 panels (2560x1080, 5120x2160),
    # or 43:18 (3440x1440). Label the ultrawide family without rounding
    # the ratio used by the percentage-width calculation.
    if 2.30 <= aspect <= 2.42:
        return "21:9"
    return "%.3f:1" % aspect


def _stable_font_logical_width(root, prefix, char):
    """Logical width of a score glyph (prefer @2x/2, then 1x, like stable)."""
    base = "%s-%s" % (prefix, char)
    for ext, div in (("@2x.png", 2.0), ("@2x.jpg", 2.0), ("@2x.jpeg", 2.0),
                     (".png", 1.0), (".jpg", 1.0), (".jpeg", 1.0)):
        p = os.path.join(root, base + ext)
        if os.path.isfile(p):
            try:
                with Image.open(p) as im:
                    return im.size[0] / div
            except Exception:
                pass
    return None


def _stable_accuracy_logical_width(root, ini):
    """Advance width of the four-digit reference accuracy text "96.38" (no % glyph)."""
    prefix = "score"
    overlap = 0.0
    if ini is not None:
        raw_prefix = ini.get("Fonts", "ScorePrefix")
        if raw_prefix:
            prefix = str(raw_prefix).strip().strip('"')
        raw_overlap = ini.get("Fonts", "ScoreOverlap")
        if raw_overlap is not None:
            overlap = _stable_number(raw_overlap, 0.0) or 0.0
    widths = []
    for ch in STABLE_ACC_REFERENCE:
        if ch == ".":
            w = _stable_font_logical_width(root, prefix, "dot")
            if w is None:
                w = _stable_font_logical_width(root, prefix, "comma")
        else:
            w = _stable_font_logical_width(root, prefix, ch)
        if w is None or w <= 0:
            return _STABLE_ACC_FALLBACK_WIDTH
        widths.append(w)
    # Stable/lazer advance: next glyph starts at width - ScoreOverlap.
    return sum(widths) - overlap * (len(widths) - 1)


def _mania_centerline_info(ini, keys):
    """Compute the mania playfield extent/centre from skin.ini for ``keys``."""
    if ini is None:
        return None
    try:
        keys = max(1, min(18, int(keys)))
    except (TypeError, ValueError):
        keys = 4
    sec = ini.mania_for(keys)
    if sec is None:
        return None

    def nums(raw, count, default):
        vals = []
        for part in str(raw or "").split(","):
            part = part.strip()
            if part:
                v = _stable_number(part)
                if v is not None:
                    vals.append(v)
        vals = vals[:count]
        while len(vals) < count:
            vals.append(default)
        return vals

    widths = nums(sec.get("ColumnWidth"), keys, 30.0)
    spacings = nums(sec.get("ColumnSpacing"), max(0, keys - 1), 0.0)
    start = _stable_number(sec.get("ColumnStart"), 136.0)
    cols = []
    x = start
    for i, w in enumerate(widths):
        cols.append((x, x + w))
        if i < keys - 1:
            x += w + spacings[i]
    split = str(sec.get("SplitStages") or "0").strip().lower() in ("1", "true", "yes")
    if split and keys > 1:
        half = keys // 2
        sep = _stable_number(sec.get("StageSeparation"), 0.0) or 0.0
        x = cols[half - 1][1] + sep
        for i in range(half, keys):
            w = widths[i]
            cols[i] = (x, x + w)
            if i < keys - 1:
                x += w + spacings[i]
    left, right = cols[0][0], cols[-1][1]
    return {"keys": keys, "start": start, "left": left, "right": right,
            "width": right - left, "center": (left + right) / 2.0}


def score_percent_middle_metrics(root, keys=4, stable_config=None, ini=None):
    """Inputs and exact PNG sizes for a dynamically centred middle bar."""
    display = detect_osu_stable_display(root, stable_config=stable_config)
    if display:
        aspect = float(display["aspect"])
    else:
        aspect = 16.0 / 9.0
        display = {"width": 0, "height": 0, "aspect": aspect, "mode": "fallback", "path": None}
    if ini is None:
        ini_path = os.path.join(root, "skin.ini")
        if os.path.isfile(ini_path):
            try:
                ini = SkinIni.load(ini_path)
            except Exception:
                ini = None
    center = _mania_centerline_info(ini, keys)
    if center is None:
        center = {"keys": int(keys), "start": 178.0, "left": 178.0, "right": 474.0,
                  "width": 296.0, "center": 326.0, "fallback": True}
    # Stable squeezes an overly wide panel from ColumnStart to the screen edge.
    logical_screen_w = 480.0 * aspect
    left, right, c = center["left"], center["right"], center["center"]
    if right > logical_screen_w + 0.5 and center["start"] < logical_screen_w and right > center["start"]:
        fit = (logical_screen_w - center["start"]) / (right - center["start"])
        left = center["start"]
        c = center["start"] + (c - center["start"]) * fit
        right = logical_screen_w
    screen_w_hud = STABLE_HUD_HEIGHT * aspect
    digits_w = _stable_accuracy_logical_width(root, ini)
    target_hud = c * STABLE_MANIA_TO_HUD
    raw_width = ((screen_w_hud - STABLE_ACC_RIGHT_MARGIN - target_hud
                  - STABLE_ACC_SCALE * digits_w / 2.0) / STABLE_ACC_SCALE)
    width = max(1, int(round(raw_width)))
    base_h = 50
    base_2x_h = 100
    return {
        "width": width, "height": base_h, "at2x_width": width * 2, "at2x_height": base_2x_h,
        "raw_width": raw_width, "clamped": raw_width < 1.0,
        "aspect": aspect, "aspect_label": _aspect_label(aspect),
        "resolution": ("%dx%d" % (display["width"], display["height"])) if display.get("width") else "—",
        "resolved_width": display.get("width", 0), "resolved_height": display.get("height", 0),
        "mode": display.get("mode", "fallback"), "stable_path": display.get("path"),
        "keys": center["keys"], "center_x": c, "center_left": left, "center_right": right,
        "center_start": center["start"], "center_fallback": bool(center.get("fallback")),
        "digits_width": digits_w, "logical_screen_width": logical_screen_w,
        "stable_found": display.get("mode") != "fallback",
    }


def _write_transparent_png(path, width, height):
    tmp = path + ".tmp"
    Image.new("RGBA", (int(width), int(height)), (0, 0, 0, 0)).save(tmp, "PNG", optimize=False)
    os.replace(tmp, path)


def apply_score_percent(root, variant, dry_run=False, keys=4, stable_config=None):
    # score-percent 是"两套 × 原版/@2x"共四个文件：default（白色 % 图标）、
    # middle（透明长条）。middle 按 stable 当前画面比例与面板中轴动态生成；
    # default / 其他变体仍原样复制原版和 @2x，避免根目录里混搭。
    name = "score-percent.png"
    name2x = "score-percent@2x.png"
    info = {"scheme": f"score-percent/{variant['name']}", "deleted": [], "written": [],
            "dry_run": dry_run}
    if variant.get("name") == "middle":
        metrics = score_percent_middle_metrics(root, keys=keys, stable_config=stable_config)
        info.update(metrics)
        info["generated"] = True
        info["written"] = [name, name2x]
        if dry_run:
            return info
        for n in (name, name2x):
            p = os.path.join(root, n)
            if os.path.isfile(p):
                os.remove(p)
                info["deleted"].append(n)
        _write_transparent_png(os.path.join(root, name), metrics["width"], metrics["height"])
        _write_transparent_png(os.path.join(root, name2x), metrics["at2x_width"], metrics["at2x_height"])
        return info
    src_dir = os.path.dirname(variant["file"])
    src2x = os.path.join(src_dir, name2x)
    has2x = os.path.isfile(src2x)
    dest = os.path.join(root, name)
    dest2x = os.path.join(root, name2x)
    names = [name] + ([name2x] if has2x else [])
    if dry_run:
        info["written"] = names
        return info
    # Both root variants are managed as a pair: never leave a stale @2x bar behind
    # when the chosen source ships only the 1x texture.
    for n in (name, name2x):
        p = os.path.join(root, n)
        if os.path.isfile(p):
            os.remove(p)
            info["deleted"].append(n)
    shutil.copy2(variant["file"], dest)
    info["written"].append(name)
    if has2x:
        shutil.copy2(src2x, dest2x)
        info["written"].append(name2x)
    return info


def apply_score_percent_preset(root, variant, keys=4, dry_run=False, stable_config=None):
    """Preset-batch adapter; export may inject a stable display geometry for middle."""
    return apply_score_percent(root, variant, dry_run=dry_run, keys=keys, stable_config=stable_config)


def apply_selection_mod(root, variant, dry_run=False):
    # Only icons that belong to SOME selection-mod variant are "managed".
    # Icons that live ONLY in the skin root — selection-mod-key1..9.png, and any
    # custom root-only mod icon — are unmanaged and must survive a variant
    # switch untouched (the user's earlier rule: key textures are unrelated to
    # selection-mod switching).  We delete a root icon only when it is managed
    # AND absent from the target variant, and we copy every file the target
    # variant provides (so co-op / keycoop etc. DO get replaced by the variant).
    variant_path = variant["path"]
    sm_parent = os.path.dirname(variant_path)            # .../Assets/selection-mod
    managed = set()
    for sub in glob.glob(os.path.join(sm_parent, "*")):
        if os.path.isdir(sub):
            for n in os.listdir(sub):
                if n.lower().endswith(".png"):
                    managed.add(n)

    root_files = [os.path.basename(p)
                  for p in glob.glob(os.path.join(root, "selection-mod-*.png"))]
    src_files = set(os.listdir(variant_path))
    # Delete managed icons that this variant does NOT provide; keep everything else.
    del_names = sorted(n for n in root_files if n in managed and n not in src_files)

    info = {"scheme": f"selection-mod/{variant['name']}", "deleted": [], "written": [],
            "dry_run": dry_run}
    if dry_run:
        info["deleted"] = del_names
        info["written"] = sorted(src_files)
        return info
    for name in del_names:
        os.remove(os.path.join(root, name))
        info["deleted"].append(name)
    for name in sorted(src_files):
        shutil.copy2(os.path.join(variant_path, name), os.path.join(root, name))
        info["written"].append(name)
    return info


# --------------------------------------------------------------------------- #
# Detect which variant is currently applied in the live skin root
# --------------------------------------------------------------------------- #
def _md5(path):
    import hashlib
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


# The 5 params the Column Width layout editor rewrites. Ignoring them leaves
# a fingerprint that still identifies which preset ROOT was based on after
# Apply Layout changed the user's own numbers.
LAYOUT_KEYS = {"columnwidth", "scoreposition", "comboposition",
               "hitposition", "lightposition"}


def _ini_mania_fingerprint(ini_path, ignore_layout=False):
    """Normalized fingerprint of every [Mania] section in *ini_path*.

    Used to recognise which column-width variant is currently applied: a
    column-width variant is a whole skin.ini, so the live root skin.ini's
    [Mania] blocks match the applied variant's exactly (when it was applied
    without later manual edits).

    ignore_layout=True drops the 5 layout params from the fingerprint, so a
    preset can still be recognised after Apply Layout edited those values.
    Default False keeps the original exact-match behaviour unchanged."""
    if not ini_path or not os.path.isfile(ini_path):
        return None
    try:
        text = open(ini_path, "r", encoding="utf-8", errors="ignore").read()
    except Exception:
        return None
    sections, buf, in_mania = [], [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            if in_mania:
                sections.append(buf)
                in_mania, buf = False, []
            if s.lower() == "[mania]":
                in_mania = True
            continue
        if in_mania:
            buf.append(s)
    if in_mania and buf:
        sections.append(buf)
    norm = []
    for sec in sections:
        for ln in sec:
            ln = ln.split("//")[0].strip()      # drop comments
            if not ln:
                continue
            if ":" in ln:
                k, _, v = ln.partition(":")
                key = k.strip().lower()
                if ignore_layout and key in LAYOUT_KEYS:
                    continue
                norm.append(f"{key}:{v.strip().lower()}")
            else:
                norm.append(ln.lower())
    return "\n".join(norm)


def detect_applied_columnwidth(output_root, model):
    fp = _ini_mania_fingerprint(os.path.join(output_root, "skin.ini"))
    if fp is None:
        return None
    for cw in model.columnwidths:
        if _ini_mania_fingerprint(cw["file"]) == fp:
            return cw["name"]
    return None


def detect_applied_score_percent(output_root, model):
    root_file = os.path.join(output_root, "score-percent.png")
    if not os.path.isfile(root_file):
        return None
    h = _md5(root_file)
    for sp in model.score_percent:
        if os.path.isfile(sp["file"]) and _md5(sp["file"]) == h:
            return sp["name"]
    # middle is generated dynamically per stable aspect/playfield centre, so its
    # hash changes; the fully transparent bitmap still identifies it.
    try:
        with Image.open(root_file) as im:
            if im.convert("RGBA").getchannel("A").getbbox() is None:
                for sp in model.score_percent:
                    if sp["name"] == "middle":
                        return "middle"
    except Exception:
        pass
    return None


def detect_applied_selection_mod(output_root, model):
    root_files = {}
    for p in glob.glob(os.path.join(output_root, "selection-mod-*.png")):
        if "@2x" in p:
            continue
        root_files[os.path.basename(p)] = _md5(p)
    if not root_files:
        return None
    for sm in model.selection_mods:
        sm_files = {}
        for p in glob.glob(os.path.join(sm["path"], "selection-mod-*.png")):
            if "@2x" in p:
                continue
            sm_files[os.path.basename(p)] = _md5(p)
        if sm_files and all(root_files.get(k) == v for k, v in sm_files.items()):
            return sm["name"]
    return None


# --------------------------------------------------------------------------- #
# Layout editing engine (Column Width tab)
# --------------------------------------------------------------------------- #
# Gameplay preview shows a fixed 4-key stage; ColumnWidth input maps to either
# the per-lane width (normal method) or the TOTAL width (sum method).
PREVIEW_KEYS = 4
# Official osu!mania playfield height is 480 px (osu! wiki, skin.ini [Mania]).
# ScorePosition / ComboPosition / HitPosition / LightPosition are y-coordinates
# measured from the TOP of the playfield, so their valid range is 0..480.
# (An earlier build used 520 as an arbitrary guess; corrected to 480 per wiki.)
PLAYFIELD_H = 480
# Make the preview canvas 1:1 with the playfield so 1 dragged pixel == 1 osu! px.
CANVAS_W, CANVAS_H = 320, PLAYFIELD_H
CANVAS_MARGIN = 20
POS_MAX = PLAYFIELD_H  # clamp for Score/Combo/Hit/Light inputs


def _read_mania_current(path):
    """Return {(keys, pname): current_value_str} for the 5 layout params
    in every [Mania] block of `path`. Used as the BASE when applying a layout
    from a preset file instead of from root."""
    current = {}
    in_mania = False
    cur_keys = None
    with open(path, "r", encoding="utf-8", newline="") as f:
        for line in f:
            s = line.strip()
            if s.startswith("[Mania]"):
                in_mania, cur_keys = True, None
                continue
            if s.startswith("[") and not s.startswith("[Mania]"):
                in_mania, cur_keys = False, None
                continue
            if in_mania:
                m = re.match(r"^\s*Keys\s*:\s*(\d+)", line)
                if m:
                    cur_keys = int(m.group(1))
                    continue
                for pname in ("ColumnWidth", "ScorePosition", "ComboPosition",
                              "HitPosition", "LightPosition"):
                    if re.match(rf"^\s*{pname}\s*:", line):
                        current[(cur_keys, pname)] = line.partition(":")[2].strip()
    return current


def _rewrite_mania_params(path, apply_fn, base_path=None):
    """Rewrite the 5 mania layout params in every [Mania] block of `path`.

    `apply_fn(pname, keys, current_value_str) -> new_value_str`.
    Everything else (comments, CRLF, ColumnStart/Spacing/LineWidth…) is preserved.

    `base_path` (optional): when given, the `current_value_str` passed to
    `apply_fn` is read from this file (keyed by [Mania] Keys + pname) instead of
    from `path` itself. This lets us treat a PRESET skin.ini as the editing base
    while still writing the result into root skin.ini. When None, `path` is its
    own base (the default incremental-edit-on-root behaviour).
    """
    base_current = _read_mania_current(base_path) if base_path else None
    with open(path, "r", encoding="utf-8", newline="") as f:
        lines = f.read().splitlines(keepends=True)
    out = []
    in_mania = False
    cur_keys = None
    for line in lines:
        s = line.strip()
        if s.startswith("[Mania]"):
            in_mania, cur_keys = True, None
            out.append(line)
            continue
        if s.startswith("[") and not s.startswith("[Mania]"):
            in_mania, cur_keys = False, None
            out.append(line)
            continue
        if in_mania:
            m = re.match(r"^\s*Keys\s*:\s*(\d+)", line)
            if m:
                cur_keys = int(m.group(1))
                out.append(line)
                continue
            handled = False
            for pname in ("ColumnWidth", "ScorePosition", "ComboPosition",
                          "HitPosition", "LightPosition"):
                if re.match(rf"^\s*{pname}\s*:", line):
                    pre, _, value = line.partition(":")
                    # Base value: from the preset file if a base_path is given,
                    # otherwise from the destination file's own current line.
                    if base_current is not None:
                        cur = base_current.get((cur_keys, pname), value.strip())
                    else:
                        cur = value.strip()
                    newval = apply_fn(pname, cur_keys, cur)
                    ending = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
                    out.append(f"{pre}: {newval}{ending}")
                    handled = True
                    break
            if handled:
                continue
        out.append(line)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("".join(out))


def read_mania_values(path, prefer_keys=PREVIEW_KEYS):
    """Return the [Mania] block with keys==prefer_keys (else the first block):
    {keys, cw:[int...], score, combo, hit, light}."""
    blocks = []
    cur = None
    with open(path, "r", encoding="utf-8", newline="") as f:
        for line in f:
            s = line.strip()
            if s.startswith("[Mania]"):
                cur = {"keys": None, "cw": None, "score": None,
                       "combo": None, "hit": None, "light": None}
                blocks.append(cur)
            elif s.startswith("["):
                cur = None
            elif cur is not None:
                m = re.match(r"^\s*Keys\s*:\s*(\d+)", line)
                if m:
                    cur["keys"] = int(m.group(1))
                    continue
                m = re.match(r"^\s*ColumnWidth\s*:\s*(.+)", line)
                if m:
                    cur["cw"] = [int(x) for x in m.group(1).split(",") if x.strip() != ""]
                    continue
                for pname, key in (("ScorePosition", "score"), ("ComboPosition", "combo"),
                                   ("HitPosition", "hit"), ("LightPosition", "light")):
                    m = re.match(rf"^\s*{pname}\s*:\s*(\d+)", line)
                    if m:
                        cur[key] = int(m.group(1))
                        break
    if not blocks:
        return None
    return next((b for b in blocks if b["keys"] == prefer_keys), blocks[0])


def _detect_cw_method(path):
    """Decide 'sum' vs 'normal' from the variant skin.ini CONTENT (not its name).

    - 'normal' (Column width): every lane keeps a FIXED width across all key
      counts, so the per-lane value is (almost) identical in every [Mania] block.
    - 'sum' (General width): the TOTAL playfield width is meant to stay fixed, so
      individual lanes get narrower as keys increase -> the per-lane value
      DECREASES with the key count.

    We compare the first lane's width across all [Mania] Keys blocks. This makes
    the decision independent of the folder/display name, so renaming a Column
    Width preset folder never breaks the lane preview or the manual layout editor.
    """
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except Exception:
        return "normal"
    blocks = []
    cur = None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[Mania]"):
            cur = {"cw": None}
            blocks.append(cur)
        elif s.startswith("["):
            cur = None
        elif cur is not None:
            m = re.match(r"^\s*Keys\s*:\s*(\d+)", line)
            if m:
                continue
            m = re.match(r"^\s*ColumnWidth\s*:\s*(.+)", line)
            if m:
                try:
                    cur["cw"] = [float(x) for x in m.group(1).split(",") if x.strip() != ""]
                except ValueError:
                    cur["cw"] = None
    per_lane = [b["cw"][0] for b in blocks if b.get("cw")]
    if len(per_lane) < 2:
        return "normal"
    lo, hi = min(per_lane), max(per_lane)
    spread = (hi - lo) / hi if hi else 0.0
    # per-lane ~constant -> fixed lane width (normal); otherwise lanes narrow
    # with key count -> total-width method (sum).
    return "normal" if spread < 0.05 else "sum"


def _make_layout_apply_fn(method, col, score, combo, hit, variant=None, forced_10k_cw=None):
    """Build apply_fn for _rewrite_mania_params.

    method 'normal': ColumnWidth input = per-lane value, filled directly.
    method 'sum':    ColumnWidth input = TOTAL width, divided by each key count.
    HitPosition and LightPosition are bound to the same value (hit).

    Any of col / score / combo / hit may be None to mean "skip this parameter
    entirely" (return the current value unchanged).  This is used when the user
    leaves an input field empty in the Layout editor.

    Score/Combo/Hit/Light are y-coordinates inside a 480px playfield (osu! wiki),
    so they are clamped to 0..PLAYFIELD_H here as a safety net for any caller."""
    # Clamp non-None values; leave None as-is (skip sentinel).
    s = None if score is None else max(0, min(PLAYFIELD_H, int(score)))
    c = None if combo is None else max(0, min(PLAYFIELD_H, int(combo)))
    h = None if hit is None else max(0, min(PLAYFIELD_H, int(hit)))
    def fn(pname, keys, current):
        # Fixed Playfield (4+6K): the 10K block's ColumnWidth is hand-tuned
        # (preset = 100) and must be force-written back, so we override it here.
        # The position params (Score/Combo/Hit/Light) still flow through below and
        # follow the algorithm; ColumnSpacing/ColumnStart/ColumnLineWidth are not in
        # the rewrite list and stay untouched. forced_10k_cw is None for every other
        # variant / key count, so this branch is inert there.
        if variant == "Fixed Playfield (4+6K)" and keys == 10 and pname == "ColumnWidth":
            return forced_10k_cw if forced_10k_cw is not None else current
        # --- Skip: if the user left this field empty, preserve the current value ---
        if pname == "ColumnWidth" and col is None:
            return current
        if pname == "ScorePosition" and s is None:
            return current
        if pname == "ComboPosition" and c is None:
            return current
        if pname in ("HitPosition", "LightPosition") and h is None:
            return current
        if pname == "ColumnWidth":
            # method 'normal': ColumnWidth input is the per-lane value, filled
            # directly into every [Mania] block.
            # method 'sum' (Fixed Playfield): the TOTAL playfield width is meant
            # to stay fixed. Rules (per osu!mania semantics):
            #   - 1-3K do NOT follow the sum rule; they use the SAME per-lane
            #     width as 4K (i.e. the Fixed-Lane value). e.g. total 296 -> 4K
            #     lane 74, and 1-3K are also 74 each.
            #   - 4-9K: total / keys.
            #   - 10-18K: co-op (2-player) doubles the playfield, so the per-lane
            #     width is (2*total)/keys, which equals the 5-9K per-lane widths
            #     (10K == 5K, 12K == 6K, 14K == 7K, 16K == 8K, 18K == 9K).
            n = max(1, keys if keys else 1)
            if method == "normal":
                v = col
            elif n <= 3:
                v = round(col / 4)
            elif n >= 10:
                v = round((2 * col) / n)
            else:
                v = round(col / n)
            v = max(1, int(v))
            return ",".join(str(v) for _ in range(n))
        if pname == "ScorePosition":
            return str(s)
        if pname == "ComboPosition":
            return str(c)
        if pname in ("HitPosition", "LightPosition"):
            return str(h)
        return current
    return fn


def _norm_score_percent_keys(value, default=4):
    try:
        return max(1, min(18, int(value)))
    except (TypeError, ValueError):
        return default


def save_preset(presets_dir, name, notes, columnwidth_ini_src,
                score_percent, selection_mod, cover_src, desc="", texture_tweaks=None,
                score_percent_keys=None):
    """Create a new preset subfolder and return its metadata dict.

    * name                 — display name (may repeat; the folder id is unique).
    * notes                — {"palette","tap","ln"} (tap/ln each may be None) or None.
    * columnwidth_ini_src  — path to the root skin.ini to snapshot, or None to skip.
    * score_percent        — variant name str or None.
     * selection_mod        — variant name str or None.
     * cover_src            — path to a cover image to copy in, or None.
     * desc                 — free-text description / note (optional).
     * texture_tweaks       — whether the "Texture tweaks" category (Combo/Hit/stage light) is included.
    """
    os.makedirs(presets_dir, exist_ok=True)
    preset_id = "p_" + uuid.uuid4().hex[:12]
    pdir = os.path.join(presets_dir, preset_id)
    os.makedirs(pdir)

    cover_name = None
    if cover_src and os.path.isfile(cover_src):
        ext = os.path.splitext(cover_src)[1].lower() or ".png"
        cover_name = "cover" + ext
        try:
            shutil.copy2(cover_src, os.path.join(pdir, cover_name))
        except Exception:
            cover_name = None

    cw_ref = None
    if columnwidth_ini_src and os.path.isfile(columnwidth_ini_src):
        try:
            shutil.copy2(columnwidth_ini_src, os.path.join(pdir, PRESET_INI))
            cw_ref = {"skin_ini": PRESET_INI}
        except Exception:
            cw_ref = None

    meta = {
        "id": preset_id,
        "name": name or preset_id,
        "created": datetime.now().isoformat(timespec="seconds"),
        "cover": cover_name,
        "desc": desc or "",
        "notes": notes,
        "columnwidth": cw_ref,
        "score_percent": score_percent,
        "score_percent_keys": _norm_score_percent_keys(score_percent_keys, 4),
        "selection_mod": selection_mod,
    }
    if texture_tweaks is not None:
        meta["texture_tweaks"] = bool(texture_tweaks)
    with open(os.path.join(pdir, PRESET_META), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    meta["dir"] = pdir
    return meta


def edit_preset(presets_dir, preset_id, name, desc, notes, cw_mode, cw_ini_src,
                score_percent, selection_mod, cover_src, texture_tweaks=None,
                score_percent_keys=None):
    """Update an EXISTING preset in place, keeping its id and created date.

    * cw_mode        — "remove" (drop Column Width) | "keep" (leave stored
                       skin.ini) | "refresh" (re-copy the current root skin.ini
                       from cw_ini_src).
    * cover_src      — a newly chosen cover image, or None to KEEP the existing one.
                       (To remove a cover, pass the special marker "" — not used by
                       the dialog, which only ever keeps or replaces.)
    * notes / score_percent / selection_mod — final values to store (already
                       resolved by the caller: keep stored, None to drop, or the
                       current tab snapshot for a newly-enabled category).
    """
    pdir = _preset_dir(presets_dir, preset_id)
    if pdir is None:
        raise FileNotFoundError(f"preset not found: {preset_id}")
    mpath = os.path.join(pdir, PRESET_META)
    if not os.path.isfile(mpath):
        raise FileNotFoundError(f"preset not found: {preset_id}")
    with open(mpath, "r", encoding="utf-8") as f:
        meta = json.load(f)
    if not _is_simple_child_name(meta.get("cover")):
        meta["cover"] = None

    # --- cover ---
    if cover_src and os.path.isfile(cover_src):
        old = meta.get("cover")
        if not _is_simple_child_name(old):
            old = None
        old_path = os.path.join(pdir, old) if old else None
        same_cover = (old_path and os.path.isfile(old_path)
                      and os.path.abspath(cover_src) == os.path.abspath(old_path))
        if same_cover:
            cover_name = old
        else:
            ext = os.path.splitext(cover_src)[1].lower() or ".png"
            cover_name = "cover" + ext
            dst_cover = os.path.join(pdir, cover_name)
            try:
                shutil.copy2(cover_src, dst_cover)
                if old and old != cover_name and os.path.isfile(old_path):
                    try:
                        os.remove(old_path)
                    except Exception:
                        pass
            except Exception:
                cover_name = meta.get("cover")
    else:
        cover_name = meta.get("cover")  # unchanged

    # --- column width (three-state) ---
    if cw_mode == "remove":
        ini = os.path.join(pdir, PRESET_INI)
        if os.path.isfile(ini):
            try:
                os.remove(ini)
            except Exception:
                pass
        cw_ref = None
    elif cw_mode == "keep":
        cw_ref = meta.get("columnwidth")
    else:  # "refresh"
        if cw_ini_src and os.path.isfile(cw_ini_src):
            try:
                shutil.copy2(cw_ini_src, os.path.join(pdir, PRESET_INI))
                cw_ref = {"skin_ini": PRESET_INI}
            except Exception:
                cw_ref = meta.get("columnwidth")
        else:
            cw_ref = meta.get("columnwidth")

    meta["name"] = name or meta.get("id", preset_id)
    meta["desc"] = desc or ""
    meta["cover"] = cover_name
    meta["notes"] = notes
    meta["columnwidth"] = cw_ref
    meta["score_percent"] = score_percent
    if score_percent_keys is not None:
        meta["score_percent_keys"] = _norm_score_percent_keys(score_percent_keys, 4)
    elif score_percent:
        meta.setdefault("score_percent_keys", 4)
    meta["selection_mod"] = selection_mod
    if texture_tweaks is not None or meta.get("texture_tweaks") is not None:
        meta["texture_tweaks"] = bool(texture_tweaks)
    meta.pop("judgment_line", None)   # 已撤掉的第 5 类：旧文件里若残留则清掉
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    meta["dir"] = pdir
    return meta


def _is_simple_child_name(name):
    """True for one filename/path component (no separators, not empty/dot)."""
    return (isinstance(name, str) and name not in ("", ".", "..")
            and not any(ch in name for ch in ("/", "\\", ":"))
            and os.path.basename(name) == name)


def _preset_dir(presets_dir, preset_id):
    """Resolve one direct child folder of the preset library, or None."""
    if not _is_simple_child_name(preset_id):
        return None
    base = os.path.abspath(presets_dir)
    pdir = os.path.abspath(os.path.join(base, preset_id))
    if os.path.normcase(os.path.dirname(pdir)) != os.path.normcase(base):
        return None
    return pdir


def load_presets(presets_dir):
    """Return a list of preset metadata dicts (each with absolute 'dir' and
    'cover_path'), sorted by creation time.

    The listed folder is the preset identity. A copied/renamed folder must not
    inherit the original's id (or an arbitrary path) from preset.json.
    """
    out = []
    if not presets_dir or not os.path.isdir(presets_dir):
        return out
    for name in sorted(os.listdir(presets_dir)):
        pdir = os.path.join(presets_dir, name)
        mpath = os.path.join(pdir, PRESET_META)
        if not os.path.isfile(mpath):
            continue
        try:
            with open(mpath, "r", encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            continue
        if not isinstance(meta, dict):
            continue
        meta["id"] = name
        meta["dir"] = pdir
        cover = meta.get("cover")
        if not _is_simple_child_name(cover):
            cover = None
            meta["cover"] = None
        meta["cover_path"] = (os.path.join(pdir, cover)
                              if cover and os.path.isfile(os.path.join(pdir, cover))
                              else None)
        out.append(meta)
    out.sort(key=lambda m: m.get("created", ""))
    return out


def delete_preset(presets_dir, preset_id):
    """Remove a preset subfolder. Returns True on success."""
    pdir = _preset_dir(presets_dir, preset_id)
    if pdir and os.path.isdir(pdir):
        shutil.rmtree(pdir)
        return True
    return False


def _preset_notes_text(notes):
    """Format Notes selection for the preset dialog / details pane."""
    if not notes:
        return None
    sep = "，" if get_lang() == "zh" else ", "
    parts = []
    if notes.get("tap"):
        parts.append("Tap=%s" % notes["tap"])
    if notes.get("ln"):
        parts.append("LN=%s" % notes["ln"])
    return "[%s] %s" % (notes.get("palette", "") or "—", sep.join(parts) if parts else "—")


def _preset_score_label(value):
    keys = {"default": "Default (top-right)",
            "middle": "Middle (wide transparent bar)"}
    return t(keys.get(value, value))


def _preset_selection_label(value):
    return t(value) if value else value


def preset_summary(meta):
    """Human-readable one-line-per-category summary for the details pane."""
    lines = []
    n = meta.get("notes")
    if n:
        lines.append("%s: %s" % (t("Note schemes"), _preset_notes_text(n)))
    else:
        lines.append("%s: %s" % (t("Note schemes"), t("— (skip)")))
    lines.append("%s: %s" % (t(".ini editor"), t("full snapshot")
                             if meta.get("columnwidth") else t("— (skip)")))
    lines.append("%s: %s" % (t("Score Percent"), _preset_score_label(meta["score_percent"])
                             if meta.get("score_percent") else t("— (skip)")))
    lines.append("%s: %s" % (t("Selection Mod"), _preset_selection_label(meta["selection_mod"])
                             if meta.get("selection_mod") else t("— (skip)")))
    tt = meta.get("texture_tweaks")
    if tt is not None:
        if tt:
            tdata = {}
            tp = os.path.join(meta.get("dir", ""), "tweaks", "tweaks.json")
            if os.path.isfile(tp):
                try:
                    with open(tp, "r", encoding="utf-8") as f:
                        tdata = json.load(f)
                except Exception:
                    tdata = {}
            lines.append("%s: %s" % (t("Texture tweaks"), _preset_texture_summary(tdata)))
        else:
            lines.append("%s: %s" % (t("Texture tweaks"), t("— (skip)")))
    elif meta.get("dir"):
        tp = os.path.join(meta["dir"], "tweaks", "tweaks.json")
        if os.path.isfile(tp):
            try:
                with open(tp, "r", encoding="utf-8") as f:
                    legacy_tex = _preset_tweak_subset(json.load(f), False, True)
                if legacy_tex:
                    lines.append("%s: %s" % (t("Texture tweaks"), _preset_texture_summary(legacy_tex)))
            except Exception:
                pass
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# State (sticky-head conflict detection)
# --------------------------------------------------------------------------- #
class State:
    def __init__(self, path):
        self.path = path
        self.reload()

    def reload(self):
        """(Re)load state.json from disk, keeping defaults for missing keys."""
        self.data = {"last_tap": None, "last_ln": None, "tap_since_ln": False}
        if os.path.isfile(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.data.update(json.load(f))
            except Exception:
                pass

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    @property
    def last_tap(self):
        return self.data.get("last_tap")

    @property
    def last_ln(self):
        return self.data.get("last_ln")

    @property
    def tap_since_ln(self):
        return bool(self.data.get("tap_since_ln"))

    def set_tap(self, label):
        self.data["last_tap"] = label
        self.data["tap_since_ln"] = True

    def set_ln(self, label):
        self.data["last_ln"] = label
        self.data["tap_since_ln"] = False


class Settings:
    """Persisted app settings (stored as settings.json next to the script).

    Two folders are remembered so the program opens straight into editing:
      * skin_root   — OUTPUT skin root; edited files (skin.ini, scheme PNGs…)
                      are written here so the skin takes effect.
      * source_root — SOURCE/asset folder; the four material categories
                      (Notes/, columnwidth/, score-percent/, selection-mod/) are
                      read from here. Defaults to the skin root (or its "Assets"
                      subfolder) when not set.

    The three folder keys (PATH_KEYS) are stored RELATIVE to the program
    folder whenever possible, so settings.json keeps working after the skin
    folder is copied to another machine with osu! installed elsewhere. get()
    always returns an absolute path; set() stores the relative form.
    """

    PATH_KEYS = ("skin_root", "source_root", "presets_dir")
    # 独立发布后，皮肤路径与程序位置无关：这两个存**绝对路径**（程序搬家不失效）；
    # presets_dir 存相对程序目录（内置预设随程序走）。
    ABSOLUTE_KEYS = ("skin_root", "source_root")

    def __init__(self, path, base_dir=None):
        self.path = path
        self.base_dir = base_dir or os.path.dirname(os.path.abspath(path))
        self.data = {}
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    self.data.update(json.load(f))
            except Exception:
                pass
        self._migrate_paths()

    def _migrate_paths(self):
        """把旧格式迁移到新规则：皮肤路径转绝对，presets 转程序相对。"""
        changed = False
        for key in self.PATH_KEYS:
            v = self.data.get(key)
            if not (isinstance(v, str) and v):
                continue
            if key in self.ABSOLUTE_KEYS:
                if not os.path.isabs(v):
                    self.data[key] = _abspath_from_base(v, self.base_dir)
                    changed = True
            elif os.path.isabs(v):
                self.data[key] = _relpath_to_base(v, self.base_dir)
                changed = True
        if changed:
            self.save()

    def get(self, key, default=None):
        v = self.data.get(key, default)
        if key in self.PATH_KEYS and isinstance(v, str) and v:
            if key in self.ABSOLUTE_KEYS and os.path.isabs(v):
                return v
            v = _abspath_from_base(v, self.base_dir)
        return v

    def set(self, key, value):
        if key in self.PATH_KEYS and isinstance(value, str) and value:
            if key in self.ABSOLUTE_KEYS:
                value = os.path.abspath(value)
            else:
                value = _relpath_to_base(value, self.base_dir)
        self.data[key] = value
        self.save()

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception:
            # settings are non-critical; never let a write failure crash the app
            pass


# --------------------------------------------------------------------------- #
# Preview rendering (PIL)
# --------------------------------------------------------------------------- #
def _scaled_to_w(im, target_w):
    """Scale a PIL Image to target width, preserving aspect ratio."""
    if im.width <= 0:
        return None
    h = max(1, int(round(im.height * target_w / im.width)))
    return im.resize((target_w, h), Image.LANCZOS)


def _render_sprite_row(scheme, items, target_w=48, crop=0, pad=10, bg=(24, 26, 32)):
    """Render a row of up to 3 sprite previews (tap / head / body), auto-detecting
    which files exist in the scheme folder. `crop` > 0 slices that many top pixels
    first (used for the ~40000px-tall LN bodies).
    """
    imgs = []
    for label, fname in items:
        p = os.path.join(scheme.path, fname)
        if not os.path.isfile(p) and crop:        # animated-frame fallback (LN bodies)
            base, ext = os.path.splitext(fname)
            frames = sorted(glob.glob(os.path.join(scheme.path, f"{base}-*{ext}")))
            p = frames[0] if frames else None
        im = None
        if p and os.path.isfile(p):
            try:
                full = Image.open(p).convert("RGBA")
                if crop:
                    sh = min(crop, full.height)
                    full = full.crop((0, 0, full.width, sh))
                im = _scaled_to_w(full, target_w)
            except Exception:
                im = None
        imgs.append((label, im))
    if not any(im for _, im in imgs):
        return None
    cols = 3
    cell_w = target_w + 28
    row_max_h = max((im.height for _, im in imgs if im), default=0)
    label_h = 14
    W = pad * 2 + cols * cell_w
    H = pad * 2 + label_h + 4 + row_max_h
    canvas = Image.new("RGBA", (W, H), bg)
    d = ImageDraw.Draw(canvas)
    for idx, (label, im) in enumerate(imgs):
        cx0 = pad + (idx % cols) * cell_w
        d.text((cx0, pad), label, fill=(200, 205, 215))
        if im:
            x = cx0 + (target_w - im.width) // 2
            y = pad + label_h + 4
            canvas.alpha_composite(im, (x, y))
    return canvas


TAP_ITEMS  = [("1", "mania-note1.png"), ("2", "mania-note2.png"), ("S", "mania-noteS.png")]
HEAD_ITEMS = [("1H", "mania-note1H.png"), ("2H", "mania-note2H.png"), ("SH", "mania-noteSH.png")]
BODY_ITEMS = [("1L", "mania-note1L.png"), ("2L", "mania-note2L.png"), ("SL", "mania-noteSL.png")]


def render_tap_preview(scheme, target_w=48, pad=10, bg=(24, 26, 32)):
    """Show note1/2/S tap-note BODIES (no heads), scaled to a common width."""
    return _render_sprite_row(scheme, TAP_ITEMS, target_w=target_w, pad=pad, bg=bg)


def render_ln_head_preview(scheme, target_w=48, pad=10, bg=(24, 26, 32)):
    """Show LN head sprites (1H/2H/SH) scaled to a common width."""
    return _render_sprite_row(scheme, HEAD_ITEMS, target_w=target_w, pad=pad, bg=bg)


def render_ln_body_preview(scheme, target_w=48, body_sample_h=130, pad=10, bg=(24, 26, 32)):
    """Show LN body top-slice samples (1L/2L/SL). Real bodies are ~40000px tall,
    so we slice a short piece from the top and scale it to a common width."""
    return _render_sprite_row(scheme, BODY_ITEMS, target_w=target_w, crop=body_sample_h, pad=pad, bg=bg)


def render_columnwidth_schematic(method, bg=(24, 26, 32), fg=(90, 160, 230)):
    """Draw a 4-key and a 9-key lane layout for the chosen width logic.

    * method 'sum'    — total playfield width fixed; lanes narrow with key count.
    * method 'normal' — each lane keeps a fixed width; total grows with key count.
    """
    W, H = 360, 150
    canvas = Image.new("RGBA", (W, H), bg)
    d = ImageDraw.Draw(canvas)
    total = 320
    x0 = 20
    rows = [("4-key", 4), ("9-key", 9)]
    y = 18
    for label, keys in rows:
        d.text((x0, y - 12), label, fill=(200, 205, 215))
        if method == "sum":
            lane_w = total / keys          # general width: same total, lanes narrow with key count
        else:
            lane_w = total / 9.0           # column width: one fixed lane width for every key count
        for i in range(keys):
            rx = x0 + i * lane_w
            d.rectangle([rx + 1, y, rx + lane_w - 1, y + 26], fill=fg, outline=(40, 80, 140))
        y += 44
    return canvas


def render_image_thumb(path, max_w=320, max_h=180):
    """Return a PIL Image resized to fit within *max_w* × *max_h*, centered
    on a dark background (#181a20) so the result is always exactly
    *max_w* × *max_h* — regardless of the source aspect ratio."""
    try:
        src = Image.open(path).convert("RGBA")
    except Exception:
        return None
    # Scale down if larger than bounds (keep aspect ratio; never enlarge)
    scale = min(max_w / src.width, max_h / src.height, 1.0)
    w, h = int(src.width * scale), int(src.height * scale)
    if scale < 1.0:
        src = src.resize((w, h), Image.LANCZOS)
    # Paste onto a fixed-size dark canvas, centered
    canvas = Image.new("RGB", (max_w, max_h), "#181a20")
    offset_x = (max_w - w) // 2
    offset_y = (max_h - h) // 2
    canvas.paste(src, (offset_x, offset_y), src)
    return canvas


# --------------------------------------------------------------------------- #
# Sticky-head conflict dialogs
# --------------------------------------------------------------------------- #
def ask_tap_over_sticky(parent, ln_label):
    """Case 1 — return 'tap_only' | 'tap_ln_head' | 'cancel'.

    The user is applying a tap-type scheme while a sticky ln- head is still
    active. The tap would overwrite that head; offer to keep the sticky head."""
    dlg = tk.Toplevel(parent)
    dlg.title(t("Head override notice"))
    dlg.transient(parent)
    dlg.grab_set()
    dlg.resizable(False, False)
    result = {"v": "cancel"}

    msg = (f"Applying a tap-note style now will overwrite the long-note HEAD images "
           f"currently provided by:\n\n  '{ln_label}'\n\n"
           f"Long-note heads have priority over tap-note heads, so the recommended "
           f"order is: apply the tap note FIRST, THEN the long note.\n\n"
           f"How do you want to proceed?")
    tk.Label(dlg, text=msg, wraplength=420, justify="left", padx=14, pady=12).pack()

    def choose(v):
        result["v"] = v
        dlg.destroy()

    frame = tk.Frame(dlg)
    frame.pack(pady=(0, 12))
    tk.Button(frame, text=t("Apply tap only"), width=16,
              command=lambda: choose("tap_only")).pack(side="left", padx=6)
    tk.Button(frame, text=t("Tap + LN head"), width=16,
              command=lambda: choose("tap_ln_head")).pack(side="left", padx=6)
    tk.Button(frame, text=t("Cancel"), width=12,
              command=lambda: choose("cancel")).pack(side="left", padx=6)
    dlg.wait_window()
    return result["v"]


def ask_ln_switch(parent, ln_label):
    """Case 2 — return 'ln_only' | 'cancel'.

    A sticky ln- head is still active (no tap-type applied since) and the user
    switches to a NON-sticky ln- (no own head files). The sticky head lingers
    while the body changes, which may look mismatched; suggest setting a tap
    head first."""
    dlg = tk.Toplevel(parent)
    dlg.title(t("LN head still pending"))
    dlg.transient(parent)
    dlg.grab_set()
    dlg.resizable(False, False)
    result = {"v": "cancel"}

    msg = (f"The long-note HEAD is still provided by:\n\n  '{ln_label}'\n\n"
           f"(a sticky long-note style that ships its own head images, and you have "
           f"not applied a tap-note style since.)\n\n"
           f"The long-note style you are about to apply does NOT include its own head "
           f"files, so its body will change but the head will remain the old "
           f"'{ln_label}' head — they may not match.\n\n"
           f"Recommended: first go to Notes and apply a tap-note style to set a proper "
           f"head, THEN come back and switch the long-note style.\n\n"
           f"How do you want to proceed?")
    tk.Label(dlg, text=msg, wraplength=440, justify="left", padx=14, pady=12).pack()

    def choose(v):
        result["v"] = v
        dlg.destroy()

    frame = tk.Frame(dlg)
    frame.pack(pady=(0, 12))
    tk.Button(frame, text=t("Apply LN only"), width=16,
              command=lambda: choose("ln_only")).pack(side="left", padx=6)
    tk.Button(frame, text=t("Cancel"), width=12,
              command=lambda: choose("cancel")).pack(side="left", padx=6)
    dlg.wait_window()
    return result["v"]


# --------------------------------------------------------------------------- #
# Main GUI
# --------------------------------------------------------------------------- #
def _label_pair(label):
    """(english, chinese) tuple or plain string → bilingual pair for the snapshot log."""
    if isinstance(label, (tuple, list)) and len(label) == 2:
        return str(label[0]), str(label[1])
    s = str(label or "")
    return s, s


class OperationLogTab(ttk.Frame):
    """最右侧常驻的「操作日志」标签页（调试日志风格）。

    显示上一次操作前的整状态快照与它的还原清单（覆盖/删除/新增/state 变化），
    并提供「恢复这次备份」按钮。没有快照时显示引导说明并禁用按钮。
    内容由 App 在快照提交 / 恢复 / 切换标签页 / 切换语言重建时刷新。
    """

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._restore_key = None
        self._history_entries = []

        hist = tk.Frame(self)
        hist.pack(fill="x", padx=4, pady=(6, 2))
        tk.Label(hist, text=t("Snapshot history (newest first)"), anchor="w",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        hrow = tk.Frame(hist)
        hrow.pack(fill="x", pady=(2, 0))
        self.history_list = tk.Listbox(hrow, height=5, exportselection=False,
                                       font=("Consolas", 9), activestyle="dotbox")
        hsb = ttk.Scrollbar(hrow, orient="vertical", command=self.history_list.yview)
        hsb.pack(side="right", fill="y")
        self.history_list.pack(side="left", fill="x", expand=True)
        self._history_scroll = AutoHideScrollbar(hsb)
        self.history_list.configure(yscrollcommand=self._history_scroll.set)
        self.history_list.bind("<<ListboxSelect>>", lambda _e: self._update_history_button())
        self.history_list.bind("<Double-Button-1>", lambda _e: self.on_restore_history())
        hbtns = tk.Frame(hrow)
        hbtns.pack(side="right", fill="y", padx=(6, 0))
        self.history_restore_btn = tk.Button(
            hbtns, text=t("Restore selected snapshot"), command=self.on_restore_history,
            bg="#1565c0", fg="white", state="disabled")
        self.history_restore_btn.pack(fill="x", pady=(0, 3))
        self.history_hint = tk.Label(hist, text="", anchor="w", fg="#666", font=("Segoe UI", 8))
        self.history_hint.pack(anchor="w", pady=(2, 0))

        console = tk.Frame(self, bg="#15171c")
        console.pack(fill="both", expand=True, padx=2, pady=(2, 0))
        self.text = tk.Text(console, bg="#15171c", fg="#d6dae0", insertbackground="#d6dae0",
                            relief="flat", bd=0, wrap="word", font=("Consolas", 10),
                            padx=10, pady=8, spacing1=1, spacing3=1, state="disabled")
        sb = tk.Scrollbar(console, command=self.text.yview)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self._text_scroll = AutoHideScrollbar(sb)
        self.text.configure(yscrollcommand=self._text_scroll.set)
        tags = {
            "title": {"foreground": "#7fd7ff", "font": ("Consolas", 11, "bold")},
            "section": {"foreground": "#ffd166"},
            "overwrite": {"foreground": "#f0c674"},
            "delete": {"foreground": "#ff7b72"},
            "create": {"foreground": "#7ee787"},
            "state": {"foreground": "#d2a8ff"},
            "dim": {"foreground": "#8b949e"},
            "ok": {"foreground": "#7ee787"},
            "warn": {"foreground": "#ffa657"},
            "sep": {"foreground": "#3d444d"},
            "meta": {"foreground": "#d6dae0"},
        }
        for name, cfg in tags.items():
            self.text.tag_configure(name, **cfg)

        bar = tk.Frame(self)
        # Pack the action bar before the scrollable text/history so shrinking never drops it.
        bar.pack(side="bottom", fill="x", padx=4, pady=(6, 4), before=hist)
        self.hint = tk.Label(bar, text="", anchor="w", justify="left", fg="#666",
                             font=("Segoe UI", 8))
        self.hint.pack(side="left", fill="x", expand=True)
        self.restore_btn = tk.Button(
            bar, text=t("Restore this backup"), command=self.on_restore,
            bg="#2e7d32", fg="white", font=("Segoe UI", 10, "bold"), padx=12, pady=4,
            state="disabled")
        self.restore_btn.pack(side="right")
        self.export_diag_btn = tk.Button(bar, text=t("Export diagnostics…"), command=self.export_diagnostics)
        self.export_diag_btn.pack(side="right", padx=(0, 6))
        self.check_btn = tk.Button(bar, text=t("Run skin check"), command=self.run_skin_check)
        self.check_btn.pack(side="right", padx=(0, 6))
        self._health = None
        self._health_error = None
        self.refresh()

    @staticmethod
    def _key(manifest):
        if not manifest:
            return None
        return (manifest.get("root"), manifest.get("time"), manifest.get("tag"),
                manifest.get("label"), len(manifest.get("files") or {}))

    def _diagnostic_lines(self):
        errs = getattr(self.app, "_runtime_errors", [])
        if not errs:
            return []
        out = [("section", t("Runtime diagnostics (recent non-fatal errors)")),
               ("dim", t("Refreshing may be incomplete; your applied files are unchanged."))]
        out += [("warn", "[%s] %s: %s" % (e["time"], e["context"], e["error"])) for e in errs]
        return out

    def _collect_health(self):
        from data import diagnostics
        return diagnostics.check_skin(self.app.output_root, getattr(self.app, "snapshots", None), _program_dir())

    def _health_lines(self):
        if self._health_error:
            return [("section", t("Skin check")), ("delete", t("Skin check could not run: %s") % self._health_error)]
        h = self._health
        if not h:
            return []
        s = h.get("summary") or {}
        if h.get("status") == "ok":
            out = [("section", t("Skin check")),
                   ("ok", t("Skin check passed: %d checks, no errors or warnings.") % s.get("checks", 0))]
        else:
            out = [("section", t("Skin check")),
                   ("delete" if s.get("errors") else "warn",
                    t("Skin check: %d error(s), %d warning(s) (%d check categories).") %
                    (s.get("errors", 0), s.get("warnings", 0), s.get("checks", 0)))]
            zh = get_lang() == "zh"
            for f in h.get("findings") or []:
                line = "  [%s] %s" % (t("Error") if f.get("severity") == "error" else t("Warning"),
                                      f.get("message_zh" if zh else "message_en") or f.get("code"))
                evidence = f.get("evidence") or []
                if evidence:
                    line += "  ·  " + ", ".join(str(x) for x in evidence[:6])
                    if len(evidence) > 6:
                        line += " …"
                out.append(("delete" if f.get("severity") == "error" else "warn", line))
            out.append(("dim", t("The skin check is read-only. Export diagnostics for a redacted JSON report to share with an AI or for troubleshooting.")))
        return out

    def run_skin_check(self):
        self.refresh()
        return self._health

    def export_diagnostics(self):
        from data import diagnostics
        try:
            health = self._collect_health()
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            path = filedialog.asksaveasfilename(
                title=t("Save diagnostics report"), defaultextension=".json",
                initialdir=desktop if os.path.isdir(desktop) else os.path.expanduser("~"),
                initialfile="7912-skin-diagnostics-%s.json" % stamp,
                filetypes=[("JSON", "*.json")])
            if not path:
                return None
            result = diagnostics.write_report(self.app, path, health=health, sc=sys.modules[__name__])
        except Exception as e:
            messagebox.showerror(t("Skin diagnostics export failed"), str(e))
            return None
        self.refresh()
        self.app.set_status(t("Diagnostics exported: %s") % os.path.basename(result["path"]))
        messagebox.showinfo(t("Diagnostics report"),
                            t("Diagnostics exported:\n%s\n%.1f KB\n\nKnown personal paths are redacted. Review the JSON before sharing.") %
                            (result["path"], result["bytes"] / 1024.0))
        return result

    def _set_lines(self, lines):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for kind, s in lines:
            self.text.insert("end", s + "\n", kind)
        self.text.configure(state="disabled")
        self.text.yview_moveto(0.0)

    def _refresh_history_list(self):
        entries = self.app.snapshots.history_entries()
        self._history_entries = entries
        self.history_list.delete(0, "end")
        for ent in entries:
            m = ent["manifest"]
            labels = m.get("labels") or {}
            label = labels.get(get_lang()) or m.get("label") or m.get("tag") or "?"
            self.history_list.insert("end", "#%s  %s  %s" % (ent["id"], m.get("time", ""), label))
        if entries:
            self.history_list.selection_set(0)
            self.history_list.see(0)
            self.history_hint.configure(text=t("Pick any step to restore it. Restoring is itself saved as a new step; Undo/Redo can also be done from this list."))
        else:
            self.history_hint.configure(text=t("History appears after the first change."))
        self._update_history_button()

    def _update_history_button(self):
        sel = self.history_list.curselection()
        enabled = bool(sel and 0 <= sel[0] < len(self._history_entries))
        if enabled:
            ent = self._history_entries[sel[0]]
            m = ent["manifest"]
            d = os.path.join(self.app.snapshots.history_dir, ent["id"])
            enabled = (same_root(m.get("root", ""), self.app.output_root)
                       and not self.app.snapshots.missing_copies(m, d)
                       and not self.app.snapshots.corrupt_copies(m, d)
                       and bool(m.get("root")))
        self.history_restore_btn.configure(state="normal" if enabled else "disabled")

    def on_restore_history(self):
        sel = self.history_list.curselection()
        if not sel or sel[0] >= len(self._history_entries):
            return None
        res = self.app.restore_history(self._history_entries[sel[0]]["id"])
        self.refresh()
        return res

    def refresh(self):
        """从 backup/latest 重新读取并重绘（快照变了就跟着变）。"""
        manifest = self.app.snapshots.load()
        self._restore_key = self._key(manifest)
        self._refresh_history_list()
        try:
            self._health = self._collect_health()
            self._health_error = None
        except Exception as e:
            self._health = None
            self._health_error = str(e)
        if not manifest:
            self._set_lines(format_empty_log(t, lang=get_lang()) + self._diagnostic_lines() + self._health_lines())
            self.hint.configure(text=t("Snapshots are recorded automatically before every operation that can change the skin."))
            self.restore_btn.configure(state="disabled")
            return
        root_ok = same_root(manifest.get("root", ""), self.app.output_root)
        missing = self.app.snapshots.missing_copies(manifest)
        if root_ok:
            diff = self.app.snapshots.diff(self.app.output_root)
        else:
            diff = {"overwritten": [], "deleted": [], "created": [], "unchanged": 0,
                    "state": {"changed": False, "changes": [], "available": False}, "empty": True}
        self._set_lines(format_log(manifest, diff, t, backup_dir=self.app.snapshots.latest_dir,
                                   root_ok=root_ok, current_root=self.app.output_root,
                                   lang=get_lang(), missing=missing) + self._diagnostic_lines() + self._health_lines())
        self.hint.configure(text=t("Snapshot of the state before the last operation. Restore = undo it (and is itself recorded as the next operation)."))
        can_restore = root_ok and not missing and not diff.get("empty", False)
        self.restore_btn.configure(state=("normal" if can_restore else "disabled"))

    def on_restore(self):
        """「恢复这次备份」：内容若在别处被改过（理论上已自动刷新）先重绘，避免恢复错对象。"""
        cur = self.app.snapshots.load()
        if self._key(cur) != self._restore_key:
            self.refresh()
            messagebox.showwarning(
                t("Last operation / backup log"),
                t("The backup changed while this log was open — reopening the current log."))
            return None
        res = self.app.restore_last()
        self.refresh()
        return res


class App(tk.Tk):
    def __init__(self, model, output_root, state, backup_base, settings, presets_dir):
        super().__init__()
        self.model = model
        self.output_root = output_root      # where edited files are WRITTEN (skin root)
        self.source_root = model.root       # where material categories are READ from
        self.state = state
        self.backup_base = backup_base
        # 统一快照：backup/latest = 上一次操作前的可写皮肤状态（详见 data/backup.py）
        self.snapshots = SnapshotStore(backup_base, state_path=getattr(state, "path", None))
        stale = self.snapshots.load()
        if stale and not same_root(stale.get("root", ""), output_root):
            self.snapshots.clear()
        self.settings = settings
        self.presets_dir = presets_dir      # preset library folder (user-changeable)
        self._runtime_errors = []
        try:
            sanitize_legacy_column_colours(os.path.join(output_root, "skin.ini"))
        except OSError:
            pass
        self.title(t("7912 Skin Customizer — 1.5.0b4"))
        # 1280x860 + 顶到屏幕上沿：在 2560x1440@150%（工作区 1707x912）下 Notes 页的
        # 预览 / 染色区 / 判定线按钮行都能完整显示，不会被任务栏挡住底部的状态栏。
        self.geometry("1280x860+%d+0" % max(0, (self.winfo_screenwidth() - 1280) // 2))
        # 1024x680 keeps every tab's primary controls reachable; Tweaks scrolls by design.
        self.minsize(1024, 680)
        self._build()

    def _build(self):
        """(Re)build the notebook + global bar. Safe to call again after the
        skin folder changes, to rebuild every tab against the new model."""
        self.title(t("7912 Skin Customizer — 1.5.0b4"))
        old_sounds = getattr(self, "_hitsound_editor", None)
        if old_sounds is not None:
            try:
                old_sounds.close()
            except Exception:
                self._hitsound_editor = None
        for w in (getattr(self, "_workspace", None), getattr(self, "_preview_pane", None),
                  getattr(self, "notebook", None),
                  getattr(self, "_status_bar", None),
                  getattr(self, "_global_bar", None)):
            if w:
                try:
                    w.destroy()
                except tk.TclError:
                    pass
        # 旧页签已经销毁：清掉旧 widget 引用，避免新 NotesTab 构造时把
        # app.tab_notes.designer 误认成旧的语言重建前的控件（写旧 Combobox 会 TclError → 白屏）。
        self._shared_preview = None
        for attr in ("tab_notes", "tab_design", "tab_tweaks", "tab_sp", "tab_sm",
                     "tab_preset", "tab_skin", "tab_log"):
            if hasattr(self, attr):
                setattr(self, attr, None)

        if not hasattr(self, "aspect_var"):
            # 预览键数与画面比例是全局设置，由主窗口右侧常驻预览栏统一承载。
            self.aspect_var = tk.StringVar(value="16:9")
        if not hasattr(self, "preview_keys_var"):
            self.preview_keys_var = tk.StringVar(value="4")
        self._shared_preview_mode = "actual"

        style = ttk.Style(self)
        style.configure("TNotebook.Tab", padding=(10, 4))

        # 先占住底部栏（状态栏 + 全局按钮），再把工作区填满剩余空间：
        # 同级水平分栏里，左为一级标签页，右为跨页常驻预览。
        self.status = tk.StringVar(value=t("Ready."))
        self._status_bar = tk.Label(self, textvariable=self.status, anchor="w",
                                    relief="sunken")
        self._status_bar.pack(side="bottom", fill="x")
        self._build_global_bar()
        self._workspace = ttk.Panedwindow(self, orient="horizontal")
        self._workspace.pack(fill="both", expand=True, padx=8, pady=8)
        self.notebook = ttk.Notebook(self._workspace)
        self._preview_pane = PreviewPane(self._workspace, self)
        self.preview_canvas = self._preview_pane.canvas
        self._workspace.add(self.notebook, weight=3)
        self._workspace.add(self._preview_pane, weight=1)
        self._preview_sash_ready = False
        self.after(60, self._place_preview_sash)

        if _HAS_SKIN_EDITOR:
            # 「音符」一级页内含「音符」+「Note 设计」两个子标签，编辑器与 Notes 放在一起
            self.tab_notes = _ns_ui.NotesWorkspace(self.notebook, self.model, self)
            self.tab_design = self.tab_notes          # 代理到子标签 NoteDesignerTab
            try:
                self.tab_notes.designer.refresh_edit_palette_choices()
            except Exception:
                pass
            self.tab_tweaks = TweaksTab(self.notebook, self.model, self,
                                        note_parent=self.tab_notes.designer.note_host)
            self.tab_notes.tweaks = self.tab_tweaks
            self.tab_notes.designer.attach(self.tab_tweaks)
            self.tab_tweaks._designer = self.tab_notes.designer
        else:
            self.tab_notes = NotesTab(self.notebook, self.model, self)
            self.tab_design = None
            self.tab_tweaks = TweaksTab(self.notebook, self.model, self)
        # 「百分比」「选择模组」不再是一级标签，直接嵌入「贴图调整」滚动页顶部
        self.tab_sp = self.tab_tweaks.add_top_panel(ScorePercentTab, t("Score Percent"))
        self.tab_sm = self.tab_tweaks.add_top_panel(SelectionModTab, t("Selection Mod"))
        # Preset tab is built LAST (it reads the other tabs when snapshotting)
        # but is ADDED FIRST so it shows up as tab #1.
        self.tab_preset = PresetTab(self.notebook, self.model, self)

        self.notebook.add(self.tab_preset, text=t("Preset"))
        self.notebook.add(self.tab_notes, text=t("Note schemes"))
        if _HAS_SKIN_EDITOR:
            self.tab_skin = SkinEditorTab(self.notebook, self.model, self)
            self.notebook.add(self.tab_skin, text=t(".ini editor"))
        self.notebook.add(self.tab_tweaks, text=t("Tweaks"))
        # 调试日志风格的「操作日志」常驻在最右侧标签页（Tweaks 之后）
        self.tab_log = OperationLogTab(self.notebook, self)
        self.notebook.add(self.tab_log, text=t("Operation log"))
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

    def _record_runtime_error(self, context, error, traceback_text=""):
        errors = getattr(self, "_runtime_errors", None)
        if errors is None:
            errors = self._runtime_errors = []
        if len(errors) >= 20:
            errors.pop(0)
        errors.append({"time": datetime.now().strftime("%H:%M:%S"), "context": context,
                       "error": ("%s: %s" % (type(error).__name__, error))[:400],
                       "exc_type": type(error).__name__, "traceback": traceback_text[-12000:]})

    def note_ui_error(self, context, error):
        """Record a caught UI-refresh failure so Operation log can explain stale panels."""
        import traceback
        self._record_runtime_error(context, error, "".join(traceback.format_exception(type(error), error, error.__traceback__)))
        self.set_status(t("Some refresh steps failed — see Operation log for details."))

    def report_callback_exception(self, exc, val, tb):
        """Keep uncaught Tk callback tracebacks for the diagnostics export, then report normally."""
        import traceback
        self._record_runtime_error("Tk callback", val, "".join(traceback.format_exception(exc, val, tb)))
        try:
            self.set_status(t("Some refresh steps failed — see Operation log for details."))
        except Exception:
            pass
        super().report_callback_exception(exc, val, tb)

    def _place_preview_sash(self):
        if getattr(self, "_preview_sash_ready", True):
            return
        try:
            ws = self._workspace
            width = ws.winfo_width()
            if width < 500:
                self.after(80, self._place_preview_sash)
                return
            right = max(250, min(390, int(width * 0.25)))
            ws.sashpos(0, max(280, width - right))
            self._preview_sash_ready = True
        except (AttributeError, tk.TclError):
            pass

    def preview_keys(self):
        try:
            k = int(self.preview_keys_var.get())
        except (AttributeError, tk.TclError, ValueError):
            k = 4
        return max(1, min(18, k))

    def _active_main_tab(self):
        try:
            return str(self.notebook.select())
        except (AttributeError, tk.TclError):
            return ""

    def _get_shared_preview(self):
        """The one Pillow renderer shared by every page; never tied to a tab's lifetime."""
        root = os.path.abspath(self.output_root)
        preview = getattr(self, "_shared_preview", None)
        if preview is None or getattr(preview, "_shared_root", None) != root:
            preview = SkinPreview(self.preview_canvas, None, root, keys=self.preview_keys(),
                                  show_default=False)
            preview._shared_root = root
            self._shared_preview = preview
        return preview

    def _on_preview_setting_changed(self):
        """One Keys/Aspect pair in the dock re-renders whichever draft currently owns it."""
        try:
            mode = self._shared_preview_mode
            ws = getattr(self, "tab_notes", None)
            if mode == "notes" and ws is not None:
                ws._schedule_sub_refresh()
            elif mode == "preset":
                tp = getattr(self, "tab_preset", None)
                if tp is not None:
                    tp.schedule_preview()
            elif mode == "tweaks":
                tw = getattr(self, "tab_tweaks", None)
                if tw is not None:
                    tw.schedule_preview()
            else:
                tab_skin = getattr(self, "tab_skin", None)
                if tab_skin is not None:
                    if self._active_main_tab() == str(tab_skin):
                        tab_skin.render()
                    else:
                        tab_skin.render_actual()
        except (AttributeError, tk.TclError):
            pass

    def _on_shared_preview_resized(self):
        if self._shared_preview_mode == "notes":
            ws = getattr(self, "tab_notes", None)
            if ws is not None and hasattr(ws, "_schedule_sub_refresh"):
                ws._schedule_sub_refresh()
        elif self._shared_preview_mode == "preset":
            tp = getattr(self, "tab_preset", None)
            if tp is not None:
                tp.schedule_preview()
        elif self._shared_preview_mode == "tweaks":
            tw = getattr(self, "tab_tweaks", None)
            if tw is not None:
                tw.schedule_preview()

    def _refresh_active_preview(self):
        try:
            active = self._active_main_tab()
            if active == str(self.tab_notes):
                self._shared_preview_mode = "notes"
                self.tab_notes.on_shown()
                return
            tab_skin = getattr(self, "tab_skin", None)
            if active == str(tab_skin) and tab_skin is not None:
                self._shared_preview_mode = "ini"
                tab_skin.render()
                return
            if active == str(getattr(self, "tab_preset", None)):
                self._shared_preview_mode = "preset"
                self.tab_preset.refresh_preview()
                return
            if active == str(getattr(self, "tab_tweaks", None)):
                self._shared_preview_mode = "tweaks"
                self.tab_tweaks.refresh_preview()
                return
            self._shared_preview_mode = "actual"
            if tab_skin is not None and hasattr(tab_skin, "render_actual"):
                tab_skin.render_actual()
        except (AttributeError, tk.TclError):
            pass

    def _on_tab_changed(self, _event=None):
        """切页刷新日志并切换右侧常驻预览的当前显示来源。"""
        try:
            if str(self.notebook.select()) == str(self.tab_log):
                self.tab_log.refresh()
        except Exception as e:
            self.note_ui_error("Operation log refresh", e)
        try:
            tab_tweaks = getattr(self, "tab_tweaks", None)
            tab_sp = getattr(self, "tab_sp", None)
            if tab_tweaks is not None and tab_sp is not None and str(self.notebook.select()) == str(tab_tweaks):
                tab_sp.refresh_preview()
        except Exception as e:
            self.note_ui_error("Score Percent preview", e)
        try:
            tab_notes = getattr(self, "tab_notes", None)
            if tab_notes is not None and str(self.notebook.select()) == str(tab_notes):
                if hasattr(tab_notes, "on_shown"):
                    tab_notes.on_shown()
                else:
                    tab_notes.after(60, tab_notes.refresh_preview)
        except Exception as e:
            self.note_ui_error("Note preview", e)
        self._refresh_active_preview()

    def _refresh_log_tab(self):
        tab = getattr(self, "tab_log", None)
        if tab is not None:
            try:
                tab.refresh()
            except Exception as e:
                # Do not recurse into the failing log; keep the diagnostic in memory.
                if self.tab_log is not None:
                    self.note_ui_error("Operation log redraw", e)

    def _build_global_bar(self):
        bar = tk.Frame(self)
        self._global_bar = bar        # 让 _build() 重建时能销毁旧栏，避免叠加/丢按钮
        bar.pack(side="bottom", fill="x")
        tk.Button(bar, text=t("Settings…"), command=self.open_settings).pack(side="right", padx=8, pady=4)
        tk.Button(bar, text=t("Hitsounds…"), command=self.open_hitsound_editor).pack(side="right", padx=8, pady=4)
        self._root_label = tk.Label(bar, text="", anchor="w")
        self._root_label.pack(side="left", padx=8)
        self._refresh_root_labels()

    def sync_all_tabs(self):
        """Refresh every tab from the live output_root on disk."""
        tab_notes = getattr(self, "tab_notes", None)
        if tab_notes is not None:
            try:
                tab_notes.refresh_lists(restore_palette=True)
            except Exception as e:
                self.note_ui_error("Notes refresh", e)
        tab_sp = getattr(self, "tab_sp", None)
        if tab_sp is not None and self.model.score_percent:
            try:
                applied = detect_applied_score_percent(self.output_root, self.model)
                if applied:
                    tab_sp.var.set(applied)
                tab_sp.refresh_preview()
            except Exception as e:
                self.note_ui_error("Score Percent refresh", e)
        tab_sm = getattr(self, "tab_sm", None)
        if tab_sm is not None and self.model.selection_mods:
            try:
                applied = detect_applied_selection_mod(self.output_root, self.model)
                if applied:
                    tab_sm.var.set(applied)
                tab_sm.refresh_preview()
            except Exception as e:
                self.note_ui_error("Selection Mod refresh", e)
        tab_tweaks = getattr(self, "tab_tweaks", None)
        if tab_tweaks is not None:
            try:
                tab_tweaks.reload_from_disk()
            except Exception as e:
                self.note_ui_error("Tweaks refresh", e)
        tab_skin = getattr(self, "tab_skin", None)
        if tab_skin is not None:
            try:
                tab_skin.reload_ini()
            except Exception as e:
                self.note_ui_error("INI editor refresh", e)
        self._refresh_log_tab()

    def set_output_root(self, new_root):
        """Change only where edited files are WRITTEN (the skin root)."""
        changed = not same_root(self.output_root, new_root)
        self.output_root = new_root
        if changed:
            self._shared_preview = None
            # 快照绑定输出根目录：换皮肤后旧快照不再适用，清空（避免恢复到别的皮肤）
            self.snapshots.clear()
            try:
                _tw.migrate_legacy_custom(new_root)
            except Exception:
                import traceback
                traceback.print_exc()
        self.settings.set("skin_root", new_root)
        self._refresh_root_labels()
        self.sync_all_tabs()
        self.set_status(t("Output (skin root) changed to: %s") % new_root)

    def reload_source(self, new_root):
        """Change the folder materials are READ from and rebuild every tab."""
        self.model = SkinModel(new_root)
        self.source_root = new_root
        self._build()
        self.settings.set("source_root", new_root)
        self._refresh_root_labels()
        self.set_status(t("Source (assets) folder changed to: %s") % new_root)

    def set_presets_dir(self, new_dir):
        """Change where presets are stored / loaded and refresh the Preset tab."""
        try:
            os.makedirs(new_dir, exist_ok=True)
        except Exception:
            pass
        self.presets_dir = new_dir
        self.settings.set("presets_dir", new_dir)
        if getattr(self, "tab_preset", None) is not None:
            self.tab_preset.reload_presets()
        self.set_status(t("Presets folder changed to: %s") % new_dir)

    def relocate_paths(self):
        """Force a full re-detection of the output/source roots, IGNORING the
        remembered values — the manual counterpart of the startup auto-relocate
        (use it after moving the skin folder or this program folder).

        Auto-detection is anchored at the program's CURRENT location; when
        that does not look like a skin, the folder picker asks the user.
        Presets are not re-detected: they live inside the program folder and
        follow it automatically.
        """
        src, out, _relocated = resolve_roots(self.settings, force=True,
                                             parent=self, allow_cancel=True)
        if out is None or src is None:
            self.set_status("Path relocation cancelled.")
            return
        if out != self.output_root:
            self.set_output_root(out)
        if src != self.source_root:
            self.reload_source(src)
        else:
            self._refresh_root_labels()
        self.set_status(f"Paths re-detected — output: {self.output_root} | "
                        f"source: {self.source_root}")

    def _refresh_root_labels(self):
        if getattr(self, "_root_label", None) is not None:
            self._root_label.configure(
                text=f"{t('Output (skin root):')} {self.output_root}")

    def open_settings(self):
        dlg = tk.Toplevel(self)
        dlg.title(t("Settings"))
        dlg.geometry("600x540")
        dlg.minsize(480, 320)
        dlg.transient(self)
        dlg.grab_set()

        # Fixed footer stays visible; only the settings rows scroll when the window is short.
        footer = tk.Frame(dlg)
        footer.pack(side="bottom", fill="x")
        tk.Button(footer, text=t("Close"), command=dlg.destroy).pack(side="right", padx=14, pady=(6, 10))
        ttk.Separator(dlg, orient="horizontal").pack(side="bottom", fill="x")
        body = tk.Frame(dlg)
        body.pack(side="top", fill="both", expand=True)
        canvas = tk.Canvas(body, highlightthickness=0, bd=0, bg=dlg.cget("bg"))
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        settings_scroll = AutoHideScrollbar(scrollbar)
        canvas.configure(yscrollcommand=settings_scroll.set)
        dlg._settings_scroll = settings_scroll
        inner = tk.Frame(canvas)
        inner_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        wrap_labels = []

        def resize_body(event):
            canvas.itemconfigure(inner_id, width=event.width)
            wrap = min(520, max(200, event.width - 38))
            for label in wrap_labels:
                if label.winfo_exists():
                    label.configure(wraplength=wrap)
        canvas.bind("<Configure>", resize_body)

        def folder_row(parent, label_text, current, on_change):
            frm = tk.LabelFrame(parent, text=label_text, padx=10, pady=8)
            frm.pack(fill="x", padx=14, pady=(10, 0))
            path_var = tk.StringVar(value=current)
            lbl = tk.Label(frm, textvariable=path_var, wraplength=520, justify="left", anchor="w")
            lbl.pack(anchor="w", fill="x")
            wrap_labels.append(lbl)
            tk.Button(frm, text=t("Change…"),
                      command=lambda: on_change(path_var)).pack(anchor="e", pady=(4, 0))

        def change_output(path_var):
            d = filedialog.askdirectory(
                title="Select the skin root (output) — where skin.ini is and "
                      "edited files are written")
            if not d:
                return
            self.set_output_root(d)
            path_var.set(d)

        def change_source(path_var):
            d = filedialog.askdirectory(
                title="Select the assets/source folder — where Notes/, "
                      "score-percent/, selection-mod/ are read")
            if not d:
                return
            if not _has_categories(d) and _has_categories(os.path.join(d, "Assets")):
                d = os.path.join(d, "Assets")
            if not _has_categories(d):
                if not messagebox.askyesno(
                        "Confirm",
                        t("This folder does not look like a material folder "
                          "(no Notes/ or other material categories found).\n"
                          "Use it anyway?")):
                    return
            self.reload_source(d)
            path_var.set(d)

        def change_presets(path_var):
            d = filedialog.askdirectory(
                title="Select the folder where presets are stored")
            if not d:
                return
            self.set_presets_dir(d)
            path_var.set(d)

        def apply_language(code):
            set_lang(code)
            self.settings.set("language", code)
            dlg.destroy()
            self._build()
            self.set_status(t("Language change takes effect immediately."))

        lang_frame = tk.LabelFrame(inner, text=t("Language"), padx=10, pady=6)
        lang_frame.pack(fill="x", padx=14, pady=(10, 0))
        lang_var = tk.StringVar(value=get_lang())
        for code, label in (("en", "English"), ("zh", "中文")):
            ttk.Radiobutton(lang_frame, text=label, value=code, variable=lang_var,
                            command=lambda c=code: apply_language(c)).pack(
                side="left", padx=(0, 14))

        folder_row(inner, t("Output (skin root) — edited files are WRITTEN here"),
                   self.output_root, change_output)
        folder_row(inner, t("Source (assets) — materials are READ from here"),
                   self.model.root, change_source)
        folder_row(inner, t("Presets folder — presets are saved / loaded here"),
                   self.presets_dir, change_presets)

        def do_relocate():
            dlg.destroy()
            self.relocate_paths()

        tk.Button(inner, text=t("Relocate / re-detect all paths"),
                  command=do_relocate).pack(anchor="w", padx=14, pady=(12, 0))
        relocate_hint = tk.Label(inner, text=t("Use this after moving the skin folder or this "
                                               "program: re-scans based on the program's current "
                                               "location (asks you to pick a folder if it cannot "
                                               "find one)."),
                                 font=("Segoe UI", 8), fg="#888", wraplength=520,
                                 justify="left", anchor="w")
        relocate_hint.pack(anchor="w", fill="x", padx=14, pady=(2, 0))
        wrap_labels.append(relocate_hint)
        stored = tk.Label(inner, text=f"{t('Settings stored at:')}\n{self.settings.path}",
                          font=("Segoe UI", 8), fg="#888", justify="left", anchor="w", wraplength=520)
        stored.pack(anchor="w", fill="x", padx=14, pady=(10, 12))
        wrap_labels.append(stored)
        dlg.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))

    # ---- 统一快照 / 修改入口 / 恢复日志窗口 -------------------------------- #
    def _capture_snapshot(self, tag, label, extra=None):
        """把 (英文, 中文) 标签对写进 manifest：label=当前语言显示，labels=双语原文。"""
        en, zh = _label_pair(label)
        display = zh if get_lang() == "zh" else en
        ext = {"labels": {"en": en, "zh": zh}}
        if extra:
            ext.update(extra)
        return self.snapshots.capture(self.output_root, tag, display, state_path=self.state.path,
                                      extra=ext)

    @contextlib.contextmanager
    def change(self, tag, label, rollback_on_error=False):
        """统一修改入口：先整状态快照到 backup/.pending，操作结束提交。

        没有改动（作用域文件与 state.json 都没变）→ 丢弃 pending，旧 latest 保留；
        有改动 → pending 成为新的 backup/latest（“上一次操作” = 本次，备份 = 操作前状态）。
        rollback_on_error=False：异常退出时若已产生改动也会提交，保证仍可恢复（单步操作）。
        rollback_on_error=True：异常退出时把 pending 捕获整批写回并丢弃 pending，
        不产生任何改动、不覆盖旧 latest（大「应用全部」/「恢复默认」/预设批次）。
        """
        self._capture_snapshot(tag, label)
        try:
            yield
        except Exception:
            if rollback_on_error:
                try:
                    res = self.snapshots.restore_pending(self.output_root)
                    if res and res.get("state_restored"):
                        self.state.reload()
                    self.snapshots.abort()
                except Exception:
                    # 回滚本身失败（磁盘异常）：保守地提交 pending，至少仍能用恢复备份手工还原。
                    try:
                        self.snapshots.commit(self.output_root)
                    except Exception:
                        self.snapshots.abort()
            else:
                try:
                    self.snapshots.commit(self.output_root)
                except Exception:
                    self.snapshots.abort()
            self._refresh_log_tab()
            raise
        else:
            self.snapshots.commit(self.output_root)
            self._refresh_log_tab()

    def restore_last(self):
        """把 backup/latest 精确写回（文件回退 + 把新增文件移入隔离区 + 恢复 state.json）。
        恢复前的状态也会成为新的 latest，所以再点一次「恢复上次备份」= 撤销这次恢复。"""
        manifest = self.snapshots.load()
        if not manifest:
            messagebox.showinfo(t("Restore last backup"), t("No backup found."))
            return None
        if not same_root(manifest.get("root", ""), self.output_root):
            messagebox.showwarning(
                t("Restore last backup"),
                t("This backup belongs to another skin folder:\n%s\nCurrent output: %s\nIt will not be restored here.")
                % (manifest.get("root", ""), self.output_root))
            return None
        missing = self.snapshots.missing_copies(manifest)
        if missing:
            messagebox.showerror(
                t("Restore last backup"),
                t("Some snapshot copies are missing (backup/latest/files is incomplete): %s\nRestore is disabled.") % ", ".join(missing[:6]))
            return None
        corrupt = self.snapshots.corrupt_copies(manifest)
        if corrupt:
            messagebox.showerror(
                t("Restore last backup"),
                t("Snapshot integrity check failed (checksum mismatch): %s\nRestore is disabled.") % ", ".join(corrupt[:6]))
            return None
        old_label = manifest.get("label") or manifest.get("tag") or t("(unknown operation)")
        old_labels = dict(manifest.get("labels") or {})
        old_labels.setdefault("en", old_label)
        old_labels.setdefault("zh", old_label)
        if manifest.get("tag") == "backup.restore":
            # 正在撤销上一次「恢复」= 重做它之前的那次操作；用 origin_labels 防止标签层层嵌套。
            # restore_dir 交替记录 undo/redo：第 3 次恢复起也正确标成 undo。
            origin_labels = dict(manifest.get("origin_labels") or old_labels)
            direction = "redo" if manifest.get("restore_dir") == "undo" else "undo"
        else:
            origin_labels = old_labels
            direction = "undo"
        key = "Restore last backup (redo: %s)" if direction == "redo" else "Restore last backup (undo: %s)"
        origin_labels.setdefault("en", old_labels["en"])
        origin_labels.setdefault("zh", old_labels["zh"])
        en_tpl, zh_tpl = t_pair(key)
        label = (en_tpl % origin_labels["en"], zh_tpl % origin_labels["zh"])
        origin = origin_labels["zh"] if get_lang() == "zh" else origin_labels["en"]
        self._capture_snapshot("backup.restore", label,
                               extra={"origin_label": origin, "origin_labels": origin_labels,
                                      "restore_dir": direction})
        try:
            res = self.snapshots.restore(self.output_root)
        except Exception as e:
            self.snapshots.abort()
            messagebox.showerror(t("Restore"), str(e))
            return None
        if res and res.get("state_restored"):
            self.state.reload()
        sanitize_legacy_column_colours(os.path.join(self.output_root, "skin.ini"))
        self.snapshots.commit(self.output_root)
        self.sync_all_tabs()
        # 状态栏只留一句瞬时确认；写回/删除/state 的明细与“再点一次可撤销”都在「操作日志」页里。
        self.set_status(t("Restored last backup."))
        return res

    def restore_history(self, entry_id):
        """Restore any snapshot in backup/history; the pre-restore state is archived too."""
        entry = self.snapshots.history_entry(entry_id)
        if entry is None:
            messagebox.showinfo(t("Restore snapshot"), t("History snapshot not found."))
            return None
        manifest, src = entry["manifest"], entry["dir"]
        if not same_root(manifest.get("root", ""), self.output_root):
            messagebox.showwarning(t("Restore snapshot"), t("This backup belongs to another skin folder; it cannot be restored here."))
            return None
        missing = self.snapshots.missing_copies(manifest, src)
        corrupt = self.snapshots.corrupt_copies(manifest, src)
        if missing or corrupt:
            messagebox.showerror(t("Restore snapshot"), t("Snapshot integrity check failed: %s\nRestore is disabled.") % ", ".join((missing + corrupt)[:6]))
            return None
        old_label = manifest.get("label") or manifest.get("tag") or "?"
        old_labels = dict(manifest.get("labels") or {})
        old_labels.setdefault("en", old_label); old_labels.setdefault("zh", old_label)
        en_tpl, zh_tpl = t_pair("Restore history snapshot #%s (undo: %s)")
        label = (en_tpl % (entry["id"], old_labels["en"]), zh_tpl % (entry["id"], old_labels["zh"]))
        origin = old_labels["zh"] if get_lang() == "zh" else old_labels["en"]
        self._capture_snapshot("backup.restore", label, extra={"origin_label": origin, "origin_labels": old_labels, "restore_dir": "undo"})
        try:
            res = self.snapshots.restore_history(self.output_root, entry["id"])
        except Exception as e:
            self.snapshots.abort()
            messagebox.showerror(t("Restore snapshot"), str(e))
            return None
        if res and res.get("state_restored"):
            self.state.reload()
        sanitize_legacy_column_colours(os.path.join(self.output_root, "skin.ini"))
        self.snapshots.commit(self.output_root)
        self.sync_all_tabs()
        self.set_status(t("Restored selected snapshot."))
        return res

    def open_hitsound_editor(self):
        existing = getattr(self, "_hitsound_editor", None)
        if existing is not None:
            try:
                existing.win.lift()
                existing.win.focus_set()
                existing.refresh()
                return existing
            except Exception:
                self._hitsound_editor = None
        try:
            from data.hitsound_ui import HitsoundEditor
            self._hitsound_editor = HitsoundEditor(self)
        except Exception as e:
            messagebox.showerror(t("Hitsound editor"), str(e))
        return self._hitsound_editor

    def open_restore_log(self):
        """底部「恢复上次备份」：切到常驻的「操作日志」标签页并刷新（恢复按钮在那里）。
        没有快照时也进入该页：页内显示引导说明并禁用恢复按钮（不再弹冗余对话框）。"""
        tab = getattr(self, "tab_log", None)
        if tab is None:
            return None
        try:
            self.notebook.select(tab)
            tab.refresh()
            tab.restore_btn.focus_set()
        except Exception:
            pass
        return tab

    def set_status(self, msg):
        self.status.set(msg)

    def snapshot_selection(self):
        """Read what is currently selected in the four other tabs. Used when
        creating a new preset. Returns a dict; each category may be None/empty
        so the New-preset dialog can offer to skip it."""
        # Notes: capture BOTH the tap style and the long-note style so Apply
        # restores every note sprite (tap 1/2/S + head 1H/2H/SH come from the
        # tap/Tap- scheme; body 1L/2L/SL from the LN- scheme). The Notes tab
        # only keeps ONE list highlighted at a time, so read the remembered
        # selections (sel_tap / sel_ln) instead of the live listbox highlight —
        # otherwise a preset would save only tap OR ln and Apply would replace
        # the note sprites incompletely.
        if hasattr(self.tab_notes, "preset_notes"):
            notes = self.tab_notes.preset_notes()
        else:
            pal = self.tab_notes.pal_var.get() or None
            tap = getattr(self.tab_notes, "sel_tap", None)
            ln = getattr(self.tab_notes, "sel_ln", None)
            notes = None
            if pal and (tap or ln):
                notes = {"palette": pal,
                         "tap": tap.name if tap else None,
                         "ln": ln.name if ln else None}
        # Column width: whole effective root skin.ini (if present).
        root_ini = os.path.join(self.output_root, "skin.ini")
        cw_ini = root_ini if os.path.isfile(root_ini) else None
        # Score percent / selection mod: selected radio value.
        sp = self.tab_sp.var.get() or None
        sp_keys = self.tab_sp.get_target_keys() if hasattr(self.tab_sp, "get_target_keys") else 4
        sm = self.tab_sm.var.get() or None
        tex = _preset_tweak_subset(_tw.load_tweaks(self.output_root), False, True)
        return {"notes": notes, "columnwidth_ini": cw_ini,
                "score_percent": sp, "score_percent_keys": sp_keys, "selection_mod": sm,
                "texture_tweaks": bool(tex),
                "texture_tweaks_summary": _preset_texture_summary(tex)}

    def run_apply(self, func, *args, tag="apply", label=None, inside=None, **kwargs):
        """所有单步 Apply 的统一入口：整状态快照 → func(root, …, dry_run=False) → 提交快照。
        inside(info)：可选的附带状态更新（如 state.set_tap / judge_style），在快照提交前执行，
        这样只改 state 的操作也会被正确记录/恢复。"""
        label = label or tag
        try:
            with self.change(tag, label):
                info = func(*args, dry_run=False, **kwargs)
                if isinstance(info, dict) and info.get("ok") is False:
                    raise RuntimeError(info.get("error") or "apply failed")
                if inside is not None:
                    inside(info)
        except Exception as e:
            messagebox.showerror(t("Apply failed"), str(e))
            return None
        # 状态栏只留瞬时确认；文件数/清单明细在「操作日志」页
        self.set_status(t("Applied."))
        return info

    def run_apply_batch(self, ops, tag="apply_batch", label=None, inside=None, sync_on_error=True):
        """多步操作（大应用/恢复默认/应用预设）共用同一个快照：所有 ops 在同一个 change() 里执行。

        任一步抛错或返回 ok=False → 整批回滚到 pending 捕获（文件、tweaks、state 全回退），
        旧 latest 不被污染；失败弹窗后在界面同步回滚后的磁盘状态。
        """
        label = label or tag
        infos = []
        try:
            with self.change(tag, label, rollback_on_error=True):
                for item in ops:
                    inf = item.run(dry_run=False) if isinstance(item, PresetOp) else item[0](*item[1], dry_run=False)
                    if isinstance(inf, dict) and inf.get("ok") is False:
                        raise RuntimeError(inf.get("error") or "apply failed")
                    infos.append(inf)
                if inside is not None:
                    inside(infos)
        except Exception as e:
            messagebox.showerror(t("Apply failed"), str(e))
            if sync_on_error:
                try:
                    self.sync_all_tabs()
                except Exception:
                    pass
            return None
        return infos

    def apply_preset(self, meta):
        """Apply every stored category through the planner shared with .osk export."""
        try:
            plan = build_preset_plan(self.output_root, meta, self.model, runtime=sys.modules[__name__])
        except Exception as e:
            messagebox.showerror(t("Apply failed"), str(e))
            return
        notes = meta.get("notes")
        skipped = plan.skipped
        if not plan.ops:
            messagebox.showinfo(t("Apply preset"),
                                "Nothing to apply — this preset has no stored "
                                "categories, or none could be resolved.\n\n"
                                + ("Skipped:\n- " + "\n- ".join(skipped) if skipped else ""))
            return

        def _save_preset_state(_infos):
            # Notes state bookkeeping so the sticky-head conflict detection stays accurate.
            if notes:
                if notes.get("tap"):
                    self.state.set_tap(f"{notes.get('palette')}/{notes['tap']}")
                if notes.get("ln"):
                    self.state.set_ln(f"{notes.get('palette')}/{notes['ln']}")
            jchanged = sync_judge_state(self.state, self.output_root, save=False)
            if notes or jchanged:
                self.state.save()

        infos = self.run_apply_batch(plan.ops, tag="preset.apply",
                                     label=t_pair("Apply preset: %s", meta.get("name", "")),
                                     inside=_save_preset_state)
        if infos is None:
            return
        for warning in ring_fallback_messages(infos):
            if warning not in skipped:
                skipped.append(warning)
        self.sync_all_tabs()
        self._refresh_active_preview()
        # 状态栏只报“应用了哪个预设 + 跳过了什么”；文件/state 明细看「操作日志」页
        msg = t("Preset applied: %s") % meta.get("name", "")
        if skipped:
            msg += " " + t("Skipped: %s") % "; ".join(skipped)
            messagebox.showwarning(t("Apply preset"), msg)
        self.set_status(msg)


# ---- Preset tab (first tab) ------------------------------------------------- #
class PresetTab(ttk.Frame):
    """Bundle the current choices of the other tabs into one named combo
    with an optional cover image. Create / apply / delete presets, and the
    library folder is user-changeable in Settings."""

    def __init__(self, parent, model, app):
        super().__init__(parent)
        self.model = model
        self.app = app
        self.presets = []
        self._cover_img = None

        tk.Label(self, text=t("Preset"), font=("Segoe UI", 14, "bold")).pack(
            anchor="w", padx=12, pady=(10, 2))
        WrappingLabel(self,
                      text=t("A preset saves a fixed combination of the current choices from the other tabs: "
                             "Note schemes, .ini editor, Score Percent, Selection Mod and Texture tweaks.\n"
                             "Click \"New preset\" to save. Applying a preset restores only the categories it "
                             "contains; the rest stay unchanged."), padx=12).pack(fill="x")

        toolbar = tk.Frame(self)
        toolbar.pack(anchor="w", padx=12, pady=(6, 4))
        tk.Button(toolbar, text=t("New preset"), command=self.new_preset,
                  bg="#2e7d32", fg="white").pack(side="left", padx=(0, 6))
        tk.Button(toolbar, text=t("Apply"), command=self.apply_selected,
                  bg="#1565c0", fg="white").pack(side="left", padx=6)
        tk.Button(toolbar, text=t("Delete"), command=self.delete_selected,
                  bg="#b23b3b", fg="white").pack(side="left", padx=6)
        tk.Button(toolbar, text=t("Edit"), command=self.edit_selected,
                  bg="#ef6c00", fg="white").pack(side="left", padx=6)
        tk.Button(toolbar, text=t("Refresh"), command=self.reload_presets).pack(side="left", padx=6)
        tk.Button(toolbar, text=t("Export all .osk…"), command=self.export_all_osk).pack(side="left", padx=6)
        tk.Button(toolbar, text=t("Export .osk…"), command=self.export_selected_osk,
                  bg="#1565c0", fg="white").pack(side="left", padx=6)

        body = tk.Frame(self)
        body.pack(fill="both", expand=True, padx=12, pady=8)

        # left: preset list
        lf = tk.LabelFrame(body, text=t("Saved presets"))
        lf.pack(side="left", fill="y", padx=(0, 10))
        self.listbox = tk.Listbox(lf, width=30, height=16, exportselection=False)
        self.listbox.pack(side="left", fill="y")
        self.listbox.bind("<<ListboxSelect>>", lambda e: self._show_details())
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.listbox.yview)
        sb.pack(side="left", fill="y")
        self._preset_scroll = AutoHideScrollbar(sb)
        self.listbox.configure(yscrollcommand=self._preset_scroll.set)

        # right: details (cover + summary)
        rf = tk.LabelFrame(body, text=t("Details"))
        rf.pack(side="left", fill="both", expand=True)
        # No width/height: the label auto-sizes to its content. With a cover
        # image it becomes 320x180 (render_image_thumb output); with no cover
        # it is a small "(no cover)" text box — never a huge empty black panel.
        # (Setting width/height here clips the image to a tiny strip, because
        # tk.Label treats those values as pixels once an image is shown.)
        self.cover_label = tk.Label(rf, bg="#181a20")
        self.cover_label.pack(anchor="nw", padx=10, pady=10)
        self.detail_var = tk.StringVar(value=t("Select a preset to see its contents."))
        tk.Label(rf, textvariable=self.detail_var, justify="left", anchor="nw",
                 wraplength=440).pack(anchor="nw", padx=10, pady=(0, 10), fill="x")

        self.reload_presets()

    # -- list handling ------------------------------------------------------ #
    def reload_presets(self):
        self.presets = load_presets(self.app.presets_dir)
        self.listbox.delete(0, tk.END)
        for m in self.presets:
            self.listbox.insert(tk.END, m.get("name", m.get("id", "?")))
        self._cover_img = None
        self.cover_label.configure(image="", text="")
        self.detail_var.set(t("Select a preset to see its contents.")
                            if self.presets else
                            t("No presets yet. Click \"New preset\" to create one."))
        if self.app._shared_preview_mode == "preset":
            self.refresh_preview()

    def schedule_preview(self):
        old = getattr(self, "_preview_after", None)
        if old:
            try:
                self.after_cancel(old)
            except tk.TclError:
                pass
        self._preview_after = self.after(70, self.refresh_preview)

    def _preview_context(self, meta):
        """Resolve only the categories stored by this preset; missing categories keep the applied baseline."""
        root = self.app.output_root
        pdir = meta.get("dir") or ""
        ini = None
        snap = os.path.join(pdir, "skin.ini") if pdir else ""
        if snap and os.path.isfile(snap):
            try:
                ini = SkinIni.load(snap)
            except Exception:
                ini = None
        if ini is None:
            try:
                ini = SkinIni.load(os.path.join(root, "skin.ini"))
            except Exception:
                ini = None
        assets = {}
        if meta.get("texture_tweaks") is not False and pdir:
            tp = os.path.join(pdir, "tweaks", "tweaks.json")
            try:
                with open(tp, "r", encoding="utf-8") as f:
                    snap_tw = json.load(f)
                stage = snap_tw.get("stage_light") or {}
                if "opacity" in stage:
                    assets["mania-stage-light"] = _sl.preview_baked_image(root, stage["opacity"])
            except Exception:
                pass
        score = meta.get("score_percent")
        if score:
            variant = next((s for s in self.model.score_percent if s["name"] == score), None)
            im = score_percent_draft_image(root, variant,
                                           keys=_norm_score_percent_keys(meta.get("score_percent_keys"), 4),
                                           ini=ini)
            if im is not None:
                assets["score-percent"] = im
        return ini, assets

    def refresh_preview(self):
        """Overlay every category stored by the selected preset on the shared dock without writing skin files."""
        self._preview_after = None
        if self.app._shared_preview_mode != "preset" or not self.winfo_exists():
            return
        m = self._selected_meta()
        cand = None
        if m is not None and _HAS_SKIN_EDITOR:
            try:
                cand = _pn.resolve_preview(_ns.load_state(self.app.output_root), m.get("notes"))
            except Exception as e:
                self.app.note_ui_error("Preset preview", e)
        ini, assets = self._preview_context(m) if m is not None else (None, {})
        if cand and self.app.tab_notes.preview_candidate(cand, "preset", ini=ini, asset_overrides=assets):
            return
        # No selection / unmappable legacy Notes: show the real skin, but this
        # page still owns the dock so the next selection triggers immediately.
        self.app._shared_preview_mode = "actual"
        try:
            tab_skin = getattr(self.app, "tab_skin", None)
            if tab_skin is not None:
                tab_skin.render_actual()
        finally:
            if self.app._shared_preview_mode == "actual":
                self.app._shared_preview_mode = "preset"

    def _selected_meta(self):
        sel = self.listbox.curselection()
        if not sel:
            return None
        return self.presets[sel[0]]

    def _show_details(self):
        m = self._selected_meta()
        if not m:
            return
        desc = m.get("desc")
        header = (desc.strip() + "\n\n") if desc and desc.strip() else ""
        self.detail_var.set(header + preset_summary(m))
        if self.app._shared_preview_mode == "preset":
            self.schedule_preview()
        self._cover_img = None
        cover = m.get("cover_path")
        if cover:
            im = render_image_thumb(cover, max_w=320, max_h=180)
            if im:
                self._cover_img = ImageTk.PhotoImage(im)
                self.cover_label.configure(image=self._cover_img, text="")
                return
        self.cover_label.configure(image="", text=t("(no cover)"), fg="#666")

    # -- create / edit ------------------------------------------------------ #
    def new_preset(self):
        self._open_editor(None)

    def edit_selected(self):
        m = self._selected_meta()
        if not m:
            messagebox.showinfo(t("Edit preset"), t("Select a preset first."))
            return
        self._open_editor(m)

    def _open_editor(self, meta=None):
        """Open the preset editor. `meta=None` => create a NEW preset;
        `meta` (an existing preset dict) => EDIT that preset in place.

        Edit semantics (option B): the dialog shows the preset's STORED content;
        only name / description / cover are freely edited, and categories can be
        ticked/unticked. An unticked category is dropped; a ticked category that
        was already stored keeps its stored value; a NEWLY ticked category (was
        not stored) grabs the current tab selection."""
        editing = meta is not None
        snap = self.app.snapshot_selection()
        CATS = ["notes", "columnwidth", "score_percent", "selection_mod", "texture_tweaks"]

        dlg = tk.Toplevel(self)
        dlg.title(t("Edit preset") if editing else t("New preset"))
        dlg.geometry("520x590")
        dlg.transient(self)
        dlg.grab_set()

        tk.Label(dlg, text=t("Preset name:")).pack(anchor="w", padx=14, pady=(12, 2))
        name_var = tk.StringVar(
            value=(meta.get("name") if editing else f"Preset {len(self.presets) + 1}"))
        tk.Entry(dlg, textvariable=name_var, width=44).pack(anchor="w", padx=14)

        tk.Label(dlg, text=t("Preset description / note:")).pack(
            anchor="w", padx=14, pady=(8, 2))
        desc_text = tk.Text(dlg, height=3, width=44, wrap="word")
        desc_text.insert("1.0", (meta.get("desc", "") if editing else ""))
        desc_text.pack(anchor="w", padx=14)

        tk.Label(dlg, text=t("Include categories (uncheck to skip):"),
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        # pre_enabled: should this category be ticked initially?
        #   edit mode -> whether the preset STORES it
        #   new mode -> whether the current tabs have something to store
        def stored_cat(key):
            if key == "notes":
                return (bool(meta.get("notes")) if editing
                        else bool(snap["notes"]))
            if key == "columnwidth":
                return (bool(meta.get("columnwidth")) if editing
                        else bool(snap["columnwidth_ini"]))
            if key == "score_percent":
                return (bool(meta.get("score_percent")) if editing
                        else bool(snap["score_percent"]))
            if key == "selection_mod":
                return (bool(meta.get("selection_mod")) if editing
                        else bool(snap["selection_mod"]))
            if key == "texture_tweaks":
                if not editing:
                    return bool(snap.get("texture_tweaks"))
                if meta.get("texture_tweaks") is not None:
                    return bool(meta.get("texture_tweaks"))
                tp = os.path.join(meta.get("dir", ""), "tweaks", "tweaks.json")
                if os.path.isfile(tp):
                    try:
                        with open(tp, "r", encoding="utf-8") as f:
                            return bool(_preset_tweak_subset(json.load(f), False, True))
                    except Exception:
                        return False
                return False
            return False

        pre_enabled = {k: stored_cat(k) for k in CATS}
        inc = {}
        labels = {}          # key -> tk.Label (value-text label beside checkbox)
        toggled = set()      # keys that the user has manually toggled

        # Helper: format a fresh snapshot of *one* category from the current tabs.
        def snapshot_fresh_label(key):
            s = self.app.snapshot_selection()
            if key == "notes":
                return _preset_notes_text(s["notes"]) or t("— nothing selected")
            elif key == "columnwidth":
                return (t("current root skin.ini") if s["columnwidth_ini"]
                        else t("— no root skin.ini"))
            elif key == "score_percent":
                return _preset_score_label(s["score_percent"]) if s["score_percent"] else t("— none")
            elif key == "selection_mod":
                return _preset_selection_label(s["selection_mod"]) if s["selection_mod"] else t("— none")
            elif key == "texture_tweaks":
                return s.get("texture_tweaks_summary") or t("— none")
            return "—"

        def add_check(key, title, value_text, initial_checked, disabled):
            var = tk.BooleanVar(value=initial_checked)
            inc[key] = var
            frm = tk.Frame(dlg)
            frm.pack(anchor="w", fill="x", padx=18, pady=1)
            cb = tk.Checkbutton(frm, variable=var, text=title, anchor="w", width=16)
            cb.pack(side="left")
            if disabled:
                cb.configure(state="disabled")
            fg = "#333" if initial_checked or not disabled else "#999"
            lbl = tk.Label(frm, text=value_text, fg=fg,
                           anchor="w", wraplength=300, justify="left")
            lbl.pack(side="left")
            labels[key] = lbl

            def on_toggle():
                toggled.add(key)
                if var.get():
                    lbl.config(text=snapshot_fresh_label(key), fg="#333")
                else:
                    lbl.config(text=t("— will be skipped"), fg="#999")
            var.trace_add("write", lambda *_: on_toggle())

        # value text: edit mode shows the STORED value; new mode shows the
        # current tab snapshot.
        if editing:
            n = meta.get("notes")
            notes_txt = _preset_notes_text(n) or t("— nothing stored")
            cw_txt = (t("current root skin.ini") if meta.get("columnwidth")
                      else t("— none stored"))
            sp_txt = _preset_score_label(meta.get("score_percent")) if meta.get("score_percent") else t("— none stored")
            sm_txt = _preset_selection_label(meta.get("selection_mod")) if meta.get("selection_mod") else t("— none stored")
            if meta.get("texture_tweaks") is False:
                tex_txt = t("— none stored")
            else:
                tdata = {}
                tp = os.path.join(meta.get("dir", ""), "tweaks", "tweaks.json")
                if os.path.isfile(tp):
                    try:
                        with open(tp, "r", encoding="utf-8") as f:
                            tdata = json.load(f)
                    except Exception:
                        tdata = {}
                tex_bits = _preset_tweak_subset(tdata, False, True)
                tex_txt = _preset_texture_summary(tex_bits) if tex_bits else t("— none stored")
        else:
            n = snap["notes"]
            notes_txt = _preset_notes_text(n) or t("— nothing selected")
            cw_txt = (t("current root skin.ini") if snap["columnwidth_ini"]
                      else t("— no root skin.ini"))
            sp_txt = _preset_score_label(snap["score_percent"]) if snap["score_percent"] else t("— none")
            sm_txt = _preset_selection_label(snap["selection_mod"]) if snap["selection_mod"] else t("— none")
            tex_txt = snap.get("texture_tweaks_summary") if snap.get("texture_tweaks") else t("— none")

        # new mode disables a category with nothing to store; edit mode keeps
        # every category enabled so a previously-skipped one can be ticked on.
        add_check("notes", t("Note schemes"), notes_txt, pre_enabled["notes"],
                  (not editing) and not pre_enabled["notes"])
        add_check("columnwidth", t(".ini editor"), cw_txt, pre_enabled["columnwidth"],
                  (not editing) and not pre_enabled["columnwidth"])
        add_check("score_percent", t("Score Percent"), sp_txt, pre_enabled["score_percent"],
                  (not editing) and not pre_enabled["score_percent"])
        add_check("selection_mod", t("Selection Mod"), sm_txt, pre_enabled["selection_mod"],
                  (not editing) and not pre_enabled["selection_mod"])
        add_check("texture_tweaks", t("Texture tweaks"), tex_txt, pre_enabled["texture_tweaks"],
                  (not editing) and not pre_enabled["texture_tweaks"])

        # cover chooser.
        # NB: when EDITING, we do NOT pre-load the existing cover path into
        # cover_state["path"].  Passing the existing cover path to edit_preset
        # would make it delete + re-copy the *same* file (os.remove then
        # shutil.copy2 onto itself -> SameFileError), wiping the cover.  So we
        # start with None: edit_preset then keeps the old cover untouched,
        # unless the user explicitly picks a replacement via Choose…
        cover_state = {"path": None}
        cover_var = tk.StringVar(
            value=(os.path.basename(meta["cover_path"])
                   if editing and meta.get("cover_path") else "(no cover chosen)"))
        cframe = tk.Frame(dlg)
        cframe.pack(anchor="w", fill="x", padx=14, pady=(14, 2))
        tk.Label(cframe, text=t("Cover image:")).pack(side="left")

        def choose_cover():
            p = filedialog.askopenfilename(
                title="Choose a cover image",
                filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp"), ("All files", "*.*")])
            if p:
                cover_state["path"] = p
                cover_var.set(os.path.basename(p))

        tk.Button(cframe, text=t("Choose…"), command=choose_cover).pack(side="left", padx=6)
        tk.Label(dlg, textvariable=cover_var, fg="#555", wraplength=460,
                 justify="left").pack(anchor="w", padx=14)

        btns = tk.Frame(dlg)
        btns.pack(side="bottom", anchor="e", padx=14, pady=12)

        def do_save():
            name = name_var.get().strip() or (
                meta.get("name") if editing else f"Preset {len(self.presets) + 1}")
            desc = desc_text.get("1.0", "end-1c").strip()

            # resolve each category per option-B semantics.
            # If the user manually toggled a checkbox (untick then re-tick),
            # read the *current* tab selection instead of preserving the old
            # stored value.  Categories that were never touched keep their
            # original stored value (so editing name/desc only doesn't
            # accidentally overwrite choices).
            def resolve(key, snap_value, stored_value):
                if not inc[key].get():
                    return "EXCLUDE"          # unticked -> drop
                if key in toggled or stored_value is None:
                    return snap_value          # user toggled / or never stored -> current tabs
                return stored_value            # untouched & stored -> keep old value

            r_notes = resolve("notes", snap["notes"],
                              (meta.get("notes") if editing else None))
            notes = None if r_notes == "EXCLUDE" else r_notes
            r_sp = resolve("score_percent", snap["score_percent"],
                           (meta.get("score_percent") if editing else None))
            sp = None if r_sp == "EXCLUDE" else r_sp
            if (editing and inc["score_percent"].get() and "score_percent" not in toggled
                    and meta.get("score_percent") is not None):
                sp_keys = _norm_score_percent_keys(meta.get("score_percent_keys"), 4)
            else:
                sp_keys = _norm_score_percent_keys(snap.get("score_percent_keys"), 4)
            r_sm = resolve("selection_mod", snap["selection_mod"],
                           (meta.get("selection_mod") if editing else None))
            sm = None if r_sm == "EXCLUDE" else r_sm
            r_tt = resolve("texture_tweaks", snap.get("texture_tweaks"),
                           (meta.get("texture_tweaks") if editing else None))
            if r_tt == "EXCLUDE":
                tex_toggle = False
            elif r_tt is None:
                tex_toggle = bool(snap.get("texture_tweaks"))
            else:
                tex_toggle = bool(r_tt)
            # Column width: handle separately because the stored value is a
            # *dict* {"skin_ini": ...} — NOT a file path.  Passing it to
            # edit_preset's cw_ini_src would crash on os.path.isfile(dict).
            if not inc["columnwidth"].get():
                cw_mode, cw_ini = "remove", None
            elif not editing:
                # NEW preset: there is no stored snapshot to "keep". A ticked
                # Column Width MUST capture the current root skin.ini, exactly
                # like resolve() does for the other three categories (their
                # stored_value is None, so the current selection is used).
                # Without this, a default-ticked but untouched checkbox saved
                # "columnwidth": null and no skin.ini snapshot at all.
                cw_mode, cw_ini = "refresh", snap.get("columnwidth_ini")
            elif "columnwidth" in toggled and snap.get("columnwidth_ini"):
                # User re-ticked (untick→retick) → re-snapshot the *current*
                # root skin.ini instead of preserving the stale stored one.
                cw_mode, cw_ini = "refresh", snap["columnwidth_ini"]
            else:
                # Ticked & never touched & already stored → keep old value.
                cw_mode, cw_ini = "keep", None

            title = t("Edit preset") if editing else t("New preset")
            # 环形判定线依赖 skin.ini（KeyImage/StageHint 块）。保存环形样式却不带
            # skin.ini 快照时确认：确认后仍保存，但预设不含判定线样式/环框图。
            if not confirm_preset_ring_without_ini(
                    self.app.output_root, self.app.presets_dir, editing, meta,
                    bool(inc["columnwidth"].get()), title):
                return
            saved = None
            if editing:
                if not any(inc[k].get() for k in CATS):
                    messagebox.showwarning(title,
                                           t("Select at least one category to store."))
                    return
                try:
                    saved = edit_preset(self.app.presets_dir, meta["id"], name, desc,
                                        notes, cw_mode, cw_ini, sp, sm, cover_state["path"],
                                        texture_tweaks=tex_toggle, score_percent_keys=sp_keys)
                except Exception as e:
                    messagebox.showerror(title, t("Could not save preset:\n%s") % e)
                    return
                self.app.set_status(t("Preset '%s' updated.") % name)
            else:
                if not (notes or cw_ini or sp or sm or tex_toggle):
                    messagebox.showwarning(title,
                                           t("Select at least one category to store."))
                    return
                try:
                    saved = save_preset(self.app.presets_dir, name, notes, cw_ini, sp, sm,
                                        cover_state["path"], desc=desc, texture_tweaks=tex_toggle,
                                        score_percent_keys=sp_keys)
                except Exception as e:
                    messagebox.showerror(title, t("Could not save preset:\n%s") % e)
                    return
                self.app.set_status(t("Preset '%s' saved.") % name)
            dlg.destroy()
            self.reload_presets()
            # Snapshot the current tweaks into the preset we actually saved
            # (match by id, never by name: preset names may repeat).  Editing
            # must not clear a stored tweaks snapshot when the live skin has
            # no tweaks right now — see _sync_preset_tweaks.
            if saved is not None:
                try:
                    refresh_tw = (not editing) or bool(toggled & {"notes", "columnwidth", "texture_tweaks"})
                    _sync_preset_tweaks(self.app.output_root, saved["dir"], editing,
                                        refresh_tweaks=refresh_tw,
                                        include_notes=(notes is not None),
                                        include_textures=tex_toggle)
                except Exception:
                    pass
            # Re-select the preset we just edited/created so its details panel
            # refreshes and the user can see the saved change immediately.
            for i, p in enumerate(self.presets):
                if saved is not None and p.get("id") == saved.get("id"):
                    self.listbox.selection_set(i)
                    self.listbox.activate(i)
                    self._show_details()
                    break

        tk.Button(btns, text=t("Save"), command=do_save, bg="#2e7d32",
                  fg="white", width=10).pack(side="left", padx=6)
        tk.Button(btns, text=t("Cancel"), command=dlg.destroy, width=10).pack(side="left")
        dlg.update_idletasks()
        dlg.minsize(max(440, dlg.winfo_reqwidth()), max(460, dlg.winfo_reqheight()))

    # -- apply / delete ----------------------------------------------------- #
    def apply_selected(self):
        m = self._selected_meta()
        if not m:
            messagebox.showinfo(t("Apply preset"), t("Select a preset first."))
            return
        self.app.apply_preset(m)

    def _export_result_message(self, results):
        text = [t("Exported %d standalone skin package(s), without the Customizer program.") % len(results)]
        max_lines = 8
        for r in results[:max_lines]:
            text.append("• %s — %d %s, %.2f MB" % (os.path.basename(r.path), r.file_count, t("files"), r.byte_count / 1048576.0))
        if len(results) > max_lines:
            text.append("…")
        warnings = []
        for r in results:
            warnings += list(r.warnings) + ["Missing: " + str(x) for x in r.missing_resources]
        if warnings:
            text.append("\n" + t("Warnings:") + "\n" + "\n".join("• " + w for w in warnings[:8]))
        return "\n".join(text)

    def export_selected_osk(self):
        m = self._selected_meta()
        if not m:
            messagebox.showinfo(t("Export .osk…"), t("Select a preset first."))
            return None
        try:
            from data import osk_export
            default_name = osk_export.suggest_export_filename(m.get("name", "Preset"))
        except Exception as e:
            messagebox.showerror(t("Export .osk…"), str(e))
            return None
        path = filedialog.asksaveasfilename(title=t("Export .osk…"), defaultextension=".osk",
                                            initialfile=default_name, filetypes=[("osu! skin", "*.osk")])
        if not path:
            return None
        try:
            result = osk_export.export_preset(self.app.output_root, m, path)
        except Exception as e:
            messagebox.showerror(t("Export .osk…"), str(e))
            return None
        self.app.set_status(t("Exported: %s") % os.path.basename(result.path))
        messagebox.showinfo(t("Export .osk…"), self._export_result_message([result]))
        return result

    def export_all_osk(self):
        try:
            from data import osk_export
        except Exception as e:
            messagebox.showerror(t("Export all .osk…"), str(e))
            return None
        folder = filedialog.askdirectory(title=t("Export all presets (.osk) to a folder…"), mustexist=False)
        if not folder:
            return None
        existing = [preset for preset in self.presets
                    if os.path.isfile(os.path.join(folder, osk_export.suggest_export_filename(preset.get("name", "Preset"))))]
        if existing and not messagebox.askyesno(t("Export all .osk…"),
                                                t("Overwrite %d existing .osk file(s) in this folder?") % len(existing)):
            return None
        try:
            results = osk_export.export_all_presets(self.app.output_root, self.app.presets_dir, folder)
        except Exception as e:
            messagebox.showerror(t("Export all .osk…"), str(e))
            return None
        self.app.set_status(t("Exported %d standalone skin packages.") % len(results))
        messagebox.showinfo(t("Export all .osk…"), self._export_result_message(results))
        return results

    def delete_selected(self):
        m = self._selected_meta()
        if not m:
            messagebox.showinfo(t("Delete preset"), t("Select a preset first."))
            return
        if not messagebox.askyesno(t("Delete preset"),
                                   t("Delete preset '%s'?\nThis removes its folder and cover image.")
                                   % m.get('name', '')):
            return
        delete_preset(self.app.presets_dir, m["id"])
        self.reload_presets()
        self.app.set_status(t("Preset '%s' deleted.") % m.get('name', ''))


class NotesTab(ttk.Frame):
    def __init__(self, parent, model, app):
        super().__init__(parent)
        self.model = model
        self.app = app
        tk.Label(self, text=t("Notes (tap + long)"), font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=12, pady=(6, 2))

        # palette selector
        pframe = tk.Frame(self)
        pframe.pack(anchor="w", padx=12)
        tk.Label(pframe, text=t("Palette:")).pack(side="left")
        self.pal_var = tk.StringVar()
        self.pal_cb = ttk.Combobox(pframe, textvariable=self.pal_var,
                                   values=model.palettes, state="readonly", width=18)
        self.pal_cb.pack(side="left", padx=6)
        if model.palettes:
            self.pal_var.set(model.palettes[0])
        self.pal_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_lists())

        body = tk.Frame(self)
        body.pack(fill="both", expand=True, padx=12, pady=4)

        # tap list
        lf_tap = tk.LabelFrame(body, text=t("Tap-note style"))
        lf_tap.pack(side="left", fill="y", padx=(0, 8))
        self.tap_lb = tk.Listbox(lf_tap, width=26, height=12, exportselection=False)
        self.tap_lb.pack(side="left", fill="y")
        self.tap_lb.bind("<<ListboxSelect>>", lambda e: self._on_select("tap"))
        tk.Button(lf_tap, text=t("Apply Tap"), command=self.apply_tap,
                  bg="#1565c0", fg="white").pack(pady=4)

        # ln list
        lf_ln = tk.LabelFrame(body, text=t("Long-note style"))
        lf_ln.pack(side="left", fill="y", padx=(0, 8))
        self.ln_lb = tk.Listbox(lf_ln, width=26, height=12, exportselection=False)
        self.ln_lb.pack(side="left", fill="y")
        self.ln_lb.bind("<<ListboxSelect>>", lambda e: self._on_select("ln"))
        tk.Button(lf_ln, text=t("Apply Long"), command=self.apply_ln,
                  bg="#6a1b9a", fg="white").pack(pady=4)

        # preview — three always-visible boxes
        rf = tk.LabelFrame(body, text=t("Preview"))
        rf.pack(side="left", fill="both", expand=True)

        # 1) Tap notes (1/2/S)
        tk.Label(rf, text=t("Tap notes (1/2/S)"), font=("Segoe UI", 9, "bold"),
                 anchor="w").pack(anchor="w", pady=(0, 0))
        self.pv_tap = tk.Label(rf, bg="#181a20")
        self.pv_tap.pack(anchor="w", pady=0)

        # 2) Long note heads (1H/2H/SH)
        tk.Label(rf, text=t("Long note heads (1H/2H/SH)"), font=("Segoe UI", 9, "bold"),
                 anchor="w").pack(anchor="w", pady=(4, 0))
        self.pv_ln_head = tk.Label(rf, bg="#181a20")
        self.pv_ln_head.pack(anchor="w", pady=0)

        # 3) Long note bodies (1L/2L/SL)
        tk.Label(rf, text=t("Long note bodies (1L/2L/SL)"), font=("Segoe UI", 9, "bold"),
                 anchor="w").pack(anchor="w", pady=(4, 0))
        self.pv_ln_body = tk.Label(rf, bg="#181a20")
        self.pv_ln_body.pack(anchor="w", pady=0)

        # A Notes preset must capture BOTH the tap style (Tap- -> tap + head)
        # AND the long-note style (LN- -> body [+ head]) so Apply restores every
        # note sprite. But only one list is ever visually highlighted at a time,
        # so we remember each list's selection independently here.
        self.sel_tap = None      # remembered tap-note Scheme (persists across clicks)
        self.sel_ln = None       # remembered long-note Scheme (persists across clicks)
        self.active_list = "tap"
        self.refresh_lists(restore_palette=True)

    def _fill(self, lb, schemes):
        lb.delete(0, tk.END)
        for s in schemes:
            lb.insert(tk.END, s.name)
        lb.schemes = schemes

    def refresh_lists(self, restore_palette=False):
        pal = self.pal_var.get()
        # On a source reload / Refresh the tab is rebuilt from scratch and the
        # palette combobox resets to the first palette, which may differ from the
        # palette of the notes actually applied to the skin. In that case switch
        # the shown palette to the applied one so the list AND preview reflect
        # what's really on disk (issue #7). We only do this on a rebuild, never
        # when the user explicitly picks a palette from the combobox.
        if restore_palette:
            wanted = self._applied_palette()
            if wanted and wanted != pal and wanted in self.model.palettes:
                pal = wanted
                self.pal_var.set(pal)
        self._fill(self.tap_lb, self.model.tap_schemes(pal))
        self._fill(self.ln_lb, self.model.ln_schemes(pal))
        # Schemes are palette-specific: reset the remembered selections when the
        # palette changes, then seed them from the applied state so the current
        # look (both tap and ln) is captured even before the user clicks.
        self.sel_tap = None
        self.sel_ln = None
        self._seed_selection_from_state(pal)
        # Point the preview at whichever side is actually applied so it is never
        # blank after a rebuild (issue #7): if only a long-note scheme is applied,
        # show that; otherwise prefer the tap scheme.
        if self.sel_tap is not None:
            self.active_list = "tap"
        elif self.sel_ln is not None:
            self.active_list = "ln"
        self.refresh_preview()

    def _applied_palette(self):
        """Return the palette of the currently-applied note scheme (tap
        preferred, falling back to ln), or None if nothing is applied."""
        for label in (self.app.state.last_tap, self.app.state.last_ln):
            if label and "/" in label:
                return label.split("/", 1)[0]
        return None

    def _seed_selection_from_state(self, pal):
        """Highlight + remember the tap and long-note schemes that are actually
        applied (read from the persisted state) when they belong to the shown
        palette. This lets a preset snapshot capture the full current look
        (tap + head + body) without the user having to re-click both lists."""
        for label, is_tap in ((self.app.state.last_tap, True),
                              (self.app.state.last_ln, False)):
            if not label or "/" not in label:
                continue
            p, n = label.split("/", 1)
            if p != pal:
                continue
            s = self.model.scheme_by_name(p, n)
            if not s:
                continue
            lb = self.tap_lb if is_tap else self.ln_lb
            names = [x.name for x in getattr(lb, "schemes", [])]
            if n not in names:
                continue
            if is_tap:
                self.sel_tap = s
            else:
                self.sel_ln = s
            lb.selection_clear(0, tk.END)
            lb.selection_set(names.index(n))

    def _selected(self, lb):
        sel = lb.curselection()
        if not sel:
            return None
        schemes = getattr(lb, "schemes", [])
        return schemes[sel[0]] if schemes else None

    def _on_select(self, which):
        # Track which list the user last clicked so a single "active" scheme
        # drives all three preview boxes (each auto-detecting its own files).
        # Remember BOTH selections separately (a preset needs the tap style AND
        # the long-note style) even though only the active list stays visually
        # highlighted.
        self.active_list = which
        if which == "tap":
            self.sel_tap = self._selected(self.tap_lb)
        else:
            self.sel_ln = self._selected(self.ln_lb)
        other = self.ln_lb if which == "tap" else self.tap_lb
        other.selection_clear(0, tk.END)
        self.refresh_preview()

    # -- 自定义颜色（note 染色 + 透明度） ---------------------------------- #
    def refresh_preview(self):
        # One "active" scheme (whichever list the user last clicked) drives all
        # three preview boxes. Each box independently detects whether its sprite
        # category exists in that scheme's folder and shows "—" when it does not.
        # We read the REMEMBERED selection (sel_tap / sel_ln) rather than the live
        # listbox selection: after a source reload / Refresh the tab is rebuilt
        # and the live selection can be empty (or the palette differs from what
        # was applied), which previously left every preview box blank (issue #7).
        scheme = self.sel_tap if self.active_list == "tap" else self.sel_ln

        # --- Box 1: Tap notes (1/2/S) ---
        self._img_tap = None
        if scheme:
            im = render_tap_preview(scheme)
            if im:
                self._img_tap = ImageTk.PhotoImage(im)
                self.pv_tap.configure(image=self._img_tap, text="", bg="#181a20")
            else:
                self.pv_tap.configure(image="", text="—", bg="#181a20", fg="#666")
        else:
            self.pv_tap.configure(image="", text="", bg="#181a20")

        # --- Box 2: Long-note heads (1H/2H/SH) ---
        self._img_ln_head = None
        if scheme:
            im = render_ln_head_preview(scheme)
            if im:
                self._img_ln_head = ImageTk.PhotoImage(im)
                self.pv_ln_head.configure(image=self._img_ln_head, text="", bg="#181a20")
            else:
                self.pv_ln_head.configure(image="", text="—", bg="#181a20", fg="#666")
        else:
            self.pv_ln_head.configure(image="", text="", bg="#181a20")

        # --- Box 3: Long-note bodies (1L/2L/SL) ---
        self._img_ln_body = None
        if scheme:
            im = render_ln_body_preview(scheme)
            if im:
                self._img_ln_body = ImageTk.PhotoImage(im)
                self.pv_ln_body.configure(image=self._img_ln_body, text="", bg="#181a20")
            else:
                self.pv_ln_body.configure(image="", text="—", bg="#181a20", fg="#666")
        else:
            self.pv_ln_body.configure(image="", text="", bg="#181a20")

    def _apply_notes(self, palette, tap, ln, exclude_heads=False, head_mode="preserve",
                     set_tap_label=None, set_ln_label=None):
        """v1.5: rewrite the ROOT ini's NoteImage paths (no texture copying).

        整个操作（重写 NoteImage + 清掉过期的染色记录 tweaks.json["notes"] + 圆环模式下
        自动切回横线）都在同一个 change() 快照里完成，日志里能看到它改的全部内容。
        """
        root = self.app.output_root
        if head_mode == "tap":
            tag, label = "notes.apply_tap", t_pair("Apply Tap: %s / %s", palette, tap)
        elif head_mode == "ln":
            tag, label = "notes.apply_ln", t_pair("Apply Long: %s / %s", palette, ln)
        else:
            tag, label = "notes.apply", t_pair("Apply notes: %s / %s / %s", palette, tap, ln)
        auto_line = False
        auto_line_error = None
        try:
            with self.app.change(tag, label):
                # 手动应用只用 Notes 基准图：旧的自定义 Note 覆盖先全部撤销（恢复其保存的
                # 基准字段），随后 rewrite_notes 写入本次新选择的 tap/H/L 基准路径。
                # 顺序不能反：若先 rewrite 再 revert，会把旧基准写回、盖掉新选择。
                _nc.revert_all(root)
                info = rewrite_notes(root, palette, tap, ln,
                                     exclude_heads=exclude_heads, head_mode=head_mode,
                                     dry_run=False)
                if isinstance(info, dict) and info.get("ok") is False:
                    raise RuntimeError(info.get("error") or "apply failed")
                # 旧的染色记录也作废（新界面已不再产生）
                data = _tw.load_tweaks(root)
                if data.pop("notes", None) is not None:
                    _tw.save_tweaks(root, data)
                # 选择状态也在同一个快照里更新：即使 ini 字节没变（重复应用当前方案），
                # 只改 state 的操作也会被记成一次可撤销的备份。
                if set_tap_label:
                    self.app.state.set_tap(set_tap_label)
                if set_ln_label:
                    self.app.state.set_ln(set_ln_label)
                if set_tap_label or set_ln_label:
                    self.app.state.save()
                # 判定线样式保留在 Tweaks 页；环形样式按新的 tap 轮廓自动重生成环/框图。
                if current_judge_style(root) == "ring":
                    rinfo = refresh_ring_after_change(root)
                    if isinstance(rinfo, dict) and rinfo.get("auto_line"):
                        auto_line = True
                        auto_line_error = rinfo.get("error") or ""
                    if auto_line:
                        sync_judge_state(self.app.state, root)
        except Exception as e:
            messagebox.showerror(t("Apply failed"), str(e))
            return None
        tab = getattr(self.app, "tab_skin", None)
        if tab is not None:
            tab.reload_ini()
        twtab = getattr(self.app, "tab_tweaks", None)
        if twtab is not None:
            try:
                twtab.reload_from_disk()
            except Exception:
                pass
        if auto_line and auto_line_error:
            self.app.set_status(t("Ring textures could not be regenerated — judgement line switched back to line mode: %s") % auto_line_error)
        else:
            self.app.set_status(t("Applied."))
        return info

    def apply_tap(self):
        tap = self._selected(self.tap_lb)
        if not tap:
            messagebox.showinfo(t("Notes"), t("Select a tap-note style first."))
            return
        cur = current_notes_selection(self.app.output_root)
        ln = cur[2] if cur else "LN- nail"
        ln = self._scheme_name_in_palette(tap.palette, ln, "ln", "LN- nail")
        # Case 1: a sticky ln- head is still active -> applying a tap-type scheme
        # would overwrite it. (combined schemes already include their own head,
        # so they never conflict the same way.)
        last_ln = self.app.state.last_ln
        last_ln_scheme = self._scheme_from_label(last_ln) if last_ln else None
        if tap_over_sticky_warn(last_ln_scheme, self.app.state.tap_since_ln):
            choice = ask_tap_over_sticky(self, last_ln)
            if choice == "cancel":
                return
            if choice == "tap_only":
                info = self._apply_notes(tap.palette, tap.name, ln,
                                         exclude_heads=True, head_mode="preserve",
                                         set_tap_label=f"{tap.palette}/{tap.name}")
                return
            # "tap_ln_head" -> full overwrite, fall through
        self._apply_notes(tap.palette, tap.name, ln, head_mode="tap",
                          set_tap_label=f"{tap.palette}/{tap.name}")

    def apply_ln(self):
        ln = self._selected(self.ln_lb)
        if not ln:
            messagebox.showinfo(t("Notes"), t("Select a long-note style first."))
            return
        cur = current_notes_selection(self.app.output_root)
        tap = cur[1] if cur else "Tap- bold"
        tap = self._scheme_name_in_palette(ln.palette, tap, "tap", "Tap- bold")
        # Case 2: a sticky ln- head is still active (no tap-type since) and the
        # new ln- is non-sticky -> the sticky head lingers with a new body.
        last_ln = self.app.state.last_ln
        last_ln_scheme = self._scheme_from_label(last_ln) if last_ln else None
        if ln_switch_warn(last_ln_scheme, ln, self.app.state.tap_since_ln):
            choice = ask_ln_switch(self, last_ln)
            if choice == "cancel":
                return
            # "ln_only" -> full apply, fall through
        self._apply_notes(ln.palette, tap, ln.name, head_mode="ln",
                          set_ln_label=f"{ln.palette}/{ln.name}")

    def _scheme_name_in_palette(self, pal, wanted, kind, preferred):
        """Keep the other half's scheme only if it exists in `pal`; palettes
        ship different scheme sets, so a cross-palette apply must not write a
        NoteImage path that does not exist. Prefer the known default scheme,
        else the palette's first scheme of that kind."""
        if wanted and self.model.scheme_by_name(pal, wanted):
            return wanted
        schemes = (self.model.ln_schemes(pal) if kind == "ln"
                   else self.model.tap_schemes(pal))
        names = [s.name for s in schemes]
        if preferred in names:
            return preferred
        return names[0] if names else wanted

    def _scheme_from_label(self, label):
        pal, name = label.split("/", 1)
        return self.model.scheme_by_name(pal, name)


# ---- Score Percent tab ------------------------------------------------------ #
class ScorePercentTab(ttk.Frame):
    def __init__(self, parent, model, app, show_title=True):
        super().__init__(parent)
        self.model = model
        self.app = app
        if show_title:
            tk.Label(self, text=t("Score Percent"), font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=12, pady=(10, 2))

        # Dynamic description: prefix = label (matches the radio buttons),
        # suffix = static text kept as-is. Same pattern as Selection Mod.
        sp_desc = {
            "default": t("shown at the top-right corner."),
            "middle": t("generates a transparent bar so the accuracy digits sit on the mania playfield "
                        "centre (not the screen centre), using osu!stable's current resolution and the "
                        "skin.ini layout."),
        }
        desc_lines = []
        for sp in model.score_percent:
            text = sp_desc.get(sp["name"], t("alternative score-percent placement."))
            desc_lines.append(f"• {t(sp['label'])}: {text}")
        desc = (t("Where the accuracy / percentage icon is placed.") + "\n"
                + "\n".join(desc_lines))
        WrappingLabel(self, text=desc, padx=12).pack(fill="x")

        footer = tk.Frame(self)
        footer.pack(side="bottom", fill="x", padx=6, pady=(0, 8))
        tk.Button(footer, text=t("Apply"), command=self.apply, bg="#2e7d32", fg="white",
                  padx=16, font=("Segoe UI", 10, "bold")).pack(side="right", padx=(0, 8))
        body = tk.Frame(self)
        body.pack(fill="both", expand=True, padx=12, pady=8)
        left = tk.Frame(body)
        left.pack(side="left", fill="y")
        self.var = tk.StringVar()
        for sp in model.score_percent:
            tk.Radiobutton(left, text=t(sp["label"]), variable=self.var, value=sp["name"],
                           font=("Segoe UI", 11)).pack(anchor="w", pady=3)
        self.target_keys_var = tk.StringVar(value="4")
        keys_row = tk.Frame(left)
        keys_row.pack(anchor="w", pady=(8, 0))
        tk.Label(keys_row, text=t("Target keys (middle):")).pack(side="left")
        self.target_keys_cb = ttk.Combobox(
            keys_row, textvariable=self.target_keys_var, width=4, state="readonly",
            values=[str(i) for i in range(1, 19)])
        self.target_keys_cb.pack(side="left", padx=(4, 0))
        self.detail_var = tk.StringVar(value="")
        self.detail_lbl = tk.Label(left, textvariable=self.detail_var, justify="left",
                                   anchor="w", wraplength=540, fg="#555", font=("Segoe UI", 8))
        self.detail_lbl.pack(anchor="w", pady=(4, 0))
        if model.score_percent:
            applied = detect_applied_score_percent(self.app.output_root, model)
            self.var.set(applied if applied else model.score_percent[0]["name"])
        self.var.trace_add("write", lambda *a: self._choice_changed())
        self.target_keys_var.trace_add("write", lambda *a: self._choice_changed())
        self.refresh_preview()

    def get_target_keys(self):
        return _norm_score_percent_keys(self.target_keys_var.get(), 4)

    def _refresh_middle_detail(self):
        if not hasattr(self, "detail_var"):
            return
        if self.var.get() != "middle":
            self.detail_var.set("")
            return
        try:
            m = score_percent_middle_metrics(self.app.output_root, keys=self.get_target_keys())
            lines = []
            if m.get("stable_found"):
                mode = t("windowed") if m.get("mode") == "windowed" else t("fullscreen")
                w = int(m.get("resolved_width", 0) or 0)
                h = int(m.get("resolved_height", 0) or 0)
                lines.append(t("Detected osu! stable: {mode} {w}×{h} ({ratio}).",
                               mode=mode, w=w, h=h, ratio=m.get("aspect_label", "")))
            else:
                lines.append(t("osu! stable config not found; falling back to 16:9. "
                               "Check that the program can see osu!.exe and osu!.<user>.cfg."))
            if m.get("center_fallback"):
                lines.append(t("No {keys}K section in skin.ini; falling back to the built-in centre x=326.",
                               keys=self.get_target_keys()))
            else:
                lines.append(t("Playfield: {keys}K centre x={center:.2f} (extent {left:.1f}–{right:.1f} from skin.ini).",
                               keys=m.get("keys", self.get_target_keys()), center=m.get("center_x", 0),
                               left=m.get("center_left", 0), right=m.get("center_right", 0)))
            lines.append(t("middle texture to generate: {w}×{h} 1x, {w2}×{h2} @2x.",
                           w=m["width"], h=m["height"], w2=m["at2x_width"], h2=m["at2x_height"]))
            self.detail_var.set("\n".join(lines))
        except Exception as e:
            self.detail_var.set(str(e))

    def _choice_changed(self):
        self.refresh_preview()
        tw = getattr(self.app, "tab_tweaks", None)
        if tw is not None:
            tw.schedule_preview()

    def refresh_preview(self):
        self._refresh_middle_detail()

    def apply(self):
        sp = next((s for s in self.model.score_percent if s["name"] == self.var.get()), None)
        if sp:
            sp_label = sp.get("label", sp.get("name", ""))
            info = self.app.run_apply(apply_score_percent, self.app.output_root, sp,
                                      keys=self.get_target_keys(),
                                      tag="score_percent.apply",
                                      label=t_pair_lang("Apply Score Percent: %s",
                                                        (sp_label,), (t(sp_label),)))
            if info:
                self.refresh_preview()
                tab = getattr(self.app, "tab_skin", None)
                if tab is not None:
                    tab.reload_ini()
                tw = getattr(self.app, "tab_tweaks", None)
                if tw is not None:
                    tw.schedule_preview()


# ---- Selection Mod tab ------------------------------------------------------ #
class SelectionModTab(ttk.Frame):
    def __init__(self, parent, model, app, show_title=True):
        super().__init__(parent)
        self.model = model
        self.app = app
        if show_title:
            tk.Label(self, text=t("Selection Mod"), font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=12, pady=(10, 2))
        desc_lines = []
        for sm in model.selection_mods:
            low = sm["name"].lower()
            label = t(sm["label"])
            if "full" in low:
                desc_lines.append(f"• {label}: " + t("every mod icon includes its full mod-name caption."))
            elif "simple" in low or "minimal" in low:
                desc_lines.append(f"• {label}: " + t("compact icons without the name caption."))
            else:
                desc_lines.append(f"• {label}: " + t("alternative mod icon set."))
        desc = (t("Which set of mod icons is used on the song-select screen.") + "\n"
                + "\n".join(desc_lines))
        WrappingLabel(self, text=desc, padx=12).pack(fill="x")

        footer = tk.Frame(self)
        footer.pack(side="bottom", fill="x", padx=6, pady=(0, 8))
        tk.Button(footer, text=t("Apply"), command=self.apply, bg="#2e7d32", fg="white",
                  padx=16, font=("Segoe UI", 10, "bold")).pack(side="right", padx=(0, 8))
        body = tk.Frame(self)
        body.pack(fill="both", expand=True, padx=12, pady=8)
        left = tk.Frame(body)
        left.pack(side="left", fill="y")
        self.var = tk.StringVar()
        for sm in model.selection_mods:
            tk.Radiobutton(left, text=t(sm["label"]), variable=self.var, value=sm["name"],
                           font=("Segoe UI", 11)).pack(anchor="w", pady=3)
        if model.selection_mods:
            applied = detect_applied_selection_mod(self.app.output_root, model)
            self.var.set(applied if applied else model.selection_mods[0]["name"])
        right = tk.Frame(body, width=340)
        right.pack(side="right", fill="both", expand=True)
        tk.Label(right, text=t("Preview"), font=("Segoe UI", 10, "italic")).pack(anchor="w")
        self.preview = tk.Label(right)
        self.preview.pack(anchor="w", pady=4)
        self.var.trace_add("write", lambda *a: self.refresh_preview())
        self.refresh_preview()

    def refresh_preview(self):
        sm = next((s for s in self.model.selection_mods if s["name"] == self.var.get()), None)
        if not sm:
            return
        # Only non-@2x sprites from the selected subfolder
        files = sorted(f for f in os.listdir(sm["path"])
                       if f.startswith("selection-mod-") and f.endswith(".png")
                       and "@2x" not in f)
        items = []
        for fn in files:
            name = fn[len("selection-mod-"):-len(".png")]
            p = os.path.join(sm["path"], fn)
            try:
                im = Image.open(p).convert("RGBA")
            except Exception:
                continue
            items.append((name, im))
        if not items:
            return
        canvas = _render_mod_grid(items)
        if canvas is None:
            return
        self._img = ImageTk.PhotoImage(canvas)
        self.preview.configure(image=self._img)

    def apply(self):
        sm = next((s for s in self.model.selection_mods if s["name"] == self.var.get()), None)
        if sm:
            sm_label = sm.get("label", sm.get("name", ""))
            self.app.run_apply(apply_selection_mod, self.app.output_root, sm,
                               tag="selection_mod.apply",
                               label=t_pair_lang("Apply Selection Mod: %s",
                                                 (sm_label,), (t(sm_label),)))


# --------------------------------------------------------------------------- #
# Selection Mod preview: icon grid (no text labels)
# --------------------------------------------------------------------------- #
def _render_mod_grid(items, icon_size=64, gap_x=26,
                     pad=14, bg=(16,18,22)):
    """Render selection-mod icons in osu!'s standard row layout.

    `items`: list of (mod_name_key, PIL_Image RGBA) where mod_name_key matches
    the keys in ROWS below.
    """
    ROWS = [
        ["easy",       "nofail",     "halftime"],            # Row 1
        ["hardrock",   "suddendeath","doubletime","fadein","flashlight"],  # Row 2
        ["keycoop",    "mirror",     "random",
         "autoplay",   "scorev2"],                          # Row 3 (5 icons)
    ]

    lookup = {name: im for name, im in items}
    placed = []
    for ri, names in enumerate(ROWS):
        for ci, key in enumerate(names):
            if key in lookup:
                placed.append((ri, ci, lookup[key]))
    if not placed:
        return None

    n_cols = max(ci + 1 for _, ci, _ in placed)
    W = pad * 2 + n_cols * icon_size + (n_cols - 1) * gap_x
    n_rows = max(ri + 1 for ri, _, _ in placed)
    gap_y = 6
    H = pad * 2 + n_rows * (icon_size + gap_y) - gap_y

    canvas = Image.new("RGBA", (W, H), bg)
    for ri, ci, im in placed:
        x0 = pad + ci * (icon_size + gap_x)
        y0 = pad + ri * (icon_size + gap_y)
        canvas.alpha_composite(im.resize((icon_size, icon_size), Image.LANCZOS), (x0, y0))
    return canvas


# --------------------------------------------------------------------------- #
# Self-test
# --------------------------------------------------------------------------- #
def selftest(model, root, presets_dir=None):
    print("=== SELF TEST ===")
    print(f"skin root: {root}")
    print(f"column widths : {[c['name'] for c in model.columnwidths]}")
    print(f"palettes     : {model.palettes}")
    print(f"schemes      : {len(model.schemes)}")
    for pal in model.palettes:
        taps = [s.name for s in model.tap_schemes(pal)]
        lns = [s.name for s in model.ln_schemes(pal)]
        print(f"  [{pal}] tap={taps}")
        print(f"  [{pal}] ln ={lns}")
    print(f"score-percent: {[s['name'] for s in model.score_percent]}")
    print(f"selection-mod: {[s['name'] for s in model.selection_mods]}")

    print("\n-- dry-run apply plans --")
    # pick a tap and an ln from first palette
    pal = model.palettes[0] if model.palettes else None
    tap = model.tap_schemes(pal)[0] if (pal and model.tap_schemes(pal)) else None
    ln = model.ln_schemes(pal)[0] if (pal and model.ln_schemes(pal)) else None
    if tap:
        info = apply_scheme(root, tap, dry_run=True)
        print(f"tap {tap.palette}/{tap.name}: delete={info['deleted']}")
    if ln:
        info = apply_scheme(root, ln, dry_run=True)
        print(f"ln  {ln.palette}/{ln.name}: delete={info['deleted']}")
        print(f"   has_anim={ln.has_anim} has_head={ln.has_head}")
    # o2jam detection
    for s in model.schemes:
        if "o2jam" in s.name.lower() and s.has_anim:
            info = apply_scheme(root, s, dry_run=True)
            print(f"o2jam {s.palette}/{s.name}: delete count={len(info['deleted'])} "
                  f"(should include L-0..11 frames)")
    cw = model.columnwidths[0] if model.columnwidths else None
    if cw:
        print("columnwidth dry-run:", apply_columnwidth(root, cw, dry_run=True))
    sp = model.score_percent[0] if model.score_percent else None
    if sp:
        print("score-percent dry-run:", apply_score_percent(root, sp, dry_run=True))
    sm = model.selection_mods[0] if model.selection_mods else None
    if sm:
        print("selection-mod dry-run:", apply_selection_mod(root, sm, dry_run=True))

    print("\n-- sticky-head conflict detection --")
    # build lightweight stub schemes to exercise the pure predicates headlessly
    def stub(name, stype, has_head):
        class _S:
            pass
        s = _S()
        s.palette = "P"; s.name = name; s.type = stype; s.has_head = has_head
        return s
    sticky = stub("classic", "ln", True)
    nonsticky = stub("line", "ln", False)
    tapstub = stub("light", "note", True)

    assert is_sticky_ln(sticky) is True
    assert is_sticky_ln(nonsticky) is False
    assert is_sticky_ln(tapstub) is False

    # Case 1: sticky head active, tap applied -> warn
    assert tap_over_sticky_warn(sticky, tap_since_ln=False) is True
    # Case 1: sticky head already replaced by a tap -> no warn
    assert tap_over_sticky_warn(sticky, tap_since_ln=True) is False
    # Case 1: no sticky head -> no warn
    assert tap_over_sticky_warn(nonsticky, tap_since_ln=False) is False

    # Case 2 (only sticky->non-sticky warns):
    assert ln_switch_warn(sticky, nonsticky, tap_since_ln=False) is True     # sticky->non-sticky
    assert ln_switch_warn(sticky, nonsticky, tap_since_ln=True) is False      # head replaced
    assert ln_switch_warn(sticky, sticky, tap_since_ln=False) is False        # sticky->sticky
    assert ln_switch_warn(nonsticky, nonsticky, tap_since_ln=False) is False  # non->non
    assert ln_switch_warn(nonsticky, sticky, tap_since_ln=False) is False     # non->sticky
    print("sticky-head predicates OK")

    # exclude_heads: dry-run must not list head files in written set
    if ln and ln.has_head:
        info = apply_scheme(root, ln, dry_run=True, exclude_heads=True)
        heads_written = [n for n in info["written"] if n in HEADS]
        assert not heads_written, f"exclude_heads leaked heads: {heads_written}"
        print(f"exclude_heads OK (written={len(info['written'])}, heads excluded)")

    # -- preset library round-trip (save / load / summary / delete) --
    print("\n-- preset library --")
    test_dir = presets_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                           "presets_selftest")
    os.makedirs(test_dir, exist_ok=True)
    before = len(load_presets(test_dir))
    notes = None
    if tap or ln:
        notes = {"palette": pal,
                 "tap": tap.name if tap else None,
                 "ln": ln.name if ln else None}
    root_ini = os.path.join(root, "skin.ini")
    cw_ini = root_ini if os.path.isfile(root_ini) else None
    meta = save_preset(test_dir, "SELFTEST preset", notes, cw_ini,
                       sp["name"] if sp else None, sm["name"] if sm else None, None,
                       desc="夜光配色")
    print(f"saved preset id={meta['id']} name={meta['name']}")
    loaded = load_presets(test_dir)
    got = next((m for m in loaded if m["id"] == meta["id"]), None)
    assert got is not None, "saved preset not found on reload"
    assert got.get("desc") == "夜光配色", "desc not stored/loaded"
    print("summary:\n" + "\n".join("  " + l for l in preset_summary(got).splitlines()))
    if cw_ini:
        assert os.path.isfile(os.path.join(got["dir"], PRESET_INI)), "cw snapshot missing"

    # edit_preset: rename + change desc, keep notes & columnwidth, drop
    # score_percent, keep selection_mod, keep cover -> option-B semantics.
    edited = edit_preset(test_dir, meta["id"], "Renamed", "改了备注",
                         notes, "keep", None,
                         None, sm["name"] if sm else None, None)
    eg = next((m for m in load_presets(test_dir) if m["id"] == meta["id"]), None)
    assert eg["name"] == "Renamed", "name not updated"
    assert eg["desc"] == "改了备注", "desc not updated"
    assert eg.get("notes") == notes, "notes changed unexpectedly"
    assert eg.get("score_percent") is None, "score_percent not dropped"
    assert eg.get("columnwidth") == got.get("columnwidth"), "columnwidth changed"
    assert eg.get("selection_mod") == got.get("selection_mod"), "selection_mod changed"
    print("edit_preset OK (name/desc updated, score_percent dropped, rest kept)")

    assert delete_preset(test_dir, meta["id"]), "delete failed"
    assert len(load_presets(test_dir)) == before, "preset count not restored after delete"
    # tidy up the throwaway folder if we created it here
    if presets_dir is None:
        shutil.rmtree(test_dir, ignore_errors=True)
    print("preset round-trip OK")

    print("\nSELF TEST OK")


# --------------------------------------------------------------------------- #
# Skin Editor tab (experimental): live preview + parameter panel
# --------------------------------------------------------------------------- #
# ---- Tweaks tab: combo / mania hit texture adjustments --------------------- #
class TweaksTab(ttk.Frame):
    """Combo 数字（一组）与 mania hit 贴图（逐个）：颜色（乘色）/ 透明度 / 缩放。

    Combo 的普通图与 @2x 图使用同一个缩放值（不再单独调 @2x）。
    应用会覆盖根目录文件（源 = Custom/orig 出厂快照，保证幂等）；可还原为默认。
    """

    def __init__(self, parent, model, app, note_parent=None):
        super().__init__(parent)
        self.model = model
        self.app = app
        self._note_external = note_parent is not None
        self._designer = None
        self._busy = True
        self._imgs = {}
        self._preview_after = None
        self._preview_templates = {}
        self._tp = self._load_params()
        # 草稿（本次运行内暂存，只有点该子页签的「应用」才写入皮肤；关程序即丢）
        self._hit_drafts = {k: dict(v) for k, v in self._tp["hit"].items()}
        raw_tw = _tw.load_tweaks(app.output_root)
        self._had_combo_apply = bool(raw_tw.get("combo"))
        self._had_hit_keys = set((raw_tw.get("hit") or {}).keys())
        self._note_controls = {}
        self._note_defaults = {}
        self._note_applied = set()
        self._note_cell = "1"
        self._note_ratio = 2.0
        self._n_lock = tk.BooleanVar(value=True)
        self._n_width = tk.DoubleVar(value=100.0)
        self._n_height = tk.DoubleVar(value=50.0)
        self._n_radius = tk.DoubleVar(value=0.0)
        self._n_opacity = tk.DoubleVar(value=100.0)
        self._n_rgb = [255, 255, 255]
        self._judge_var = tk.StringVar(value="line")
        self._sl_opacity = tk.DoubleVar(value=50.0)
        self._sl_colors = None
        self._sl_swatches = {}
        self._sl_opacity_sc = None

        tk.Label(self, text=t("Texture tweaks"), font=("Segoe UI", 14, "bold")).pack(
            anchor="w", padx=12, pady=(8, 2))
        WrappingLabel(self, text=t("Six sections on one page: Score Percent, Selection Mod, Judgement line style, "
                                   "Stage light, Combo and Hit. Scroll as needed; each block has its own Apply "
                                   "button and writes only when you click it."), fg="#555").pack(fill="x", padx=12)

        # 五个板块直接纵向堆叠在同一个可滚动页里（不再有子标签）
        self._scroll_wrap = tk.Frame(self)
        self._scroll_wrap.pack(fill="both", expand=True, padx=8, pady=(4, 0))
        self._scroll = tk.Canvas(self._scroll_wrap, highlightthickness=0, borderwidth=0)
        self._vbar = ttk.Scrollbar(self._scroll_wrap, orient="vertical", command=self._scroll.yview)
        self._vbar.pack(side="right", fill="y")
        self._scroll.pack(side="left", fill="both", expand=True)
        self._page_scroll = AutoHideScrollbar(self._vbar)
        self._scroll.configure(yscrollcommand=self._page_scroll.set)
        self._content = tk.Frame(self._scroll)
        self._content_win = self._scroll.create_window((0, 0), window=self._content, anchor="nw")
        self._content.bind("<Configure>", lambda e: self._scroll.configure(scrollregion=self._scroll.bbox("all")))
        self._scroll.bind("<Configure>", lambda e: self._scroll.itemconfigure(self._content_win, width=e.width))

        # 顶部两块（百分比 / 选择模组）由 App 在构造后装进这里；其下顺序为判定线、Combo、Hit
        self._top_host = tk.Frame(self._content)
        self._top_host.pack(fill="x")
        t_judge = tk.Frame(self._content)
        t_stage = tk.Frame(self._content)
        t_combo = tk.Frame(self._content)
        t_hit = tk.Frame(self._content)
        t_judge.pack(fill="x")
        t_stage.pack(fill="x")
        t_combo.pack(fill="x")
        t_hit.pack(fill="x")

        # ---------------- Combo ----------------
        lf_c = tk.LabelFrame(t_combo, text=t("Combo numbers (one group)"))
        lf_c.pack(fill="x", padx=8, pady=8)
        self._c_rgb = [255, 255, 255]
        self._c_alpha = tk.DoubleVar(value=100.0)
        self._c_scale = tk.DoubleVar(value=100.0)
        self._build_color_inputs(lf_c, "combo", self._c_rgb)
        row = tk.Frame(lf_c)
        row.pack(fill="x", padx=6, pady=(4, 0))
        tk.Label(row, text=t("Opacity:")).pack(side="left")
        self._pct_scale(row, self._c_alpha, lambda: self._refresh("combo"), 0, 100, 130)
        tk.Label(row, text=t("Scale:")).pack(side="left", padx=(8, 0))
        self._pct_scale(row, self._c_scale, lambda: self._refresh("combo"), 10, 300, 150)
        prev = tk.Frame(lf_c)
        prev.pack(fill="x", padx=6, pady=(4, 8))
        self._c_prev = tk.Label(prev, bg="#181a20")
        self._c_prev.pack(side="left")
        self._c_status = tk.Label(prev, text="", fg="#666", font=("Segoe UI", 8))
        self._c_status.pack(side="left", padx=(10, 0))

        # ---------------- Hit ----------------
        lf_h = tk.LabelFrame(t_hit, text=t("Mania hit textures (per image)"))
        lf_h.pack(fill="x", padx=8, pady=8)
        top = tk.Frame(lf_h)
        top.pack(fill="x", padx=6, pady=(4, 0))
        tk.Label(top, text=t("Hit image:")).pack(side="left")
        self._h_key = tk.StringVar(value="300")
        self._h_keys = list(_tw.HIT_FILES.keys())
        ttk.Combobox(top, textvariable=self._h_key, values=self._h_keys, width=6,
                     state="readonly").pack(side="left", padx=(4, 0))
        self._h_key.trace_add("write", lambda *a: self._on_hit_key())
        self._h_rgb = [255, 255, 255]
        self._h_alpha = tk.DoubleVar(value=100.0)
        self._h_scale = tk.DoubleVar(value=100.0)
        self._build_color_inputs(lf_h, "hit", self._h_rgb)
        row = tk.Frame(lf_h)
        row.pack(fill="x", padx=6, pady=(4, 0))
        tk.Label(row, text=t("Opacity:")).pack(side="left")
        self._pct_scale(row, self._h_alpha, lambda: self._refresh("hit"), 0, 100, 130)
        tk.Label(row, text=t("Scale:")).pack(side="left", padx=(8, 0))
        self._pct_scale(row, self._h_scale, lambda: self._refresh("hit"), 10, 300, 150)
        prev = tk.Frame(lf_h)
        prev.pack(fill="x", padx=6, pady=(4, 8))
        self._h_prev = tk.Label(prev, bg="#181a20")
        self._h_prev.pack(side="left")
        self._h_status = tk.Label(prev, text="", fg="#666", font=("Segoe UI", 8))
        self._h_status.pack(side="left", padx=(10, 0))

        if note_parent is None:
            # 非编辑器兜底环境：没有 Note 设计子标签，不构建自定义 Note 的可见控件
            self._note_hidden = None
        else:
            self._build_note_ui(note_parent)
        judge_lf = self._build_judge_ui(t_judge)
        stage_lf = self._build_stage_light_ui(t_stage)
        # 操作按钮放进各自板块的框内；判定线只有两个选项，不再需要“恢复默认”
        self._add_block_actions(judge_lf, self.apply_judge, None)
        self._add_block_actions(stage_lf, self.apply_stage_light, None)
        self._add_block_actions(lf_c, self.apply_combo, self.restore_combo)
        self._add_block_actions(lf_h, self.apply_hit, self.restore_hit)
        self._bind_scroll_wheel(self._content)
        self._scroll.bind("<MouseWheel>", self._on_scroll_wheel)

        self._busy = False
        sl_mode = current_judge_style(self.app.output_root)
        if sl_mode == "ring" or _sl.get_saved_opacity(self.app.output_root) is None or _sl.applied_colours_need_sync(self.app.output_root):
            try:
                with self.app.change("tweaks.stage_light.ring_sync",
                                     t_pair("Set stage light opacity")):
                    _sl.sync_for_judge_mode(self.app.output_root, sl_mode)
            except Exception:
                pass
        self._load_controls()
        self._on_hit_key()
        self._refresh("combo")
        self._refresh("hit")
        if self._note_external:
            self._load_note_controls()
        self._load_judge()

    def add_top_panel(self, panel_cls, title):
        """把原一级页（百分比 / 选择模组）作为顶部板块装进同一滚动页；外观与下方三个 LabelFrame 统一。"""
        holder = tk.LabelFrame(self._top_host, text=title)
        holder.pack(fill="x", padx=8, pady=(8, 0))
        panel = panel_cls(holder, self.model, self.app, show_title=False)
        panel.pack(fill="both", expand=True)
        self._bind_scroll_wheel(holder)
        return panel

    def _bind_scroll_wheel(self, widget):
        try:
            widget.bind("<MouseWheel>", self._on_scroll_wheel, add="+")
        except Exception:
            pass
        for child in widget.winfo_children():
            if child.winfo_class() in ("TCombobox", "TSpinbox"):
                continue
            self._bind_scroll_wheel(child)

    def _add_block_actions(self, parent, apply_cmd, restore_cmd=None):
        row = tk.Frame(parent)
        row.pack(fill="x", padx=6, pady=(0, 8))
        if restore_cmd is not None:
            tk.Button(row, text=t("Restore defaults"), command=restore_cmd,
                      bg="#b23b3b", fg="white", padx=10).pack(side="right")
        tk.Button(row, text=t("Apply"), command=apply_cmd, bg="#2e7d32", fg="white",
                  padx=16, font=("Segoe UI", 10, "bold")).pack(side="right", padx=(0, 8))

    def _on_scroll_wheel(self, event):
        try:
            d = event.delta
            self._scroll.yview_scroll(-1 if d > 0 else 1, "units")
        except Exception:
            pass

    # -- 自定义 Note 九宫格 / 判定线样式（Tweaks 页） ----------------------- #
    def _build_note_ui(self, parent):
        """自定义 Note 设计：素材九格(顶) → ② 形状 → ① 配色 → 保存；与预设页的 ①② 叫法一致。"""
        d = getattr(getattr(self.app, "tab_notes", None), "designer", None)
        if d is None:
            return

        # ---------------- 素材：九格 ----------------
        top_row = tk.Frame(parent)
        top_row.pack(fill="x", padx=8, pady=(4, 3))
        mat = tk.LabelFrame(top_row, text=t("Source grid — nine cells (pick a cell to edit)"))
        mat.pack(side="left", anchor="n", fill="x", expand=True)
        grid = tk.Frame(mat)
        grid.pack(anchor="w", padx=8, pady=(3, 0))
        tk.Label(grid, text="", width=7).grid(row=0, column=0)
        for ci, lab in enumerate(("1", "2", "S")):
            tk.Label(grid, text=lab, font=("Segoe UI", 9, "bold")).grid(row=0, column=ci + 1, padx=2, pady=(0, 2))
        row_labels = (t("Tap"), t("LN head"), t("LN body"))
        self._note_btns = {}
        for ri, row_t in enumerate(_nc.GRID_ROWS):
            tk.Label(grid, text=row_labels[ri], anchor="w").grid(row=ri + 1, column=0, sticky="w", padx=(0, 4))
            for ci, target in enumerate(row_t):
                b = tk.Button(grid, text=_nc.TARGET_LABELS[target], width=9,
                              command=lambda tg=target: self._note_select_cell(tg))
                b.grid(row=ri + 1, column=ci + 1, padx=2, pady=2, sticky="ew")
                self._note_btns[target] = b
        lnbase_cell = tk.Frame(grid)
        lnbase_cell.grid(row=3, column=4, sticky="w", padx=(16, 0))
        tk.Label(lnbase_cell, text=t("LN base:")).pack(side="left")
        self._n_ln_base_cb = ttk.Combobox(lnbase_cell, textvariable=d.ln_base, values=_ns.LN_BASE_CHOICES,
                                          width=14, state="readonly")
        self._n_ln_base_cb.pack(side="left", padx=(4, 0))
        self._n_hint = WrappingLabel(mat, text="", fg="#555")
        self._n_hint.pack(fill="x", padx=8, pady=(2, 3))

        # ---------------- ① 配色：左列 Note 本体/描边，右侧纵向透明度 ----------------
        pal_lf = tk.LabelFrame(parent, text=t("① Palette"))
        pal_lf.pack(fill="x", padx=8, pady=(0, 3))
        pal_cols = tk.Frame(pal_lf)
        pal_cols.pack(fill="x", padx=4, pady=(4, 4))
        left_col = tk.Frame(pal_cols)
        left_col.pack(side="left", anchor="n", fill="x", expand=True)
        body_lf = tk.LabelFrame(left_col, text=t("Note body"))
        body_lf.pack(fill="x", pady=(0, 4))
        self._n_color_wrap = body_lf
        self._build_color_inputs(body_lf, "note", self._n_rgb)
        out_lf = tk.LabelFrame(left_col, text=t("Outline"))
        out_lf.pack(fill="x")
        orow_w = tk.Frame(out_lf)
        orow_w.pack(fill="x", padx=6, pady=(3, 0))
        tk.Label(orow_w, text=t("Width %:")).pack(side="left")
        tk.Entry(orow_w, textvariable=d.outline_pct, width=5).pack(side="left", padx=(2, 6))
        d.outline_width_scale = tk.Scale(
            orow_w, from_=0, to=int(_ns.OUTLINE_PCT_MAX), orient="horizontal", variable=d.outline_pct,
            resolution=1, showvalue=False, length=104, width=10, sliderlength=14,
            highlightthickness=0, takefocus=True)
        d.outline_width_scale.pack(side="left", padx=(0, 6))
        bind_scale_keys(d.outline_width_scale, d.outline_pct, None, 0, int(_ns.OUTLINE_PCT_MAX))
        tk.Label(orow_w, text=t("0 = off")).pack(side="left")
        orow_hex = tk.Frame(out_lf)
        orow_hex.pack(fill="x", padx=6, pady=(3, 0))
        tk.Label(orow_hex, text="Hex:").pack(side="left")
        d.outline_hex_entry = tk.Entry(orow_hex, textvariable=d.outline_hex, width=9)
        d.outline_hex_entry.pack(side="left", padx=(2, 6))
        d.outline_btn = tk.Button(orow_hex, text=t("Pick…"), command=d._pick_outline)
        d.outline_btn.pack(side="left")
        orow_hsl = tk.Frame(out_lf)
        orow_hsl.pack(fill="x", padx=6, pady=(3, 5))
        d.outline_hsl_entries = {}
        d.outline_hsl_scales = {}
        for key in ("h", "s", "l"):
            tk.Label(orow_hsl, text=key.upper()).pack(side="left", padx=(8 if key == "h" else 5, 0))
            entry = tk.Entry(orow_hsl, textvariable=d.outline_hsl[key], width=HSL_ENTRY_WIDTH, justify="right")
            entry.pack(side="left", padx=(1, 0))
            tk.Label(orow_hsl, text="°" if key == "h" else "%").pack(side="left", padx=(1, 0))
            slider = make_hsl_slider(orow_hsl, key, d.outline_hsl[key])
            slider.pack(side="left", padx=(3, 0))
            d.outline_hsl_entries[key] = entry
            d.outline_hsl_scales[key] = slider
        op_lf = tk.LabelFrame(pal_cols, text=t("Opacity"))
        op_lf.pack(side="left", anchor="n", fill="y", padx=(6, 0))
        self._n_opacity_sc = self._pct_scale(op_lf, self._n_opacity,
                                             lambda: self._note_on_scale("opacity"), 0, 100, 130)
        # Palette editing is entered from a right-click on a palette card on the preset page;
        # this page no longer carries a second "Existing palette" selector.

        # ---------------- ② 形状：几何 + LN 底型（在 ① 配色 下方） ----------------
        shape_lf = tk.LabelFrame(parent, text=t("② Shape — geometry and LN base"))
        shape_lf.pack(fill="x", padx=8, pady=(0, 3))
        rows = tk.Frame(shape_lf)
        rows.pack(fill="x", padx=8, pady=(4, 0))
        self._n_w_frame = tk.Frame(rows); self._n_w_frame.pack(side="left")
        tk.Label(self._n_w_frame, text=t("Width:")).pack(side="left")
        self._n_width_sc = self._pct_scale(self._n_w_frame, self._n_width,
                                           lambda: self._note_on_scale("width"), 0, 100, 110)
        self._n_h_frame = tk.Frame(rows); self._n_h_frame.pack(side="left", padx=(8, 0))
        tk.Label(self._n_h_frame, text=t("Height:")).pack(side="left")
        self._n_height_sc = self._pct_scale(self._n_h_frame, self._n_height,
                                            lambda: self._note_on_scale("height"), 0, 100, 110)
        self._n_r_frame = tk.Frame(rows); self._n_r_frame.pack(side="left", padx=(8, 0))
        tk.Label(self._n_r_frame, text=t("Corner radius:")).pack(side="left")
        self._n_radius_sc = self._pct_scale(self._n_r_frame, self._n_radius,
                                            lambda: self._note_on_scale("radius"), 0, 100, 100)
        shape_row2 = tk.Frame(shape_lf)
        shape_row2.pack(fill="x", padx=8, pady=(2, 0))
        self._n_lock_frame = tk.Frame(shape_row2); self._n_lock_frame.pack(side="left")
        self._n_lock_cb = tk.Checkbutton(self._n_lock_frame, text=t("Lock aspect (visible W:H)"),
                                         variable=self._n_lock, command=self._note_on_lock)
        self._n_lock_cb.pack(side="left")
        if hasattr(d, "build_percy_panel"):
            percy_host = tk.Frame(parent)
            percy_host.pack(fill="x")
            d.build_percy_panel(percy_host)
        # ---------------- 保存：保存配色 / 保存形状 ----------------
        save_lf = tk.LabelFrame(parent, text=t("Save"))
        save_lf.pack(fill="x", padx=8, pady=(1, 6))
        srow = tk.Frame(save_lf)
        srow.pack(fill="x", padx=6, pady=(4, 2))
        # 两个按钮放在同尺寸容器内用 place 填满：Button 与 Menubutton 原生高度/边框不同，这样保证外观完全同大
        pal_slot = tk.Frame(srow, width=116, height=30)
        pal_slot.pack_propagate(False); pal_slot.pack(side="left")
        tk.Button(pal_slot, text=t("Save palette"), command=d.import_palette,
                  bg="#2e7d32", fg="white", activebackground="#1b5e20", activeforeground="white",
                  font=("Segoe UI", 9, "bold"), padx=10, pady=2, anchor="center",
                  relief="raised", bd=2).place(x=0, y=0, relwidth=1, relheight=1)
        shape_slot = tk.Frame(srow, width=116, height=30)
        shape_slot.pack_propagate(False); shape_slot.pack(side="left", padx=(6, 0))
        shape_menu = tk.Menubutton(shape_slot, text=t("Save shape") + " ▾", indicatoron=0,
                                   relief="raised", bd=2, bg="#2e7d32", fg="white",
                                   activebackground="#1b5e20", activeforeground="white",
                                   font=("Segoe UI", 9, "bold"), padx=10, pady=2,
                                   anchor="center")
        sm = tk.Menu(shape_menu, tearoff=0)
        sm.add_command(label=t("Save Tap shape only"), command=lambda: d.import_shape("tap"))
        sm.add_command(label=t("Save LN shape only"), command=lambda: d.import_shape("ln"))
        shape_menu.configure(menu=sm)
        shape_menu.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Checkbutton(srow, text=t("Store Note H in the LN shape"), variable=d.save_h_ln,
                       command=d._refresh_preview).pack(side="left", padx=(10, 0))
        d.save_hint_var = tk.StringVar(value=t("Default: Note H is saved to the Tap shape. Tick the box to include H when saving an LN shape."))
        WrappingLabel(save_lf, textvariable=d.save_hint_var, fg="#555", font=("Segoe UI", 8)).pack(
            fill="x", padx=8, pady=(0, 4))

    def _build_judge_ui(self, parent):
        lf = tk.LabelFrame(parent, text=t("Judgement line style"))
        lf.pack(fill="x", padx=8, pady=8)
        WrappingLabel(lf, text=t("Line style: the default horizontal mania-stage-hint. Outline style: a ring/frame around each "
                                  "column's current tap silhouette (per column; LN heads are not followed). "
                                  "Click Apply on this tab to commit."), fg="#555").pack(fill="x", padx=6, pady=(4, 2))
        row = tk.Frame(lf)
        row.pack(fill="x", padx=6, pady=(2, 2))
        self._judge_line_rb = tk.Radiobutton(row, text=t("Line judgement line style"), value="line",
                                             variable=self._judge_var, command=self._judge_on_change)
        self._judge_line_rb.pack(side="left")
        self._judge_ring_rb = tk.Radiobutton(row, text=t("Outline judgement line style"), value="ring",
                                             variable=self._judge_var, command=self._judge_on_change)
        self._judge_ring_rb.pack(side="left", padx=(14, 0))
        self._judge_hint = WrappingLabel(lf, text="")
        self._judge_hint.pack(fill="x", padx=6, pady=(0, 6))
        return lf

    def _build_stage_light_ui(self, parent):
        lf = tk.LabelFrame(parent, text=t("Stage light"))
        lf.pack(fill="x", padx=8, pady=8)
        WrappingLabel(lf, text=t("Line judgement line style only. Colour is detected automatically from the currently applied Tap colours "
                                  "(1 / 2 / S; LN H colours are not used). Opacity applies to all columns together. "
                                  "Ring style hides the stage light automatically. Per-column colours stay editable in the .ini editor."),
                      fg="#555").pack(fill="x", padx=6, pady=(4, 2))
        crow = tk.Frame(lf)
        crow.pack(fill="x", padx=6, pady=(0, 0))
        tk.Label(crow, text=t("Tap colours:")).pack(side="left")
        for typ in ("1", "2", "S"):
            lab = tk.Label(crow, text="", font=("Segoe UI", 9), padx=4)
            lab.pack(side="left", padx=(6, 0))
            self._sl_swatches[typ] = lab
        row = tk.Frame(lf)
        row.pack(fill="x", padx=6, pady=(4, 0))
        tk.Label(row, text=t("Opacity:")).pack(side="left")
        self._sl_opacity_sc = self._pct_scale(row, self._sl_opacity, self._stage_draft_changed, 0, 100, 130)
        self._sl_mode_hint = WrappingLabel(lf, text="", fg="#555")
        self._sl_mode_hint.pack(fill="x", padx=6, pady=(2, 0))
        return lf

    def _load_stage_light(self):
        if self._sl_opacity_sc is None:
            return
        root = self.app.output_root
        mode = current_judge_style(root)
        saved = _sl.get_saved_opacity(root)
        prev = self._busy
        self._busy = True
        try:
            if mode == "ring":
                self._sl_opacity.set(0.0)
                self._sl_opacity_sc.configure(state="disabled")
                self._sl_mode_hint.configure(
                    text=t("Current: ring judgement line — stage light hidden automatically (opacity 0%)"),
                    fg="#a15c00")
            else:
                op = saved if saved is not None else _sl.DEFAULT_OPACITY
                self._sl_opacity.set(round(float(op) * 100.0, 1))
                self._sl_opacity_sc.configure(state="normal")
                self._sl_mode_hint.configure(
                    text=t("Current: line judgement line — stage light active"), fg="#555555")
        finally:
            self._busy = prev
        colors = self._stage_tap_colors()
        self._sl_colors = colors
        for typ in ("1", "2", "S"):
            lab = self._sl_swatches.get(typ)
            if lab is None:
                continue
            if colors and colors.get(typ):
                r, g, b = colors[typ]
                bg = "#%02x%02x%02x" % (r, g, b)
                fg = "#000000" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"
                lab.configure(text="note %s  #%02x%02x%02x" % (typ, r, g, b), bg=bg, fg=fg)
            else:
                lab.configure(text="note %s  —" % typ, bg="#eeeeee", fg="#666666")

    def _stage_tap_colors(self):
        root = self.app.output_root
        # Applied Note Studio colours first; legacy/fixed skins have no applied
        # id and must use their real active ini colours, never an un-applied draft.
        return _sl.current_tap_colors(root) or _sl.colors_from_active_ini(root)

    def apply_stage_light(self):
        root = self.app.output_root
        colors = self._stage_tap_colors()
        if not colors:
            messagebox.showwarning(
                t("Stage light"),
                t("No applied Tap palette was found. Apply a note palette first."), parent=self)
            return False
        mode = current_judge_style(root)
        if mode == "ring":
            desired = _sl.get_saved_opacity(root)
            if desired is None:
                desired = _sl.DEFAULT_OPACITY
            effective = 0.0
        else:
            try:
                desired = max(0.0, min(1.0, float(self._sl_opacity.get()) / 100.0))
            except (TypeError, ValueError, tk.TclError):
                desired = 1.0
            effective = desired

        def op(r, dry_run=False):
            res = _sl.apply_stage_light(r, effective, colors, mode=mode, dry_run=dry_run)
            if not dry_run:
                _sl.save_opacity(r, desired)
            return res

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.stage_light.apply",
                                         label=t_pair("Apply stage light"),
                                         sync_on_error=False)
        if infos is None:
            return False
        self._sl_colors = colors
        self._load_stage_light()
        self._reload_preview()
        if mode == "ring":
            self.app.set_status(t("Stage light applied: ring judgement line hides it automatically (opacity 0%)."))
        else:
            self.app.set_status(t("Stage light applied: Tap colours, opacity %d%%.") % int(round(desired * 100)))
        return True

    def _load_judge(self):
        cur = current_judge_style(self.app.output_root)
        self._judge_var.set(cur)
        self._judge_hint.configure(text=t("Current: %s") % self._judge_label(self._judge_var.get()))
        self._note_preview_refresh()
        if getattr(self, "_sl_opacity_sc", None) is not None:
            self._load_stage_light()

    @staticmethod
    def _judge_label(mode):
        return t("Outline judgement line style") if mode == "ring" else t("Line judgement line style")

    def _judge_on_change(self):
        if self._busy:
            return
        self._judge_hint.configure(text=t("Pending: %s (click Apply)") % self._judge_label(self._judge_var.get()))
        self._note_preview_refresh()

    def _load_note_controls(self):
        root = self.app.output_root
        controls, defaults, state = _nc.load_controls(root)
        self._note_controls = {k: dict(v) for k, v in controls.items()}
        self._note_defaults = {k: dict(v) for k, v in defaults.items()}
        self._note_applied = set(state.get("applied", {}).keys())
        self._note_applied_params = {k: dict((v or {}).get("params") or {})
                                     for k, v in state.get("applied", {}).items()}
        if self._note_cell not in _nc.ALL_TARGETS:
            self._note_cell = "1"
        self._note_sync_widgets()

    def _note_kind(self):
        return _nc.target_kind(self._note_cell)

    def _note_commit(self, refresh_hint=True):
        tgt = self._note_cell
        p = dict(self._note_controls.get(tgt) or self._note_defaults.get(tgt) or {})
        try:
            p["color"] = _tw.rgb_to_hex(self._n_rgb)
            p["width"] = float(self._n_width.get())
            p["opacity"] = float(self._n_opacity.get())
            if self._note_kind() != "body":
                p["height"] = float(self._n_height.get())
                p["radius"] = float(self._n_radius.get())
        except Exception:
            pass
        self._note_controls[tgt] = _nc.normalize_params(tgt, p)
        if refresh_hint:
            self._note_update_hint()

    def _note_sync_widgets(self):
        tgt = self._note_cell
        p = self._note_controls.get(tgt) or self._note_defaults.get(tgt) or {}
        body = self._note_kind() == "body"
        prev = self._busy
        self._busy = True
        try:
            self._n_rgb[:] = list(_tw.hex_to_rgb(p.get("color", "#ffffff")))
            self._n_width.set(float(p.get("width", 100.0)))
            self._n_height.set(float(p.get("height", 50.0)))
            self._n_radius.set(float(p.get("radius", 0.0)))
            self._n_opacity.set(float(p.get("opacity", 100.0)))
            if not body:
                try:
                    hh = float(p.get("height", 50.0))
                    self._note_ratio = (float(p.get("width", 100.0)) / hh) if hh > 1e-6 else 2.0
                except Exception:
                    self._note_ratio = 2.0
            self._sync_inputs("note")
            if body:
                self._n_h_frame.pack_forget()
                self._n_r_frame.pack_forget()
                self._n_lock_frame.pack_forget()
            else:
                if not self._n_h_frame.winfo_manager():
                    self._n_h_frame.pack(side="left", padx=(8, 0), after=self._n_w_frame)
                if not self._n_r_frame.winfo_manager():
                    self._n_r_frame.pack(side="left", padx=(8, 0), after=self._n_h_frame)
                if not self._n_lock_frame.winfo_manager():
                    # 锁定宽高比控件在 ② 形状 的第二行，与 _n_r_frame 不同父容器
                    self._n_lock_frame.pack(side="left", padx=(8, 0))
        finally:
            self._busy = prev
        self._note_mark_cells()
        self._note_preview_refresh()

    def _note_mark_cells(self):
        for tgt, btn in self._note_btns.items():
            mark = "● " if tgt in self._note_applied else ""
            btn.configure(text=mark + _nc.TARGET_LABELS[tgt])
            if tgt == self._note_cell:
                btn.configure(bg="#1565c0", fg="white", activebackground="#1565c0", activeforeground="white")
            elif tgt in self._note_applied:
                btn.configure(bg="#e8f5e9", fg="#1b5e20", activebackground="#c8e6c9", activeforeground="#1b5e20")
            else:
                btn.configure(bg="#f2f2f2", fg="black", activebackground="#e0e0e0", activeforeground="black")
        self._note_update_hint()

    def _note_update_hint(self):
        tgt = self._note_cell
        cur = self._note_controls.get(tgt) or self._note_defaults.get(tgt) or {}
        default = self._note_defaults.get(tgt) or {}
        cur_n = _nc.normalize_params(tgt, cur)
        if _nc.params_equal(cur_n, default):
            state_txt = t("Unchanged — follows the current Notes look.")
        else:
            state_txt = t("Draft changed — click “Save palette” or “Save shape” below to save.")
        self._n_hint.configure(text=t("Cell: %s — %s") % (_nc.TARGET_LABELS[tgt], state_txt))

    def _note_select_cell(self, tgt):
        if self._busy or tgt == self._note_cell:
            return
        self._note_commit(refresh_hint=False)
        designer = getattr(getattr(self.app, "tab_notes", None), "designer", None)
        if designer is not None and getattr(designer, "tw", None) is self:
            designer.on_note_cell_changed(self._note_cell, tgt)
        self._note_cell = tgt
        self._note_sync_widgets()
        # 选中的深蓝高亮必须跟着当前格走（之前只在打开页面时标记了首格）
        self._note_mark_cells()

    def _note_on_lock(self):
        if self._busy:
            return
        try:
            w = float(self._n_width.get()); h = float(self._n_height.get())
            if w > 1e-6 and h > 1e-6:
                self._note_ratio = w / h
        except Exception:
            pass

    def _note_on_scale(self, which):
        if self._busy:
            return
        self._busy = True
        try:
            if self._note_kind() != "body" and bool(self._n_lock.get()) and which in ("width", "height"):
                ratio = self._note_ratio if self._note_ratio > 1e-6 else 2.0
                if which == "width":
                    h = max(0.0, min(100.0, float(self._n_width.get()) / ratio))
                    self._n_height.set(round(h, 2))
                else:
                    w = max(0.0, min(100.0, float(self._n_height.get()) * ratio))
                    self._n_width.set(round(w, 2))
        except Exception:
            pass
        finally:
            self._busy = False
        self._note_commit()
        self._note_preview_refresh()

    def _note_preview_refresh(self):
        try:
            self._note_commit(refresh_hint=False)
        except Exception:
            pass
        # 九格草稿预览统一交给 NotesWorkspace 的共用 7K 大预览（4 轨小预览已删除）
        try:
            ws = getattr(self.app, "tab_notes", None)
            if ws is not None and hasattr(ws, "schedule_designer_preview"):
                ws.schedule_designer_preview()
        except Exception:
            pass

    # -- 按子页签应用 / 全局恢复默认（统一走 App.run_apply_batch 快照；失败整批回滚） -- #
    def _collect_hit_edits(self):
        try:
            self._hit_drafts[self._h_key.get()] = self._params("hit")
        except Exception:
            pass

    @staticmethod
    def _default_combo_params():
        return {"color": "#ffffff", "alpha": 0.25, "scale": 100.0}

    @staticmethod
    def _default_hit_params():
        return {"color": "#ffffff", "alpha": 0.75, "scale": 100.0}

    def apply_combo(self):
        """只应用当前 Combo 页的草稿；其他页未应用的草稿保持不动。"""
        root = self.app.output_root
        combo = self._params("combo")
        combo_apply = (not self._is_default_combo(combo)) or self._had_combo_apply

        def op(r, dry_run=False):
            n = _tw.apply_combo(r, combo) if combo_apply else 0
            return {"ok": True, "n": n}

        def inside(infos):
            self._tp["combo"] = dict(combo)
            self._had_combo_apply = not self._is_default_combo(combo)
            self._save_params()

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.combo.apply",
                                         label=t_pair("Apply Combo"), inside=inside,
                                         sync_on_error=False)
        if infos is None:
            return False
        n = (infos[0] or {}).get("n", 0)
        self._c_status.configure(text=(t("Applied: %d file(s)") % n) if n else t("No changes to apply."))
        self._refresh("combo")
        self._reload_preview()
        self.app.set_status(t("Combo applied."))
        return True

    def apply_hit(self):
        """只应用当前 Hit 页的草稿（该页所有已改/已应用的 hit 键一起写入）。"""
        root = self.app.output_root
        self._collect_hit_edits()
        hit_all = {k: dict(v) for k, v in self._hit_drafts.items()}
        hit_keys = [k for k in _tw.HIT_FILES
                    if (not self._is_default_hit(hit_all.get(k))) or k in self._had_hit_keys]

        def op(r, dry_run=False):
            n = 0
            for k in hit_keys:
                n += _tw.apply_hit(r, k, hit_all.get(k) or {})
            return {"ok": True, "n": n}

        def inside(infos):
            self._tp["hit"] = {k: dict(v) for k, v in hit_all.items()}
            self._had_hit_keys = set(k for k in hit_keys if not self._is_default_hit(hit_all.get(k)))
            self._save_params()

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.hit.apply",
                                         label=t_pair("Apply Hit"), inside=inside,
                                         sync_on_error=False)
        if infos is None:
            return False
        n = (infos[0] or {}).get("n", 0)
        self._h_status.configure(text=(t("Applied: %d file(s)") % n) if n else t("No changes to apply."))
        self._refresh("hit")
        self._reload_preview()
        self.app.set_status(t("Hit textures applied."))
        return True

    def apply_note(self):
        """只应用当前自定义 Note 页的九格草稿；其他页未应用的草稿保持不动。"""
        root = self.app.output_root
        self._note_commit(refresh_hint=False)
        controls = {k: dict(v) for k, v in self._note_controls.items()}

        def op(r, dry_run=False):
            inf = _nc.apply_controls(r, controls)
            # 环形判定线依赖每列 tap 轮廓：自定义 Note 改变形状后自动重生成环/框
            # （只更新环图形状，不改判定线样式；失败时 refresh 内部会切回横线）。
            ring_info = refresh_ring_after_change(r) if current_judge_style(r) == "ring" else None
            if isinstance(ring_info, dict) and ring_info.get("auto_line"):
                inf["auto_line"] = True
                inf["ring_error"] = ring_info.get("error") or ""
            inf["ok"] = True
            return inf

        def inside(infos):
            controls2, defaults2, state2 = _nc.load_controls(root)
            self._note_controls = {k: dict(v) for k, v in controls2.items()}
            self._note_defaults = {k: dict(v) for k, v in defaults2.items()}
            self._note_applied = set((state2.get("applied") or {}).keys())
            self._note_applied_params = {k: dict((v or {}).get("params") or {})
                                         for k, v in (state2.get("applied") or {}).items()}
            sync_judge_state(self.app.state, root)

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.note.apply",
                                         label=t_pair("Apply Custom Note"), inside=inside,
                                         sync_on_error=False)
        if infos is None:
            return False
        self._note_sync_widgets()
        self._reload_preview()
        if (infos[0] or {}).get("auto_line"):
            self._load_judge()
            self.app.set_status(t("Ring textures could not be regenerated — judgement line switched back to line mode: %s")
                                % ((infos[0] or {}).get("ring_error") or ""))
        else:
            self.app.set_status(t("Custom Note applied."))
        return True

    def apply_judge(self):
        """只应用当前判定线样式页的选择；其他页未应用的草稿保持不动。"""
        root = self.app.output_root
        judge = self._judge_var.get()
        if judge not in ("line", "ring"):
            judge = "line"

        def op(r, dry_run=False):
            return apply_judge_style(r, judge, dry_run=dry_run)

        def inside(infos):
            sync_judge_state(self.app.state, root)

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.judge.apply",
                                         label=t_pair("Apply judgement line style"), inside=inside,
                                         sync_on_error=False)
        if infos is None:
            return False
        self._load_judge()
        self._reload_preview()
        self.app.set_status(t("Judgement line style applied."))
        return True

    def restore_combo(self):
        """当前 Combo 页：Combo 回默认白色/25%/100%，其他三页及其草稿不动。"""
        root = self.app.output_root
        had_before = bool(self._had_combo_apply or not self._is_default_combo(self._tp.get("combo")))

        def op(r, dry_run=False):
            return {"ok": True, "n": _tw.restore_group(r, "combo")}

        def inside(infos):
            if had_before and not (infos[0] or {}).get("n"):
                return
            self._tp["combo"] = self._default_combo_params()
            self._had_combo_apply = False
            self._save_params()

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.combo.restore",
                                         label=t_pair("Restore Combo"), inside=inside,
                                         sync_on_error=False)
        if infos is None:
            return False
        n = (infos[0] or {}).get("n", 0)
        if had_before and not n:
            self._c_status.configure(text=t("No originals to restore (Custom/orig missing)."))
            self._refresh("combo")
            self._reload_preview()
            self.app.set_status(t("No originals to restore (Custom/orig missing)."))
            return False
        defaults = self._default_combo_params()
        self._c_rgb = list(_tw.hex_to_rgb(defaults["color"]))
        self._c_alpha.set(defaults["alpha"] * 100.0)
        self._c_scale.set(defaults["scale"])
        self._sync_inputs("combo")
        self._c_status.configure(text=(t("Restored %d file(s)") % n) if n else t("Already at defaults."))
        self._refresh("combo")
        self._reload_preview()
        self.app.set_status(t("Combo restored to defaults."))
        return True

    def restore_hit(self):
        """当前 Hit 页：全部 Hit 回出厂并清空本页草稿；Combo / Note / 判定线不动。"""
        root = self.app.output_root
        had_before = bool(self._had_hit_keys)

        def op(r, dry_run=False):
            n = 0
            for k in _tw.HIT_FILES:
                n += _tw.restore_hit(r, k)
            return {"ok": True, "n": n}

        def inside(infos):
            if had_before and not (infos[0] or {}).get("n"):
                return
            self._tp["hit"] = {k: self._default_hit_params() for k in _tw.HIT_FILES}
            self._hit_drafts = {k: self._default_hit_params() for k in _tw.HIT_FILES}
            self._had_hit_keys = set()
            self._save_params()

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.hit.restore",
                                         label=t_pair("Restore Hit"), inside=inside,
                                         sync_on_error=False)
        if infos is None:
            return False
        n = (infos[0] or {}).get("n", 0)
        if had_before and not n:
            self._h_status.configure(text=t("No originals to restore (Custom/orig missing)."))
            self._refresh("hit")
            self._reload_preview()
            self.app.set_status(t("No originals to restore (Custom/orig missing)."))
            return False
        self._load_hit_controls()
        self._h_status.configure(text=(t("Restored %d file(s)") % n) if n else t("Already at defaults."))
        self._refresh("hit")
        self._reload_preview()
        self.app.set_status(t("Hit textures restored to defaults."))
        return True

    def restore_note(self):
        """当前自定义 Note 页：清掉全部自定义 Note 覆盖，九格回默认；其他三页及其草稿不动。"""
        root = self.app.output_root

        def op(r, dry_run=False):
            inf = _nc.revert_all(r)
            ring_info = refresh_ring_after_change(r) if current_judge_style(r) == "ring" else None
            if isinstance(ring_info, dict) and ring_info.get("auto_line"):
                inf["auto_line"] = True
                inf["ring_error"] = ring_info.get("error") or ""
            inf["ok"] = True
            return inf

        def inside(infos):
            controls2, defaults2, state2 = _nc.load_controls(root)
            self._note_controls = {k: dict(v) for k, v in controls2.items()}
            self._note_defaults = {k: dict(v) for k, v in defaults2.items()}
            self._note_applied = set()
            self._note_applied_params = {}
            sync_judge_state(self.app.state, root)

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.note.restore",
                                         label=t_pair("Restore Custom Note defaults"), inside=inside,
                                         sync_on_error=False)
        if infos is None:
            return False
        self._note_sync_widgets()
        self._reload_preview()
        if (infos[0] or {}).get("auto_line"):
            self._load_judge()
            self.app.set_status(t("Ring textures could not be regenerated — judgement line switched back to line mode: %s")
                                % ((infos[0] or {}).get("ring_error") or ""))
        else:
            self.app.set_status(t("Custom Note restored to defaults."))
        return True

    def restore_judge(self):
        """当前判定线样式页：回横线样式并清掉本页待应用选择；其他三页及其草稿不动。"""
        root = self.app.output_root

        def op(r, dry_run=False):
            return apply_judge_style(r, "line", dry_run=dry_run)

        def inside(infos):
            sync_judge_state(self.app.state, root)

        infos = self.app.run_apply_batch([(op, (root,))], tag="tweaks.judge.restore",
                                         label=t_pair("Restore judgement line style defaults"), inside=inside,
                                         sync_on_error=False)
        if infos is None:
            return False
        self._load_judge()
        self._reload_preview()
        self.app.set_status(t("Judgement line style restored to defaults."))
        return True

    # -- 滑块：带 % 数值标签 + 键盘微调 ------------------------------------- #
    def _pct_scale(self, row, var, refresh, lo, hi, length):
        """创建带百分号数值标签的滑块；可聚焦，←/→ 步进 1（按住可连发）。"""
        sc = tk.Scale(row, from_=lo, to=hi, orient="horizontal", variable=var,
                      length=length, takefocus=True, highlightthickness=0,
                      command=lambda *a: refresh())
        sc.pack(side="left")
        lbl = tk.StringVar()
        def upd(*a):
            try:
                lbl.set("%d%%" % int(round(float(var.get()))))
            except (ValueError, tk.TclError):
                pass
        var.trace_add("write", upd)
        upd()
        tk.Label(row, textvariable=lbl, width=5, anchor="w").pack(side="left", padx=(2, 0))
        bind_scale_keys(sc, var, refresh, lo, hi)
        return sc

    # -- 参数 -------------------------------------------------------------- #
    def _load_params(self):
        d = _tw.load_tweaks(self.app.output_root)
        return {"combo": dict({"color": "#ffffff", "alpha": 0.25, "scale": 100.0},
                              **(d.get("combo") or {})),
                "hit": {k: dict({"color": "#ffffff", "alpha": 0.75, "scale": 100.0},
                                **((d.get("hit") or {}).get(k) or {})) for k in _tw.HIT_FILES}}

    @staticmethod
    def _is_default_combo(c):
        if not c:
            return True
        return (str(c.get("color", "#ffffff")).lower() == "#ffffff"
                and abs(float(c.get("alpha", 0.25)) - 0.25) < 1e-4
                and abs(float(c.get("scale", 100.0)) - 100.0) < 1e-2)

    @staticmethod
    def _is_default_hit(h):
        if not h:
            return True
        return (str(h.get("color", "#ffffff")).lower() == "#ffffff"
                and abs(float(h.get("alpha", 0.75)) - 0.75) < 1e-4
                and abs(float(h.get("scale", 100.0)) - 100.0) < 1e-2)

    def _save_params(self):
        d = _tw.load_tweaks(self.app.output_root)
        if self._is_default_combo(self._tp.get("combo")):
            d.pop("combo", None)
        else:
            d["combo"] = self._tp["combo"]
        non_default_hits = {k: v for k, v in (self._tp.get("hit") or {}).items()
                            if not self._is_default_hit(v)}
        if non_default_hits:
            d["hit"] = non_default_hits
        else:
            d.pop("hit", None)
        _tw.save_tweaks(self.app.output_root, d)

    def reload_from_disk(self):
        """Reload combo/hit/note/judge params and previews from output_root."""
        self._tp = self._load_params()
        self._hit_drafts = {k: dict(v) for k, v in self._tp["hit"].items()}
        self._preview_templates.clear()
        raw_tw = _tw.load_tweaks(self.app.output_root)
        self._had_combo_apply = bool(raw_tw.get("combo"))
        self._had_hit_keys = set((raw_tw.get("hit") or {}).keys())
        self._busy = True
        try:
            self._load_controls()
        finally:
            self._busy = False
        self._refresh("combo")
        self._refresh("hit")
        if self._note_external:
            self._load_note_controls()
        self._load_judge()
        d = getattr(getattr(self.app, "tab_notes", None), "designer", None)
        if d is not None and hasattr(d, "sync_percy_controls"):
            try:
                d.sync_percy_controls()
            except Exception:
                pass

    def _load_controls(self):
        c = self._tp["combo"]
        self._c_rgb = list(_tw.hex_to_rgb(c.get("color", "#ffffff")))
        self._c_alpha.set(float(c.get("alpha", 0.25)) * 100.0)
        self._c_scale.set(float(c.get("scale", 100.0)))
        self._sync_inputs("combo")
        self._load_hit_controls()

    def _load_hit_controls(self):
        h = self._hit_drafts.get(self._h_key.get()) or {}
        self._h_rgb = list(_tw.hex_to_rgb(h.get("color", "#ffffff")))
        self._h_alpha.set(float(h.get("alpha", 0.75)) * 100.0)
        self._h_scale.set(float(h.get("scale", 100.0)))
        self._sync_inputs("hit")

    def _on_hit_key(self):
        if self._busy:
            return
        self._load_hit_controls()
        self._refresh("hit")

    # -- 颜色输入（Hex / 取色器 + 百分比 HSL） ------------------------------ #
    def _build_color_inputs(self, parent, prefix, rgb):
        """First row: Hex + picker. Second row: H/S/L percentage entries and sliders."""
        self._ctrls = getattr(self, "_ctrls", {})
        ctl = {"frames": {}, "vars": {}, "scales": {}}
        self._ctrls[prefix] = ctl
        v = ctl["vars"]
        v["hex"] = tk.StringVar(value="#ffffff")
        # 内部 RGB 数值字符串：只用于颜色换算，不显示为输入框
        v["r"] = tk.StringVar(value="255")
        v["g"] = tk.StringVar(value="255")
        v["b"] = tk.StringVar(value="255")
        for key, default in (("h", "0"), ("s", "0"), ("l", "100")):
            v[key] = tk.StringVar(value=default)
        row = tk.Frame(parent)
        row.pack(fill="x", padx=6, pady=(4, 0))
        tk.Label(row, text="Hex:").pack(side="left")
        tk.Entry(row, textvariable=v["hex"], width=9).pack(side="left", padx=(2, 6))
        tk.Button(row, text=t("Pick…"), command=lambda p=prefix: self._pick(p)).pack(side="left")
        hsl_row = tk.Frame(parent)
        hsl_row.pack(fill="x", padx=6, pady=(2, 0))
        for key in ("h", "s", "l"):
            tk.Label(hsl_row, text=key.upper()).pack(side="left", padx=(8 if key == "h" else 5, 0))
            tk.Entry(hsl_row, textvariable=v[key], width=HSL_ENTRY_WIDTH, justify="right").pack(side="left", padx=(1, 0))
            tk.Label(hsl_row, text="°" if key == "h" else "%").pack(side="left", padx=(1, 0))
            slider = make_hsl_slider(hsl_row, key, v[key])
            slider.pack(side="left", padx=(3, 0))
            ctl["scales"][key] = slider
        for key in ("hex", "h", "s", "l"):
            v[key].trace_add("write", lambda *a, p=prefix, k=key: self._on_input(p, k))

    def _rgb(self, prefix):
        if prefix == "combo":
            return self._c_rgb
        if prefix == "hit":
            return self._h_rgb
        return self._n_rgb

    def _sync_inputs(self, prefix):
        rgb = self._rgb(prefix)
        ctl = self._ctrls[prefix]
        prev = self._busy
        self._busy = True
        try:
            v = ctl["vars"]
            v["hex"].set(_tw.rgb_to_hex(rgb))
            v["r"].set(str(rgb[0])); v["g"].set(str(rgb[1])); v["b"].set(str(rgb[2]))
            h, s, l = _tw.rgb_to_hsl(rgb)
            v["h"].set(_hue_deg_text(h))
            v["s"].set(_hsl_pct_text(s))
            v["l"].set(_hsl_pct_text(l))
        finally:
            self._busy = prev

    def _on_input(self, prefix, which=None):
        if self._busy:
            return
        v = self._ctrls[prefix]["vars"]
        rgb = self._rgb(prefix)
        try:
            if which == "hex":
                if not _valid_hex_color(v["hex"].get()):
                    return
                rgb[:] = list(_tw.hex_to_rgb(v["hex"].get()))
            elif which in ("h", "s", "l"):
                hp = float(v["h"].get() or 0)
                sv = float(v["s"].get() or 0)
                lv = float(v["l"].get() or 0)
                # H is hue angle 0–360°; S/L remain percentages.
                rgb[:] = list(_tw.hsl_to_rgb(hp, sv, lv))
            else:
                return
        except ValueError:
            return
        self._busy = True
        try:
            v["r"].set(str(rgb[0])); v["g"].set(str(rgb[1])); v["b"].set(str(rgb[2]))
            if which == "hex":
                h, s, l = _tw.rgb_to_hsl(rgb)
                v["h"].set(_hue_deg_text(h))
                v["s"].set(_hsl_pct_text(s))
                v["l"].set(_hsl_pct_text(l))
            else:
                v["hex"].set(_tw.rgb_to_hex(rgb))
        finally:
            self._busy = False
        if prefix == "hit":
            try:
                self._hit_drafts[self._h_key.get()] = self._params("hit")
            except Exception:
                pass
        self._refresh(prefix)

    def _pick(self, prefix):
        try:
            from tkinter import colorchooser
            rgb, _h = colorchooser.askcolor(color=_tw.rgb_to_hex(self._rgb(prefix)), parent=self)
        except Exception:
            rgb = None
        if rgb:
            self._rgb(prefix)[:] = [int(round(c)) for c in rgb]
            self._sync_inputs(prefix)
            self._refresh(prefix)

    # -- 预览 -------------------------------------------------------------- #
    def _params(self, prefix):
        rgb = self._rgb(prefix)
        if prefix == "combo":
            return {"color": _tw.rgb_to_hex(rgb), "alpha": float(self._c_alpha.get()) / 100.0,
                    "scale": float(self._c_scale.get())}
        return {"color": _tw.rgb_to_hex(rgb), "alpha": float(self._h_alpha.get()) / 100.0,
                "scale": float(self._h_scale.get())}

    def _refresh(self, prefix):
        if self._busy:
            return
        if prefix == "note":
            self._note_commit(refresh_hint=False)
            self._note_preview_refresh()
            return
        root = self.app.output_root
        params = self._params(prefix)
        if prefix == "hit":
            self._hit_drafts[self._h_key.get()] = params
        im = None
        try:
            if prefix == "combo":
                im = self._combo_preview(root, params)
            else:
                im = _tw.preview_image(root, "hit", _tw.HIT_FILES.get(self._h_key.get()), params)
        except Exception:
            im = None
        self.schedule_preview()
        label = self._c_prev if prefix == "combo" else self._h_prev
        if im is not None:
            if im.height > 90:
                w = max(1, int(round(im.width * 90 / im.height)))
                im = im.resize((w, 90), Image.LANCZOS)
            photo = ImageTk.PhotoImage(im)
            self._imgs[prefix] = photo
            label.configure(image=photo, text="", bg="#181a20")
        else:
            label.configure(image="", text="—", bg="#181a20", fg="#666")

    def schedule_preview(self):
        if self.app._shared_preview_mode != "tweaks":
            return
        old = self._preview_after
        if old:
            try:
                self.after_cancel(old)
            except tk.TclError:
                pass
        self._preview_after = self.after(70, self.refresh_preview)

    def _preview_template(self, key, build):
        cache = self._preview_templates
        if key not in cache:
            value = build()
            cache[key] = value
            while len(cache) > 32:
                cache.pop(next(iter(cache)))
        return cache[key]

    def _preview_asset_overrides(self):
        assets = {}
        root = self.app.output_root
        panel = getattr(self.app, "tab_sp", None)
        if panel is not None:
            variant = next((s for s in self.model.score_percent if s["name"] == panel.var.get()), None)
            skey = ("score", panel.var.get(), panel.get_target_keys())
            im = self._preview_template(skey, lambda: score_percent_draft_image(root, variant, keys=panel.get_target_keys()))
            if im is not None:
                assets["score-percent"] = im
        try:
            combo = self._params("combo")
            prefix = self.app.tab_skin.preview.ini.get("Fonts", "ComboPrefix") or "score"
            ckey = json.dumps(combo, sort_keys=True)
            for ch in sorted(set("129") | set(self.app.tab_skin.preview.combo_text)):
                if ch not in "0123456789":
                    continue
                im = self._preview_template(("combo", ckey, ch),
                                            lambda ch=ch: _tw.preview_image(root, "combo", "combo-%s.png" % ch, combo))
                if im is not None:
                    assets["%s-%s" % (prefix, ch)] = im
            key = self._h_key.get()
            params = self._params("hit")
            hit = self._preview_template(("hit", key, json.dumps(params, sort_keys=True)),
                                         lambda: _tw.preview_image(root, "hit", _tw.HIT_FILES.get(key), params))
            if hit is not None:
                assets["hitburst"] = hit
            if self._judge_var.get() == "line":
                opacity = round(float(self._sl_opacity.get()), 2)
                stage = self._preview_template(("stage-light", opacity),
                                               lambda: _sl.preview_baked_image(root, opacity / 100.0))
                assets["mania-stage-light"] = stage
        except Exception:
            pass
        return assets

    def _stage_draft_changed(self):
        self.schedule_preview()

    def refresh_preview(self):
        """Render pending texture drafts through the same dock renderer used by other pages."""
        self._preview_after = None
        if self.app._shared_preview_mode != "tweaks" or not self.winfo_exists():
            return
        tab = getattr(self.app, "tab_skin", None)
        if tab is None or getattr(tab, "_ini", None) is None:
            return
        assets = self._preview_asset_overrides()
        preview = tab.preview
        old = preview.asset_overrides
        names = set(old) | set(assets)
        changed = {k for k in names if old.get(k) is not assets.get(k)}
        if changed and changed <= (set(k for k in names if k.startswith("combo-")) | {"hitburst"}):
            preview.hit_text = self._h_key.get()
            if preview.redraw_draft_layers(changed, assets):
                return
        tab._draw_shared(None, asset_overrides=assets, hit_text=self._h_key.get())

    def _combo_preview(self, root, params):
        """预览：combo 0/1/2/3 染色+缩放后的并排缩略图。"""
        imgs = []
        for base in ("combo-0.png", "combo-1.png", "combo-2.png", "combo-3.png"):
            im = _tw.preview_image(root, "combo", base, params)
            if im is not None:
                imgs.append(im)
        if not imgs:
            return None
        th = 48
        scaled = [im.resize((max(1, int(round(im.width * th / max(1, im.height)))), th)) for im in imgs]
        pad = 8
        total_w = sum(i.width for i in scaled) + pad * (len(scaled) + 1)
        out = Image.new("RGBA", (total_w, th + pad * 2), (24, 26, 32, 255))
        x = pad
        for im in scaled:
            out.alpha_composite(im, (x, pad))
            x += im.width + pad
        return out

    def _reload_preview(self):
        tab = getattr(self.app, "tab_skin", None)
        if tab is not None:
            tab.reload_ini()
        if getattr(self.app, "_shared_preview_mode", None) == "tweaks":
            self.schedule_preview()


class SkinEditorTab(ttk.Frame):
    """左侧实时预览 mania 面板，右侧列出当前皮肤的可调参数。

    第一版只读：参数值来自 ROOT skin.ini，改键数/比例会立即重绘。
    """

    PARAM_GROUPS = [
        ("Tracks", ["ColumnStart", "ColumnRight", "ColumnWidth", "ColumnSpacing", "ColumnLineWidth",
                   "SplitStages", "StageSeparation"]),
        ("Judgement line", ["HitPosition", "LightPosition", "JudgementLine",
                    "ColourJudgementLine", "StageHint"]),
        ("Light", ["StageLight", "LightingN", "LightingL", "LightingNWidth",
                  "LightingLWidth", "LightFramePerSecond", "StageLeft", "StageRight", "StageBottom", "WarningArrow"]),
        ("Note images", []),
        ("Key images", []),
        ("Barline", ["BarlineHeight", "ColourBarline"]),
        ("Position", ["ScorePosition", "ComboPosition", "ColourHold"]),
        ("More colours", ["ColourColumnLine", "ColourKeyWarning", "ColourBreak"]),
        ("Other", ["NoteBodyStyle", "UpsideDown", "KeysUnderNotes", "KeyFlipWhenUpsideDown",
                  "NoteFlipWhenUpsideDown", "SeparateScore", "WidthForNoteHeightScale",
                  "SpecialStyle", "ComboBurstStyle"]),
        ("Per-column flips", []),
        ("Hitsounds", ["Hit0", "Hit50", "Hit100", "Hit200", "Hit300", "Hit300g"]),
    ]

    def __init__(self, parent, model, app):
        super().__init__(parent)
        self.model = model
        self.app = app
        self.preview = None
        self._ini = None
        # 参数编辑暂存（key -> 输入值）：改完未 Apply 时先反映到预览，Apply 才写 ini
        self._pending = {}
        self._suppress_edit = False

        top = tk.Frame(self)
        top.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(top, text=".INI " + ("EDITOR" if get_lang() == "en" else "编辑器"), font=("Segoe UI", 10, "bold")).pack(side="left")
        # Keys 与画面比例由主窗口右侧常驻预览栏统一提供；这里仍保留 keys_var 引用供参数树/草稿共用。
        self.keys_var = app.preview_keys_var
        self.aspect_var = app.aspect_var
        # SkinPreview.client is only a label today; no Client selector is shown until a real backend exists.

        # 布局规则（原 Column Width 页签的核心功能搬到此处）
        tk.Label(top, text="  " + t("Layout:")).pack(side="left")
        self.layout_var = tk.StringVar(value="Fixed Playfield")
        ttk.Combobox(top, textvariable=self.layout_var, width=14, state="readonly",
                     values=["Fixed Lane", "Fixed Playfield"]).pack(side="left")
        self.four_six_var = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text="4+6K", variable=self.four_six_var).pack(
            side="left", padx=(6, 0))
        tk.Button(top, text=t("Apply Layout"), command=self.apply_layout_rule,
                  bg="#2e7d32", fg="white").pack(side="left", padx=(8, 0))
        tk.Label(top, text=t("Search:")).pack(side="left", padx=(12, 0))
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(top, textvariable=self.search_var, width=16)
        self.search_entry.pack(side="left", padx=(4, 0))
        self.search_entry.bind("<Escape>", lambda _e: (self.search_var.set(""), "break")[1])
        self.search_entry.bind("<Return>", lambda _e: self._select_first_param())
        self.search_var.trace_add("write", lambda *_: self._on_search_changed())
        tk.Button(top, text=t("Refresh"), command=self.reload_ini).pack(side="right")

        body = tk.Frame(self)
        body.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        # 预览已提升到主窗口右侧常驻；此页只保留上=参数表、下=说明，中间一条横分隔条可拖动。
        right_pw = ttk.PanedWindow(body, orient="vertical")
        right_pw.pack(fill="both", expand=True)
        self._pw = right_pw
        self.canvas = self.app.preview_canvas
        self.preview = self.app._get_shared_preview()

        tree_frame = tk.Frame(right_pw)
        right_pw.add(tree_frame, weight=3)
        tk.Label(tree_frame, text=t("Parameters"), font=("Segoe UI", 9, "bold"),
                 anchor="w").pack(fill="x")

        # 底部编辑区（先 pack，占住底部）
        edit = tk.Frame(tree_frame)
        edit.pack(side="bottom", fill="x", pady=(6, 0))
        self.edit_label = tk.Label(edit, text=t("Edit the selected parameter above"), anchor="w",
                                   font=("Segoe UI", 9), fg="#666")
        self.edit_label.pack(fill="x")
        row = tk.Frame(edit)
        row.pack(fill="x", pady=(2, 0))
        self.edit_var = tk.StringVar()
        self.edit_var.trace_add("write", self._on_edit_text)
        self.edit_entry = tk.Entry(row, textvariable=self.edit_var)
        self.edit_entry.pack(side="left", fill="x", expand=True)
        self.edit_entry.bind("<Return>", lambda e: self.apply_edit())
        tk.Button(row, text=t("Apply"), command=self.apply_edit).pack(side="left", padx=(4, 0))
        nrow = tk.Frame(edit)
        nrow.pack(fill="x", pady=(3, 0))
        tk.Label(nrow, text=t("Remark:")).pack(side="left")
        self.note_var = tk.StringVar()
        self.note_entry = tk.Entry(nrow, textvariable=self.note_var)
        self.note_entry.pack(side="left", fill="x", expand=True, padx=(4, 0))
        self.note_entry.bind("<Return>", lambda e: self.apply_note())
        tk.Button(nrow, text=t("Save remark"), command=self.apply_note).pack(side="left", padx=(4, 0))

        # ColumnWidth 一键生成器：仅在选中 ColumnWidth 行时显示在编辑框下方
        self._cw_gen_frame = tk.Frame(edit)
        gen_row = tk.Frame(self._cw_gen_frame)
        gen_row.pack(fill="x")
        self._cw_gen_title = tk.Label(gen_row, text="", font=("Segoe UI", 9, "bold"), anchor="w")
        self._cw_gen_title.pack(side="left")
        self.cw_gen_var = tk.StringVar()
        self.cw_gen_entry = tk.Entry(gen_row, textvariable=self.cw_gen_var, width=8)
        self.cw_gen_entry.pack(side="left", padx=(6, 0))
        self.cw_gen_entry.bind("<Return>", lambda e: self.apply_columnwidth_generator())
        self.cw_gen_btn = tk.Button(gen_row, text=t("Generate & Apply"),
                                    command=self.apply_columnwidth_generator,
                                    bg="#1565c0", fg="white")
        self.cw_gen_btn.pack(side="left", padx=(6, 0))
        self._cw_gen_hint = WrappingLabel(self._cw_gen_frame, text="", fg="#666", font=("Segoe UI", 8))
        self._cw_gen_hint.pack(fill="x", pady=(2, 0))

        self.tree = ttk.Treeview(tree_frame, columns=("value", "remark"), show="tree headings",
                                 height=20)
        self.tree.heading("#0", text=t("Field"))
        self.tree.heading("value", text=t("Value"))
        self.tree.heading("remark", text=t("Remark"))
        self.tree.column("#0", width=180)
        self.tree.column("value", width=100)
        self.tree.column("remark", width=270, stretch=True)
        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.tag_configure("missing", foreground="#c62828")
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self._tree_scroll = AutoHideScrollbar(sb)
        self.tree.configure(yscrollcommand=self._tree_scroll.set)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._on_select())
        self.tree.bind("<Double-1>", self._on_tree_double_click)
        self._item_keys = {}
        self._edit_key = None

        # 右下：参数说明（直接排在底色上，不用深色块）
        doc = tk.Frame(right_pw)
        right_pw.add(doc, weight=2)
        self.doc_title = tk.Label(doc, text=t("Parameter help"), anchor="w",
                                  font=("Segoe UI", 12, "bold"), fg="#111111")
        self.doc_title.pack(fill="x", pady=(0, 2))
        self.doc_sub = tk.Label(doc, text=t("Select a parameter in the table above"),
                                anchor="w", justify="left", wraplength=420,
                                font=("Segoe UI", 9), fg="#555555")
        self.doc_sub.pack(fill="x")
        self.doc_text = tk.Text(doc, wrap="word", relief="flat", borderwidth=0,
                                font=("Segoe UI", 9), padx=0, pady=8,
                                height=8, highlightthickness=0,
                                bg=doc.cget("bg"), fg="#333333")
        self.doc_text.pack(fill="both", expand=True)
        self.doc_text.configure(state="disabled")

        self._keys_trace = self.keys_var.trace_add("write", lambda *a: self._on_keys_changed())
        self.layout_var.trace_add("write", lambda *a: self._on_layout_changed())
        self.four_six_var.trace_add("write", lambda *a: self._on_layout_changed())
        self.canvas.bind("<Configure>", self._on_canvas_configure, add="+")
        self.bind("<Destroy>", self._on_destroy)
        self._syncing_layout = False
        self._reload_after = None
        self._destroyed = False
        self._reload_after = self.after(250, self.reload_ini)
        # 画面比例变量挂在 App 上（跨 _build 保留）；重建界面时旧页签的 trace 要摘掉，
        # 否则改比例会回调到已销毁的 canvas 报 invalid command name。
        self._aspect_trace = self.aspect_var.trace_add("write", lambda *a: self.render())

    def _on_destroy(self, event):
        if event.widget is not self:
            return
        self._destroyed = True
        tid = getattr(self, "_reload_after", None)
        if tid:
            try:
                self.after_cancel(tid)
            except Exception:
                pass
            self._reload_after = None
        for var_attr, tid_attr in (("aspect_var", "_aspect_trace"), ("keys_var", "_keys_trace")):
            tid = getattr(self, tid_attr, None)
            if tid:
                try:
                    getattr(self, var_attr).trace_remove("write", tid)
                except Exception:
                    pass
                setattr(self, tid_attr, None)

    # -- 布局规则 ----------------------------------------------------------
    def apply_layout_rule(self):
        mode = "lane" if self.layout_var.get() == "Fixed Lane" else "playfield"
        base_layout = self.layout_var.get()
        suffix = " + 4+6K" if self.four_six_var.get() else ""
        layout_label = t_pair_lang("Apply Layout: %s", (base_layout + suffix,),
                                   (t(base_layout) + suffix,))
        def _after_layout(info):
            # 环模式自动跟随失败 → apply_width_rule 已把 ini 切回横线；state 在快照提交前同步
            if info.get("auto_line"):
                sync_judge_state(self.app.state, self.app.output_root)

        info = self.app.run_apply(apply_width_rule, self.app.output_root,
                                  mode, self.four_six_var.get(),
                                  tag="ini.layout",
                                  label=layout_label,
                                  inside=_after_layout)
        if info:
            self.reload_ini()
            if info.get("auto_line"):
                tweaks_tab = getattr(self.app, "tab_tweaks", None)
                if tweaks_tab is not None:
                    tweaks_tab._load_judge()
                self.app.set_status(t("Ring textures could not be regenerated — judgement line switched back to line mode: %s")
                                    % (info.get("auto_line_error") or ""))
            else:
                self.app.set_status(t("Layout applied: %s%s") %
                                    (t(self.layout_var.get()),
                                     " + 4+6K" if self.four_six_var.get() else ""))

    # -- 数据 --------------------------------------------------------------
    def ini_path(self):
        return os.path.join(self.app.output_root, "skin.ini")

    def _on_keys_changed(self):
        """切换 K 数：重绘预览并刷新参数表（清掉上一 K 的选中/编辑态）。"""
        self._pending.clear()
        self._edit_key = None
        self.edit_var.set("")
        self.note_var.set("")
        self.edit_label.configure(text=t("Edit the selected parameter above"), fg="#666")
        self.render()
        self.fill_params()
        self._update_cw_generator_visibility()

    def _on_layout_changed(self):
        """Layout / 4+6K 只是 Apply Layout 与列宽生成器的基准目标：不识别 ini、不改预览/文件。"""
        if getattr(self, "_syncing_layout", False):
            return
        self._update_cw_generator_visibility()

    def reload_ini(self):
        self._pending.clear()
        p = self.ini_path()
        self._ini = SkinIni.load(p) if os.path.isfile(p) else None
        if self.preview is not None:
            self.preview.files.root = self.app.output_root
            self.preview.files.scan()
            self.preview.clear_img_cache()
        # 4+6K 仍表示文件里 10K 是否已有负 ColumnSpacing（用于保留现有特殊布局）；
        # Layout 下拉不自动识别/同步——它只选择 Apply Layout / 生成器用哪套基准。
        self._syncing_layout = True
        try:
            self._sync_four_six_from_ini()
        finally:
            self._syncing_layout = False
        self.render()
        self.fill_params()
        self.note_var.set("")
        self._update_cw_generator_visibility()

    def _sync_four_six_from_ini(self):
        sec10 = self._ini.mania_for(10) if self._ini is not None else None
        four_six = bool(sec10 is not None and _spacing_has_negative(sec10.get("ColumnSpacing")))
        if bool(self.four_six_var.get()) != four_six:
            self.four_six_var.set(four_six)

    def _update_cw_generator_visibility(self):
        """选中 ColumnWidth 行时，在编辑框下方显示列宽一键生成器。"""
        key = getattr(self, "_edit_key", None)
        visible = bool(key == "ColumnWidth" and self.tree.selection())
        if not visible:
            if self._cw_gen_frame.winfo_manager():
                self._cw_gen_frame.pack_forget()
            return
        lane = self.layout_var.get() == "Fixed Lane"
        if lane:
            self._cw_gen_title.configure(text=t("ColumnWidth generator — Fixed Lane (per-lane width)"))
            self._cw_gen_hint.configure(text=t("Enter the lane width; every key count uses it."))
        else:
            self._cw_gen_title.configure(text=t("ColumnWidth generator — Fixed Playfield (panel total width)"))
            self._cw_gen_hint.configure(text=t("Enter the total width for 1–9K (10–18K uses 2×); 1–3K use 4K's lane width."))
        if not self._cw_gen_frame.winfo_manager():
            self._cw_gen_frame.pack(fill="x", pady=(4, 0))

    def apply_columnwidth_generator(self):
        """按 Layout 下拉的基准模式，一次生成 4–18K 的 ColumnWidth/ColumnStart 等几何。

        Fixed Lane: 输入每轨宽；Fixed Playfield: 输入 1–9K 面板总宽（10–18K 双倍；
        1–3K 轨宽固定沿用 4K 的轨宽）。与 Apply Layout 共用 apply_width_rule 同一套
        格式化/4+6K/环形跟随逻辑；整个操作是一次可撤销快照。
        """
        lane = self.layout_var.get() == "Fixed Lane"
        mode = "lane" if lane else "playfield"
        four_six = bool(self.four_six_var.get())
        raw = self.cw_gen_var.get().strip()
        try:
            val = int(raw)
        except (TypeError, ValueError):
            val = None
        ok = val is not None and ((1 <= val <= 480) if lane else (4 <= val <= 1600))
        if not ok:
            msg = (t("Enter a whole number 1–480 for the per-lane width.") if lane
                   else t("Enter a whole number 4–1600 for the panel total width."))
            messagebox.showwarning(t("ColumnWidth generator"), msg, parent=self)
            return
        if self._ini is None or self._ini.mania_for(4) is None:
            messagebox.showwarning(t("ColumnWidth generator"), t("skin.ini or the 4K section is missing."), parent=self)
            return

        def _after_gen(info):
            if info.get("auto_line"):
                sync_judge_state(self.app.state, self.app.output_root)

        info = self.app.run_apply(
            apply_width_rule, self.app.output_root, mode, four_six,
            lane_width=(val if lane else None),
            total_width=(None if lane else val),
            skip_existing_four_six=True,
            tag="ini.columnwidth_gen",
            label=t_pair("Generate ColumnWidth: %s", raw),
            inside=_after_gen)
        if not info:
            return
        self.reload_ini()
        if info.get("auto_line"):
            tweaks_tab = getattr(self.app, "tab_tweaks", None)
            if tweaks_tab is not None:
                tweaks_tab._load_judge()
            self.app.set_status(t("Ring textures could not be regenerated — judgement line switched back to line mode: %s")
                                % (info.get("auto_line_error") or ""))
        else:
            self.app.set_status(t("ColumnWidth generator applied (%s): %s%s") %
                                (t(self.layout_var.get()), raw,
                                 " + 4+6K" if four_six else ""))

    def _note_prefixes(self):
        """从 4K 段解析 palette / tap / ln 前缀（供重建 NoteImage 路径）。"""
        pref = {"palette": "Pastel Palette", "tap": "Tap- bold", "ln": "LN- nail"}
        if self._ini is None:
            return pref
        sec = self._ini.mania_for(4)
        if sec is None:
            return pref
        tap_matched = False
        m = re.match(r"(?i)^(?:Assets/)?Notes/([^/]+)/([^/]+)/",
                     (sec.get("NoteImage0") or "").strip())
        if m:
            pref["palette"], pref["tap"] = m.group(1), m.group(2)
            tap_matched = True
        ln_matched = False
        m = re.match(r"(?i)^(?:Assets/)?Notes/([^/]+)/([^/]+)/",
                     (sec.get("NoteImage0L") or "").strip())
        if m:
            pref["ln"] = m.group(2)
            ln_matched = True
        if not (tap_matched and ln_matched):
        # Recolored notes live under Custom/notes/...; tweaks.json still
            # records which palette/tap/ln they were derived from.
            notes = _tw.load_tweaks(self.app.output_root).get("notes") or {}
            if not tap_matched:
                pref["palette"] = notes.get("palette") or pref["palette"]
                pref["tap"] = notes.get("tap") or pref["tap"]
            if not ln_matched:
                pref["ln"] = notes.get("ln") or pref["ln"]
        return pref

    def _standard_10k_notes(self, geom):
        """普通 10K 的标准 NoteImage 映射（note1/2/S + 单档 L）。"""
        from data.commands import NOTE_LAYOUT
        pref = self._note_prefixes()
        palette, tap, ln = pref["palette"], pref["tap"], pref["ln"]
        notes_prefix, notes_dir = _notes_prefix_and_dir(self.app.output_root)
        lay = NOTE_LAYOUT.get(10, ["1", "2", "1", "2", "1", "1", "2", "1", "2", "1"])
        names = {"1": "mania-note1", "2": "mania-note2", "S": "mania-noteS"}
        out = {}
        for i, c in enumerate(lay):
            base = names[c]
            out["NoteImage%d" % i] = "%s/%s/%s/%s" % (notes_prefix, palette, tap, base)
            ln_h = os.path.join(notes_dir, palette, ln, base + "H.png")
            tap_h = os.path.join(notes_dir, palette, tap, base + "H.png")
            head_scheme = ln if os.path.isfile(ln_h) else (tap if os.path.isfile(tap_h) else None)
            if head_scheme:
                out["NoteImage%dH" % i] = "%s/%s/%s/%sH" % (notes_prefix, palette, head_scheme, base)
            out["NoteImage%dL" % i] = "%s/%s/%s/%sL" % (notes_prefix, palette, ln, base)
        return out

    def _aspect(self):
        return parse_preview_aspect(self.aspect_var.get())

    def _keys(self):
        try:
            k = int(self.keys_var.get())
        except ValueError:
            k = 4
        return max(1, min(18, k))

    # -- 预览（实际绘制统一落到主窗口右侧常驻画布） -------------------------
    def _draw_shared(self, overrides, asset_overrides=None, hit_text="300"):
        if self._ini is None:
            self.canvas.delete("all")
            self.canvas.create_text(10, 10, anchor="nw", fill="#888",
                                    text="skin.ini not found")
            return
        self.preview.ini = self._ini
        self.preview.aspect = self._aspect()
        self.preview.aspect_label = self.aspect_var.get()
        self.preview.client = "stable"
        self.preview.note_overrides = {}
        self.preview.asset_overrides = dict(asset_overrides or {})
        self.preview.hit_text = hit_text
        self.preview.draw(keys=self._keys(), overrides=overrides)

    def render(self):
        """Mapped on the INI editor: show its pending drafts. Hidden tabs never steal the dock."""
        if getattr(self, "_destroyed", False) or not self.winfo_exists():
            return
        if self.winfo_ismapped():
            self._draw_shared(self._overrides())
        elif getattr(self.app, "_shared_preview_mode", "actual") == "actual":
            self._draw_shared(None)

    def _overrides(self):
        """预览覆盖值：只包含参数编辑暂存（始终预览 ini 实际值，不按 Layout 下拉覆盖）。"""
        return dict(self._pending) if self._pending else None

    def render_actual(self):
        """Draw the on-disk skin for Preset/Tweaks/Log tabs, ignoring INI editor drafts and Note candidates."""
        if getattr(self, "_destroyed", False) or not self.winfo_exists():
            return
        if self.app._shared_preview_mode != "actual":
            return
        self._draw_shared(None)

    def render_only(self):
        self.render()

    def _on_canvas_configure(self, event):
        """窗口/分隔条拖动时防抖重绘：拖动过程只做最后一次重绘，避免卡顿。"""
        if getattr(self, "_resize_timer", None):
            try:
                self.after_cancel(self._resize_timer)
            except tk.TclError:
                pass
        self._resize_timer = self.after(120, self._resize_redraw)

    def _resize_redraw(self):
        self._resize_timer = None
        # The canvas is shared. Only its current owner may retire old-size
        # photos, and it does so immediately before its own redraw. Clearing
        # after Notes/preset/Tweaks have redrawn deletes their live Tk images.
        if getattr(self.app, "_shared_preview_mode", "actual") not in ("actual", "ini"):
            return
        try:
            self.preview._photo_cache.clear()
            self.preview._hold_body_cache.clear()
        except AttributeError:
            pass
        self.render_only()

    # -- 参数表 ------------------------------------------------------------
    def _section(self):
        if self._ini is None:
            return None
        return self._ini.mania_for(self._keys())

    IMAGE_FIELDS = ("NoteImage", "KeyImage", "StageHint", "StageLight",
                    "LightingN", "LightingL", "WarningArrow",
                    "StageLeft", "StageRight", "StageBottom")

    def _value_exists(self, key, value) -> bool:
        """贴图类字段的值指向的文件是否存在（不存在 -> 该行标红）。"""
        if value in (None, "", "—"):
            return True
        base = re.sub(r"\d+", "", key)
        if not any(base.startswith(f) for f in self.IMAGE_FIELDS):
            return True
        rel = str(value).strip().replace("/", os.sep)
        path = os.path.join(self.app.output_root, rel)
        if os.path.isfile(path):
            return True
        if not os.path.splitext(path)[1]:
            # plain image, @2x variant, or an animated texture (name-0.png …)
            for suffix in (".png", "@2x.png", "-0.png", "-0@2x.png"):
                if os.path.isfile(path + suffix):
                    return True
        return False

    def _insert_param(self, parent, key, value, remark=""):
        exists = self._value_exists(key, value)
        text = value if value is not None else "—"
        tags = () if exists else ("missing",)
        iid = self.tree.insert(parent, "end", text=key, values=(text, remark), tags=tags)
        self._item_keys[iid] = key
        return iid

    @staticmethod
    def _param_name(text):
        # Original English INI names only: case-insensitive, ignore spacing/underscores/dashes
        # and normalise the generic British spelling "colour" so "color hold" finds ColourHold.
        text = str(text or "").casefold().replace("colour", "color")
        return re.sub(r"[\s_\-]+", "", text)

    def _on_search_changed(self):
        if hasattr(self, "tree") and self.tree.winfo_exists():
            self.fill_params()

    def _select_first_param(self):
        parents = self.tree.get_children()
        if len(parents) == 1 and self.tree.get_children(parents[0]):
            first = self.tree.get_children(parents[0])[0]
            self.tree.selection_set(first)
            self.tree.see(first)
            self._on_select()
        return "break"

    def fill_params(self):
        self.tree.delete(*self.tree.get_children())
        self._item_keys = {}
        sec = self._section()
        if sec is None:
            self.tree.insert("", "end", text="(no [Mania] section for this key count)")
            return
        query = self._param_name(self.search_var.get())
        rows = []
        known = set()
        for group, fields in self.PARAM_GROUPS:
            keys = list(fields)
            if group == "Tracks":
                keys += ["Colour%d" % (i + 1) for i in range(self._keys())]
            elif group == "Light":
                keys += ["ColourLight%d" % (i + 1) for i in range(self._keys())]
            elif group == "Note images":
                keys += ["NoteImage%d%s" % (i, suffix) for i in range(self._keys()) for suffix in ("", "H", "L", "T")]
            elif group == "Key images":
                keys += ["KeyImage%d%s" % (i, suffix) for i in range(self._keys()) for suffix in ("", "D")]
            elif group == "Per-column flips":
                for i in range(self._keys()):
                    keys += ["KeyFlipWhenUpsideDown%d" % i]
                    keys += ["NoteFlipWhenUpsideDown%d%s" % (i, suffix) for suffix in ("", "H", "L", "T")]
                    keys += ["NoteBodyStyle%d" % i]
            rows.append((group, keys))
            known.update(keys)
        # The INI may contain supported or custom Mania keys not in the curated groups.
        extra = []
        for entry in sec.entries:
            if not entry.is_comment and entry.key and entry.key != "Keys" and entry.key not in known and entry.key not in extra:
                extra.append(entry.key)
        if extra:
            for i, (group, keys) in enumerate(rows):
                if group == "Other":
                    rows[i] = (group, keys + extra)
                    break
        matches = 0
        for group, keys in rows:
            picked = [key for key in keys if not query or query in self._param_name(key)]
            if not picked:
                continue
            parent = self.tree.insert("", "end", text=t(group), open=True, values=("", ""))
            for key in picked:
                val = self._pending[key] if key in self._pending else sec.get(key)
                self._insert_param(parent, key, val, sec.get_comment(key))
                matches += 1
        if query and not matches:
            self.tree.insert("", "end", text=t("(no matching parameters)"))
        self._update_cw_generator_visibility()

    # -- 参数编辑 ----------------------------------------------------------
    def _edit_dialog(self):
        sel = self.tree.selection()
        if not sel:
            return
        key = self._item_keys.get(sel[0])
        if not key:
            return
        sec = self._section()
        cur = (sec.get(key) if sec is not None else None) or ""
        val = simpledialog.askstring(
            t("Edit %s") % key,
            t("New value (empty = remove the line, back to osu default)"),
            initialvalue=cur, parent=self)
        if val is None:
            return
        self._edit_key = key
        self.edit_var.set(val)
        self.apply_edit()

    def _on_tree_double_click(self, event):
        if self.tree.identify("region", event.x, event.y) != "cell":
            return "break"
        iid = self.tree.identify_row(event.y)
        if not iid or iid not in self._item_keys:
            return "break"
        self.tree.selection_set(iid)
        self._on_select()
        if self.tree.identify_column(event.x) == "#2":
            self._edit_note_dialog()
        else:
            self._edit_dialog()
        return "break"

    def _edit_note_dialog(self):
        sel = self.tree.selection()
        if not sel:
            return
        key = self._item_keys.get(sel[0])
        if not key:
            return
        sec = self._section()
        cur = sec.get_comment(key) if sec is not None else ""
        note = simpledialog.askstring(
            t("Edit remark for %s") % key,
            t("Remark (saved after // in skin.ini; empty clears it)"),
            initialvalue=cur, parent=self)
        if note is None:
            return
        self.note_var.set(note)
        self.apply_note()

    def _on_select(self):
        sel = self.tree.selection()
        if not sel:
            return
        key = self._item_keys.get(sel[0])
        if not key:
            return
        self._edit_key = key
        sec = self._section()
        if key in self._pending:
            val = self._pending[key]
        else:
            val = sec.get(key) if sec is not None else None
        self.edit_label.configure(text=key, fg="#1a1a1a")
        self._suppress_edit = True
        try:
            self.edit_var.set(val if val is not None else "")
        finally:
            self._suppress_edit = False
        self.note_var.set(sec.get_comment(key) if sec is not None else "")
        self.edit_entry.focus_set()
        self._show_help(key)
        self._update_cw_generator_visibility()

    def _show_help(self, key):
        info = help_for(key)
        if info:
            summary, body = info
            self.doc_title.configure(text=key)
            self.doc_sub.configure(text=summary)
            parts = [body]
            parts.append("")
            parts.append(t("Reference: %s") % WIKI_URL)
            content = "\n".join(parts)
        else:
            self.doc_title.configure(text=key)
            self.doc_sub.configure(text=t("(no help yet)"))
            content = t("This field has no notes yet.\n\nosu official wiki:\n%s") % WIKI_URL
        self.doc_text.configure(state="normal")
        self.doc_text.delete("1.0", "end")
        self.doc_text.insert("1.0", content)
        self.doc_text.configure(state="disabled")

    def _on_edit_text(self, *a):
        """编辑框内容变化：暂存到 pending 并立即反映到预览（不写 ini）。"""
        if self._suppress_edit or not self._edit_key:
            return
        self._pending[self._edit_key] = self.edit_var.get().strip()
        self._set_tree_value(self._edit_key, self._pending[self._edit_key])
        if self._edit_key == "HitPosition":
            self._pending["LightPosition"] = self._pending["HitPosition"]
            self._set_tree_value("LightPosition", self._pending["LightPosition"])
        self.render_only()

    def _set_tree_value(self, key, value):
        for iid, k in self._item_keys.items():
            if k == key:
                self.tree.set(iid, "value", value or "—")
                break

    def apply_note(self):
        key = self._edit_key
        if not key or self._ini is None:
            return
        sec = self._section()
        if sec is None:
            return
        try:
            with self.app.change("ini.remark", t_pair_lang("Edit skin.ini remark: %s", (key,), (key,))):
                if not sec.set_comment(key, self.note_var.get()):
                    messagebox.showinfo(t("Remark"), t("This parameter has no line in the current [Mania] section yet. Set its value first."), parent=self)
                    return
                self._ini.save(self.ini_path())
        except Exception as e:
            messagebox.showerror(t("Apply failed"), str(e))
            return
        self.reload_ini()
        self.app.set_status(t("Skin Editor: remark saved for %s") % key)

    def apply_edit(self):
        key = self._edit_key
        if not key or self._ini is None:
            return
        sec = self._section()
        if sec is None:
            return
        value = self.edit_var.get().strip()
        if re.fullmatch(r"ColourLight\d+", key) and value:
            parts = [part.strip() for part in value.split(",")]
            if len(parts) in (3, 4):
                try:
                    rgb = [max(0, min(255, int(float(part)))) for part in parts[:3]]
                except ValueError:
                    rgb = []
                if len(rgb) == 3:
                    # Fourth value is not an opacity control: stable ignores it,
                    # lazer applies it. Opacity is baked into StageLight instead.
                    value = "%d,%d,%d,255" % tuple(rgb)
                    self.edit_var.set(value)
        linked_light = (key == "HitPosition")
        # 空值 = 删除该行，回到 osu 默认
        path = self.ini_path()
        ring_fallback = None
        try:
            removed_en, removed_zh = t_pair("(removed)")
            with self.app.change("ini.edit", t_pair_lang("Edit skin.ini: %s = %s",
                                                         (key, value or removed_en),
                                                         (key, value or removed_zh))):
                if value == "":
                    sec.remove(key)
                    if linked_light:
                        sec.remove("LightPosition")
                else:
                    sec.set(key, value)
                    if linked_light:
                        sec.set("LightPosition", value)
                self._ini.save(path)
                # 圆环模式开着时：ColumnWidth/HitPosition 等改了 → 按新 ini 重算环图并重写 KeyImage
                rinfo = refresh_ring_after_change(self.app.output_root)
                if isinstance(rinfo, dict) and rinfo.get("auto_line"):
                    ring_fallback = rinfo.get("error") or ""
                    sync_judge_state(self.app.state, self.app.output_root)
        except Exception as e:
            messagebox.showerror(t("Apply failed"), str(e))
            return
        self.reload_ini()
        if ring_fallback is not None:
            tweaks_tab = getattr(self.app, "tab_tweaks", None)
            if tweaks_tab is not None:
                tweaks_tab._load_judge()
            self.app.set_status(t("Ring textures could not be regenerated — judgement line switched back to line mode: %s")
                                % ring_fallback)
        else:
            if linked_light:
                shown = value or t("(removed)")
                self.app.set_status(t("Skin Editor: HitPosition = %s; LightPosition follows to %s (saved)") % (shown, shown))
            else:
                self.app.set_status(t("Skin Editor: %s = %s (saved)") %
                                    (key, value or t("(removed)")))


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    parser = argparse.ArgumentParser(description="7912 Skin Customizer")
    parser.add_argument("--skin-root", help="Override skin root (for testing).")
    parser.add_argument("--selftest", action="store_true", help="Scan + dry-run, no GUI.")
    parser.add_argument("--audio-selftest", metavar="AUDIO_FILE",
                        help="Decode and briefly audition one WAV/OGG/MP3 with the bundled backend, then stop; no GUI.")
    args = parser.parse_args()
    if args.audio_selftest:
        import time
        from data import hitsounds as hs
        info = hs.preview_audio(args.audio_selftest)
        if info.get("ok"):
            time.sleep(0.18)
        stopped = hs.stop_preview()
        print(json.dumps({"preview": info, "stop": stopped}, ensure_ascii=False))
        if not (info.get("ok") and stopped.get("ok")):
            raise SystemExit(1)
        return

    program_dir = _program_dir()
    settings_path = os.path.join(program_dir, "settings.json")
    settings = Settings(settings_path, base_dir=program_dir)
    set_lang(settings.get("language", "en"))

    source_root, output_root, relocated = resolve_roots(settings, args.skin_root)
    # 上一个开发版把派生贴图放在 Assets/Custom/；现在统一迁回 皮肤根/Custom/（一次性迁移）
    try:
        _tw.migrate_legacy_custom(output_root)
    except Exception:
        import traceback
        traceback.print_exc()
    model = SkinModel(source_root)

    # Preset library folder. Default sits next to the script; the user can point
    # it elsewhere in Settings and it is remembered (relative to the program
    # folder when possible). A stored path that no longer exists — e.g. a
    # settings.json copied from another machine — falls back to the default so
    # the built-in presets are always visible on first launch.
    presets_dir = settings.get("presets_dir")
    if not presets_dir or not os.path.isdir(presets_dir):
        presets_dir = os.path.join(program_dir, "presets")
        settings.set("presets_dir", presets_dir)
    try:
        os.makedirs(presets_dir, exist_ok=True)
    except Exception:
        pass

    if args.selftest:
        selftest(model, output_root, presets_dir)
        return

    backup_base = os.path.join(program_dir, "backup")
    state_path = os.path.join(program_dir, "state.json")
    state = State(state_path)

    app = App(model, output_root, state, backup_base, settings, presets_dir)
    if relocated:
        # Remembered folders had gone missing (skin / program folder moved):
        # tell the user ONCE, transparently, instead of silently re-pointing.
        app.after(300, lambda: _show_relocated_notice(app, relocated))
    app.mainloop()


def _show_relocated_notice(app, relocated):
    """One-time dialog: remembered paths were re-located automatically."""
    labels = {"skin_root": "Skin root (output)",
              "source_root": "Source (assets)",
              "presets_dir": "Presets folder"}
    lines = []
    for key, old, new in relocated:
        lines.append(f"• {labels.get(key, key)}:\n    {old}\n  →  {new}")
    messagebox.showinfo(
        "Paths re-located",
        "Some remembered folders could no longer be found and were "
        "re-located automatically:\n\n" + "\n\n".join(lines) +
        "\n\nIf this is not what you expected, open Settings and point the "
        "folders somewhere else.",
        parent=app)


if __name__ == "__main__":
    main()
