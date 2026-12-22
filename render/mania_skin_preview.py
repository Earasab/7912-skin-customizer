"""osu!mania 打歌面板预览渲染器。

本文件从 OsuSkinMaker（MIT，作者 fengpengGG）的 gui.py 整段移植：
`_draw` 及其全部辅助方法（图片加载/@2x、长条合成、HUD 数字、舞台边框、
连击图、血条等），仅做了两处适配：
  1. skin.ini 数据来源换成 SkinIni 对象；
  2. 把 tkinter 变量（aspect_var/bg_var/...）换成构造参数。

这样渲染行为与 OsuSkinMaker 一致，而不是简化重写。
"""

from __future__ import annotations

from collections import OrderedDict
import os
import re

from PIL import Image, ImageChops, ImageTk

from data import column_colors as _cc

HAS_PIL = True


class _TransientImageKey:
    """Identity cache key that keeps a synthesized PIL image alive (safe across id reuse)."""
    __slots__ = ("image",)

    def __init__(self, image):
        self.image = image

    def __hash__(self):
        return id(self.image)

    def __eq__(self, other):
        return isinstance(other, _TransientImageKey) and self.image is other.image


NOTE_COLORS = ["#4fc3f7", "#ff8a65", "#fff176", "#aed581", "#f06292",
               "#ba68c8", "#4db6ac", "#ffd54f", "#90a4ae"]

_DIGIT_FILES = {
    "0": "0", "1": "1", "2": "2", "3": "3", "4": "4",
    "5": "5", "6": "6", "7": "7", "8": "8", "9": "9",
    ",": "comma", ".": "dot", "%": "percent", "x": "x",
}


def _num(s, default=0.0):
    try:
        return float(s)
    except (TypeError, ValueError):
        return default


def _column_flip(vals, upside, name, col, suffix=""):
    """Per-column flip overrides the global command; either one only applies while upside down."""
    raw = vals.get("%s%d%s" % (name, col, suffix))
    if raw is None or str(raw).strip() == "":
        raw = vals.get(name)
    return bool(upside) and str(raw).strip().lower() not in ("0", "false", "no")


def _choice(s, default):
    s = str(s).split("=", 1)[0].strip()
    try:
        return float(s)
    except (TypeError, ValueError):
        return default


def _num_list(s, default, count):
    parts = [p.strip() for p in str(s).split(",")] if s else []
    out = []
    for i in range(count):
        if i < len(parts) and parts[i]:
            out.append(_num(parts[i], default))
        else:
            out.append(default)
    return out


def parse_rgb(text):
    parts = [p.strip() for p in text.split(",")]
    if len(parts) >= 3:
        try:
            return tuple(max(0, min(255, int(float(p)))) for p in parts[:3])
        except ValueError:
            return None
    return None


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


class SkinFiles:
    """皮肤目录索引（替代 OsuSkinMaker 的 SkinManager：按文件名查路径）。"""

    IMG_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.bmp')

    def __init__(self, root):
        self.root = root
        self._index = {}      # stem(lower, 去 @2x) -> [@2x path, 普通 path]
        self._exact = {}      # 相对路径(去扩展名, lower) -> path
        self.scan()

    def scan(self):
        self._index = {}
        self._exact = {}
        if not self.root or not os.path.isdir(self.root):
            return
        skip_top = {".git", "__pycache__", "backup", "presets", "7912 skin customizer"}
        # Collect candidates per stem with explicit priority so skin root files
        # ALWAYS win over subdirectories (e.g. Assets/, Custom/orig/), and @2x
        # wins over 1x at the same directory depth.
        buckets = {}  # stem_no2x -> list[(priority_tuple, full_path)]
        for dp, dn, fn in os.walk(self.root):
            rel_dir = os.path.relpath(dp, self.root).replace('\\', '/')
            if rel_dir == '.':
                dn[:] = [d for d in sorted(dn) if d.lower() not in skip_top]
                depth = 0
                in_orig = False
                in_library = False
            else:
                parts = [p.lower() for p in rel_dir.split('/')]
                if parts[0] in skip_top or (len(parts) >= 2 and parts[0] == 'custom' and parts[1] == 'orig'):
                    dn[:] = []
                    continue
                dn[:] = [d for d in sorted(dn)
                         if d.lower() not in ('.git', '__pycache__')
                         and not (parts[0] == 'custom' and d.lower() == 'orig')]
                depth = len(parts)
                in_orig = False
                in_library = parts[0] in ('assets', 'custom')
            for f in sorted(fn):
                low = f.lower()
                if not low.endswith(self.IMG_EXT):
                    continue
                full = os.path.join(dp, f)
                rel = os.path.relpath(full, self.root).replace('\\', '/').lower()
                stem = os.path.splitext(rel)[0]
                self._exact[stem] = full
                if in_orig:
                    continue
                base = os.path.splitext(low)[0]
                is_hd = base.endswith('@2x')
                if is_hd:
                    base = base[:-3]
                prio = (1 if in_library else 0, depth, 0 if is_hd else 1, rel)
                buckets.setdefault(base, []).append((prio, full))
        for base, items in buckets.items():
            items.sort(key=lambda it: it[0])
            self._index[base] = [full for _prio, full in items]

    @staticmethod
    def is_hd_path(path):
        return os.path.splitext(path)[0].lower().endswith('@2x')

    def path_for(self, base):
        if not base:
            return None
        key = os.path.splitext(str(base).strip().lower())[0]
        lst = self._index.get(key)
        if lst:
            return lst[0]
        lst_anim = self._index.get(key + "-0")
        return lst_anim[0] if lst_anim else None

    def path_for_stem(self, stem):
        """按文件名（不含扩展名）查找，@2x 优先。"""
        return self.path_for(stem)

    def path_for_exact(self, base):
        if not base:
            return None
        key = os.path.splitext(str(base).strip().replace('\\', '/').lower())[0]
        for cand in (key + "@2x", key, key + "-0@2x", key + "-0"):
            hit = self._exact.get(cand)
            if hit:
                return hit
        return None


