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

from PIL import ImageTk

from data.i18n import get_lang
from data import note_studio as ns
from data import tweaks as _tw
from data.wrapping_label import WrappingLabel


def _tr(zh, en):
    return zh if get_lang() == "zh" else en


def _hsl_pct_text(value):
    return ("%.2f" % max(0.0, min(100.0, float(value)))).rstrip("0").rstrip(".")


class NoteDesignerTab(ttk.Frame):
    def __init__(self, parent, model, app):
        super().__init__(parent)
        self.model = model
        self.app = app
        self.tw = None
        self.outline_pct = tk.StringVar(value="0")
        self._outline_pct_busy = False
        self._outline_drafts = {k: {"color": "#ffffff", "pct": 0.0} for k in ns.COLOR_KEYS}
        self.outline_color = "#ffffff"
        self.outline_hex = tk.StringVar(value=self.outline_color)
        self._outline_hex_busy = False
        self.outline_hsl = {
            "h": tk.StringVar(value="0"),
            "s": tk.StringVar(value="0"),
            "l": tk.StringVar(value="100"),
        }
        self._outline_hsl_busy = False
        for key in ("h", "s", "l"):
            self.outline_hsl[key].trace_add("write", lambda *_: self._on_outline_hsl())
        self.ln_base = tk.StringVar(value="LN- square")
        self._last_ln_base = self.ln_base.get()
        self.percy_px_var = tk.IntVar(value=ns.PERCY_DEFAULT_THROW)
        self._percy_photo = None
        self._percy_panel_ready = False
        self.save_h_ln = tk.BooleanVar(value=False)
        self.edit_palette_id = None
        self.edit_shape_id = None
        self.edit_shape_kind = None
        self._edit_placeholder = _tr("（新建配色）", "(new palette)")
        self.edit_palette_var = tk.StringVar(value=self._edit_placeholder)

        from data.autohide import AutoHideScrollbar
        scroll_wrap = tk.Frame(self)
        scroll_wrap.pack(fill="both", expand=True)
        self._vbar = ttk.Scrollbar(scroll_wrap, orient="vertical")
        self._vbar.pack(side="right", fill="y")
        page_bg = self.winfo_toplevel().cget("background")
        self._canvas = tk.Canvas(scroll_wrap, highlightthickness=0, bd=0, bg=page_bg)
        self._canvas.pack(side="left", fill="both", expand=True)
        self._vbar.configure(command=self._canvas.yview)
        self._page_scroll = AutoHideScrollbar(self._vbar)
        self._canvas.configure(yscrollcommand=self._page_scroll.set)
        self.page = tk.Frame(self._canvas, bg=page_bg)
        self._page_win = self._canvas.create_window((0, 0), window=self.page, anchor="nw")
        self.page.bind("<Configure>", lambda _e: self._canvas.configure(scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfigure(self._page_win, width=e.width))

        tk.Label(self.page, text=_tr("自定义 Note 方案", "Custom Note schemes"),
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=12, pady=(8, 1))
        WrappingLabel(self.page, text=_tr(
            "点九格选素材，再调配色与形状。保存后到「预设 Note 方案」点「应用配色」或「应用形状」才会生效。",
            "Pick a cell, then edit its palette and shape. After saving, use Apply palette or Apply shape on "
            "Preset Note schemes to apply them."), fg="#555").pack(fill="x", padx=12)

        self.note_host = tk.Frame(self.page)
        self.note_host.pack(fill="both", expand=True, padx=0, pady=(0, 4))

    def attach(self, tw):
        self.tw = tw
        self._bind_page_wheel(self)
        self.outline_pct.trace_add("write", lambda *_: self._on_outline_pct())
        self.ln_base.trace_add("write", lambda *_: self._on_ln_base_changed())
        self.outline_hex.trace_add("write", lambda *_: self._on_outline_hex())
        self._load_outline_cell(tw._note_cell)
        self.sync_percy_controls()

    def _store_outline_draft(self, cell=None):
        cell = cell or (self.tw._note_cell if self.tw is not None else None)
        if cell not in ns.COLOR_KEYS:
            return
        draft = self._outline_drafts.setdefault(cell, {"color": "#ffffff", "pct": 0.0})
        draft["color"] = ns.norm_hex_rgb(self.outline_color, ns.OUTLINE_DEFAULT)
        try:
            draft["pct"] = self._outline_pct_value()
        except Exception:
            pass

    def _load_outline_cell(self, cell):
        draft = self._outline_drafts.get(cell) or {"color": "#ffffff", "pct": 0.0}
        self.outline_color = ns.norm_hex_rgb(draft.get("color"), ns.OUTLINE_DEFAULT)
        self._set_outline_hex(self.outline_color)
        self._outline_pct_busy = True
        try:
            self.outline_pct.set("%g" % ns.norm_outline_pct(draft.get("pct", 0.0)))
        finally:
            self._outline_pct_busy = False

    def on_note_cell_changed(self, old, new):
        self._store_outline_draft(old)
        self._load_outline_cell(new)

    def _on_outline_pct(self):
        if self._outline_pct_busy or self.tw is None:
            return
        self._store_outline_draft()
        self._refresh_preview()

    def _outline_maps(self):
        self._store_outline_draft()
        return ({k: ns.norm_hex_rgb(d.get("color"), ns.OUTLINE_DEFAULT) for k, d in self._outline_drafts.items()},
                {k: ns.norm_outline_pct(d.get("pct")) for k, d in self._outline_drafts.items()})

    def _bind_page_wheel(self, widget):
        widget.bind("<MouseWheel>", self._on_page_wheel, add="+")
        for child in widget.winfo_children():
            self._bind_page_wheel(child)

    def _on_page_wheel(self, event):
        if self._canvas.winfo_exists():
            self._canvas.yview_scroll(-3 if event.delta > 0 else 3, "units")
        return "break"

    # ------------------------------------------------------------------ #
    # Percy 长条尾部投出像素：自定义 Note 方案页里的独立设置框
    # ------------------------------------------------------------------ #
    def build_percy_panel(self, parent):
        lf = tk.LabelFrame(parent, text=_tr(
            "LN L 显示长度设置（只影响 LN- percy）",
            "LN L length setting (LN- percy only)"))
        lf.pack(fill="x", padx=8, pady=(0, 3))
        wrap = tk.Frame(lf)
        wrap.pack(fill="both", expand=True, padx=6, pady=(3, 4))
        self._percy_canvas = tk.Canvas(wrap, width=164, height=112, bg="#181a20",
                                       highlightthickness=0, bd=0)
        self._percy_canvas.pack(side="left", anchor="n")
        right = tk.Frame(wrap)
        right.pack(side="left", anchor="n", fill="x", expand=True, padx=(8, 0))
        row = tk.Frame(right)
        row.pack(anchor="w")
        tk.Label(row, text=_tr("投出：", "Inset:")).pack(side="left")
        from data.scale_controls import bind_scale_keys
        self._percy_scale = tk.Scale(
            row, from_=ns.PERCY_MIN_THROW, to=ns.PERCY_MAX_THROW, orient="horizontal",
            variable=self.percy_px_var, resolution=1, showvalue=False, length=112,
            highlightthickness=0, takefocus=True, command=self._on_percy_scale)
        self._percy_scale.pack(side="left", padx=(4, 4))
        bind_scale_keys(self._percy_scale, self.percy_px_var, self._on_percy_scale,
                        ns.PERCY_MIN_THROW, ns.PERCY_MAX_THROW)
        self._percy_val_lbl = tk.Label(row, text="%d px" % ns.PERCY_DEFAULT_THROW, width=6, anchor="w",
                                       font=("Segoe UI", 9, "bold"))
        self._percy_val_lbl.pack(side="left")
        btns = tk.Frame(right)
        btns.pack(anchor="w", pady=(5, 0))
        tk.Button(btns, text=_tr("应用", "Apply"), command=self.apply_percy_throw,
                  bg="#2e7d32", fg="white", padx=14, font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Label(right, text=_tr(
            "0 px = 零投，默认 %d px。基准：74 px 最宽轨道 + Tap- bold 的 Note H（约 37 px）；"
            "换轨道宽度或 H 可能略有出入。" % ns.PERCY_DEFAULT_THROW,
            "0 px = zero inset; default %d px. Baseline: 74 px widest track + Tap- bold Note H "
            "(about 37 px); other widths or H shapes may differ slightly." % ns.PERCY_DEFAULT_THROW),
            fg="#666", font=("Segoe UI", 8), justify="left", wraplength=205).pack(anchor="w", pady=(5, 0))
        self._percy_panel_ready = True
        self.sync_percy_controls()
        return lf

    def _current_percy_palette(self):
        try:
            if self.tw is not None:
                pal = self.preview_spec().get("palette")
                if pal:
                    return pal
        except Exception:
            pass
        return ns._palette_desc(ns.FACTORY_PALETTES["pastel"])

    def _percy_preview_draw(self, px):
        if not self._percy_panel_ready:
            return
        px = ns.norm_percy_throw(px)
        try:
            im = ns.percy_tail_preview(self._current_percy_palette(), px)
            self._percy_photo = ImageTk.PhotoImage(im)
            c = self._percy_canvas
            c.delete("all")
            c.create_image(82, 24, image=self._percy_photo, anchor="n")
            c.create_line(4, 24, 160, 24, fill="#4dd0e1", dash=(4, 3), width=1)
            c.create_text(4, 4, text=_tr("零投基准线", "zero-inset line"),
                          fill="#4dd0e1", anchor="nw", font=("Segoe UI", 8))
            self._percy_val_lbl.configure(text="%d px" % px)
        except Exception:
            try:
                self._percy_canvas.delete("all")
                self._percy_canvas.create_text(82, 56, text=_tr("预览不可用", "Preview unavailable"),
                                               fill="#ffb4b4")
            except Exception:
                pass

    def _on_percy_scale(self, value=None):
        if not self._percy_panel_ready:
            return
        try:
            px = int(round(float(value if value is not None else self.percy_px_var.get())))
        except Exception:
            px = ns.PERCY_DEFAULT_THROW
        self._percy_preview_draw(px)

    def sync_percy_controls(self):
        if not self._percy_panel_ready:
            return
        try:
            px = ns.get_percy_throw_px(self.app.output_root)
        except Exception:
            px = ns.PERCY_DEFAULT_THROW
        try:
            self.percy_px_var.set(px)
        except Exception:
            pass
        self._percy_preview_draw(px)

    def apply_percy_throw(self):
        if not self._percy_panel_ready:
            return None
        try:
            px = ns.norm_percy_throw(self.percy_px_var.get())
        except Exception:
            px = ns.PERCY_DEFAULT_THROW
        root = self.app.output_root
        note_ui = getattr(getattr(self.app, "tab_notes", None), "notes", None)

        def op(r):
            ns.set_percy_throw_px(r, px)
            st = ns.load_state(r)
            applied = st.get("applied") or {}
            th, lh = ns._applied_halves(st)
            pal = (th or lh or {}).get("palette")
            if not pal:
                pal = self.preview_spec().get("palette")
            cur_ln = ns.scheme_by_id(st, applied.get("ln")) if applied.get("ln") else None
            if cur_ln and ns._ln_base_mask(cur_ln.get("shape") or {}) == ns.PERCY_MASK_NAME:
                ln_shape = cur_ln["shape"]
            else:
                ln_shape = ns._shape_choice(st, "LN- percy", "ln")
            ln_half = ns._find_or_make_half_scheme(r, "ln", ln_shape, pal)
            return ns.apply_schemes(r, ln_scheme_id=ln_half["id"])

        label = _tr("应用 Percy 投出像素：%d px", "Apply Percy tail inset: %d px") % px
        if note_ui is not None and hasattr(note_ui, "_finish_studio_apply"):
            info = note_ui._finish_studio_apply(label, op, tag="notes.percy_throw.apply")
        else:
            info = self.app.run_apply(op, root, tag="notes.percy_throw.apply", label=label)
        if info:
            self.sync_percy_controls()
            self._refresh_preview()
        return info

    def _set_outline_hex(self, color):
        self._outline_hex_busy = True
        self._outline_hsl_busy = True
        try:
            self.outline_hex.set(color)
            try:
                h, s, l = _tw.rgb_to_hsl(_tw.hex_to_rgb(color))
                self.outline_hsl["h"].set(("%.2f" % (h % 360.0)).rstrip("0").rstrip("."))
                self.outline_hsl["s"].set(_hsl_pct_text(s))
                self.outline_hsl["l"].set(_hsl_pct_text(l))
            except Exception:
                pass
        finally:
            self._outline_hex_busy = False
            self._outline_hsl_busy = False

    def _on_outline_hex(self):
        if self._outline_hex_busy:
            return
        raw = (self.outline_hex.get() or "").strip().lower()
        if not re.fullmatch(r"#[0-9a-f]{6}", raw) or raw == self.outline_color:
            return
        self.outline_color = raw
        self._set_outline_hex(raw)
        self._store_outline_draft()
        self._refresh_preview()

    def _on_outline_hsl(self):
        if self._outline_hsl_busy:
            return
        try:
            hp = float(self.outline_hsl["h"].get() or 0)
            sv = float(self.outline_hsl["s"].get() or 0)
            lv = float(self.outline_hsl["l"].get() or 0)
        except ValueError:
            return
        rgb = _tw.hsl_to_rgb(max(0.0, min(360.0, hp)), sv, lv)
        raw = _tw.rgb_to_hex(rgb)
        if raw == self.outline_color:
            return
        self.outline_color = raw
        self._outline_hsl_busy = True
        try:
            self.outline_hex.set(raw)
        finally:
            self._outline_hsl_busy = False
        self._store_outline_draft()
        self._refresh_preview()

    def _on_ln_base_changed(self):
        """Picking an LN base starts its three body cells at that base's natural width."""
        if self.tw is None:
            return
        try:
            chosen = self.ln_base.get() or "LN- square"
            if chosen == self._last_ln_base:
                self._refresh_preview()
                return
            self._last_ln_base = chosen
            base = ns.BUILTIN_SHAPES.get(chosen)
            if not isinstance(base, dict) or base.get("kind") != "ln":
                self._refresh_preview()
                return
            self.tw._note_commit(refresh_hint=False)
            natural = float(base.get("width", 95.24))
            for slot in ns.BODY_TARGETS:
                p = self.tw._note_controls.get(slot) or self.tw._note_defaults.get(slot)
                if isinstance(p, dict):
                    p = dict(p)
                    p["width"] = natural
                    self.tw._note_controls[slot] = p
            if self.tw._note_cell in ns.BODY_TARGETS:
                self.tw._note_sync_widgets()
            else:
                self.tw._note_preview_refresh()
        except Exception:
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
                                    title=_tr("选择当前素材的描边色", "Choose outline colour for the selected material"))
        if res and res[0]:
            rr, gg, bb = [int(round(x)) for x in res[0]]
            self.outline_color = "#%02x%02x%02x" % (rr, gg, bb)
            self._set_outline_hex(self.outline_color)
            self._store_outline_draft()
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
        outline_colors, outline_pcts = self._outline_maps()
        palette = {"colors": ns._palette_colors_from_controls(controls),
                   "outline": ns.norm_hex_rgb(self.outline_color, ns.OUTLINE_DEFAULT),
                   "outlines": outline_colors, "outline_pcts": outline_pcts}
        tap = ns._tap_desc_from_controls("Custom preview Tap", controls, ow_pct, False)
        ln = ns._ln_desc_from_controls("Custom preview LN", controls, self.ln_base.get() or "LN- square",
                                       True, ow_pct)
        try:
            percy_px = ns.get_percy_throw_px(self.app.output_root)
        except Exception:
            percy_px = ns.PERCY_DEFAULT_THROW
        return {"tap": tap, "ln": ln, "palette": palette, "percy_throw_px": percy_px}

    def load_palette(self, palette):
        """把配色文件的 9 槽颜色/不透明度与各槽描边色/宽度载入现有九格控件（旧配色共享值载入全部槽）。"""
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
            for k in ns.COLOR_KEYS:
                rgb, pct = ns.palette_outline_values(palette, k)
                self._outline_drafts[k] = {"color": "#%02x%02x%02x" % rgb, "pct": float(pct or 0.0)}
            self._load_outline_cell(self.tw._note_cell)
            self.tw._note_sync_widgets()
            self.tw._note_mark_cells()
            self._refresh_preview()
        except Exception:
            pass

    def load_shape(self, shape, kind, shape_id):
        """Load a saved geometric shape into the nine-grid draft for in-place editing."""
        if self.tw is None or kind not in ("tap", "ln") or not isinstance(shape, dict):
            return False
        tw = self.tw
        tw._note_commit(refresh_hint=False)
        self._store_outline_draft()
        widths = shape.get("outline_pcts") if isinstance(shape.get("outline_pcts"), dict) else {}
        for k in ns.COLOR_KEYS:
            draft = self._outline_drafts.setdefault(k, {"color": "#ffffff", "pct": 0.0})
            draft["pct"] = ns.norm_outline_pct(widths.get(k, shape.get("outline_pct", 0.0)))
        controls = tw._note_controls

        def put(slot, rec, fields):
            target = controls.get(slot)
            if not isinstance(target, dict) or not isinstance(rec, dict):
                return
            for field in fields:
                try:
                    target[field] = float(rec[field])
                except (KeyError, TypeError, ValueError):
                    pass

        if kind == "tap":
            for typ in ns.TAP_TYPES:
                put(typ, (shape.get("taps") or {}).get(typ), ("width", "height", "radius"))
                put(typ + "H", (shape.get("heads") or {}).get(typ), ("width", "height", "radius"))
            first = "1"
        else:
            base = shape.get("ln_base") if shape.get("ln_base") in ns.LN_BASE_CHOICES else "LN- square"
            self.ln_base.set(base)
            widths = shape.get("widths") or {}
            has_head = bool(shape.get("has_head"))
            self.save_h_ln.set(has_head)
            for typ in ns.TAP_TYPES:
                target = controls.get(typ + "L")
                if isinstance(target, dict):
                    try:
                        target["width"] = round(max(1.0, min(100.0, float(widths.get(typ, target.get("width", 95.24))))), 2)
                    except (TypeError, ValueError):
                        pass
                if has_head:
                    put(typ + "H", (shape.get("heads") or {}).get(typ), ("width", "height", "radius"))
            first = "1L"
        self.edit_shape_id = shape_id
        self.edit_shape_kind = kind
        tw._note_cell = first
        self._load_outline_cell(first)
        tw._note_sync_widgets()
        return True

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
        state = ns.load_state(self.app.output_root)
        editing_id = self.edit_shape_id if self.edit_shape_kind == kind else None
        raw = (state.get("custom_shapes") or {}).get(editing_id) if editing_id else None
        if raw is None or raw.get("kind") != kind or raw.get("builtin"):
            editing_id = None
        if editing_id:
            name = raw["name"]
        else:
            if kind == "tap":
                title = _tr("保存为 Tap 形状", "Save as Tap shape"); default = "My Tap Shape"
            else:
                title = _tr("保存为 LN 形状", "Save as LN shape"); default = "My LN Shape"
            name = self._ask_name(title, default)
            if not name:
                return
        base = self.ln_base.get() or "LN- square"
        include_head = bool(self.save_h_ln.get())
        _, outline_pcts = self._outline_maps()
        if kind == "tap":
            label = _tr("保存 Tap 形状：%s", "Save Tap shape: %s") % name
            fn = lambda root: ns.shape_from_tap_design(root, name, controls, outline_pct=op, shape_id=editing_id,
                                                       outline_pcts=outline_pcts)
        else:
            label = _tr("保存 LN 形状：%s", "Save LN shape: %s") % name
            fn = lambda root: ns.shape_from_ln_design(root, name, controls, base_ln=base,
                                                       include_head=include_head, outline_pct=op, shape_id=editing_id,
                                                       outline_pcts=outline_pcts)
        res = self._run_import("note_studio.update_shape" if editing_id else "note_studio.import_shape", label, fn)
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
            if editing_id:
                self.edit_shape_id = res["id"]
                self.edit_shape_kind = kind
                self.app.set_status(_tr("已更新形状：%s（原记录已更新；回预设页点「应用形状」应用到贴图）",
                                        "Updated shape: %s (saved in place; use Apply shape on Preset Note schemes to apply it)") % res["name"])
            else:
                self.edit_shape_id = None
                self.edit_shape_kind = None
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
        outlines, outline_pcts = self._outline_maps()
        editing_id = self.edit_palette_id
        if editing_id:
            pal = ns.palette_by_id(ns.load_state(root), editing_id)
            if pal:
                name = pal["name"]
                colors = ns._palette_colors_from_controls(controls)
                res = self._run_import("note_studio.update_palette",
                                       _tr("更新配色：%s", "Update palette: %s") % name,
                                       lambda root: ns.update_custom_palette(root, editing_id, colors,
                                                                              outline=outline, outline_pct=op, outlines=outlines, outline_pcts=outline_pcts))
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
                                                                    outline_pct=op, outlines=outlines,
                                                                    outline_pcts=outline_pcts))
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
