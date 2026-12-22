# -*- coding: utf-8 -*-
"""环形判定线（通用轮廓描边）：按每列当前生效 tap 的 alpha 轮廓生成圆环 / 圆角方框。

* 默认圆球（210×190, alpha 190×190）走旧 `judge_rings.render_pair` 精确配方（与 21 组静态
  烘焙逐像素一致），文件名 `ring-circle-w{W}-h{HIT}`。
* 其它任何 tap 轮廓（自定义 Note、Tap-bold/light/round/o2jam…）用 alpha 掩码 + 距离场
  生成描边带：外描边 → 与轨边紧贴后同步内收 → 最大宽度时四边内描边；底部贴 HitPosition。
  文件名 `ring-shape-<hash>`；与旧文件同在 Custom/JudgementLine/。
* 每列独立：不同列可以引用不同形状的环/框图，由 `_judge_ring_block` 写对应 KeyImage。
* 完全透明（宽/高=0）的列不生成环/框，也不写该列 KeyImage（按用户确认：边缘情况无所谓）。
"""
import hashlib
import json
import math
import os

import numpy as np
from PIL import Image

from data import judge_rings as _jr

GEN_DIR = _jr.GEN_DIR
MANIFEST = "manifest-shape.json"
RECIPE = 3
PXU = 3.2
RING_A = 128.0
PRESSED_BASE = 204.0
PRESSED_MAX = 204.0
GLOW_GAIN = 340.0


def _gauss(arr, sigma):
    if sigma <= 0:
        return arr
    r = int(max(1, math.ceil(sigma * 3)))
    xs = np.arange(-r, r + 1, dtype=np.float64)
    k = np.exp(-0.5 * (xs / sigma) ** 2)
    k = (k / k.sum()).astype(np.float32)
    a = arr.astype(np.float32)
    out = np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), 1, a)
    out = np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), 0, out)
    return out.astype(np.float32)


def _png_bytes(im):
    import io
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _atomic_write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _load_manifest(dir_abs):
    try:
        with open(os.path.join(dir_abs, MANIFEST), "r", encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) else {}
    except Exception:
        return {}


def _ball_for_image(path, src_val):
    try:
        with Image.open(path) as raw:
            im = raw.convert("RGBA")
    except Exception:
        return None
    bbox = im.getchannel("A").getbbox()
    if not bbox:
        return None
    import re
    scale = 2.0 if re.search(r"@2x\.[a-z]+$", path, re.I) else 1.0
    w0, h0 = im.size[0] / scale, im.size[1] / scale
    b = [bbox[0] / scale, bbox[1] / scale, bbox[2] / scale, bbox[3] / scale]
    sig = "%gx%g:%g,%g,%g,%g" % (w0, h0, b[0], b[1], b[2], b[3])
    return {"src": str(src_val or "").replace("\\", "/"), "img_w": w0, "img_h": h0,
            "bbox": b, "sig": sig}


def _section_columns(root):
    """[(sec_idx, W, HIT, [ (col_idx, effective_tap_path, effective_value), ... ])]"""
    import skin_customizer as sc
    text, _bom, _crlf = sc._read_ini(os.path.join(root, "skin.ini"))
    sections = sc.re.split(r"(?m)(?=^\[Mania\]\s*$)", text)[1:]
    out = []
    for si, b in enumerate(sections):
        k = sc._section_key(b)
        if k is None:
            out.append((si, None, None, []))
            continue
        widths = _jr.section_widths(b, k)
        if not widths:
            out.append((si, None, None, []))
            continue
        hit = round(_jr.section_hit(b), 3)
        cols = []
        for i in range(len(widths)):
            val = _jr._field(b, "NoteImage%d" % i)
            p = _jr._resolve_note_image(root, val) if val else None
            cols.append((i, p, val))
        out.append((si, k, (widths, hit), cols))
    return out


