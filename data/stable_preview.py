# -*- coding: utf-8 -*-
"""Drive the Stable OSU-Toolbox backend on the persistent Tk canvas."""
import os
import time
import tkinter as tk

from PIL import Image, ImageTk

from data.i18n import get_lang
from render.stable_toolbox_preview import StableToolboxBackend

FRAME_INTERVAL_MS = 10
STABLE_STATUS = "Stable · OSU-Toolbox v0.3.3"
STABLE_DRAFT_STATUS_ZH = "Stable · OSU-Toolbox v0.3.3 · 未应用草稿"
STABLE_DRAFT_STATUS_EN = "Stable · OSU-Toolbox v0.3.3 · unsaved draft"
STALE_STATUS_ZH = "草稿已修改 · 点击下方“更新预览”"
STALE_STATUS_EN = "Draft changed · click “Update preview” below"


class StablePreviewDock:
    def __init__(self, app):
        self.app = app
        self.backend = StableToolboxBackend()
        self.active = False
        self.canvas = None
        self._after = None
        self._photo = None
        self._started = 0.0
        self._draft = None
        self._pending = None
        self._shown_draft = None
        self._draft_params = None
        self._high_res_timer = False
        self.last_status = STABLE_STATUS

    def _begin_timing(self):
        if not self._high_res_timer:
            try:
                import ctypes
                if ctypes.windll.winmm.timeBeginPeriod(1) == 0:
                    self._high_res_timer = True
            except (AttributeError, OSError):
                pass

    def _end_timing(self):
        if self._high_res_timer:
            self._high_res_timer = False
            try:
                import ctypes
                ctypes.windll.winmm.timeEndPeriod(1)
            except (AttributeError, OSError):
                pass

    def _cancel(self):
        if self._after is not None and self.canvas is not None:
            try:
                self.canvas.after_cancel(self._after)
            except (tk.TclError, AttributeError):
                pass
        self._after = None

    def stop(self):
        self.active = False
        self._pending = None
        self._cancel()
        self._end_timing()
        self._photo = None

    def invalidate(self):
        self.backend.invalidate()

    def mark_draft(self):
        """Compatibility alias: a draft is still rendered by Stable, never by Pillow."""
        self._draft = {"ini": {}}

    def pause(self):
        self._cancel()
        self._end_timing()

    def resume(self):
        if not self.active or self.canvas is None or not self.app.preview_anim_var.get():
            return
        self._cancel()
        self._started = time.monotonic()
        self._begin_timing()
        try:
            if self.canvas.winfo_exists():
                self._after = self.canvas.after(0, self._tick)
        except tk.TclError:
            pass

    def close(self):
        self.stop()
        self.backend.close()

    def _label(self):
        if self._draft:
            return STABLE_DRAFT_STATUS_ZH if get_lang() == "zh" else STABLE_DRAFT_STATUS_EN
        return STABLE_STATUS

    def _set_status(self, text):
        self.last_status = text
        try:
            self.app.preview_status_var.set(text)
        except tk.TclError:
            pass

    def _refresh_button(self, enabled):
        pane = getattr(self.app, "_preview_pane", None)
        if pane is not None and hasattr(pane, "set_refresh_enabled"):
            pane.set_refresh_enabled(enabled)

    def show(self, canvas, root, keys, aspect, draft=None):
        if draft is not None:
            params = (canvas, os.path.abspath(root), int(keys), float(aspect))
            if self.active and self._draft_params == params and self._shown_draft == draft and draft == self._draft:
                return
            self._cancel()
            self.active = False
            self.canvas = canvas
            self._pending = (canvas, root, keys, aspect, draft)
            text = STALE_STATUS_ZH if get_lang() == "zh" else STALE_STATUS_EN
            self._set_status(text)
            self._refresh_button(True)
            return
        self._pending = None
        self._cancel()
        self.active = True
        self.canvas = canvas
        self._draft = None
        self._started = time.monotonic()
        self._begin_timing()
        self._refresh_button(False)
        self._set_status(STABLE_STATUS)
        if self._draw_once() and self.active:
            self._after = canvas.after(FRAME_INTERVAL_MS, self._tick)

    def refresh_pending(self):
        """User-requested synchronous Stable rebuild of the latest unsaved draft."""
        request = self._pending
        if request is None:
            return
        canvas, root, keys, aspect, draft = request
        self._pending = None
        self._refresh_button(False)
        self._cancel()
        self.active = True
        self.canvas = canvas
        self._draft = draft
        self._shown_draft = draft
        self._draft_params = (canvas, os.path.abspath(root), int(keys), float(aspect))
        self._started = time.monotonic()
        self._begin_timing()
        self._set_status(self._label())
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
            frame = self.backend.render(self.app.output_root, self.app.preview_keys(), self.app.preview_aspect_value(), elapsed_ms, draft=self._draft)
            image = Image.fromarray(frame)
            scale = min((cw - 8) / image.width, (ch - 8) / image.height)
            size = (max(1, int(round(image.width * scale))), max(1, int(round(image.height * scale))))
            if size != image.size:
                image = image.resize(size, Image.Resampling.LANCZOS)
            self._photo = ImageTk.PhotoImage(image)
            self.canvas.delete("all")
            self.canvas.create_image(cw // 2, ch // 2, image=self._photo, anchor="center")
            self._set_status(self._label())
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
        if not self.active or not self.app.preview_anim_var.get():
            return
        try:
            if not self._draw_once():
                return
            if self.active and self.canvas is not None and self.canvas.winfo_exists():
                self._after = self.canvas.after(FRAME_INTERVAL_MS, self._tick)
        except tk.TclError:
            self.active = False
            self._after = None
            self._end_timing()
