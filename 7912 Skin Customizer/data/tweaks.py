"""贴图调整（tweaks）底层：颜色空间转换、染色/透明/缩放、自定义 note 方案与原始快照。

约定（见对话中的设计确认）：
- Assets/ 只读，永不修改。
- Note 自定义配色 → 派生图放 皮肤根/Custom/notes/{id}/，改 ini 的 NoteImage 路径指向它。
- Combo / Hit → 覆盖根目录原图（+备份）；首次覆盖前把根目录原图存 Custom/orig/{combo,hit}/（出厂快照）。
- tweaks.json 在皮肤根（与 skin.ini 同级），记录参数。
- 染色 = 乘色（RGB × 目标色，alpha 保留）；纯色图下 ≈ 平涂，gradient LN 的 alpha 渐变保留。
"""
from __future__ import annotations

import json
import os
import re
import shutil

from PIL import Image

CUSTOM_DIR = "Custom"
ORIG_DIR = "Custom/orig"
NOTES_DIR = "Custom/notes"
TWEAKS_JSON = "tweaks.json"
NOTE_SUFFIXES = ("", "H", "L")


# --------------------------------------------------------------------------- #
# 颜色空间：hex / RGB / HSL / OKLCH
# --------------------------------------------------------------------------- #
def hex_to_rgb(s):
    """'#rrggbb' / 'rrggbb' / 'r,g,b' -> (r,g,b) 0-255."""
    if isinstance(s, (tuple, list)) and len(s) >= 3:
        try:
            return tuple(int(max(0, min(255, float(x)))) for x in s[:3])
        except (TypeError, ValueError):
            return (255, 255, 255)
    txt = str(s or "").strip().lstrip("#")
    if "," in txt:
        raw_parts = [x.strip() for x in txt.split(",")]
        if len(raw_parts) < 3:
            return (255, 255, 255)
        try:
            parts = [int(float(x)) for x in raw_parts[:3]]
            return tuple(max(0, min(255, v)) for v in parts)
        except ValueError:
            return (255, 255, 255)
    if len(txt) == 3:
        txt = "".join(ch * 2 for ch in txt)
    if len(txt) < 6:
        return (255, 255, 255)
    try:
        return (int(txt[0:2], 16), int(txt[2:4], 16), int(txt[4:6], 16))
    except ValueError:
        return (255, 255, 255)


def rgb_to_hex(rgb):
    r, g, b = [max(0, min(255, int(round(x)))) for x in rgb[:3]]
    return "#%02x%02x%02x" % (r, g, b)


def rgb_to_hsl(rgb):
    """(r,g,b) 0-255 -> (h 0-360, s 0-100, l 0-100)."""
    r, g, b = [max(0.0, min(1.0, x / 255.0)) for x in rgb[:3]]
    mx, mn = max(r, g, b), min(r, g, b)
    l = (mx + mn) / 2.0
    if mx == mn:
        return (0.0, 0.0, l * 100.0)
    d = mx - mn
    s = d / (2.0 - mx - mn) if l > 0.5 else d / (mx + mn)
    if mx == r:
        h = (g - b) / d + (6.0 if g < b else 0.0)
    elif mx == g:
        h = (b - r) / d + 2.0
    else:
        h = (r - g) / d + 4.0
    return (h * 60.0, s * 100.0, l * 100.0)


def hsl_to_rgb(h, s, l):
    """(h 0-360, s 0-100, l 0-100) -> (r,g,b) 0-255."""
    h = (float(h) % 360.0) / 360.0
    s = max(0.0, min(100.0, float(s))) / 100.0
    l = max(0.0, min(100.0, float(l))) / 100.0
    if s == 0:
        v = int(round(l * 255))
        return (v, v, v)

    def hue2rgb(p, q, t):
        t %= 1.0
        if t < 1 / 6:
            return p + (q - p) * 6 * t
        if t < 1 / 2:
            return q
        if t < 2 / 3:
            return p + (q - p) * (2 / 3 - t) * 6
        return p

    q = l * (1 + s) if l < 0.5 else l + s - l * s
    p = 2 * l - q
    return (int(round(hue2rgb(p, q, h + 1 / 3) * 255)),
            int(round(hue2rgb(p, q, h) * 255)),
            int(round(hue2rgb(p, q, h - 1 / 3) * 255)))


