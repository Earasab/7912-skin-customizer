# -*- coding: utf-8 -*-
"""Notes 页（新模型）：快捷配色栏 / 扁平 Tap+LN 形状 / 共用 7K 大预览 / 方案 / 专用方案。"""
from collections import OrderedDict
import json
import os
import shutil
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

from data.i18n import get_lang
from data import note_studio as ns
from data import column_colors as cc
from data.autohide import AutoHideScrollbar

BG_DARK = "#181a20"
PREVIEW_CACHE_LIMIT = 24


def _tr(zh, en):
    return zh if get_lang() == "zh" else en


class NotesTab(ttk.Frame):
    """Notes：① 配色 + ② 形状 + 专用方案；候选/草稿画到主窗口右侧共用预览。"""

    def __init__(self, parent, model, app, preview_canvas=None):
        super().__init__(parent)
        self.model = model
        self.app = app
        self._busy = True
        self._initialized = False
        self._prev_applied = {}
        self._notes_dirty = False
        self._preview_dir = tempfile.mkdtemp(prefix="ns-notes-prev-")
        self._preview_cache = OrderedDict()
        self._designer_preview_cache = OrderedDict()
        self._preview_cache_dirs = {}
        self._designer_cache_dirs = {}
        self._preview_serial = 0
        self._pending_cache_drops = []
        self._preview_root = None
        self._preview_ini = None
        self._preview_keys = 4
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
            "先选配色和形状，再分别点「应用配色」「应用形状」。两者叠加成最终效果，互不覆盖；"
            "要微调、导入或新建，请切到上方「自定义 Note 方案」。",
            "Pick a palette and a shape, then click Apply palette and Apply shape separately. They stack into the "
            "final look without replacing each other. To edit, import or create your own, switch to “Custom Note "
            "schemes” above."),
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
        qf = tk.LabelFrame(self, text=_tr("① 配色 — 9 槽颜色 + 共享描边",
                                          "① Palette — 9 colours + shared outline"))
        qf.pack(fill="x", padx=12, pady=(4, 3))
        quick_wrap = tk.Frame(qf)
        quick_wrap.pack(fill="x", padx=6, pady=(3, 1))
        self._quick_canvas = tk.Canvas(quick_wrap, height=35, highlightthickness=0, borderwidth=0)
        self._quick_xbar = ttk.Scrollbar(quick_wrap, orient="horizontal", command=self._quick_canvas.xview)
        self._quick_canvas.pack(fill="x")
        self._quick_xbar.pack(fill="x")
        self._quick_xscroll = AutoHideScrollbar(self._quick_xbar)
        self._quick_canvas.configure(xscrollcommand=self._quick_xscroll.set)
        self._quick_row = tk.Frame(self._quick_canvas)
        self._quick_win = self._quick_canvas.create_window((0, 0), window=self._quick_row, anchor="nw")
        self._quick_row.bind("<Configure>", lambda e: self._quick_canvas.configure(scrollregion=self._quick_canvas.bbox("all")))
        self._quick_canvas.bind("<Configure>", lambda e: self._quick_canvas.itemconfigure(self._quick_win, height=e.height))
        self._quick_btns = []
        tools = tk.Frame(qf)
        tools.pack(fill="x", padx=6, pady=(0, 3))
        tk.Button(tools, text=_tr("应用配色", "Apply palette"), command=self.apply_palette,
                  bg="#2e7d32", fg="white", font=("Segoe UI", 9, "bold"), padx=12).pack(side="left", padx=(0, 4))
        # Edit / rename / delete are right-click actions on a palette card.
        import_export = tk.Menubutton(tools, text=_tr("导入导出 ▾", "Import / Export ▾"), relief="raised")
        ie = tk.Menu(import_export, tearoff=0)
        ie.add_command(label=_tr("导入配色 JSON…", "Import palette JSON…"), command=self.import_palette)
        ie.add_command(label=_tr("导出当前配色 JSON…", "Export current palette JSON…"), command=self.export_current_palette)
        import_export.configure(menu=ie)
        import_export.pack(side="left", padx=(0, 4))
        self.column_mode_btn = tk.Button(tools, text="4K 分轨 ⇄", command=self.toggle_4k_column_mode,
                                         relief="raised", padx=6)
        self.column_mode_btn.pack(side="left", padx=(2, 4))
        self._update_column_mode_button()
        self.hint_var = tk.StringVar(value="")
        self._hint_lbl = tk.Label(qf, textvariable=self.hint_var, fg="#a15c00", justify="left",
                                  anchor="w", wraplength=560)
        # Packed only while there is a real warning/status to show; preview baselines stay silent.

        # ② 形状（同属一个“形状”框：Tap 形状 + LN 形状两半） #
        shf = tk.LabelFrame(self, text=_tr("② 形状 — Tap + LN 各选一个，合成一套",
                                           "② Shape — pick one Tap and one LN to form a set"))
        shf.pack(fill="x", padx=12, pady=(0, 3))
        shbody = tk.Frame(shf)
        shbody.pack(fill="x", padx=4, pady=(3, 0))
        taphalf = tk.Frame(shbody); taphalf.pack(side="left", fill="both", expand=True, padx=(0, 6))
        tk.Label(taphalf, text=_tr("Tap 形状", "Tap shapes"),
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.tap_lb = tk.Listbox(taphalf, width=24, height=6, exportselection=False)
        self.tap_lb.pack(fill="x", padx=0, pady=(2, 0))
        self.tap_lb.bind("<<ListboxSelect>>", lambda e: self._on_shape_select("tap"))
        self.tap_lb.bind("<Button-3>", lambda e: self._show_shape_menu(e, "tap"))
        self.tap_lb.bind("<Control-Button-1>", lambda e: self._show_shape_menu(e, "tap"))
        lnhalf = tk.Frame(shbody); lnhalf.pack(side="left", fill="both", expand=True, padx=(6, 0))
        tk.Label(lnhalf, text=_tr("LN 形状", "LN shapes"),
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.ln_lb = tk.Listbox(lnhalf, width=24, height=6, exportselection=False)
        self.ln_lb.pack(fill="x", padx=0, pady=(2, 0))
        self.ln_lb.bind("<<ListboxSelect>>", lambda e: self._on_shape_select("ln"))
        self.ln_lb.bind("<Button-3>", lambda e: self._show_shape_menu(e, "ln"))
        self.ln_lb.bind("<Control-Button-1>", lambda e: self._show_shape_menu(e, "ln"))
        tk.Label(shf, text=_tr(
            "Tap 形状含 Tap 与 H；LN 形状含 H 与 L。两者都有 H 时，用 LN 的 H。",
            "Tap shapes cover Tap + H; LN shapes cover H + L. If both include H, the LN head wins."),
            fg="#666", font=("Segoe UI", 8), justify="left", wraplength=545).pack(anchor="w", padx=6, pady=(2, 0))
        shrow = tk.Frame(shf); shrow.pack(fill="x", padx=4, pady=(2, 3))
        tk.Button(shrow, text=_tr("应用形状", "Apply shape"), command=self.apply_shape,
                  bg="#2e7d32", fg="white", font=("Segoe UI", 9, "bold"), padx=12).pack(side="left", padx=(0, 4))
        # Shape actions are right-click menus on the Tap / LN rows; built-ins omit Edit.
        shape_io = tk.Menubutton(shrow, text=_tr("导入导出 ▾", "Import / Export ▾"), relief="raised")
        sio = tk.Menu(shape_io, tearoff=0)
        sio.add_command(label=_tr("导入形状 JSON…", "Import shape JSON…"), command=self.import_shape_json)
        sio.add_command(label=_tr("导出当前形状 JSON…", "Export current shape JSON…"), command=self.export_current_shape)
        shape_io.configure(menu=sio)
        shape_io.pack(side="left")

        # 主程序总是传入右侧常驻画布；单独实例化时回退本地画布，不写死键数。
        if preview_canvas is None:
            rf = tk.Frame(self)
            rf.pack(side="right", fill="both", expand=True)
            preview_canvas = tk.Canvas(rf, bg="#16181f", highlightthickness=0, width=520, height=430)
            preview_canvas.pack(fill="both", expand=True, padx=4, pady=(4, 0))
        self.preview_canvas = preview_canvas
        self.preview_canvas.bind("<Configure>", lambda e: self._schedule_preview(), add="+")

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
        self.fixed_cb.bind("<Button-3>", self._show_fixed_menu)
        self.fixed_cb.bind("<Control-Button-1>", self._show_fixed_menu)
        try:
            popdown = str(self.fixed_cb.tk.call("ttk::combobox::PopdownWindow", self.fixed_cb))
            pop_list = popdown + ".f.l"
            pop_tag = "FixedSchemePopup_%x" % id(self)
            tags = tuple(str(tag) for tag in self.fixed_cb.tk.call("bindtags", pop_list))
            self.fixed_cb.tk.call("bindtags", pop_list, tags + (pop_tag,))
            self.fixed_cb.bind_class(pop_tag, "<Button-3>", self._show_fixed_menu)
            self.fixed_cb.bind_class(pop_tag, "<Control-Button-1>", self._show_fixed_menu)
        except tk.TclError:
            pass
        tk.Button(sfrow, text=_tr("应用专用方案", "Apply special"), command=self.apply_fixed,
                  bg="#ef6c00", fg="white").pack(side="left", padx=(4, 0))
        tk.Button(sfrow, text=_tr("导入外部专用方案（选文件夹）…", "Import external special (choose folder)…"),
                  command=self.import_external_special).pack(side="left", padx=(4, 0))
        tk.Label(sf, text=_tr("O2jam 等固定美术不参与配色、描边或形状替换。",
                              "O2jam and other fixed artwork ignore palettes, outlines and shapes."),
                 fg="#666", font=("Segoe UI", 8)).pack(anchor="w", padx=6, pady=(0, 3))
        tk.Label(sf, text=_tr(
            "导入：选一个扁平文件夹（不要子文件夹），放入 mania-note1.png、mania-note2.png、mania-noteS.png，"
            "以及 mania-note1L.png、mania-note2L.png、mania-noteSL.png"
            "（或从 mania-note1L-0.png 起各自连续编号的动画帧）。"
            "mania-note1H.png、mania-note2H.png、mania-noteSH.png 可选，缺失时用对应 Tap 图。",
            "Import: choose ONE flat folder (no subfolders). Put mania-note1.png, mania-note2.png, mania-noteS.png, "
            "plus mania-note1L.png, mania-note2L.png, mania-noteSL.png (or consecutive frames starting at "
            "mania-note1L-0.png, numbered separately for 1L/2L/SL). Optional: mania-note1H.png, mania-note2H.png, "
            "mania-noteSH.png; if absent, the matching Tap image is used."),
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
            self._update_column_mode_button()
        finally:
            self._busy = False
        self.refresh_preview()

    def _update_column_mode_button(self):
        mode = cc.mode_for_root(self.app.output_root)
        if mode is None:
            text = _tr("4K 分轨：自定义 ⇄", "4K lanes: Custom ⇄")
        else:
            text = _tr("4K 分轨：%s ⇄", "4K lanes: %s ⇄") % cc.label(mode, get_lang() == "zh")
        self.column_mode_btn.configure(text=text)

    def toggle_4k_column_mode(self):
        """Swap lanes 2 and 4 in the live 4K skin.ini; node/light/key mappings move together."""
        root = self.app.output_root
        before = cc.mode_for_root(root)
        if before is None:
            messagebox.showinfo(_tr("4K 分轨设色", "4K lane colours"),
                                _tr("当前 skin.ini 的 4K 分轨不是标准的左右分色或内外分色，未改动。",
                                    "The current 4K skin.ini is neither standard Left/Right nor Inside/Outside; nothing changed."))
            return None
        target = cc.other_mode(before)
        label = _tr("切换 4K 分轨设色：%s → %s", "Switch 4K lane colours: %s → %s") % (
            cc.label(before, get_lang() == "zh"), cc.label(target, get_lang() == "zh"))

        def op(r):
            from data.ini_model import SkinIni
            path = os.path.join(r, "skin.ini")
            ini = SkinIni.load(path)
            info = cc.toggle_ini(ini)
            if not info.get("ok"):
                raise ValueError(info.get("error") or "4K lane colour switch failed")
            ini.save(path)
            info["written"] = ["skin.ini"]
            return info

        return self._finish_studio_apply(label, op, tag="notes.column_colors.toggle")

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
        if getattr(self, "_quick_add_btn", None) is not None:
            self._quick_add_btn.destroy()
            self._quick_add_btn = None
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
                w.bind("<Button-3>", lambda e, pid=p["id"]: self._show_palette_menu(e, pid))
                w.bind("<Control-Button-1>", lambda e, pid=p["id"]: self._show_palette_menu(e, pid))
            card.pack(side="left", padx=(0, 6), pady=1)
            self._quick_btns.append(card)
        if not self._palettes:
            tk.Label(self._quick_row, text=_tr("（暂无配色）", "(no palettes)")).pack(side="left")
        add = tk.Button(self._quick_row, text="+", width=3, height=1, padx=0, pady=0,
                        bg="#e4e4e4", activebackground="#d0d0d0", fg="#555555",
                        font=("Segoe UI", 11, "bold"), relief="groove", bd=1,
                        command=self._goto_new_palette)
        add.pack(side="left", padx=(2, 6), pady=1)
        self._quick_add_btn = add

    def _set_hint(self, text):
        """Show a hint only when it carries real information (not 'preview does not save')."""
        self.hint_var.set(text)
        try:
            if text:
                if not self._hint_lbl.winfo_manager():
                    self._hint_lbl.pack(fill="x", padx=8, pady=(0, 3))
            elif self._hint_lbl.winfo_manager():
                self._hint_lbl.pack_forget()
        except Exception:
            pass

    def _goto_new_palette(self):
        """The palette “+” opens the designer in new-palette mode without saving anything."""
        ws = getattr(self.app, "tab_notes", None)
        if ws is None or not hasattr(ws, "show_designer"):
            return
        ws.show_designer()
        designer = getattr(ws, "designer", None)
        if designer is not None:
            designer.edit_palette_id = None
            try:
                designer.edit_palette_var.set(designer._edit_placeholder)
            except Exception:
                pass

    def _goto_new_shape(self):
        ws = getattr(self.app, "tab_notes", None)
        if ws is not None and hasattr(ws, "show_designer"):
            designer = getattr(ws, "designer", None)
            if designer is not None:
                designer.edit_shape_id = None
                designer.edit_shape_kind = None
            ws.show_designer()

    def _show_palette_menu(self, event, pid):
        """Right-click a palette card: edit / rename / delete that palette."""
        if self._busy:
            return "break"
        self._select_palette(pid)
        pal = ns.palette_by_id(self._state(), pid)
        if not pal:
            return "break"
        menu = tk.Menu(self, tearoff=0)
        if not pal.get("builtin"):
            menu.add_command(label=_tr("编辑配色…", "Edit palette…"),
                             command=lambda: self.edit_palette_by_id(pid))
        menu.add_command(label=_tr("重命名配色…", "Rename palette…"),
                         command=self.rename_current_palette)
        if not pal.get("builtin"):
            menu.add_command(label=_tr("删除配色…", "Delete palette…"),
                             command=self.delete_current_palette)
        self._context_menu = menu
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                menu.grab_release()
            except Exception:
                pass
        return "break"

    def edit_palette_by_id(self, pid):
        """Open Custom Note schemes with the chosen palette loaded; built-ins stay read-only."""
        pal = ns.palette_by_id(self._state(), pid)
        ws = getattr(self.app, "tab_notes", None)
        designer = getattr(ws, "designer", None) if ws is not None else None
        if not pal or designer is None:
            return None
        ws.show_designer()
        designer.edit_palette_id = None
        designer.edit_palette_var.set(pal["name"])
        designer._on_edit_palette_select()
        return pal

    def _raw_shape(self, shape):
        sid = (shape or {}).get("id")
        if not sid:
            return None
        raw = (self._state().get("custom_shapes") or {}).get(sid)
        return raw if isinstance(raw, dict) and not raw.get("builtin") else None

    def _shape_editable(self, shape):
        raw = self._raw_shape(shape)
        return bool(raw and raw.get("kind") in ("tap", "ln") and raw.get("kind") == shape.get("kind"))

    def _show_shape_menu(self, event, which):
        """Right-click a real shape row; built-ins (alpha masks) omit Edit entirely."""
        lb = self.tap_lb if which == "tap" else self.ln_lb
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        idx = lb.nearest(event.y)
        if idx < 0 or idx >= len(arr):
            return "break"
        lb.selection_clear(0, tk.END)
        lb.selection_set(idx)
        lb.activate(idx)
        if not self._busy:
            self._on_shape_select(which)
        shape = arr[idx]
        if shape.get("builtin"):
            return "break"
        menu = tk.Menu(self, tearoff=0)
        if self._shape_editable(shape):
            menu.add_command(label=_tr("编辑形状…", "Edit shape…"),
                             command=lambda: self.edit_shape_by_id(which, shape.get("id")))
        menu.add_command(label=_tr("重命名形状…", "Rename shape…"), command=self.rename_current_shape)
        menu.add_command(label=_tr("删除形状…", "Delete shape…"), command=self.delete_selected_shape)
        self._context_menu = menu
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                menu.grab_release()
            except Exception:
                pass
        return "break"

    def edit_shape_by_id(self, which, shape_id):
        """Load a saved geometric custom shape into the designer for in-place editing."""
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        shape = next((s for s in arr if s.get("id") == shape_id), None)
        if shape is None or not self._shape_editable(shape):
            return None
        ws = getattr(self.app, "tab_notes", None)
        designer = getattr(ws, "designer", None) if ws is not None else None
        if designer is None:
            return None
        ws.show_designer()
        if not designer.load_shape(shape, which, shape_id):
            return None
        self.app.set_status(_tr("正在编辑形状「%s」；点「保存形状 ▾」→ 对应类型会更新原记录，回预设页点「应用形状」生效。",
                                "Editing shape “%s”; choose Save shape ▾ for the same side to update it in place, then Apply shape here.") % shape.get("name", ""))
        return shape

    def _fill_shapes(self):
        label = _tr("新建形状…", "New shape…")
        self.tap_lb.delete(0, tk.END)
        for s in self._tap_shapes:
            self.tap_lb.insert(tk.END, s["name"])
        self.tap_lb.insert(tk.END, label)
        self.tap_lb.itemconfig(tk.END, foreground="#1565c0")
        self.ln_lb.delete(0, tk.END)
        for s in self._ln_shapes:
            self.ln_lb.insert(tk.END, s["name"])
        self.ln_lb.insert(tk.END, label)
        self.ln_lb.itemconfig(tk.END, foreground="#1565c0")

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
        lb = self.tap_lb if which == "tap" else self.ln_lb
        arr = self._tap_shapes if which == "tap" else self._ln_shapes
        sel = lb.curselection()
        if not sel:
            return
        if sel[0] >= len(arr):
            # Last row is an action, not a shape: jump to the designer and keep the current choice.
            self._goto_new_shape()
            self._restore_shape_selection()
            return
        was_fixed = bool(self.fixed_id)
        self._rebuild_palette_cards()
        self._notes_dirty = True
        self._active_shape = which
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

    def _show_fixed_menu(self, event):
        """Right-click an imported special scheme: rename / delete its library entry."""
        if self._busy:
            return "break"
        f = None
        try:
            popdown = str(self.fixed_cb.tk.call("ttk::combobox::PopdownWindow", self.fixed_cb))
            pop_list = popdown + ".f.l"
            if str(event.widget) == pop_list:
                try:
                    idx = int(self.fixed_cb.tk.call(pop_list, "nearest", event.y))
                except (tk.TclError, ValueError):
                    idx = -1
                if 0 <= idx < len(self._fixed):
                    f = self._fixed[idx]
                try:
                    self.fixed_cb.tk.call("ttk::combobox::Unpost", self.fixed_cb)
                except tk.TclError:
                    pass
        except tk.TclError:
            pass
        if f is None:
            name = self.fixed_var.get()
            f = next((x for x in self._fixed if x["id"] == self.fixed_id), None) or next(
                (x for x in self._fixed if x["name"] == name), None)
        if not f or f.get("builtin"):
            return "break"
        self.fixed_var.set(f["name"])
        self._on_fixed_select()
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label=_tr("重命名专用方案…", "Rename special scheme…"),
                         command=lambda fid=f["id"]: self.rename_fixed_by_id(fid))
        menu.add_command(label=_tr("删除专用方案…", "Delete special scheme…"),
                         command=lambda fid=f["id"]: self.delete_fixed_by_id(fid))
        self._context_menu = menu
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                menu.grab_release()
            except Exception:
                pass
        return "break"

    def rename_fixed_by_id(self, fid):
        f = next((x for x in self._fixed if x.get("id") == fid), None)
        if not f or f.get("builtin"):
            return None
        name = simpledialog.askstring(_tr("重命名专用方案", "Rename special scheme"),
                                      _tr("给这个专用方案起个新名字：", "New name for this special scheme:"),
                                      initialvalue=f["name"], parent=self)
        if not name or name.strip() == f["name"]:
            return None
        try:
            with self.app.change("notes.special.rename",
                                 _tr("重命名专用方案：%s", "Rename special scheme: %s") % f["name"]):
                entry = ns.rename_fixed_scheme(self.app.output_root, fid, name)
        except Exception as e:
            messagebox.showerror(_tr("重命名失败", "Rename failed"), str(e))
            return None
        self.fixed_id = entry["id"]
        self.fixed_var.set(entry["name"])
        self._notes_dirty = True
        self.refresh_all()
        self.app.set_status(_tr("专用方案已重命名为：%s", "Special scheme renamed to: %s") % entry["name"])
        return entry

    def delete_fixed_by_id(self, fid):
        f = next((x for x in self._fixed if x.get("id") == fid), None)
        if not f or f.get("builtin"):
            return False
        state = ns.load_state(self.app.output_root)
        applied = state.get("applied") or {}
        in_use = fid in (applied.get("tap"), applied.get("ln"))
        prompt = _tr("删除专用方案「%s」？", "Delete special scheme “%s”?") % f["name"]
        if in_use:
            prompt += _tr("\n它当前已应用：皮肤上已经生成的图像会保留；程序只会清除库记录和供以后再次应用的源副本。",
                          "\nIt is currently applied: images already generated in the skin stay intact; only the library record and the source copy for future applications will be removed.")
        if not messagebox.askyesno(_tr("删除专用方案", "Delete special scheme"), prompt, parent=self):
            return False
        self._notes_dirty = True
        try:
            with self.app.change("notes.special.delete",
                                 _tr("删除专用方案：%s", "Delete special scheme: %s") % f["name"]):
                ok = ns.delete_fixed_scheme(self.app.output_root, fid)
        except Exception as e:
            messagebox.showerror(_tr("删除专用方案失败", "Could not delete special scheme"), str(e))
            return False
        if not ok:
            return False
        self.refresh_all()
        self.app.set_status(_tr("专用方案已删除；已应用到皮肤的渲染副本不受影响。",
                                "Special scheme deleted; rendered copies already applied to the skin are unaffected."))
        return True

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

    def _ln_preview_clip(self, ini=None):
        """Preview-only LN body slice: top for style 1, bottom for style 2, full for stretch."""
        ini = ini if ini is not None else self._preview_ini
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

    def _cached_overrides(self, cache, dirs, prefix, key, build):
        if key in cache:
            ov = cache.pop(key)
            cache[key] = ov
            return ov
        sub = os.path.join(self._preview_dir, "%s%d" % (prefix, self._preview_serial))
        self._preview_serial += 1
        try:
            ov = build(sub)
        except Exception:
            shutil.rmtree(sub, ignore_errors=True)
            raise
        cache[key] = ov
        dirs[key] = sub
        while len(cache) > PREVIEW_CACHE_LIMIT:
            old_key, _old = cache.popitem(last=False)
            old_dir = dirs.pop(old_key, None)
            if old_dir:
                shutil.rmtree(old_dir, ignore_errors=True)
                self._pending_cache_drops.append(old_dir)
        return ov

    def _flush_preview_drops(self):
        pending, self._pending_cache_drops = self._pending_cache_drops, []
        preview = getattr(self, "_preview", None)
        if preview is not None and hasattr(preview, "drop_paths_under"):
            for directory in pending:
                preview.drop_paths_under(directory)

    def refresh_preview(self):
        if self._busy or not self.winfo_exists() or not self.winfo_ismapped() or self._designer_is_active():
            return
        try:
            root = self.app.output_root
            self._load_preview_ini()
            cand = self._candidate()
            pal = cand.get("palette")
            root_key = os.path.normcase(os.path.abspath(root))
            if cand.get("fixed"):
                key = json.dumps({"root": root_key, "fixed": cand["fixed"]["id"]}, sort_keys=True)
            else:
                clip = self._ln_preview_clip()
                parts = {"root": root_key, "clip": clip}
                for side in ("tap", "ln"):
                    c = cand.get(side) or {}
                    parts[side] = ["raw", c.get("shape"),
                                   (c.get("palette") or {}).get("colors"),
                                   (c.get("palette") or {}).get("outline"),
                                   (c.get("palette") or {}).get("outline_pct")]
                key = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)

            def build(sub):
                if cand.get("fixed"):
                    return ns.preview_overrides(root, sub, fixed_scheme=cand["fixed"])
                return ns.preview_overrides(root, sub,
                                            tap_scheme=cand.get("tap"), ln_scheme=cand.get("ln"),
                                            tap_palette=pal, ln_palette=pal,
                                            ln_body_clip=clip)
            ov = self._cached_overrides(self._preview_cache, self._preview_cache_dirs, "c", key, build)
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

    def _draw_overrides(self, ov, cand, ini=None, asset_overrides=None):
        """两个子标签共用的唯一大预览：给同一块 canvas 注入候选 overrides 并重画。"""
        ini = ini if ini is not None else self._preview_ini
        if ini is None:
            return
        import skin_customizer as sc
        self.app._shared_preview_mode = "notes"
        self._preview_keys = self.app.preview_keys()
        preview = self._preview = self.app._get_shared_preview()
        preview.ini = ini
        preview.note_overrides = ov
        preview.asset_overrides = dict(asset_overrides or {})
        preview.hit_text = "300"
        preview.aspect = sc.parse_preview_aspect(self.app.aspect_var.get())
        preview.aspect_label = self.app.aspect_var.get()
        preview.client = "stable"
        preview.draw(keys=self._preview_keys)
        # Cached images are keyed by path+mtime+size; keep them warm between redraws.
        # Evicted preview directories are dropped only after the canvas has repainted.
        self._flush_preview_drops()

    def _preview_error(self, e):
        try:
            self.preview_canvas.delete("all")
            self._flush_preview_drops()
            self.preview_canvas.create_text(260, 200, text=_tr("预览不可用：", "Preview unavailable: ") + str(e),
                                            fill="#ffb4b4", width=480)
        except Exception:
            pass

    def refresh_designer_preview(self, designer):
        """自定义 Note 方案的草稿预览：直接用当前九格 + 描边生成候选 overrides，画到同一块共用大预览。"""
        if self._busy or not self.winfo_exists() or not self.preview_canvas.winfo_ismapped():
            return
        try:
            self._load_preview_ini()
            spec = designer.preview_spec()
            clip = self._ln_preview_clip()
            root = os.path.abspath(self.app.output_root)
            key = json.dumps({"root": os.path.normcase(root), "spec": spec, "clip": clip},
                             sort_keys=True, ensure_ascii=False, default=str)

            def build(sub):
                return ns.preview_overrides(root, sub,
                                            tap_shape=spec["tap"], ln_shape=spec["ln"],
                                            tap_palette=spec["palette"], ln_palette=spec["palette"],
                                            ln_body_clip=clip)
            ov = self._cached_overrides(self._designer_preview_cache, self._designer_cache_dirs, "d", key, build)
            cand = {"tap": {"shape": spec["tap"], "palette": spec["palette"]},
                    "ln": {"shape": spec["ln"], "palette": spec["palette"]},
                    "palette": spec["palette"]}
            self._draw_overrides(ov, cand)
            self._set_hint("")
        except Exception as e:
            self._preview_error(e)

    def preview_candidate(self, cand, namespace, ini=None, asset_overrides=None):
        """Draw an in-memory candidate (e.g. selected preset) without touching Notes controls or disk."""
        if not cand or self._busy or not self.winfo_exists():
            return False
        try:
            self._load_preview_ini()
            preview_ini = ini if ini is not None else self._preview_ini
            clip = self._ln_preview_clip(preview_ini)
            root = os.path.abspath(self.app.output_root)
            key = json.dumps({"root": os.path.normcase(root), "ns": namespace, "cand": cand, "clip": clip},
                             sort_keys=True, ensure_ascii=False, default=str)

            def build(sub):
                if cand.get("fixed"):
                    return ns.preview_overrides(root, sub, fixed_scheme=cand["fixed"])
                return ns.preview_overrides(root, sub, tap_scheme=cand.get("tap"), ln_scheme=cand.get("ln"),
                                            tap_palette=cand.get("tap", {}).get("palette") if cand.get("tap") else None,
                                            ln_palette=cand.get("ln", {}).get("palette") if cand.get("ln") else None,
                                            ln_body_clip=clip)
            ov = self._cached_overrides(self._preview_cache, self._preview_cache_dirs, "p", key, build)
            self._draw_overrides(ov, cand, ini=preview_ini, asset_overrides=asset_overrides)
            if namespace != "notes":
                self.app._shared_preview_mode = namespace
            return True
        except Exception as e:
            self._preview_error(e)
            return False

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
            self._set_hint(_tr("专用方案预览（固定美术，不可改配色）", "Special preview (fixed artwork)"))
            return
        pal = (cand.get("tap") or {}).get("palette") or cand.get("palette")
        shape = (cand.get("tap") or {}).get("shape") or {}
        if pal and shape and not shape.get("gap"):
            cols = pal.get("colors") or {}
            rgb = {k: ns.norm_hex_rgba(cols.get(k), "#ffffffff")[:7] for k in ("1", "2", "S")}
            if rgb["1"] == rgb["2"] == rgb["S"]:
                self._set_hint(_tr("提示：Tap 1/2/S 同色，建议改用留缝形状（如 Tap- bold (Separated)）",
                                   "Hint: Tap 1/2/S share one colour — use a separated/gapped shape (e.g. Tap- bold (Separated))"))
                return
        self._set_hint("")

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
                else:
                    sc.sync_stage_light_after_change(root)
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
        prompt = _tr("给当前配色起个新名字：", "New name for this palette:")
        if pal.get("builtin"):
            prompt += _tr("\n内置配色只改显示名称，颜色不变；输入原名可恢复默认名称。",
                          "\nBuilt-in colours stay unchanged; enter the original name to restore it.")
        name = simpledialog.askstring(_tr("重命名配色", "Rename palette"), prompt,
                                      initialvalue=pal["name"], parent=self)
        if not name or name.strip() == pal["name"]:
            return
        try:
            with self.app.change("notes.palette.rename", _tr("重命名配色：%s", "Rename palette: %s") % pal["name"]):
                newp = ns.rename_palette(self.app.output_root, pal["id"], name)
        except Exception as e:
            messagebox.showerror(_tr("重命名失败", "Rename failed"), str(e)); return
        self.palette_id = newp["id"]
        try:
            saved = ns.load_state(self.app.output_root)
            applied = saved.get("applied") or {}
            updated = False
            for side, setter in (("tap", self.app.state.set_tap), ("ln", self.app.state.set_ln)):
                scheme = ns.scheme_by_id(saved, applied.get(side))
                if scheme and scheme.get("name"):
                    setter("NoteStudio/" + scheme["name"])
                    updated = True
            if updated:
                self.app.state.save()
        except Exception:
            pass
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
            self._preview_cache.clear()
            self._designer_preview_cache.clear()
            self._preview_cache_dirs.clear()
            self._designer_cache_dirs.clear()
            self._preview = None
            self._preview_root = None
            self._pending_cache_drops.clear()
        except Exception:
            pass
        super().destroy()


class NotesWorkspace(ttk.Frame):
    """「音符」一级页：两个子标签共用主窗口右侧常驻预览画布。"""

    def __init__(self, parent, model, app, with_designer=True):
        super().__init__(parent)
        self.model = model
        self.app = app
        self._preview_after = None
        self.preview_canvas = app.preview_canvas
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True)
        self.notes = NotesTab(self.nb, model, app, preview_canvas=self.preview_canvas)
        self.nb.add(self.notes, text="预设 Note 方案" if get_lang() == "zh" else "Preset Note schemes")
        self.designer = None
        self.tweaks = None
        if with_designer:
            from data.note_designer_ui import NoteDesignerTab
            self.designer = NoteDesignerTab(self.nb, model, app)
            self.nb.add(self.designer, text="自定义 Note 方案" if get_lang() == "zh" else "Custom Note schemes")
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self._schedule_sub_refresh())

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

    def _designer_controls_visible(self):
        if self.is_designer_active():
            return True
        try:
            return bool(self.designer is not None
                        and self.app._active_main_tab() == str(getattr(self.app, "tab_tweaks", None)))
        except Exception:
            return False

    def schedule_designer_preview(self):
        if self._designer_controls_visible():
            self.app._shared_preview_mode = "notes"
            self._schedule_sub_refresh()

    def refresh_preview(self):
        if getattr(self.app, "_shared_preview_mode", None) != "notes":
            return
        try:
            if self._designer_controls_visible():
                if self.designer is not None:
                    self.notes.refresh_designer_preview(self.designer)
            elif self.is_designer_active():
                if self.designer is not None:
                    self.notes.refresh_designer_preview(self.designer)
            else:
                self.notes.refresh_preview()
        except Exception:
            pass

    def on_shown(self):
        self.app._shared_preview_mode = "notes"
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
