# -*- coding: utf-8 -*-
"""Note 设计（原「贴图调整 → 自定义 Note」搬到一级页）+ 导入为形状/配色/方案。

旧 TweaksTab 的九格控件由 App 传入 note_parent 复用（见 TweaksTab(..., note_parent=...)）；
本页在它上方提供共享描边（宽度% / 颜色）、LN 底形、是否含 H，以及导入按钮。
"""
import math
import os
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
        self.ln_base = tk.StringVar(value="LN- square")
        self.include_head = tk.BooleanVar(value=False)

        tk.Label(self, text=_tr("自定义 Note 方案", "Custom Note schemes"),
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        tk.Label(self, text=_tr(
            "这里用来改配色、捏新形状/描边，或把当前九格设计保存为配色、形状或方案。"
            " 「预设 Note 方案」里的「编辑当前配色…」和「新建配色…」都会把颜色/不透明度/描边载入这套九格控件，这里是唯一的配色编辑器。"
            " Tap / H 的描边从最外缘向内腐蚀（最短边百分比，仅 Tap 与 H；L 不描边），颜色跟随配色的共享描边色。",
            "Edit colours here, shape outlines, or save this nine-cell design as a palette, shape or scheme. "
            "“Edit current palette…” and “New palette…” on Preset Note schemes both load colours, opacity and outline into these "
            "nine-cell controls — this is the only palette editor. The outline erodes inward from the outermost edge (percentage of the shortest "
            "side, Tap/H only; L has none) and uses the palette's shared outline colour."),
            justify="left", wraplength=650, fg="#555").pack(anchor="w", padx=12)

        bar = tk.Frame(self)
        bar.pack(fill="x", padx=12, pady=(4, 2))
        tk.Label(bar, text=_tr("描边宽度（最短边 %）：", "Outline width (% of shortest side):")).pack(side="left")
        tk.Entry(bar, textvariable=self.outline_pct, width=6).pack(side="left", padx=(2, 8))
        tk.Label(bar, text=_tr("0 = 关闭；范围 0–45", "0 = off; range 0–45"), fg="#666", font=("Segoe UI", 8)).pack(side="left", padx=(0, 10))
        self.outline_btn = tk.Button(bar, text=self.outline_color, width=9, command=self._pick_outline,
                                     bg=self.outline_color, fg="#111111")
        self.outline_btn.pack(side="left", padx=(0, 10))
        tk.Label(bar, text=_tr("共享描边色（配色里保存）", "shared outline colour (stored in palette)"),
                 fg="#666", font=("Segoe UI", 8)).pack(side="left", padx=(0, 12))
        bar2 = tk.Frame(self)
        bar2.pack(fill="x", padx=12, pady=(0, 2))
        tk.Label(bar2, text=_tr("LN 底形：", "LN base shape:")).pack(side="left")
        ttk.Combobox(bar2, textvariable=self.ln_base, values=ns.LN_BASE_CHOICES, width=16,
                     state="readonly").pack(side="left", padx=(2, 8))
        tk.Checkbutton(bar2, text=_tr("导入 LN 形状时包含 H", "Include H in imported LN shape"),
                       variable=self.include_head).pack(side="left")

        imp = tk.Frame(self)
        imp.pack(fill="x", padx=12, pady=(2, 4))
        save = tk.Menubutton(imp, text=_tr("保存当前设计为… ▾", "Save current design as… ▾"),
                             relief="raised", bg="#2e7d32", fg="white", activebackground="#1b5e20",
                             activeforeground="white", padx=8, pady=2)
        sm = tk.Menu(save, tearoff=0)
        sm.add_command(label=_tr("保存为配色…（9 色 + 描边，可复用在任意形状上）",
                                 "Save as palette… (9 colours + outline, reusable with any shape)"),
                       command=self.import_palette)
        sm.add_command(label=_tr("保存为 Tap 形状…（只保存轮廓/几何）",
                                 "Save as Tap shape… (silhouette/geometry only)"),
                       command=self.import_tap_shape)
        sm.add_command(label=_tr("保存为 LN 形状…（只保存轮廓/几何）",
                                 "Save as LN shape… (silhouette/geometry only)"),
                       command=self.import_ln_shape)
        sm.add_separator()
        sm.add_command(label=_tr("保存为方案…（直用：固定当前形状 + 配色）",
                                 "Save as scheme… (ready to use: fixes current shape + palette)"),
                       command=self.import_common_scheme)
        sm.add_command(label=_tr("保存为专用方案…（固定彩色位图，不能被配色改）",
                                 "Save as special scheme… (fixed bitmap artwork, palette cannot recolour it)"),
                       command=self.import_fixed_scheme)
        save.configure(menu=sm)
        save.pack(side="left")
        tk.Label(imp, text=_tr(
            "形状与配色可分别保存、以后自由搭配；方案 = 当前形状 + 当前配色的快照。"
            " 只保存形状/配色时，记得回左侧「预设 Note 方案」点「生成并应用」。",
            "Shape and palette can be saved separately and mixed later; a scheme = snapshot of the current shape + "
            "palette. After saving only a shape or palette, go back to the Notes sub-tab and click Generate & apply."),
                 fg="#666", font=("Segoe UI", 8), justify="left", wraplength=440).pack(side="left", padx=(10, 0))

        self.note_host = tk.Frame(self)
        self.note_host.pack(fill="both", expand=True, padx=2, pady=(0, 4))

    def attach(self, tw):
        self.tw = tw
        self.outline_pct.trace_add("write", lambda *_: self._refresh_preview())
        self.ln_base.trace_add("write", lambda *_: self._refresh_preview())
        self.include_head.trace_add("write", lambda *_: self._refresh_preview())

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
            self.outline_btn.configure(text=self.outline_color, bg=self.outline_color)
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
                                       bool(self.include_head.get()), ow_pct)
        return {"tap": tap, "ln": ln, "palette": palette}

    def load_palette(self, palette):
        """把配色文件的 9 槽颜色/不透明度 + 共享描边色载入现有九格控件（唯一的配色编辑器）。"""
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
            self.outline_btn.configure(text=self.outline_color, bg=self.outline_color)
            self.tw._note_sync_widgets()
            self.tw._note_mark_cells()
            self._refresh_preview()
        except Exception:
            pass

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

    def import_tap_shape(self):
        try:
            controls = self._controls(); op = self._outline_pct_value()
        except Exception as e:
            messagebox.showwarning(_tr("Note 设计", "Note designer"), str(e)); return
        name = self._ask_name(_tr("导入为 Tap 形状", "Import as Tap shape"), "My Tap")
        if not name:
            return
        res = self._run_import("note_studio.import_shape", _tr("导入 Tap 形状：%s", "Import Tap shape: %s") % name,
                               lambda root: ns.shape_from_tap_design(root, name, controls, op))
        if res:
            self.app.set_status(_tr("已导入 Tap 形状：%s", "Imported Tap shape: %s") % res["name"])

    def import_ln_shape(self):
        try:
            controls = self._controls(); op = self._outline_pct_value()
        except Exception as e:
            messagebox.showwarning(_tr("Note 设计", "Note designer"), str(e)); return
        name = self._ask_name(_tr("导入为 LN 形状", "Import as LN shape"), "My LN")
        if not name:
            return
        base = self.ln_base.get(); inc = bool(self.include_head.get())
        res = self._run_import("note_studio.import_shape", _tr("导入 LN 形状：%s", "Import LN shape: %s") % name,
                               lambda root: ns.shape_from_ln_design(root, name, controls, base_ln=base,
                                                                      include_head=inc, outline_pct=op))
        if res:
            self.app.set_status(_tr("已导入 LN 形状：%s（底形 %s）", "Imported LN shape: %s (base %s)") % (res["name"], base))

    def import_palette(self):
        try:
            controls = self._controls()
        except Exception as e:
            messagebox.showwarning(_tr("Note 设计", "Note designer"), str(e)); return
        name = self._ask_name(_tr("导入为配色", "Import as palette"), "My Palette")
        if not name:
            return
        outline = self.outline_color
        res = self._run_import("note_studio.import_palette", _tr("导入配色：%s", "Import palette: %s") % name,
                               lambda root: ns.palette_from_design(root, name, controls, outline=outline))
        if res:
            try:
                nt = getattr(getattr(self.app, "tab_notes", None), "notes", None)
                if nt is not None:
                    nt._select_palette(res["id"])
            except Exception:
                pass
            self.app.set_status(_tr("已导入配色：%s", "Imported palette: %s") % res["name"])

    def _build_common(self, root, base_name, controls, op):
        from data import note_studio as ns_
        tap_name = base_name + " Tap"
        ln_name = base_name + " LN"
        pal_name = base_name + " Palette"
        tap = ns_.shape_from_tap_design(root, tap_name, controls, op)
        ln = ns_.shape_from_ln_design(root, ln_name, controls, base_ln=self.ln_base.get(),
                                     include_head=bool(self.include_head.get()), outline_pct=op)
        pal = ns_.palette_from_design(root, pal_name, controls, outline=self.outline_color)
        sch = ns_.generate_schemes(root, tap_shape=tap["name"], ln_shape=ln["name"],
                                   palette_id=pal["id"], tap=True, ln=True,
                                   names={"tap": base_name + " - Tap", "ln": base_name + " - LN"})
        return sch

    def import_common_scheme(self):
        try:
            controls = self._controls(); op = self._outline_pct_value()
        except Exception as e:
            messagebox.showwarning(_tr("Note 设计", "Note designer"), str(e)); return
        base_name = self._ask_name(_tr("导入为通用方案", "Import as general scheme"), "My Scheme")
        if not base_name:
            return
        base_name = base_name.strip()
        res = self._run_import("note_studio.import_scheme", _tr("导入通用方案：%s", "Import general scheme: %s") % base_name,
                               lambda root: self._build_common(root, base_name, controls, op))
        if res:
            self.app.set_status(_tr("已导入通用方案：%s（Tap / LN 快照；形状与配色也已加入库）",
                                    "Imported general scheme: %s (Tap/LN snapshots; shapes & palette added to libraries)") % base_name)

    def import_fixed_scheme(self):
        try:
            controls = self._controls(); op = self._outline_pct_value()
        except Exception as e:
            messagebox.showwarning(_tr("Note 设计", "Note designer"), str(e)); return
        name = self._ask_name(_tr("导入为专用方案", "Import as special scheme"), "My Special")
        if not name:
            return
        base = self.ln_base.get(); inc = bool(self.include_head.get()); outline = self.outline_color
        res = self._run_import("note_studio.import_special", _tr("导入专用方案：%s", "Import special scheme: %s") % name,
                               lambda root: ns.save_fixed_from_design(root, name, controls, base_ln=base,
                                                                      include_head=inc, outline_pct=op,
                                                                      outline_color=outline))
        if res:
            self.app.set_status(_tr("已导入专用方案：%s（固定彩色位图，不可被配色覆盖）",
                                    "Imported special scheme: %s (fixed bitmap; palette cannot recolour it)") % res["name"])
