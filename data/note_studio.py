# -*- coding: utf-8 -*-
"""Notes 形状库 / 配色脚本 / 方案（dev9 新模型）。

设计口径（与用户确认）
----------------------
* 形状与配色解耦：形状只存 alpha 蒙版或高分辨率几何配方；配色文件存 9 个 RGBA
  （Tap 1/2/S、H 1H/2H/SH、L 1L/2L/SL）+ 每槽独立描边色与宽度（默认纯白/0；旧配色共享值继续兼容）。
* 通用形状：内置形状来自 data/note_masks/ 的 alpha 蒙版（无颜色）；自定义形状
  来自 Note 设计器的配方（Tap/H 圆角矩形 + 内描边；LN 底形蒙版 + 宽度）。
* 方案是快照：形状配方 + 9 个 RGBA + 描边色；生成后不随原配色/原形状修改。
* 应用方案时真正生成 PNG（写到 Custom/NoteStudio/rendered/<scheme-id>/）并改
  root skin.ini 的 NoteImage 字段；旧文件交给既有备份快照机制。
* 专用方案（O2jam / 外部导入）保留完整彩色位图，不参与配色。
"""
from collections import OrderedDict
import copy
import hashlib
import io
import json
import math
import os
import re
import shutil
import time

import numpy as np
from PIL import Image, ImageFilter

from data import note_custom as _nc
from data import tweaks as _tw
from data import column_colors as _cc

STUDIO_DIR = "Custom/NoteStudio"
RENDER_DIR = STUDIO_DIR + "/rendered"
MASK_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "note_masks")
STATE_KEY = "note_studio"

PXU = _nc.PXU                 # 3.2 px / 逻辑单位
BASE_W = _nc.BASE_W           # 74.0
CANVAS_W = _nc.CANVAS_W       # 237：Tap/H 画布
LN_TEXTURE_W = 128            # 所有最终 L 贴图的完整宽度（含左右透明列）
LN_HEIGHT = 32800
LN_PREVIEW_SLICE_ROWS = 8192
PERCY_MASK_NAME = "ln_percy.png"
PERCY_DEFAULT_THROW = 100
PERCY_MIN_THROW = 0
PERCY_MAX_THROW = 200
PERCY_PREVIEW_ROWS = 260

TAP_TYPES = ("1", "2", "S")
HEAD_TARGETS = ("1H", "2H", "SH")
BODY_TARGETS = ("1L", "2L", "SL")
BODY_KEYS = ("1", "2", "S")
COLOR_KEYS = TAP_TYPES + HEAD_TARGETS + BODY_TARGETS
TARGET_LABELS = {
    "1": "note 1", "2": "note 2", "S": "note S",
    "1H": "LN 1H", "2H": "LN 2H", "SH": "LN SH",
    "1L": "LN 1L", "2L": "LN 2L", "SL": "LN SL",
}
OUTLINE_DEFAULT = "#ffffff"
OUTLINE_PCT_MAX = 45.0
NOTE_BASE = {"1": "mania-note1", "2": "mania-note2", "S": "mania-noteS"}


def _type_key(c):
    """_column_colors() 里的 1/2 是 int；统一成 '1'/'2'/'S'。"""
    return "S" if str(c) == "S" else str(int(c))

# --------------------------------------------------------------------------- #
# 内置配色（9 个 RGBA 槽 + 旧式共享描边字段）。alpha 保留各配色原有观感：
# Pastel: Tap 80% / H 100% / L 50%；Vivid、Monochrome: Tap/H 100% / L 50%。
# --------------------------------------------------------------------------- #
FACTORY_PALETTES = {
    "pastel": {
        "id": "pastel", "name": "Pastel", "outline": "#ffffff",
        "colors": {
            "1": "#ffffffcc", "2": "#80bfffcc", "S": "#ffdf80cc",
            "1H": "#ffffffff", "2H": "#80bfffff", "SH": "#ffdf80ff",
            "1L": "#f2f2f280", "2L": "#e5f2ff80", "SL": "#fff9e580",
        },
    },
    "vivid": {
        "id": "vivid", "name": "Vivid", "outline": "#ffffff",
        "colors": {
            "1": "#ffffffff", "2": "#40cfffff", "S": "#ffcf40ff",
            "1H": "#ffffffff", "2H": "#00bfffff", "SH": "#ffbf00ff",
            "1L": "#f2f2f280", "2L": "#e5f8ff80", "SL": "#fff8e580",
        },
    },
    "monochrome": {
        "id": "monochrome", "name": "Monochrome", "outline": "#ffffff",
        "colors": {
            "1": "#ffffffff", "2": "#ffffffff", "S": "#ffffffff",
            "1H": "#99ccffff", "2H": "#99ccffff", "SH": "#99ccffff",
            "1L": "#3f9eff80", "2L": "#3f9eff80", "SL": "#3f9eff80",
        },
    },
}

# --------------------------------------------------------------------------- #
# 内置形状（alpha 蒙版；文件位于 data/note_masks/）
#   kind=tap：tap_mask + 可选 head_mask（同一 Tap 形状包携带 H）
#   kind=ln ：ln_mask + width（默认可见宽度占轨宽百分比）+ 可选 head_mask
#   gap：形状自身是否留出横向缝隙（用于同色轨道提示）
# --------------------------------------------------------------------------- #
BUILTIN_SHAPES = {
    "Tap- bold": {"kind": "tap", "builtin": True, "tap_mask": "tap_bold.png",
                  "head_mask": "tap_bold_H.png", "gap": False, "outline_pct": 0.0},
    "Tap- bold (Separated)": {"kind": "tap", "builtin": True, "tap_mask": "tap_bold_mono.png",
                         "head_mask": "tap_bold_mono_H.png", "gap": True, "outline_pct": 0.0},
    "Tap- light": {"kind": "tap", "builtin": True, "tap_mask": "tap_light.png",
                   "head_mask": "tap_light_H.png", "gap": False, "outline_pct": 0.0},
    "Tap- light (Separated)": {"kind": "tap", "builtin": True, "tap_mask": "tap_light_mono.png",
                          "head_mask": "tap_light_mono_H.png", "gap": True, "outline_pct": 0.0},
    "Tap- round": {"kind": "tap", "builtin": True, "tap_mask": "tap_round.png",
                   "head_mask": "tap_round_H.png", "gap": True, "outline_pct": 0.0},
    "Tap- circle": {"kind": "tap", "builtin": True, "tap_mask": "circle.png",
                    "head_mask": "circle_H.png", "gap": True, "outline_pct": 0.0},
    "LN- square": {"kind": "ln", "builtin": True, "ln_mask": "ln_square.png",
                   "width": 95.0, "head_mask": None, "gap": False},
    "LN- gradient": {"kind": "ln", "builtin": True, "ln_mask": "ln_gradient_L.png",
                     "width": 95.0, "head_mask": "ln_gradient_H.png", "gap": False},
    "LN- nail": {"kind": "ln", "builtin": True, "ln_mask": "ln_nail.png",
                 "width": 80.0, "head_mask": None, "gap": False},
    "LN- percy": {"kind": "ln", "builtin": True, "ln_mask": "ln_percy.png",
                  "width": 81.25, "head_mask": None, "gap": True},
    "LN- circle": {"kind": "ln", "builtin": True, "ln_mask": "ln_circle.png",
                   "width": 80.0, "head_mask": "circle_H.png", "gap": True},
    "LN- classic": {"kind": "ln", "builtin": True, "ln_mask": "ln_classic_L.png",
                    "width": 95.0, "head_mask": "ln_classic_H.png", "gap": True},
    "LN- line": {"kind": "ln", "builtin": True, "ln_mask": "ln_line.png",
                 "width": 15.0, "head_mask": None, "gap": True},
    "LN- dash": {"kind": "ln", "builtin": True, "ln_mask": "ln_dash.png",
                 "width": 15.0, "head_mask": None, "gap": True},
}
BUILTIN_TAP_SHAPES = [n for n, s in BUILTIN_SHAPES.items() if s["kind"] == "tap"]
BUILTIN_LN_SHAPES = [n for n, s in BUILTIN_SHAPES.items() if s["kind"] == "ln"]
LEGACY_SHAPE_ALIASES = {"Tap- bold (Mono)": "Tap- bold (Separated)",
                        "Tap- light (Mono)": "Tap- light (Separated)"}
LN_BASE_CHOICES = ["LN- square", "LN- nail", "LN- percy", "LN- circle",
                   "LN- classic", "LN- line", "LN- dash"]

# 内置专用方案（保留完整彩色位图；O2jam style 继续使用 Vivid 的 o2jam 美术）
O2JAM_SOURCES = {
    "tap": "Assets/Notes/Vivid Palette/Tap- o2jam",
    "ln": "Assets/Notes/Vivid Palette/LN- o2jam",
}
FACTORY_FIXED = {
    "fx_o2jam": {
        "id": "fx_o2jam", "name": "O2jam style", "kind": "fixed", "fixed": "o2jam",
    },
}

PALETTE_SCHEMA = 2
FIXED_SCHEMA = 2


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def _core():
    import skin_customizer as sc
    return sc


def _short_hash(obj, n=8):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:n]


def norm_hex_rgb(s, default="#ffffff"):
    s = str(s or default).strip().lower()
    if not s.startswith("#"):
        s = "#" + s
    if not re.match(r"^#[0-9a-f]{6}$", s):
        return default
    return s


def norm_hex_rgba(s, default="#ffffffff"):
    s = str(s or default).strip().lower()
    if not s.startswith("#"):
        s = "#" + s
    if re.match(r"^#[0-9a-f]{6}$", s):
        s += "ff"
    if not re.match(r"^#[0-9a-f]{8}$", s):
        return default
    return s


def parse_rgba(s):
    h = norm_hex_rgba(s)
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), int(h[7:9], 16))


def _png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=False)
    return buf.getvalue()


def _atomic_write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _mask_path(name):
    return os.path.join(MASK_DIR, name)


_MASK_CACHE = {}


def load_mask(name):
    """读取灰阶 alpha 蒙版 → float32 数组 (0..255)。"""
    if name in _MASK_CACHE:
        return _MASK_CACHE[name]
    p = _mask_path(name)
    with Image.open(p) as im:
        arr = np.asarray(im.convert("L"), dtype=np.float32)
    _MASK_CACHE[name] = arr
    return arr


def _percy_throw_rows(mask, throw_px, rows=None):
    """Shift a top-anchored Percy geometry down by throw_px; keep total height and fill the tail straight."""
    px = norm_percy_throw(throw_px)
    h, w = mask.shape
    out_h = h if rows is None else max(1, min(int(rows), h))
    out = np.zeros((out_h, w), dtype=mask.dtype)
    if px >= out_h:
        return out
    take = min(h - px, out_h - px)
    if take > 0:
        out[px:px + take] = mask[:take]
    if px + take < out_h:
        out[px + take:] = mask[h - 1]
    return out