def _shape_source_mask(img_path, w, hit):
    """Decode the effective Tap silhouette to its raster mask and content signature."""
    with Image.open(img_path) as raw:
        im = raw.convert("RGBA")
    iw, ih = im.size
    if iw <= 0 or ih <= 0:
        return None
    px_w = max(2, int(round(w * PXU)))
    px_w += px_w & 1  # even HD width -> exact 2:1 with the 1x fallback
    disp_h = ih / float(iw) * w
    px_disp_h = max(1, int(round(disp_h * PXU)))
    alpha = np.asarray(im.getchannel("A").resize((px_w, px_disp_h), Image.LANCZOS))
    mask = alpha >= 128
    if not mask.any():
        return None
    sig = hashlib.sha1(mask.tobytes() + ("|%g|%g|%d" % (w, hit, RECIPE)).encode()).hexdigest()[:12]
    return mask, px_w, disp_h, px_disp_h, sig


def _shape_pair(img_path, w, hit, prepared=None):
    """通用轮廓：返回 (normal_img, glow_img, shape_sig)。"""
    data = prepared if prepared is not None else _shape_source_mask(img_path, w, hit)
    if data is None:
        return None
    mask, px_w, disp_h, px_disp_h, sig = data
    t = _jr.T_REF * w / _jr.REF_W
    sigma_u = _jr.SIGMA_REF * w / _jr.REF_W
    mtop = _jr.MTOP_REF * w / _jr.REF_W
    bb = np.nonzero(mask.any(axis=1))[0]
    bbx = np.nonzero(mask.any(axis=0))[0]
    if len(bb) == 0 or len(bbx) == 0:
        return None
    visible_w_px = int(bbx.max() - bbx.min() + 1)
    m_units = max(0.0, (px_w - visible_w_px) / 2.0 / PXU)
    canvas_top = hit - disp_h - t - mtop
    px_h = int(math.ceil((480.0 - canvas_top) * PXU))
    px_h = max(2, px_h, px_disp_h + 1)
    px_h += px_h & 1  # even HD height -> exact 2:1 with the 1x fallback
    ys = canvas_top + (np.arange(px_h) + 0.5) / PXU
    end_idx = int(round((hit - canvas_top) * PXU))
    end_idx = min(px_h, max(0, end_idx))
    start_idx = end_idx - px_disp_h
    full = np.zeros((px_h, px_w), dtype=bool)
    s0 = max(0, start_idx)
    e0 = min(px_h, end_idx)
    m0 = s0 - start_idx
    if e0 > s0:
        full[s0:e0, :] = mask[m0:m0 + (e0 - s0), :]
    mask = full
    if not mask.any():
        return None
    # 边界像素 + 邻域候选（只算距边界 ±t 内的距离场）
    pad = np.pad(mask, 1, mode="constant", constant_values=False)
    eroded = (mask & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    boundary = mask & ~eroded
    bys, bxs = np.nonzero(boundary)
    if len(bxs) == 0:
        return None
    rad_px = int(math.ceil(t * PXU)) + 2
    dil = mask.copy()
    for _ in range(rad_px):
        p = np.pad(dil, 1, mode="constant", constant_values=False)
        dil = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    cys, cxs = np.nonzero(dil)
    P = np.stack([bxs, bys], 1).astype(np.float32)
    dmin = np.empty(len(cxs), dtype=np.float32)
    for s in range(0, len(cxs), 20000):
        C = np.stack([cxs[s:s + 20000], cys[s:s + 20000]], 1).astype(np.float32)
        d2 = ((C[:, None, :] - P[None, :, :]) ** 2).sum(2).min(1)
        dmin[s:s + 20000] = np.sqrt(d2)
    D = np.full(mask.shape, 1e6, dtype=np.float32)
    D[cys, cxs] = np.where(mask[cys, cxs], -dmin, dmin) / PXU
    D[mask & ~dil] = -1e6
    d_high = min(t, m_units)
    d_low = -(t - m_units) if m_units < t else 0.0
    aa = 1.0 / PXU
    band = (np.clip((D - d_low) / aa + 0.5, 0.0, 1.0)
            * np.clip((d_high - D) / aa + 0.5, 0.0, 1.0))
    normal_a = band * RING_A
    glow = _gauss(band, sigma_u * PXU)
    pressed_a = band * PRESSED_BASE + (1.0 - band) * np.clip(glow * GLOW_GAIN, 0.0, PRESSED_MAX)
    pressed_a = np.clip(pressed_a, 0.0, PRESSED_MAX)

    def to_img(a):
        arr = np.zeros((px_h, px_w, 4), dtype=np.uint8)
        arr[:, :, 0:3] = 255
        arr[:, :, 3] = np.clip(np.round(a), 0, 255).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    return to_img(normal_a), to_img(pressed_a), sig


def ensure_outline_assets(root, force=False):
    """按每列当前 tap 轮廓生成/复用环/框图。

    返回 {"columns": {sec_idx: [base_or_None per column]}, "generated": [...], "reused": [...],
          "circle_ball": ball or None}。
    """
    cols_data = _section_columns(root)
    dir_abs = os.path.join(root, *GEN_DIR.split("/"))
    manifest = _load_manifest(dir_abs)
    old_entries = manifest.get("entries") if isinstance(manifest.get("entries"), dict) else {}
    new_entries = {}
    payload = []
    generated, reused = [], []
    columns = {}
    circle_ball = None

    def _build_circle(w, hit, ball):
        nonlocal circle_ball
        circle_ball = circle_ball or ball
        base = _jr.ring_base(w, hit)
        fn = os.path.join(dir_abs, base + "@2x.png")
        fg = os.path.join(dir_abs, base + "-glow@2x.png")
        fn1 = os.path.join(dir_abs, base + ".png")
        fg1 = os.path.join(dir_abs, base + "-glow.png")
        old = old_entries.get(base)
        fresh = (not force and isinstance(old, dict)
                 and old.get("kind") == "circle"
                 and old.get("ball_sig") == ball["sig"]
                 and old.get("recipe") == _jr.RECIPE_VERSION
                 and abs(float(old.get("density", 0)) - PXU) < 1e-6
                 and all(os.path.isfile(p) for p in (fn, fg, fn1, fg1)))
        if fresh:
            if base not in reused:
                reused.append(base)
            new_entries[base] = old
            return "Custom/JudgementLine/" + base
        try:
            im_n, im_g = _jr.render_pair(w, hit, ball)
        except Exception as e:
            raise _jr.RingGenError("render failed for %s: %s" % (base, e))
        payload.append((fn, _png_bytes(im_n)))
        payload.append((fg, _png_bytes(im_g)))
        payload.append((fn1, _png_bytes(_jr.half_image(im_n))))
        payload.append((fg1, _png_bytes(_jr.half_image(im_g))))
        if base not in generated:
            generated.append(base)
        new_entries[base] = {"kind": "circle", "w": w, "hit": hit,
                             "ball_sig": ball["sig"], "recipe": _jr.RECIPE_VERSION,
                             "density": PXU, "files": [base + "@2x.png", base + "-glow@2x.png", base + ".png", base + "-glow.png"]}
        return "Custom/JudgementLine/" + base

    for si, k, geo, cols in cols_data:
        if not cols:
            columns[si] = []
            continue
        widths, hit = geo
        bases = []
        for i, img_path, val in cols:
            w = round(float(widths[i]), 3)
            if not img_path or not os.path.isfile(img_path):
                bases.append(None)
                continue
            ball = _ball_for_image(img_path, val)
            if ball is None:
                bases.append(None)
                continue
            if _jr.is_default_ball(ball):
                bases.append(_build_circle(w, hit, ball))
                continue
            # 缓存身份取实际 alpha 轮廓像素，而不是 Tap 文件路径：仅配色不同的 tap1/2/S 共用同一组环图。
            src_key = ("%s|%g|%g|%d" % (val or os.path.relpath(img_path, root), w, hit, RECIPE))
            try:
                prepared = _shape_source_mask(img_path, w, hit)
            except Exception as e:
                raise _jr.RingGenError("shape frame failed for col %d: %s" % (i, e))
            if prepared is None:
                bases.append(None)
                continue
            sig = prepared[4]
            base = "ring-shape-%s-w%g-h%g" % (sig, w, hit)
            rel = "Custom/JudgementLine/" + base
            if base in new_entries:
                bases.append(rel)
                continue
            fn = os.path.join(dir_abs, base + "@2x.png")
            fg = os.path.join(dir_abs, base + "-glow@2x.png")
            fn1 = os.path.join(dir_abs, base + ".png")
            fg1 = os.path.join(dir_abs, base + "-glow.png")
            old = old_entries.get(base)
            fresh = (not force and isinstance(old, dict) and old.get("kind") == "shape"
                     and old.get("sig") == sig and old.get("recipe") == RECIPE
                     and abs(float(old.get("density", 0)) - PXU) < 1e-6
                     and all(os.path.isfile(p) for p in (fn, fg, fn1, fg1)))
            if fresh:
                if base not in reused:
                    reused.append(base)
                new_entries[base] = old
                bases.append(rel)
                continue
            try:
                res = _shape_pair(img_path, w, hit, prepared)
            except Exception as e:
                raise _jr.RingGenError("shape frame failed for col %d: %s" % (i, e))
            if res is None:
                bases.append(None)
                continue
            im_n, im_g, sig = res
            payload.append((fn, _png_bytes(im_n)))
            payload.append((fg, _png_bytes(im_g)))
            payload.append((fn1, _png_bytes(_jr.half_image(im_n))))
            payload.append((fg1, _png_bytes(_jr.half_image(im_g))))
            if base not in generated:
                generated.append(base)
            new_entries[base] = {"kind": "shape", "src": src_key, "sig": sig,
                                 "w": w, "hit": hit, "recipe": RECIPE, "density": PXU,
                                 "files": [base + "@2x.png", base + "-glow@2x.png", base + ".png", base + "-glow.png"]}
            bases.append(rel)
        columns[si] = bases

    # 全部渲染成功后才落盘
    try:
        os.makedirs(dir_abs, exist_ok=True)
        for path, data in payload:
            _atomic_write(path, data)
        needed_files = set()
        for b, ent in new_entries.items():
            needed_files.update(ent.get("files") or [])
        for fn in os.listdir(dir_abs):
            if ((fn.startswith("ring-shape-") or fn.startswith("ring-circle-"))
                    and fn.endswith(".png") and fn not in needed_files):
                try:
                    os.remove(os.path.join(dir_abs, fn))
                except OSError:
                    pass
        new_mf = {"version": 1, "recipe": RECIPE, "density": PXU, "entries": new_entries}
        if new_mf != manifest:
            _atomic_write(os.path.join(dir_abs, MANIFEST),
                          json.dumps(new_mf, indent=2, ensure_ascii=False).encode("utf-8"))
        # 兼容旧读端（judge_rings._load_manifest / 迁移检查）：manifest.json 只记圆球条目。
        legacy = {b: e for b, e in new_entries.items() if e.get("kind") == "circle"}
        old_legacy = _jr._load_manifest(dir_abs)
        old_entries2 = old_legacy.get("entries") if isinstance(old_legacy.get("entries"), dict) else {}
        if legacy or old_entries2:
            if (legacy != old_entries2 or old_legacy.get("recipe") != _jr.RECIPE_VERSION
                    or abs(float(old_legacy.get("density", 0) or 0) - PXU) > 1e-6):
                lm = {"version": 1, "recipe": _jr.RECIPE_VERSION, "density": PXU, "entries": legacy}
                _atomic_write(os.path.join(dir_abs, _jr.MANIFEST),
                              json.dumps(lm, indent=2, ensure_ascii=False).encode("utf-8"))
    except Exception as e:
        raise _jr.RingGenError("cannot write generated outline textures: %s" % e)
    return {"columns": columns, "generated": sorted(generated), "reused": sorted(reused),
            "circle_ball": circle_ball}


def static_columns(root):
    """动态生成失败时的兜底：仅当每列都是默认圆球且静态库齐全时返回 per-column bases。"""
    cols_data = _section_columns(root)
    pairs = set()
    info = []
    for si, k, geo, cols in cols_data:
        if not cols:
            info.append((si, []))
            continue
        widths, hit = geo
        row = []
        for i, img_path, val in cols:
            if not img_path:
                return None
            ball = _ball_for_image(img_path, val)
            if not _jr.is_default_ball(ball):
                return None
            w = round(float(widths[i]), 3)
            pairs.add((w, round(float(hit), 3)))
            row.append((w, round(float(hit), 3)))
        info.append((si, row))
    fb = _jr.static_fallback(root, sorted(pairs))
    if not fb:
        return None
    out = {}
    for si, row in info:
        out[si] = [fb.get((w, h)) for (w, h) in row]
    return out
