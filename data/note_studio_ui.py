# -*- coding: utf-8 -*-
"""Notes 页（新模型）：快捷配色栏 / 扁平 Tap+LN 形状 / 共用 7K 大预览 / 方案 / 专用方案。"""
import json
import os
import shutil
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

from data.i18n import get_lang
from data import note_studio as ns

BG_DARK = "#181a20"


def _tr(zh, en):
    return zh if get_lang() == "zh" else en


class NotesTab(ttk.Frame):
    """Notes：① 配色（应用配色 / 重命名）+ ② 形状（应用形状）+ 专用方案 + 共用 7K 大预览。"""

    def __init__(self, parent, model, app, preview_canvas=None):
        super().__init__(parent)
        self.model = model
        self.app = app
        self._busy = True
        self._initialized = False
        self._prev_applied = {}
        self._notes_dirty = False
        self._preview_dir = tempfile.mkdtemp(prefix="ns-notes-prev-")
        self._preview_cache = {}
        self._designer_preview_cache = {}
        self._preview_ini = None
        self._preview_keys = 7
        self._active_shape = "tap"
        self.palette_id = "pastel"
        self.tap_choice = ("shape", "Tap- bold")
        self.ln_choice = ("shape", "LN- nail")
        self.fixed_id = None
        self._tap_shapes = []
        self._ln_shapes = []
        self._palettes = []
        self._fixed = []

        tk.Label(self, text=_tr("预设 Note 方案", "Preset Note schemes"),
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=12, pady=(6, 0))
        self._intro_lbl = tk.Label(self, text=_tr(
            "配色 + 形状 = 最终效果。① 配色是一套 9 槽颜色 + 描边（Tap / H / L 共用这一套）；② 形状是一套 Tap 形状 + LN 形状。"
            " 选好配色点「应用配色」，选好形状点「应用形状」；两者会叠加，先应用哪个都不会抹掉另一个。"
            " 下面列出的只是内置预设，可在本页选、也可到右侧「自定义 Note 方案」自己编辑配色、形状或描边。",
            "Palette + shape = the final look. ① A palette is one set of 9 colour slots + outline (shared by Tap, H and L); "
            "② a shape is one Tap silhouette + one LN silhouette. Pick colours and click “Apply palette”, pick shapes and click "
            "“Apply shape”; the two stack and neither replaces the other. The entries below are built-in presets you can pick here, "
            "or edit/create your own palette, shape or outline on the right in “Custom Note schemes”."),
            fg="#555", justify="left", wraplength=560)
        self._intro_lbl.pack(anchor="w", fill="x", padx=12, pady=(1, 0))
        def _fit_notes_wrap(event):
            try:
                wrap = max(260, int(event.width) - 40)
                self._intro_lbl.configure(wraplength=wrap)
                self._hint_lbl.configure(wraplength=wrap)
            except Exception:
                pass
        self.bind("<Configure>", _fit_notes_wrap, add="+")

        # ① 配色（一套 9 槽，同时作用于 Tap + LN） #
        qf = tk.LabelFrame(self, text=_tr("① 配色 — 9 槽颜色 + 描边（Tap 和 LN 共用一套）",
                                          "① Palette — 9 colour slots + outline (one set shared by Tap and LN)"))
        qf.pack(fill="x", padx=12, pady=(4, 3))
        quick_wrap = tk.Frame(qf)
        quick_wrap.pack(fill="x", padx=6, pady=(3, 1))
        self._quick_canvas = tk.Canvas(quick_wrap, height=35, highlightthickness=0, borderwidth=0)
        self._quick_xbar = ttk.Scrollbar(quick_wrap, orient="horizontal", command=self._quick_canvas.xview)
        self._quick_canvas.configure(xscrollcommand=self._quick_xbar.set)
        self._quick_canvas.pack(fill="x")
        self._quick_xbar.pack(fill="x")
        self._quick_row = tk.Frame(self._quick_canvas)
        self._quick_win = self._quick_canvas.create_window((0, 0), window=self._quick_row, anchor="nw")
        self._quick_row.bind("<Configure>", lambda e: self._quick_canvas.configure(scrollregion=self._quick_canvas.bbox("all")))
        self._quick_canvas.bind("<Configure>", lambda e: self._quick_canvas.itemconfigure(self._quick_win, height=e.height))
        self._quick_btns = []
        tools = tk.Frame(qf)
        tools.pack(fill="x", padx=6, pady=(0, 3))
        tk.Button(tools, text=_tr("应用配色", "Apply palette"), command=self.apply_palette,
                  bg="#2e7d32", fg="white", font=("Segoe UI", 9, "bold"), padx=12).pack(side="left", padx=(0, 4))
        current = tk.Menubutton(tools, text=_tr("当前配色… ▾", "Current palette… ▾"), relief="raised")
        cm = tk.Menu(current, tearoff=0)
        cm.add_command(label=_tr("重命名当前配色…", "Rename current palette…"), command=self.rename_current_palette)
        cm.add_command(label=_tr("删除当前配色…", "Delete current palette…"), command=self.delete_current_palette)
        current.configure(menu=cm)
        current.pack(side="left", padx=(0, 4))
        import_export = tk.Menubutton(tools, text=_tr("导入导出 ▾", "Import / Export ▾"), relief="raised")
        ie = tk.Menu(import_export, tearoff=0)
        ie.add_command(label=_tr("导入配色 JSON…", "Import palette JSON…"), command=self.import_palette)
        ie.add_command(label=_tr("导出当前配色 JSON…", "Export current palette JSON…"), command=self.export_current_palette)
        import_export.configure(menu=ie)
        import_export.pack(side="left", padx=(0, 4))
        self.hint_var = tk.StringVar(value="")
        self._hint_lbl = tk.Label(qf, textvariable=self.hint_var, fg="#a15c00", justify="left",
                                  anchor="w", wraplength=560)
        self._hint_lbl.pack(fill="x", padx=8, pady=(0, 3))

        # ② 形状（同属一个“形状”框：Tap 形状 + LN 形状两半） #
        shf = tk.LabelFrame(self, text=_tr("② 形状 — 一套 = Tap 形状 + LN 形状（内置预设，可在右侧自定义）",
                                           "② Shape — one set = Tap silhouette + LN silhouette (presets; edit on the right)"))
        shf.pack(fill="x", padx=12, pady=(0, 3))
        shbody = tk.Frame(shf)
        shbody.pack(fill="x", padx=4, pady=(3, 0))
        taphalf = tk.Frame(shbody); taphalf.pack(side="left", fill="both", expand=True, padx=(0, 6))
        tk.Label(taphalf, text=_tr("Tap 形状（内置预设）", "Tap silhouette (built-in presets)"),
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.tap_lb = tk.Listbox(taphalf, width=24, height=6, exportselection=False)
        self.tap_lb.pack(fill="x", padx=0, pady=(2, 0))
        self.tap_lb.bind("<<ListboxSelect>>", lambda e: self._on_shape_select("tap"))
        lnhalf = tk.Frame(shbody); lnhalf.pack(side="left", fill="both", expand=True, padx=(6, 0))
        tk.Label(lnhalf, text=_tr("LN 形状（内置预设）", "LN silhouette (built-in presets)"),
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.ln_lb = tk.Listbox(lnhalf, width=24, height=6, exportselection=False)
        self.ln_lb.pack(fill="x", padx=0, pady=(2, 0))
        self.ln_lb.bind("<<ListboxSelect>>", lambda e: self._on_shape_select("ln"))
        tk.Label(shf, text=_tr(
            "Tap 形状包含 Note 和 Note H；LN 形状包含 Note H 和 Note L。当二者都包含 Note H 时，优先采用 LN 形状中的 Note H。",
            "A Tap shape contains Note and Note H; an LN shape contains Note H and Note L. When both contain Note H, the LN shape's Note H takes priority."),
            fg="#666", font=("Segoe UI", 8), justify="left", wraplength=545).pack(anchor="w", padx=6, pady=(2, 0))
        shrow = tk.Frame(shf); shrow.pack(fill="x", padx=4, pady=(2, 3))
        tk.Button(shrow, text=_tr("应用形状", "Apply shape"), command=self.apply_shape,
                  bg="#2e7d32", fg="white", font=("Segoe UI", 9, "bold"), padx=12).pack(side="left", padx=(0, 4))
        shape_current = tk.Menubutton(shrow, text=_tr("当前形状… ▾", "Current shape… ▾"), relief="raised")
        scm = tk.Menu(shape_current, tearoff=0)
        scm.add_command(label=_tr("重命名当前形状…", "Rename current shape…"), command=self.rename_current_shape)
        scm.add_command(label=_tr("删除选中形状…", "Delete selected shape…"), command=self.delete_selected_shape)
        shape_current.configure(menu=scm)
        shape_current.pack(side="left", padx=(0, 4))
        shape_io = tk.Menubutton(shrow, text=_tr("导入导出 ▾", "Import / Export ▾"), relief="raised")
        sio = tk.Menu(shape_io, tearoff=0)
        sio.add_command(label=_tr("导入形状 JSON…", "Import shape JSON…"), command=self.import_shape_json)
        sio.add_command(label=_tr("导出当前形状 JSON…", "Export current shape JSON…"), command=self.export_current_shape)
        shape_io.configure(menu=sio)
        shape_io.pack(side="left")

        # -- 大预览（7K）：在 NotesWorkspace 里由两个子标签共用；单独实例化时回退本地 -- #
        if preview_canvas is None:
            rf = tk.LabelFrame(self, text=_tr("大预览（7K，共用；只预览，不写盘）", "Big preview (7K, shared; preview only)"))
            rf.pack(side="right", fill="both", expand=True)
            preview_canvas = tk.Canvas(rf, bg="#16181f", highlightthickness=0, width=520, height=430)
            preview_canvas.pack(fill="both", expand=True, padx=4, pady=(4, 0))
        self.preview_canvas = preview_canvas
        self.preview_canvas.bind("<Configure>", lambda e: self._schedule_preview())

        # -- 专用方案（不可改配色） -- #
        sf = tk.LabelFrame(self, text=_tr("专用方案（不可改配色，自带完整形状+颜色）",
                                          "Special schemes (fixed artwork; palette does not apply)"))
        sf.pack(fill="x", padx=12, pady=(2, 6))
        sfrow = tk.Frame(sf)
        sfrow.pack(fill="x")
        self.fixed_var = tk.StringVar(value="")
        self.fixed_cb = ttk.Combobox(sfrow, textvariable=self.fixed_var, state="readonly", width=28)
        self.fixed_cb.pack(side="left", padx=6, pady=4)
        self.fixed_cb.bind("<<ComboboxSelected>>", lambda e: self._on_fixed_select())
        tk.Button(sfrow, text=_tr("预览专用方案", "Preview special"), command=self.preview_fixed).pack(side="left", padx=(4, 0))
        tk.Button(sfrow, text=_tr("应用专用方案", "Apply special"), command=self.apply_fixed,
                  bg="#ef6c00", fg="white").pack(side="left", padx=(4, 0))
        tk.Button(sfrow, text=_tr("导入外部专用方案（选文件夹）…", "Import external special (choose folder)…"),
                  command=self.import_external_special).pack(side="left", padx=(4, 0))
        tk.Label(sf, text=_tr("🔒 O2jam 等固定美术不参与配色 / 描边 / 形状替换",
                              "🔒 O2jam etc.: fixed artwork, not recoloured by palettes"),
                 fg="#666", font=("Segoe UI", 8)).pack(anchor="w", padx=6, pady=(0, 3))
        tk.Label(sf, text=_tr(
            "导入格式：选一个文件夹（不要子文件夹），直接放入固定命名的 PNG：mania-note1.png、mania-note2.png、mania-noteS.png；"
            "再加上对应的 mania-note1L.png、mania-note2L.png、mania-noteSL.png"
            "（或从 mania-note1L-0.png 开始的连续动画帧，1L/2L/SL 各自编号）。"
            "mania-note1H.png、mania-note2H.png、mania-noteSH.png 可选，缺失时用对应 Tap 图代替。",
            "Import format: choose ONE flat folder (no subfolders) containing PNGs with these fixed names: "
            "mania-note1.png, mania-note2.png, mania-noteS.png; plus the matching "
            "mania-note1L.png, mania-note2L.png, mania-noteSL.png "
            "(or consecutive animation frames starting at mania-note1L-0.png, numbered separately for 1L/2L/SL). "
            "mania-note1H.png, mania-note2H.png, mania-noteSH.png are optional and fall back to the matching Tap image when absent."),
            fg="#666", font=("Segoe UI", 8), justify="left", wraplength=760).pack(anchor="w", padx=6, pady=(0, 3))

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
            self._fixed = ns.all_fixed_schemes(st)
            applied = st.get("applied") or {}
            fixed_ids = {f["id"] for f in self._fixed}
            applied_fixed = next((fid for fid in (applied.get("tap"), applied.get("ln")) if fid in fixed_ids), None)
            th, lh = ns._applied_halves(st)
            derived_pal = None; derived_tap = None; derived_ln = None
            for side, half in (("tap", th), ("ln", lh)):
                if not half:
                    continue
                nm = (half.get("shape") or {}).get("name")
                if side == "tap":
                    derived_tap = nm
                else:
                    derived_ln = nm
                if derived_pal is None:
                    derived_pal = half.get("palette")
            derived_pal_id = self._palette_id_for_snapshot(derived_pal) if derived_pal else None
            prev = self._prev_applied or {}
            applied_changed = (prev != applied)
            if first:
                self.fixed_id = applied_fixed
                if applied_fixed:
                    f = next((x for x in self._fixed if x["id"] == applied_fixed), None)
                    self.fixed_var.set(f["name"] if f else "")
                elif th or lh:
                    if derived_pal_id:
                        self.palette_id = derived_pal_id
                    if derived_tap and ns.shape_by_name(st, derived_tap, "tap"):
                        self.tap_choice = ("shape", derived_tap)
                    if derived_ln and ns.shape_by_name(st, derived_ln, "ln"):
                        self.ln_choice = ("shape", derived_ln)
            else:
                if self.fixed_id and self.fixed_id not in fixed_ids:
                    self.fixed_id = None
                    self.fixed_var.set("")
                if applied_changed:
                    if applied_fixed:
                        self.fixed_id = applied_fixed
                        f = next((x for x in self._fixed if x["id"] == applied_fixed), None)
                        self.fixed_var.set(f["name"] if f else "")
                    elif th or lh:
                        self.fixed_id = None
                        self.fixed_var.set("")
                        if derived_pal_id:
                            self.palette_id = derived_pal_id
                        if derived_tap and ns.shape_by_name(st, derived_tap, "tap"):
                            self.tap_choice = ("shape", derived_tap)
                        if derived_ln and ns.shape_by_name(st, derived_ln, "ln"):
                            self.ln_choice = ("shape", derived_ln)
                    # 外部恢复/撤销：候选不再等于刚应用的组合，不当作新草稿
                    self._notes_dirty = False
            if self.palette_id not in [p["id"] for p in self._palettes]:
                self.palette_id = self._palettes[0]["id"] if self._palettes else "pastel"
            if self.tap_choice[0] != "shape" or not any(s["name"] == self.tap_choice[1] for s in self._tap_shapes):
                self.tap_choice = ("shape", self._first_shape_name("tap"))
            if self.ln_choice[0] != "shape" or not any(s["name"] == self.ln_choice[1] for s in self._ln_shapes):
                self.ln_choice = ("shape", self._first_shape_name("ln"))
            self._rebuild_palette_cards()
            self._fill_shapes()
            self._fill_fixed()
            dgs = getattr(getattr(self.app, "tab_notes", None), "designer", None)
            if dgs is not None and hasattr(dgs, "refresh_edit_palette_choices"):
                dgs.refresh_edit_palette_choices()
            if self.fixed_id:
                self._clear_shape_selection()
            else:
                self._restore_shape_selection()
            self._initialized = True
            self._prev_applied = dict(applied)
        finally:
            self._busy = False
        self.refresh_preview()

    def _palette_id_for_snapshot(self, pal):
        if not isinstance(pal, dict):
            return None
        for p in self._palettes:
            if (all(ns.norm_hex_rgba((p.get("colors") or {}).get(k), "#ffffffff") ==
                    ns.norm_hex_rgba((pal.get("colors") or {}).get(k), "#ffffffff") for k in ns.COLOR_KEYS)
                    and ns.norm_hex_rgb(p.get("outline"), ns.OUTLINE_DEFAULT) ==
                    ns.norm_hex_rgb(pal.get("outline"), ns.OUTLINE_DEFAULT)
                    and ns.norm_outline_pct(p.get("outline_pct")) == ns.norm_outline_pct(pal.get("outline_pct"))):
                return p["id"]
        return None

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

    def _fill_fixed(self):
        vals = [f["name"] for f in self._fixed]
        self.fixed_cb.configure(values=vals)
        if self.fixed_id:
            f = next((x for x in self._fixed if x["id"] == self.fixed_id), None)
            self.fixed_var.set(f["name"] if f else "")
        elif vals:
            self.fixed_var.set("")

    def _select_palette(self, pid):
        if self._busy:
            return
        self._notes_dirty = True
        self.palette_id = pid
        self.fixed_id = None
        self._busy = True
        try:
            self._rebuild_palette_cards()
            self._restore_shape_selection()
            self.fixed_var.set("")
        finally:
            self._busy = False
        self.refresh_preview()

    def _on_shape_select(self, which):
        if self._busy:
            return
        was_fixed = bool(self.fixed_id)
        self._rebuild_palette_cards()
        self._notes_dirty = True
        self._active_shape = which
        lb = self.tap_lb if which == "tap" else self.ln_lb
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        sel = lb.curselection()
        if not sel or sel[0] >= len(arr):
            return
        name = arr[sel[0]]["name"]
        if which == "tap":
            self.tap_choice = ("shape", name)
        else:
            self.ln_choice = ("shape", name)
        self.fixed_id = None
        self.fixed_var.set("")
        if was_fixed:
            prev = self._busy
            self._busy = True
            try:
                self._restore_shape_selection()
            finally:
                self._busy = prev
        self.refresh_preview()

    def _clear_shape_selection(self):
        try:
            self.tap_lb.selection_clear(0, tk.END)
            self.ln_lb.selection_clear(0, tk.END)
        except Exception:
            pass

    def _restore_shape_selection(self):
        self._clear_shape_selection()
        for lb, shapes, choice in ((self.tap_lb, self._tap_shapes, self.tap_choice),
                                   (self.ln_lb, self._ln_shapes, self.ln_choice)):
            for i, s in enumerate(shapes):
                if s["name"] == choice[1]:
                    lb.selection_set(i); break

    def _on_fixed_select(self):
        if self._busy:
            return
        self._notes_dirty = True
        name = self.fixed_var.get()
        f = next((x for x in self._fixed if x["name"] == name), None)
        self.fixed_id = f["id"] if f else None
        if f:
            self._clear_shape_selection()
        self.refresh_preview()

    def preview_fixed(self):
        name = self.fixed_var.get()
        f = next((x for x in self._fixed if x["name"] == name), None)
        if not f:
            messagebox.showinfo(_tr("专用方案", "Special schemes"), _tr("请先选择一个专用方案。", "Choose a special scheme first."))
            return
        self._notes_dirty = True
        self.fixed_id = f["id"]
        self._clear_shape_selection()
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
        sh = ns.shape_by_name(st, self.tap_choice[1], "tap") if self.tap_choice[0] == "shape" else None
        tap = {"shape": sh, "palette": pal} if sh else None
        sh = ns.shape_by_name(st, self.ln_choice[1], "ln") if self.ln_choice[0] == "shape" else None
        ln = {"shape": sh, "palette": pal} if sh else None
        return {"tap": tap, "ln": ln, "palette": pal}

    def _ln_preview_clip(self):
        """Preview-only LN body slice: top for style 1, bottom for style 2, full for stretch."""
        ini = self._preview_ini
        if ini is None:
            return None
        try:
            keys = 7 if ini.mania_for(7) is not None else 4
            sec = ini.mania_for(keys)
            raw = sec.get("NoteBodyStyle") if sec is not None else None
            style = 1 if raw in (None, "") else int(float(str(raw).strip()))
        except Exception:
            return None
        if style == 1:
            return ("top", ns.LN_PREVIEW_SLICE_ROWS)
        if style == 2:
            return ("bottom", ns.LN_PREVIEW_SLICE_ROWS)
        return None

    def refresh_preview(self):
        if self._busy or not self.winfo_exists() or self._designer_is_active():
            return
        try:
            root = self.app.output_root
            self._load_preview_ini()
            cand = self._candidate()
            pal = cand.get("palette")
            if cand.get("fixed"):
                key = json.dumps({"fixed": cand["fixed"]["id"]}, sort_keys=True)
            else:
                clip = self._ln_preview_clip()
                parts = {"clip": clip}
                for side in ("tap", "ln"):
                    c = cand.get(side) or {}
                    parts[side] = ["raw", c.get("shape"),
                                   (c.get("palette") or {}).get("colors"),
                                   (c.get("palette") or {}).get("outline"),
                                   (c.get("palette") or {}).get("outline_pct")]
                key = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)
            ov = self._preview_cache.get(key)
            if ov is None:
                sub = os.path.join(self._preview_dir, "c%d" % len(self._preview_cache))
                if cand.get("fixed"):
                    ov = ns.preview_overrides(root, sub, fixed_scheme=cand["fixed"])
                else:
                    ov = ns.preview_overrides(root, sub,
                                              tap_scheme=cand.get("tap"), ln_scheme=cand.get("ln"),
                                              tap_palette=pal, ln_palette=pal,
                                              ln_body_clip=clip)
                self._preview_cache[key] = ov
            self._draw_overrides(ov, cand)
            self._update_hint(cand)
        except Exception as e:
            self._preview_error(e)

    def _designer_is_active(self):
        try:
            ws = getattr(self.app, "tab_notes", None)
            return (ws is not None and getattr(ws, "notes", None) is self
                    and hasattr(ws, "is_designer_active") and ws.is_designer_active())
        except Exception:
            return False

    def _load_preview_ini(self):
        ini_path = os.path.join(self.app.output_root, "skin.ini")
        if os.path.isfile(ini_path):
            import skin_customizer as sc
            self._preview_ini = sc.SkinIni.load(ini_path)
        else:
            self._preview_ini = None

    def _draw_overrides(self, ov, cand):
        """两个子标签共用的唯一大预览：给同一块 canvas 注入候选 overrides 并重画。"""
        if self._preview_ini is None:
            return
        import skin_customizer as sc
        if not hasattr(self, "_preview") or self._preview is None:
            self._preview = sc.SkinPreview(self.preview_canvas, self._preview_ini,
                                           self.app.output_root, keys=7, show_default=False)
        self._preview.ini = self._preview_ini
        self._preview.note_overrides = ov
        if hasattr(self._preview, "clear_img_cache"):
            self._preview.clear_img_cache()
        self._preview_keys = 7 if self._preview_ini.mania_for(7) is not None else 4
        self._preview.draw(keys=self._preview_keys)

    def _preview_error(self, e):
        try:
            self.preview_canvas.delete("all")
            self.preview_canvas.create_text(260, 200, text=_tr("预览不可用：", "Preview unavailable: ") + str(e),
                                            fill="#ffb4b4", width=480)
        except Exception:
            pass

    def refresh_designer_preview(self, designer):
        """自定义 Note 方案的草稿预览：直接用当前九格 + 描边生成候选 overrides，画到同一块共用大预览。"""
        if self._busy or not self.winfo_exists():
            return
        try:
            self._load_preview_ini()
            spec = designer.preview_spec()
            clip = self._ln_preview_clip()
            key = json.dumps({"spec": spec, "clip": clip}, sort_keys=True, ensure_ascii=False, default=str)
            ov = self._designer_preview_cache.get(key)
            if ov is None:
                sub = os.path.join(self._preview_dir, "d%d" % len(self._designer_preview_cache))
                ov = ns.preview_overrides(self.app.output_root, sub,
                                          tap_shape=spec["tap"], ln_shape=spec["ln"],
                                          tap_palette=spec["palette"], ln_palette=spec["palette"],
                                          ln_body_clip=clip)
                self._designer_preview_cache[key] = ov
            cand = {"tap": {"shape": spec["tap"], "palette": spec["palette"]},
                    "ln": {"shape": spec["ln"], "palette": spec["palette"]},
                    "palette": spec["palette"]}
            self._draw_overrides(ov, cand)
            self.hint_var.set(_tr("自定义 Note 方案预览：只改预览，不写盘", "Custom Note scheme preview: preview only, nothing written"))
        except Exception as e:
            self._preview_error(e)

    def _schedule_preview(self):
        if self._busy:
            return
        ws = getattr(self.app, "tab_notes", None)
        if ws is not None and getattr(ws, "notes", None) is self and hasattr(ws, "_schedule_sub_refresh"):
            ws._schedule_sub_refresh()
            return
        if self._designer_is_active():
            return
        try:
            self.after_cancel(self._preview_after_id)
        except Exception:
            pass
        self._preview_after_id = self.after(120, self.refresh_preview)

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
                self.hint_var.set(_tr("提示：Tap 1/2/S 同色，建议改用留缝形状（如 Tap- bold (Separated)）",
                                      "Hint: Tap 1/2/S share one colour — use a separated/gapped shape (e.g. Tap- bold (Separated))"))
                return
        self.hint_var.set(_tr("候选预览：只改预览，不写盘", "Candidate preview: preview only, nothing written"))

    # ------------------------------------------------------------------ #
    # 应用配色 / 应用形状（分别写盘，相互叠加）
    # ------------------------------------------------------------------ #
    def apply_palette(self):
        st = self._state(); pal = ns.palette_by_id(st, self.palette_id)
        if not pal:
            return
        self.fixed_id = None; self.fixed_var.set("")
        return self._finish_studio_apply(
            _tr("应用配色：%s", "Apply palette: %s") % pal["name"],
            lambda root: ns.apply_palette_choice(
                root, self.palette_id,
                fallback_tap_shape=self.tap_choice[1] if self.tap_choice[0] == "shape" else None,
                fallback_ln_shape=self.ln_choice[1] if self.ln_choice[0] == "shape" else None),
            tag="notes.palette.apply")

    def apply_shape(self):
        tap_name = self.tap_choice[1] if self.tap_choice[0] == "shape" else self._first_shape_name("tap")
        ln_name = self.ln_choice[1] if self.ln_choice[0] == "shape" else self._first_shape_name("ln")
        self.fixed_id = None; self.fixed_var.set("")
        return self._finish_studio_apply(
            _tr("应用形状：Tap %s / LN %s", "Apply shape: Tap %s / LN %s") % (tap_name, ln_name),
            lambda root: ns.apply_shape_choice(root, tap_name, ln_name, fallback_palette_id=self.palette_id),
            tag="notes.shape.apply")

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

    def _finish_studio_apply(self, label, operation, tag="notes.studio.apply"):
        """应用配色 / 应用形状 / 专用方案共用的整状态提交与收尾。"""
        root = self.app.output_root
        auto_line = False
        auto_line_error = ""
        try:
            with self.app.change(tag, label):
                info = operation(root)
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
        self._notes_dirty = False
        if auto_line and auto_line_error:
            self.app.set_status(_tr("圆环贴图重新生成失败——判定线已自动切回横线：%s",
                                    "Ring textures could not be regenerated — switched back to line: %s") % auto_line_error)
        else:
            self.app.set_status(label)
        return info

    def _apply_studio(self, tap_id, ln_id, label):
        return self._finish_studio_apply(
            label, lambda root: ns.apply_schemes(root, tap_scheme_id=tap_id, ln_scheme_id=ln_id))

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
                                   _tr("删除选中的自定义形状？\n%s\n已经应用的配色/形状不受影响。",
                                       "Delete the selected custom shape(s)?\n%s\nAlready applied palettes and shapes are unaffected.") % "\n".join(names)):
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
        self.app.set_status(_tr("形状已删除。", "Shape deleted."))

    def _selected_shape(self):
        which = self._active_shape
        lb = self.tap_lb if which == "tap" else self.ln_lb
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        sel = lb.curselection()
        if not sel or sel[0] >= len(arr):
            return None
        return which, arr[sel[0]]

    def rename_current_shape(self):
        item = self._selected_shape()
        if not item:
            messagebox.showinfo(_tr("重命名形状", "Rename shape"),
                                _tr("请先在 Tap 形状 / LN 形状列表里选中一个自定义形状。",
                                    "Select a custom Tap or LN shape first."))
            return
        which, shape = item
        if shape.get("builtin"):
            messagebox.showinfo(_tr("重命名形状", "Rename shape"),
                                _tr("内置形状不能重命名；只能重命名自己保存或导入的形状。",
                                    "Built-in shapes cannot be renamed; only your saved or imported shapes can."))
            return
        old = shape["name"]
        name = simpledialog.askstring(_tr("重命名形状", "Rename shape"),
                                      _tr("给当前形状起个新名字：", "New name for this shape:"),
                                      initialvalue=old, parent=self)
        if not name or name.strip() == old:
            return
        try:
            with self.app.change("notes.shape.rename", _tr("重命名形状：%s", "Rename shape: %s") % old):
                entry = ns.rename_custom_shape(self.app.output_root, shape.get("id") or old, name)
        except Exception as e:
            messagebox.showerror(_tr("重命名失败", "Rename failed"), str(e)); return
        for attr in ("tap_choice", "ln_choice"):
            if getattr(self, attr) == ("shape", old):
                setattr(self, attr, ("shape", entry["name"]))
        self._active_shape = which
        self.refresh_all()
        self.app.set_status(_tr("形状已重命名为：%s", "Shape renamed to: %s") % entry["name"])

    def import_shape_json(self):
        p = filedialog.askopenfilename(title=_tr("导入形状 JSON", "Import shape JSON"),
                                       filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if not p:
            return
        try:
            with open(p, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            desc = ns.prepare_imported_shape(data)
            with self.app.change("notes.shape.import", _tr("导入形状：%s", "Import shape: %s") % os.path.basename(p)):
                entry = ns.save_custom_shape(self.app.output_root, desc)
        except Exception as e:
            messagebox.showerror(_tr("导入形状失败", "Import shape failed"), str(e)); return
        kind = entry.get("kind")
        if kind in ("tap", "both"):
            self.tap_choice = ("shape", entry["name"])
        if kind in ("ln", "both"):
            self.ln_choice = ("shape", entry["name"])
        self._active_shape = "ln" if kind == "ln" else "tap"
        self.fixed_id = None
        self.fixed_var.set("")
        self._notes_dirty = True
        self.refresh_all()
        self.app.set_status(_tr("已导入形状：%s", "Imported shape: %s") % entry["name"])

    def export_current_shape(self):
        item = self._selected_shape()
        if not item:
            messagebox.showinfo(_tr("导出形状", "Export shape"),
                                _tr("请先在 Tap 形状 / LN 形状列表里选中一个自定义形状。",
                                    "Select a custom Tap or LN shape first."))
            return
        _which, shape = item
        if shape.get("builtin"):
            messagebox.showinfo(_tr("导出形状", "Export shape"),
                                _tr("内置形状不导出；只能导出自己保存或导入的形状。",
                                    "Built-in shapes cannot be exported; only your saved or imported shapes can."))
            return
        st = self._state()
        raw = (st.get("custom_shapes") or {}).get(shape.get("id"))
        if raw is None:
            raw = next((s for s in (st.get("custom_shapes") or {}).values()
                        if s.get("name") == shape.get("name")), None)
        if raw is None:
            messagebox.showerror(_tr("导出形状失败", "Export shape failed"), _tr("找不到这个自定义形状。", "Shape record not found."))
            return
        out = {k: v for k, v in raw.items() if k not in ("id", "builtin")}
        p = filedialog.asksaveasfilename(title=_tr("导出当前形状 JSON", "Export current shape JSON"),
                                         defaultextension=".json",
                                         initialfile=raw.get("name", "shape").replace(" ", "_") + ".json",
                                         filetypes=[("JSON", "*.json")])
        if not p:
            return
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(out, f, indent=2, ensure_ascii=False)
        except Exception as e:
            messagebox.showerror(_tr("导出形状失败", "Export shape failed"), str(e)); return
        self.app.set_status(_tr("已导出形状：%s", "Exported shape: %s") % os.path.basename(p))

    # ------------------------------------------------------------------ #
    # 配色管理
    # ------------------------------------------------------------------ #
    def delete_current_palette(self):
        pal = ns.palette_by_id(self._state(), self.palette_id)
        if not pal:
            return
        if pal.get("builtin"):
            messagebox.showinfo(_tr("删除配色", "Delete palette"),
                                _tr("内置配色不能删除；只能删除自己保存或导入的配色。",
                                    "Built-in palettes cannot be deleted; only your saved or imported palettes can."))
            return
        if not messagebox.askyesno(_tr("删除配色", "Delete palette"),
                                   _tr("删除当前配色「%s」？", "Delete the current palette “%s”?") % pal["name"]):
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
        self.app.set_status(_tr("配色已删除。", "Palette deleted."))

    def rename_current_palette(self):
        st = self._state()
        pal = ns.palette_by_id(st, self.palette_id)
        if not pal:
            return
        if pal.get("builtin"):
            messagebox.showinfo(_tr("重命名配色", "Rename palette"),
                                _tr("内置配色不能重命名；只能重命名自己保存或导入的配色。",
                                    "Built-in palettes cannot be renamed; only your saved or imported palettes can."))
            return
        name = simpledialog.askstring(_tr("重命名配色", "Rename palette"),
                                      _tr("给当前配色起个新名字：", "New name for this palette:"),
                                      initialvalue=pal["name"], parent=self)
        if not name or name.strip() == pal["name"]:
            return
        try:
            with self.app.change("notes.palette.rename", _tr("重命名配色：%s", "Rename palette: %s") % pal["name"]):
                newp = ns.rename_custom_palette(self.app.output_root, pal["id"], name)
        except Exception as e:
            messagebox.showerror(_tr("重命名失败", "Rename failed"), str(e)); return
        self.palette_id = newp["id"]
        self.refresh_all()
        self.app.set_status(_tr("配色已重命名为：%s", "Palette renamed to: %s") % newp["name"])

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
                                           outline=data.get("outline", "#ffffff"),
                                           outline_pct=data.get("outline_pct"))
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
            if pal.get("outline_pct") is not None:
                out["outline_pct"] = pal["outline_pct"]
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
        """新建预设时捕获当前 Notes：没有未应用草稿时记录已应用的半快照 ids；有草稿时记录 studio_draft。"""
        st = self._state()
        if self.fixed_id:
            f = next((x for x in self._fixed if x["id"] == self.fixed_id), None)
            if f:
                return {"palette": "Special", "tap": f["name"], "ln": f["name"],
                        "studio": {"tap": f["id"], "ln": f["id"]}}
        if not self._notes_dirty:
            applied = st.get("applied") or {}
            tap_id, ln_id = applied.get("tap"), applied.get("ln")
            t = ns.scheme_by_id(st, tap_id) if tap_id else None
            l = ns.scheme_by_id(st, ln_id) if ln_id else None
            if not (t or l):
                return None
            pal = ((t or {}).get("palette") or (l or {}).get("palette") or {})
            pal_name = "NoteStudio"
            for p in ns.all_palettes(st):
                if (p["colors"] == pal.get("colors") and p.get("outline") == pal.get("outline")
                        and ns.norm_outline_pct(p.get("outline_pct")) == ns.norm_outline_pct(pal.get("outline_pct"))):
                    pal_name = p["name"]; break
            return {"palette": pal_name,
                    "tap": (t.get("shape") or {}).get("name") if t else None,
                    "ln": (l.get("shape") or {}).get("name") if l else None,
                    "studio": {"tap": tap_id, "ln": ln_id}}
        pal = ns.palette_by_id(st, self.palette_id)
        if not pal:
            return None
        tap_name = self.tap_choice[1] if self.tap_choice[0] == "shape" else self._first_shape_name("tap")
        ln_name = self.ln_choice[1] if self.ln_choice[0] == "shape" else self._first_shape_name("ln")
        return {"palette": pal["name"], "tap": tap_name, "ln": ln_name,
                "studio_draft": {"tap_shape": tap_name, "ln_shape": ln_name, "palette": self.palette_id}}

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
            if getattr(self, "_preview_after_id", None) is not None:
                self.after_cancel(self._preview_after_id)
                self._preview_after_id = None
        except Exception:
            pass
        try:
            shutil.rmtree(self._preview_dir, ignore_errors=True)
        except Exception:
            pass
        super().destroy()


class NotesWorkspace(ttk.Frame):
    """「音符」一级页：两个子标签（预设 Note 方案 / 自定义 Note 方案）共用右侧同一块 7K 大预览。"""

    def __init__(self, parent, model, app, with_designer=True):
        super().__init__(parent)
        self.model = model
        self.app = app
        self._preview_after = None
        # 左右用可拖动的分隔条：拖预览的左边缘就能把预览横向拉大/拉小
        self.paned = ttk.Panedwindow(self, orient="horizontal")
        self.paned.pack(fill="both", expand=True)
        # 共用大预览：右侧常驻，两个子标签都看到同一块；左侧子标签只放各自的控件
        pf = tk.LabelFrame(self.paned, text=_tr("大预览（7K，共用；只预览，不写盘）", "Big preview (7K, shared; preview only)"))
        tk.Label(pf, text=_tr("其他调整项见“贴图调整”标签页", "Other adjustments are on the “Tweaks” tab"),
                 fg="#888", font=("Segoe UI", 8), anchor="w").pack(side="bottom", anchor="w", padx=6, pady=(0, 3))
        self.preview_canvas = tk.Canvas(pf, bg="#16181f", highlightthickness=0, width=470, height=500)
        self.preview_canvas.pack(fill="both", expand=True, padx=4, pady=(4, 0))
        self.preview_canvas.bind("<Configure>", lambda e: self._schedule_sub_refresh(), add="+")
        self.nb = ttk.Notebook(self.paned)
        self.notes = NotesTab(self.nb, model, app, preview_canvas=self.preview_canvas)
        self.nb.add(self.notes, text="预设 Note 方案" if get_lang() == "zh" else "Preset Note schemes")
        self.designer = None
        self.tweaks = None
        if with_designer:
            from data.note_designer_ui import NoteDesignerTab
            self.designer = NoteDesignerTab(self.nb, model, app)
            self.nb.add(self.designer, text="自定义 Note 方案" if get_lang() == "zh" else "Custom Note schemes")
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self._schedule_sub_refresh())
        self.paned.add(self.nb, weight=3)
        self.paned.add(pf, weight=2)
        self.paned.bind("<ButtonRelease-1>", lambda e: self.after_idle(self._clamp_sash), add="+")
        self.paned.bind("<Configure>", lambda e: self.after_idle(self._clamp_sash), add="+")

    def _clamp_sash(self):
        """让分隔条拖动后仍给左侧控件和预览都留出可用宽度。"""
        try:
            w = self.paned.winfo_width()
            max_left = w - 250
            if max_left < 420:
                return
            need = 600
            try:
                need = max(need, self.notes.winfo_reqwidth(),
                           self.designer.winfo_reqwidth() if self.designer is not None else 0)
            except Exception:
                pass
            lo = min(need, max_left)
            pos = self.paned.sashpos(0)
            if pos < lo:
                self.paned.sashpos(0, lo)
            elif pos > max_left:
                self.paned.sashpos(0, max_left)
        except Exception:
            pass

    def _schedule_sub_refresh(self):
        try:
            try:
                self.after_cancel(self._preview_after)
            except Exception:
                pass
            self._preview_after = self.after(100, self.refresh_preview)
        except Exception:
            pass

    def is_designer_active(self):
        try:
            return self.designer is not None and str(self.nb.select()) == str(self.designer)
        except Exception:
            return False

    def schedule_designer_preview(self):
        if self.is_designer_active():
            self._schedule_sub_refresh()

    def refresh_preview(self):
        try:
            if self.is_designer_active():
                if self.designer is not None:
                    self.notes.refresh_designer_preview(self.designer)
            else:
                self.notes.refresh_preview()
        except Exception:
            pass

    def on_shown(self):
        self._schedule_sub_refresh()

    def destroy(self):
        try:
            if getattr(self, "_preview_after", None) is not None:
                self.after_cancel(self._preview_after)
                self._preview_after = None
        except Exception:
            pass
        super().destroy()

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
