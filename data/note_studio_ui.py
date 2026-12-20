# -*- coding: utf-8 -*-
"""Notes 页（新模型）：快捷配色栏 / 扁平 Tap+LN 形状 / 共用 7K 大预览 / 方案 / 专用方案。"""
import json
import os
import shutil
import tempfile
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox, simpledialog

from data.i18n import get_lang
from data import note_studio as ns

BG_DARK = "#181a20"


def _tr(zh, en):
    return zh if get_lang() == "zh" else en


def _contrast_fg(hex_rgb):
    h = ns.norm_hex_rgb(hex_rgb)
    r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
    return "#111111" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"


class PaletteEditor(tk.Toplevel):
    """配色编辑器：3×3 本体色（颜色 + 不透明度）+ 共享描边色 + 命名。"""

    def __init__(self, parent, palette=None, on_save=None):
        super().__init__(parent)
        self.title(_tr("配色编辑器", "Palette editor"))
        self.resizable(False, False)
        self.transient(parent)
        self.on_save = on_save
        self.colors = {}
        self._color_btns = {}
        self._alpha_vars = {}
        pal = palette or {"name": "", "colors": {}, "outline": "#ffffff"}
        self.name_var = tk.StringVar(value=pal.get("name", "") if palette else _tr("我的配色", "My palette"))
        self.outline = ns.norm_hex_rgb(pal.get("outline"), "#ffffff")
        for k in ns.COLOR_KEYS:
            self.colors[k] = ns.norm_hex_rgba((pal.get("colors") or {}).get(k), "#ffffffff")

        top = tk.Frame(self)
        top.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(top, text=_tr("名称：", "Name:")).pack(side="left")
        tk.Entry(top, textvariable=self.name_var, width=28).pack(side="left", padx=(4, 0))

        grid = tk.Frame(self)
        grid.pack(padx=12, pady=6)
        tk.Label(grid, text="", width=8).grid(row=0, column=0)
        for ci, lab in enumerate(("Note 1", "Note 2", "Note S")):
            tk.Label(grid, text=lab, font=("Segoe UI", 9, "bold")).grid(row=0, column=ci + 1, padx=3, pady=2)
        row_labels = (_tr("Tap 本体", "Tap body"), _tr("面条头 H", "LN head H"), _tr("面条身体 L", "LN body L"))
        for ri, targets in enumerate((("1", "2", "S"), ("1H", "2H", "SH"), ("1L", "2L", "SL"))):
            tk.Label(grid, text=row_labels[ri], anchor="w").grid(row=ri + 1, column=0, sticky="w", padx=(0, 4), pady=3)
            for ci, key in enumerate(targets):
                cell = tk.Frame(grid)
                cell.grid(row=ri + 1, column=ci + 1, padx=3, pady=3, sticky="w")
                b = tk.Button(cell, width=7, text="     ", command=lambda k=key: self._pick_color(k))
                b.pack(side="left")
                self._color_btns[key] = b
                alpha_var = tk.StringVar(value="%d" % round(ns.parse_rgba(self.colors[key])[3] * 100.0 / 255.0))
                e = tk.Entry(cell, textvariable=alpha_var, width=4)
                e.pack(side="left", padx=(3, 0))
                tk.Label(cell, text="%").pack(side="left")
                self._alpha_vars[key] = alpha_var
                alpha_var.trace_add("write", lambda *_a, k=key: self._on_alpha(k))

        orow = tk.Frame(self)
        orow.pack(fill="x", padx=12, pady=(2, 4))
        tk.Label(orow, text=_tr("共享描边色：", "Shared outline colour:")).pack(side="left")
        self.outline_btn = tk.Button(orow, width=9, text=self.outline, command=self._pick_outline)
        self.outline_btn.pack(side="left", padx=(4, 0))
        tk.Label(orow, text=_tr("（默认纯白；描边宽度在 Note 设计器里设置）", "(default white; width is set in Note designer)"),
                 fg="#666", font=("Segoe UI", 8)).pack(side="left", padx=(8, 0))

        bar = tk.Frame(self)
        bar.pack(fill="x", padx=12, pady=(4, 10))
        tk.Button(bar, text=_tr("保存配色", "Save palette"), command=self._save,
                  bg="#2e7d32", fg="white", padx=10).pack(side="right")
        tk.Button(bar, text=_tr("取消", "Cancel"), command=self.destroy).pack(side="right", padx=(0, 6))
        self._refresh_swatches()
        self.grab_set()

    def _refresh_swatches(self):
        for k in ns.COLOR_KEYS:
            r, g, b, a = ns.parse_rgba(self.colors[k])
            hexrgb = "#%02x%02x%02x" % (r, g, b)
            self._color_btns[k].configure(bg=hexrgb, activebackground=hexrgb, fg=_contrast_fg(hexrgb),
                                          text=self.colors[k][:7])
        self.outline_btn.configure(bg=self.outline, activebackground=self.outline,
                                   fg=_contrast_fg(self.outline), text=self.outline)

    def _on_alpha(self, key):
        try:
            v = max(0.0, min(100.0, float(self._alpha_vars[key].get())))
        except Exception:
            return
        r, g, b, _a = ns.parse_rgba(self.colors[key])
        aa = int(round(v * 255.0 / 100.0))
        self.colors[key] = "#%02x%02x%02x%02x" % (r, g, b, aa)

    def _pick_color(self, key):
        r, g, b, a = ns.parse_rgba(self.colors[key])
        res = colorchooser.askcolor(color="#%02x%02x%02x" % (r, g, b), parent=self,
                                    title=_tr("选择颜色", "Choose colour"))
        if res and res[0]:
            rr, gg, bb = [int(round(x)) for x in res[0]]
            self.colors[key] = "#%02x%02x%02x%02x" % (rr, gg, bb, a)
            self._refresh_swatches()

    def _pick_outline(self):
        res = colorchooser.askcolor(color=self.outline, parent=self,
                                    title=_tr("选择共享描边色", "Choose shared outline colour"))
        if res and res[0]:
            rr, gg, bb = [int(round(x)) for x in res[0]]
            self.outline = "#%02x%02x%02x" % (rr, gg, bb)
            self._refresh_swatches()

    def _save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showinfo(self.title(), _tr("请填写配色名称。", "Please enter a palette name."), parent=self)
            return
        for k in ns.COLOR_KEYS:
            self._on_alpha(k)
        if self.on_save:
            self.on_save(name, dict(self.colors), self.outline)
        self.destroy()


