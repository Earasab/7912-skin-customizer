"""mania 打歌面板的预览渲染器（第一版：纯色几何，不含贴图）。

坐标系与 osu! 一致：舞台高度固定 480 逻辑单位，宽度 = 480 × 画面比例；
ColumnStart / ColumnWidth 等横向数值都以这套 480 高坐标系为准。

用法：
    prev = ManiaPreview(canvas)
    prev.draw(ini, keys=4, aspect=16/9)

渲染器只读 ini 与键数，不持有任何 UI 状态；canvas 尺寸变化后重新 draw 即可。
"""

from __future__ import annotations

import os
import tkinter as tk
from typing import Optional

from PIL import Image, ImageTk

try:
    from data.commands import NOTE_LAYOUT as NOTE_LAYOUT_FALLBACK
except ImportError:                       # render 单独使用时也能跑
    NOTE_LAYOUT_FALLBACK = {
        4: ["1", "1", "2", "2"],
        5: ["1", "2", "S", "2", "1"],
        7: ["1", "2", "1", "S", "1", "2", "1"],
    }

STAGE_HEIGHT = 480.0


# ---------------------------------------------------------------- 值解析 --
def _num(value, default: float) -> float:
    try:
        return float(str(value).split(",")[0].strip())
    except (TypeError, ValueError):
        return float(default)


def _num_list(value, default: float, count: int) -> list:
    if not value:
        return [float(default)] * count
    out = []
    for part in str(value).split(","):
        try:
            out.append(float(part.strip()))
        except ValueError:
            out.append(float(default))
    while len(out) < count:
        out.append(out[-1] if out else float(default))
    return out[:count]


def _color(value, default=(255, 255, 255, 255)) -> tuple:
    if not value:
        return default
    parts = [p.strip() for p in str(value).split(",")]
    try:
        nums = [int(float(p)) for p in parts]
    except ValueError:
        return default
    if len(nums) == 3:
        nums.append(255)
    if len(nums) < 3:
        return default
    return tuple(max(0, min(255, n)) for n in nums[:4])


def _hex(rgba, bg=(13, 15, 20)) -> str:
    """RGBA 叠在背景色上，返回 #rrggbb（tkinter 不支持 alpha）。"""
    r, g, b, a = rgba
    a = a / 255.0
    return "#%02x%02x%02x" % (
        int(r * a + bg[0] * (1 - a)),
        int(g * a + bg[1] * (1 - a)),
        int(b * a + bg[2] * (1 - a)),
    )


def _flag(value) -> bool:
    return str(value).strip().lower() in ("1", "true", "yes")


def _pick(*values):
    for v in values:
        if v not in (None, ""):
            return v
    return None


