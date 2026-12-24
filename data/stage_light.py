# -*- coding: utf-8 -*-
"""舞台灯光：ColourLight# 提供逐列 RGB，实际透明度由受管的 StageLight 贴图烘焙。

osu! stable 会使用 ColourLight 的 RGB，但不能靠其第四个 alpha 值关闭灯光：alpha=0 时
满 alpha 的基准光束仍会亮。因此基准图 mania-stage-light-full.png 保持只读，软件将它
按所需透明度缩放 alpha 后写到根目录 mania-stage-light-baked.png，并让 StageLight 指向它。
环形判定线烘焙全透明光束；横线按 tweaks.json 记忆的 opacity 恢复。ColourLight alpha
固定写 255，避免其他渲染器再次相乘。
"""

import io
import os

from PIL import Image

from data.ini_model import SkinIni
from data import note_studio as ns
from data import tweaks as tw
from data import column_colors as cc

TAP_TYPES = ("1", "2", "S")
STAGE_LIGHT_FULL = "mania-stage-light-full"
STAGE_LIGHT_IMAGE = "mania-stage-light-baked"
DEFAULT_RGB = (55, 255, 255)
DEFAULT_OPACITY = 0.5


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


def _column_types(k, mode_4k=None):
    import skin_customizer as sc
    return sc._column_colors(k, mode_4k)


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