# --- OKLCH (Björn Ottosson's OKLab, D65) ---
def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _linear_to_srgb(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def rgb_to_oklch(rgb):
    """(r,g,b) 0-255 -> (L 0-1, C, H 0-360)."""
    r, g, b = [_srgb_to_linear(max(0.0, min(1.0, x / 255.0))) for x in rgb[:3]]
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = l ** (1 / 3), m ** (1 / 3), s ** (1 / 3)
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    bb = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    C = (a * a + bb * bb) ** 0.5
    H = (__import__("math").degrees(__import__("math").atan2(bb, a))) % 360.0
    return (L, C, H)


def oklch_to_rgb(L, C, H):
    """(L 0-1, C, H 0-360) -> (r,g,b) 0-255."""
    import math
    L = max(0.0, min(1.0, float(L)))
    C = max(0.0, float(C))
    h = math.radians(float(H) % 360.0)
    a = C * math.cos(h)
    bb = C * math.sin(h)
    l_ = L + 0.3963377774 * a + 0.2158037573 * bb
    m_ = L - 0.1055613458 * a - 0.0638541728 * bb
    s_ = L - 0.0894841775 * a - 1.2914855480 * bb
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return tuple(int(round(_linear_to_srgb(c) * 255)) for c in (r, g, b))


# --------------------------------------------------------------------------- #
# 图元变换
# --------------------------------------------------------------------------- #
def tint_image(img, rgb, mode="tint"):
    """给图像染色。

    mode="tint":    乘色 —— 每像素 RGB 乘以目标色 / 255，alpha 不变（保留原图明暗）。
    mode="replace": 平涂 —— 颜色替换为目标色，alpha 不变（保留 alpha 渐变）。
    """
    img = img.convert("RGBA")
    tr, tg, tb = [max(0, min(255, int(round(x)))) for x in rgb[:3]]
    if mode == "replace":
        r, g, b, a = img.split()
        r = r.point(lambda _: tr)
        g = g.point(lambda _: tg)
        b = b.point(lambda _: tb)
        return Image.merge("RGBA", (r, g, b, a))
    # 乘色
    r, g, b, a = img.split()
    r = r.point(lambda v: int(round(v * tr / 255.0)))
    g = g.point(lambda v: int(round(v * tg / 255.0)))
    b = b.point(lambda v: int(round(v * tb / 255.0)))
    return Image.merge("RGBA", (r, g, b, a))


def alpha_image(img, factor):
    """透明度缩放：factor 是「最大不透明度」目标（0-1）。

    以图像当前最大 alpha 归一化：100% → 实色（max alpha = 255），50% → max alpha ≈ 128，
    0% → 全透明。这样半透明素材（如原 combo 数字只有 ~20%）在 100% 时也会变成实色。
    """
    factor = max(0.0, min(1.0, float(factor)))
    img = img.convert("RGBA")
    r, g, b, a = img.split()
    amax = a.getextrema()[1] if a.getextrema() else 0
    if amax <= 0:
        return img
    k = (factor * 255.0) / float(amax)
    a = a.point(lambda v: min(255, int(round(v * k))))
    return Image.merge("RGBA", (r, g, b, a))


def scale_image(img, percent):
    """尺寸缩放：percent 为百分比（100 = 原尺寸）。"""
    pct = float(percent)
    if abs(pct - 100.0) < 0.01:
        return img
    w, h = img.size
    nw = max(1, int(round(w * pct / 100.0)))
    nh = max(1, int(round(h * pct / 100.0)))
    return img.resize((nw, nh), Image.LANCZOS)


def apply_transform(img, rgb=None, alpha=1.0, scale=100.0, color_mode="tint"):
    """依次：染色 → 透明度（归一化到目标最大不透明度）→ 缩放。纯函数，返回新图。"""
    out = img
    if rgb is not None:
        out = tint_image(out, rgb, color_mode)
    out = alpha_image(out, alpha)          # 100% = 实色（max alpha 255），始终归一化
    if abs(float(scale) - 100.0) > 0.01:
        out = scale_image(out, scale)
    return out


# --------------------------------------------------------------------------- #
# tweaks.json
# --------------------------------------------------------------------------- #
def load_tweaks(root):
    p = os.path.join(root, TWEAKS_JSON)
    if os.path.isfile(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_tweaks(root, data):
    p = os.path.join(root, TWEAKS_JSON)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# --------------------------------------------------------------------------- #
# Custom/orig（Combo/Hit 的出厂快照）
# --------------------------------------------------------------------------- #
def ensure_orig(root, inputs):
    """首次覆盖前把根目录原图存进 Custom/orig（只存一次，不覆盖已有快照）。

    inputs: [(src_filename, group)]，group ∈ {"combo", "hit"}。
    返回新存的文件列表。
    """
    saved = []
    for fn, group in inputs:
        src = os.path.join(root, fn)
        if not os.path.isfile(src):
            continue
        dst_dir = os.path.join(root, ORIG_DIR, group)
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, fn)
        if not os.path.isfile(dst):
            shutil.copy2(src, dst)
            saved.append(fn)
    return saved


def restore_orig(root, group, backup_fn=None):
    """把 Custom/orig/<group> 的出厂图拷回根目录（还原/重置）。返回恢复的文件列表。"""
    d = os.path.join(root, ORIG_DIR, group)
    if not os.path.isdir(d):
        return []
    restored = []
    for fn in os.listdir(d):
        src = os.path.join(d, fn)
        if os.path.isfile(src):
            dst = os.path.join(root, fn)
            if backup_fn:
                try:
                    backup_fn(root, fn)
                except Exception:
                    pass
            shutil.copy2(src, dst)
            restored.append(fn)
    return restored


# --------------------------------------------------------------------------- #
# Combo / Hit：覆盖根目录（源 = Custom/orig 出厂快照，保证幂等）
# --------------------------------------------------------------------------- #
COMBO_FILES = ["combo-%d.png" % i for i in range(10)]
HIT_FILES = {
    "300": "mania-hit300.png",
    "200": "mania-hit200.png",
    "100": "mania-hit100.png",
    "50": "mania-hit50.png",
    "0": "mania-hit0.png",
    "300g": "mania-hit300g-0.png",
}


def _hit_files_for_key(root, key):
    """Return existing root/orig filenames for a single hit key (base + @2x)."""
    fn = HIT_FILES.get(key)
    if not fn:
        return []
    stem, ext = os.path.splitext(fn)
    cands = [fn, stem + "@2x" + ext]
    orig_dir = _orig_dir(root, "hit")
    out = []
    for cand in cands:
        if (os.path.isfile(os.path.join(root, cand))
                or os.path.isfile(os.path.join(orig_dir, cand))):
            out.append(cand)
    return out


def _file_list(root, group):
    """根目录里属于该组的当前文件（含 @2x 派生）。"""
    if group == "combo":
        out = []
        for base in ("combo-%d" % i for i in range(10)):
            for suf in ("", "@2x"):
                fn = base + suf + ".png"
                if os.path.isfile(os.path.join(root, fn)):
                    out.append(fn)
        return out
    out = []
    for fn in HIT_FILES.values():
        stem, ext = os.path.splitext(fn)
        for cand in (fn, stem + "@2x" + ext):
            if os.path.isfile(os.path.join(root, cand)):
                out.append(cand)
    return out or list(HIT_FILES.values())


def ensure_group_orig(root, group):
    """首次覆盖前把根目录当前图存 Custom/orig/<group>/（只存一次）。"""
    files = _file_list(root, group)
    return ensure_orig(root, [(fn, group) for fn in files])


def _orig_dir(root, group):
    return os.path.join(root, *ORIG_DIR.split("/"), group)


def _load_orig(root, group, fn):
    p = os.path.join(_orig_dir(root, group), fn)
    if not os.path.isfile(p):
        p = os.path.join(root, fn)
    with Image.open(p) as im:
        return im.convert("RGBA")


def _rgb_from_params(params):
    """params['color'] 为 '#rrggbb'；纯白/缺省 = 不改色（乘白 = 原色）。"""
    color = (params or {}).get("color") or "#ffffff"
    rgb = hex_to_rgb(color)
    return rgb if rgb != (255, 255, 255) else None


def apply_combo(root, params):
    """按参数（从 Custom/orig 源重新生成，幂等）覆盖根目录 combo 图。返回写文件数。"""
    ensure_group_orig(root, "combo")
    rgb = _rgb_from_params(params)
    alpha = float((params or {}).get("alpha", 1.0))
    scale = float((params or {}).get("scale", 100.0))
    lock2x = bool((params or {}).get("lock_2x", True))
    scale2x = float((params or {}).get("scale_2x", scale))
    n = 0
    for fn in _file_list(root, "combo"):
        im = _load_orig(root, "combo", fn)
        sc = scale if (lock2x or "@2x" not in fn) else scale2x
        out = apply_transform(im, rgb=rgb, alpha=alpha, scale=sc)
        out.save(os.path.join(root, fn))
        n += 1
    return n


def apply_hit(root, key, params):
    """按参数（从 Custom/orig 源）覆盖某个 hit 图（含 @2x）。key ∈ HIT_FILES。返回写文件数。"""
    files = _hit_files_for_key(root, key)
    if not files:
        return 0
    ensure_group_orig(root, "hit")
    rgb = _rgb_from_params(params)
    alpha = float((params or {}).get("alpha", 1.0))
    scale = float((params or {}).get("scale", 100.0))
    n = 0
    for fn in files:
        im = _load_orig(root, "hit", fn)
        out = apply_transform(im, rgb=rgb, alpha=alpha, scale=scale)
        out.save(os.path.join(root, fn))
        n += 1
    return n


def restore_hit(root, key, backup_dir=None):
    """仅还原单个 hit 键（如 '300'）对应的出厂图（含 @2x），不影响其他 hit 图。"""
    fn_base = HIT_FILES.get(key)
    if not fn_base:
        return 0
    stem, ext = os.path.splitext(fn_base)
    cands = (fn_base, stem + "@2x" + ext)
    orig_dir = _orig_dir(root, "hit")
    n = 0
    for cand in cands:
        src = os.path.join(orig_dir, cand)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(root, cand))
            n += 1
    if n:
        return n
    if backup_dir and os.path.isdir(backup_dir):
        for cand in cands:
            src = os.path.join(backup_dir, cand)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(root, cand))
                n += 1
    return n


