# -*- coding: utf-8 -*-
"""动态圆环判定线贴图：按当前 skin.ini + 圆球贴图 alpha 轮廓按需烘焙。

为什么这样画（对齐 osu! 的真实渲染）
====================================
* ``KeyImageN`` / ``KeyImageND`` 在 lazer 里是铺满列宽、按贴图宽高比定高、
  底边对齐舞台底（x480 的 480）的 Sprite（``LegacyKeyArea``）——所以图里的
  横向坐标以列宽 W 为单位，纵向以 x480 的舞台坐标为基准。
* 环的内径 = 当前圆球贴图的**可见轮廓**（alpha 包围盒）：圆球贴图被拉伸到
  列宽 W，若用户给圆球加了透明边距，可见球变小、环也跟着收小并对准球心。
  当前 Pastel / Monochrome 圆球 210×190，alpha 包围盒 190×190 @(10,0)，
  即历史上写死的 ``D = 190/210 × W``。
* 环厚 ``t = 1.6 × W/74``、辉光 ``sigma = 1.5 × W/74``、顶距 ``7 × W/74``
  都随 W 等比；环底 = 球可见底边 + t（球底默认在 HitPosition）。
* 输出 @2x，像素密度 ``PXU = 3.2 px/单位``（= 2 × 逻辑 1.6；2K/1440p 下仍
  有 3.2 vs 3.0 的余量，1080p 余量更大）。4K 若要原生清晰可再提高，暂不做。

缓存与落盘
==========
* 输出目录：皮肤根 ``Custom/JudgementLine/``（可写区，且在快照作用域内）。
* ``manifest.json`` 记录每组的 (W, HIT)、球轮廓签名、recipe 版本、像素密度；
  只有签名完全一致且文件存在才复用，否则按同一配方重画（先全部在内存里
  生成好，再原子写文件；任何一步失败都不会留下半套新引用）。
* 只增删/复用本目录下 ``ring-circle-*.png``；旧宽度不再需要的生成图会清理。
"""
from __future__ import annotations

import io
import json
import math
import os
import re

import numpy as np
from PIL import Image

GEN_DIR = "Custom/JudgementLine"
STATIC_DIR = "Assets/JudgementLine"   # 出厂只读：横线/empty + 中间版本用于校验的静态烘焙图
MANIFEST = "manifest.json"
RECIPE_VERSION = 3

# 设计常量（与 7912 静态烘焙完全一致；改这里必须 bump RECIPE_VERSION）
PXU = 3.2
RING_A = 128.0
PRESSED_MAX = 204.0
PRESSED_BASE = 204.0
GLOW_GAIN = 340.0
REF_W = 74.0
T_REF = 1.6
SIGMA_REF = 1.5
MTOP_REF = 7.0

_IMAGE_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".gif")


class RingGenError(Exception):
    """圆环贴图生成失败（无法定位圆球贴图 / 没有可生成的 [Mania] 段 / 写出失败）。"""


def ring_base(w, hit):
    """生成物与静态图共用的文件名主干（不含目录、不含 @2x/-glow 后缀）。"""
    return "ring-circle-w%g-h%g" % (round(float(w), 3), round(float(hit), 3))


def gen_base(w, hit):
    return "%s/%s" % (GEN_DIR, ring_base(w, hit))


def static_base(w, hit):
    return "%s/%s" % (STATIC_DIR, ring_base(w, hit))


def _read_text(root):
    p = os.path.join(root, "skin.ini")
    if not os.path.isfile(p):
        return ""
    return open(p, "rb").read().decode("utf-8-sig", errors="replace")


def _mania_blocks(root):
    return re.split(r"(?m)(?=^\[Mania\]\s*$)", _read_text(root))[1:]


def _field(block, key):
    m = re.search(r"(?mi)^\s*%s\s*:\s*(.*?)\s*$" % re.escape(key), block)
    return m.group(1).strip() if m else ""


def _numeric_field(block, key):
    """skin.ini 数值字段只取 // 行尾注释之前的正文。"""
    return _field(block, key).split("//", 1)[0].strip()


