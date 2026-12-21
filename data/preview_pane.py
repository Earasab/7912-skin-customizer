# -*- coding: utf-8 -*-
"""Main-window preview dock shared by every top-level tab (UI only; drawing stays in SkinPreview)."""
import tkinter as tk
from tkinter import ttk

from data.i18n import t


class PreviewPane(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.keys_var = app.preview_keys_var
        self.aspect_var = app.aspect_var
        head = tk.Frame(self)
        head.pack(fill="x", padx=4, pady=(4, 3))
        tk.Label(head, text=t("Keys:")).pack(side="left")
        self.keys_cb = ttk.Combobox(head, textvariable=self.keys_var, width=4, state="readonly",
                                    values=[str(i) for i in range(1, 19)])
        self.keys_cb.pack(side="left", padx=(3, 10))
        tk.Label(head, text=t("Aspect:")).pack(side="left")
        self.aspect_cb = ttk.Combobox(head, textvariable=self.aspect_var, width=8, state="normal",
                                      values=["16:9", "16:10", "4:3", "5:4", "5:3", "25:16"])
        self.aspect_cb.pack(side="left", padx=(3, 0))
        status_row = tk.Frame(self)
        status_row.pack(fill="x", padx=6, pady=(0, 3))
        self.anim_check = tk.Checkbutton(status_row, text=t("Animate"), variable=app.preview_anim_var,
                                         command=app._on_preview_animation_toggle, padx=0, pady=0,
                                         font=("Segoe UI", 8))
        self.anim_check.pack(side="right")
        self.status_lbl = tk.Label(status_row, textvariable=app.preview_status_var, anchor="w", justify="left",
                                   fg="#666", font=("Segoe UI", 8), wraplength=240)
        self.status_lbl.pack(side="left", fill="x", expand=True)
        self.refresh_btn = ttk.Button(self, text=t("Update preview"), command=app._on_manual_preview_refresh, state="disabled")
        self.refresh_btn.pack(side="bottom", fill="x", padx=4, pady=(0, 4))
        self.canvas = tk.Canvas(self, bg="#16181f", highlightthickness=0, width=390, height=520)
        self.canvas.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        self._traces = [
            self.keys_var.trace_add("write", lambda *_: self._changed()),
            self.aspect_var.trace_add("write", lambda *_: self._changed()),
        ]
        self._trace_vars = [(self.keys_var, self._traces[0]), (self.aspect_var, self._traces[1])]
        self.canvas.bind("<Configure>", lambda e: self.app._on_shared_preview_resized(), add="+")

    def _changed(self):
        self.app._on_preview_setting_changed()

    def set_refresh_enabled(self, enabled):
        self.refresh_btn.configure(state="normal" if enabled else "disabled")

    def destroy(self):
        for var, tid in getattr(self, "_trace_vars", []):
            try:
                var.trace_remove("write", tid)
            except tk.TclError:
                pass
        self._trace_vars = []
        super().destroy()
