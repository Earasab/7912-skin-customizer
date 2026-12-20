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


def _contrast_fg(hex_rgb):
    h = ns.norm_hex_rgb(hex_rgb)
    r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
    return "#111111" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"


class NotesTab(ttk.Frame):
    """Notes：快捷配色（=配色文件库）+ 扁平 Tap/LN 形状 + 我的方案 + 专用方案 + 共用 7K 大预览。"""

    def __init__(self, parent, model, app, preview_canvas=None, swatch_labels=None):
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
        self.whole_choice = None
        self._whole_schemes = []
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
            "配色 + 形状 = 方案。① 配色是一套 9 槽颜色 + 描边（Tap / H / L 共用这一套）；② 形状是一套 Tap 轮廓 + LN 轮廓。"
            " 下面列出的只是内置预设，可在本页选、也可到右侧「自定义 Note 方案」自己编辑配色、形状或描边。",
            "Palette + shape = scheme. ① A palette is one set of 9 colour slots + outline (shared by Tap, H and L); "
            "② a shape is one Tap silhouette + one LN silhouette. The entries below are built-in presets you can pick here, "
            "or edit/create your own palette, shape or outline on the right in “Custom Note schemes”."),
            fg="#555", justify="left", wraplength=560).pack(anchor="w", padx=12, pady=(1, 0))

        # ① 配色（一套 9 槽，同时作用于 Tap + LN） #
        qf = tk.LabelFrame(self, text=_tr("① 配色 — 9 槽颜色 + 描边（Tap 和 LN 共用一套）",
                                          "① Palette — 9 colour slots + outline (one set shared by Tap and LN)"))
        qf.pack(fill="x", padx=12, pady=(4, 3))
        self._quick_row = tk.Frame(qf)
        self._quick_row.pack(fill="x", padx=6, pady=(3, 1))
        self._quick_btns = []
        tools = tk.Frame(qf)
        tools.pack(fill="x", padx=6, pady=(0, 3))
        tk.Button(tools, text=_tr("编辑当前配色…", "Edit current palette…"),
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
        tk.Label(tools, textvariable=self.hint_var, fg="#a15c00", justify="left",
                 wraplength=215).pack(side="left", padx=(8, 0))

        # ② 形状（同属一个“形状”框：Tap 轮廓 + LN 轮廓两半） #
        shf = tk.LabelFrame(self, text=_tr("② 形状 — 一套 = Tap 轮廓 + LN 轮廓（内置预设，可在右侧自定义）",
                                           "② Shape — one set = Tap silhouette + LN silhouette (presets; edit on the right)"))
        shf.pack(fill="x", padx=12, pady=(0, 3))
        shbody = tk.Frame(shf)
        shbody.pack(fill="x", padx=4, pady=(3, 0))
        taphalf = tk.Frame(shbody); taphalf.pack(side="left", fill="both", expand=True, padx=(0, 6))
        tk.Label(taphalf, text=_tr("Tap 轮廓（内置预设）", "Tap silhouette (built-in presets)"),
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.tap_lb = tk.Listbox(taphalf, width=24, height=6, exportselection=False)
        self.tap_lb.pack(fill="x", padx=0, pady=(2, 0))
        self.tap_lb.bind("<<ListboxSelect>>", lambda e: self._on_shape_select("tap"))
        lnhalf = tk.Frame(shbody); lnhalf.pack(side="left", fill="both", expand=True, padx=(6, 0))
        tk.Label(lnhalf, text=_tr("LN 轮廓（内置预设）", "LN silhouette (built-in presets)"),
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.ln_lb = tk.Listbox(lnhalf, width=24, height=6, exportselection=False)
        self.ln_lb.pack(fill="x", padx=0, pady=(2, 0))
        self.ln_lb.bind("<<ListboxSelect>>", lambda e: self._on_shape_select("ln"))
        tk.Label(shf, text=_tr(
            "内置形状各负责半个轮廓；你保存的形状（如 My Shape）一次带 Tap + H + LN 两半，会同时出现在这两列。",
            "Built-ins cover one half each; a shape you save (e.g. My Shape) carries Tap + H + LN together and appears in both columns."),
            fg="#666", font=("Segoe UI", 8), justify="left", wraplength=545).pack(anchor="w", padx=6, pady=(2, 0))
        shrow = tk.Frame(shf); shrow.pack(fill="x", padx=4, pady=(2, 3))
        tk.Button(shrow, text=_tr("删除选中形状…", "Delete selected shape…"), command=self.delete_selected_shape).pack(side="left")
        tk.Label(shrow, text=_tr("（选中的形状只是当前 ② 的一部分；颜色在 ①，两者合成 ③ 的方案）",
                                 "(the selected silhouettes are just part ②; colours live in ① and combine into ③)"),
                 fg="#666", font=("Segoe UI", 8)).pack(side="left", padx=(8, 0))

        # ③ 方案 = ① 配色 + ② 形状；这里才出现“我的方案” #
        schf = tk.LabelFrame(self, text=_tr("③ 方案 = ① 配色 + ② 形状（整套方案：两样搭配的快照）",
                                            "③ Scheme = ① palette + ② shape (whole scheme: a snapshot of that pairing)"))
        schf.pack(fill="both", expand=True, padx=12, pady=(0, 3))
        self.formula_var = tk.StringVar(value="")
        tk.Label(schf, textvariable=self.formula_var, font=("Segoe UI", 10, "bold"), fg="#173a63",
                 justify="left", anchor="w", wraplength=545).pack(fill="x", padx=6, pady=(4, 2))
        srow = tk.Frame(schf); srow.pack(fill="x", padx=4, pady=(0, 3))
        tk.Button(srow, text=_tr("生成并应用\n（Tap + LN）", "Generate &\napply (Tap + LN)"),
                  command=self.generate_and_apply, bg="#2e7d32", fg="white",
                  font=("Segoe UI", 9, "bold"), width=15, height=2).pack(side="left", padx=(0, 4))
        tk.Button(srow, text=_tr("保存当前为整套方案…", "Save current as whole scheme…"),
                  command=self.save_current_scheme).pack(side="left", padx=(0, 4))
        tk.Button(srow, text=_tr("应用选中方案", "Apply selected scheme"), command=self.apply_selected_scheme,
                  bg="#1565c0", fg="white").pack(side="left", padx=(0, 4))
        tk.Button(srow, text=_tr("删除选中方案…", "Delete selected scheme…"),
                  command=self.delete_selected_scheme).pack(side="left", padx=(0, 4))
        tk.Button(srow, text=_tr("刷新", "Refresh"), command=self.refresh_all).pack(side="left")
        tk.Label(schf, text=_tr("我的方案（整套：配色 + Tap 轮廓 + LN 轮廓的快照；选中后再点「应用选中方案」）",
                                "My schemes (whole: palette + Tap silhouette + LN silhouette; select one, then click Apply selected scheme)"),
                 font=("Segoe UI", 8), fg="#555").pack(anchor="w", padx=6, pady=(1, 0))
        self.schemes_lb = tk.Listbox(schf, width=60, height=4, exportselection=False)
        self.schemes_lb.pack(fill="x", padx=6, pady=(1, 2))
        self.schemes_lb.bind("<<ListboxSelect>>", lambda e: self._on_whole_scheme_select())
        self.scheme_info = tk.StringVar(value="")
        tk.Label(schf, textvariable=self.scheme_info, fg="#555", font=("Segoe UI", 8),
                 wraplength=545, justify="left").pack(anchor="w", padx=6, pady=(0, 3))

        # -- 大预览（7K）：在 NotesWorkspace 里由两个子标签共用；单独实例化时回退本地 -- #
        if preview_canvas is None:
            rf = tk.LabelFrame(body, text=_tr("大预览（7K，共用；只预览，不写盘）", "Big preview (7K, shared; preview only)"))
            rf.pack(side="left", fill="both", expand=True)
            preview_canvas = tk.Canvas(rf, bg="#16181f", highlightthickness=0, width=520, height=430)
            preview_canvas.pack(fill="both", expand=True, padx=4, pady=(4, 0))
            swatch_frame = tk.Frame(rf)
            swatch_frame.pack(fill="x", padx=4, pady=(3, 4))
            swatch_labels = {}
            for k in ns.COLOR_KEYS:
                lab = tk.Label(swatch_frame, text=k, width=5, font=("Segoe UI", 8, "bold"), relief="ridge", bd=1)
                lab.pack(side="left", padx=1)
                swatch_labels[k] = lab
        self.preview_canvas = preview_canvas
        self._swatch_labels = swatch_labels if swatch_labels is not None else {}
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
        tk.Button(sfrow, text=_tr("导入外部专用方案…", "Import external special…"),
                  command=self.import_external_special).pack(side="left", padx=(4, 0))
        tk.Label(sf, text=_tr("🔒 O2jam 等固定美术不参与配色 / 描边 / 形状替换",
                              "🔒 O2jam etc.: fixed artwork, not recoloured by palettes"),
                 fg="#666", font=("Segoe UI", 8)).pack(anchor="w", padx=6, pady=(0, 3))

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
            # 半快照是整套方案的内部存储；UI 只列整方案（_whole_schemes）。旧存档的半方案仍可被应用状态/旧预设引用。
            self._tap_schemes = [s for s in st.get("schemes", []) if s.get("kind") == "tap"]
            self._ln_schemes = [s for s in st.get("schemes", []) if s.get("kind") == "ln"]
            self._whole_schemes = ns.all_whole_schemes(st)
            self._fixed = ns.all_fixed_schemes(st)
            applied = st.get("applied") or {}
            fixed_ids = {f["id"] for f in self._fixed}
            applied_fixed = next((fid for fid in (applied.get("tap"), applied.get("ln")) if fid in fixed_ids), None)
            whole_by_id = {w["id"]: w for w in self._whole_schemes}
            if first:
                self.fixed_id = applied_fixed
                if applied_fixed:
                    f = next((x for x in self._fixed if x["id"] == applied_fixed), None)
                    self.fixed_var.set(f["name"] if f else "")
                else:
                    match = next((w for w in self._whole_schemes
                                  if w.get("tap_scheme") == applied.get("tap") and w.get("ln_scheme") == applied.get("ln")), None)
                    if match:
                        self._use_whole(match["id"])
                    else:
                        # 旧版半方案的应用状态：仍按快照预览（不把它们列进“我的方案”）
                        if applied.get("tap") and any(s["id"] == applied.get("tap") for s in self._tap_schemes):
                            self.tap_choice = ("scheme", applied.get("tap"))
                        if applied.get("ln") and any(s["id"] == applied.get("ln") for s in self._ln_schemes):
                            self.ln_choice = ("scheme", applied.get("ln"))
            else:
                if self.fixed_id and self.fixed_id not in fixed_ids:
                    self.fixed_id = None
                    self.fixed_var.set("")
                if self.whole_choice:
                    w = whole_by_id.get(self.whole_choice)
                    if w:
                        self.tap_choice = ("scheme", w["tap_scheme"]); self.ln_choice = ("scheme", w["ln_scheme"])
                    else:
                        self.whole_choice = None
                if self.tap_choice[0] == "scheme" and not any(s["id"] == self.tap_choice[1] for s in self._tap_schemes):
                    self.tap_choice = ("shape", self._first_shape_name("tap")); self.whole_choice = None
                if self.ln_choice[0] == "scheme" and not any(s["id"] == self.ln_choice[1] for s in self._ln_schemes):
                    self.ln_choice = ("shape", self._first_shape_name("ln")); self.whole_choice = None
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
                if (prev.get("tap") or prev.get("ln")) and not applied.get("tap") and not applied.get("ln"):
                    self.whole_choice = None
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
            self.schemes_lb.selection_clear(0, tk.END)
            if self.whole_choice:
                for i, w in enumerate(self._whole_schemes):
                    if w["id"] == self.whole_choice:
                        self.schemes_lb.selection_set(i); self.schemes_lb.see(i); break
            self._initialized = True
            self._prev_applied = dict(applied)
        finally:
            self._busy = False
        self.scheme_info.set(_tr("共 %d 个整套方案；选中后点「应用选中方案」。",
                                 "%d whole scheme(s); select one and click Apply selected scheme.") % len(self._whole_schemes))
        self.refresh_preview()

    def _use_whole(self, wid):
        w = ns.whole_scheme_by_id(self._state(), wid)
        if not w:
            self.whole_choice = None
            return None
        self.whole_choice = wid
        self.tap_choice = ("scheme", w["tap_scheme"])
        self.ln_choice = ("scheme", w["ln_scheme"])
        self.fixed_id = None
        half = ns.scheme_by_id(self._state(), w["tap_scheme"])
        pid = self._palette_id_for_snapshot((half or {}).get("palette"))
        if pid:
            self.palette_id = pid
        return w

    def _palette_id_for_snapshot(self, pal):
        if not isinstance(pal, dict):
            return None
        for p in self._palettes:
            if (all(ns.norm_hex_rgba((p.get("colors") or {}).get(k), "#ffffffff") ==
                    ns.norm_hex_rgba((pal.get("colors") or {}).get(k), "#ffffffff") for k in ns.COLOR_KEYS)
                    and ns.norm_hex_rgb(p.get("outline"), ns.OUTLINE_DEFAULT) ==
                    ns.norm_hex_rgb(pal.get("outline"), ns.OUTLINE_DEFAULT)):
                return p["id"]
        return None

    def _leave_whole_for_edit(self):
        """选中整套方案后改形状：把整套方案展开回当前配色 + 两半原始轮廓，避免悄悄混入旧半快照。"""
        if not self.whole_choice:
            return
        st = self._state(); w = ns.whole_scheme_by_id(st, self.whole_choice)
        self.whole_choice = None
        if not w:
            return
        wt = ns.scheme_by_id(st, w["tap_scheme"]); wl = ns.scheme_by_id(st, w["ln_scheme"])
        self.tap_choice = ("shape", ((wt or {}).get("shape") or {}).get("name") or self._first_shape_name("tap"))
        self.ln_choice = ("shape", ((wl or {}).get("shape") or {}).get("name") or self._first_shape_name("ln"))
        pid = self._palette_id_for_snapshot((wt or {}).get("palette") or (wl or {}).get("palette"))
        if pid:
            self.palette_id = pid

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
        self.schemes_lb.delete(0, tk.END)
        for s in self._whole_schemes:
            self.schemes_lb.insert(tk.END, s["name"])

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

    def _select_palette(self, pid):
        if self._busy:
            return
        self._notes_dirty = True
        self.palette_id = pid
        self.whole_choice = None
        self.fixed_id = None
        # 若当前选的是已保存方案，先回到其形状，再用新配色预览
        if self.tap_choice[0] == "scheme":
            nm = self._scheme_shape_name(self.tap_choice[1], "tap")
            sh = ns.shape_by_name(self._state(), nm, "tap") if nm else None
            if sh:
                self.tap_choice = ("shape", sh["name"])
        if self.ln_choice[0] == "scheme":
            nm = self._scheme_shape_name(self.ln_choice[1], "ln")
            sh = ns.shape_by_name(self._state(), nm, "ln") if nm else None
            if sh:
                self.ln_choice = ("shape", sh["name"])
        self._busy = True
        try:
            self._rebuild_palette_cards()
            self.schemes_lb.selection_clear(0, tk.END)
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
        self._leave_whole_for_edit()
        self._rebuild_palette_cards()
        self._notes_dirty = True
        self._active_shape = which
        lb = self.tap_lb if which == "tap" else self.ln_lb
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        sel = lb.curselection()
        if not sel or sel[0] >= len(arr):
            return
        name = arr[sel[0]]["name"]
        self.whole_choice = None
        if which == "tap":
            self.tap_choice = ("shape", name)
        else:
            self.ln_choice = ("shape", name)
        self.schemes_lb.selection_clear(0, tk.END)
        self.fixed_id = None
        self.fixed_var.set("")
        self.refresh_preview()

    def _on_whole_scheme_select(self):
        if self._busy:
            return
        sel = self.schemes_lb.curselection()
        if not sel or sel[0] >= len(self._whole_schemes):
            return
        self._notes_dirty = True
        w = self._use_whole(self._whole_schemes[sel[0]]["id"])
        if not w:
            return
        self.tap_lb.selection_clear(0, tk.END); self.ln_lb.selection_clear(0, tk.END)
        self.fixed_var.set("")
        self._rebuild_palette_cards()
        sel_lb = self.schemes_lb
        sel_i = sel[0]
        sel_lb.selection_clear(0, tk.END)
        sel_lb.selection_set(sel_i)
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
            self._draw_overrides(ov, cand)
            self._update_hint(cand)
            self._update_formula(cand)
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
        self._update_swatches(cand)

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
            key = json.dumps(spec, sort_keys=True, ensure_ascii=False, default=str)
            ov = self._designer_preview_cache.get(key)
            if ov is None:
                sub = os.path.join(self._preview_dir, "d%d" % len(self._designer_preview_cache))
                ov = ns.preview_overrides(self.app.output_root, sub,
                                          tap_shape=spec["tap"], ln_shape=spec["ln"],
                                          tap_palette=spec["palette"], ln_palette=spec["palette"])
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
                self.hint_var.set(_tr("提示：Tap 1/2/S 同色，建议改用留缝形状（如 Tap- bold (Separated)）",
                                      "Hint: Tap 1/2/S share one colour — use a separated/gapped shape (e.g. Tap- bold (Separated))"))
                return
        self.hint_var.set(_tr("候选预览：只改预览，不写盘", "Candidate preview: preview only, nothing written"))

    def _palette_display_name(self, pal):
        if not isinstance(pal, dict):
            return "—"
        colors = pal.get("colors") or {}
        outline = pal.get("outline", ns.OUTLINE_DEFAULT)
        for p in self._palettes:
            pc = p.get("colors") or {}
            if (all(ns.norm_hex_rgba(pc.get(k), "#ffffffff") == ns.norm_hex_rgba(colors.get(k), "#ffffffff")
                    for k in ns.COLOR_KEYS)
                    and ns.norm_hex_rgb(p.get("outline"), ns.OUTLINE_DEFAULT) == ns.norm_hex_rgb(outline, ns.OUTLINE_DEFAULT)):
                return p["name"]
        return _tr("已保存配色", "saved palette")

    def _update_formula(self, cand):
        """把“配色 + 形状 = 方案”直接写在左页：当前候选的三个组成。"""
        try:
            if cand.get("fixed"):
                self.formula_var.set(_tr("当前预览：专用方案（固定彩色位图，不参与 ①配色 + ②形状）",
                                         "Current preview: special scheme (fixed artwork; does not use ① palette + ② shape)"))
                return
            t = cand.get("tap") or {}; l = cand.get("ln") or {}
            tsh = (t.get("shape") or {}).get("name") or "—"
            lsh = (l.get("shape") or {}).get("name") or "—"
            tn = self._palette_display_name(t.get("palette") or cand.get("palette"))
            ln = self._palette_display_name(l.get("palette") or cand.get("palette"))
            ptxt = tn if tn == ln else "%s / %s" % (tn, ln)
            prefix = _tr("已选整套方案：", "Selected whole scheme: ") if self.whole_choice else ""
            self.formula_var.set(_tr("%s配色「%s」 + 形状「Tap: %s / LN: %s」 = 方案",
                                     "%spalette “%s” + shape “Tap: %s / LN: %s” = scheme") % (prefix, ptxt, tsh, lsh))
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # 方案生成 / 应用
    # ------------------------------------------------------------------ #
    def _palette_snapshot(self, pal):
        return {"colors": {k: ns.norm_hex_rgba((pal.get("colors") or {}).get(k), "#ffffffff") for k in ns.COLOR_KEYS},
                "outline": ns.norm_hex_rgb(pal.get("outline"), ns.OUTLINE_DEFAULT)}

    def _whole_from_candidate(self, name=None):
        """当前配方（配色 + Tap 轮廓 + LN 轮廓）→ 整套方案；相同搭配已保存过时直接复用。"""
        st = self._state()
        if self.whole_choice:
            w = ns.whole_scheme_by_id(st, self.whole_choice)
            if w:
                return w
            self.whole_choice = None
        if self.tap_choice[0] != "shape" or self.ln_choice[0] != "shape":
            return None
        pal = ns.palette_by_id(st, self.palette_id)
        if not pal:
            raise ValueError("palette not found")
        snap = self._palette_snapshot(pal)
        for w in self._whole_schemes:
            wt = ns.scheme_by_id(st, w.get("tap_scheme")); wl = ns.scheme_by_id(st, w.get("ln_scheme"))
            if not wt or not wl:
                continue
            if ((wt.get("shape") or {}).get("name") == self.tap_choice[1]
                    and (wl.get("shape") or {}).get("name") == self.ln_choice[1]
                    and wt.get("palette") == snap and wl.get("palette") == snap):
                self.whole_choice = w["id"]
                self.tap_choice = ("scheme", w["tap_scheme"]); self.ln_choice = ("scheme", w["ln_scheme"])
                return w
        w = ns.save_whole_scheme(self.app.output_root, self.tap_choice[1], self.ln_choice[1],
                                 self.palette_id, name=name)
        self.whole_choice = w["id"]
        self.tap_choice = ("scheme", w["tap_scheme"]); self.ln_choice = ("scheme", w["ln_scheme"])
        self._notes_dirty = True
        return w

    def _ensure_scheme(self, which):
        # 旧版半方案的兼容路径：仅当旧应用状态/旧候选直接引用半快照时用到
        root = self.app.output_root
        self._notes_dirty = True
        state = self._state()
        choice = self.tap_choice if which == "tap" else self.ln_choice
        if choice[0] == "scheme":
            s = ns.scheme_by_id(state, choice[1])
            if s:
                return s["id"]
        shape_name = choice[1]
        out = ns.generate_schemes(root, tap_shape=shape_name if which == "tap" else None,
                                  ln_shape=shape_name if which == "ln" else None,
                                  palette_id=self.palette_id, tap=(which == "tap"), ln=(which == "ln"))
        s = out[which]
        if which == "tap":
            self.tap_choice = ("scheme", s["id"])
        else:
            self.ln_choice = ("scheme", s["id"])
        return s["id"]

    def save_current_scheme(self):
        if self.whole_choice:
            w = ns.whole_scheme_by_id(self._state(), self.whole_choice)
            if w:
                self.app.set_status(_tr("当前已经是保存的整套方案：%s", "This whole scheme is already saved: %s") % w["name"])
                return
        if self.tap_choice[0] != "shape" or self.ln_choice[0] != "shape":
            messagebox.showinfo(_tr("保存方案", "Save scheme"),
                                _tr("当前没有新的「配色 + 形状」搭配可保存。", "There is no new palette + shape pairing to save."))
            return
        st = self._state(); pal = ns.palette_by_id(st, self.palette_id)
        if not pal:
            return
        default = "%s · %s + %s" % (pal["name"], self.tap_choice[1], self.ln_choice[1])
        name = simpledialog.askstring(_tr("保存为整套方案", "Save as whole scheme"),
                                      _tr("给这套「配色 + 形状」起个名字：", "Name this palette + shape scheme:"),
                                      initialvalue=default, parent=self)
        if not name:
            return
        try:
            w = self._whole_from_candidate(name=name)
        except Exception as e:
            messagebox.showerror(_tr("保存方案失败", "Could not save scheme"), str(e)); return
        self.refresh_all()
        self.app.set_status(_tr("已保存整套方案：%s（配色 + Tap 轮廓 + LN 轮廓）",
                                "Saved whole scheme: %s (palette + Tap silhouette + LN silhouette)") % w["name"])

    def apply_selected_scheme(self):
        sel = self.schemes_lb.curselection()
        if not sel or sel[0] >= len(self._whole_schemes):
            messagebox.showinfo(_tr("应用方案", "Apply scheme"),
                                _tr("请先在「我的方案」列表里选中一个整套方案。", "Select a whole scheme in “My schemes” first."))
            return
        w = self._use_whole(self._whole_schemes[sel[0]]["id"])
        if not w:
            return
        self.tap_lb.selection_clear(0, tk.END); self.ln_lb.selection_clear(0, tk.END)
        self.fixed_var.set("")
        self._apply_studio(w["tap_scheme"], w["ln_scheme"], _tr("应用整套方案：%s", "Apply whole scheme: %s") % w["name"])

    def generate_and_apply(self):
        try:
            st = self._state()
            if self.whole_choice:
                w = ns.whole_scheme_by_id(st, self.whole_choice)
                if not w:
                    self.whole_choice = None; raise ValueError("saved scheme not found")
            elif self.tap_choice[0] == "shape" and self.ln_choice[0] == "shape":
                w = self._whole_from_candidate()
                if not w:
                    raise ValueError("not a complete palette + shape pairing")
            else:
                w = None
            if w:
                tid, lid = w["tap_scheme"], w["ln_scheme"]
                label = _tr("生成并应用整套方案：%s", "Generate & apply whole scheme: %s") % w["name"]
            else:
                # 旧版半快照候选兼容
                tid = self._ensure_scheme("tap"); lid = self._ensure_scheme("ln")
                label = _tr("生成并应用 Notes 方案", "Generate & apply notes scheme")
            self.fixed_id = None
        except Exception as e:
            messagebox.showerror(_tr("应用失败", "Apply failed"), str(e)); return
        self.refresh_all()
        self._apply_studio(tap_id=tid, ln_id=lid, label=label)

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
        sel = self.schemes_lb.curselection()
        if not sel or sel[0] >= len(self._whole_schemes):
            messagebox.showinfo(_tr("删除方案", "Delete scheme"), _tr("请先在「我的方案」里选中一个整套方案。", "Select a whole scheme first."))
            return
        w = self._whole_schemes[sel[0]]
        applied = self._state().get("applied") or {}
        in_use = {w.get("tap_scheme"), w.get("ln_scheme")} & {applied.get("tap"), applied.get("ln")}
        if in_use:
            messagebox.showinfo(_tr("删除方案", "Delete scheme"),
                                _tr("这个方案正在应用，不能删除。请先应用另一个整套方案，再回来删除它。",
                                    "This scheme is currently applied and cannot be deleted. Apply another whole scheme first."))
            return
        if not messagebox.askyesno(_tr("删除方案", "Delete scheme"),
                                   _tr("删除整套方案「%s」？\n它保存的配色与形状快照也会移除；配色库和形状库里的条目不受影响。",
                                       "Delete whole scheme “%s”?\nIts palette + shape snapshots are removed; the palette and shape libraries are untouched.") % w["name"]):
            return
        try:
            ns.delete_scheme(self.app.output_root, w["id"])
        except Exception as e:
            messagebox.showerror(_tr("删除方案失败", "Could not delete scheme"), str(e)); return
        if self.whole_choice == w["id"]:
            self.whole_choice = None
            self.tap_choice = ("shape", self._first_shape_name("tap"))
            self.ln_choice = ("shape", self._first_shape_name("ln"))
        self.refresh_all()
        self.app.set_status(_tr("整套方案已删除（配色库/形状库仍保留）。", "Whole scheme deleted (palette & shape libraries remain)."))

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
        ws = getattr(self.app, "tab_notes", None)
        designer = getattr(ws, "designer", None)
        if designer is None or not hasattr(designer, "load_palette"):
            return
        blank = {"name": "", "outline": ns.OUTLINE_DEFAULT,
                 "colors": {k: "#ffffffff" for k in ns.COLOR_KEYS}}
        designer.load_palette(blank)
        ws.show_designer()
        self.app.set_status(_tr(
            "已在「自定义 Note 方案」的九格载入新的默认配色（全白 100%）；改完颜色/不透明度/描边后，用「保存当前设计为… → 配色」保存。",
            "A fresh default palette (white, 100%) is loaded into the nine-grid in Custom Note schemes; after editing colours, opacity "
            "or outline, save it with “Save current design as… → palette”."))

    def edit_current_palette(self):
        pal = ns.palette_by_id(self._state(), self.palette_id)
        if not pal:
            return
        ws = getattr(self.app, "tab_notes", None)
        designer = getattr(ws, "designer", None)
        if designer is None or not hasattr(designer, "load_palette"):
            return
        designer.load_palette(pal)
        ws.show_designer()
        self.app.set_status(_tr(
            "已把配色「%s」载入「自定义 Note 方案」的九格；改颜色/不透明度/描边后，用「保存当前设计为… → 配色」保存为新配色。",
            "Loaded palette “%s” into the nine-grid in Custom Note schemes; edit colours, opacity or outline, then save it "
            "with “Save current design as… → palette” as a new palette.") % pal["name"])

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
        """供新建预设时捕获当前 Notes 选择：整套方案记录 studio ids；未保存的搭配记录 studio_draft。"""
        st = self._state()
        if self.fixed_id:
            f = next((x for x in self._fixed if x["id"] == self.fixed_id), None)
            if f:
                return {"palette": "Special", "tap": f["name"], "ln": f["name"],
                        "studio": {"tap": f["id"], "ln": f["id"]}}
        tap_id = ln_id = None
        if self.whole_choice:
            w = ns.whole_scheme_by_id(st, self.whole_choice)
            if w:
                tap_id, ln_id = w["tap_scheme"], w["ln_scheme"]
        else:
            tap_id = self.tap_choice[1] if self.tap_choice[0] == "scheme" else None
            ln_id = self.ln_choice[1] if self.ln_choice[0] == "scheme" else None
        t = ns.scheme_by_id(st, tap_id) if tap_id else None
        l = ns.scheme_by_id(st, ln_id) if ln_id else None
        if not (t or l):
            if not self._notes_dirty:
                return None
            pal = ns.palette_by_id(st, self.palette_id)
            if not pal:
                return None
            tap_name = self.tap_choice[1] if self.tap_choice[0] == "shape" else self._first_shape_name("tap")
            ln_name = self.ln_choice[1] if self.ln_choice[0] == "shape" else self._first_shape_name("ln")
            return {"palette": pal["name"], "tap": tap_name, "ln": ln_name,
                    "studio_draft": {"tap_shape": tap_name, "ln_shape": ln_name, "palette": self.palette_id}}
        pal = ((t or {}).get("palette") or (l or {}).get("palette") or {})
        pal_name = "NoteStudio"
        for p in ns.all_palettes(st):
            if p["colors"] == pal.get("colors") and p.get("outline") == pal.get("outline"):
                pal_name = p["name"]; break
        return {"palette": pal_name,
                "tap": (t.get("shape") or {}).get("name") if t else None,
                "ln": (l.get("shape") or {}).get("name") if l else None,
                "studio": {"tap": tap_id, "ln": ln_id}}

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
        self.preview_canvas = tk.Canvas(pf, bg="#16181f", highlightthickness=0, width=470, height=500)
        self.preview_canvas.pack(fill="both", expand=True, padx=4, pady=(4, 0))
        self.preview_canvas.bind("<Configure>", lambda e: self._schedule_sub_refresh(), add="+")
        self.swatch_frame = tk.Frame(pf)
        self.swatch_frame.pack(fill="x", padx=4, pady=(3, 4))
        self._swatch_labels = {}
        for k in ns.COLOR_KEYS:
            lab = tk.Label(self.swatch_frame, text=k, width=5, font=("Segoe UI", 8, "bold"), relief="ridge", bd=1)
            lab.pack(side="left", padx=1)
            self._swatch_labels[k] = lab
        self.nb = ttk.Notebook(self.paned)
        self.notes = NotesTab(self.nb, model, app, preview_canvas=self.preview_canvas, swatch_labels=self._swatch_labels)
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
