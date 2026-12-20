# -*- coding: utf-8 -*-
"""舞台灯光：只改 skin.ini 的 ColourLight# / StageLight，不改贴图。

* ColourLight# 是每列一个 RGBA；RGB 自动跟随当前已应用的 Tap 配色（1/2/S），
  alpha 是全列共用的透明度。
* 环形判定线模式只保留 alpha=0（舞台灯光隐藏）；改回横线时恢复此前透明度。
* 期望透明度存在 tweaks.json 的 stage_light.opacity（0..1），用来跨环形模式记忆。
"""

import os

from data.ini_model import SkinIni
from data import note_studio as ns
from data import tweaks as tw

TAP_TYPES = ("1", "2", "S")
STAGE_LIGHT_IMAGE = "mania-stage-light-full"
DEFAULT_RGB = (55, 255, 255)
DEFAULT_OPACITY = 1.0


def _opacity(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return DEFAULT_OPACITY
    return max(0.0, min(1.0, value))


def _rgba(text, default=(55, 255, 255, 255)):
    try:
        parts = [p.strip() for p in str(text or "").split(",")]
        if len(parts) >= 3:
            vals = [int(float(parts[i])) for i in range(3)]
            a = int(float(parts[3])) if len(parts) >= 4 else 255
            return (max(0, min(255, vals[0])), max(0, min(255, vals[1])),
                    max(0, min(255, vals[2])), max(0, min(255, a)))
    except (TypeError, ValueError):
        pass
    return default


def _keys(sec):
    try:
        k = int(str(sec.get("Keys") or "").strip())
        return k if 1 <= k <= 18 else None
    except (TypeError, ValueError):
        return None


def _column_types(k):
    import skin_customizer as sc
    return sc._column_colors(k)


def colors_from_palette(palette):
    """从配色快照的 Tap 1/2/S 取 RGB；没有则返回 None。"""
    colors = (palette or {}).get("colors") or {}
    out = {}
    for typ in TAP_TYPES:
        raw = colors.get(typ)
        if not raw:
            return None
        try:
            r, g, b, _a = ns.parse_rgba(raw)
        except Exception:
            return None
        out[typ] = (int(r), int(g), int(b))
    return out


def current_tap_colors(root):
    """当前已应用的 Tap 配色 RGB（1/2/S）。不看 LN 的 H 颜色。"""
    state = ns.load_state(root)
    th, lh = ns._applied_halves(state)
    for half in (th, lh):
        out = colors_from_palette((half or {}).get("palette"))
        if out:
            return out
    return None


def get_saved_opacity(root):
    try:
        stage = (tw.load_tweaks(root).get("stage_light") or {})
        if "opacity" in stage:
            return _opacity(stage.get("opacity"))
    except Exception:
        pass
    return None


def save_opacity(root, opacity):
    data = tw.load_tweaks(root)
    stage = dict(data.get("stage_light") or {})
    stage["opacity"] = _opacity(opacity)
    data["stage_light"] = stage
    tw.save_tweaks(root, data)


def current_opacity(root):
    """skin.ini 里当前第一个 ColourLight# 的 alpha → 0..1；没有则 None。"""
    path = os.path.join(root, "skin.ini")
    if not os.path.isfile(path):
        return None
    try:
        ini = SkinIni.load(path)
    except Exception:
        return None
    for sec in ini.mania_sections():
        k = _keys(sec)
        if not k:
            continue
        for i in range(k):
            raw = sec.get("ColourLight%d" % (i + 1))
            if raw:
                return _rgba(raw)[3] / 255.0
    return None


def _set_colour(sec, index, rgb, alpha):
    key = "ColourLight%d" % (index + 1)
    value = "%d,%d,%d,%d" % (int(rgb[0]), int(rgb[1]), int(rgb[2]), int(alpha))
    if sec.get(key) != value:
        sec.set(key, value)
        return True
    return False


def apply_stage_light(root, opacity, tap_colors, mode="line", dry_run=False):
    """按 Tap 配色重写全部 [Mania] 的 ColourLight#；alpha 为全列共享透明度。"""
    opacity = _opacity(opacity)
    path = os.path.join(root, "skin.ini")
    if dry_run or not os.path.isfile(path):
        return {"ok": True, "dry_run": bool(dry_run), "sections": 0,
                "opacity": opacity, "mode": mode, "alpha": 0, "written": []}
    if not tap_colors:
        raise ValueError("No current Tap colours (1 / 2 / S) are available.")
    effective = 0 if mode == "ring" else int(round(opacity * 255.0))
    ini = SkinIni.load(path)
    changed = False
    sections = 0
    for sec in ini.mania_sections():
        k = _keys(sec)
        if not k:
            continue
        types = _column_types(k)
        for i in range(k):
            rgb = tap_colors.get(str(types[i]))
            if not rgb:
                raise ValueError("Missing Tap colour for column %d (%dK)." % (i + 1, k))
            changed = _set_colour(sec, i, rgb, effective) or changed
        if (os.path.isfile(os.path.join(root, STAGE_LIGHT_IMAGE + ".png"))
                and sec.get("StageLight") != STAGE_LIGHT_IMAGE):
            sec.set("StageLight", STAGE_LIGHT_IMAGE)
            changed = True
        sections += 1
    if changed:
        ini.save(path)
    return {"ok": True, "sections": sections, "opacity": opacity, "mode": mode,
            "alpha": effective, "written": ["skin.ini"] if changed else []}


def sync_for_judge_mode(root, mode, dry_run=False):
    """判定线模式变化时同步 ColourLight alpha：环形=0，横线=恢复记住的透明度。"""
    if dry_run:
        return {"ok": True, "dry_run": True, "mode": mode, "written": []}
    path = os.path.join(root, "skin.ini")
    if not os.path.isfile(path):
        return {"ok": True, "mode": mode, "written": []}
    ini = SkinIni.load(path)
    first_alpha = None
    for sec in ini.mania_sections():
        k = _keys(sec)
        if not k:
            continue
        for i in range(k):
            raw = sec.get("ColourLight%d" % (i + 1))
            if raw:
                first_alpha = _rgba(raw)[3]
                break
        if first_alpha is not None:
            break
    saved = get_saved_opacity(root)
    if mode == "ring":
        if saved is None:
            saved = (first_alpha / 255.0) if first_alpha else DEFAULT_OPACITY
            save_opacity(root, saved)
        target = 0
    elif mode == "line":
        if saved is None:
            return {"ok": True, "mode": mode, "written": []}
        target = int(round(saved * 255.0))
    else:
        return {"ok": True, "mode": mode, "written": []}
    changed = False
    for sec in ini.mania_sections():
        k = _keys(sec)
        if not k:
            continue
        for i in range(k):
            raw = sec.get("ColourLight%d" % (i + 1))
            rgb = _rgba(raw)[:3] if raw else DEFAULT_RGB
            changed = _set_colour(sec, i, rgb, target) or changed
    if changed:
        ini.save(path)
    return {"ok": True, "mode": mode, "alpha": target,
            "written": ["skin.ini"] if changed else []}