def restore_group(root, group, backup_dir=None):
    """从 Custom/orig/<group>/ 拷回根目录。返回恢复的文件数。

    orig 缺失时（例如被误删）回退到程序的 backup/latest（Apply 前的一步备份），
    再没有则返回 0（UI 应提示无出厂快照）。
    """
    d = _orig_dir(root, group)
    if os.path.isdir(d) and os.listdir(d):
        return len(restore_orig(root, group))
    if backup_dir and os.path.isdir(backup_dir):
        n = 0
        for fn in os.listdir(backup_dir):
            if group == "combo":
                ok = fn.startswith("combo-") and fn.endswith(".png")
            else:
                ok = fn.startswith("mania-hit") and fn.endswith(".png")
            if ok:
                shutil.copy2(os.path.join(backup_dir, fn), os.path.join(root, fn))
                n += 1
        return n
    return 0


def preview_image(root, group, fn=None, params=None):
    """生成某张图的调整后预览（不写盘）。fn 缺省取该组第一张。"""
    if fn is None:
        files = _file_list(root, group)
        if not files:
            return None
        fn = files[0]
    if group == "combo":
        scale = float((params or {}).get("scale", 100.0))
        if "@2x" in fn and not (params or {}).get("lock_2x", True):
            scale = float((params or {}).get("scale_2x", scale))
    else:
        scale = float((params or {}).get("scale", 100.0))
    im = _load_orig(root, group, fn).convert("RGBA")
    return apply_transform(im, rgb=_rgb_from_params(params),
                           alpha=float((params or {}).get("alpha", 1.0)), scale=scale)