def section_widths(block, k):
    vals = []
    for part in _numeric_field(block, "ColumnWidth").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            vals.append(float(part))
        except ValueError:
            pass
    if not vals:
        return None
    if len(vals) < k:
        vals += [vals[-1]] * (k - len(vals))
    return vals[:k]


def section_hit(block):
    raw = _numeric_field(block, "HitPosition")
    try:
        return float(raw) if raw not in (None, "") else 402.0
    except ValueError:
        return 402.0


def parse_sections(root):
    """每个有 ColumnWidth 的 [Mania] 段 → {keys, widths, hit}（与旧烘焙收集规则一致）。"""
    out = []
    for b in _mania_blocks(root):
        km = re.search(r"(?m)^\s*Keys\s*:\s*(\d+)\s*$", b)
        if not km:
            continue
        k = int(km.group(1))
        widths = section_widths(b, k)
        if not widths:
            continue
        out.append({"keys": k, "widths": widths, "hit": round(section_hit(b), 3)})
    return out


def collect_pairs(root):
    """按当前根目录 skin.ini 收集所有需要的 (W, HIT)，稳定排序。"""
    pairs = set()
    for sec in parse_sections(root):
        for w in sec["widths"]:
            pairs.add((round(w, 3), sec["hit"]))
    return sorted(pairs, key=lambda p: (p[1], -p[0]))


def _resolve_note_image(root, value):
    rel = str(value or "").strip().strip('"').replace("\\", "/")
    if not rel:
        return None
    base = rel if os.path.isabs(rel) else os.path.join(root, *rel.split("/"))
    if base.lower().endswith(_IMAGE_EXT):
        cands = [base]
    else:
        cands = [base + ".png", base + "@2x.png", base + "-0.png", base + "-0@2x.png"]
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def detect_ball(root):
    """从当前根 ini 的 NoteImage1（圆球单点）读取可见球轮廓。

    返回 {src, img_w, img_h, bbox:[x0,y0,x1,y1], sig}；尺寸按 1x 逻辑像素
    （@2x 文件折半）。圆球被拉伸到列宽 W 后：
      可见直径 D = max(bbox 宽, bbox 高) * W / img_w
      球心 X = (x0+x1)/2 * W / img_w
      可见底边 Y = HIT - (img_h - y1) * W / img_w
    """
    img_path = None
    src_val = ""
    for b in _mania_blocks(root):
        for field in ("NoteImage1", "NoteImage2", "NoteImageS"):
            val = _field(b, field)
            if not val:
                continue
            p = _resolve_note_image(root, val)
            if p:
                img_path, src_val = p, val
                break
        if img_path:
            break
    if not img_path:
        raise RingGenError("circle note texture not found (NoteImage1 in skin.ini)")
    try:
        with Image.open(img_path) as raw:
            im = raw.convert("RGBA")
    except Exception as e:
        raise RingGenError("cannot open circle note texture: %s (%s)" % (os.path.basename(img_path), e))
    bbox = im.getchannel("A").getbbox()
    if not bbox:
        raise RingGenError("circle note texture is fully transparent: %s" % os.path.basename(img_path))
    scale = 2.0 if re.search(r"@2x\.[a-z]+$", img_path, re.I) else 1.0
    w0, h0 = im.size[0] / scale, im.size[1] / scale
    b = [bbox[0] / scale, bbox[1] / scale, bbox[2] / scale, bbox[3] / scale]
    sig = "%gx%g:%g,%g,%g,%g" % (w0, h0, b[0], b[1], b[2], b[3])
    return {"src": src_val.replace("\\", "/"), "img_w": w0, "img_h": h0, "bbox": b, "sig": sig}


def is_default_ball(ball):
    """是否仍是历史上写死的内径假设（210×190、alpha 190×190 @(10,0)）。"""
    if not ball:
        return True
    return (abs(ball["img_w"] - 210) < 0.01 and abs(ball["img_h"] - 190) < 0.01
            and all(abs(a - b) < 0.01 for a, b in zip(ball["bbox"], (10, 0, 200, 190))))