class SkinPreview:
    """mania 打歌面板渲染器（行为对齐 OsuSkinMaker）。"""

    HIT_CHOICES = ["300g", "300", "200", "100", "50", "miss"]

    # 判定评分值 -> 依次尝试的皮肤文件名（mania-* 优先，其次旧式 hit*）
    HIT_LOOKUP = {
        "300g": ["mania-hit300g", "hit300g"],
        "300": ["mania-hit300", "hit300"],
        "200": ["mania-hit200", "hit200"],
        "100": ["mania-hit100", "hit100"],
        "50": ["mania-hit50", "hit50"],
        "miss": ["mania-hit0", "hit0"],
    }

    # 判定评分值 -> skin.ini 中对应的 [Mania] 命令名
    HIT_INI_KEYS = {
        "300g": "Hit300g",
        "300": "Hit300",
        "200": "Hit200",
        "100": "Hit100",
        "50": "Hit50",
        "miss": "Hit0",
    }

    def __init__(self, canvas, ini, skin_root, keys=4, aspect=16.0 / 9.0,
                 show_bg=False, show_warning=False, show_comboburst=False,
                 show_default=True, page="游玩界面",
                 score_text="00028305", acc_text="97.80", combo_text="229",
                 hit_text="300", client="stable"):
        self.canvas = canvas
        self.ini = ini
        self.files = SkinFiles(skin_root)
        self.aspect = aspect
        self.show_bg = show_bg
        self.show_warning = show_warning
        self.show_comboburst = show_comboburst
        self.show_default = show_default
        self.show_skip = False
        self.page = page
        self.client = client
        self.aspect_label = "16:9" if abs(aspect - 16.0 / 9.0) < 0.01 else (
            "16:10" if abs(aspect - 16.0 / 10.0) < 0.01 else (
                "4:3" if abs(aspect - 4.0 / 3.0) < 0.01 else (
                    "5:4" if abs(aspect - 5.0 / 4.0) < 0.01 else (
                        "21:9" if abs(aspect - 21.0 / 9.0) < 0.01 else
                        ("%g:%g" % (round(aspect * 100), 100))))))
        self.score_text = score_text
        self.acc_text = acc_text
        self.combo_text = combo_text
        self.hit_text = hit_text
        self._img_cache = OrderedDict()
        self._photo_cache = OrderedDict()
        self._hold_body_cache = OrderedDict()
        self._digit_path_cache = {}
        self.img_cache_limit = 48
        self.photo_cache_limit = 384
        self.hold_body_cache_limit = 64
        self._keys = keys
        # 可选：候选 note 素材覆盖（Notes 大预览 / Note 设计器用；不改磁盘 ini）
        # 键为默认素材基名（mania-note1 / mania-note1H / mania-note1L ...），值为文件路径。
        self.note_overrides = {}
        # Other draft textures supplied as in-memory PIL images (e.g. score-percent).
        self.asset_overrides = {}
        self._layer_combo = None
        self._layer_hit = None

    def _collect_values(self, keys):
        """从 SkinIni 的 [Mania] 段读出字段 dict。"""
        sec = self.ini.mania_for(keys)
        vals = {}
        if sec is not None:
            for e in sec.entries:
                if not e.is_comment and e.key:
                    vals[e.key] = e.value
        vals["Keys"] = str(keys)
        return vals

    def _draw_play_skip(self, sx, sy, screen_w, screen_h, scale):
        """绘制游玩界面的“跳过”按钮（play-skip，右下角）。"""
        if not self.show_skip:
            return
        path = self._resolve_path(None, "play-skip")
        img = self._open_img_or_none(path) if path else None
        if img is not None and img.size[0] > 0 and img.size[1] > 0:
            w = max(1, int(img.size[0] / 1.6 * scale))
            h = max(1, int(img.size[1] / 1.6 * scale))
            photo = self._photo(img, w, h)
            if photo:
                self.canvas.create_image(sx + screen_w, sy + screen_h,
                                         image=photo, anchor="se",
                                         tags=("pick:play-skip",))

    def draw(self, keys=None, overrides=None):
        """渲染当前键数。每次重绘都先清空画布，避免旧图层叠加。

        overrides: 可选的字段覆盖（如未应用的 Layout 规则生成的几何），
        只影响预览，不改 skin.ini。
        """
        k = keys if keys is not None else self._keys
        self._keys = k
        vals = self._collect_values(k)
        if overrides:
            vals.update(overrides)
        self.canvas.delete("all")
        self._layer_combo = None
        self._layer_hit = None
        self.draw_values(vals)

    # 以下为从 OsuSkinMaker 移植的方法
    def _parse_rgba(self, text, default=(0, 0, 0, 255)):
        parts = [p.strip() for p in str(text).split(",")] if text else []
        if len(parts) < 3:
            return default
        rgb = [_num(parts[0], default[0]), _num(parts[1], default[1]), _num(parts[2], default[2])]
        a = _num(parts[3], default[3]) if len(parts) >= 4 else default[3]
        return (int(max(0, min(255, rgb[0]))), int(max(0, min(255, rgb[1]))),
                int(max(0, min(255, rgb[2]))), int(max(0, min(255, a))))

    def _files_path(self, base, exact=False):
        """按 base 查 SkinManager 的文件路径；exact=True 时仅精确匹配
        （skin.ini 指定的路径不应回退到根目录同名文件）。"""
        mgr = self.files
        if not mgr or not base:
            return None
        return mgr.path_for_exact(base) if exact else mgr.path_for(base)

    def _show_default_on(self) -> bool:
        """“缺失组件显示默认组件”设置开关是否开启（默认组件保持原样）。"""
        return bool(self.show_default)

    def _img_path(self, base):
        return self._files_path(base)

    def _img_path_exact(self, base):
        return self._files_path(base, exact=True)

    def _resolve_path(self, ini_value, *default_bases):
        """按官方优先级解析素材路径，返回文件路径或 None。

        优先级（与 osu! 官方行为一致）：
        1. skin.ini 指定的路径 → @2x 版本
        2. skin.ini 指定的路径 → 原版（非 @2x）
        3. 默认文件名 → @2x 版本（从根目录/子目录查找）
        4. 默认文件名 → 原版（从根目录/子目录查找）

        返回第一个能命中的文件路径；全部找不到返回 None。
        """
        if self.note_overrides:
            for db in default_bases:
                cand = self.note_overrides.get(db)
                if cand and os.path.isfile(cand):
                    return cand
        # 优先：skin.ini 指定路径（精确匹配，@2x 优先）
        if ini_value:
            probe = ini_value.strip().strip('"')
            # skin.ini 路径可带图片扩展名（如 mania/key-60-white.png），而扫描索引
            # 用 parse_stem 去掉了扩展名；这里剥离后再匹配，带不带后缀都能命中
            if os.path.splitext(probe)[1].lower() in (".png", ".gif", ".jpg", ".jpeg"):
                probe = os.path.splitext(probe)[0]
            p = self._img_path_exact(probe)
            if p:
                return p
        # 其次：默认文件名（模糊匹配，@2x 优先，支持回退到 stem 查找）
        for base in default_bases:
            if base:
                p = self._img_path(base)
                if p:
                    return p
        return None

    def _open_img_or_none(self, path):
        """统一入口：返回已处理 @2x 的 PIL 图，不可用时返回 None。"""
        if not HAS_PIL or path is None:
            return None
        return self._open_skin_image(path)

    def _open_skin_image(self, path):
        """打开皮肤图片并按官方规则处理 @2x（带缓存，跨刷新复用）。

        缓存记录文件修改时间与大小：素材文件被覆盖/替换后（mtime 或大小
        变化）下次绘制会自动重新加载，无需手动清缓存。
        """
        if not HAS_PIL or path is None:
            return None
        try:
            st = os.stat(path)
            mtime, size = st.st_mtime, st.st_size
        except OSError:
            return None
        ent = self._img_cache.get(path)
        if ent is not None and ent[0] == mtime and ent[1] == size:
            self._img_cache.move_to_end(path)
            return ent[2]
        try:
            with Image.open(path) as raw:
                img = raw.convert("RGBA")
            slice_match = re.search(r"\.__pvslice_(top|bottom)_(\d+)\.png$", os.path.basename(path))
            if slice_match:
                img._skin_preview_slice = slice_match.group(1)
                img._skin_full_height = int(slice_match.group(2))
            if img.size[0] <= 0 or img.size[1] <= 0:
                img = Image.new("RGBA", (1, 1))
            if self.files.is_hd_path(path):
                w, h = img.size
                w, h = max(1, w // 2), max(1, h // 2)
                img = img.resize((w, h), Image.LANCZOS)
            self._img_cache[path] = (mtime, size, img)
            self._img_cache.move_to_end(path)
            while len(self._img_cache) > self.img_cache_limit:
                self._img_cache.popitem(last=False)
            img._skin_key = path        # 稳定键：供 _photo 缓存使用，避免 id 复用误命中
            img._skin_mtime = (mtime, size)  # 内容标识：防同路径换图仍显示旧图
            return img
        except Exception:
            return None

    def clear_img_cache(self):
        """换肤时清除 PIL 原图缓存与 PhotoImage 缓存。

        canvas 上仍引用着旧 PhotoImage，但 delete("all") 之后它们不再被画布
        引用，若缓存已清空会被 GC 导致画面闪空；所以应由下一次 _do_refresh
        在 delete("all") 之后重绘时按需重建。跨皮肤不留旧图可防止内存累积。
        """
        self._img_cache.clear()
        self._photo_cache.clear()
        self._hold_body_cache.clear()
        self._digit_path_cache.clear()

    def drop_paths_under(self, directory):
        """Forget cached PIL/Photo/hold entries for an evicted temporary preview directory."""
        prefix = os.path.normcase(os.path.abspath(directory)) + os.sep

        def under(value):
            return isinstance(value, str) and os.path.normcase(os.path.abspath(value)).startswith(prefix)

        for key in [k for k in self._img_cache if under(k)]:
            self._img_cache.pop(key, None)
        for key in [k for k in self._photo_cache if isinstance(k, tuple) and k and under(k[0])]:
            self._photo_cache.pop(key, None)
        for key in [k for k in self._hold_body_cache if isinstance(k, tuple) and k and under(k[0])]:
            self._hold_body_cache.pop(key, None)

    def _photo(self, img, w, h, flip_h=False, flip_v=False):
        """把 PIL.Image 缩放到 w×h 并转成 PhotoImage（带缓存，保存引用防 GC）。
        翻转在缩放后进行（垂直/水平翻转与缩放可交换），与缩放共用同一缓存条目。"""
        # 缓存键优先用 img 绑定的稳定键（_open_skin_image 设置），
        # 避免用 id(img)：临时构造的合成图（如 body 平铺）每次 id 都变，
        # 导致缓存永不命中；同时避免对象被 GC 后 id 复用造成误命中。
        # 键中并入 _skin_mtime：同一路径文件被替换（内容变化）后不再命中
        # 旧 PhotoImage，否则“删除素材后重新添加”会一直显示旧图。
        # Synthesized images have no stable path: key by object identity itself (not id())
        # so the object stays alive and Python cannot reuse its id for a different image.
        key = (getattr(img, "_skin_key", None) or _TransientImageKey(img),
               getattr(img, "_skin_mtime", None),
               int(w), int(h), bool(flip_h), bool(flip_v))
        hit = self._photo_cache.get(key)
        if hit is not None:
            self._photo_cache.move_to_end(key)
            return hit
        out = img.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)
        if flip_v:
            out = out.transpose(Image.FLIP_TOP_BOTTOM)
        if flip_h:
            out = out.transpose(Image.FLIP_LEFT_RIGHT)
        photo = ImageTk.PhotoImage(out)
        self._photo_cache[key] = photo
        self._photo_cache.move_to_end(key)
        while len(self._photo_cache) > self.photo_cache_limit:
            self._photo_cache.popitem(last=False)
        return photo

    def _tint(self, img, rgb):
        """把图片与一个纯色相乘（对应 osu! 的 Multiplicative 混合）。
        rgb 为 (r,g,b) 0-255；返回新的 RGBA 图。"""
        tint = Image.new("RGBA", img.size, (int(rgb[0]), int(rgb[1]), int(rgb[2]), 255))
        return ImageChops.multiply(img.convert("RGBA"), tint)

    @staticmethod
    def _ln_cap_vertical_factor(img, note_body_style, k, scale):
        """Compensate oval caps in legacy L PNGs: Stable shows a rounded cap as a near-semicircle."""
        if note_body_style not in (1, 2) or k <= 0 or scale <= 0:
            return 1.0
        alpha = img.getchannel("A")
        w, h = img.size
        rows = range(h - 1, -1, -1) if note_body_style == 2 else range(h)
        widths = []
        for count, y in enumerate(rows):
            if count >= 2048:
                break
            box = alpha.crop((0, y, w, y + 1)).getbbox()
            widths.append(0 if box is None else box[2] - box[0])
        if not widths:
            return 1.0
        full = max(widths)
        if full < 2:
            return 1.0
        first = next((i for i, v in enumerate(widths) if v > 0), None)
        shoulder = next((i for i, v in enumerate(widths) if v >= full * 0.98), None)
        if first is None or shoulder is None or shoulder <= first:
            return 1.0
        dome_rows = shoulder - first
        # Displayed cap height = source dome rows * (k * scale * factor); target is the displayed radius.
        # The PNG is semi-transparent with antialiased shoulders; 0.82 keeps the visible ink at a near-semicircle instead of over-tallening its fringe.
        factor = ((full / 2.0) / dome_rows) * 0.82
        return max(1.0, min(3.0, factor)) if factor > 1.15 else 1.0

    def _build_hold_body(self, body_path, note_body_style, body_w, target_h,
                         note_ref_w, scale, hold_rgba):
        """合成长条 body 图（带缓存，跨刷新复用），返回 (合成图, 源图宽度)。

        合成是每帧最重的 PIL 操作（resize/裁剪/平铺/着色），且结果只依赖
        有限的输入参数，故按 (路径, mtime, 样式, 尺寸, 颜色) 缓存；素材被
        覆盖（mtime 变）或换肤时自动失效，无需手动清理。
        """
        try:
            mtime = os.path.getmtime(body_path)
        except OSError:
            mtime = 0
        key = (body_path, mtime, note_body_style, int(body_w), int(target_h),
               tuple(hold_rgba[:3]))
        hit = self._hold_body_cache.get(key)
        if hit is not None:
            self._hold_body_cache.move_to_end(key)
            return hit
        img = self._open_img_or_none(body_path)
        if img is None:
            return None, 0
        iw, ih = img.size
        if iw <= 0 or ih <= 0:
            return None, 0
        full_ih = int(getattr(img, "_skin_full_height", ih))
        k = note_ref_w / iw                 # 公共缩放比
        tile_h = full_ih * k * scale        # 单张 body 等比后的高度（像素）
        if note_body_style == 0:
            # 拉伸样式：单张图直接拉伸填满（不保持宽高比）
            body_img = img.resize((max(1, int(body_w)), max(1, int(target_h))),
                                  Image.LANCZOS)
        elif tile_h >= target_h:
            # 单张足够：按样式取向一侧裁剪（避免处理超长图）——
            # 从顶取源图顶部，从底取源图底部
            # 横向缩放系数是 k*scale；纵向先按圆帽几何补偿，再裁切源行。
            # 否则小窗只裁到顶部且横纵系数不同；等比后又会保留 PNG 里被拉宽的椭圆帽。
            cap_factor = self._ln_cap_vertical_factor(img, note_body_style, k, scale)
            src_h = int(target_h / (k * scale * cap_factor)) if k > 0 and scale > 0 else 1
            src_h = max(1, min(src_h, ih))
            if note_body_style == 2:
                body_img = img.crop((0, ih - src_h, iw, ih))
            else:
                body_img = img.crop((0, 0, iw, src_h))
            body_img = body_img.resize((max(1, int(body_w)), max(1, int(target_h))),
                                       Image.LANCZOS)
        else:
            # 单张不够：等比缩放单张后平铺到所需高度
            tile = img.resize((max(1, int(body_w)), max(1, int(tile_h))),
                              Image.LANCZOS)
            body_img = Image.new("RGBA", (max(1, int(body_w)), max(1, int(target_h))),
                                 (0, 0, 0, 0))
            step = max(1, int(tile_h))
            if note_body_style == 2:
                # 从底：最后一片完整贴底端（头图中心），自底向上平铺，
                # 顶端不足一张的部分由画布自动截断，不留透明空隙
                for y in range(int(target_h) - step, -step, -step):
                    body_img.paste(tile, (0, y))
            else:
                # 从顶：自顶部向下平铺（超出部分自动截断）
                for y in range(0, int(target_h), step):
                    body_img.paste(tile, (0, y))
        # ColourHold 覆盖长条身体颜色（默认白色 = 不变，跳过乘算避免重建）
        if hold_rgba[:3] != (255, 255, 255):
            body_img = self._tint(body_img, hold_rgba[:3])
        self._hold_body_cache[key] = (body_img, iw)
        self._hold_body_cache.move_to_end(key)
        while len(self._hold_body_cache) > self.hold_body_cache_limit:
            self._hold_body_cache.popitem(last=False)
        return body_img, iw

    def _load_photo_fit_height(self, path, target_h, flip_v=False, flip_h=False):
        """按目标高度等比缩放（基于 1x 逻辑尺寸），返回 (photo, width)。"""
        img = self._open_img_or_none(path)
        if img is None:
            return None, 0
        w, h = img.size
        if h <= 0:
            return None, 0
        try:
            tw = max(1, int(w * target_h / h))
            return self._photo(img, tw, target_h, flip_v=flip_v, flip_h=flip_h), tw
        except Exception:
            return None, 0

    def _load_photo_fit_width(self, path, target_w, flip_v=False):
        """按目标宽度等比缩放（基于 1x 逻辑尺寸），返回 (photo, height)。"""
        img = self._open_img_or_none(path)
        if img is None:
            return None, 0
        w, h = img.size
        if w <= 0:
            return None, 0
        try:
            th = max(1, int(h * target_w / w))
            return self._photo(img, target_w, th, flip_v=flip_v), th
        except Exception:
            return None, 0

    def _load_photo_stretch_width(self, path, target_w, scale, flip_v=False):
        """接收器专用：只按轨道宽度拉伸（高度不变）。
        官方规则（KeyImage）：
        - 宽度强制拉伸到列宽 target_w（屏幕像素）
        - 高度保持图片原始高度，但图片 1 物理像素 = 1/1.6 场地单位
          （SD 理想宽度 = ColumnWidth × 1.6），因此显示高度 =
          图片 1x 逻辑高度 / 1.6 × scale。@2x 已在 _open_skin_image 中减半。
        返回 (photo, 显示高度屏幕像素)。
        """
        img = self._open_img_or_none(path)
        if img is None:
            return None, 0
        w, h = img.size
        try:
            target_h = max(1, int(h * scale / 1.6))
            return self._photo(img, target_w, target_h, flip_v=flip_v), target_h
        except Exception:
            return None, 0

    def _load_photo_natural(self, path, scale, flip_v=False):
        """按图片 1x 逻辑尺寸显示（仅乘画布 scale），不拉伸、不裁剪。

        mania-stage-bottom 按官方规则以 480px 舞台高为基准设计（skinned for a
        480px playfield height），1 逻辑像素 = 1 场地单位，无需 ÷1.6。
        返回 (photo, 宽, 高)。
        """
        img = self._open_img_or_none(path)
        if img is None:
            return None, 0, 0
        w, h = img.size
        try:
            return (self._photo(img, w * scale, h * scale, flip_v=flip_v),
                    max(1, int(w * scale)), max(1, int(h * scale)))
        except Exception:
            return None, 0, 0

    def _draw_stage_side(self, path, edge_x, top_y, full_h, align_right, tag=None):
        """绘制舞台左右边框：垂直拉伸到舞台全高，宽度保持图片逻辑宽度。

        官方规则（Skinning/osu!mania）：
        “This element is stretched to fit the stage height (allows for shorter
        images).”——高度直接拉伸到舞台高度，不做等比缩放（宽高比不保持）。
        图片基准为 x768（Max height 768px），宽度换算到 x480 预览坐标系需 ÷1.6；
        @2x 已在 _open_skin_image 中减半为 1x 逻辑尺寸。
        注意：左右舞台在 UpsideDown（倒置）时不随舞台翻转，图像保持正立。
        """
        img = self._open_img_or_none(path)
        if img is not None and img.size[1] > 0:
            iw = img.size[0]
            scale = full_h / 480.0
            disp_w = max(1, int(iw / 1.6 * scale))
            photo = self._photo(img, disp_w, full_h)
            x = edge_x - disp_w if align_right else edge_x
            self.canvas.create_image(x, top_y, image=photo, anchor="nw",
                                     tags=(f"pick:{tag}",) if tag else ())
            return
        # 兜底：缺失舞台时按“是否显示默认组件”决定——不显示则跳过；显示则用默认灰色占位
        if not self.show_default:
            return
        w = max(2, full_h * 0.018)  # 舞台左右占位适度收细
        x0 = edge_x - w if align_right else edge_x
        x1 = edge_x if align_right else edge_x + w
        self.canvas.create_rectangle(x0, top_y, x1, top_y + full_h,
                                     fill="#3a3a44", outline="")

    def _draw_stage_bottom(self, path, center_x, bottom_y, scale, upside=False, tag=None):
        """绘制舞台底部（mania-stage-bottom）。

        官方规则（Skinning/osu!mania）：
        - 不拉伸：大小完全由图片像素尺寸决定（仅乘画布 scale）；
          以 480px 舞台高为基准设计，1 逻辑像素 = 1 场地单位（无需 ÷1.6）
        - 锚点：Bottom —— 图片底部中心固定在演奏面板底部中心
        - 图层：覆盖整个舞台（包括按键和音符），但位于 HUD 之下
        - 倒置时：位置移到舞台顶部（由调用方用 Y(480) 换算），锚点改 N 从顶向下
          悬挂，图像内容不翻转
        """
        if path:
            photo, tw, th = self._load_photo_natural(path, scale)
            if photo:
                self.canvas.create_image(center_x, bottom_y, image=photo,
                                         anchor="n" if upside else "s",
                                         tags=(f"pick:{tag}",) if tag else ())
                return
        # 兜底：缺失舞台底时按“是否显示默认组件”决定——不显示则跳过；显示则用默认灰色占位
        if not self.show_default:
            return
        w = max(10, int(120 * scale))
        h = max(10, int(48 * scale))
        self.canvas.create_rectangle(center_x - w / 2, bottom_y - h,
                                     center_x + w / 2, bottom_y,
                                     fill="#3a3a44", outline="")

    def _digit_path(self, prefix, ch):
        """返回字符对应的数字/标点皮肤图片路径，找不到返回 None（带缓存）。"""
        name = _DIGIT_FILES.get(ch)
        mgr = self.files
        if not name or mgr is None:
            return None
        key = (prefix, ch)
        hit = self._digit_path_cache.get(key)
        if hit is not None:
            return hit
        path = mgr.path_for_stem(f"{prefix}-{name}")
        self._digit_path_cache[key] = path
        return path

    def _draw_number(self, text, prefix, cx, cy, anchor, digit_h, overlap=0, tag=None,
                     tint_rgb=None):
        """用皮肤数字图渲染一串字符，缺失时回退为文字。

        cy 为数字顶部；anchor 取 'left' / 'center' / 'right'（cx 对应左/中/右边界）。
        overlap 为数字之间的重叠量（像素）：>0 拉近、<0 分开，对应 [Fonts] 的
        ScoreOverlap/ComboOverlap（lazer 中 Spacing = -Overlap，即步长 = 字宽 - Overlap），
        已换算到预览画布（÷1.6 再乘画布 scale）。
        tag：为该串数字的画布项打 pick:<tag> 标签（点击联动选中用）。
        tint_rgb：可选 (r,g,b)，把数字贴图乘上该颜色（combo 数字用 ColourHold 着色）。
        """
        items = []
        for ch in text:
            override = self.asset_overrides.get(f"{prefix}-{_DIGIT_FILES.get(ch, ch)}")
            if override is not None and override.size[1] > 0:
                ratio = digit_h / float(override.size[1])
                im = override.resize((max(1, int(override.size[0] * ratio)), max(1, int(digit_h))), Image.LANCZOS)
                if tint_rgb is not None:
                    im = self._tint(im, tint_rgb)
                override = im
            else:
                override = None
            path = self._digit_path(prefix, ch) if override is None else None
            photo = None
            w = 0
            if override is not None:
                photo = self._photo(override, override.size[0], override.size[1])
                w = override.size[0]
            if path:
                if tint_rgb is not None:
                    try:
                        st = os.stat(path)
                        fver = (st.st_mtime, st.st_size)
                    except OSError:
                        fver = None
                    tkey = ("tint", path, fver, int(digit_h), tuple(tint_rgb))
                    if tkey in self._photo_cache:
                        photo = self._photo_cache[tkey]
                        w = photo.width()
                    else:
                        img = self._open_img_or_none(path)
                        if img is not None and img.size[1] > 0:
                            ratio = digit_h / float(img.size[1])
                            im = img.resize(
                                (max(1, int(img.size[0] * ratio)),
                                 max(1, int(digit_h))), Image.LANCZOS)
                            im = self._tint(im, tint_rgb)
                            photo = ImageTk.PhotoImage(im)
                            w = im.size[0]
                            self._photo_cache[tkey] = photo
                if photo is None:
                    photo, w = self._load_photo_fit_height(path, digit_h)
            if photo is None:
                w = max(int(digit_h * 0.6), 1)
            items.append((ch, photo, w))
        n = len(items)
        total_w = sum(it[2] for it in items) - overlap * (n - 1)
        if anchor == "center":
            x = cx - total_w / 2
        elif anchor == "right":
            x = cx - total_w
        else:
            x = cx
        for ch, photo, w in items:
            if photo is not None:
                self.canvas.create_image(x, cy, image=photo, anchor="nw",
                                         tags=(f"pick:{tag}",) if tag else ())
            else:
                self.canvas.create_text(x + w / 2, cy + digit_h / 2, text=ch,
                                        fill="#ffffff",
                                        font=("Microsoft YaHei UI",
                                              max(int(digit_h * 0.8), 8), "bold"))
            x += w - overlap
        return total_w

    def _draw_scorebar(self, right_x, bottom_y, scale):
        """绘制 osu!mania 血条（引擎硬编码规则）。

        变换规则（bg 与 colour 作为整体）：
        - scorebar-colour 相对 scorebar-bg 左上角带初始锚点偏移：
            scorebar-marker.png 存在      -> (12, 12)（最高优先级）
            否则（含仅有 ki/kidanger 等） -> (5, 16)（默认行为）
        - 逆时针旋转 90°，再缩放至原始大小的 0.7 倍
        - 变换原点 = bg 左上角（旋转后位于血条左下角），
          锚定在最右轨道右侧、贴场地底边
        - 血量从底部向上填充（底部 = 满血）；预览固定以满血显示，
          避免 crop 切断 colour 右侧内容（旋转后为上方）

        注意：@2x 图片已在 _open_skin_image 中减半为 1x 逻辑尺寸，
        因此锚点偏移沿用 1x 数值（等价于官方在 @2x 上偏移量翻倍）。

        另外，血条是 HUD（屏幕）级元素，官方在 x768 基准坐标系中变换，
        预览画布是 x480 坐标系，因此最终尺寸还需 ÷1.6
        （STABLE_MAGIC_SCALE_FACTOR，与连击/判定评分一致）。
        """
        hp = 1.0          # 满血显示，完整呈现 colour 图片
        shrink = 0.7
        pos_scale = 1.6   # x768 / x480 换算因子

        # 1) 锚点偏移：marker 最高优先级；否则一律 (5, 16)
        off_x, off_y = (12, 12) if self._img_path("scorebar-marker") else (5, 16)

        # 2) 打开横向原图（已按 @2x 规则减半为 1x 逻辑尺寸）
        bg_img = self._open_skin_image(self._img_path("scorebar-bg"))
        colour_img = self._open_skin_image(self._img_path("scorebar-colour"))

        if bg_img is None and colour_img is None:
            if not HAS_PIL:
                return
            # 兜底：示意竖条（按 0.7 缩放、x768→x480 换算后的粗略尺寸）
            w = max(6, int(12 * scale * shrink / pos_scale))
            h = max(1, int(480 * scale * shrink / pos_scale))
            self.canvas.create_rectangle(right_x, bottom_y - h,
                                         right_x + w, bottom_y,
                                         fill="#20202a", outline="#4a4a55")
            return

        # 3) 组合图层：bg 左上角为原点 (0,0)，colour 带锚点偏移叠加；
        #    满血时保留整张 colour（lazer 中 LegacyFill 为 Masking=true，
        #    血量变化时裁切右端，但预览固定满血，故不裁切）
        if bg_img is not None:
            bg_w, bg_h = bg_img.size
        else:
            bg_w, bg_h = 757, 72          # 社区常见 1x 尺寸，仅作兜底参考

        cw, ch = bg_w, bg_h
        if colour_img is not None:
            col_w, col_h = colour_img.size
            cw = max(cw, off_x + col_w)
            ch = max(ch, off_y + col_h)
        combo = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        if bg_img is not None:
            combo.paste(bg_img, (0, 0), bg_img)
        if colour_img is not None:
            keep_w = max(1, int(col_w * hp))
            part = colour_img.crop((0, 0, keep_w, col_h))
            combo.paste(part, (off_x, off_y), part)
        else:
            # 无 colour 图片：以半透明绿色示意血量
            fill_w = max(1, int((cw - off_x) * hp))
            fill_h = max(1, ch - off_y)
            green = Image.new("RGBA", (fill_w, fill_h), (76, 175, 80, 190))
            combo.paste(green, (off_x, off_y), green)

        # 4) 整体变换：逆时针旋转 90° + 缩放 0.7 + x768→x480 换算（再乘画布 scale）
        img = combo.transpose(Image.Transpose.ROTATE_90)
        out_w = max(1, int(img.size[0] * shrink / pos_scale * scale))
        out_h = max(1, int(img.size[1] * shrink / pos_scale * scale))
        photo = self._photo(img, out_w, out_h)

        # 5) 定位：变换原点（bg 左上角，旋转后位于血条左下角）
        #    锚定在最右轨道右侧、贴场地底边，血条向右上方延伸
        self.canvas.create_image(right_x, bottom_y, image=photo, anchor="sw",
                                 tags=("pick:scorebar-colour",))

        # 6) 血量标记（scorebar-marker）：同样旋转缩放后放在填充末端
        marker_path = self._img_path("scorebar-marker")
        if marker_path:
            marker_img = self._open_skin_image(marker_path)
            if marker_img is not None:
                m = marker_img.transpose(Image.Transpose.ROTATE_90)
                mw = max(1, int(m.size[0] * shrink / pos_scale * scale))
                mh = max(1, int(m.size[1] * shrink / pos_scale * scale))
                mphoto = self._photo(m, mw, mh)
                fill_h = max(1, int(out_h * hp))
                self.canvas.create_image(right_x + out_w / 2, bottom_y - fill_h,
                                         image=mphoto, anchor="center",
                                         tags=("pick:scorebar-marker",))

    # 暂停界面按钮（官方 SDK 基准：x768 满高 768，与 pause-overlay 背景同一参考系；
    # 按钮纵坐标 224 / 400 / 576 为 SD 高度，预览换算 ÷1.6）
    PAUSE_BUTTONS = (
        ("pause-continue", "继续", 224),
        ("pause-retry", "重试", 400),
        ("pause-back", "返回", 576),
    )
    MAGIC_SCALE = 1.6   # x768(SD) → x480 预览换算


    def _draw_draft_hit(self, img):
        layer = self._layer_hit
        scale = layer["scale"]
        hb_h = max(1, int(round(img.size[1] / 1.6 * scale)))
        hb_w = max(1, int(round(img.size[0] * hb_h / float(img.size[1]))))
        photo = self._photo(img, hb_w, hb_h)
        self.canvas.create_image(layer["cx"], layer["cy"], image=photo, anchor="center", tags=("pick:draft-hit",))

    def redraw_draft_layers(self, changed, assets):
        """Redraw only changed Combo/Hit draft items, without rebuilding the whole scene."""
        combo_changed = any(k.startswith("combo-") for k in changed)
        hit_changed = "hitburst" in changed and assets.get("hitburst") is not None
        if combo_changed and not self._layer_combo:
            return False
        if hit_changed and not self._layer_hit:
            return False
        self.asset_overrides = assets
        if combo_changed:
            layer = self._layer_combo
            probe = assets.get(f"{layer['prefix']}-1")
            h = (probe.size[1] / 1.6 if probe is not None else 44 / 1.6) * layer["scale"]
            # Scale changes the glyph height, so recompute both height and top anchor.
            self.canvas.delete("pick:combo-0")
            self._draw_number(self.combo_text, layer["prefix"], layer["cx"], layer["center_y"] - h / 2, "center",
                              h, layer["overlap"], tag="combo-0", tint_rgb=layer["tint"])
        if hit_changed:
            self.canvas.delete("pick:draft-hit")
            self._draw_draft_hit(assets["hitburst"])
        return bool(combo_changed or hit_changed)

    def draw_values(self, vals):
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if cw < 60 or ch < 60:
            return

        keys = int(_num(vals.get("Keys"), 4))
        keys = max(1, min(18, keys))
        layout = _cc.pattern(keys, _cc.mode_from_values(vals))

        # 画面比例（16:9 / 16:10），据此在画布内拟合一块“屏幕”
        aspect = self.aspect if (self.aspect and self.aspect > 0) else (16.0 / 9.0)
        margin = 20
        avail_w = cw - 2 * margin
        avail_h = ch - 2 * margin
        if avail_w / avail_h > aspect:
            screen_h = avail_h
            screen_w = avail_h * aspect
        else:
            screen_w = avail_w
            screen_h = avail_w / aspect
        sx = (cw - screen_w) / 2
        sy = (ch - screen_h) / 2

        # 游戏区域（屏幕）：高度固定 480 单位，宽度随画面比例变化；
        # 面板以 ColumnStart 从左侧绝对定位（因此 mania 面板整体偏左）
        scale = screen_h / 480.0

        def X(x):
            return sx + x * scale

        # 倒置（UpsideDown）：整个舞台垂直翻转，判定线/按键移向上方；
        # 键/音符图按 KeyFlipWhenUpsideDown / NoteFlipWhenUpsideDown 垂直翻转
        upside = vals.get("UpsideDown") in ("1", "true", "yes", True)
        def _flip(global_key, col, suffix=""):
            return _column_flip(vals, upside, global_key, col, suffix)
        # KeysUnderNotes：0=按键盖在音符上（默认），1=音符盖在按键上
        keys_under = vals.get("KeysUnderNotes") in ("1", "true", "yes", True)
        # SplitStages：把键位分成左右两个舞台，间距 StageSeparation
        split = vals.get("SplitStages") in ("1", "true", "yes", True) and keys > 1
        stage_sep = _num(vals.get("StageSeparation"), 40)
        # NoteBodyStyle：长条身体样式（v2.5+）0=拉伸，1=从顶级联，2=从底级联
        note_body_style = int(_choice(vals.get("NoteBodyStyle"), 1))
        # WidthForNoteHeightScale：列宽不同时音符高度的公共基准宽；
        # 未设置则取最窄列（官网默认行为）
        note_ref_w = _num(vals.get("WidthForNoteHeightScale"), 0)
        # ComboBurstStyle：连击图位置 0=左，1=右，2=两侧
        cb_style = int(_choice(vals.get("ComboBurstStyle"), 1))

        def Y(y):
            if upside:
                return sy + (480 - y) * scale
            return sy + y * scale

        col_start = _num(vals.get("ColumnStart"), 136)
        widths = _num_list(vals.get("ColumnWidth"), 30, keys)
        spacings = _num_list(vals.get("ColumnSpacing"), 0, keys)
        line_widths = _num_list(vals.get("ColumnLineWidth"), 2, keys + 1)
        hit_y = _num(vals.get("HitPosition"), 402)
        light_y = _num(vals.get("LightPosition"), 413)

        # 计算列矩形
        x = col_start
        cols = []  # (x0, x1)
        for i in range(keys):
            cols.append((x, x + widths[i]))
            x += widths[i] + spacings[i]
        # 分离舞台：右半列整体右移，两舞台间隔 StageSeparation
        half = keys // 2
        if split:
            x = cols[half - 1][1] + stage_sep
            for i in range(half, keys):
                cols[i] = (x, x + widths[i])
                x += widths[i] + spacings[i]
        pos_widths = [w for w in widths if w > 0]
        note_ref_w = note_ref_w or (min(pos_widths) if pos_widths else 30.0)

        # 超宽整体缩放（仿 osu stable）：ColumnStart 保持 ini 数值不变，
        # 当面板右缘超出屏幕时，把 playfield 从 ColumnStart 起整体横向缩放，
        # 让右缘贴到屏幕右缘；垂直方向（判定线/音符高度）不变。
        logical_w = screen_w / scale if scale > 0 else 480.0
        right_edge = cols[-1][1]
        if right_edge > logical_w + 0.5 and col_start < logical_w and right_edge > col_start:
            fit_k = (logical_w - col_start) / (right_edge - col_start)
            cols = [(col_start + (a - col_start) * fit_k,
                     col_start + (b - col_start) * fit_k) for a, b in cols]
            widths = [w * fit_k for w in widths]

        stage_left = cols[0][0]
        stage_right = cols[-1][1]
        stage_w = stage_right - stage_left

        col_line = self._parse_rgba(vals.get("ColourColumnLine"), (255, 255, 255, 255))
        col_line_color = rgb_to_hex(col_line[:3]) if col_line[3] > 0 else None
        judge_line = self._parse_rgba(vals.get("ColourJudgementLine"), (255, 255, 255, 255))
        judge_line_color = rgb_to_hex(judge_line[:3])

        # 屏幕背景（游戏区域）：开启“背景”开关时优先使用皮肤的
        # menu-background / menu-bg（等比覆盖铺满整个屏幕、居中裁掉溢出部分，
        # 与官方行为一致），关闭或缺失时回退纯黑
        bg_photo = None
        if self.show_bg:
            bg_path = self._img_path("menu-background") or self._img_path("menu-bg")
            if HAS_PIL and bg_path:
                img = self._open_skin_image(bg_path)
                if img is not None:
                    iw, ih = img.size
                    if iw > 0 and ih > 0:
                        cover = max(screen_w / iw, screen_h / ih)
                        nw, nh = max(1, int(iw * cover)), max(1, int(ih * cover))
                        left, top = (nw - screen_w) // 2, (nh - screen_h) // 2
                        img = img.resize((nw, nh), Image.LANCZOS)
                        img = img.crop((left, top, left + screen_w, top + screen_h))
                        bg_photo = self._photo(img, screen_w, screen_h)
        if bg_photo:
            self.canvas.create_image(sx, sy, image=bg_photo, anchor="nw",
                                     tags=("pick:menu-background",))
        else:
            self.canvas.create_rectangle(sx, sy, sx + screen_w, sy + screen_h,
                                         fill="#000000", outline="")

        # 失败界面：独立新开一块屏幕（不绘制游玩画面与血条）
        if self.page == "失败界面" and hasattr(self, "_draw_fail"):
            self._draw_fail(sx, sy, screen_w, screen_h, scale)
            return

        # 列底
        for i, (x0, x1) in enumerate(cols):
            rgba = self._parse_rgba(vals.get(f"Colour{i + 1}"), (0, 0, 0, 255))
            fill = rgb_to_hex(rgba[:3]) if rgba[3] > 0 else "#1c1c22"
            self.canvas.create_rectangle(X(x0), Y(0), X(x1), Y(480),
                                         fill=fill, outline="")

        # 列分隔线（宽度 + 颜色）：xK 共 x+1 条（左边界 + 各列间 + 右边界）
        line_xs = [cols[0][0]] + [c[1] for c in cols]
        for j, bx in enumerate(line_xs):
            lw = max(0.0, line_widths[j]) * scale
            if not col_line_color or lw <= 0:
                continue
            self.canvas.create_line(X(bx), Y(0), X(bx), Y(480),
                                    fill=col_line_color, width=max(1, int(lw)))

        # 小节线（barline）：每个小节开始时刻显示，横跨整个舞台。
        # 预览中展示在舞台中部（y=240，480 坐标系），避免被判定线处的
        # 接收器/头图遮挡；颜色 ColourBarline、厚度 BarlineHeight。
        # 皮肤将 Alpha 设为 0（如 ColourBarline: 0,0,0,0）时游戏内不显示，
        # 预览用灰色虚线标注其位置，便于编辑时看到小节线所在高度。
        barline_rgba = self._parse_rgba(vals.get("ColourBarline"), (255, 255, 255, 255))
        barline_h = max(0.0, _num(vals.get("BarlineHeight"), 1.2)) * scale
        if barline_rgba[3] <= 0:
            self.canvas.create_line(X(stage_left), Y(240), X(stage_right), Y(240),
                                    fill="#888888", width=1, dash=(4, 4))
        elif barline_h > 0:
            self.canvas.create_line(X(stage_left), Y(240), X(stage_right), Y(240),
                                    fill=rgb_to_hex(barline_rgba[:3]),
                                    width=max(1, int(barline_h)))

        # 舞台灯光（按键按下时的列光束，位于音符之下，高度为 LightPosition）
        # 只在“按压状态”的列展示（右半轨道 i >= keys//2，与按压接收器一致）
        # 颜色按每列 ColourLight 着色（官方 Multiplicative 混合，默认 55,255,255）
        light_path = self._resolve_path(vals.get("StageLight"), "mania-stage-light")
        if light_path:
            for i, (x0, x1) in enumerate(cols):
                img = self._open_img_or_none(light_path)
                photo = None
                if "mania-stage-light" in self.asset_overrides:
                    img = self.asset_overrides["mania-stage-light"]
                if img is not None:
                    col_light = self._parse_rgba(vals.get(f"ColourLight{i + 1}"),
                                                 (55, 255, 255, 255))
                    if col_light[3] > 0:
                        tinted = self._tint(img, col_light[:3])
                        if col_light[3] < 255:
                            alpha = tinted.getchannel("A").point(
                                lambda v, a=col_light[3]: max(0, min(255, int(round(v * a / 255.0)))))
                            tinted.putalpha(alpha)
                        draw_w = (x1 - x0) * scale
                        draw_h = max(1.0, draw_w * img.height / max(1, img.width))
                        photo = self._photo(tinted, draw_w, draw_h)
                if photo:
                    self.canvas.create_image(X((x0 + x1) / 2), Y(light_y),
                                             image=photo, anchor="n" if upside else "s",
                                             tags=("pick:mania-stage-light",))

        # 按键/接收器：从舞台底部贴底开始，上端无界限（图片多高就画多高）；
        # 宽度拉伸到轨道宽度、高度保持图片原逻辑高度不变。
        # 右半轨道（第 keys//2 列起）显示按压后的状态图 KeyImage{x}D
        # （官方：D 后缀为 pressed state，Origin Bottom，拉伸到列宽）。
        # 图层顺序由 KeysUnderNotes 决定（默认按键在音符之上）。
        def _draw_keys():
            for i, (x0, x1) in enumerate(cols):
                pressed = i >= keys // 2
                cmd = f"KeyImage{i}D" if pressed else f"KeyImage{i}"
                fallback = f"mania-key{layout[i]}D" if pressed else f"mania-key{layout[i]}"
                path = self._resolve_path(vals.get(cmd), fallback)
                photo, key_h = self._load_photo_stretch_width(
                    path, (x1 - x0) * scale, scale, flip_v=_flip("KeyFlipWhenUpsideDown", i))
                if photo:
                    # 倒置时舞台上下翻转：图像改以顶部锚定（从 Y(480) 对应的
                    # 屏幕顶部向下延伸），配合 flip_v 使按键图形朝向正确
                    self.canvas.create_image(X((x0 + x1) / 2), Y(480),
                                             image=photo, anchor="n" if upside else "s",
                                             tags=(f"pick:mania-key{layout[i]}{'D' if pressed else ''}",))
                elif self.show_default:
                    # 缺失按键：关闭“显示默认组件”则不绘制；开启则用默认灰色按键占位
                    self.canvas.create_rectangle(X(x0), Y(hit_y), X(x1), Y(480),
                                                 fill="#3a3a44", outline="#ffffff")

        if keys_under:
            _draw_keys()

        # 音符灯光（lightingN/lightingL）：官方位于音符图层之下（HitObjectArea 的
        # Underlay 下层，见 lazer ColumnHitObjectArea.cs），在判定线与轨道中心
        # 交点处显示。官网：单点/尾音符用 LightingN，长条用 LightingL，
        # Additive 混合；宽度由 LightingNWidth/LightingLWidth 覆盖，缺省用列宽
        lighting_n = self._resolve_path(vals.get("LightingN"), "lightingN")
        lighting_l = self._resolve_path(vals.get("LightingL"), "lightingL")
        n_widths = _num_list(vals.get("LightingNWidth"), 0, keys)
        l_widths = _num_list(vals.get("LightingLWidth"), 0, keys)
        for i, (x0, x1) in enumerate(cols):
            if i == keys - 1:
                path = lighting_l
                w_override = l_widths[i]
            else:
                path = lighting_n
                w_override = n_widths[i]
            if not path:
                continue
            img = self._open_img_or_none(path)
            if img is None or img.size[0] <= 0:
                continue
            iw, ih = img.size
            wpx = w_override * scale if w_override > 0 else (x1 - x0) * scale
            hpx = max(1, int(ih * wpx / iw))
            photo = self._photo(img, max(1, int(wpx)), hpx)
            self.canvas.create_image(X((x0 + x1) / 2), Y(hit_y),
                                     image=photo, anchor="center",
                                     tags=("pick:lightingN" if i != keys - 1 else "pick:lightingL",))

        # 音符（判定线上方，模拟下落）。
        # 官网规则：音符高度以最窄列（或 WidthForNoteHeightScale）为公共基准，
        # 各列图片等基准缩放后横向压缩到本列宽度（列宽不同时高度一致）。
        # 最右列（keys-1）留作单独展示长条，不画普通音符
        note_h = 44.0
        for i, (x0, x1) in enumerate(cols):
            path = self._resolve_path(vals.get(f"NoteImage{i}"), f"mania-note{layout[i]}")
            color = NOTE_COLORS[i % len(NOTE_COLORS)]
            img = self._open_img_or_none(path)
            photo = None
            if img is not None and img.size[0] > 0:
                iw, ih = img.size
                nh = max(1, int(ih * note_ref_w / iw * scale))
                photo = self._photo(img, max(1, int((x1 - x0) * scale)), nh,
                                    flip_v=_flip("NoteFlipWhenUpsideDown", i))
            # 下面一行：每列一颗米 note
            ny = hit_y - 70
            if photo:
                self.canvas.create_image(X((x0 + x1) / 2), Y(ny),
                                         image=photo, anchor="n" if upside else "s",
                                         tags=(f"pick:mania-note{layout[i]}",))
            elif self.show_default:
                if upside:
                    self.canvas.create_rectangle(X(x0), Y(ny),
                                                 X(x1), Y(ny) + note_h * scale,
                                                 fill=color, outline="")
                else:
                    self.canvas.create_rectangle(X(x0), Y(ny) - note_h * scale,
                                                 X(x1), Y(ny), fill=color, outline="")

        # 长条（LN）：上面一行，所有列各一根（头 + 身体 + 尾帽）
        # 官方摆放：头图 Origin Bottom 贴判定线；身体从头图中心向上延伸；
        # 尾帽 cup 在身体顶端，中心与 body 顶边重合。
        ln_len = 240.0
        ln_base = hit_y - 150.0            # LN 行：头图底边高度
        for ln in range(keys):
            lx0, lx1 = cols[ln]
            ln_color = NOTE_COLORS[ln % len(NOTE_COLORS)]
            ln_w = max(1.0, (lx1 - lx0) * scale)
            col_style = int(_choice(vals.get("NoteBodyStyle%d" % ln), note_body_style))
            flip_head = _flip("NoteFlipWhenUpsideDown", ln, "H")
            flip_body = _flip("NoteFlipWhenUpsideDown", ln, "L")
            flip_tail = _flip("NoteFlipWhenUpsideDown", ln, "T")

            head_path = self._resolve_path(vals.get(f"NoteImage{ln}H"),
                                           f"mania-note{layout[ln]}H")
            head_photo = None
            head_h = 0
            if head_path:
                img = self._open_img_or_none(head_path)
                if img is not None and img.size[0] > 0:
                    iw, ih = img.size
                    head_h = max(1, int(ih * note_ref_w / iw * scale))
                    head_photo = self._photo(img, ln_w, head_h, flip_v=flip_head)
            head_cx_y = ln_base - (head_h / scale) / 2
            ln_top = head_cx_y - ln_len

            body_photo = None
            body_src_w = 0
            body_path = self._resolve_path(vals.get(f"NoteImage{ln}L"),
                                           f"mania-note{layout[ln]}L")
            if body_path:
                hold_rgba = (255, 255, 255, 255)
                body_img, body_src_w = self._build_hold_body(
                    body_path, col_style, ln_w, ln_len * scale,
                    note_ref_w, scale, hold_rgba)
                if body_img is not None:
                    body_photo = self._photo(body_img, ln_w, ln_len * scale,
                                             flip_v=flip_body)

            tail_photo = None
            tail_path = self._resolve_path(vals.get(f"NoteImage{ln}T"),
                                           f"mania-note{layout[ln]}T")
            if tail_path:
                img = self._open_img_or_none(tail_path)
                if img is not None:
                    iw, ih = img.size
                    if iw > 0 and ih > 0:
                        k = note_ref_w / body_src_w if body_src_w else note_ref_w / iw
                        tw = max(1, int(iw * k * scale))
                        th = max(1, int(ih * k * scale))
                        tail_photo = self._photo(img, tw, th, flip_v=flip_tail)
            if tail_photo is None and head_path:
                img = self._open_img_or_none(head_path)
                if img is not None:
                    img = img.transpose(Image.FLIP_TOP_BOTTOM)
                    tail_photo = self._photo(img, ln_w, head_h, flip_v=flip_tail)

            if body_photo or head_photo or tail_photo:
                if body_photo:
                    self.canvas.create_image(X((lx0 + lx1) / 2), Y(head_cx_y if upside else ln_top),
                                             image=body_photo, anchor="n",
                                             tags=(f"pick:mania-note{layout[ln]}L",))
                if head_photo:
                    self.canvas.create_image(X((lx0 + lx1) / 2), Y(ln_base),
                                             image=head_photo, anchor="n" if upside else "s",
                                             tags=(f"pick:mania-note{layout[ln]}H",))
                if tail_photo:
                    self.canvas.create_image(X((lx0 + lx1) / 2), Y(ln_top),
                                             image=tail_photo, anchor="center",
                                             tags=(f"pick:mania-note{layout[ln]}T",))
            elif self.show_default:
                self.canvas.create_rectangle(X(lx0), Y(ln_top), X(lx1), Y(ln_base),
                                             fill=ln_color, outline="")
                self.canvas.create_rectangle(X(lx0), Y(ln_base) - 8 * scale,
                                             X(lx1), Y(ln_base), fill="#ffffff", outline="")

        if not keys_under:
            _draw_keys()

        # 判定线（官方位于按键之上、StageForeground 之下，覆盖音符/长条）
        # 按舞台宽等比缩放（保持宽高比，避免原图被压扁到不可见）；
        # 分离模式每个舞台各画一条
        hint_path = self._resolve_path(vals.get("StageHint"), "mania-stage-hint")
        if split:
            stage_ranges = [(cols[0][0], cols[half - 1][1]),
                            (cols[half][0], cols[-1][1])]
        else:
            stage_ranges = [(stage_left, stage_right)]
        # 判定线贴图按原尺寸**水平平铺**（不随舞台宽度拉伸），
        # 这样 1K 和 18K 的判定线粗细一致（官方 mania-stage-hint 是 RepeatX 平铺）
        hint_photo = None
        hint_tw = 0
        hint_th = 0
        base_img = None
        if hint_path:
            h_img = self._open_img_or_none(hint_path)
            if h_img is not None and h_img.size[0] > 0 and h_img.size[1] > 0:
                base_img = h_img
                hint_tw = max(1, int(h_img.size[0] * scale))
                hint_th = max(1, int(h_img.size[1] * scale))
                hint_photo = self._photo(h_img, hint_tw, hint_th)
        for sl, sr in stage_ranges:
            x = X(sl)
            x_end = X(sr)
            if hint_photo is not None:
                if base_img is not None and base_img.size[0] <= 2:
                    # 1px 宽的判定线：直接水平拉伸到舞台宽（高度不变），
                    # 避免平铺 1 像素块产生上百个 canvas item
                    sw_px = max(1, int(x_end - x))
                    ph = self._photo(base_img, sw_px, hint_th)
                    if ph is not None:
                        self.canvas.create_image(x, Y(hit_y), image=ph, anchor="w",
                                                 tags=("pick:mania-stage-hint",))
                    continue
                while x < x_end - 0.5:
                    remain = x_end - x
                    if remain < hint_tw - 0.5:
                        # 最后一块按剩余宽度裁剪，避免贴图突出到舞台右缘之外
                        crop_w = max(1, int(round(base_img.size[0] * remain / hint_tw)))
                        im2 = base_img.crop((0, 0, crop_w, base_img.size[1]))
                        tail = self._photo(im2, max(1, int(remain)), hint_th)
                        if tail is not None:
                            self.canvas.create_image(x, Y(hit_y), image=tail,
                                                     anchor="w",
                                                     tags=("pick:mania-stage-hint",))
                        break
                    self.canvas.create_image(x, Y(hit_y), image=hint_photo,
                                             anchor="w",
                                             tags=("pick:mania-stage-hint",))
                    x += hint_tw
            else:
                self.canvas.create_line(X(sl), Y(hit_y), X(sr), Y(hit_y),
                                        fill=judge_line_color, width=2)
            # 额外的判定提示线（JudgementLine 命令）
            if vals.get("JudgementLine") in ("1", "true", "yes", True):
                self.canvas.create_line(X(sl), Y(hit_y), X(sr), Y(hit_y),
                                        fill=judge_line_color, width=1)

        # 警告箭头（WarningArrow）：开始前显示在场地中央，倒置时水平翻转
        warning_path = self._resolve_path(vals.get("WarningArrow"), "mania-warningarrow")
        if self.show_warning and warning_path:
            img = self._open_img_or_none(warning_path)
            if img is not None and img.size[0] > 0:
                iw, ih = img.size
                wpx = max(1, int(stage_w * 0.4 * scale))
                hpx = max(1, int(ih * wpx / iw))
                photo = self._photo(img, wpx, hpx, flip_h=upside)
                self.canvas.create_image(X((stage_left + stage_right) / 2), Y(480 * 0.35),
                                         image=photo, anchor="center",
                                         tags=("pick:mania-warningarrow",))

        # 舞台左右边框（官方 StageForeground 层：覆盖按键/音符，位于 HUD 之下；
        # 倒置时图像不翻转）。分离模式每舞台各画一对（左缘 stage-left、右缘 stage-right）
        left_path = self._resolve_path(vals.get("StageLeft"), "mania-stage-left")
        right_path = self._resolve_path(vals.get("StageRight"), "mania-stage-right")
        side_edges = []
        if split:
            side_edges = [(cols[0][0], True), (cols[half - 1][1], False),
                          (cols[half][0], True), (cols[-1][1], False)]
        else:
            side_edges = [(cols[0][0], True), (cols[-1][1], False)]
        for edge_x, align_right in side_edges:
            if align_right:
                self._draw_stage_side(left_path, X(edge_x), sy, 480 * scale,
                                      align_right=True, tag="mania-stage-left")
            else:
                self._draw_stage_side(right_path, X(edge_x), sy, 480 * scale,
                                      align_right=False, tag="mania-stage-right")

        # 舞台底部（装饰层：绘制在左右舞台之前/之后，位于 HUD 之下——
        # 游戏中属于 StageForeground 层，分数/acc 等 HUD 元素绘制在其上；
        # 倒置时显示在舞台顶部，但图像内容不垂直翻转。
        # 分离模式每个舞台各一张；绘制在左右舞台之上以覆盖其边缘）
        bottom_path = self._resolve_path(vals.get("StageBottom"), "mania-stage-bottom")
        if split:
            for sl, sr in [(cols[0][0], cols[half - 1][1]),
                           (cols[half][0], cols[-1][1])]:
                self._draw_stage_bottom(bottom_path, X((sl + sr) / 2), Y(480), scale,
                                        upside=upside, tag="mania-stage-bottom")
        else:
            self._draw_stage_bottom(bottom_path, X((stage_left + stage_right) / 2),
                                    Y(480), scale, upside=upside,
                                    tag="mania-stage-bottom")

        # 连击图（官方位于 StageForeground 之上、灯光之下，HUD 级；
        # 位置由 ComboBurstStyle 决定：0=左，1=右，2=两侧；右侧时水平翻转）
        # 预览 x480 中高度 = 图片 1x 逻辑高度 / 1.6（缺失回退 56/1.6）
        if self.show_comboburst:
            if cb_style == 0:
                cb_sides = [(X(stage_left) - 6 * scale, "se", False)]
            elif cb_style == 2:
                cb_sides = [(X(stage_left) - 6 * scale, "se", False),
                            (X(stage_right) + 6 * scale, "sw", True)]
            else:
                cb_sides = [(X(stage_right) + 6 * scale, "sw", True)]
            comboburst = self._img_path("comboburst-mania")
            for edge_x, anchor, flip_h in cb_sides:
                photo = None
                if comboburst:
                    cb_img = self._open_skin_image(comboburst)
                    cb_h = (cb_img.size[1] / 1.6 if cb_img else 56 / 1.6) * scale
                    # 倒置时连击图随舞台垂直翻转：锚点 s→n，图像 flip_v
                    photo, _ = self._load_photo_fit_height(comboburst, cb_h, flip_h=flip_h,
                                                           flip_v=upside)
                disp_anchor = anchor if not upside else anchor.replace("s", "n")
                if photo:
                    self.canvas.create_image(edge_x, Y(hit_y), image=photo,
                                             anchor=disp_anchor,
                                             tags=("pick:comboburst-mania",))
                # 连击图为可选装饰：缺失时完全不绘制占位（“显示默认组件”开关对连击图不生效）

        # ColumnRight 边界标记：仅当设置值超出当前舞台右缘时显示虚线
        col_right = _num(vals.get("ColumnRight"), 19)
        if col_right > stage_right + 1:
            self.canvas.create_line(X(col_right), Y(0), X(col_right), Y(480),
                                    fill="#ffffff", width=1, dash=(2, 3))

        # ---- HUD：分数 / 准确度 / 连击计数 / 判定评分 / 血条 ----
        stage_cx = X((stage_left + stage_right) / 2)
        score_prefix = self.ini.get("Fonts", "ScorePrefix") or "score"
        combo_prefix = self.ini.get("Fonts", "ComboPrefix") or "score"

        # 分数 / 准确度（屏幕右上角）
        # HUD 数字与连击/判定一致：官方在 x768 基准中按图片 1x 逻辑尺寸显示，
        # 预览 x480 坐标系中高度 = 图片 1x 逻辑高度 / 1.6（缺失时回退 26/1.6）；
        # acc 与分数共用 ScorePrefix 字体，但 acc 高度 = 分数的 0.6 倍
        # （lazer：LegacyAccuracyCounter Scale = 0.6*0.96，LegacyScoreCounter = 0.96）。
        # 数字间距由 [Fonts] ScoreOverlap 决定（x768 基准值，换算到 x480 需 ÷1.6）。
        # 官方位置（lazer LegacyHUDOverlay，x768 基准）：
        #   分数：Anchor TopRight，Position(-14, 10)；acc：Position(-14, 45)。
        # 换算到 x480 预览坐标系（÷1.6）后乘画布 scale。
        score_img = self._open_skin_image(self._digit_path(score_prefix, "1"))
        score_h = (score_img.size[1] / 1.6 if score_img else 26 / 1.6) * scale
        score_overlap = _num(self.ini.get("Fonts", "ScoreOverlap"), 0) / 1.6 * scale
        hud_right = 14 / 1.6 * scale        # 距画布右缘（x768 的 14）
        self._draw_number(self.score_text, score_prefix,
                          sx + screen_w - hud_right, sy + 10 / 1.6 * scale,
                          "right", score_h, score_overlap, tag="score-0")

        # score-percent（按 osu!lazer 的实际渲染，而不是“按屏幕动态居中”）：
        #   lazer 的 LegacySpriteText 把准确率文本里的 '%' 映射到 score-percent 贴图
        #   （LegacyGlyphStore: '%' -> "percent"）；它只是紧跟在数字后的一个字形：
        #   - 大小 = 贴图 1x 逻辑尺寸 × 准确率计数器缩放（LegacyAccuracyCounter.Scale
        #     = 0.6 × 0.96）；@2x 已在 _open_skin_image 里折半；
        #   - 整个“数字 + %”以 TopRight 锚点右对齐，右边距 17（x768 基准，÷1.6 换到
        #     x480 预览）；数字紧贴 % 左侧，间距 = -ScoreOverlap；
        #   - 所以宽透明长条（middle）就按自己的固有宽度把准确率数字往左顶——它不会
        #     随画面比例拉伸/居中；画面比例只影响预览屏幕的宽度（sx/screen_w）。
        # 为和预览里分数数字（按 1x 显示）保持一致，准确率相对其缩放取 0.6（= 0.576/0.96）。
        ACC_REL = 0.6
        acc_right = sx + screen_w - 17 / 1.6 * scale    # lazer: Margin.Horizontal = 17
        if "score-percent" in self.asset_overrides:
            sp_img = self.asset_overrides["score-percent"]
        else:
            sp_path = self._img_path_exact("score-percent")
            sp_img = self._open_img_or_none(sp_path) if sp_path else None
        sp_w = 0.0
        sp_photo = None
        if sp_img is not None and sp_img.size[0] > 0 and sp_img.size[1] > 0:
            sp_w = sp_img.size[0] * ACC_REL / 1.6 * scale
            sp_h = max(1, int(round(sp_img.size[1] * ACC_REL / 1.6 * scale)))
            sp_photo = self._photo(sp_img, max(1, int(round(sp_w))), sp_h)
        acc_h = score_h * ACC_REL
        acc_y = sy + 60 / 1.6 * scale
        if sp_photo is not None:
            self.canvas.create_image(acc_right, acc_y, image=sp_photo,
                                     anchor="ne", tags=("pick:score-percent",))
        # 数字在 % 字形左侧；lazer 的 Spacing = -ScoreOverlap（这里 overlap 已换算成预览像素）
        acc_x = acc_right - sp_w + score_overlap
        self._draw_number(self.acc_text, score_prefix, acc_x, acc_y,
                          "right", acc_h, score_overlap, tag="score-0")

        # 连击计数（场地水平居中，ComboPosition 为数字中心 Y）
        # 官方规则：游戏内 mania 连击数字会被缩小（skin.ini v2.4 "Downscale combo
        # counter"），等价于 lazer 的 x768 画布（STABLE_MAGIC_SCALE_FACTOR=1.6）
        # 中按图片 1x 逻辑尺寸绘制，因此 x480 坐标系中的显示高度 =
        # 图片 1x 逻辑高度 / 1.6（缺失时回退 44/1.6）。
        combo_y = _num(vals.get("ComboPosition"), 111)
        combo_probe = self.asset_overrides.get(f"{combo_prefix}-1")
        combo_img = combo_probe if combo_probe is not None else self._open_skin_image(self._digit_path(combo_prefix, "1"))
        combo_h = (combo_img.size[1] / 1.6 if combo_img else 44 / 1.6) * scale
        combo_overlap = _num(self.ini.get("Fonts", "ComboOverlap"), 0) / 1.6 * scale
        # combo 数字按 ColourHold 着色（游戏内 229 显示为绿色，长条身体不变色）
        hold_rgb = self._parse_rgba(vals.get("ColourHold"), (255, 255, 255, 255))[:3]
        self._layer_combo = {"prefix": combo_prefix, "cx": stage_cx, "center_y": Y(combo_y),
                             "h": combo_h, "overlap": combo_overlap, "tint": hold_rgb, "scale": scale}
        self._draw_number(self.combo_text, combo_prefix, stage_cx,
                          Y(combo_y) - combo_h / 2, "center", combo_h, combo_overlap,
                          tag="combo-0", tint_rgb=hold_rgb)

        # 判定评分 / hitburst（垂直 = ScorePosition；水平默认场地居中，
        # 分离舞台且 SeparateScore=1 时只显示在得分的那侧舞台，预览取右舞台）
        # 同样按官方 "Downscale ... hitbursts" 规则：显示高度 = 图片 1x 逻辑高度 / 1.6。
        # 图片按“数值”对话框中选中的评分值查找（300g/300/200/100/50/miss）。
        score_y = _num(vals.get("ScorePosition"), 300)
        hb_cx = stage_cx
        if split and vals.get("SeparateScore") in ("1", "true", "yes", True):
            hb_cx = X((cols[half][0] + cols[-1][1]) / 2)
        hit_value = self.hit_text
        hitburst_path = None
        if hit_value in self.HIT_LOOKUP:
            # 每个判定评分都有独立的 skin.ini 命令（Hit300g/Hit300/Hit200/...），
            # 读取对应命令的值作为优先路径
            ini_key = self.HIT_INI_KEYS.get(hit_value)
            ini_path = vals.get(ini_key) if ini_key else None
            for base in self.HIT_LOOKUP[hit_value]:
                hitburst_path = self._resolve_path(ini_path, base)
                if hitburst_path:
                    break
        self._layer_hit = {"cx": hb_cx, "cy": Y(score_y), "scale": scale}
        draft_hit = self.asset_overrides.get("hitburst")
        if draft_hit is not None and draft_hit.size[0] > 0 and draft_hit.size[1] > 0:
            self._draw_draft_hit(draft_hit)
        elif hitburst_path:
            hb_img = self._open_skin_image(hitburst_path)
            hb_h = (hb_img.size[1] / 1.6 if hb_img else 40 / 1.6) * scale
            photo, _ = self._load_photo_fit_height(hitburst_path, hb_h)
            if photo:
                hb_tag = self.HIT_LOOKUP[hit_value][0] if hit_value in self.HIT_LOOKUP else "mania-hit"
                self.canvas.create_image(hb_cx, Y(score_y), image=photo,
                                         anchor="center", tags=(f"pick:{hb_tag}",))
        else:
            if self.show_default:
                # 缺失判定图片：“显示默认组件”开启时用默认文字评分显示（渲染保持原样）
                self.canvas.create_text(hb_cx, Y(score_y), text=hit_value,
                                        fill="#ffd54f",
                                        font=("Microsoft YaHei UI",
                                              max(int(30 * scale / 1.6), 8), "bold"))

        flags = []
        if upside:
            flags.append("倒置")
        if split:
            flags.append(f"分离({int(stage_sep)})")
        if note_body_style:
            flags.append(f"长条样式{note_body_style}")
        if cb_style != 1:
            flags.append("连击图" + ("左" if cb_style == 0 else "两侧"))
        self.info_text = (
            f"{keys}K | {self.aspect_label} | 判定线 {int(hit_y)} | 列起点 {int(col_start)} "
            f"| 列宽 {'/'.join(str(int(w)) for w in widths)}"
            + (" | " + " | ".join(flags) if flags else ""))

        # 血条：本皮肤缺少 scorebar-colour 素材，画出来是暗黄竖条（不对），
        # 按用户要求默认不渲染。需要时把下面一行取消注释即可。
        # self._draw_scorebar(X(stage_right), sy + 480 * scale, scale)

        # 页面切换：游玩界面在 HUD 之上绘制右下角“跳过”按钮
        if self.page == "游玩界面":
            self._draw_play_skip(sx, sy, screen_w, screen_h, scale)
        # 暂停页面在游玩画面之上绘制覆盖层与按钮
        if self.page == "暂停界面" and hasattr(self, "_draw_pause"):
            self._draw_pause(sx, sy, screen_w, screen_h, scale)


# ---------------------------------------------------------------------------
# 主窗口
# ---------------------------------------------------------------------------


# 说明：原版 _draw 里对失败界面/暂停界面的分支保留（page 固定为游玩界面不会走），
# 方便以后接入其它页面预览。
