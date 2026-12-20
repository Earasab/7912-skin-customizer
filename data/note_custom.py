# -*- coding: utf-8 -*-
"""贴图调整 · 自定义 Note：九格（按 note 类型）从零生成 tap/H、按原样式重着色 LN 身体。

规则（与用户确认的最终版一致）
--------------------------------
* 九格：tap/H = note1/2/S + 1H/2H/SH；LN 身体 = 1L/2L/SL。每格独立一套参数。
* tap/H：完全从零生成圆角矩形（颜色/宽/高/圆角/透明度），高分辨率 2K 密度（3.2px/单位，
  基准逻辑轨宽 74）；默认值 = 白、宽 100%、高 50%、圆角 0%、透明度 80%（alpha 204）。
* LN 身体：以当前应用的原样式为底（保留 alpha 渐变/图案/动画帧/1px），纯换色（RGB=所选颜色，
  alpha 按原 alpha 相对峰值 × 透明度），只横向调宽；默认宽度 = 当前样式可见宽度、白、透明度 50%。
* 状态存 tweaks.json["note_custom"]：{"baseline": {palette,tap,ln}, "applied": {target: {params,
  fields, files, base}}}。只有「参数 != 默认值」的格子才会生成并覆盖；已覆盖的格子改回默认值时
  撤销覆盖、恢复原 Notes 基准；默认且未覆盖的格子完全不动。
* 生成物只写 Custom/NoteCustom/；原图/Notes 素材/预设图不改。恢复默认 = 撤销全部覆盖。
"""
from collections import OrderedDict
import hashlib
import io
import json
import os
import re

import numpy as np
from PIL import Image

from data import tweaks as _tw

CUSTOM_DIR = "Custom/NoteCustom"
PXU = 3.2
BASE_W = 74.0                 # 逻辑基准轨宽（纹理按此宽度渲染；游戏再按列宽等比拉伸）
CANVAS_W = int(round(BASE_W * PXU))   # 237 px
RECIPE_VERSION = 1
MANIFEST = "manifest.json"

TAP_TARGETS = ("1", "2", "S", "1H", "2H", "SH")
LN_TARGETS = ("1L", "2L", "SL")
ALL_TARGETS = TAP_TARGETS + LN_TARGETS
TARGET_LABELS = {
    "1": "note 1", "2": "note 2", "S": "note S",
    "1H": "LN 1H", "2H": "LN 2H", "SH": "LN SH",
    "1L": "LN 1L", "2L": "LN 2L", "SL": "LN SL",
}
GRID_ROWS = (
    ("1", "2", "S"),
    ("1H", "2H", "SH"),
    ("1L", "2L", "SL"),
)

TAP_DEFAULTS = {"color": "#ffffff", "width": 100.0, "height": 50.0,
                "radius": 0.0, "opacity": 100.0}
LN_DEFAULT_OPACITY = 100.0
LN_DEFAULT_COLOR = "#ffffff"


def _core():
    import skin_customizer as sc
    return sc


# --------------------------------------------------------------------------- #
# 默认值 / 参数归一化
# --------------------------------------------------------------------------- #
def target_kind(target):
    if target in ("1", "2", "S"):
        return "tap"
    if target in ("1H", "2H", "SH"):
        return "head"
    return "body"


def target_type(target):
    """'1H' -> '1'；'SL' -> 'S'。"""
    return target[:-1] if target.endswith(("H", "L")) else target


def _norm_color(s):
    s = str(s or "#ffffff").strip().lower()
    if not s.startswith("#"):
        s = "#" + s
    if not re.match(r"^#[0-9a-f]{6}$", s):
        s = "#ffffff"
    return s


def normalize_params(target, params):
    """把 Tk 变量/JSON 一律归一成 JSON 安全的数值。"""
    p = dict(params or {})
    if target_kind(target) in ("tap", "head"):
        base = TAP_DEFAULTS
        return {
            "color": _norm_color(p.get("color", base["color"])),
            "width": round(float(p.get("width", base["width"])), 2),
            "height": round(float(p.get("height", base["height"])), 2),
            "radius": round(float(p.get("radius", base["radius"])), 2),
            "opacity": round(float(p.get("opacity", base["opacity"])), 2),
        }
    return {
        "color": _norm_color(p.get("color", LN_DEFAULT_COLOR)),
        "width": round(float(p.get("width", 94.0)), 2),
        "opacity": round(float(p.get("opacity", LN_DEFAULT_OPACITY)), 2),
    }