# ---------------------------------------------------------------- 渲染器 --
class ManiaPreview:
    """把一段 [Mania] 配置画到 tkinter Canvas 上。"""

    def __init__(self, canvas: tk.Canvas, margin: int = 20, skin_root: Optional[str] = None):
        self.canvas = canvas
        self.margin = margin
        self.skin_root = skin_root
        self._last_box = None
        self._photos = {}
        self._digits = {}
        self.client = "stable"

    # -- 贴图加载 ----------------------------------------------------------
    def _resolve(self, value) -> Optional[str]:
        """把 ini 里的贴图值解析成真实文件（支持相对路径 / 裸文件名）。"""
        if not value or not self.skin_root:
            return None
        rel = str(value).strip().replace("/", os.sep)
        path = os.path.join(self.skin_root, rel)
        if os.path.isfile(path):
            return path
        if not os.path.splitext(path)[1]:
            for ext in (".png", "@2x.png"):
                if os.path.isfile(path + ext):
                    return path + ext
        return None

    def _photo(self, path: Optional[str], width_px: int):
        """按目标宽度等比缩放并缓存 PhotoImage。"""
        if not path or width_px <= 0:
            return None
        key = (path, int(width_px))
        if key in self._photos:
            return self._photos[key]
        try:
            im = Image.open(path).convert("RGBA")
            ratio = width_px / float(im.width)
            im = im.resize((max(1, int(width_px)), max(1, int(im.height * ratio))),
                           Image.NEAREST)
            photo = ImageTk.PhotoImage(im)
        except (OSError, ValueError):
            photo = None
        self._photos[key] = photo
        return photo

    # -- 屏幕框 ------------------------------------------------------------
    def _screen_box(self, aspect: float):
        c = self.canvas
        cw, ch = c.winfo_width(), c.winfo_height()
        if cw < 60 or ch < 60:
            return None
        m = self.margin
        avail_w, avail_h = cw - 2 * m, ch - 2 * m
        if avail_w / avail_h > aspect:
            screen_h = avail_h
            screen_w = avail_h * aspect
        else:
            screen_w = avail_w
            screen_h = avail_w / aspect
        sx = (cw - screen_w) / 2
        sy = (ch - screen_h) / 2
        self._last_box = (sx, sy, screen_w, screen_h)
        return sx, sy, screen_w, screen_h

    def _photo_sized(self, path: Optional[str], width_px: int, height_px: int):
        """非等比缩放到指定尺寸（长按身体拉伸用）。"""
        if not path or width_px <= 0 or height_px <= 0:
            return None
        key = ("sized", path, int(width_px), int(height_px))
        if key in self._photos:
            return self._photos[key]
        try:
            im = Image.open(path).convert("RGBA")
            im = im.resize((max(1, int(width_px)), max(1, int(height_px))),
                           Image.NEAREST)
            photo = ImageTk.PhotoImage(im)
        except (OSError, ValueError):
            photo = None
        self._photos[key] = photo
        return photo

    def _photo_hold_body(self, path: Optional[str], width_px: int, height_px: int):
        """长按身体：只取 L 贴图顶部一段再缩放。

        L 贴图是"无限高"的设计稿（本皮肤为 32768 高），整图压扁会把顶部
        cap 挤成几像素、中间透明区占满。osu 只显示贴图从顶部开始的那一段，
        所以这里按"目标高度 ÷ 缩放比例"裁剪出需要的行数再缩放。
        """
        if not path or width_px <= 0 or height_px <= 0:
            return None
        key = ("hold", path, int(width_px), int(height_px))
        if key in self._photos:
            return self._photos[key]
        try:
            im = Image.open(path).convert("RGBA")
            ratio = width_px / float(im.width)
            rows = max(1, min(im.height, int(round(height_px / ratio))))
            im = im.crop((0, 0, im.width, rows))
            im = im.resize((max(1, int(width_px)), max(1, int(height_px))),
                           Image.NEAREST)
            photo = ImageTk.PhotoImage(im)
        except (OSError, ValueError):
            photo = None
        self._photos[key] = photo
        return photo

    # -- HUD 数字（用皮肤的 score-/combo- 贴图拼字） -----------------------
    def _acc_is_middle(self) -> bool:
        """score-percent.png 是否为 middle（宽版）方案。"""
        if not self.skin_root:
            return False
        path = os.path.join(self.skin_root, "score-percent.png")
        if not os.path.isfile(path):
            return False
        try:
            with Image.open(path) as im:
                return im.width > 500
        except OSError:
            return False

    def _digit_images(self, prefix: str) -> dict:
        """扫描皮肤根目录，返回 {'0'..'9': 路径}（忽略 @2x）。"""
        if prefix in self._digits:
            return self._digits[prefix]
        table = {}
        if self.skin_root and os.path.isdir(self.skin_root):
            for fn in os.listdir(self.skin_root):
                low = fn.lower()
                if not (low.startswith(prefix) and low.endswith(".png")):
                    continue
                if "@2x" in low:
                    continue
                core = low[len(prefix):-4].strip()
                if len(core) == 1 and core.isdigit():
                    table[core] = os.path.join(self.skin_root, fn)
        self._digits[prefix] = table
        return table

    def _digit_photo(self, text: str, prefix: str, height_px: int, overlap: int = 0):
        """把一串数字拼成一张图（高度统一），带缓存。"""
        key = ("digits", prefix, text, int(height_px), int(overlap))
        if key in self._photos:
            return self._photos[key]
        table = self._digit_images(prefix)
        ims = []
        for ch in str(text):
            if ch.isdigit():
                path = table.get(ch)
            elif ch == ".":
                path = self._resolve("score-dot")
            elif ch == ",":
                path = self._resolve("score-comma")
            else:
                path = None
            if not path:
                continue
            try:
                im = Image.open(path).convert("RGBA")
            except OSError:
                continue
            ratio = height_px / float(im.height)
            ims.append(im.resize((max(1, int(im.width * ratio)), max(1, height_px)),
                                 Image.LANCZOS))
        if not ims:
            self._photos[key] = None
            return None
        total_w = sum(i.width for i in ims) - overlap * max(0, len(ims) - 1)
        canvas_img = Image.new("RGBA", (max(1, total_w), max(1, height_px)), (0, 0, 0, 0))
        x = 0
        for im in ims:
            canvas_img.alpha_composite(im, (x, 0))
            x += im.width - overlap
        photo = ImageTk.PhotoImage(canvas_img)
        self._photos[key] = photo
        return photo

    # -- 长按音符 ----------------------------------------------------------
    def _body_style(self, sec, client):
        """返回 'stretch' / 'top' / 'bottom'（长条身体的绘制方式）。

        stable：0=拉伸、1=从顶平铺、2=从底平铺（默认 1）。
        lazer ：0=拉伸，任何非 0 值都按"从顶平铺"处理。
        """
        raw = (sec.get("NoteBodyStyle") if sec is not None else None) or ""
        raw = str(raw).strip()
        if raw == "":
            # stable 未配置默认 1（从顶平铺）；lazer 在 Version>=2.5 时也走
            # 非 0 分支，本皮肤的 Version 是 latest，所以两端都是"从顶"。
            return "top"
        if raw == "0":
            return "stretch"
        if client == "lazer":
            return "top"
        return "bottom" if raw == "2" else "top"

    def _draw_hold(self, c, sec, col, x0, x1, y_top, y_bottom, scale, upside):
        """画一段长按音符：头 + 身体（按 NoteBodyStyle）+ 尾。"""
        w_px = max(1, int((x1 - x0) * scale))
        height = abs(y_bottom - y_top)
        if height < 2:
            return
        top = min(y_top, y_bottom)
        body_p = self._resolve(sec.get("NoteImage%dL" % col) if sec is not None else None)
        head_p = self._resolve(sec.get("NoteImage%dH" % col) if sec is not None else None)
        tail_p = self._resolve(sec.get("NoteImage%dT" % col) if sec is not None else None)
        style = self._body_style(sec, self.client)

        # 身体：lazer 源码中 Stretch 用 ClampToEdge（整图拉伸），
        # 其它模式用 WrapMode.Repeat + Scale=32800/DrawHeight（按 32800 高平铺）。
        # 本皮肤的 L 贴图本身就是 32768 高的"抽屉"，平铺一块即覆盖整条，
        # 所以非 Stretch 取贴图顶部一段，Stretch 整图拉伸——两者视觉不同。
        if style == "stretch":
            body_photo = self._photo_sized(body_p, w_px, max(1, int(height)))
        else:
            body_photo = self._photo_hold_body(body_p, w_px, max(1, int(height)))
        if body_photo is not None:
            c.create_image(x0, top, image=body_photo, anchor="nw")
        head_photo = self._photo(head_p, w_px)
        if head_photo is not None:
            if upside:
                c.create_image(x0, top + height, image=head_photo, anchor="sw")
            else:
                c.create_image(x0, top, image=head_photo, anchor="nw")
        tail_photo = self._photo(tail_p, w_px)
        if tail_photo is not None and not upside:
            c.create_image(x0, top + height, image=tail_photo, anchor="sw")
    def draw(self, ini, keys: int = 4, aspect: float = 16 / 9,
             sample_notes: int = 3, client: str = "stable"):
        self.client = client
        c = self.canvas
        c.delete("all")
        box = self._screen_box(aspect)
        if box is None:
            return
        sx, sy, screen_w, screen_h = box
        scale = screen_h / STAGE_HEIGHT

        sec = ini.mania_for(keys)
        get = (lambda k, d=None: sec.get(k) if sec is not None else d)

        upside = _flag(get("UpsideDown"))
        col_start = _num(get("ColumnStart"), 136)
        widths = _num_list(get("ColumnWidth"), 30, keys)
        spacings = _num_list(get("ColumnSpacing"), 0, keys)
        line_widths = _num_list(get("ColumnLineWidth"), 2, keys + 1)
        hit_y = _num(get("HitPosition"), 402)
        light_y = _num(get("LightPosition"), 413)

        def X(x):
            return sx + x * scale

        def Y(y):
            return sy + ((STAGE_HEIGHT - y) if upside else y) * scale

        # 屏幕底色
        c.create_rectangle(sx, sy, sx + screen_w, sy + screen_h,
                           fill="#0d0f14", outline="#2b3442")

        # 列矩形
        cols = []
        x = col_start
        for i in range(keys):
            cols.append((x, x + widths[i]))
            x += widths[i] + spacings[i]

        col_line = _color(get("ColourColumnLine"), (255, 255, 255, 90))
        col_line_hex = _hex(col_line) if col_line[3] > 0 else None

        for i, (x0, x1) in enumerate(cols):
            colour = _color(get("Colour%d" % (i + 1)), (0, 0, 0, 255))
            c.create_rectangle(X(x0), sy, X(x1), sy + screen_h,
                               fill=_hex(colour), outline="")

        # 列分隔线
        if col_line_hex:
            for i in range(keys + 1):
                lx = X(cols[i][0]) if i < keys else X(cols[-1][1])
                w = max(1, int(line_widths[i] * scale))
                c.create_line(lx, sy, lx, sy + screen_h, fill=col_line_hex, width=w)

        # 小节线
        bar_h = _num(get("BarlineHeight"), 1.2)
        if bar_h > 0:
            bar_colour = _hex(_color(get("ColourBarline"), (255, 255, 255, 255)))
            for frac in (0.18, 0.42, 0.66, 0.9):
                by = sy + screen_h * frac
                c.create_line(X(cols[0][0]), by, X(cols[-1][1]), by,
                              fill=bar_colour, width=max(1, int(bar_h * scale / 2)))

        # 判定线：优先用 mania-stage-hint 贴图，缺失时画一条线
        if _flag(_pick(get("JudgementLine"), "1")):
            hint_path = self._resolve(get("StageHint")) or self._resolve("mania-stage-hint")
            hint_photo = self._photo(hint_path, int((cols[-1][1] - cols[0][0]) * scale))
            if hint_photo is not None:
                c.create_image(X(cols[0][0]), Y(hit_y), image=hint_photo, anchor="nw")
            else:
                jc = _hex(_color(get("ColourJudgementLine"), (255, 255, 255, 255)))
                c.create_line(X(cols[0][0]), Y(hit_y), X(cols[-1][1]), Y(hit_y),
                              fill=jc, width=max(1, int(2 * scale)))

        # 打击光效：判定线附近的柔光条
        light_colours = []
        for i in range(keys):
            lc = _color(get("ColourLight%d" % (i + 1)), (55, 255, 255, 255))
            light_colours.append(lc)
        glow_h = 10 * scale
        for i, (x0, x1) in enumerate(cols):
            c.create_rectangle(X(x0), Y(light_y) - glow_h, X(x1), Y(light_y),
                               fill=_hex(light_colours[i]), stipple="gray25", outline="")

        # 每列的音符 / 按键贴图路径
        note_paths = [self._resolve(get("NoteImage%d" % i)) for i in range(keys)]
        layout = NOTE_LAYOUT_FALLBACK.get(keys) or NOTE_LAYOUT_FALLBACK[4]
        key_paths = []
        for i in range(keys):
            p = self._resolve(get("KeyImage%d" % i))
            if p is None:
                p = self._resolve("mania-key%s" % layout[i])
            key_paths.append(p)

        # 按键图：贴底绘制（倒置时贴顶）
        for i, (x0, x1) in enumerate(cols):
            photo = self._photo(key_paths[i], int((x1 - x0) * scale))
            if photo is None:
                continue
            anchor_y = Y(STAGE_HEIGHT) if not upside else Y(0)
            c.create_image(X(x0), anchor_y, image=photo, anchor="sw" if not upside else "nw")

        # 示例音符：从顶部到判定线均匀分布；有贴图用贴图，否则回退色块
        for n in range(sample_notes):
            frac = (n + 1) / (sample_notes + 1)
            ny = hit_y * (1.0 - frac * 0.85)
            for i, (x0, x1) in enumerate(cols):
                cx = (X(x0) + X(x1)) / 2
                if n == sample_notes - 1 and i == 0:
                    # 第一列最后一颗画成长按音符，展示 NoteBodyStyle 的差异
                    self._draw_hold(c, sec, i, X(x0), X(x1), Y(ny), Y(ny + 110),
                                    scale, upside)
                    continue
                photo = self._photo(note_paths[i], int((x1 - x0) * scale))
                if photo is not None:
                    c.create_image(cx, Y(ny), image=photo, anchor="center")
                else:
                    note_h = 24 * scale
                    c.create_rectangle(X(x0) + 1, Y(ny) - note_h / 2,
                                       X(x1) - 1, Y(ny) + note_h / 2,
                                       fill=_hex(light_colours[i]), outline="")

        # ---- HUD（按游戏内截图布局）----
        # 分数：右上角，8 位补零
        score_h = max(8, int(30 * scale))
        score_photo = self._digit_photo("00028305", "score-", score_h, 0)
        if score_photo is not None:
            c.create_image(sx + screen_w - 14 * scale, sy + 10 * scale,
                           image=score_photo, anchor="ne")
        else:
            c.create_text(sx + screen_w - 12 * scale, sy + 14 * scale,
                          text="00028305", anchor="ne", fill="#ffffff",
                          font=("Consolas", max(7, int(13 * scale))))
        # 准确度：默认右上角、分数下方；若根目录的 score-percent.png 是宽版
        # （middle 方案），ACC 会被长条推挤到面板中央上方。
        acc_h = max(7, int(20 * scale))
        acc_photo = self._digit_photo("97.80", "score-", acc_h, 0)
        if acc_photo is not None:
            if self._acc_is_middle():
                acc_x = (X(cols[0][0]) + X(cols[-1][1])) / 2
                c.create_image(acc_x, sy + 12 * scale, image=acc_photo, anchor="n")
            else:
                c.create_image(sx + screen_w - 14 * scale,
                               sy + 12 * scale + score_h + 4 * scale,
                               image=acc_photo, anchor="ne")
        # combo：皮肤的 combo-0..9 拼字，屏幕水平居中
        combo_y = _num(get("ComboPosition"), 111)
        combo_h = max(10, int(52 * scale))
        combo_photo = self._digit_photo("229", "combo-", combo_h, 0)
        if combo_photo is not None:
            c.create_image(sx + screen_w / 2, Y(combo_y),
                           image=combo_photo, anchor="center")
        else:
            c.create_text(sx + screen_w / 2, Y(combo_y), text="229",
                          fill="#ffffff",
                          font=("Segoe UI", max(10, int(30 * scale)), "bold"))
        # 判定图：mania-hit300.png，位置由 ScorePosition 决定
        score_pos = _num(get("ScorePosition"), 300)
        hit_path = self._resolve("mania-hit300")
        hit_photo = self._photo(hit_path, max(8, int(72 * scale))) if hit_path else None
        if hit_photo is not None:
            c.create_image(sx + screen_w / 2, Y(score_pos),
                           image=hit_photo, anchor="center")
        else:
            c.create_text(sx + screen_w / 2, Y(score_pos), text="300",
                          fill="#ffd24a", font=("Segoe UI", max(8, int(16 * scale)), "bold"))

        # 左上角信息已移除（会与游戏内 HUD 的准确度重叠）