# --------------------------------------------------------------------------- #
# Note 自定义配色方案（派生图 + ini 路径改写）
# --------------------------------------------------------------------------- #
def _slug(s):
    return "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in str(s)).strip("-")


def note_scheme_id(palette, tap, ln):
    """稳定的方案 id，例如 custom-Pastel-Palette-Tap-bold-LN-nail。"""
    return "custom-%s-%s-%s" % (_slug(palette), _slug(tap), _slug(ln))


def _note_paths(ini):
    """收集 ini 中所有 K 段的 NoteImage 字段（不含 T）。

    返回 [(section, field, value)]，value 为相对皮肤根的路径。
    """
    out = []
    for sec in ini.mania_sections():
        for field in sec.keys():
            low = field.lower()
            if not low.startswith("noteimage"):
                continue
            if low.endswith("t"):
                continue          # T 永远不动
            value = sec.get(field)
            if value and value.strip():
                out.append((sec, field, value.strip()))
    return out


def _dest_rel_for(src_rel, scheme_id):
    """源相对路径 -> 派生后的相对路径（平铺到方案目录；L 不再有宽度档）。"""
    base = os.path.basename(src_rel)
    return "%s/%s/%s" % (NOTES_DIR, scheme_id, base)


#: 调色目标：下拉选择（note 1/2/S、LN 的 H/L）
NOTE_TARGETS = [
    ("1", "note 1"), ("2", "note 2"), ("S", "note S"),
    ("1H", "LN 1H"), ("2H", "LN 2H"), ("SH", "LN SH"),
    ("1L", "LN 1L"), ("2L", "LN 2L"), ("SL", "LN SL"),
]


