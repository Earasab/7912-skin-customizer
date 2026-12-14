"""mania 打歌面板的预览渲染器（第一版：纯色几何，不含贴图）。

坐标系与 osu! 一致：舞台高度固定 480 逻辑单位，宽度 = 480 × 画面比例；
ColumnStart / ColumnWidth 等横向数值都以这套 480 高坐标系为准。

用法：
    prev = ManiaPreview(canvas)
    prev.draw(ini, keys=4, aspect=16/9)

渲染器只读 ini 与键数，不持有任何 UI 状态；canvas 尺寸变化后重新 draw 即可。
"""

from __future__ import annotations

import tkinter as tk
from typing import Optional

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

    def __init__(self, canvas: tk.Canvas, margin: int = 20):
        self.canvas = canvas
        self.margin = margin
        self._last_box = None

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

    # -- 主绘制 ------------------------------------------------------------
    def draw(self, ini, keys: int = 4, aspect: float = 16 / 9, sample_notes: int = 3):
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

        # 判定线
        if _flag(_pick(get("JudgementLine"), "1")):
            jc = _hex(_color(get("ColourJudgementLine"), (255, 255, 255, 255)))
            c.create_line(X(cols[0][0]), Y(hit_y), X(cols[-1][1]), Y(hit_y),
                          fill=jc, width=max(1, int(2 * scale)))
            # 判定线贴图（mania-stage-hint）用色块示意
            c.create_rectangle(X(cols[0][0]), Y(hit_y), X(cols[-1][1]), Y(hit_y) + 4 * scale,
                               fill=jc, outline="")

        # 打击光效：判定线附近的柔光条
        light_colours = []
        for i in range(keys):
            lc = _color(get("ColourLight%d" % (i + 1)), (55, 255, 255, 255))
            light_colours.append(lc)
        glow_h = 10 * scale
        for i, (x0, x1) in enumerate(cols):
            c.create_rectangle(X(x0), Y(light_y) - glow_h, X(x1), Y(light_y),
                               fill=_hex(light_colours[i]), stipple="gray25", outline="")

        # 示例音符：从顶部到判定线均匀分布，示意 note 颜色
        note_h = 24 * scale
        for n in range(sample_notes):
            frac = (n + 1) / (sample_notes + 1)
            ny = hit_y * (1.0 - frac * 0.85)
            for i, (x0, x1) in enumerate(cols):
                top = Y(ny) - note_h / 2
                lc = light_colours[i]
                c.create_rectangle(X(x0) + 1, top, X(x1) - 1, top + note_h,
                                   fill=_hex(lc), outline="")

        # 左上角信息
        c.create_text(sx + 8, sy + 8, anchor="nw",
                      text="%dK · hit %d · light %d" % (keys, int(hit_y), int(light_y)),
                      fill="#8a94a6", font=("Consolas", 9))