def params_equal(a, b):
    if set(a) != set(b):
        return False
    for k in a:
        if k == "color":
            if _norm_color(a[k]) != _norm_color(b[k]):
                return False
        elif abs(float(a[k]) - float(b[k])) > 1e-6:
            return False
    return True


# --------------------------------------------------------------------------- #
# 状态读写
# --------------------------------------------------------------------------- #
def load_state(root):
    d = _tw.load_tweaks(root)
    st = d.get("note_custom") or {}
    return {"baseline": st.get("baseline"), "applied": dict(st.get("applied") or {})}


def _save_state(root, state):
    d = _tw.load_tweaks(root)
    if state.get("applied"):
        d["note_custom"] = {"baseline": state.get("baseline"),
                            "applied": state["applied"]}
    else:
        d.pop("note_custom", None)
    _tw.save_tweaks(root, d)


def has_custom(root):
    return bool(load_state(root).get("applied"))


def custom_files(root):
    out = []
    for ent in load_state(root).get("applied", {}).values():
        out += list(ent.get("files") or [])
    return out


# --------------------------------------------------------------------------- #
# 几何 / 文件
# --------------------------------------------------------------------------- #
def _resolve_file(root, value):
    """把 ini 里的 NoteImage 值解析成磁盘上的 png 路径（可能带 -0 帧）。"""
    if not value:
        return None
    v = value.replace("\\", "/").strip()
    p = os.path.join(root, *v.split("/"))
    if os.path.isfile(p):
        return p
    for ext in (".png", ".jpg", ".jpeg"):
        if os.path.isfile(p + ext):
            return p + ext
    return None


def _anim_frames(root, base_file):
    """返回 (frames, is_anim)。base_file 是不带扩展的 png 路径或带 .png 的路径。"""
    base = base_file[:-4] if base_file.lower().endswith(".png") else base_file
    frames = []
    for i in range(0, 64):
        fp = "%s-%d.png" % (base, i)
        if os.path.isfile(fp):
            frames.append(fp)
        elif i > 0:
            break
    if frames:
        return frames, True
    if os.path.isfile(base + ".png"):
        return [base + ".png"], False
    return [], False


def _ln_source_frames(root, value):
    """解析 LN 身体基准值：支持单图与 -0..-n 动画帧（o2jam 没有无后缀的基础图）。"""
    v = str(value or "").replace("\\", "/").strip()
    if not v:
        return [], False
    base = os.path.join(root, *v.split("/"))
    if base.lower().endswith(".png"):
        base = base[:-4]
    frames = []
    for i in range(0, 64):
        fp = "%s-%d.png" % (base, i)
        if os.path.isfile(fp):
            frames.append(fp)
        elif i > 0:
            break
    if frames:
        return frames, True
    for ext in (".png", ".jpg", ".jpeg"):
        if os.path.isfile(base + ext):
            return [base + ext], False
    return [], False


def _alpha_bbox(alpha):
    ys, xs = np.nonzero(alpha > 0)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


_WIDTH_PCT_CACHE = OrderedDict()
_WIDTH_PCT_CACHE_LIMIT = 128


def _visible_width_pct(path):
    try:
        st = os.stat(path)
        key = (os.path.abspath(path), st.st_mtime_ns, st.st_size)
        if key in _WIDTH_PCT_CACHE:
            _WIDTH_PCT_CACHE.move_to_end(key)
            return _WIDTH_PCT_CACHE[key]
        with Image.open(path) as im:
            w, h = im.size
            bb = im.convert("RGBA").getchannel("A").getbbox()
        value = None if not bb else max(1, int(round(100.0 * (bb[2] - bb[0]) / float(w))))
        _WIDTH_PCT_CACHE[key] = value
        while len(_WIDTH_PCT_CACHE) > _WIDTH_PCT_CACHE_LIMIT:
            _WIDTH_PCT_CACHE.popitem(last=False)
        return value
    except Exception:
        return None