def _gauss(arr, sigma):
    r = max(1, int(math.ceil(3.0 * sigma)))
    xs = np.arange(-r, r + 1, dtype=np.float64)
    k = np.exp(-(xs * xs) / (2.0 * sigma * sigma))
    k /= k.sum()
    pad = np.pad(arr, ((0, 0), (r, r)), mode="constant")
    out = np.zeros_like(arr)
    for i, wgt in enumerate(k):
        out += wgt * pad[:, i:i + arr.shape[1]]
    pad = np.pad(out, ((r, r), (0, 0)), mode="constant")
    out2 = np.zeros_like(arr)
    for i, wgt in enumerate(k):
        out2 += wgt * pad[i:i + arr.shape[0], :]
    return out2


def render_pair(w, hit, ball):
    """按配方渲染 (未按, 按下含辉光) 两张 RGBA 图。"""
    w0, h0 = ball["img_w"], ball["img_h"]
    x0, y0, x1, y1 = ball["bbox"]
    s = w / w0
    vis_w, vis_h = (x1 - x0) * s, (y1 - y0) * s
    D = max(vis_w, vis_h)
    R = D / 2.0
    t = T_REF * w / REF_W
    sigma_u = SIGMA_REF * w / REF_W
    mtop = MTOP_REF * w / REF_W
    ROUT = R + t
    CX = (x0 + x1) / 2.0 * s
    CY = hit - (h0 - y1) * s - vis_h / 2.0
    # HD canvas dimensions must be even so the 1x fallback is exactly half in both axes.
    px_w = max(2, int(round(w * PXU)))
    px_w += px_w & 1
    canvas_top = (CY - ROUT) - mtop
    px_h = max(2, int(math.ceil((480.0 - canvas_top) * PXU)))
    px_h += px_h & 1
    xs = (np.arange(px_w) + 0.5) * w / px_w
    ys = 480.0 - (px_h - (np.arange(px_h) + 0.5)) / PXU
    X, Y = np.meshgrid(xs, ys)
    rr = np.sqrt((X - CX) ** 2 + (Y - CY) ** 2)
    aa = 1.0 / PXU
    ring = np.clip((rr - R) / aa + 0.5, 0.0, 1.0) * np.clip((ROUT - rr) / aa + 0.5, 0.0, 1.0)
    ring = np.clip(ring, 0.0, 1.0)
    normal_a = ring * RING_A
    glow = _gauss(ring, sigma_u * PXU)
    pressed_a = ring * PRESSED_BASE + (1.0 - ring) * np.clip(glow * GLOW_GAIN, 0.0, PRESSED_MAX)
    pressed_a = np.clip(pressed_a, 0.0, PRESSED_MAX)

    def to_img(alpha):
        arr = np.zeros((px_h, px_w, 4), dtype=np.uint8)
        arr[:, :, 0:3] = 255
        arr[:, :, 3] = np.clip(np.round(alpha), 0, 255).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    return to_img(normal_a), to_img(pressed_a)