class NotesTab(ttk.Frame):
    """Notes：快捷配色（=配色文件库）+ 扁平 Tap/LN 形状 + 我的方案 + 专用方案 + 共用 7K 大预览。"""

    def __init__(self, parent, model, app):
        super().__init__(parent)
        self.model = model
        self.app = app
        self._busy = True
        self._initialized = False
        self._prev_applied = {}
        self._notes_dirty = False
        self._preview_dir = tempfile.mkdtemp(prefix="ns-notes-prev-")
        self._preview_cache = {}
        self._preview_ini = None
        self._preview_keys = 7
        self._active_shape = "tap"
        self.palette_id = "pastel"
        self.tap_choice = ("shape", "Tap- bold")
        self.ln_choice = ("shape", "LN- nail")
        self.fixed_id = None
        self._tap_schemes = []
        self._ln_schemes = []
        self._tap_shapes = []
        self._ln_shapes = []
        self._palettes = []
        self._fixed = []
        self._swatch_labels = {}

        tk.Label(self, text=_tr("音符 Notes（Tap + Long）", "Notes (Tap + Long)"),
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=12, pady=(6, 0))
        tk.Label(self, text=_tr(
            "配色管颜色（9 格 RGBA + 描边色）；形状管轮廓；方案 = 当前形状 + 当前配色的快照。"
            " 保存成方案后，再改配色或形状都不会影响已有方案。",
            "Palette = colours (9 RGBA slots + outline); shape = silhouette; a scheme = a snapshot of the current "
            "shape + palette. Later palette or shape edits never change an existing scheme."),
            fg="#555", justify="left", wraplength=1150).pack(anchor="w", padx=12, pady=(1, 0))

        # -- 快捷配色（同时作用于 Tap + LN） -- #
        qf = tk.LabelFrame(self, text=_tr("快捷配色（同时作用于 Tap + LN；点卡片只换颜色，不改形状）",
                                          "Quick palettes (for Tap + LN; clicking a card changes colour only, not shape)"))
        qf.pack(fill="x", padx=12, pady=(4, 4))
        self._quick_row = tk.Frame(qf)
        self._quick_row.pack(fill="x", padx=6, pady=(4, 2))
        self._quick_btns = []
        tools = tk.Frame(qf)
        tools.pack(fill="x", padx=6, pady=(0, 4))
        tk.Button(tools, text=_tr("编辑当前配色…（9 色 + 描边）", "Edit current palette… (9 colours + outline)"),
                  command=self.edit_current_palette, bg="#1565c0", fg="white").pack(side="left")
        tk.Button(tools, text=_tr("新建配色…", "New palette…"), command=self.new_palette).pack(side="left", padx=(4, 0))
        more = tk.Menubutton(tools, text=_tr("更多配色… ▾", "More palette actions… ▾"), relief="raised")
        mm = tk.Menu(more, tearoff=0)
        mm.add_command(label=_tr("导入配色 JSON…", "Import palette JSON…"), command=self.import_palette)
        mm.add_command(label=_tr("导出当前配色 JSON…", "Export current palette JSON…"), command=self.export_current_palette)
        mm.add_command(label=_tr("删除当前配色…", "Delete current palette…"), command=self.delete_current_palette)
        more.configure(menu=mm)
        more.pack(side="left", padx=(4, 0))
        self.hint_var = tk.StringVar(value="")
        tk.Label(tools, textvariable=self.hint_var, fg="#a15c00").pack(side="left", padx=(10, 0))

        body = tk.Frame(self)
        body.pack(fill="both", expand=True, padx=12, pady=(2, 2))

        # -- Tap 形状 / Tap 方案 -- #
        lf_tap = tk.LabelFrame(body, text=_tr("Tap 形状（只含轮廓）", "Tap shapes (silhouette only)"))
        lf_tap.pack(side="left", fill="y", padx=(0, 6))
        self.tap_lb = tk.Listbox(lf_tap, width=25, height=7, exportselection=False)
        self.tap_lb.pack(fill="x", padx=4, pady=(4, 0))
        self.tap_lb.bind("<<ListboxSelect>>", lambda e: self._on_shape_select("tap"))
        row = tk.Frame(lf_tap); row.pack(fill="x", padx=4, pady=(3, 1))
        tk.Button(row, text=_tr("保存为 Tap 方案", "Save Tap scheme"), command=self.save_tap_scheme).pack(side="left")
        tk.Button(row, text=_tr("应用 Tap 方案", "Apply Tap scheme"), command=self.apply_tap_scheme,
                  bg="#1565c0", fg="white").pack(side="right")
        tk.Label(lf_tap, text=_tr("我的 Tap 方案（形状 + 配色快照）", "My Tap schemes (shape + palette snapshot)"),
                 font=("Segoe UI", 8), fg="#555").pack(anchor="w", padx=4, pady=(4, 0))
        self.tap_schemes_lb = tk.Listbox(lf_tap, width=25, height=4, exportselection=False)
        self.tap_schemes_lb.pack(fill="x", padx=4)
        self.tap_schemes_lb.bind("<<ListboxSelect>>", lambda e: self._on_scheme_select("tap"))

        # -- LN 形状 / LN 方案 -- #
        lf_ln = tk.LabelFrame(body, text=_tr("LN 形状（只含轮廓）", "LN shapes (silhouette only)"))
        lf_ln.pack(side="left", fill="y", padx=(0, 6))
        self.ln_lb = tk.Listbox(lf_ln, width=25, height=7, exportselection=False)
        self.ln_lb.pack(fill="x", padx=4, pady=(4, 0))
        self.ln_lb.bind("<<ListboxSelect>>", lambda e: self._on_shape_select("ln"))
        row = tk.Frame(lf_ln); row.pack(fill="x", padx=4, pady=(3, 1))
        tk.Button(row, text=_tr("保存为 LN 方案", "Save LN scheme"), command=self.save_ln_scheme).pack(side="left")
        tk.Button(row, text=_tr("应用 LN 方案", "Apply LN scheme"), command=self.apply_ln_scheme,
                  bg="#6a1b9a", fg="white").pack(side="right")
        tk.Label(lf_ln, text=_tr("我的 LN 方案（形状 + 配色快照）", "My LN schemes (shape + palette snapshot)"),
                 font=("Segoe UI", 8), fg="#555").pack(anchor="w", padx=4, pady=(4, 0))
        self.ln_schemes_lb = tk.Listbox(lf_ln, width=25, height=4, exportselection=False)
        self.ln_schemes_lb.pack(fill="x", padx=4)
        self.ln_schemes_lb.bind("<<ListboxSelect>>", lambda e: self._on_scheme_select("ln"))

        actions = tk.Frame(body)
        actions.pack(side="left", fill="y", padx=(0, 6))
        tk.Button(actions, text=_tr("生成并应用\n（Tap + LN）", "Generate &\napply (Tap + LN)"),
                  command=self.generate_and_apply, bg="#2e7d32", fg="white",
                  font=("Segoe UI", 9, "bold"), width=13, height=3).pack(anchor="n", pady=(6, 6))
        tk.Button(actions, text=_tr("删除选中方案…", "Delete selected scheme…"),
                  command=self.delete_selected_scheme, width=13).pack(anchor="n", pady=(0, 6))
        tk.Button(actions, text=_tr("删除选中形状…", "Delete selected shape…"),
                  command=self.delete_selected_shape, width=13).pack(anchor="n", pady=(0, 6))
        tk.Button(actions, text=_tr("刷新", "Refresh"), command=self.refresh_all, width=13).pack(anchor="n", pady=(0, 6))
        self.scheme_info = tk.StringVar(value="")
        tk.Label(actions, textvariable=self.scheme_info, wraplength=100, justify="left", fg="#555",
                 font=("Segoe UI", 8)).pack(anchor="n", padx=2)

        # -- 大预览（7K，共用） -- #
        rf = tk.LabelFrame(body, text=_tr("大预览（7K，共用；只预览，不写盘）", "Big preview (7K, shared; preview only)"))
        rf.pack(side="left", fill="both", expand=True)
        self.preview_canvas = tk.Canvas(rf, bg="#16181f", highlightthickness=0, width=520, height=430)
        self.preview_canvas.pack(fill="both", expand=True, padx=4, pady=(4, 0))
        self.preview_canvas.bind("<Configure>", lambda e: self._schedule_preview())
        self.swatch_frame = tk.Frame(rf)
        self.swatch_frame.pack(fill="x", padx=4, pady=(3, 4))
        for k in ns.COLOR_KEYS:
            lab = tk.Label(self.swatch_frame, text=k, width=5, font=("Segoe UI", 8, "bold"), relief="ridge", bd=1)
            lab.pack(side="left", padx=1)
            self._swatch_labels[k] = lab

        # -- 专用方案（不可改配色） -- #
        sf = tk.LabelFrame(self, text=_tr("专用方案（不可改配色，自带完整形状+颜色）",
                                          "Special schemes (fixed artwork; palette does not apply)"))
        sf.pack(fill="x", padx=12, pady=(2, 6))
        self.fixed_var = tk.StringVar(value="")
        self.fixed_cb = ttk.Combobox(sf, textvariable=self.fixed_var, state="readonly", width=28)
        self.fixed_cb.pack(side="left", padx=6, pady=4)
        self.fixed_cb.bind("<<ComboboxSelected>>", lambda e: self._on_fixed_select())
        tk.Button(sf, text=_tr("预览专用方案", "Preview special"), command=self.preview_fixed).pack(side="left", padx=(4, 0))
        tk.Button(sf, text=_tr("应用专用方案", "Apply special"), command=self.apply_fixed,
                  bg="#ef6c00", fg="white").pack(side="left", padx=(4, 0))
        tk.Button(sf, text=_tr("导入外部专用方案…", "Import external special…"),
                  command=self.import_external_special).pack(side="left", padx=(4, 0))
        tk.Label(sf, text=_tr("🔒 O2jam 等固定美术：不参与快捷配色 / 描边 / 形状替换",
                              "🔒 O2jam etc.: fixed bitmap art; not recoloured by palettes"),
                 fg="#666", font=("Segoe UI", 8)).pack(side="left", padx=(10, 0))

        self._busy = False
        self.refresh_all()

    # ------------------------------------------------------------------ #
    # 列表 / 选择
    # ------------------------------------------------------------------ #
    def refresh_lists(self, restore_palette=False):
        """兼容旧 App.sync_all_tabs 的调用名。"""
        return self.refresh_all()

    def _state(self):
        return ns.load_state(self.app.output_root)

    def refresh_all(self):
        if not self.winfo_exists():
            return
        self._busy = True
        try:
            first = not self._initialized
            st = self._state()
            self._palettes = ns.all_palettes(st)
            self._tap_shapes = ns.all_tap_shapes(st)
            self._ln_shapes = ns.all_ln_shapes(st)
            self._tap_schemes = [s for s in st.get("schemes", []) if s.get("kind") == "tap"]
            self._ln_schemes = [s for s in st.get("schemes", []) if s.get("kind") == "ln"]
            self._fixed = ns.all_fixed_schemes(st)
            applied = st.get("applied") or {}
            # 仅首次加载时定位到实际应用状态；之后刷新（保存配色/改库等）不得覆盖用户正在预览的候选
            fixed_ids = {f["id"] for f in self._fixed}
            applied_fixed = next((fid for fid in (applied.get("tap"), applied.get("ln")) if fid in fixed_ids), None)
            if first:
                self.fixed_id = applied_fixed
                if applied_fixed:
                    f = next((x for x in self._fixed if x["id"] == applied_fixed), None)
                    self.fixed_var.set(f["name"] if f else "")
                else:
                    if applied.get("tap") and any(s["id"] == applied.get("tap") for s in self._tap_schemes):
                        self.tap_choice = ("scheme", applied.get("tap"))
                    if applied.get("ln") and any(s["id"] == applied.get("ln") for s in self._ln_schemes):
                        self.ln_choice = ("scheme", applied.get("ln"))
            else:
                if self.fixed_id and self.fixed_id not in fixed_ids:
                    self.fixed_id = None
                    self.fixed_var.set("")
                if self.tap_choice[0] == "scheme" and not any(s["id"] == self.tap_choice[1] for s in self._tap_schemes):
                    self.tap_choice = ("shape", self._first_shape_name("tap"))
                if self.ln_choice[0] == "scheme" and not any(s["id"] == self.ln_choice[1] for s in self._ln_schemes):
                    self.ln_choice = ("shape", self._first_shape_name("ln"))
                # applied 被外部清掉（如应用旧格式预设）时，候选不再挂在原方案上
                prev = self._prev_applied or {}
                for side, attr in (("tap", "tap_choice"), ("ln", "ln_choice")):
                    if prev.get(side) and not applied.get(side):
                        choice = getattr(self, attr)
                        if choice[0] == "scheme":
                            nm = self._scheme_shape_name(choice[1], side)
                            if nm and ns.shape_by_name(st, nm, side):
                                setattr(self, attr, ("shape", nm))
                            else:
                                setattr(self, attr, ("shape", self._first_shape_name(side)))
                if (prev.get("tap") or prev.get("ln")) and not applied_fixed:
                    self.fixed_id = None
                    self.fixed_var.set("")
                if (prev.get("tap") or prev.get("ln")) and not (applied.get("tap") or applied.get("ln")):
                    # 旧格式预设/外部 ini 恢复：候选不是用户新选的 Notes，不该被预设捕获
                    self._notes_dirty = False
            if self.palette_id not in [p["id"] for p in self._palettes]:
                self.palette_id = self._palettes[0]["id"] if self._palettes else "pastel"
            self._rebuild_palette_cards()
            self._fill_shapes()
            self._fill_schemes()
            self._fill_fixed()
            self.tap_lb.selection_clear(0, tk.END)
            self.ln_lb.selection_clear(0, tk.END)
            for lb, shapes, choice in ((self.tap_lb, self._tap_shapes, self.tap_choice),
                                       (self.ln_lb, self._ln_shapes, self.ln_choice)):
                for i, s in enumerate(shapes):
                    if s["name"] == choice[1] or (choice[0] == "scheme" and s["name"] == self._scheme_shape_name(choice[1], s["kind"])):
                        lb.selection_set(i)
                        break
            self._select_choice_in_lb(self.tap_schemes_lb, self._tap_schemes, self.tap_choice)
            self._select_choice_in_lb(self.ln_schemes_lb, self._ln_schemes, self.ln_choice)
            self._initialized = True
            self._prev_applied = dict(applied)
        finally:
            self._busy = False
        self.refresh_preview()

    def _rebuild_palette_cards(self):
        for w in self._quick_btns:
            w.destroy()
        self._quick_btns = []
        for p in self._palettes:
            sel = (p["id"] == self.palette_id)
            edge = "#1565c0" if sel else "#c4c4c4"
            fill = "#1565c0" if sel else "#f2f2f2"
            fg = "#ffffff" if sel else "#111111"
            card = tk.Frame(self._quick_row, bg=edge, padx=2, pady=2)
            inner = tk.Frame(card, bg=fill)
            inner.pack(fill="both", expand=True)
            cv = tk.Canvas(inner, width=39, height=19, highlightthickness=0, bg=fill)
            cv.pack(side="left", padx=(4, 3), pady=3)
            # 色块直接从配色文件的 9 个槽读取并合成（不是硬编码卡片）
            for ri, row in enumerate((("1", "2", "S"), ("1H", "2H", "SH"), ("1L", "2L", "SL"))):
                for ci, k in enumerate(row):
                    r, g, b, a = ns.parse_rgba((p.get("colors") or {}).get(k, "#ffffffff"))
                    u = a / 255.0
                    rr = int(round(r * u + 242 * (1 - u))); gg = int(round(g * u + 242 * (1 - u))); bb = int(round(b * u + 242 * (1 - u)))
                    x = 1 + ci * 12; y = 1 + ri * 6
                    cv.create_rectangle(x, y, x + 12, y + 5, fill="#%02x%02x%02x" % (rr, gg, bb), outline="")
            lab = tk.Label(inner, text=p["name"], bg=fill, fg=fg,
                           font=("Segoe UI", 10, "bold" if sel else "normal"))
            lab.pack(side="left", padx=(0, 7), pady=3)
            for w in (card, inner, cv, lab):
                w.bind("<Button-1>", lambda e, pid=p["id"]: self._select_palette(pid))
            card.pack(side="left", padx=(0, 6), pady=1)
            self._quick_btns.append(card)
        if not self._palettes:
            tk.Label(self._quick_row, text=_tr("（暂无配色）", "(no palettes)")).pack(side="left")

    def _fill_shapes(self):
        self.tap_lb.delete(0, tk.END)
        for s in self._tap_shapes:
            self.tap_lb.insert(tk.END, s["name"])
        self.ln_lb.delete(0, tk.END)
        for s in self._ln_shapes:
            self.ln_lb.insert(tk.END, s["name"])

    def _fill_schemes(self):
        self.tap_schemes_lb.delete(0, tk.END)
        for s in self._tap_schemes:
            self.tap_schemes_lb.insert(tk.END, s["name"])
        self.ln_schemes_lb.delete(0, tk.END)
        for s in self._ln_schemes:
            self.ln_schemes_lb.insert(tk.END, s["name"])

    def _fill_fixed(self):
        vals = [f["name"] for f in self._fixed]
        self.fixed_cb.configure(values=vals)
        if self.fixed_id:
            f = next((x for x in self._fixed if x["id"] == self.fixed_id), None)
            self.fixed_var.set(f["name"] if f else "")
        elif vals:
            self.fixed_var.set("")

    def _scheme_shape_name(self, sid, kind):
        arr = self._tap_schemes if kind == "tap" else self._ln_schemes
        for s in arr:
            if s["id"] == sid:
                return (s.get("shape") or {}).get("name")
        return None

    def _select_choice_in_lb(self, lb, arr, choice):
        lb.selection_clear(0, tk.END)
        if choice[0] == "scheme":
            for i, s in enumerate(arr):
                if s["id"] == choice[1]:
                    lb.selection_set(i)
                    break

    def _select_palette(self, pid):
        if self._busy:
            return
        self._notes_dirty = True
        self.palette_id = pid
        self.fixed_id = None
        # 若当前选的是已保存方案，先回到其形状，再用新配色预览
        if self.tap_choice[0] == "scheme":
            nm = self._scheme_shape_name(self.tap_choice[1], "tap")
            if nm and ns.shape_by_name(self._state(), nm, "tap"):
                self.tap_choice = ("shape", nm)
        if self.ln_choice[0] == "scheme":
            nm = self._scheme_shape_name(self.ln_choice[1], "ln")
            if nm and ns.shape_by_name(self._state(), nm, "ln"):
                self.ln_choice = ("shape", nm)
        self._busy = True
        try:
            self._rebuild_palette_cards()
            self.tap_schemes_lb.selection_clear(0, tk.END)
            self.ln_schemes_lb.selection_clear(0, tk.END)
            self.tap_lb.selection_clear(0, tk.END); self.ln_lb.selection_clear(0, tk.END)
            for i, s in enumerate(self._tap_shapes):
                if s["name"] == self.tap_choice[1]:
                    self.tap_lb.selection_set(i); break
            for i, s in enumerate(self._ln_shapes):
                if s["name"] == self.ln_choice[1]:
                    self.ln_lb.selection_set(i); break
            self.fixed_var.set("")
        finally:
            self._busy = False
        self.refresh_preview()

    def _on_shape_select(self, which):
        if self._busy:
            return
        self._notes_dirty = True
        self._active_shape = which
        lb = self.tap_lb if which == "tap" else self.ln_lb
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        sel = lb.curselection()
        if not sel or sel[0] >= len(arr):
            return
        name = arr[sel[0]]["name"]
        if which == "tap":
            self.tap_choice = ("shape", name); self.tap_schemes_lb.selection_clear(0, tk.END)
        else:
            self.ln_choice = ("shape", name); self.ln_schemes_lb.selection_clear(0, tk.END)
        self.fixed_id = None
        self.fixed_var.set("")
        self.refresh_preview()

    def _on_scheme_select(self, which):
        if self._busy:
            return
        self._notes_dirty = True
        lb = self.tap_schemes_lb if which == "tap" else self.ln_schemes_lb
        arr = self._tap_schemes if which == "tap" else self._ln_schemes
        sel = lb.curselection()
        if not sel or sel[0] >= len(arr):
            return
        sid = arr[sel[0]]["id"]
        if which == "tap":
            self.tap_choice = ("scheme", sid); self.tap_lb.selection_clear(0, tk.END)
        else:
            self.ln_choice = ("scheme", sid); self.ln_lb.selection_clear(0, tk.END)
        self.fixed_id = None
        self.fixed_var.set("")
        self.refresh_preview()

    def _on_fixed_select(self):
        if self._busy:
            return
        self._notes_dirty = True
        name = self.fixed_var.get()
        f = next((x for x in self._fixed if x["name"] == name), None)
        self.fixed_id = f["id"] if f else None
        self.refresh_preview()

    def preview_fixed(self):
        name = self.fixed_var.get()
        f = next((x for x in self._fixed if x["name"] == name), None)
        if not f:
            messagebox.showinfo(_tr("专用方案", "Special schemes"), _tr("请先选择一个专用方案。", "Choose a special scheme first."))
            return
        self._notes_dirty = True
        self.fixed_id = f["id"]
        self.refresh_preview()

    # ------------------------------------------------------------------ #
    # 预览
    # ------------------------------------------------------------------ #
    def _candidate(self):
        st = self._state()
        pal = ns.palette_by_id(st, self.palette_id)
        if self.fixed_id:
            f = next((x for x in self._fixed if x["id"] == self.fixed_id), None)
            if f:
                return {"fixed": f, "palette": pal}
        tap = None; ln = None
        if self.tap_choice[0] == "scheme":
            tap = ns.scheme_by_id(st, self.tap_choice[1])
        else:
            sh = ns.shape_by_name(st, self.tap_choice[1], "tap")
            tap = {"shape": sh, "palette": pal} if sh else None
        if self.ln_choice[0] == "scheme":
            ln = ns.scheme_by_id(st, self.ln_choice[1])
        else:
            sh = ns.shape_by_name(st, self.ln_choice[1], "ln")
            ln = {"shape": sh, "palette": pal} if sh else None
        return {"tap": tap, "ln": ln, "palette": pal}

    def refresh_preview(self):
        if self._busy or not self.winfo_exists():
            return
        try:
            root = self.app.output_root
            ini_path = os.path.join(root, "skin.ini")
            if os.path.isfile(ini_path):
                import skin_customizer as sc
                self._preview_ini = sc.SkinIni.load(ini_path)
            else:
                self._preview_ini = None
            cand = self._candidate()
            pal = cand.get("palette")
            if cand.get("fixed"):
                key = json.dumps({"fixed": cand["fixed"]["id"]}, sort_keys=True)
            else:
                parts = {}
                for side in ("tap", "ln"):
                    c = cand.get(side) or {}
                    if (self.tap_choice if side == "tap" else self.ln_choice)[0] == "scheme":
                        parts[side] = ["scheme", c.get("id")]
                    else:
                        parts[side] = ["raw", c.get("shape"),
                                       (c.get("palette") or {}).get("colors"),
                                       (c.get("palette") or {}).get("outline")]
                key = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)
            ov = self._preview_cache.get(key)
            if ov is None:
                sub = os.path.join(self._preview_dir, "c%d" % len(self._preview_cache))
                if cand.get("fixed"):
                    ov = ns.preview_overrides(root, sub, fixed_scheme=cand["fixed"])
                else:
                    ov = ns.preview_overrides(root, sub,
                                              tap_scheme=cand.get("tap"), ln_scheme=cand.get("ln"),
                                              tap_palette=pal, ln_palette=pal)
                self._preview_cache[key] = ov
            # build preview object
            if self._preview_ini is None:
                return
            import skin_customizer as sc
            if not hasattr(self, "_preview") or self._preview is None:
                self._preview = sc.SkinPreview(self.preview_canvas, self._preview_ini,
                                               root, keys=7, show_default=False)
            self._preview.ini = self._preview_ini
            self._preview.note_overrides = ov
            if hasattr(self._preview, "clear_img_cache"):
                self._preview.clear_img_cache()
            self._preview_keys = 7 if self._preview_ini.mania_for(7) is not None else 4
            self._preview.draw(keys=self._preview_keys)
            self._update_swatches(cand)
            self._update_hint(cand)
        except Exception as e:
            try:
                self.preview_canvas.delete("all")
                self.preview_canvas.create_text(260, 200, text=_tr("预览不可用：", "Preview unavailable: ") + str(e),
                                                fill="#ffb4b4", width=480)
            except Exception:
                pass

    def _schedule_preview(self):
        if self._busy:
            return
        try:
            self.after_cancel(self._preview_after_id)
        except Exception:
            pass
        self._preview_after_id = self.after(120, self.refresh_preview)

    def _update_swatches(self, cand):
        tap_pal = None; ln_pal = None
        if cand.get("fixed"):
            # show builtin palette that matches fixed artwork (Vivid), fallback pastel
            st = self._state()
            tap_pal = ns.palette_by_id(st, "vivid"); ln_pal = tap_pal
        else:
            t = cand.get("tap"); l = cand.get("ln")
            tap_pal = (t or {}).get("palette") or cand.get("palette")
            ln_pal = (l or {}).get("palette") or cand.get("palette")
        for k, lab in self._swatch_labels.items():
            pal = ln_pal if k.endswith("L") else tap_pal
            rgba = ns.parse_rgba(((pal or {}).get("colors") or {}).get(k, "#ffffffff"))
            rgb = "#%02x%02x%02x" % rgba[:3]
            lab.configure(bg=rgb, fg=_contrast_fg(rgb))

    def _update_hint(self, cand):
        if cand.get("fixed"):
            self.hint_var.set(_tr("专用方案预览（固定美术，不可改配色）", "Special preview (fixed artwork)"))
            return
        pal = (cand.get("tap") or {}).get("palette") or cand.get("palette")
        shape = (cand.get("tap") or {}).get("shape") or {}
        if pal and shape and not shape.get("gap"):
            cols = pal.get("colors") or {}
            rgb = {k: ns.norm_hex_rgba(cols.get(k), "#ffffffff")[:7] for k in ("1", "2", "S")}
            if rgb["1"] == rgb["2"] == rgb["S"]:
                self.hint_var.set(_tr("提示：Tap 1/2/S 同色，建议改用带留边的 Mono 形状（如 Tap- bold (Mono)）",
                                      "Hint: Tap 1/2/S share one colour — use a gapped Mono shape (e.g. Tap- bold (Mono))"))
                return
        self.hint_var.set(_tr("候选预览：只改预览，不写盘", "Candidate preview: preview only, nothing written"))

    # ------------------------------------------------------------------ #
    # 方案生成 / 应用
    # ------------------------------------------------------------------ #
    def _ensure_scheme(self, which):
        root = self.app.output_root
        self._notes_dirty = True
        state = self._state()
        choice = self.tap_choice if which == "tap" else self.ln_choice
        if choice[0] == "scheme":
            s = ns.scheme_by_id(state, choice[1])
            if s:
                return s["id"]
        shape_name = choice[1]
        pal = ns.palette_by_id(state, self.palette_id)
        if not pal:
            raise ValueError("palette not found")
        out = ns.generate_schemes(root, tap_shape=shape_name if which == "tap" else None,
                                  ln_shape=shape_name if which == "ln" else None,
                                  palette_id=self.palette_id,
                                  tap=(which == "tap"), ln=(which == "ln"))
        s = out[which]
        if which == "tap":
            self.tap_choice = ("scheme", s["id"])
        else:
            self.ln_choice = ("scheme", s["id"])
        return s["id"]

    def save_tap_scheme(self):
        self._save_one("tap")

    def save_ln_scheme(self):
        self._save_one("ln")

    def _save_one(self, which):
        try:
            sid = self._ensure_scheme(which)
        except Exception as e:
            messagebox.showerror(_tr("保存方案失败", "Could not save scheme"), str(e))
            return
        self.refresh_all()
        self.app.set_status(_tr("已保存 Tap 方案。", "Tap scheme saved.") if which == "tap" else _tr("已保存 LN 方案。", "LN scheme saved."))

    def apply_tap_scheme(self):
        try:
            sid = self._ensure_scheme("tap")
        except Exception as e:
            messagebox.showerror(_tr("应用失败", "Apply failed"), str(e))
            return
        self.refresh_all()
        self._apply_studio(tap_id=sid, ln_id=None, label=_tr("应用 Tap 方案", "Apply Tap scheme"))

    def apply_ln_scheme(self):
        try:
            sid = self._ensure_scheme("ln")
        except Exception as e:
            messagebox.showerror(_tr("应用失败", "Apply failed"), str(e))
            return
        self.refresh_all()
        self._apply_studio(tap_id=None, ln_id=sid, label=_tr("应用 LN 方案", "Apply LN scheme"))

    def generate_and_apply(self):
        try:
            tid = self._ensure_scheme("tap")
            lid = self._ensure_scheme("ln")
        except Exception as e:
            messagebox.showerror(_tr("应用失败", "Apply failed"), str(e))
            return
        self.refresh_all()
        self._apply_studio(tap_id=tid, ln_id=lid, label=_tr("生成并应用 Notes 方案", "Generate & apply notes scheme"))

    def apply_fixed(self):
        f = next((x for x in self._fixed if x["id"] == self.fixed_id), None) or next(
            (x for x in self._fixed if x["name"] == self.fixed_var.get()), None)
        if not f:
            messagebox.showinfo(_tr("专用方案", "Special schemes"), _tr("请先选择一个专用方案。", "Choose a special scheme first."))
            return
        self.fixed_id = f["id"]
        self._apply_studio(tap_id=f["id"], ln_id=f["id"], label=_tr("应用专用方案：%s", "Apply special scheme: %s") % f["name"])

    def import_external_special(self):
        folder = filedialog.askdirectory(title=_tr("选择外部素材文件夹（含 mania-note1/2/S.png 等）",
                                                   "Choose external assets folder (mania-note1/2/S.png etc.)"))
        if not folder:
            return
        name = simpledialog.askstring(_tr("导入外部专用方案", "Import external special"),
                                      _tr("给这个专用方案起个英文名字：", "Enter an English name:"),
                                      initialvalue=os.path.basename(folder.rstrip("/\\")) or "External Special",
                                      parent=self)
        if not name:
            return
        root = self.app.output_root
        self._notes_dirty = True
        try:
            with self.app.change("notes.studio.import_special", _tr("导入外部专用方案：%s", "Import external special: %s") % name):
                entry = ns.import_fixed_from_folder(root, name, folder)
        except Exception as e:
            messagebox.showerror(_tr("导入外部专用方案失败", "Import external special failed"), str(e))
            return
        self.fixed_id = entry["id"]
        self.fixed_var.set(entry["name"])
        self._notes_dirty = True
        self.refresh_all()
        self.app.set_status(_tr(
            "已导入外部专用方案：%s（已复制到 Custom/NoteStudio/fixed/%s/，不依赖原文件夹；不可改配色）",
            "Imported external special: %s (copied to Custom/NoteStudio/fixed/%s/; original folder no longer needed; artwork is fixed)") % (entry["name"], entry["id"]))

    def _apply_studio(self, tap_id, ln_id, label):
        root = self.app.output_root
        self._notes_dirty = True
        auto_line = False
        auto_line_error = ""
        try:
            with self.app.change("notes.studio.apply", label):
                info = ns.apply_schemes(root, tap_scheme_id=tap_id, ln_scheme_id=ln_id)
                if isinstance(info, dict) and info.get("ok") is False:
                    raise RuntimeError(info.get("error") or "apply failed")
                st = ns.load_state(root)
                t = ns.scheme_by_id(st, info.get("tap")) if info.get("tap") else None
                l = ns.scheme_by_id(st, info.get("ln")) if info.get("ln") else None
                if t:
                    self.app.state.set_tap("NoteStudio/" + t["name"])
                if l:
                    self.app.state.set_ln("NoteStudio/" + l["name"])
                if t or l:
                    self.app.state.save()
                import skin_customizer as sc
                if sc.current_judge_style(root) == "ring":
                    rinfo = sc.refresh_ring_after_change(root)
                    if isinstance(rinfo, dict) and rinfo.get("auto_line"):
                        auto_line = True
                        auto_line_error = rinfo.get("error") or ""
                        sc.sync_judge_state(self.app.state, root)
        except Exception as e:
            messagebox.showerror(_tr("应用失败", "Apply failed"), str(e))
            try:
                self.refresh_all()
                self.app.sync_all_tabs()
            except Exception:
                pass
            return None
        tab = getattr(self.app, "tab_skin", None)
        if tab is not None:
            try:
                tab.reload_ini()
            except Exception:
                pass
        tw = getattr(self.app, "tab_tweaks", None)
        if tw is not None:
            try:
                tw.reload_from_disk()
            except Exception:
                pass
        self.refresh_all()
        if auto_line and auto_line_error:
            self.app.set_status(_tr("圆环贴图重新生成失败——判定线已自动切回横线：%s",
                                    "Ring textures could not be regenerated — switched back to line: %s") % auto_line_error)
        else:
            self.app.set_status(_tr("Notes 方案已应用。", "Notes scheme applied."))
        return info

    def delete_selected_scheme(self):
        ids = []
        for lb, arr in ((self.tap_schemes_lb, self._tap_schemes), (self.ln_schemes_lb, self._ln_schemes)):
            sel = lb.curselection()
            if sel and sel[0] < len(arr):
                ids.append(arr[sel[0]]["id"])
        if not ids:
            messagebox.showinfo(_tr("删除方案", "Delete scheme"), _tr("请先在「我的 Tap/LN 方案」里选中一个方案。", "Select a saved Tap/LN scheme first."))
            return
        applied = self._state().get("applied") or {}
        in_use = [sid for sid in ids if sid in (applied.get("tap"), applied.get("ln"))]
        if in_use:
            messagebox.showinfo(_tr("删除方案", "Delete scheme"),
                                _tr("选中的方案正在应用，不能删除。请先在 Notes 应用或保存另一个方案，再回来删除它。",
                                    "A selected scheme is currently applied and cannot be deleted. Apply or save another scheme first, then delete it."))
            return
        for sid in ids:
            ns.delete_scheme(self.app.output_root, sid)
            if self.tap_choice == ("scheme", sid):
                self.tap_choice = ("shape", self._first_shape_name("tap"))
            if self.ln_choice == ("scheme", sid):
                self.ln_choice = ("shape", self._first_shape_name("ln"))
        self.refresh_all()
        self.app.set_status(_tr("方案已删除（原配色/原形状仍保留）。", "Scheme deleted (palette & shapes remain)."))

    def _first_shape_name(self, which):
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        return arr[0]["name"] if arr else ("Tap- bold" if which == "tap" else "LN- nail")

    def delete_selected_shape(self):
        picked = []
        which = self._active_shape
        lb = self.tap_lb if which == "tap" else self.ln_lb
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        sel = lb.curselection()
        if sel and sel[0] < len(arr):
            picked.append((which, arr[sel[0]]))
        if not picked:
            messagebox.showinfo(_tr("删除形状", "Delete shape"),
                                _tr("请先在 Tap 形状 / LN 形状列表里选中一个形状。",
                                    "Select a Tap or LN shape first."))
            return
        if any(s.get("builtin") for _w, s in picked):
            messagebox.showinfo(_tr("删除形状", "Delete shape"),
                                _tr("内置形状不能删除；只能删除你自己导入的形状。",
                                    "Built-in shapes cannot be deleted; only your imported shapes can."))
            return
        names = [s["name"] for _w, s in picked]
        if not messagebox.askyesno(_tr("删除形状", "Delete shape"),
                                   _tr("删除选中的自定义形状？\n%s\n已保存的方案是快照，不会受影响。",
                                       "Delete the selected custom shape(s)?\n%s\nSaved schemes are snapshots and stay intact.") % "\n".join(names)):
            return
        root = self.app.output_root
        self._notes_dirty = True
        try:
            with self.app.change("notes.studio.delete_shape", _tr("删除形状：%s", "Delete shape(s): %s") % ", ".join(names)):
                for nm in names:
                    ns.delete_custom_shape(root, nm)
        except Exception as e:
            messagebox.showerror(_tr("删除形状失败", "Could not delete shape"), str(e))
            return
        for which, nm in ((w, s["name"]) for w, s in picked):
            if which == "tap" and self.tap_choice == ("shape", nm):
                self.tap_choice = ("shape", self._first_shape_name("tap"))
            if which == "ln" and self.ln_choice == ("shape", nm):
                self.ln_choice = ("shape", self._first_shape_name("ln"))
        self.refresh_all()
        self.app.set_status(_tr("形状已删除（已有方案快照仍可应用）。", "Shape deleted (existing scheme snapshots still apply)."))

    # ------------------------------------------------------------------ #
    # 配色管理
    # ------------------------------------------------------------------ #
    def delete_current_palette(self):
        pal = ns.palette_by_id(self._state(), self.palette_id)
        if not pal:
            return
        if pal.get("builtin"):
            messagebox.showinfo(_tr("删除配色", "Delete palette"),
                                _tr("内置配色不能删除；可以先用「编辑当前配色…」另存为自定义配色。",
                                    "Built-in palettes cannot be deleted; use Edit current palette… to save a custom copy."))
            return
        if not messagebox.askyesno(_tr("删除配色", "Delete palette"),
                                   _tr("删除当前配色「%s」？\n已保存的方案是快照，不会受影响。",
                                       "Delete the current palette “%s”?\nSaved schemes are snapshots and stay intact.") % pal["name"]):
            return
        root = self.app.output_root
        self._notes_dirty = True
        try:
            with self.app.change("notes.palette.delete", _tr("删除配色：%s", "Delete palette: %s") % pal["name"]):
                ns.delete_custom_palette(root, pal["id"])
        except Exception as e:
            messagebox.showerror(_tr("删除配色失败", "Could not delete palette"), str(e))
            return
        st = self._state()
        self._palettes = ns.all_palettes(st)
        if self.palette_id not in [p["id"] for p in self._palettes]:
            self.palette_id = self._palettes[0]["id"] if self._palettes else "pastel"
        self.refresh_all()
        self.app.set_status(_tr("配色已删除（已有方案快照仍可应用）。", "Palette deleted (existing scheme snapshots still apply)."))

    def new_palette(self):
        def done(name, colors, outline):
            try:
                p = ns.save_custom_palette(self.app.output_root, name, colors, outline=outline)
            except Exception as e:
                messagebox.showerror(_tr("保存配色失败", "Could not save palette"), str(e))
                return
            self._notes_dirty = True
            self.palette_id = p["id"]
            self.fixed_id = None
            self.refresh_all()
            self.app.set_status(_tr("已新建配色：%s", "New palette: %s") % p["name"])
        PaletteEditor(self, None, on_save=done)

    def edit_current_palette(self):
        pal = ns.palette_by_id(self._state(), self.palette_id)
        if not pal:
            return
        src = dict(pal)
        if pal.get("builtin"):
            src["name"] = pal["name"] + " Custom"
        pid = None if pal.get("builtin") else pal["id"]
        def done(name, colors, outline):
            try:
                p = ns.save_custom_palette(self.app.output_root, name, colors, outline=outline, pid=pid)
            except Exception as e:
                messagebox.showerror(_tr("保存配色失败", "Could not save palette"), str(e))
                return
            self._notes_dirty = True
            self.palette_id = p["id"]
            self.fixed_id = None
            self.refresh_all()
            self.app.set_status(_tr("配色已保存：%s", "Palette saved: %s") % p["name"])
        PaletteEditor(self, src, on_save=done)

    def import_palette(self):
        p = filedialog.askopenfilename(title=_tr("导入配色 JSON", "Import palette JSON"),
                                       filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if not p:
            return
        try:
            with open(p, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("invalid JSON")
            colors = data.get("colors") if isinstance(data.get("colors"), dict) else {}
            if not colors:
                raise ValueError("missing colors")
            name = data.get("name") or os.path.splitext(os.path.basename(p))[0]
            entry = ns.save_custom_palette(self.app.output_root, name, colors,
                                           outline=data.get("outline", "#ffffff"))
        except Exception as e:
            messagebox.showerror(_tr("导入配色失败", "Import palette failed"), str(e))
            return
        self._notes_dirty = True
        self.palette_id = entry["id"]
        self.fixed_id = None
        self.refresh_all()
        self.app.set_status(_tr("已导入配色：%s", "Imported palette: %s") % entry["name"])

    def export_current_palette(self):
        pal = ns.palette_by_id(self._state(), self.palette_id)
        if not pal:
            return
        p = filedialog.asksaveasfilename(title=_tr("导出当前配色 JSON", "Export current palette JSON"),
                                         defaultextension=".json", initialfile=pal["name"].replace(" ", "_") + ".json",
                                         filetypes=[("JSON", "*.json")])
        if not p:
            return
        try:
            out = {"name": pal["name"], "colors": pal["colors"], "outline": pal.get("outline", "#ffffff")}
            with open(p, "w", encoding="utf-8") as f:
                json.dump(out, f, indent=2, ensure_ascii=False)
        except Exception as e:
            messagebox.showerror(_tr("导出配色失败", "Export palette failed"), str(e))
            return
        self.app.set_status(_tr("已导出配色：%s", "Exported palette: %s") % os.path.basename(p))

    # ------------------------------------------------------------------ #
    # 预设快照接口 / 旧接口兼容
    # ------------------------------------------------------------------ #
    def preset_notes(self):
        """供新建预设时捕获当前 Notes 选择：若处于 studio 方案，记录 studio ids。"""
        st = self._state()
        if self.fixed_id:
            f = next((x for x in self._fixed if x["id"] == self.fixed_id), None)
            if f:
                return {"palette": "Special",
                        "tap": f["name"], "ln": f["name"],
                        "studio": {"tap": f["id"], "ln": f["id"]}}
        applied = st.get("applied") or {}
        tap_id = self.tap_choice[1] if self.tap_choice[0] == "scheme" else None
        ln_id = self.ln_choice[1] if self.ln_choice[0] == "scheme" else None
        t = ns.scheme_by_id(st, tap_id) if tap_id else None
        l = ns.scheme_by_id(st, ln_id) if ln_id else None
        if not (t or l):
            # 当前只是选了原始形状 + 配色（尚未生成方案）：记录草稿，预设应用时再生成并应用
            if not self._notes_dirty:
                return None
            pal = ns.palette_by_id(st, self.palette_id)
            if not pal:
                return None
            if not applied and not (tap_id or ln_id):
                return {"palette": pal["name"],
                        "tap": self.tap_choice[1], "ln": self.ln_choice[1],
                        "studio_draft": {"tap_shape": self.tap_choice[1],
                                         "ln_shape": self.ln_choice[1],
                                         "palette": self.palette_id}}
            return None
        pal = ((t or {}).get("palette") or (l or {}).get("palette") or {})
        pal_name = "NoteStudio"
        for p in ns.all_palettes(st):
            if p["colors"] == pal.get("colors") and p.get("outline") == pal.get("outline"):
                pal_name = p["name"]; break
        notes = {"palette": pal_name,
                 "tap": (t.get("shape") or {}).get("name") if t else None,
                 "ln": (l.get("shape") or {}).get("name") if l else None,
                 "studio": {"tap": tap_id, "ln": ln_id}}
        return notes

    def _apply_notes(self, palette, tap, ln, exclude_heads=False, head_mode="preserve",
                     set_tap_label=None, set_ln_label=None):
        """旧版 Notes 应用接口（仅保留给旧预设/回归测试；新 UI 不用）。"""
        import skin_customizer as sc
        from data import note_custom as _nc
        from data import tweaks as _tw
        root = self.app.output_root
        try:
            with self.app.change("notes.apply", "Apply notes: %s / %s / %s" % (palette, tap, ln)):
                _nc.revert_all(root)
                info = sc.rewrite_notes(root, palette, tap, ln, exclude_heads=exclude_heads,
                                        head_mode=head_mode, dry_run=False)
                if isinstance(info, dict) and info.get("ok") is False:
                    raise RuntimeError(info.get("error") or "apply failed")
                data = _tw.load_tweaks(root)
                st = data.get("note_studio")
                if isinstance(st, dict) and st.get("applied"):
                    st.pop("applied", None)
                    if not any(st.get(k) for k in ("custom_palettes", "custom_shapes", "schemes", "fixed_schemes")):
                        data.pop("note_studio", None)
                    _tw.save_tweaks(root, data)
                if set_tap_label:
                    self.app.state.set_tap(set_tap_label)
                if set_ln_label:
                    self.app.state.set_ln(set_ln_label)
                if set_tap_label or set_ln_label:
                    self.app.state.save()
                if sc.current_judge_style(root) == "ring":
                    rinfo = sc.refresh_ring_after_change(root)
                    if isinstance(rinfo, dict) and rinfo.get("auto_line"):
                        sc.sync_judge_state(self.app.state, root)
        except Exception as e:
            messagebox.showerror("Apply failed", str(e))
            return None
        tab = getattr(self.app, "tab_skin", None)
        if tab is not None:
            tab.reload_ini()
        tw = getattr(self.app, "tab_tweaks", None)
        if tw is not None:
            try:
                tw.reload_from_disk()
            except Exception:
                pass
        self.refresh_all()
        self.app.set_status("Applied.")
        return info

    def destroy(self):
        try:
            shutil.rmtree(self._preview_dir, ignore_errors=True)
        except Exception:
            pass
        super().destroy()


class NotesWorkspace(ttk.Frame):
    """「音符」一级页：子标签「音符」+「Note 设计」，共用同一页签，颜色/形状/方案在一处完成。"""

    def __init__(self, parent, model, app, with_designer=True):
        super().__init__(parent)
        self.model = model
        self.app = app
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True)
        self.notes = NotesTab(self.nb, model, app)
        self.nb.add(self.notes, text="音符" if get_lang() == "zh" else "Notes")
        self.designer = None
        self.tweaks = None
        if with_designer:
            from data.note_designer_ui import NoteDesignerTab
            self.designer = NoteDesignerTab(self.nb, model, app)
            self.nb.add(self.designer, text="Note 设计" if get_lang() == "zh" else "Note designer")
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self._schedule_sub_refresh())

    def _schedule_sub_refresh(self):
        try:
            if self.designer is not None and str(self.nb.select()) == str(self.designer):
                if self.tweaks is not None:
                    self.tweaks.after(60, self.tweaks._note_preview_refresh)
            else:
                self.notes.after(60, self.notes.refresh_preview)
        except Exception:
            pass

    def on_shown(self):
        self._schedule_sub_refresh()

    def show_notes(self):
        self.nb.select(self.notes)
        self._schedule_sub_refresh()

    def show_designer(self):
        if self.designer is not None:
            self.nb.select(self.designer)
            self._schedule_sub_refresh()

    def __getattr__(self, name):
        if name in ("notes", "designer", "tweaks", "nb", "model", "app"):
            raise AttributeError(name)
        notes = self.__dict__.get("notes")
        designer = self.__dict__.get("designer")
        nb = self.__dict__.get("nb")
        selected = notes
        try:
            if designer is not None and nb is not None and str(nb.select()) == str(designer):
                selected = designer
        except Exception:
            selected = notes
        if selected is not None and hasattr(selected, name):
            return getattr(selected, name)
        other = designer if selected is notes else notes
        if other is not None and hasattr(other, name):
            return getattr(other, name)
        raise AttributeError(name)