def _baseline_paths(root, baseline):
    """当前 Notes 基准的 (palette, tap, ln) 与文件前缀。"""
    if not baseline:
        return None
    pal = baseline.get("palette")
    tap = baseline.get("tap")
    ln = baseline.get("ln")
    if not (pal and ln):
        return None
    sc = _core()
    prefix, ndir = sc._notes_prefix_and_dir(root)
    return {"palette": pal, "tap": tap, "ln": ln,
            "prefix": prefix, "dir": ndir}


def _ln_default_width(root, baseline, note_type):
    info = _baseline_paths(root, baseline)
    if info:
        val = "%s/%s/%s/mania-note%sL" % (info["prefix"], info["palette"], info["ln"], note_type)
        frames, _anim = _ln_source_frames(root, val)
        if frames:
            pct = _visible_width_pct(frames[0])
            if pct is not None:
                return float(max(1, min(100, pct)))
    return 94.0


def defaults_for(root, baseline=None):
    """九格默认值。tap/H 固定；LN 身体宽度 = 当前应用样式可见宽度。"""
    if baseline is None:
        baseline = load_state(root).get("baseline")
    if baseline is None:
        try:
            sel = _core().current_notes_selection(root)
            if sel:
                baseline = {"palette": sel[0], "tap": sel[1], "ln": sel[2]}
        except Exception:
            baseline = None
    out = {}
    for t in TAP_TARGETS:
        out[t] = dict(TAP_DEFAULTS)
    for t in LN_TARGETS:
        nt = target_type(t)
        out[t] = {"color": LN_DEFAULT_COLOR,
                  "width": _ln_default_width(root, baseline, nt),
                  "opacity": LN_DEFAULT_OPACITY}
    return out


def load_controls(root):
    """返回 (controls, defaults, state)：已覆盖的格子显示已应用参数，其余显示默认值。"""
    state = load_state(root)
    defaults = defaults_for(root, state.get("baseline"))
    controls = {t: dict(defaults[t]) for t in ALL_TARGETS}
    for t, ent in state.get("applied", {}).items():
        if t in controls:
            controls[t] = normalize_params(t, ent.get("params") or defaults[t])
    return controls, defaults, state


# --------------------------------------------------------------------------- #
# 渲染：tap / H（从零圆角矩形）
# --------------------------------------------------------------------------- #
def _sig(obj):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def render_tap(params):
    """按参数渲染一张 RGBA 高分辨率图（237 px 宽基准画布）。"""
    p = normalize_params("1", params)
    rgb = _tw.hex_to_rgb(p["color"])
    w_pct, h_pct = p["width"], p["height"]
    r_pct, op_pct = p["radius"], p["opacity"]
    if w_pct <= 0 or h_pct <= 0 or op_pct <= 0:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    cw = CANVAS_W
    ch = max(1, int(round(h_pct / 100.0 * BASE_W * PXU)))
    content_w = max(0.0, w_pct / 100.0 * cw)
    if content_w <= 0:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    rad = max(0.0, r_pct / 100.0 * min(content_w, ch) / 2.0)
    rad = min(rad, min(content_w, ch) / 2.0)
    xs = np.arange(cw, dtype=np.float64) + 0.5
    ys = np.arange(ch, dtype=np.float64) + 0.5
    X, Y = np.meshgrid(xs, ys)
    dx = np.abs(X - cw / 2.0) - (content_w / 2.0 - rad)
    dy = np.abs(Y - ch / 2.0) - (ch / 2.0 - rad)
    outside = np.sqrt(np.maximum(dx, 0.0) ** 2 + np.maximum(dy, 0.0) ** 2)
    dist = outside + np.minimum(np.maximum(dx, dy), 0.0) - rad
    cov = np.clip(0.5 - dist, 0.0, 1.0)
    alpha = np.clip(np.round(cov * op_pct / 100.0 * 255.0), 0, 255).astype(np.uint8)
    arr = np.zeros((ch, cw, 4), dtype=np.uint8)
    arr[:, :, 0] = rgb[0]
    arr[:, :, 1] = rgb[1]
    arr[:, :, 2] = rgb[2]
    arr[:, :, 3] = alpha
    return Image.fromarray(arr, "RGBA")