def half_image(im):
    """1x fallback: downsample the antialiased @2x canvas by exactly two in each axis."""
    return im.resize((im.width // 2, im.height // 2), Image.LANCZOS)


def _png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _atomic_write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _load_manifest(dir_abs):
    p = os.path.join(dir_abs, MANIFEST)
    try:
        with open(p, "r", encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) else {}
    except Exception:
        return {}


def static_fallback(root, pairs):
    """中间版本兜底：全部组合都在只读静态库里有烘焙图时返回 {pair: base}，否则 None。

    仅在动态生成失败且球仍是默认轮廓时调用（由调用方判断 is_default_ball）。
    """
    d = os.path.join(root, *STATIC_DIR.split("/"))
    out = {}
    for w, hit in pairs:
        b = ring_base(w, hit)
        if not (os.path.isfile(os.path.join(d, b + "@2x.png"))
                and os.path.isfile(os.path.join(d, b + "-glow@2x.png"))):
            return None
        out[(w, hit)] = static_base(w, hit)
    return out or None


def ensure_ring_assets(root, force=False):
    """保证当前 ini 需要的全部圆环图都在 Custom/JudgementLine/ 且与配方一致。

    返回 {bases:{(W,HIT): "Custom/JudgementLine/..."}, generated:[base…],
          reused:[base…], ball:{...}}。失败抛 RingGenError，且不改动任何生成文件。
    """
    pairs = collect_pairs(root)
    if not pairs:
        raise RingGenError("no [Mania] section with ColumnWidth / HitPosition found in skin.ini")
    ball = detect_ball(root)
    dir_abs = os.path.join(root, *GEN_DIR.split("/"))
    manifest = _load_manifest(dir_abs)
    old_entries = manifest.get("entries") if isinstance(manifest.get("entries"), dict) else {}
    new_entries = {}
    payload = []          # [(abs_path, bytes)] —— 全部渲染成功后才开始写盘
    generated, reused, bases = [], [], {}
    for w, hit in pairs:
        base = ring_base(w, hit)
        rel = gen_base(w, hit)
        bases[(w, hit)] = rel
        fn = os.path.join(dir_abs, base + "@2x.png")
        fg = os.path.join(dir_abs, base + "-glow@2x.png")
        fn1 = os.path.join(dir_abs, base + ".png")
        fg1 = os.path.join(dir_abs, base + "-glow.png")
        old = old_entries.get(base)
        fresh = (not force and isinstance(old, dict)
                 and old.get("ball_sig") == ball["sig"]
                 and old.get("recipe") == RECIPE_VERSION
                 and abs(float(old.get("density", 0)) - PXU) < 1e-6
                 and all(os.path.isfile(p) for p in (fn, fg, fn1, fg1)))
        if fresh:
            reused.append(base)
            new_entries[base] = old
            continue
        try:
            im_n, im_g = render_pair(w, hit, ball)
            bn, bg = _png_bytes(im_n), _png_bytes(im_g)
        except Exception as e:
            raise RingGenError("render failed for %s: %s" % (base, e))
        payload.append((fn, bn))
        payload.append((fg, bg))
        payload.append((fn1, _png_bytes(half_image(im_n))))
        payload.append((fg1, _png_bytes(half_image(im_g))))
        new_entries[base] = {
            "w": w, "hit": hit, "ball_sig": ball["sig"],
            "recipe": RECIPE_VERSION, "density": PXU,
            "files": [base + "@2x.png", base + "-glow@2x.png", base + ".png", base + "-glow.png"],
        }
        generated.append(base)
    # ---- 渲染全部成功，开始落盘 ----
    try:
        os.makedirs(dir_abs, exist_ok=True)
        for path, data in payload:
            _atomic_write(path, data)
        needed_files = set()
        for w, hit in pairs:
            b = ring_base(w, hit)
            needed_files.update((b + "@2x.png", b + "-glow@2x.png", b + ".png", b + "-glow.png"))
        for fn in os.listdir(dir_abs):
            if fn.startswith("ring-circle-") and fn.endswith(".png") and fn not in needed_files:
                try:
                    os.remove(os.path.join(dir_abs, fn))
                except OSError:
                    pass
        new_mf = {"version": 1, "recipe": RECIPE_VERSION, "density": PXU,
                  "ball": {"sig": ball["sig"], "src": ball["src"], "bbox": ball["bbox"],
                           "img_w": ball["img_w"], "img_h": ball["img_h"]},
                  "entries": new_entries}
        if new_mf != manifest:
            _atomic_write(os.path.join(dir_abs, MANIFEST),
                          json.dumps(new_mf, indent=2, ensure_ascii=False).encode("utf-8"))
    except Exception as e:
        raise RingGenError("cannot write generated ring textures: %s" % e)
    return {"bases": bases, "generated": generated, "reused": reused, "ball": ball}