_LN_GEOMETRY_CACHE = {}
_LN_FLAT_MASKS = {"ln_square.png": "block", "ln_gradient_L.png": "gradient", "ln_classic_L.png": "classic"}
_LN_ROUNDED = {"ln_circle.png", "ln_line.png"}
_LN_SUPERSAMPLE = 8
_LN_CURVE_SUPERSAMPLE = 16
_LN_DASH_PITCH = 37.5
_LN_NAIL_SLOPE = 66.0 / 104.0       # native nail: 66 rows to grow from its 2px apex to 104px
# First visible body row for rebuilt geometry; each shape meets the barline at its own baseline.
_LN_BODY_TOP = {
    "ln_square.png": 28, "ln_gradient_L.png": 32, "ln_nail.png": 28,
    "ln_percy.png": 28, "ln_circle.png": 52, "ln_line.png": 27, "ln_dash.png": 24,
}
_GRADIENT_HEAD_VISIBLE_COLS = 226   # 237px H; 226/237 is just above L's 122/128, with transparent margins


def _coverage_alpha(coverage):
    return np.clip(np.rint(coverage * 255.0), 0, 255).astype(np.uint8)


def _rounded_cap_mask(width, top):
    """Rebuilt antialiased semicircle of the target width joined to an equally wide straight body."""
    out = np.zeros((LN_HEIGHT, LN_TEXTURE_W), dtype=np.uint8)
    radius = width / 2.0
    cx = LN_TEXTURE_W / 2.0
    sub = (np.arange(_LN_SUPERSAMPLE) + 0.5) / _LN_SUPERSAMPLE
    xs = np.arange(LN_TEXTURE_W, dtype=np.float32)[None, :, None] + sub[None, None, :]
    last = int(np.ceil(radius)) + 1
    stop = min(LN_HEIGHT, top + last + 1)
    for y in range(top, stop):
        ys = (y - top + sub)[:, None, None]
        dx = xs - cx
        dy = ys - radius
        inside = (dx * dx + dy * dy <= radius * radius) | ((ys >= radius) & (np.abs(dx) <= radius))
        out[y] = _coverage_alpha(inside.mean(axis=(0, 2)))
    if stop < LN_HEIGHT:
        out[stop:] = out[stop - 1]
    return out


def _nail_mask(width, top):
    """Rebuilt smooth antialiased pointed cone, joined to a straight body at the same width."""
    out = np.zeros((LN_HEIGHT, LN_TEXTURE_W), dtype=np.uint8)
    height = width * _LN_NAIL_SLOPE
    cx = LN_TEXTURE_W / 2.0
    sub = (np.arange(_LN_CURVE_SUPERSAMPLE) + 0.5) / _LN_CURVE_SUPERSAMPLE
    xs = np.arange(LN_TEXTURE_W, dtype=np.float32)[None, :, None] + sub[None, None, :]
    dx = xs - cx
    last = int(np.ceil(height)) + 1
    stop = min(LN_HEIGHT, top + last + 1)
    for y in range(top, stop):
        t = np.clip(((y - top + sub) / height)[:, None, None], 0.0, 1.0)
        half = (width / 2.0) * ((2.0 / 104.0) + (1.0 - 2.0 / 104.0) * t)
        inside = np.abs(dx) <= half
        out[y] = _coverage_alpha(inside.mean(axis=(0, 2)))
    if stop < LN_HEIGHT:
        out[stop:] = out[stop - 1]
    return out


def _percy_mask(width, throw_px=None):
    """Keep the original alpha silhouette, scaled proportionally and anchored at the Percy baseline."""
    src = load_mask(PERCY_MASK_NAME)
    native_top = int(np.argmax(src.max(axis=1) > 0))
    content = src[native_top:].astype(np.uint8)
    if width != src.shape[1]:
        new_h = max(1, int(round(content.shape[0] * width / float(src.shape[1]))))
        content = np.asarray(Image.fromarray(content, "L").resize((width, new_h), Image.LANCZOS), dtype=np.uint8)
    top = _LN_BODY_TOP[PERCY_MASK_NAME]
    canvas = np.zeros((LN_HEIGHT, LN_TEXTURE_W), dtype=np.uint8)
    px = (LN_TEXTURE_W - width) // 2
    take = min(LN_HEIGHT - top, content.shape[0])
    canvas[top:top + take, px:px + width] = content[:take]
    if take < LN_HEIGHT - top:
        canvas[top + take:, px:px + width] = content[-1]
    if throw_px is not None:
        throw = int(norm_percy_throw(throw_px))
        if throw:
            canvas = _percy_throw_rows(canvas, throw)
    return canvas


def _dash_mask(width, top):
    """Rebuilt round dashes thickened with width; keep the native 37.5-row rhythm."""
    out = np.zeros((LN_HEIGHT, LN_TEXTURE_W), dtype=np.uint8)
    radius = width / 2.0
    cx = LN_TEXTURE_W / 2.0
    x0 = max(0, int(np.floor(cx - radius)) - 1)
    x1 = min(LN_TEXTURE_W, int(np.ceil(cx + radius)) + 2)
    sub = (np.arange(_LN_SUPERSAMPLE) + 0.5) / _LN_SUPERSAMPLE
    xs = np.arange(x0, x1, dtype=np.float32)[None, :, None] + sub[None, None, :]
    dx = xs - cx
    count = int(np.ceil((LN_HEIGHT - top - radius - radius) / _LN_DASH_PITCH)) + 2
    for k in range(count):
        cy = top + radius + k * _LN_DASH_PITCH
        y0 = max(0, int(np.floor(cy - radius)))
        y1 = min(LN_HEIGHT, int(np.ceil(cy + radius)))
        for y in range(y0, y1):
            dy = (y + sub)[:, None, None] - cy
            cov = (dx * dx + dy * dy <= radius * radius).mean(axis=(0, 2))
            out[y, x0:x1] = np.maximum(out[y, x0:x1], _coverage_alpha(cov))
    return out


def _ln_geometry_mask(mask_name, width_pct, throw_px=None):
    """Rasterize final L alpha directly on 128 x 32800; width selects rebuilt geometry or alpha scaling."""
    pct = max(0.0, min(100.0, float(width_pct)))
    target_w = max(1, min(LN_TEXTURE_W, int(round(LN_TEXTURE_W * pct / 100.0))))
    px = (LN_TEXTURE_W - target_w) // 2
    key = (mask_name, target_w, int(norm_percy_throw(throw_px)) if mask_name == PERCY_MASK_NAME else None)
    cached = _LN_GEOMETRY_CACHE.get(key)
    if cached is not None:
        return cached
    top = _LN_BODY_TOP.get(mask_name, 0)
    if mask_name in _LN_ROUNDED:
        out = _rounded_cap_mask(target_w, top)
    elif mask_name == PERCY_MASK_NAME:
        out = _percy_mask(target_w, throw_px)
    elif mask_name == "ln_nail.png":
        out = _nail_mask(target_w, top)
    elif mask_name == "ln_dash.png":
        out = _dash_mask(target_w, top)
    else:
        out = _ln_shape_mask(mask_name, target_w, px, top)
    if len(_LN_GEOMETRY_CACHE) >= 8:
        _LN_GEOMETRY_CACHE.pop(next(iter(_LN_GEOMETRY_CACHE)))
    _LN_GEOMETRY_CACHE[key] = out
    return out


