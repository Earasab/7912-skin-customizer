# -*- coding: utf-8 -*-
"""Keyboard nudging shared by Tk scales and the compact hue-spectrum slider."""
import colorsys
import tkinter as tk

from PIL import Image, ImageTk


def bind_scale_keys(scale, var, refresh=None, lo=0, hi=100, step=1):
    """Click focuses the slider; arrows nudge one step and clamp to [lo, hi]."""
    def nudge(delta):
        try:
            value = float(var.get())
        except (TypeError, ValueError, tk.TclError):
            value = float(lo)
        value = round(max(lo, min(hi, value + delta * step)))
        var.set(int(value) if float(value).is_integer() else value)
        if refresh is not None:
            refresh()
        return "break"
    try:
        scale.configure(takefocus=True)
    except tk.TclError:
        pass
    scale.bind("<Left>", lambda e: nudge(-1))
    scale.bind("<Right>", lambda e: nudge(1))
    scale.bind("<Down>", lambda e: nudge(-1))
    scale.bind("<Up>", lambda e: nudge(1))
    scale.bind("<Button-1>", lambda e: scale.focus_set(), add="+")


class HueSpectrumScale(tk.Canvas):
    """A compact hue slider whose track is the colour spectrum; mouse and keyboard driven."""

    def __init__(self, parent, variable, length=58, height=16, lo=0, hi=100):
        super().__init__(parent, width=length, height=height, highlightthickness=1,
                         highlightbackground="#9a9a9a", highlightcolor="#1565c0",
                         borderwidth=0, background="#ffffff", cursor="hand2", takefocus=True)
        self.var = variable
        self.lo = float(lo)
        self.hi = float(hi)
        self._track_w = int(length)
        self._track_h = int(height)
        gradient = Image.new("RGB", (max(1, self._track_w - 2), max(1, self._track_h - 2)))
        for x in range(gradient.width):
            r, g, b = colorsys.hsv_to_rgb(x / max(1, gradient.width - 1), 1.0, 1.0)
            for y in range(gradient.height):
                gradient.putpixel((x, y), (int(r * 255), int(g * 255), int(b * 255)))
        self._photo = ImageTk.PhotoImage(gradient, master=self)
        self._image_item = self.create_image(1, 1, anchor="nw", image=self._photo)
        self._thumb = self.create_rectangle(0, 0, 4, self._track_h - 1, fill="#ffffff", outline="#181818", width=2)
        self._trace = variable.trace_add("write", lambda *_: self._sync())
        self.bind("<Button-1>", self._on_pointer)
        self.bind("<B1-Motion>", self._on_pointer)
        bind_scale_keys(self, variable, None, self.lo, self.hi)
        self._sync()

    def _value(self):
        try:
            return max(self.lo, min(self.hi, float(self.var.get())))
        except (TypeError, ValueError, tk.TclError):
            return self.lo

    def _sync(self, *_):
        try:
            if not self.winfo_exists():
                return
            span = max(1, self._track_w - 2)
            x = 1 + (self._value() - self.lo) / max(1e-9, self.hi - self.lo) * span
            self.coords(self._thumb, x - 2, 0, x + 2, self._track_h - 1)
        except tk.TclError:
            pass

    def _on_pointer(self, event):
        self.focus_set()
        ratio = max(0.0, min(1.0, (event.x - 1) / max(1, self._track_w - 2)))
        value = int(round(self.lo + ratio * (self.hi - self.lo)))
        self.var.set(value)
        return "break"


HSL_ENTRY_WIDTH = 5


def make_hsl_slider(parent, key, variable):
    """Compact slider after an HSL entry: H is 0–360°, S/L are 0–100%."""
    if key == "h":
        return HueSpectrumScale(parent, variable, length=60, height=16, lo=0, hi=360)
    slider = tk.Scale(parent, from_=0, to=100, orient="horizontal", variable=variable,
                      resolution=1, showvalue=False, length=54, width=10,
                      sliderlength=13, highlightthickness=0, takefocus=True)
    bind_scale_keys(slider, variable, None, 0, 100)
    return slider