def _visible_average_rgb(path):
    """Alpha-weighted mean RGB of the visible pixels in one rendered Tap image."""
    try:
        with Image.open(path) as raw:
            data = raw.convert("RGBA").tobytes()
    except (OSError, ValueError):
        return None
    red = green = blue = weight = 0
    for pos in range(0, len(data), 4):
        alpha = data[pos + 3]
        if not alpha:
            continue
        red += data[pos] * alpha
        green += data[pos + 1] * alpha
        blue += data[pos + 2] * alpha
        weight += alpha
    if not weight:
        return None
    return tuple((total + weight // 2) // weight for total in (red, green, blue))


def colors_from_fixed_art(root, fid):
    """Representative RGB for the applied Tap 1/2/S artwork of a fixed special scheme."""
    out = {}
    for typ in TAP_TYPES:
        path = os.path.join(root, *ns.RENDER_DIR.split("/"), fid, ns.NOTE_BASE[typ] + ".png")
        rgb = _visible_average_rgb(path)
        if rgb is None:
            return None
        out[typ] = rgb
    return out


def current_tap_colors(root):
    """当前已应用的 Tap 配色 RGB（1/2/S）。不看 LN 的 H 颜色。"""
    state = ns.load_state(root)
    th, lh = ns._applied_halves(state)
    for half in (th, lh):
        out = colors_from_palette((half or {}).get("palette"))
        if out:
            return out
    applied = state.get("applied") or {}
    fixed_ids = {f.get("id") for f in ns.all_fixed_schemes(state)}
    for side in ("tap", "ln"):
        fid = applied.get(side)
        if fid in fixed_ids:
            out = colors_from_fixed_art(root, fid)
            if out:
                return out
    return None


def applied_colours_need_sync(root):
    """Whether the active skin.ini still stores RGB that differs from the applied Tap colours."""
    colors = current_tap_colors(root)
    if not colors:
        return False
    path = os.path.join(root, "skin.ini")
    if not os.path.isfile(path):
        return False
    try:
        ini = SkinIni.load(path)
        mode_4k = cc.mode_for_ini(ini)
        for sec in ini.mania_sections():
            k = _keys(sec)
            if not k:
                continue
            types = _column_types(k, mode_4k)
            for i, typ in enumerate(types):
                raw = sec.get("ColourLight%d" % (i + 1))
                got = _rgba(raw)[:3] if raw else DEFAULT_RGB
                if got != colors.get(str(typ)):
                    return True
    except Exception:
        return False
    return False


def colors_from_active_ini(root):
    """RGB per Tap type from the currently active skin.ini (legacy/O2jam skins included)."""
    from data.ini_model import SkinIni
    from data import column_colors as cc
    try:
        ini = SkinIni.load(os.path.join(root, "skin.ini"))
        mode_4k = cc.mode_for_ini(ini)
        out = {}
        for sec in ini.mania_sections():
            k = _keys(sec)
            if not k:
                continue
            types = _column_types(k, mode_4k)
            for i, typ in enumerate(types):
                typ = str(typ)
                if typ in out:
                    continue
                raw = sec.get("ColourLight%d" % (i + 1))
                if raw:
                    out[typ] = _rgba(raw)[:3]
            if all(t in out for t in TAP_TYPES):
                return out
    except Exception:
        pass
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


def _baked_path(root):
    return os.path.join(root, STAGE_LIGHT_IMAGE + ".png")


def _baked_png(root, alpha):
    source = os.path.join(root, STAGE_LIGHT_FULL + ".png")
    with Image.open(source) as raw:
        im = raw.convert("RGBA")
    level = max(0, min(255, int(alpha)))
    r, g, b, a = im.split()
    a = a.point(lambda v: int(round(v * level / 255.0)))
    buf = io.BytesIO()
    Image.merge("RGBA", (r, g, b, a)).save(buf, "PNG")
    return buf.getvalue()


def preview_baked_image(root, opacity):
    """Draft stage-light texture at the given opacity, in memory only."""
    import io
    png = _baked_png(root, round(_opacity(opacity) * 255.0))
    with Image.open(io.BytesIO(png)) as raw:
        return raw.convert("RGBA")


def _write_baked_stage_light(root, alpha):
    """把基准光束烘焙成真正带透明度的根目录贴图；返回是否新写/更新。"""
    data = _baked_png(root, alpha)
    target = _baked_path(root)
    try:
        with open(target, "rb") as f:
            if f.read() == data:
                return False
    except OSError:
        pass
    tmp = target + ".tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, target)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    return True


def current_opacity(root):
    """实际受管光束的透明度（取烘焙贴图最大 alpha）；尚未烘焙时兼容读取旧 ColourLight。"""
    path = os.path.join(root, "skin.ini")
    if not os.path.isfile(path):
        return None
    try:
        ini = SkinIni.load(path)
    except Exception:
        return None
    secs = ini.mania_sections()
    if any(sec.get("StageLight") == STAGE_LIGHT_IMAGE for sec in secs) and os.path.isfile(_baked_path(root)):
        try:
            with Image.open(_baked_path(root)) as im:
                return im.convert("RGBA").getchannel("A").getextrema()[1] / 255.0
        except Exception:
            pass
    for sec in secs:
        k = _keys(sec)
        if not k:
            continue
        for i in range(k):
            raw = sec.get("ColourLight%d" % (i + 1))
            if raw:
                return _rgba(raw)[3] / 255.0
    return None


def normalize_colour_light_alpha(root, dry_run=False):
    """Store RGB,255 for every Mania ColourLight#; opacity lives in the baked texture.

    Stable ignores the fourth value while lazer applies it. An opaque placeholder
    plus one baked alpha gives both clients the same brightness. Other lines,
    comments, BOM and line endings are preserved.
    """
    import re
    path = os.path.join(root, "skin.ini")
    if not os.path.isfile(path):
        return {"ok": False, "changed": 0, "written": []}
    with open(path, "rb") as f:
        raw = f.read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    try:
        text = raw[3 if bom else 0:].decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("gb18030")
    pattern = re.compile(r"^([ \t]*ColourLight\d+[ \t]*:[ \t]*)(\d+[ \t]*,[ \t]*\d+[ \t]*,[ \t]*\d+)([ \t]*(?:,[ \t]*\d+)?)([ \t]*(?://[^\r\n]*)?)(\r?\n?)$")
    changed = 0
    section = ""
    out_lines = []
    for line in text.splitlines(keepends=True):
        header = re.match(r"^[ \t]*\[([^\]]+)\][ \t]*\r?\n?$", line)
        if header:
            section = header.group(1).strip().lower()
        match = pattern.match(line) if section == "mania" else None
        if match and not (match.group(1) + match.group(2) + ",255" + match.group(4) + match.group(5) == line):
            changed += 1
            line = match.group(1) + match.group(2) + ",255" + match.group(4) + match.group(5)
        out_lines.append(line)
    written = []
    if changed and not dry_run:
        out = "".join(out_lines)
        encoded = out.encode("utf-8")
        if bom:
            encoded = b"\xef\xbb\xbf" + encoded
        with open(path, "wb") as f:
            f.write(encoded)
        written.append("skin.ini")
    return {"ok": True, "changed": changed, "written": written}


def _set_colour(sec, index, rgb, alpha):
    key = "ColourLight%d" % (index + 1)
    value = "%d,%d,%d,%d" % (int(rgb[0]), int(rgb[1]), int(rgb[2]), int(alpha))
    if sec.get(key) != value:
        sec.set(key, value)
        return True
    return False


def apply_stage_light(root, opacity, tap_colors, mode="line", dry_run=False):
    """按 Tap 配色写逐列 RGB，并把实际透明度烘焙进受管 StageLight 贴图。"""
    opacity = _opacity(opacity)
    path = os.path.join(root, "skin.ini")
    if dry_run or not os.path.isfile(path):
        return {"ok": True, "dry_run": bool(dry_run), "sections": 0,
                "opacity": opacity, "mode": mode, "alpha": 0, "written": []}
    if not tap_colors:
        raise ValueError("No current Tap colours (1 / 2 / S) are available.")
    effective = 0 if mode == "ring" else int(round(opacity * 255.0))
    ini = SkinIni.load(path)
    mode_4k = cc.mode_for_ini(ini)
    sections = 0
    planned = []
    for sec in ini.mania_sections():
        k = _keys(sec)
        if not k:
            continue
        types = _column_types(k, mode_4k)
        colours = []
        for i in range(k):
            rgb = tap_colors.get(str(types[i]))
            if not rgb:
                raise ValueError("Missing Tap colour for column %d (%dK)." % (i + 1, k))
            colours.append(rgb)
        planned.append((sec, colours))
        sections += 1
    baked_written = _write_baked_stage_light(root, effective)
    changed = False
    for sec, colours in planned:
        for i, rgb in enumerate(colours):
            changed = _set_colour(sec, i, rgb, 255) or changed
        if sec.get("StageLight") != STAGE_LIGHT_IMAGE:
            sec.set("StageLight", STAGE_LIGHT_IMAGE)
            changed = True
    if changed:
        ini.save(path)
    written = (["skin.ini"] if changed else []) + ([STAGE_LIGHT_IMAGE + ".png"] if baked_written else [])
    return {"ok": True, "sections": sections, "opacity": opacity, "mode": mode,
            "alpha": effective, "written": written}


def sync_for_judge_mode(root, mode, dry_run=False):
    """切换判定线时重烘焙光束：环形=全透明，横线=按记住的不透明度恢复。"""
    if dry_run:
        return {"ok": True, "dry_run": True, "mode": mode, "written": []}
    path = os.path.join(root, "skin.ini")
    if not os.path.isfile(path):
        return {"ok": True, "mode": mode, "written": []}
    ini = SkinIni.load(path)
    saved = get_saved_opacity(root)
    if mode == "ring":
        if saved is None:
            saved = DEFAULT_OPACITY
            save_opacity(root, saved)
        target = 0
    elif mode == "line":
        if saved is None:
            saved = DEFAULT_OPACITY
            save_opacity(root, saved)
        target = int(round(saved * 255.0))
    else:
        return {"ok": True, "mode": mode, "written": []}
    colors = current_tap_colors(root)
    if colors:
        return apply_stage_light(root, saved, colors, mode=mode, dry_run=dry_run)
    baked_written = _write_baked_stage_light(root, target)
    changed = False
    for sec in ini.mania_sections():
        k = _keys(sec)
        if not k:
            continue
        for i in range(k):
            raw = sec.get("ColourLight%d" % (i + 1))
            rgb = _rgba(raw)[:3] if raw else DEFAULT_RGB
            changed = _set_colour(sec, i, rgb, 255) or changed
        if sec.get("StageLight") != STAGE_LIGHT_IMAGE:
            sec.set("StageLight", STAGE_LIGHT_IMAGE)
            changed = True
    if changed:
        ini.save(path)
    written = (["skin.ini"] if changed else []) + ([STAGE_LIGHT_IMAGE + ".png"] if baked_written else [])
    return {"ok": True, "mode": mode, "alpha": target, "written": written}
