# -*- coding: utf-8 -*-
"""A normal tk.Label whose wraplength follows its allocated width."""
import tkinter as tk


class WrappingLabel(tk.Label):
    def __init__(self, parent, **kwargs):
        kwargs.setdefault("justify", "left")
        kwargs.setdefault("anchor", "w")
        kwargs.pop("wraplength", None)
        super().__init__(parent, **kwargs)
        self._wrap_width = 0
        self.bind("<Configure>", self._fit_width, add="+")

    def _fit_width(self, event):
        try:
            pad = int(float(self.cget("padx")))
        except (TypeError, ValueError):
            pad = 0
        width = max(120, event.width - 4 - 2 * pad)
        if abs(width - self._wrap_width) >= 1:
            self._wrap_width = width
            self.configure(wraplength=width)