def _target_of_basename(base):
    """'mania-note1H.png' -> '1H'；'mania-note1L-0.png' -> '1L'；'mania-note1@2x.png' -> '1'。"""
    stem = os.path.splitext(base)[0]
    if stem.lower().endswith("@2x"):
        stem = stem[:-3]
    stem = re.sub(r"-\d+$", "", stem)
    if stem.lower().startswith("mania-note"):
        return stem[len("mania-note"):]
    return None


def _find_note_source_files(root, source_value):
    """Find all image files backing a skin.ini NoteImage value.

    Supports plain .png, @2x.png, and animated frames (<stem>-0.png .. -N.png
    and @2x frames, e.g. Vivid Palette / LN- o2jam).
    """
    norm = str(source_value).strip().replace("\\", "/")
    base_no_ext = os.path.splitext(norm)[0] if norm.lower().endswith(".png") else norm
    if base_no_ext.lower().endswith("@2x"):
        base_no_ext = base_no_ext[:-3]
    abs_base = base_no_ext if os.path.isabs(base_no_ext) else os.path.join(root, *base_no_ext.split("/"))
    parent = os.path.dirname(abs_base)
    stem = os.path.basename(abs_base)
    if not os.path.isdir(parent):
        return []
    pat = re.compile(r"^%s(?:-\d+)?(?:@2x)?\.png$" % re.escape(stem), re.IGNORECASE)
    found = []
    try:
        for fn in sorted(os.listdir(parent)):
            if pat.match(fn):
                p = os.path.join(parent, fn)
                if os.path.isfile(p):
                    found.append(p)
    except OSError:
        return []
    return found


def _note_source_value(root, value, mapping, palette, tap, ln):
    """Return the pre-tint (Assets/Notes/...) ini value for a NoteImage field.

    Re-applying a color must always start from the original asset, never from
    the already-tinted Custom/notes image (that would compound the tint).
    The old destination -> source mapping is reused when usable; otherwise the
    original path is rebuilt from the palette / tap / ln scheme convention.
    """
    norm = str(value).replace("\\", "/")
    if not norm.startswith(NOTES_DIR + "/"):
        return value
    orig = mapping.get(norm)
    if orig and not str(orig).replace("\\", "/").startswith(NOTES_DIR + "/"):
        return orig
    base = os.path.splitext(os.path.basename(norm))[0]
    if base.lower().endswith("@2x"):
        base = base[:-3]
    if not base.startswith("mania-note") or not palette:
        return orig or value
    if os.path.isdir(os.path.join(root, "Assets", "Notes")):
        prefix = "Assets/Notes"
    elif os.path.isdir(os.path.join(root, "Notes")):
        prefix = "Notes"
    else:
        prefix = "Assets/Notes"
    if base.endswith("L"):
        scheme = ln
    elif base.endswith("H"):
        ln_head = os.path.join(root, *prefix.split("/"), palette, ln or "", base + ".png")
        ln_head2x = os.path.join(root, *prefix.split("/"), palette, ln or "", base + "@2x.png")
        scheme = ln if (os.path.isfile(ln_head) or os.path.isfile(ln_head2x)) else tap
    else:
        scheme = tap
    if not scheme:
        return orig or value
    return "%s/%s/%s/%s" % (prefix, palette, scheme, base)