def tap_base_name(target, params):
    p = normalize_params(target, params)
    return "tap-%s-%s" % (target.lower(), _sig({"recipe": RECIPE_VERSION, "p": p}))


# --------------------------------------------------------------------------- #
# 渲染：LN 身体（沿用当前样式 alpha，纯换色 + 横向缩放）
# --------------------------------------------------------------------------- #
def _ln_sources_from_fields(root, fields):
    vals = []
    for _sec, _field, val in fields or []:
        if val and val not in vals:
            vals.append(val)
    if not vals:
        return None
    return vals[0]


def render_ln_body(root, target, params, source_value):
    """按当前样式源图 + 参数生成 LN 身体图；返回 (files_bytes{rel:bytes}, base_rel, ini_rel, sig)。

    source_value 是 ini 里的基准值（无扩展名，如 Assets/Notes/.../mania-note1L）；
    若带 -0..-n 帧则保留动画帧结构。
    """
    p = normalize_params(target, params)
    rgb = _tw.hex_to_rgb(p["color"])
    width_pct = p["width"]
    op_pct = p["opacity"]
    if width_pct <= 0 or op_pct <= 0:
        # 全透明：仍生成 1x1 透明图，保证 ini 目标存在
        data = _png_bytes(Image.new("RGBA", (1, 1), (0, 0, 0, 0)))
        src_key = str(source_value or "")
        sig = _sig({"recipe": RECIPE_VERSION, "kind": "ln", "p": p, "src": src_key})
        base = "ln-%s-%s" % (target.lower(), sig)
        rel = "%s/%s.png" % (CUSTOM_DIR, base)
        return {rel: data}, "Custom/NoteCustom/" + base, "Custom/NoteCustom/" + base, sig
    frames, is_anim = _ln_source_frames(root, source_value)
    if not frames:
        raise ValueError("LN body source not found: %r" % (source_value,))
    imgs = []
    for fp in frames:
        with Image.open(fp) as im:
            alpha = im.convert("RGBA").getchannel("A")
            imgs.append(np.array(alpha, dtype=np.uint8))
    gmax = max(int(a.max()) for a in imgs)
    if gmax <= 0:
        raise ValueError("LN body source is fully transparent: %s" % frames[0])
    # 每帧只做一次 bbox 扫描；用全部帧的并集 x 范围保持帧间对齐
    boxes = [b for b in (_alpha_bbox(a) for a in imgs) if b is not None]
    x0 = min(b[0] for b in boxes)
    x1 = max(b[2] for b in boxes)
    h = max(a.shape[0] for a in imgs)
    nw = CANVAS_W
    content_w = max(1, int(round(nw * width_pct / 100.0)))
    src_key = "|".join(os.path.basename(f) for f in frames)
    sig = _sig({"recipe": RECIPE_VERSION, "kind": "ln", "p": p, "src": src_key})
    base = "ln-%s-%s" % (target.lower(), sig)
    files = {}
    for i, a in enumerate(imgs):
        ah = a.shape[0]
        crop = a[:, x0:x1]
        # 只横向缩放 alpha；RGB 用目标颜色（纯换色，不叠原色）
        ch_img = Image.fromarray(crop, "L").resize((content_w, ah), Image.LANCZOS)
        ca = np.asarray(ch_img, dtype=np.float32)
        ca = np.clip(ca, 0.0, float(gmax))  # 防止 LANCZOS 过冲超过原 alpha 峰值
        # 目标透明度：把原 alpha 峰值归一到 opacity%
        target_peak = op_pct / 100.0 * 255.0
        ca = ca / float(gmax) * target_peak
        ca = np.clip(np.round(ca), 0, 255).astype(np.uint8)
        canvas = np.zeros((max(h, ah), nw, 4), dtype=np.uint8)
        canvas[:, :, 0] = rgb[0]
        canvas[:, :, 1] = rgb[1]
        canvas[:, :, 2] = rgb[2]
        px = max(0, (nw - content_w) // 2)
        cw_use = min(content_w, nw - px)
        canvas[:ah, px:px + cw_use, 3] = ca[:, :cw_use]
        # Encode one frame at a time so an animated LN never holds every RGBA canvas at once.
        suffix = "-%d" % i if is_anim else ""
        files["%s/%s%s.png" % (CUSTOM_DIR, base, suffix)] = _png_bytes(Image.fromarray(canvas, "RGBA"))
    ini_rel = "Custom/NoteCustom/" + base
    return files, "Custom/NoteCustom/" + base, ini_rel, sig


def _png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


# --------------------------------------------------------------------------- #
# ini 字段：按 note 类型映射到各 [Mania] 段的 NoteImageN / NH / NL
# --------------------------------------------------------------------------- #
def _read_ini(root):
    sc = _core()
    return sc._read_ini(os.path.join(root, "skin.ini"))


def _write_ini(root, text, bom, crlf):
    sc = _core()
    sc._write_ini(os.path.join(root, "skin.ini"), text, bom, crlf)


def _split_sections(text):
    parts = re.split(r"(?m)(?=^\[Mania\]\s*$)", text)
    return parts[0], parts[1:]


def iter_fields(root, target):
    """返回 [(sec_idx, field_name)]：把某个目标映射到所有段里该 note 类型的字段。"""
    sc = _core()
    text, _bom, _crlf = _read_ini(root)
    _head, sections = _split_sections(text)
    kind = target_kind(target)
    suffix = "" if kind == "tap" else ("H" if kind == "head" else "L")
    typ = target_type(target)
    out = []
    for si, sec in enumerate(sections):
        k = sc._section_key(sec)
        if k is None:
            continue
        try:
            colors = sc._column_colors(k)
        except Exception:
            continue
        for i, c in enumerate(colors):
            if str(c) == typ:
                out.append((si, "NoteImage%d%s" % (i, suffix)))
    return out


def _get_field_values(root, fields):
    sc = _core()
    text, _bom, _crlf = _read_ini(root)
    _head, sections = _split_sections(text)
    vals = []
    for si, field in fields:
        if si < 0 or si >= len(sections):
            continue
        val = sc._section_field(sections[si], field)
        vals.append((si, field, val))
    return vals


def _apply_field_changes(root, changes):
    """changes: {(sec_idx, field): value or None(remove)}；仅文本有变化才写。"""
    sc = _core()
    path = os.path.join(root, "skin.ini")
    text, bom, crlf = _read_ini(root)
    head, sections = _split_sections(text)
    for (si, field), val in sorted(changes.items()):
        if si < 0 or si >= len(sections):
            continue
        lines = sections[si].split("\n")
        pat = re.compile(r"(?i)^\s*" + re.escape(field) + r"\s*:")
        found = any(pat.match(l) for l in lines)
        if val is None:
            lines = [l for l in lines if not pat.match(l)]
        elif found:
            lines = [(("   %s: %s" % (field, val)) if pat.match(l) else l) for l in lines]
        else:
            # 插在同 NoteImageN 后面；找不到就放段尾
            idx = None
            m = re.match(r"(?i)^\s*(NoteImage\d+)", field)
            basep = re.compile(r"(?i)^\s*" + re.escape(m.group(1)) + r"\s*:") if m else None
            if basep:
                for i, l in enumerate(lines):
                    if basep.match(l):
                        idx = i + 1
                        break
            if idx is None:
                idx = len(lines)
            lines.insert(idx, "   %s: %s" % (field, val))
        sections[si] = "\n".join(lines)
    new = head.rstrip("\n") + "\n\n" + "\n\n".join(s.strip("\n") for s in sections) + "\n"
    if new != text:
        _write_ini(root, new, bom, crlf)
    return new != text


def _atomic_write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _fields_match(root, target, ent):
    """当前 ini 中该目标映射到的所有字段（含布局变化后的新列）是否都指向该格子的 base。"""
    for sec_i, field in iter_fields(root, target):
        vals = _get_field_values(root, [(sec_i, field)])
        if not vals or vals[0][2] != ent.get("base"):
            return False
    return True


def _rebase_fields(root, target, old_fields):
    """当前 ini 的段/列结构变化后，把已保存的基准字段表重新对齐到当前段/列。

    正常布局（只改 ColumnWidth/HitPosition）键集合完全一致 → 原样返回；
    若 Keys/段数变化导致字段增删，保留同键基准值，新字段用当前值（或其同类的基准值）。
    """
    cur = iter_fields(root, target)
    if [(si, f) for si, f, _v in old_fields or []] == [(si, f) for si, f in cur]:
        return old_fields
    base_by_key = {(si, f): v for si, f, v in (old_fields or [])}
    fallback = next((v for _si, _f, v in (old_fields or []) if v), None)
    out = []
    for si, f in cur:
        vals = _get_field_values(root, [(si, f)])
        curval = vals[0][2] if vals else None
        bv = base_by_key.get((si, f))
        if bv is None:
            bv = curval if not (curval or "").startswith("Custom/NoteCustom/") else fallback
        out.append((si, f, bv))
    return out


# --------------------------------------------------------------------------- #
# 应用 / 恢复
# --------------------------------------------------------------------------- #
def apply_controls(root, controls, baseline=None):
    """按九格控件当前值应用。

    - 参数 != 默认值：生成并覆盖该格；
    - 参数 == 默认值且该格已有覆盖：撤销覆盖，恢复原 Notes 基准图片；
    - 参数 == 默认值且该格无覆盖：完全不动。
    返回 info dict。
    """
    state = load_state(root)
    if baseline is None:
        baseline = state.get("baseline")
    if baseline is None:
        try:
            sel = _core().current_notes_selection(root)
            if sel:
                baseline = {"palette": sel[0], "tap": sel[1], "ln": sel[2]}
        except Exception:
            baseline = None
    defaults = defaults_for(root, baseline)
    applied = state.get("applied", {})
    changes = {}
    info = {"changed": [], "reverted": [], "skipped": [], "files": [],
            "deleted": [], "ini_written": False, "baseline": baseline}
    new_files = {}   # abs path -> bytes
    del_files = set()

    for target in ALL_TARGETS:
        raw = controls.get(target, defaults[target]) if controls else defaults[target]
        params = normalize_params(target, raw)
        is_def = params_equal(params, defaults[target])
        ent = applied.get(target)
        old_fields = ent.get("fields") if ent else None
        if is_def:
            if ent:
                for sec_i, field, base_val in old_fields or []:
                    changes[(sec_i, field)] = base_val
                del_files.update(ent.get("files") or [])
                applied.pop(target, None)
                info["reverted"].append(target)
            else:
                info["skipped"].append(target)
            continue
        # non-default: custom
        if ent and params_equal(params, normalize_params(target, ent.get("params") or {})):
            # 参数没变：若文件还在且基字段没变，直接复用
            ok = all(os.path.isfile(os.path.join(root, *f.split("/"))) for f in (ent.get("files") or []))
            if ok and _fields_match(root, target, ent):
                info["skipped"].append(target)
                continue
        # baseline fields: 已有覆盖用保存的；否则读当前 ini
        if ent and old_fields:
            fields = _rebase_fields(root, target, old_fields)
        else:
            fields = []
            for sec_i, field in iter_fields(root, target):
                vals = _get_field_values(root, [(sec_i, field)])
                fields.append((sec_i, field, vals[0][2] if vals else None))
        # generate
        if target_kind(target) in ("tap", "head"):
            im = render_tap(params)
            base = tap_base_name(target, params)
            rel = "%s/%s.png" % (CUSTOM_DIR, base)
            data = _png_bytes(im)
            files = {rel: data}
            ini_val = "Custom/NoteCustom/" + base
        else:
            src_val = _ln_sources_from_fields(root, fields)
            files, _base_rel, ini_val, _sig = render_ln_body(root, target, params, src_val)
        for rel, data in files.items():
            new_files[os.path.join(root, *rel.split("/"))] = data
        old_files = set(ent.get("files") or []) if ent else set()
        for f in old_files - set(files):
            del_files.add(f)
        for sec_i, field, _base_val in fields:
            changes[(sec_i, field)] = ini_val
        applied[target] = {"params": params, "fields": fields,
                           "files": sorted(files), "base": ini_val}
        info["changed"].append(target)
        info["files"] += sorted(files)

    # 写生成文件（先全部算好；此处才开始落盘）
    for ap, data in new_files.items():
        _atomic_write(ap, data)
    for rel in del_files:
        try:
            os.remove(os.path.join(root, *rel.split("/")))
        except OSError:
            pass
    info["deleted"] = sorted(del_files)
    if changes:
        info["ini_written"] = _apply_field_changes(root, changes)
    state["baseline"] = baseline
    state["applied"] = applied
    _save_state(root, state)
    return info


def revert_all(root):
    """撤销全部自定义覆盖 → 回到当前 Notes 基准；返回 info。"""
    state = load_state(root)
    if not state.get("applied"):
        return {"ok": True, "changed": [], "deleted": [], "ini_written": False}
    changes = {}
    del_files = set()
    for target, ent in state["applied"].items():
        for sec_i, field, base_val in _rebase_fields(root, target, ent.get("fields") or []):
            changes[(sec_i, field)] = base_val
        del_files.update(ent.get("files") or [])
    for rel in del_files:
        try:
            os.remove(os.path.join(root, *rel.split("/")))
        except OSError:
            pass
    wrote = _apply_field_changes(root, changes) if changes else False
    _save_state(root, {"baseline": state.get("baseline"), "applied": {}})
    return {"ok": True, "changed": [], "reverted": sorted(state.get("applied", {})),
            "deleted": sorted(del_files), "ini_written": wrote}


def reapply_state(root, state=None):
    """按 tweaks.json 里的 note_custom 状态把自定义图/字段重新对齐到根 ini。

    用于预设应用（可能只带状态/图而未恢复 skin.ini 快照）。返回 info。
    """
    if state is None:
        state = load_state(root)
    applied = state.get("applied") or {}
    if not applied:
        return {"ok": True, "changed": [], "reverted": [], "skipped": [], "files": []}
    # 现状下的默认值（基于保存的 baseline）
    baseline = state.get("baseline")
    defaults = defaults_for(root, baseline)
    controls = {t: dict(defaults[t]) for t in ALL_TARGETS}
    for t, ent in applied.items():
        if t in controls:
            controls[t] = normalize_params(t, ent.get("params") or defaults[t])
    # 若根 ini 已指向生成物（preset skin.ini 快照已恢复），仍需确认文件存在；
    # apply_controls 对参数未变且文件存在会跳过，对缺文件会重生成。
    # 但已覆盖条目的 fields 可能来自旧布局；按当前 ini 重新计算 baseline 字段。
    if state.get("applied"):
        for t, ent in list(state["applied"].items()):
            cur_fields = []
            for sec_i, field in iter_fields(root, t):
                vals = _get_field_values(root, [(sec_i, field)])
                v = vals[0][2] if vals else None
                # 如果当前 ini 已被快照写成自定义路径，不能当 baseline；保留旧 fields
                if v and v.startswith("Custom/NoteCustom/"):
                    cur_fields = ent.get("fields") or []
                    break
                cur_fields.append((sec_i, field, v))
            else:
                ent["fields"] = cur_fields
        _save_state(root, state)
    return apply_controls(root, controls, baseline=baseline)


def drop_state_only(root):
    """只清掉 note_custom 状态与生成图，不改 ini（预设的 ini 快照/notes 重写已建立基准）。"""
    state = load_state(root)
    del_files = []
    for ent in state.get("applied", {}).values():
        for rel in ent.get("files") or []:
            try:
                os.remove(os.path.join(root, *rel.split("/")))
            except OSError:
                pass
            del_files.append(rel)
    d = _tw.load_tweaks(root)
    d.pop("note_custom", None)
    _tw.save_tweaks(root, d)
    return {"ok": True, "changed": [], "reverted": sorted(state.get("applied", {})),
            "deleted": sorted(del_files), "ini_written": False}