def _ln_shape_mask(mask_name, target_w, px, top):
    kind = _LN_FLAT_MASKS.get(mask_name)
    out = np.zeros((LN_HEIGHT, LN_TEXTURE_W), dtype=np.uint8)
    if kind == "classic":
        src = load_mask(mask_name)
        row = np.asarray(Image.fromarray(src.astype(np.uint8), "L").resize((target_w, 1), Image.LANCZOS), dtype=np.uint8)
        out = np.zeros((1, LN_TEXTURE_W), dtype=np.uint8)
        out[0, px:px + target_w] = row[0]
    elif kind == "block":
        out[top:, px:px + target_w] = 255
    elif kind == "gradient":
        src = load_mask(mask_name)
        native_top = int(np.argmax(src.max(axis=1) > 0))
        profile = src[native_top:, src.shape[1] // 2].astype(np.uint8)
        take = min(LN_HEIGHT - top, len(profile))
        out[top:top + take, px:px + target_w] = profile[:take, None]
        if top + take < LN_HEIGHT:
            out[top + take:, px:px + target_w] = profile[-1]
    return out


def percy_tail_preview(palette, throw_px, rows=PERCY_PREVIEW_ROWS,
                       width=32, height=86, gap=10):
    """Small RGBA preview of Percy's 1L/2L/SL tail caps for the designer panel."""
    full = _ln_geometry_mask(PERCY_MASK_NAME, BUILTIN_SHAPES["LN- percy"]["width"], throw_px)
    baseline = _ln_geometry_mask(PERCY_MASK_NAME, BUILTIN_SHAPES["LN- percy"]["width"], 0)
    top = int(np.argmax(baseline.max(axis=1) > 0))
    small = full[top:top + max(1, min(int(rows), LN_HEIGHT - top))]
    lanes = []
    for typ in TAP_TYPES:
        key = typ + "L"
        rgb = _fill_rgb(palette, key)
        alpha = _fill_alpha(palette, key)
        a = np.clip(np.round(small / 255.0 * alpha), 0, 255).astype(np.uint8)
        arr = np.empty((small.shape[0], small.shape[1], 4), dtype=np.uint8)
        arr[:, :, 0] = rgb[0]
        arr[:, :, 1] = rgb[1]
        arr[:, :, 2] = rgb[2]
        arr[:, :, 3] = a
        lanes.append(Image.fromarray(arr, "RGBA").resize((width, height), Image.LANCZOS))
    out = Image.new("RGBA", (len(lanes) * width + (len(lanes) - 1) * gap, height),
                    (0, 0, 0, 0))
    for i, lane in enumerate(lanes):
        out.alpha_composite(lane, (i * (width + gap), 0))
    return out


# --------------------------------------------------------------------------- #
# 状态读写
# --------------------------------------------------------------------------- #
def _factory_palette_record(pid):
    p = copy.deepcopy(FACTORY_PALETTES[pid])
    p.pop("builtin", None)
    return p


def _empty_state():
    return {"custom_palettes": {pid: _factory_palette_record(pid) for pid in ("monochrome", "pastel", "vivid")},
            "custom_shapes": {}, "schemes": [],
            "fixed_schemes": [copy.deepcopy(FACTORY_FIXED["fx_o2jam"])], "applied": {},
            "shape_aliases": {}, "deleted_builtin_shapes": [],
            "palette_schema": PALETTE_SCHEMA, "fixed_schema": FIXED_SCHEMA}


def norm_percy_throw(value, default=PERCY_DEFAULT_THROW):
    try:
        f = float(value)
        v = int(default) if not math.isfinite(f) else int(round(f))
    except (TypeError, ValueError):
        v = int(default)
    return max(PERCY_MIN_THROW, min(PERCY_MAX_THROW, v))


def load_state(root):
    d = _tw.load_tweaks(root)
    st = d.get(STATE_KEY) or {}
    out = _empty_state()
    raw_palettes = st.get("custom_palettes")
    existing_palettes = {pid: copy.deepcopy(p) for pid, p in raw_palettes.items() if isinstance(p, dict)} if isinstance(raw_palettes, dict) else {}
    for p in existing_palettes.values():
        p.pop("builtin", None)
    if st.get("palette_schema") == PALETTE_SCHEMA:
        out["custom_palettes"] = existing_palettes
    else:
        # Older saves kept factory palettes outside the library. Move them in
        # as ordinary records, applying any legacy display aliases/tombstones.
        aliases = st.get("palette_aliases") if isinstance(st.get("palette_aliases"), dict) else {}
        deleted = st.get("deleted_builtin_palettes") if isinstance(st.get("deleted_builtin_palettes"), list) else []
        records = {}
        for pid in ("monochrome", "pastel", "vivid"):
            if pid in existing_palettes:
                records[pid] = existing_palettes.pop(pid)
            elif pid not in deleted:
                rec = _factory_palette_record(pid)
                alias = aliases.get(pid)
                if isinstance(alias, str) and alias.strip():
                    rec["name"] = alias.strip()
                records[pid] = rec
        records.update(existing_palettes)
        out["custom_palettes"] = records
    out["palette_schema"] = PALETTE_SCHEMA
    if isinstance(st.get("custom_shapes"), dict):
        out["custom_shapes"] = dict(st["custom_shapes"])
    if isinstance(st.get("schemes"), list):
        out["schemes"] = list(st["schemes"])
    raw_fixed = st.get("fixed_schemes")
    existing_fixed = []
    if isinstance(raw_fixed, list):
        for f in raw_fixed:
            if isinstance(f, dict):
                f = copy.deepcopy(f)
                f.pop("builtin", None)
                existing_fixed.append(f)
    if st.get("fixed_schema") == FIXED_SCHEMA:
        out["fixed_schemes"] = existing_fixed
    else:
        deleted = st.get("deleted_builtin_fixed") if isinstance(st.get("deleted_builtin_fixed"), list) else []
        aliases = st.get("fixed_aliases") if isinstance(st.get("fixed_aliases"), dict) else {}
        records = []
        if not any(f.get("id") == "fx_o2jam" for f in existing_fixed) and "fx_o2jam" not in deleted:
            rec = copy.deepcopy(FACTORY_FIXED["fx_o2jam"])
            alias = aliases.get("fx_o2jam")
            if isinstance(alias, str) and alias.strip():
                rec["name"] = alias.strip()
            records.append(rec)
        records.extend(existing_fixed)
        out["fixed_schemes"] = records
    out["fixed_schema"] = FIXED_SCHEMA
    if isinstance(st.get("applied"), dict):
        out["applied"] = dict(st["applied"])
    raw = st.get("shape_aliases")
    if isinstance(raw, dict):
        out["shape_aliases"] = {bid: name.strip() for bid, name in raw.items()
                                if bid in BUILTIN_SHAPES and isinstance(name, str) and name.strip()}
    raw = st.get("deleted_builtin_shapes")
    if isinstance(raw, list):
        out["deleted_builtin_shapes"] = [bid for bid in BUILTIN_SHAPES if bid in raw]
    if "percy_throw_px" in st:
        out["percy_throw_px"] = norm_percy_throw(st.get("percy_throw_px"))
    return out


def save_state(root, state):
    d = _tw.load_tweaks(root)
    keep = _empty_state()
    keep["custom_palettes"] = copy.deepcopy(state.get("custom_palettes") or {})
    keep["fixed_schemes"] = copy.deepcopy(state.get("fixed_schemes") or [])
    for k in ("custom_shapes", "schemes", "applied", "shape_aliases", "deleted_builtin_shapes"):
        v = state.get(k)
        if v:
            keep[k] = v
    px = norm_percy_throw(state.get("percy_throw_px"))
    if px != PERCY_DEFAULT_THROW:
        keep["percy_throw_px"] = px
    d[STATE_KEY] = keep
    _tw.save_tweaks(root, d)


def get_percy_throw_px(root, state=None):
    st = state if state is not None else load_state(root)
    return norm_percy_throw(st.get("percy_throw_px"))


def set_percy_throw_px(root, px):
    state = load_state(root)
    state["percy_throw_px"] = norm_percy_throw(px)
    save_state(root, state)
    return state["percy_throw_px"]


# --------------------------------------------------------------------------- #
# 配色 / 形状 / 方案 库
# --------------------------------------------------------------------------- #
def norm_outline_pct(value, default=0.0):
    try:
        v = float(value)
    except Exception:
        v = float(default)
    if not math.isfinite(v):
        v = float(default)
    return round(max(0.0, min(OUTLINE_PCT_MAX, v)), 2)


def _normalized_outline_maps(pal, outlines=None, outline_pcts=None, fallback_pct=0.0):
    pal = pal or {}
    base_color = norm_hex_rgb(pal.get("outline"), OUTLINE_DEFAULT)
    color_map = outlines if outlines is not None else pal.get("outlines")
    pct_map = outline_pcts if outline_pcts is not None else pal.get("outline_pcts")
    if not isinstance(color_map, dict) and not isinstance(pct_map, dict):
        return None
    color_map = color_map if isinstance(color_map, dict) else {}
    pct_map = pct_map if isinstance(pct_map, dict) else {}
    base_pct = pal.get("outline_pct") if pal.get("outline_pct") is not None else fallback_pct
    return ({k: norm_hex_rgb(color_map.get(k), base_color) for k in COLOR_KEYS},
            {k: norm_outline_pct(pct_map.get(k), norm_outline_pct(base_pct)) for k in COLOR_KEYS})


def _palette_desc(pal):
    out = {"id": pal["id"], "name": pal["name"],
           "outline": norm_hex_rgb(pal.get("outline"), OUTLINE_DEFAULT),
           "colors": {k: norm_hex_rgba((pal.get("colors") or {}).get(k), "#ffffffff")
                      for k in COLOR_KEYS}}
    if pal.get("outline_pct") is not None:
        out["outline_pct"] = norm_outline_pct(pal.get("outline_pct"))
    maps = _normalized_outline_maps(pal)
    if maps is not None:
        out["outlines"], out["outline_pcts"] = maps
    return out


def palette_paint_snapshot(pal):
    """配色用于方案快照的部分：9 槽颜色/透明度 + 逐槽描边（旧配色沿用共享描边）。"""
    pal = pal or {}
    out = {"colors": {k: norm_hex_rgba((pal.get("colors") or {}).get(k), "#ffffffff") for k in COLOR_KEYS},
           "outline": norm_hex_rgb(pal.get("outline"), OUTLINE_DEFAULT)}
    if pal.get("outline_pct") is not None:
        out["outline_pct"] = norm_outline_pct(pal.get("outline_pct"))
    maps = _normalized_outline_maps(pal)
    if maps is not None:
        out["outlines"], out["outline_pcts"] = maps
    return out


def all_palettes(state):
    return [_palette_desc(p) for p in (state.get("custom_palettes") or {}).values()]


def palette_by_id(state, pid):
    if not pid:
        return None
    p = (state.get("custom_palettes") or {}).get(pid)
    return _palette_desc(p) if p else None


def palette_by_name(state, name):
    for p in all_palettes(state):
        if p["name"] == name or p["id"] == name:
            return p
    return None


def _unique_palette_name(state, name, exclude_id=None):
    name = (name or "").strip() or "My Palette"
    taken = {p["name"] for p in all_palettes(state) if p["id"] != exclude_id}
    if name not in taken:
        return name
    i = 2
    while "%s (%d)" % (name, i) in taken:
        i += 1
    return "%s (%d)" % (name, i)


def save_custom_palette(root, name, colors, outline=OUTLINE_DEFAULT, pid=None, outline_pct=None,
                        outlines=None, outline_pcts=None):
    state = load_state(root)
    pid = pid or ("pal_" + _short_hash({"name": name, "colors": colors, "t": time.time()}))
    entry = {
        "id": pid, "name": _unique_palette_name(state, name, exclude_id=pid),
        "outline": norm_hex_rgb(outline, OUTLINE_DEFAULT),
        "colors": {k: norm_hex_rgba((colors or {}).get(k), "#ffffffff") for k in COLOR_KEYS},
    }
    if outline_pct is not None:
        entry["outline_pct"] = norm_outline_pct(outline_pct)
    maps = _normalized_outline_maps(entry, outlines, outline_pcts, outline_pct)
    if maps is not None:
        entry["outlines"], entry["outline_pcts"] = maps
    state["custom_palettes"][pid] = entry
    save_state(root, state)
    return _palette_desc(entry)


def update_custom_palette(root, pid, colors, outline=OUTLINE_DEFAULT, outline_pct=None,
                          outlines=None, outline_pcts=None):
    """Update any palette record in place, preserving its id and name."""
    state = load_state(root)
    p = (state.get("custom_palettes") or {}).get(pid)
    if not p:
        raise ValueError("Palette not found: %r" % (pid,))
    p["colors"] = {k: norm_hex_rgba((colors or {}).get(k), "#ffffffff") for k in COLOR_KEYS}
    p["outline"] = norm_hex_rgb(outline, OUTLINE_DEFAULT)
    p["outline_pct"] = norm_outline_pct(outline_pct) if outline_pct is not None else norm_outline_pct(p.get("outline_pct"))
    maps = None if outlines is None and outline_pcts is None else _normalized_outline_maps(p, outlines, outline_pcts, outline_pct)
    if maps is None:
        p.pop("outlines", None); p.pop("outline_pcts", None)
    else:
        p["outlines"], p["outline_pcts"] = maps
    save_state(root, state)
    return _palette_desc(p)


def delete_custom_palette(root, pid):
    """Remove a palette record from this skin's library."""
    state = load_state(root)
    if pid in (state.get("custom_palettes") or {}):
        state["custom_palettes"].pop(pid)
        save_state(root, state)
        return True
    return False


def rename_palette(root, pid, name):
    """Rename any palette record, keeping its id and colours.

    Related internal scheme labels follow the new display name.
    """
    state = load_state(root)
    nm = (name or "").strip()
    if not nm:
        raise ValueError("Palette name cannot be empty.")
    p = (state.get("custom_palettes") or {}).get(pid)
    if not p:
        raise ValueError("Palette not found.")
    old_paint = palette_paint_snapshot(p)
    p["name"] = _unique_palette_name(state, nm, exclude_id=pid)
    # Generated schemes keep the palette's display name as a label. Older
    # entries have no palette_id, so identify those by their saved paint too.
    schemes = state.get("schemes") or []
    related = [s for s in schemes if s.get("palette_id") == pid or
               (not s.get("palette_id") and s.get("palette") == old_paint)]
    related_ids = {id(s) for s in related}
    taken = {s.get("name") for s in schemes if id(s) not in related_ids}
    for scheme in related:
        shape_name = (scheme.get("shape") or {}).get("name") or ""
        base = "%s - %s" % (p["name"], shape_name) if shape_name else p["name"]
        label = base
        i = 2
        while label in taken:
            label = "%s (%d)" % (base, i)
            i += 1
        scheme["name"] = label
        taken.add(label)
    save_state(root, state)
    return _palette_desc(p)


def rename_custom_palette(root, pid, name):
    """Backward-compatible alias for rename_palette."""
    return rename_palette(root, pid, name)


def palette_from_design(root, name, controls, outline=OUTLINE_DEFAULT, outline_pct=None,
                        outlines=None, outline_pcts=None):
    """Note 设计器九格 → 新配色（每格颜色/透明度；描边色与宽度可按槽独立，旧调用仍可传共享值）。"""
    colors = _palette_colors_from_controls(controls)
    return save_custom_palette(root, name, colors, outline=outline, outline_pct=outline_pct,
                               outlines=outlines, outline_pcts=outline_pcts)


def _palette_colors_from_controls(controls):
    colors = {}
    for k in COLOR_KEYS:
        p = (controls or {}).get(k) or {}
        rgb = norm_hex_rgb(p.get("color", "#ffffff"))
        try:
            a = int(round(max(0.0, min(100.0, float(p.get("opacity", 100.0)))) / 100.0 * 255.0))
        except Exception:
            a = 255
        colors[k] = "#%02x%02x%02x%02x" % (int(rgb[1:3], 16), int(rgb[3:5], 16),
                                           int(rgb[5:7], 16), a)
    return colors


def _unique_shape_name(state, name, exclude_name=None):
    name = (name or "").strip() or "Custom Shape"
    taken = set(LEGACY_SHAPE_ALIASES)
    for s in all_tap_shapes(state) + all_ln_shapes(state):
        if s.get("name") != exclude_name:
            taken.add(s.get("name"))
    if name not in taken:
        return name
    i = 2
    while "%s (%d)" % (name, i) in taken:
        i += 1
    return "%s (%d)" % (name, i)


def _builtin_shape_desc(state, original):
    s = copy.deepcopy(BUILTIN_SHAPES[original])
    s["name"] = (state.get("shape_aliases") or {}).get(original, original)
    s["id"] = original
    s["builtin"] = True
    return s


def _builtin_shape_name(state, ref):
    deleted = set(state.get("deleted_builtin_shapes") or [])
    if ref in BUILTIN_SHAPES and ref not in deleted:
        return ref
    for original in BUILTIN_SHAPES:
        if original not in deleted and _builtin_shape_desc(state, original)["name"] == ref:
            return original
    return None


def _shape_part(entry, kind):
    """把一个 'both' 整体形状拆成 tap/ln 视图；普通形状原样返回对应半边。"""
    if not isinstance(entry, dict):
        return None
    k = entry.get("kind")
    if k == kind:
        return copy.deepcopy(entry)
    if k == "both":
        sub = entry.get(kind)
        if not isinstance(sub, dict):
            return None
        out = copy.deepcopy(sub)
        out["kind"] = kind
        out["name"] = entry.get("name")
        out["id"] = entry.get("id")
        out["builtin"] = False
        return out
    return None


def all_tap_shapes(state):
    deleted = set(state.get("deleted_builtin_shapes") or [])
    out = [_builtin_shape_desc(state, n) for n in BUILTIN_TAP_SHAPES if n not in deleted]
    for sid in sorted(state.get("custom_shapes") or {}):
        s = _shape_part(state["custom_shapes"][sid], "tap")
        if s is not None:
            out.append(s)
    return out


def all_ln_shapes(state):
    deleted = set(state.get("deleted_builtin_shapes") or [])
    out = [_builtin_shape_desc(state, n) for n in BUILTIN_LN_SHAPES if n not in deleted]
    for sid in sorted(state.get("custom_shapes") or {}):
        s = _shape_part(state["custom_shapes"][sid], "ln")
        if s is not None:
            out.append(s)
    return out


def shape_by_name(state, name, kind=None):
    if not name:
        return None
    name = LEGACY_SHAPE_ALIASES.get(name, name)
    deleted = set(state.get("deleted_builtin_shapes") or [])
    for original in BUILTIN_SHAPES:
        if original in deleted:
            continue
        s = _builtin_shape_desc(state, original)
        if s["name"] == name:
            if kind and s["kind"] != kind:
                return None
            return s
    for s in (state.get("custom_shapes") or {}).values():
        if s.get("name") != name:
            continue
        if kind is None:
            if s.get("kind") in ("tap", "ln"):
                return copy.deepcopy(s)
            continue
        part = _shape_part(s, kind)
        if part is not None:
            return part
    return None


def save_custom_shape(root, desc):
    """保存自定义形状（来自 Note 设计器 / 导入）；返回稳定描述。"""
    state = load_state(root)
    kind = desc.get("kind")
    if kind not in ("tap", "ln", "both"):
        raise ValueError("shape kind must be tap, ln or both")
    name = _unique_shape_name(state, desc.get("name"), exclude_name=desc.get("name") if desc.get("id") else None)
    sid = desc.get("id") or ("shp_" + _short_hash({"name": name, "kind": kind, "t": time.time()}))
    entry = copy.deepcopy(desc)
    entry["id"] = sid
    entry["name"] = name
    entry["kind"] = kind
    entry["builtin"] = False
    state["custom_shapes"][sid] = entry
    save_state(root, state)
    return copy.deepcopy(entry)


def delete_custom_shape(root, name):
    """Delete a custom shape, or hide a built-in shape from this skin's library."""
    state = load_state(root)
    original = _builtin_shape_name(state, name)
    if original is not None:
        state["deleted_builtin_shapes"].append(original)
        state["shape_aliases"].pop(original, None)
        save_state(root, state)
        return True
    for sid, s in list((state.get("custom_shapes") or {}).items()):
        if s.get("name") == name or sid == name:
            state["custom_shapes"].pop(sid, None)
            save_state(root, state)
            return True
    return False


def rename_custom_shape(root, shape_ref, name):
    """Rename a custom shape or alias a built-in shape; return the updated record."""
    state = load_state(root)
    nm = (name or "").strip()
    if not nm:
        raise ValueError("Shape name cannot be empty.")
    original = _builtin_shape_name(state, shape_ref)
    if original is not None:
        old = _builtin_shape_desc(state, original)["name"]
        new_name = _unique_shape_name(state, nm, exclude_name=old)
        if new_name == original:
            state["shape_aliases"].pop(original, None)
        else:
            state["shape_aliases"][original] = new_name
        save_state(root, state)
        return _builtin_shape_desc(state, original)
    entry = None
    for sid, s in (state.get("custom_shapes") or {}).items():
        if sid == shape_ref or s.get("name") == shape_ref:
            entry = s
            break
    if entry is None:
        raise ValueError("Shape not found: %r" % (shape_ref,))
    entry["name"] = _unique_shape_name(state, nm, exclude_name=entry.get("name"))
    save_state(root, state)
    return copy.deepcopy(entry)


def prepare_imported_shape(data):
    """校验并整理形状 JSON（支持裸 descriptor 或 {"shape": descriptor}）；返回可保存的副本。"""
    if isinstance(data, dict) and isinstance(data.get("shape"), dict):
        data = data["shape"]
    if not isinstance(data, dict):
        raise ValueError("Invalid shape JSON.")
    desc = copy.deepcopy(data)
    desc.pop("id", None)
    desc.pop("builtin", None)
    kind = desc.get("kind")
    if kind not in ("tap", "ln", "both"):
        raise ValueError("Shape JSON needs kind = tap, ln or both.")

    def _num(rec, key):
        v = rec.get(key)
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            raise ValueError("Invalid number for %s in shape JSON." % key)

    def _check_tap(t):
        if not isinstance(t, dict) or not isinstance(t.get("taps"), dict):
            raise ValueError("Invalid Tap shape JSON.")
        for typ in TAP_TYPES:
            rec = t["taps"].get(typ)
            if not isinstance(rec, dict):
                raise ValueError("Missing Tap cell in shape JSON: %s" % typ)
            for k in ("width", "height", "radius"):
                _num(rec, k)
        if isinstance(t.get("heads"), dict):
            for rec in t["heads"].values():
                if isinstance(rec, dict):
                    for k in ("width", "height", "radius"):
                        _num(rec, k)

    def _check_ln(l):
        if not isinstance(l, dict) or not isinstance(l.get("widths"), dict):
            raise ValueError("Invalid LN shape JSON.")
        base = BUILTIN_SHAPES.get(l.get("ln_base"))
        if not base or base.get("kind") != "ln":
            raise ValueError("Unknown LN base in shape JSON: %r" % (l.get("ln_base"),))
        for typ in TAP_TYPES:
            _num(l["widths"], typ)
        if isinstance(l.get("heads"), dict):
            for rec in l["heads"].values():
                if isinstance(rec, dict):
                    for k in ("width", "height", "radius"):
                        _num(rec, k)

    if kind in ("tap", "both"):
        _check_tap(desc if kind == "tap" else desc.get("tap"))
    if kind in ("ln", "both"):
        _check_ln(desc if kind == "ln" else desc.get("ln"))
    return desc


def shape_from_tap_design(root, name, controls, outline_pct=0.0, gap=False, shape_id=None, outline_pcts=None):
    """Nine-grid controls → 可复用 Tap 形状（几何/描边宽度；不含颜色/透明度）。"""
    desc = _tap_desc_from_controls(name, controls, outline_pct, gap, outline_pcts)
    if shape_id:
        desc["id"] = shape_id
    return save_custom_shape(root, desc)


def _tap_desc_from_controls(name, controls, outline_pct=0.0, gap=False, outline_pcts=None):
    taps, heads = {}, {}
    for typ in TAP_TYPES:
        p = (controls or {}).get(typ) or {}
        taps[typ] = {"width": round(float(p.get("width", 100.0)), 2),
                     "height": round(float(p.get("height", 50.0)), 2),
                     "radius": round(float(p.get("radius", 0.0)), 2)}
        h = (controls or {}).get(typ + "H") or {}
        heads[typ] = {"width": round(float(h.get("width", 100.0)), 2),
                      "height": round(float(h.get("height", 50.0)), 2),
                      "radius": round(float(h.get("radius", 0.0)), 2)}
    desc = {"kind": "tap", "name": (name or "").strip() or "Custom Tap",
            "taps": taps, "heads": heads, "has_head": True,
            "outline_pct": norm_outline_pct(outline_pct),
            "gap": bool(gap)}
    if outline_pcts is not None:
        desc["outline_pcts"] = {k: norm_outline_pct(outline_pcts.get(k), norm_outline_pct(outline_pct))
                                for k in COLOR_KEYS}
    return desc


def shape_from_ln_design(root, name, controls, base_ln="LN- square",
                         include_head=False, outline_pct=0.0, shape_id=None, outline_pcts=None):
    """保存 LN 形状；H 默认不存入（留在 Tap），只有 include_head=True 时才把九格 H 一并保存。"""
    desc = _ln_desc_from_controls(name, controls, base_ln, bool(include_head), outline_pct, outline_pcts)
    if shape_id:
        desc["id"] = shape_id
    return save_custom_shape(root, desc)


def shape_from_design(root, name, controls, base_ln="LN- square",
                      include_head=True, outline_pct=0.0, outline_pcts=None):
    """九格整体 → 一个自定义形状（同时含 Tap + H + LN 几何；不含颜色/透明度）。"""
    tap = _tap_desc_from_controls(name, controls, outline_pct, False, outline_pcts)
    ln = _ln_desc_from_controls(name, controls, base_ln, include_head, outline_pct, outline_pcts)
    desc = {"kind": "both", "name": name, "tap": tap, "ln": ln,
            "outline_pct": norm_outline_pct(outline_pct)}
    if outline_pcts is not None:
        desc["outline_pcts"] = {k: norm_outline_pct(outline_pcts.get(k), norm_outline_pct(outline_pct))
                                for k in COLOR_KEYS}
    return save_custom_shape(root, desc)


def _ln_desc_from_controls(name, controls, base_ln="LN- square",
                           include_head=False, outline_pct=0.0, outline_pcts=None):
    base = BUILTIN_SHAPES.get(base_ln if base_ln in LN_BASE_CHOICES else "LN- square")
    widths = {}
    for typ in TAP_TYPES:
        p = (controls or {}).get(typ + "L") or {}
        widths[typ] = round(max(1.0, min(100.0, float(p.get("width", base.get("width", 95.24))))), 2)
    desc = {"kind": "ln", "name": (name or "").strip() or "Custom LN",
            "ln_base": base_ln if base_ln in LN_BASE_CHOICES else "LN- square",
            "widths": widths, "has_head": bool(include_head),
            "heads": {}, "outline_pct": norm_outline_pct(outline_pct),
            "gap": True}
    if include_head:
        for typ in TAP_TYPES:
            h = (controls or {}).get(typ + "H") or {}
            desc["heads"][typ] = {"width": round(float(h.get("width", 100.0)), 2),
                                  "height": round(float(h.get("height", 50.0)), 2),
                                  "radius": round(float(h.get("radius", 0.0)), 2)}
    if outline_pcts is not None:
        desc["outline_pcts"] = {k: norm_outline_pct(outline_pcts.get(k), norm_outline_pct(outline_pct))
                                for k in COLOR_KEYS}
    return desc


def shape_has_head(shape):
    if not shape:
        return False
    if shape.get("builtin"):
        return bool(shape.get("head_mask"))
    return bool(shape.get("has_head"))


def all_fixed_schemes(state):
    return [copy.deepcopy(f) for f in state.get("fixed_schemes") or []]


def _fixed_entry(state, fid):
    return next((f for f in state.get("fixed_schemes") or [] if f.get("id") == fid), None)


def _unique_fixed_name(state, name, exclude_id=None):
    nm = (name or "").strip() or "External Special"
    taken = {f.get("name") for f in all_fixed_schemes(state) if f.get("id") != exclude_id}
    if nm not in taken:
        return nm
    i = 2
    while "%s (%d)" % (nm, i) in taken:
        i += 1
    return "%s (%d)" % (nm, i)


def rename_fixed_scheme(root, fid, name):
    """Rename a special-scheme library entry."""
    state = load_state(root)
    nm = (name or "").strip()
    if not nm:
        raise ValueError("Special scheme name cannot be empty. / 专用方案名称不能为空。")
    entry = _fixed_entry(state, fid)
    if entry is None:
        raise ValueError("Special scheme not found / 找不到专用方案。")
    entry["name"] = _unique_fixed_name(state, nm, exclude_id=fid)
    save_state(root, state)
    return copy.deepcopy(entry)


def delete_fixed_scheme(root, fid):
    """Delete a library entry without touching images already applied.

    External entries also lose their copied source folder. The factory O2jam
    entry uses artwork shipped with the program, so only its record is removed.
    """
    state = load_state(root)
    entry = _fixed_entry(state, fid)
    if entry is None:
        return False
    state["fixed_schemes"] = [f for f in state.get("fixed_schemes") or [] if f.get("id") != fid]
    applied = dict(state.get("applied") or {})
    for side in ("tap", "ln"):
        if applied.get(side) == fid:
            applied.pop(side, None)
    state["applied"] = applied
    save_state(root, state)
    if entry.get("fixed") != "o2jam" and fid not in (".", "..") and os.path.basename(fid) == fid:
        src = os.path.join(root, *STUDIO_DIR.split("/"), "fixed", fid)
        if os.path.isdir(src):
            shutil.rmtree(src)
    return True


def import_fixed_from_folder(root, name, folder):
    """外部资源 → 只能作为专用方案（形状+颜色绑定，固定彩色位图）。

    接受扁平文件夹里的 mania-note1/2/S.png（必需）、mania-note*H.png（缺失时用 tap 兜底）、
    mania-note*L.png 或 mania-note*L-0.png.. 动画帧。全部复制进
    Custom/NoteStudio/fixed/<id>/，不改外部来源。
    """
    state = load_state(root)
    nm = _unique_fixed_name(state, name)
    fid = "fx_" + _short_hash({"name": nm, "folder": folder, "t": time.time()})
    out_dir = "%s/fixed/%s" % (STUDIO_DIR, fid)
    files = {}
    for typ in TAP_TYPES:
        base = NOTE_BASE[typ]
        tap_src = os.path.join(folder, base + ".png")
        if not os.path.isfile(tap_src):
            raise ValueError("External special folder is missing %s.png / 外部专用方案缺少 %s.png" % (base, base))
        with open(tap_src, "rb") as f:
            files["%s/%s.png" % (out_dir, base)] = f.read()
        hsrc = os.path.join(folder, base + "H.png")
        with open(hsrc if os.path.isfile(hsrc) else tap_src, "rb") as f:
            files["%s/%sH.png" % (out_dir, base)] = f.read()
        frames = []
        for i in range(0, 64):
            fp = os.path.join(folder, "%sL-%d.png" % (base, i))
            if os.path.isfile(fp):
                frames.append((os.path.basename(fp), fp))
            elif i > 0:
                break
        if not frames:
            lp = os.path.join(folder, base + "L.png")
            if not os.path.isfile(lp):
                raise ValueError("External special folder is missing %sL.png / %sL-0.png / 外部专用方案缺少 %sL.png 或 %sL-0.png" % (base, base, base, base))
            frames = [(base + "L.png", lp)]
        for fn, fp in frames:
            with open(fp, "rb") as f:
                files["%s/%s" % (out_dir, fn)] = f.read()
    for rel, data in files.items():
        _atomic_write(os.path.join(root, *rel.split("/")), data)
    entry = {"id": fid, "name": nm, "kind": "fixed",
             "fixed": "external", "dir_rel": out_dir, "files": sorted(files),
             "created": int(time.time())}
    state["fixed_schemes"].append(entry)
    save_state(root, state)
    return copy.deepcopy(entry)


def _make_scheme(root, side, shape, palette, name=None):
    state = load_state(root)
    base = "%s - %s" % (palette.get("name", "Palette"), shape.get("name", "Shape"))
    wanted = (name or "").strip() or base
    taken = {s.get("name") for s in state["schemes"]}
    nm = wanted
    i = 2
    while nm in taken:
        nm = "%s (%d)" % (wanted, i); i += 1
    sid = "ns_" + _short_hash({"side": side, "shape": shape, "palette": palette,
                               "name": nm, "t": time.time()})
    ent = {
        "id": sid, "name": nm, "kind": side,
        "shape": copy.deepcopy(shape),
        "palette": palette_paint_snapshot(palette),
        "palette_id": palette.get("id"),
        "created": int(time.time()),
    }
    state["schemes"].append(ent)
    save_state(root, state)
    return copy.deepcopy(ent)


def generate_schemes(root, tap_shape=None, ln_shape=None, palette_id=None, tap=True, ln=True,
                     names=None):
    """用当前形状/配色生成 Tap-only / LN-only 方案快照并保存；返回 {tap, ln}。"""
    state = load_state(root)
    pal = palette_by_id(state, palette_id)
    if not pal:
        raise ValueError("palette not found: %r" % (palette_id,))
    out = {"tap": None, "ln": None}
    names = names or {}
    if tap:
        sh = tap_shape if isinstance(tap_shape, dict) else shape_by_name(state, tap_shape, "tap")
        if not sh:
            raise ValueError("tap shape not found: %r" % (tap_shape,))
        out["tap"] = _make_scheme(root, "tap", sh, pal, names.get("tap"))
    if ln:
        sh = ln_shape if isinstance(ln_shape, dict) else shape_by_name(state, ln_shape, "ln")
        if not sh:
            raise ValueError("ln shape not found: %r" % (ln_shape,))
        out["ln"] = _make_scheme(root, "ln", sh, pal, names.get("ln"))
    return out


def delete_scheme(root, scheme_id):
    state = load_state(root)
    before = len(state["schemes"])
    sid = scheme_id
    target = next((s for s in state["schemes"] if s.get("id") == scheme_id), None)
    if target and target.get("kind") == "whole":
        # 整套方案由它自己的两个隐藏半快照组成；删整套时一并清理，避免留下孤儿
        state["schemes"] = [s for s in state["schemes"]
                            if s.get("id") not in {sid, target.get("tap_scheme"), target.get("ln_scheme")}]
    else:
        state["schemes"] = [s for s in state["schemes"] if s.get("id") != scheme_id]
    if len(state["schemes"]) != before:
        save_state(root, state)
        return True
    return False


def scheme_by_id(state, sid):
    for s in state.get("schemes") or []:
        if s.get("id") == sid:
            return copy.deepcopy(s)
    return None


def _applied_halves(state):
    """当前已应用的 Tap/LN 半快照（旧/内部存储）；应用的是固定专用方案或空时返回 None。"""
    applied = state.get("applied") or {}
    t = scheme_by_id(state, applied.get("tap")) if applied.get("tap") else None
    l = scheme_by_id(state, applied.get("ln")) if applied.get("ln") else None
    if t and t.get("kind") != "tap":
        t = None
    if l and l.get("kind") != "ln":
        l = None
    return t, l


def _shape_choice(state, shape, kind):
    if isinstance(shape, dict):
        return copy.deepcopy(shape)
    s = shape_by_name(state, shape, kind)
    if not s:
        raise ValueError("%s shape not found: %r" % (kind, shape))
    return s


def _find_or_make_half_scheme(root, side, shape, palette):
    """隐藏的内部快照：相同 形状+配色 复用已有半快照，避免重复应用无限增长。"""
    state = load_state(root)
    snap = palette_paint_snapshot(palette)
    for s in state.get("schemes", []):
        if s.get("kind") == side and s.get("shape") == shape and s.get("palette") == snap:
            return copy.deepcopy(s)
    return _make_scheme(root, side, shape, palette)


def apply_palette_choice(root, palette_id, fallback_tap_shape=None, fallback_ln_shape=None):
    """应用配色：保留当前已应用的 Tap/LN 形状；还没有应用过形状时用 fallback 当前选中的形状。"""
    state = load_state(root)
    pal = palette_by_id(state, palette_id)
    if not pal:
        raise ValueError("palette not found: %r" % (palette_id,))
    t, l = _applied_halves(state)
    ts = t.get("shape") if t and t.get("shape") else _shape_choice(state, fallback_tap_shape, "tap")
    ls = l.get("shape") if l and l.get("shape") else _shape_choice(state, fallback_ln_shape, "ln")
    th = _find_or_make_half_scheme(root, "tap", ts, pal)
    lh = _find_or_make_half_scheme(root, "ln", ls, pal)
    return apply_schemes(root, th["id"], lh["id"])


def apply_shape_choice(root, tap_shape, ln_shape, fallback_palette_id=None):
    """应用形状：颜色沿用当前已应用的配色快照；还没有应用过配色时用 fallback 当前选中的配色。"""
    state = load_state(root)
    t, l = _applied_halves(state)
    pal = (t or {}).get("palette") or (l or {}).get("palette")
    if not pal:
        fallback = palette_by_id(state, fallback_palette_id) if fallback_palette_id else None
        if not fallback:
            raise ValueError("palette not found: %r" % (fallback_palette_id,))
        pal = palette_paint_snapshot(fallback)
    ts = _shape_choice(state, tap_shape, "tap")
    ls = _shape_choice(state, ln_shape, "ln")
    th = _find_or_make_half_scheme(root, "tap", ts, pal)
    lh = _find_or_make_half_scheme(root, "ln", ls, pal)
    return apply_schemes(root, th["id"], lh["id"])


# --------------------------------------------------------------------------- #
# 渲染：形状 + 配色 → RGBA
# --------------------------------------------------------------------------- #
def _recolor_mask(mask, rgb, alpha):
    """灰阶覆盖蒙版 × 颜色 → RGBA；alpha=0 返回 1x1 透明图。"""
    a = np.clip(mask, 0, 255) * (float(alpha) / 255.0)
    h, w = a.shape
    arr = np.empty((h, w, 4), dtype=np.uint8)
    arr[:, :, 0] = rgb[0]; arr[:, :, 1] = rgb[1]; arr[:, :, 2] = rgb[2]
    arr[:, :, 3] = np.clip(np.round(a), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _compose_alpha_masks(outer, body, rgb, outline_rgb, alpha):
    """把外轮廓 alpha 与向内腐蚀后的本体 alpha 合成为一张 RGBA（不是两层叠图）。

    outer: 形状最外缘覆盖 0..1；body: 从外缘向内腐蚀 stroke 后的本体覆盖 0..1。
    两者的差值区域着描边色，body 区域着本体色；整张图 alpha 始终等于 outer × 配色 alpha。
    """
    safe = np.where(outer > 1e-6, outer, 1.0)
    border = np.clip(outer - body, 0.0, outer)
    wb = border / safe
    wf = np.clip(body, 0.0, outer) / safe
    arr = np.zeros(outer.shape + (4,), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.clip(np.round(outline_rgb[c] * wb + rgb[c] * wf), 0, 255).astype(np.uint8)
    arr[:, :, 3] = np.clip(np.round(np.clip(outer, 0.0, 1.0) * alpha), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def render_recipe(recipe, rgb, outline_rgb, alpha, outline_pct=0.0):
    """圆角矩形配方 → 单张 RGBA（高分辨率 237 基准宽）。

    先得到最外缘 alpha 覆盖 outer，再把同一几何向内缩进 stroke 得到 body alpha；
    outer 与 body 之间的边带着描边色，最终写入同一张图片（不另叠图层）。
    """
    p = recipe or {}
    w_pct = max(0.0, min(100.0, float(p.get("width", 100.0))))
    h_pct = max(0.0, min(100.0, float(p.get("height", 50.0))))
    r_pct = max(0.0, min(100.0, float(p.get("radius", 0.0))))
    op = max(0.0, min(255.0, float(alpha)))
    if w_pct <= 0 or h_pct <= 0 or op <= 0:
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
    outer = np.clip(0.5 - dist, 0.0, 1.0)
    stroke_px = norm_outline_pct(outline_pct) / 100.0 * min(content_w, ch)
    body = np.clip(0.5 - (dist + stroke_px), 0.0, 1.0) if stroke_px > 0 else outer
    body = np.minimum(body, outer)
    return _compose_alpha_masks(outer, body, rgb, outline_rgb, op)


def _fill_rgb(palette, key):
    r, g, b, _a = parse_rgba((palette.get("colors") or {}).get(key, "#ffffffff"))
    return (r, g, b)


def _fill_alpha(palette, key):
    return parse_rgba((palette.get("colors") or {}).get(key, "#ffffffff"))[3]


def palette_outline_values(palette, key):
    """Effective outline colour and width for one material slot; legacy palettes stay shared."""
    palette = palette or {}
    colors = palette.get("outlines")
    raw = colors.get(key) if isinstance(colors, dict) and key in colors else palette.get("outline")
    h = norm_hex_rgb(raw, OUTLINE_DEFAULT)
    rgb = (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
    widths = palette.get("outline_pcts")
    if isinstance(widths, dict) and key in widths:
        return rgb, norm_outline_pct(widths.get(key))
    if palette.get("outline_pct") is not None:
        return rgb, norm_outline_pct(palette.get("outline_pct"))
    return rgb, None


def _outline_rgb(palette, key=None):
    return palette_outline_values(palette, key)[0]


def effective_outline_pct(shape, palette, key=None):
    """Per-slot palette width wins, then legacy palette width, then the shape's per-slot/global width."""
    shape = shape or {}
    if key is not None and isinstance(palette, dict):
        rgb, width = palette_outline_values(palette, key)
        if width is not None:
            return width
    elif isinstance(palette, dict) and palette.get("outline_pct") is not None:
        return norm_outline_pct(palette.get("outline_pct"))
    if key is not None and isinstance(shape.get("outline_pcts"), dict):
        return norm_outline_pct(shape["outline_pcts"].get(key, shape.get("outline_pct", 0.0)))
    return norm_outline_pct(shape.get("outline_pct", 0.0))


def _render_builtin_mask(mask, rgb, outline_rgb, alpha, pct):
    """内置形状的灰度 alpha 蒙版：pct>0 时向内腐蚀后合成单层 RGBA 描边。"""
    if pct <= 0:
        return _recolor_mask(mask, rgb, alpha)
    ys, xs = np.where(mask > 0)
    if len(xs) == 0:
        return _recolor_mask(mask, rgb, alpha)
    r = int(round(pct / 100.0 * min(float(xs.max() - xs.min() + 1), float(ys.max() - ys.min() + 1))))
    if r <= 0:
        return _recolor_mask(mask, rgb, alpha)
    # 先在外面包一圈 0，MinFilter 才会从蒙版的最外缘向内腐蚀（否则边界外不计入）
    padded = np.pad(np.clip(mask, 0, 255).astype(np.uint8), r, mode="constant", constant_values=0)
    eroded = np.asarray(Image.fromarray(padded, "L").filter(ImageFilter.MinFilter(2 * r + 1)),
                        dtype=np.float32)[r:-r, r:-r] / 255.0
    outer = np.clip(mask.astype(np.float32) / 255.0, 0.0, 1.0)
    body = np.minimum(eroded, outer)
    return _compose_alpha_masks(outer, body, rgb, outline_rgb, alpha)


def render_tap_image(shape, palette, typ, which="tap"):
    """渲染一个 Tap/H 目标（Tap 1/2/S 或 H 1H/2H/SH → typ 为 1/2/S）。"""
    key = typ if which == "tap" else typ + "H"
    if shape.get("builtin"):
        mask_name = shape.get("tap_mask") if which == "tap" else shape.get("head_mask")
        if not mask_name:
            return None
        return _render_builtin_mask(load_mask(mask_name), _fill_rgb(palette, key), _outline_rgb(palette, key),
                                    _fill_alpha(palette, key), effective_outline_pct(shape, palette, key))
    recipe = ((shape.get("taps") if which == "tap" else shape.get("heads")) or {}).get(typ)
    if recipe is None:
        return None
    return render_recipe(recipe, _fill_rgb(palette, key), _outline_rgb(palette, key),
                         _fill_alpha(palette, key), effective_outline_pct(shape, palette, key))


def _ln_base_mask(shape):
    if shape.get("builtin"):
        return shape.get("ln_mask")
    base = BUILTIN_SHAPES.get(shape.get("ln_base") or "LN- square") or BUILTIN_SHAPES["LN- square"]
    return base.get("ln_mask")


_HEAD_COLOURED_BODY_MASKS = {"ln_line.png", "ln_dash.png", "ln_classic_L.png"}


def _ln_body_colour_key(shape, typ):
    """细线 / dash / classic 的 L 历来与 H 面条头同色同透明度，取配色 H 槽；
    其余实心 LN 身体取 L 槽。"""
    if _ln_base_mask(shape) in _HEAD_COLOURED_BODY_MASKS:
        return typ + "H"
    return typ + "L"


def render_ln_body(shape, palette, typ, percy_throw_px=None, max_rows=None, slice_from="top"):
    """渲染 LN 身体（typ: 1/2/S）；实心身体取配色 L 槽，细线形取 H 槽。"""
    mask_name = _ln_base_mask(shape)
    if not mask_name:
        return None
    if shape.get("builtin"):
        width_pct = float(shape.get("width", 95.0))
    else:
        width_pct = float((shape.get("widths") or {}).get(typ, 95.0))
    px = PERCY_DEFAULT_THROW if percy_throw_px is None else percy_throw_px
    mask = _ln_geometry_mask(mask_name, width_pct, px)
    if max_rows is not None and mask.shape[0] > int(max_rows):
        rows = max(1, int(max_rows))
        mask = mask[-rows:] if slice_from == "bottom" else mask[:rows]
    key = _ln_body_colour_key(shape, typ)
    target_alpha = float(_fill_alpha(palette, key))
    h = mask.shape[0]
    rgb = _fill_rgb(palette, key)
    arr = np.empty((h, LN_TEXTURE_W, 4), dtype=np.uint8)
    arr[:, :, 0] = rgb[0]; arr[:, :, 1] = rgb[1]; arr[:, :, 2] = rgb[2]
    arr[:, :, 3] = np.clip(np.rint(mask.astype(np.float32) * (target_alpha / 255.0)), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def render_ln_head(shape, palette, typ):
    """渲染 LN 形状自带的 H（若有）；自定义 LN 的 H 为圆角矩形配方。"""
    if not shape_has_head(shape):
        return None
    key = typ + "H"
    if shape.get("builtin"):
        mask_name = shape.get("head_mask")
        if not mask_name:
            return None
        if mask_name == "ln_classic_H.png":
            return render_ln_body(shape, palette, typ)
        mask = load_mask(mask_name)
        if mask_name == "ln_gradient_H.png":
            visible = _GRADIENT_HEAD_VISIBLE_COLS
            left = (mask.shape[1] - visible) // 2
            mask = mask.copy()
            mask[:, :left] = 0
            mask[:, left + visible:] = 0
        # H 蒙版均已是 237 宽画布；直接上色
        return _render_builtin_mask(mask, _fill_rgb(palette, key), _outline_rgb(palette, key),
                                    _fill_alpha(palette, key), effective_outline_pct(shape, palette, key))
    recipe = (shape.get("heads") or {}).get(typ)
    if recipe is None:
        return None
    return render_recipe(recipe, _fill_rgb(palette, key), _outline_rgb(palette, key),
                         _fill_alpha(palette, key), effective_outline_pct(shape, palette, key))


# --------------------------------------------------------------------------- #
# 专用方案（固定彩色位图）
# --------------------------------------------------------------------------- #
def _o2jam_source_files(root):
    """返回 {type: {"tap": path, "head": path, "body": [paths...]}}。"""
    out = {}
    tap_dir = os.path.join(root, *O2JAM_SOURCES["tap"].split("/"))
    ln_dir = os.path.join(root, *O2JAM_SOURCES["ln"].split("/"))
    for typ in TAP_TYPES:
        tap = os.path.join(tap_dir, "mania-note%s.png" % typ)
        head = os.path.join(ln_dir, "mania-note%sH.png" % typ)
        frames = []
        for i in range(0, 64):
            fp = os.path.join(ln_dir, "mania-note%sL-%d.png" % (typ, i))
            if os.path.isfile(fp):
                frames.append(fp)
            elif i > 0:
                break
        if not frames:
            one = os.path.join(ln_dir, "mania-note%sL.png" % typ)
            if os.path.isfile(one):
                frames = [one]
        if not (os.path.isfile(tap) and os.path.isfile(head) and frames):
            raise ValueError("O2jam special assets missing / O2jam 专用方案素材缺失（需要 Assets/Notes/Vivid Palette 的 o2jam 图）")
        out[typ] = {"tap": tap, "head": head, "body": frames}
    return out


def fixed_has_head(fixed):
    return True


# --------------------------------------------------------------------------- #
# 应用方案：生成 PNG + 写 ini
# --------------------------------------------------------------------------- #
def _scheme_maps_for_studio(root, scheme, kind):
    """为 studio 方案生成 PNG；返回 (tap_map, head_map, body_map, files_rel)。"""
    sid = scheme["id"]
    shape = scheme["shape"]; palette = scheme["palette"]
    out_dir = "%s/%s" % (RENDER_DIR, sid)
    files = {}
    tap_map, head_map, body_map = {}, {}, {}
    if kind == "tap":
        for typ in TAP_TYPES:
            base = NOTE_BASE[typ]
            im = render_tap_image(shape, palette, typ, "tap")
            rel = "%s/%s.png" % (out_dir, base)
            files[rel] = _png_bytes(im)
            tap_map[typ] = "%s/%s" % (out_dir, base)
            him = render_tap_image(shape, palette, typ, "head")
            if him is not None:
                hrel = "%s/%sH.png" % (out_dir, base)
                files[hrel] = _png_bytes(him)
                head_map[typ] = "%s/%sH" % (out_dir, base)
    else:
        percy_throw_px = get_percy_throw_px(root)
        for typ in TAP_TYPES:
            base = NOTE_BASE[typ]
            im = render_ln_body(shape, palette, typ, percy_throw_px=percy_throw_px)
            rel = "%s/%sL.png" % (out_dir, base)
            files[rel] = _png_bytes(im)
            body_map[typ] = "%s/%sL" % (out_dir, base)
            him = render_ln_head(shape, palette, typ)
            if him is not None:
                hrel = "%s/%sH.png" % (out_dir, base)
                files[hrel] = _png_bytes(him)
                head_map[typ] = "%s/%sH" % (out_dir, base)
    return tap_map, head_map, body_map, files


def _scheme_maps_for_fixed(root, fixed):
    fid = fixed["id"]
    out_dir = "%s/%s" % (RENDER_DIR, fid)
    files = {}
    tap_map, head_map, body_map = {}, {}, {}
    if fixed.get("fixed") == "o2jam":
        src = _o2jam_source_files(root)
        for typ in TAP_TYPES:
            base = NOTE_BASE[typ]
            ent = src[typ]
            with open(ent["tap"], "rb") as f:
                files["%s/%s.png" % (out_dir, base)] = f.read()
            tap_map[typ] = "%s/%s" % (out_dir, base)
            with open(ent["head"], "rb") as f:
                files["%s/%sH.png" % (out_dir, base)] = f.read()
            head_map[typ] = "%s/%sH" % (out_dir, base)
            for fp in ent["body"]:
                fn = os.path.basename(fp)
                with open(fp, "rb") as f:
                    files["%s/%s" % (out_dir, fn)] = f.read()
            body_map[typ] = "%s/%sL" % (out_dir, base)
    else:
        # 自定义专用方案：库里的源位图在 Custom/NoteStudio/fixed/<id>/，只读不改；
        # 应用时像 O2jam 一样复制进 rendered/<id>/，切换方案时只清 rendered，不碰源库。
        src_dir = fixed.get("dir_rel") or ("%s/fixed/%s" % (STUDIO_DIR, fid))
        out_dir = "%s/%s" % (RENDER_DIR, fid)
        src_abs = os.path.join(root, *src_dir.split("/"))
        for typ in TAP_TYPES:
            base = NOTE_BASE[typ]
            tap_src = os.path.join(src_abs, base + ".png")
            head_src = os.path.join(src_abs, base + "H.png")
            if not (os.path.isfile(tap_src) and os.path.isfile(head_src)):
                raise ValueError("Special scheme assets missing / 专用方案素材缺失: %s" % fixed.get("name"))
            body_files = []
            single = os.path.join(src_abs, base + "L.png")
            if os.path.isfile(single):
                body_files = [base + "L.png"]
            else:
                for i in range(0, 64):
                    fn = "%sL-%d.png" % (base, i)
                    if os.path.isfile(os.path.join(src_abs, fn)):
                        body_files.append(fn)
                    else:
                        break
            if not body_files:
                raise ValueError("Special scheme assets missing / 专用方案素材缺失: %s" % fixed.get("name"))
            for src_fn, out_fn in ((base + ".png", base + ".png"), (base + "H.png", base + "H.png")) + tuple((fn, fn) for fn in body_files):
                with open(os.path.join(src_abs, src_fn), "rb") as f:
                    files["%s/%s" % (out_dir, out_fn)] = f.read()
            tap_map[typ] = "%s/%s" % (out_dir, base)
            head_map[typ] = "%s/%sH" % (out_dir, base)
            body_map[typ] = "%s/%sL" % (out_dir, base)
    return tap_map, head_map, body_map, files


def apply_schemes(root, tap_scheme_id=None, ln_scheme_id=None, dry_run=False):
    """应用 Tap 方案 / LN 方案（可单边）。返回 info dict。"""
    state = load_state(root)
    tap_scheme = scheme_by_id(state, tap_scheme_id) if tap_scheme_id else None
    ln_scheme = scheme_by_id(state, ln_scheme_id) if ln_scheme_id else None
    tap_fixed = None; ln_fixed = None
    if tap_scheme_id and not tap_scheme:
        for f in all_fixed_schemes(state):
            if f["id"] == tap_scheme_id:
                tap_fixed = f; break
        if not tap_fixed:
            raise ValueError("tap scheme not found: %r" % (tap_scheme_id,))
    if ln_scheme_id and not ln_scheme:
        for f in all_fixed_schemes(state):
            if f["id"] == ln_scheme_id:
                ln_fixed = f; break
        if not ln_fixed:
            raise ValueError("ln scheme not found: %r" % (ln_scheme_id,))
    if not (tap_scheme or tap_fixed or ln_scheme or ln_fixed):
        raise ValueError("no scheme given")

    old_applied = dict(state.get("applied") or {})
    old_tap_id = old_applied.get("tap")
    old_ln_id = old_applied.get("ln")
    new_files_map = {}      # rel -> bytes for newly generated
    all_new_rel = set()
    tap_map = head_map = body_map = None
    tap_provided = bool(tap_scheme or tap_fixed)
    ln_provided = bool(ln_scheme or ln_fixed)
    tap_has_head = False; ln_head_map = None
    if tap_provided:
        if tap_scheme:
            tm, hm, _bm, files = _scheme_maps_for_studio(root, tap_scheme, "tap")
        else:
            tm, hm, _bm, files = _scheme_maps_for_fixed(root, tap_fixed)
        tap_map = tm; head_map = hm; tap_has_head = bool(hm)
        new_files_map.update(files); all_new_rel.update(files)
    if ln_provided:
        if ln_scheme:
            _tm, hm, bm, files = _scheme_maps_for_studio(root, ln_scheme, "ln")
        else:
            _tm, hm, bm, files = _scheme_maps_for_fixed(root, ln_fixed)
        body_map = bm; ln_head_map = hm
        new_files_map.update(files); all_new_rel.update(files)

    # determine head map to write
    write_head = None
    if ln_provided:
        if ln_head_map:
            write_head = ln_head_map
        elif tap_provided:
            write_head = head_map
        else:
            # LN-only 且新 LN 不自带 H：H 必须回落到当前 Tap 的 H，而不是保留旧 LN 的 H 路径
            cur_tap = scheme_by_id(state, old_tap_id) if old_tap_id else None
            cur_tap_fixed = next((f for f in all_fixed_schemes(state) if f["id"] == old_tap_id), None) if old_tap_id else None
            if cur_tap is not None:
                _tm, hm, _bm, _files = _scheme_maps_for_studio(root, cur_tap, "tap")
                write_head = hm
            elif cur_tap_fixed is not None:
                _tm, hm, _bm, _files = _scheme_maps_for_fixed(root, cur_tap_fixed)
                write_head = hm
    else:
        # tap-only: keep existing H when currently applied LN carries its own head
        cur_ln = scheme_by_id(state, old_ln_id) if old_ln_id else None
        cur_fixed = next((f for f in all_fixed_schemes(state) if f["id"] == old_ln_id), None)
        if cur_ln is not None and shape_has_head(cur_ln["shape"]):
            write_head = None
        elif cur_fixed is not None:
            write_head = None
        else:
            write_head = head_map

    # build ini changes
    sc = _core()
    mode_4k = _cc.mode_for_root(root)
    text, _bom, _crlf = _nc._read_ini(root)
    _head, sections = _nc._split_sections(text)
    changes = {}
    for si, sec in enumerate(sections):
        k = sc._section_key(sec)
        if k is None:
            continue
        try:
            colors = sc._column_colors(k, mode_4k)
        except Exception:
            continue
        for i, c in enumerate(colors):
            tk = _type_key(c)
            if tap_map and tk in tap_map:
                changes[(si, "NoteImage%d" % i)] = tap_map[tk]
            if write_head and tk in write_head:
                changes[(si, "NoteImage%dH" % i)] = write_head[tk]
            if body_map and tk in body_map:
                changes[(si, "NoteImage%dL" % i)] = body_map[tk]

    new_state_applied = {
        "tap": (tap_scheme_id if tap_scheme or tap_fixed else old_tap_id),
        "ln": (ln_scheme_id if ln_scheme or ln_fixed else old_ln_id),
        "files": [],
    }
    # compose files list: generated files + untouched side's old files
    def _old_side_files(side_id, side):
        if not side_id:
            return []
        prefix = "%s/%s/" % (RENDER_DIR, side_id)
        return [f for f in (old_applied.get("files") or []) if f.startswith(prefix)]
    all_files = set(all_new_rel)
    if not tap_provided:
        all_files |= set(_old_side_files(old_tap_id, "tap"))
    if not ln_provided:
        all_files |= set(_old_side_files(old_ln_id, "ln"))
    old_files = list(old_applied.get("files") or [])
    if write_head is None:
        # H 不重写（旧 Tap 非 studio 路径/旧 LN 自带 H 等）：必须保留 ini 仍指向的旧 H 文件
        all_files |= {f for f in old_files if os.path.basename(f).endswith("H.png")}
    new_state_applied["files"] = sorted(all_files)
    del_files = sorted(f for f in old_files if f not in all_files)

    info = {"ok": True, "tap": new_state_applied["tap"], "ln": new_state_applied["ln"],
            "files": sorted(all_files), "written": sorted(all_new_rel),
            "deleted": del_files, "ini_written": False, "dry_run": bool(dry_run)}
    if dry_run:
        return info
    # clear legacy ephemeral Custom Note overrides first (restores baseline fields) — same as old Notes apply
    if _nc.has_custom(root):
        _nc.revert_all(root)
        text, _bom, _crlf = _nc._read_ini(root)
        _head, sections = _nc._split_sections(text)
        changes = {}
        for si, sec in enumerate(sections):
            k = sc._section_key(sec)
            if k is None:
                continue
            try:
                colors = sc._column_colors(k, mode_4k)
            except Exception:
                continue
            for i, c in enumerate(colors):
                tk = _type_key(c)
                if tap_map and tk in tap_map:
                    changes[(si, "NoteImage%d" % i)] = tap_map[tk]
                if write_head and tk in write_head:
                    changes[(si, "NoteImage%dH" % i)] = write_head[tk]
                if body_map and tk in body_map:
                    changes[(si, "NoteImage%dL" % i)] = body_map[tk]
    for rel, data in new_files_map.items():
        if data is not None:
            _atomic_write(os.path.join(root, *rel.split("/")), data)
    for rel in del_files:
        try:
            os.remove(os.path.join(root, *rel.split("/")))
        except OSError:
            pass
    # 只清理 rendered 下已经变空的方案目录；源库 fixed/ 从不在此列表
    render_root = os.path.realpath(os.path.join(root, *RENDER_DIR.split("/")))
    for rel in del_files:
        d = os.path.dirname(os.path.join(root, *rel.split("/")))
        while os.path.realpath(d) != render_root and os.path.realpath(d).startswith(render_root + os.sep):
            try:
                os.rmdir(d)
            except OSError:
                break
            d = os.path.dirname(d)
    if changes:
        info["ini_written"] = _nc._apply_field_changes(root, changes)
    state["applied"] = new_state_applied
    save_state(root, state)
    return info


# --------------------------------------------------------------------------- #
# 预览（Notes 大预览 / Note 设计器共用）
# --------------------------------------------------------------------------- #
_PREVIEW_PNG_CACHE = OrderedDict()
_PREVIEW_PNG_CACHE_BYTES = 0
_PREVIEW_PNG_CACHE_LIMIT = 8 * 1024 * 1024


def clear_preview_cache():
    """Drop process-local compressed preview PNGs (bounded; never used for applied files)."""
    global _PREVIEW_PNG_CACHE_BYTES
    _PREVIEW_PNG_CACHE.clear()
    _PREVIEW_PNG_CACHE_BYTES = 0


def _write_preview_file(out_dir, name, im):
    p = os.path.join(out_dir, name)
    with open(p, "wb") as f:
        f.write(_png_bytes(im))
    return p


def _preview_png(signature, render):
    """Cache compressed preview PNG bytes by every render input (bounded LRU)."""
    global _PREVIEW_PNG_CACHE_BYTES
    key = json.dumps(signature, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    hit = _PREVIEW_PNG_CACHE.get(key)
    if hit is not None:
        _PREVIEW_PNG_CACHE.move_to_end(key)
        return hit
    image = render()
    if image is None:
        return None
    data = _png_bytes(image)
    _PREVIEW_PNG_CACHE[key] = data
    _PREVIEW_PNG_CACHE_BYTES += len(data)
    while _PREVIEW_PNG_CACHE_BYTES > _PREVIEW_PNG_CACHE_LIMIT and _PREVIEW_PNG_CACHE:
        _old_key, old = _PREVIEW_PNG_CACHE.popitem(last=False)
        _PREVIEW_PNG_CACHE_BYTES -= len(old)
    return data


def preview_overrides(root, out_dir, tap_shape=None, ln_shape=None,
                      tap_palette=None, ln_palette=None,
                      tap_scheme=None, ln_scheme=None, fixed_scheme=None,
                      ln_body_clip=None):
    """为 Notes 7K 预览生成候选素材，返回 {默认素材基名: 文件路径}。

    素材基名如 mania-note1 / mania-note2 / mania-noteS / mania-note1H / ... / mania-note1L。
    """
    sc = _core()
    os.makedirs(out_dir, exist_ok=True)
    ov = {}
    state = load_state(root)
    def _shape(v, kind):
        return shape_by_name(state, v, kind) if isinstance(v, str) else v
    def _pal(v):
        return palette_by_id(state, v) if isinstance(v, str) else v
    tap_shape = _shape(tap_shape, "tap")
    ln_shape = _shape(ln_shape, "ln")
    tap_palette = _pal(tap_palette)
    ln_palette = _pal(ln_palette)
    def _base(typ, suffix=""):
        return NOTE_BASE[typ] + suffix
    # fixed special scheme (full colour art)
    if fixed_scheme:
        if fixed_scheme.get("fixed") == "o2jam":
            src = _o2jam_source_files(root)
            for typ in TAP_TYPES:
                ov[_base(typ)] = src[typ]["tap"]
                ov[_base(typ, "H")] = src[typ]["head"]
                ov[_base(typ, "L")] = src[typ]["body"][0]
        else:
            out_dir = fixed_scheme.get("dir_rel") or ("%s/fixed/%s" % (STUDIO_DIR, fixed_scheme.get("id")))
            for typ in TAP_TYPES:
                for suffix, ext in (("", ".png"), ("H", "H.png")):
                    rel = "%s/%s%s" % (out_dir, _base(typ), ext)
                    p = os.path.join(root, *rel.split("/"))
                    if os.path.isfile(p):
                        ov[_base(typ, suffix)] = p
                for lp in ("%s/%sL.png" % (out_dir, _base(typ)), "%s/%sL-0.png" % (out_dir, _base(typ))):
                    p = os.path.join(root, *lp.split("/"))
                    if os.path.isfile(p):
                        ov[_base(typ, "L")] = p
                        break
        return ov
    tap_shape = tap_scheme["shape"] if tap_scheme else tap_shape
    tap_palette = tap_scheme["palette"] if tap_scheme else tap_palette
    ln_shape = ln_scheme["shape"] if ln_scheme else ln_shape
    ln_palette = ln_scheme["palette"] if ln_scheme else ln_palette

    def write_bytes(name, data):
        p = os.path.join(out_dir, name)
        with open(p, "wb") as f:
            f.write(data)
        return p

    # Resolve LN heads first: when LN supplies H for a type, the Tap H render
    # would be completely overwritten and must not be rendered or written.
    def colour_sig(palette, key):
        return ((palette.get("colors") or {}).get(key), palette.get("outline"), palette.get("outline_pct"),
                palette.get("outlines"), palette.get("outline_pcts"))

    ln_head_types = set()
    if ln_shape and ln_palette:
        for typ in TAP_TYPES:
            sig = ("ln_head", typ, ln_shape, colour_sig(ln_palette, typ + "H"))
            data = _preview_png(sig, lambda typ=typ: render_ln_head(ln_shape, ln_palette, typ))
            if data is not None:
                ln_head_types.add(typ)
                ov[_base(typ, "H")] = write_bytes(_base(typ, "H") + ".png", data)
    if tap_shape and tap_palette:
        for typ in TAP_TYPES:
            sig = ("tap", typ, tap_shape, colour_sig(tap_palette, typ))
            data = _preview_png(sig, lambda typ=typ: render_tap_image(tap_shape, tap_palette, typ, "tap"))
            ov[_base(typ)] = write_bytes(_base(typ) + ".png", data)
            if typ not in ln_head_types:
                sig_h = ("tap_head", typ, tap_shape, colour_sig(tap_palette, typ + "H"))
                hdata = _preview_png(sig_h, lambda typ=typ: render_tap_image(tap_shape, tap_palette, typ, "head"))
                if hdata is not None:
                    ov[_base(typ, "H")] = write_bytes(_base(typ, "H") + ".png", hdata)
    if ln_shape and ln_palette:
        percy_throw_px = get_percy_throw_px(root, state)
        clip_from, clip_rows = (ln_body_clip if ln_body_clip else (None, None))
        for typ in TAP_TYPES:
            sig = ("ln_body", typ, ln_shape, colour_sig(ln_palette, _ln_body_colour_key(ln_shape, typ)),
                   percy_throw_px, clip_from, clip_rows)
            data = _preview_png(sig, lambda typ=typ: render_ln_body(
                ln_shape, ln_palette, typ, percy_throw_px=percy_throw_px,
                max_rows=clip_rows, slice_from=clip_from or "top"))
            if clip_rows:
                lname = "%sL.__pvslice_%s_%d.png" % (_base(typ), clip_from, LN_HEIGHT)
            else:
                lname = _base(typ) + "L.png"
            ov[_base(typ, "L")] = write_bytes(lname, data)
    return ov