def build_note_scheme(root, ini, palette, tap, ln, rgb, alpha=1.0, color_mode="tint",
                      target=None):
    """对当前 ini 引用的 note 贴图染色/透明 → 生成 Custom/notes/{id}/ → 改 ini 路径。

    - target: None = 全部；或 NOTE_TARGETS 的值（如 "1" / "1H" / "1L"）只处理该目标。
    - 源图只读（Assets/...）；不修改（重复染色始终从原图重新生成）。
    - 支持普通图、@2x 及动画帧（如 LN- o2jam 的 mania-note1L-0..11.png）。
    - T 不处理。
    - 返回 {"id":..., "mapping": {dest_rel: src_rel}, "fields": n}。
    """
    sid = note_scheme_id(palette, tap, ln)
    scheme_dir = os.path.join(root, NOTES_DIR, sid)
    os.makedirs(scheme_dir, exist_ok=True)
    mapping_path = os.path.join(scheme_dir, "mapping.json")
    mapping = {}
    if os.path.isfile(mapping_path):
        try:
            with open(mapping_path, "r", encoding="utf-8") as f:
                mapping = json.load(f)
        except Exception:
            mapping = {}
    generated = set()
    fields = 0
    for sec, field, value in _note_paths(ini):
        source_value = _note_source_value(root, value, mapping, palette, tap, ln)
        src_files = _find_note_source_files(root, source_value)
        if not src_files:
            continue
        stem = os.path.splitext(os.path.basename(source_value.replace("\\", "/")))[0]
        if stem.lower().endswith("@2x"):
            stem = stem[:-3]
        if target and _target_of_basename(stem) != target:
            continue
        dest_rel = "%s/%s/%s" % (NOTES_DIR, sid, stem)         # ini 用：无扩展名 / 无 @2x / 无帧号
        for src_file in src_files:
            src_rel = os.path.relpath(src_file, root).replace("\\", "/")
            dest_file_rel = _dest_rel_for(src_rel, sid)        # 带扩展名（保留 @2x / 帧号）
            dest = os.path.join(root, *dest_file_rel.split("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if dest_file_rel not in generated:
                with Image.open(src_file) as img:
                    out = apply_transform(img, rgb=rgb, alpha=alpha, scale=100.0,
                                          color_mode=color_mode)
                out.save(dest)
                generated.add(dest_file_rel)
        mapping[dest_rel] = source_value
        sec.set(field, dest_rel)
        fields += 1
    with open(mapping_path, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=2, ensure_ascii=False)
    return {"id": sid, "mapping": mapping, "fields": fields}


def active_note_scheme(root, ini):
    """检测 ini 当前是否指向某个 Custom/notes/{id} 方案；返回 id 或 None。"""
    for _sec, _field, value in _note_paths(ini):
        norm = value.replace("\\", "/")
        m = re.match(r"Custom/notes/([^/]+)/", norm)
        if m:
            return m.group(1)
    return None


def restore_note_scheme(root, ini, scheme_id=None):
    """把 ini 里指向 Custom/notes/{id}（或全部 Custom/notes/）的路径改回源（Assets/...）。返回改回字段数。"""
    if scheme_id:
        sids_filter = {scheme_id}
    else:
        sids_filter = None
    mappings = {}

    def _get_mapping(sid):
        if sid not in mappings:
            mp = os.path.join(root, NOTES_DIR, sid, "mapping.json")
            data = {}
            if os.path.isfile(mp):
                try:
                    with open(mp, "r", encoding="utf-8") as f:
                        data = json.load(f)
                except Exception:
                    data = {}
            mappings[sid] = data
        return mappings[sid]

    notes = load_tweaks(root).get("notes") or {}
    palette, tap, ln = notes.get("palette"), notes.get("tap"), notes.get("ln")
    changed = 0
    for sec, field, value in _note_paths(ini):
        norm = value.replace("\\", "/")
        m = re.match(r"Custom/notes/([^/]+)/", norm)
        if not m:
            continue
        sid = m.group(1)
        if sids_filter is not None and sid not in sids_filter:
            continue
        src = _note_source_value(root, value, _get_mapping(sid), palette, tap, ln)
        if src != value:
            sec.set(field, src)
            changed += 1
    return changed
