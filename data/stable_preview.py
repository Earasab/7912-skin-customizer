# -*- coding: utf-8 -*-
"""Drive the Stable OSU-Toolbox backend on the persistent Tk canvas."""
import time
import tkinter as tk

from PIL import Image, ImageTk

from data.i18n import get_lang
from render.stable_toolbox_preview import BACKEND_NAME, StableToolboxBackend

FRAME_INTERVAL_MS = 110
STABLE_STATUS = "Stable · OSU-Toolbox v0.3.3"
DRAFT_STATUS_ZH = "草稿预览（非 Stable 渲染）"
DRAFT_STATUS_EN = "Draft preview — not Stable rendering"
DRAFT_STATUSES = (DRAFT_STATUS_ZH, DRAFT_STATUS_EN)


class StablePreviewDock:
    def __init__(self, app):
        self.app = app
        self.backend = StableToolboxBackend()
        self.active = False
        self.canvas = None
        self._after = None
        self._photo = None
        self._started = 0.0
        self.last_status = STABLE_STATUS

    def _cancel(self):
        if self._after is not None and self.canvas is not None:
            try:
                self.canvas.after_cancel(self._after)
            except (tk.TclError, AttributeError):
                pass
        self._after = None

    def stop(self):
        self.active = False
        self._cancel()
        self._photo = None

    def invalidate(self):
        self.backend.invalidate()

    def mark_draft(self):
        self.stop()
        self.last_status = DRAFT_STATUS_ZH if get_lang() == "zh" else DRAFT_STATUS_EN
        self.app.preview_status_var.set(self.last_status)

    def _set_status(self, text):
        self.last_status = text
        try:
            self.app.preview_status_var.set(text)
        except tk.TclError:
            pass

    def show(self, canvas, root, keys, aspect):
        self._cancel()
        self.active = True
        self.canvas = canvas
        self._started = time.monotonic()
        self._set_status(STABLE_STATUS)
        if self._draw_once() and self.active:
            self._after = canvas.after(FRAME_INTERVAL_MS, self._tick)

    def _draw_once(self):
        if not self.active or self.canvas is None:
            return False
        try:
            if not self.canvas.winfo_exists() or not self.canvas.winfo_ismapped():
                return True
            cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
            if cw < 32 or ch < 32:
                return True
            elapsed_ms = (time.monotonic() - self._started) * 1000.0
            frame = self.backend.render(self.app.output_root, self.app.preview_keys(), self.app.preview_aspect_value(), elapsed_ms)
            image = Image.fromarray(frame)
            scale = min((cw - 8) / image.width, (ch - 8) / image.height)
            size = (max(1, int(round(image.width * scale))), max(1, int(round(image.height * scale))))
            if size != image.size:
                image = image.resize(size, Image.Resampling.LANCZOS)
            self._photo = ImageTk.PhotoImage(image)
            self.canvas.delete("all")
            self.canvas.create_image(cw // 2, ch // 2, image=self._photo, anchor="center")
            self._set_status(STABLE_STATUS)
            return True
        except Exception as exc:
            self.active = False
            template = "Stable 渲染错误：%s" if get_lang() == "zh" else "Stable renderer error: %s"
            self._set_status(template % str(exc)[:160])
            try:
                self.canvas.delete("all")
                self.canvas.create_text(max(130, self.canvas.winfo_width() // 2), 60,
                                        text=self.last_status, fill="#ff8a80", width=220, justify="left")
            except tk.TclError:
                pass
            return False

    def _tick(self):
        self._after = None
        if not self.active:
            return
        try:
            if not self._draw_once():
                return
            if self.active and self.canvas is not None and self.canvas.winfo_exists():
                self._after = self.canvas.after(FRAME_INTERVAL_MS, self._tick)
        except tk.TclError:
            self.active = False
            self._after = None
