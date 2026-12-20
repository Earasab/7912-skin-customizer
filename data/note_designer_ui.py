# -*- coding: utf-8 -*-
"""Note 设计（原「贴图调整 → 自定义 Note」搬到一级页）+ 保存为配色 / Tap 或 LN 形状。

旧 TweaksTab 的九格控件由 App 传入 note_parent 复用（见 TweaksTab(..., note_parent=...)）；
本页下方提供保存配色 + 保存形状（自带 Tap/LN 菜单）与“将 Note H 保存到 LN 形状中”复选框；
H（面条头）默认随 Tap 形状保存，只有勾选复选框后再保存 LN 形状才把 H 一起存进 LN。
"""
import math
import os
import re
import tkinter as tk
from tkinter import ttk, colorchooser, messagebox, simpledialog

from data.i18n import get_lang
from data import note_studio as ns


def _tr(zh, en):
    return zh if get_lang() == "zh" else en


class NoteDesignerTab(ttk.Frame):
    def __init__(self, parent, model, app):
        super().__init__(parent)
        self.model = model
        self.app = app
        self.tw = None
        self.outline_pct = tk.StringVar(value="0")
        self.outline_color = "#ffffff"
        self.outline_hex = tk.StringVar(value=self.outline_color)
        self._outline_hex_busy = False
        self.ln_base = tk.StringVar(value="LN- square")
        self.save_h_ln = tk.BooleanVar(value=False)
        self.edit_palette_id = None
        self._edit_placeholder = _tr("（新建配色）", "(new palette)")
        self.edit_palette_var = tk.StringVar(value=self._edit_placeholder)

        tk.Label(self, text=_tr("自定义 Note 方案", "Custom Note schemes"),
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=12, pady=(8, 1))
        tk.Label(self, text=_tr(
            "九格是素材：先在上面点选要改的格子，再到 ① 配色 调颜色、描边和透明度，到 ② 形状 调尺寸与底型。"
            " 保存后回「预设 Note 方案」分别点「应用配色」「应用形状」即可叠加。",
            "The nine-grid is the source: pick a cell above, then edit ① Palette for colour, outline and opacity and ② Shape for "
            "size / silhouette. After saving, return to Preset Note schemes and Apply palette / Apply shape — they stack."),
            justify="left", wraplength=560, fg="#555").pack(anchor="w", padx=12)

        self.note_host = tk.Frame(self)
        self.note_host.pack(fill="both", expand=True, padx=0, pady=(0, 4))

    def attach(self, tw):
        self.tw = tw
        self.outline_pct.trace_add("write", lambda *_: self._refresh_preview())
        self.ln_base.trace_add("write", lambda *_: self._refresh_preview())
        self.outline_hex.trace_add("write", lambda *_: self._on_outline_hex())

    def _set_outline_hex(self, color):
        self._outline_hex_busy = True
        try:
            self.outline_hex.set(color)
        finally:
            self._outline_hex_busy = False

    def _on_outline_hex(self):
        if self._outline_hex_busy:
            return
        raw = (self.outline_hex.get() or "").strip().lower()
        if not re.fullmatch(r"#[0-9a-f]{6}", raw) or raw == self.outline_color:
            return
        self.outline_color = raw
        self._refresh_preview()

    def _refresh_preview(self):
        if self.tw is not None:
            try:
                self.tw._note_preview_refresh()
            except Exception:
                pass

    # ------------------------------------------------------------------ #
    def _pick_outline(self):
        res = colorchooser.askcolor(color=self.outline_color, parent=self,
                                    title=_tr("选择共享描边色", "Choose shared outline colour"))
        if res and res[0]:
            rr, gg, bb = [int(round(x)) for x in res[0]]
            self.outline_color = "#%02x%02x%02x" % (rr, gg, bb)
            self._set_outline_hex(self.outline_color)
            self._refresh_preview()

    def _outline_pct_value(self):
        try:
            v = float(self.outline_pct.get())
        except Exception:
            raise ValueError(_tr("描边宽度需要是 0–45 的数字。", "Outline width must be a number from 0 to 45."))
        if not math.isfinite(v) or v < 0 or v > 45:
            raise ValueError(_tr("描边宽度范围为 0–45（最短边百分比）。", "Outline width must be within 0–45 (% of shortest side)."))
        return round(v, 2)

    def _controls(self):
        if self.tw is None:
            raise RuntimeError("designer not attached")
        self.tw._note_commit(refresh_hint=False)
        return {k: dict(v) for k, v in self.tw._note_controls.items()}

    def preview_spec(self):
        """把当前九格草稿（尚未保存）转成 NotesWorkspace 共用 7K 预览用的形状+配色描述。"""
        controls = self._controls()
        try:
            ow_pct = self._outline_pct_value()
        except Exception:
            ow_pct = 0.0
        palette = {"colors": ns._palette_colors_from_controls(controls),
                   "outline": ns.norm_hex_rgb(self.outline_color, ns.OUTLINE_DEFAULT)}
        tap = ns._tap_desc_from_controls("Custom preview Tap", controls, ow_pct, False)
        ln = ns._ln_desc_from_controls("Custom preview LN", controls, self.ln_base.get() or "LN- square",
                                       True, ow_pct)
        return {"tap": tap, "ln": ln, "palette": palette}

    def load_palette(self, palette):
        """把配色文件的 9 槽颜色/不透明度 + 共享描边色/描边宽度载入现有九格控件（唯一的配色编辑器）。"""
        if self.tw is None:
            return
        try:
            self.tw._note_commit(refresh_hint=False)
            colors = palette.get("colors") or {}
            for typ in ("1", "2", "S"):
                for suffix in ("", "H", "L"):
                    slot = typ + suffix
                    p = self.tw._note_controls.get(slot)
                    if not isinstance(p, dict):
                        continue
                    r, g, b, a = ns.parse_rgba(colors.get(slot, "#ffffffff"))
                    p["color"] = "#%02x%02x%02x" % (r, g, b)
                    p["opacity"] = round(a * 100.0 / 255.0, 2)
            self.outline_color = ns.norm_hex_rgb(palette.get("outline"), ns.OUTLINE_DEFAULT)
            self._set_outline_hex(self.outline_color)
            self.tw._note_sync_widgets()
            self.tw._note_mark_cells()
            # 放在 _note_sync_widgets 之后：设置 outline_pct 会即时触发预览，而预览会 commit 当前格控件
            self.outline_pct.set("%g" % float(ns.norm_outline_pct(palette.get("outline_pct"))))
            self._refresh_preview()
        except Exception:
            pass

    def refresh_edit_palette_choices(self):
        if not hasattr(self, "palette_edit_cb"):
            return
        st = ns.load_state(self.app.output_root)
        pals = ns.all_palettes(st)
        names = [p["name"] for p in pals]
        self.palette_edit_cb.configure(values=[self._edit_placeholder] + names)
        current = self.edit_palette_var.get()
        if current != self._edit_placeholder and current not in names:
            self.edit_palette_var.set(self._edit_placeholder)
            self.edit_palette_id = None
        if self.edit_palette_id and not ns.palette_by_id(st, self.edit_palette_id):
            self.edit_palette_id = None
            self.edit_palette_var.set(self._edit_placeholder)

    def _on_edit_palette_select(self, _event=None):
        name = self.edit_palette_var.get()
        if not name or name == self._edit_placeholder:
            self.edit_palette_id = None
            return
        st = ns.load_state(self.app.output_root)
        pal = next((p for p in ns.all_palettes(st) if p["name"] == name), None)
        if pal is None:
            self.edit_palette_id = None
            return
        self.load_palette(pal)
        if pal.get("builtin"):
            self.edit_palette_id = None
            self.app.set_status(_tr("已载入内置配色「%s」；修改后点「保存配色」会创建新的自定义配色。",
                                    "Loaded built-in palette “%s”; Save palette will create a new custom palette.") % pal["name"])
        else:
            self.edit_palette_id = pal["id"]
            self.app.set_status(_tr("已载入配色「%s」；修改后点「保存配色」会更新这个配色。回预设页点「应用配色」后写入贴图。",
                                    "Loaded palette “%s”; Save palette updates this palette. Use Apply palette on Preset Note schemes to write it to the skin.") % pal["name"])

    def _ask_name(self, title, default):
        return simpledialog.askstring(title, _tr("给这个项目起个英文名字：", "Enter an English name:"),
                                      initialvalue=default, parent=self)

    def _run_import(self, tag, label, fn):
        root = self.app.output_root
        from data import note_custom as _nc
        from data import tweaks as _tw
        result = None
        try:
            with self.app.change(tag, label):
                if _nc.has_custom(root):
                    _nc.revert_all(root)
                result = fn(root)
                # keep draft controls but clear the "applied" marks
                if self.tw is not None:
                    self.tw._note_applied = set()
                    self.tw._note_applied_params = {}
                    try:
                        self.tw._note_mark_cells()
                    except Exception:
                        pass
        except Exception as e:
            messagebox.showerror(_tr("导入失败", "Import failed"), str(e))
            return None
        notes = getattr(self.app, "tab_notes", None)
        if notes is not None:
            try:
                notes.refresh_all()
            except Exception:
                pass
        return result

    def import_shape(self, kind="tap"):
        if kind not in ("tap", "ln"):
            kind = "tap"
        try:
            controls = self._controls(); op = self._outline_pct_value()
        except Exception as e:
            messagebox.showwarning(_tr("Note 设计", "Note designer"), str(e)); return
        if kind == "tap":
            title = _tr("保存为 Tap 形状", "Save as Tap shape"); default = "My Tap Shape"
        else:
            title = _tr("保存为 LN 形状", "Save as LN shape"); default = "My LN Shape"
        name = self._ask_name(title, default)
        if not name:
            return
        base = self.ln_base.get() or "LN- square"
        include_head = bool(self.save_h_ln.get())
        if kind == "tap":
            label = _tr("保存 Tap 形状：%s", "Save Tap shape: %s") % name
            fn = lambda root: ns.shape_from_tap_design(root, name, controls, outline_pct=op)
        else:
            label = _tr("保存 LN 形状：%s", "Save LN shape: %s") % name
            fn = lambda root: ns.shape_from_ln_design(root, name, controls, base_ln=base,
                                                       include_head=include_head, outline_pct=op)
        res = self._run_import("note_studio.import_shape", label, fn)
        if res:
            try:
                nt = getattr(getattr(self.app, "tab_notes", None), "notes", None)
                if nt is not None:
                    if kind == "tap":
                        nt.tap_choice = ("shape", res["name"])
                    else:
                        nt.ln_choice = ("shape", res["name"])
                    nt._active_shape = kind
                    nt.refresh_all()
            except Exception:
                pass
            if kind == "tap":
                self.app.set_status(_tr("已保存 Tap 形状：%s（含 Tap T + H 几何；LN 身体未保存）",
                                        "Saved Tap shape: %s (Tap T + H geometry; LN bodies not saved)") % res["name"])
            elif include_head:
                self.app.set_status(_tr("已保存 LN 形状：%s（底型 %s，已勾选；Note H 一并存入 LN）",
                                        "Saved LN shape: %s (base %s; Note H saved into LN as requested)") % (res["name"], base))
            else:
                self.app.set_status(_tr("已保存 LN 形状：%s（底型 %s；Note H 未存入，仍用当前 Tap 形状的 H）",
                                        "Saved LN shape: %s (base %s; Note H not saved — the applied Tap shape's H is used)") % (res["name"], base))

    def import_palette(self):
        try:
            controls = self._controls(); op = self._outline_pct_value()
        except Exception as e:
            messagebox.showwarning(_tr("Note 设计", "Note designer"), str(e)); return
        root = self.app.output_root
        outline = self.outline_color
        editing_id = self.edit_palette_id
        if editing_id:
            pal = ns.palette_by_id(ns.load_state(root), editing_id)
            if pal and not pal.get("builtin"):
                name = pal["name"]
                colors = ns._palette_colors_from_controls(controls)
                res = self._run_import("note_studio.update_palette",
                                       _tr("更新配色：%s", "Update palette: %s") % name,
                                       lambda root: ns.update_custom_palette(root, editing_id, colors,
                                                                              outline=outline, outline_pct=op))
                if res:
                    try:
                        nt = getattr(getattr(self.app, "tab_notes", None), "notes", None)
                        if nt is not None:
                            nt._select_palette(res["id"])
                    except Exception:
                        pass
                    self.edit_palette_id = res["id"]
                    self.edit_palette_var.set(res["name"])
                    self.refresh_edit_palette_choices()
                    self.app.set_status(_tr("已更新配色：%s（原记录已更新；回预设页点「应用配色」应用到贴图）",
                                            "Updated palette: %s (saved in place; use Apply palette on Preset Note schemes to apply it)") % res["name"])
                return
            self.edit_palette_id = None
        name = self._ask_name(_tr("保存配色", "Save palette"), "My Palette")
        if not name:
            return
        res = self._run_import("note_studio.import_palette", _tr("保存配色：%s", "Save palette: %s") % name,
                               lambda root: ns.palette_from_design(root, name, controls, outline=outline,
                                                                    outline_pct=op))
        if res:
            try:
                nt = getattr(getattr(self.app, "tab_notes", None), "notes", None)
                if nt is not None:
                    nt._select_palette(res["id"])
            except Exception:
                pass
            self.edit_palette_id = None
            self.edit_palette_var.set(self._edit_placeholder)
            self.refresh_edit_palette_choices()
            self.app.set_status(_tr("已保存配色：%s（新配色）", "Saved palette: %s (new palette)") % res["name"])
