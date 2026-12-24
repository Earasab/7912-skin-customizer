# -*- coding: utf-8 -*-
"""Real Tk: built-in palettes and shapes can be renamed and deleted through their context menus."""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path as _Path
from types import SimpleNamespace

D = str(_Path(__file__).resolve().parents[3])
R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import tkinter as tk
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import note_studio_ui as nsui

fails = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


def settle(app, seconds=.2):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(.02)


def labels(menu):
    return [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)]


def right_click(lb, index, app):
    lb.see(index); app.update_idletasks(); box = lb.bbox(index)
    return SimpleNamespace(y=box[1] + max(1, box[3] // 2), x_root=120, y_root=120)


tmp = tempfile.mkdtemp(prefix="builtin-library-ui-"); app = None
orig_popup = tk.Menu.tk_popup
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin")
    shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    state = sc.State(os.path.join(tmp, "state.json")); state.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, state, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x860+0+0"); settle(app, .8); app.notebook.select(app.tab_notes); settle(app, .4)
    ws = app.tab_notes; nt = ws.notes; tw = app.tab_tweaks
    captured = []; messages = []
    tk.Menu.tk_popup = lambda menu, x, y: captured.append(menu)
    old_ask, old_yes = nsui.simpledialog.askstring, nsui.messagebox.askyesno
    old_errors = {k: getattr(sc.messagebox, k) for k in ("showinfo", "showwarning", "showerror")}
    nsui.messagebox.askyesno = lambda *a, **k: True
    for k in old_errors:
        setattr(sc.messagebox, k, lambda *a, _k=k, **x: messages.append((_k, a)) or "ok")
    try:
        print("== 1. 配色不区分内置：右键编辑覆盖、重命名、删除 ==")
        raw_pastel = ns.palette_by_id(ns.load_state(skin), "pastel")
        captured.clear(); nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), "pastel"); settle(app)
        check(len(captured) == 1 and labels(captured[-1]) == ["编辑配色…", "重命名配色…", "删除配色…"], "default Pastel has the same Edit / Rename / Delete menu as every palette: %r" % (labels(captured[-1]) if captured else []))
        captured[-1].invoke(0); settle(app, .4)
        check(ws.is_designer_active() and ws.designer.edit_palette_id == "pastel" and ns._palette_colors_from_controls(tw._note_controls) == raw_pastel["colors"], "Edit palette opens Pastel as the actual overwrite target with all colours loaded")
        n_before = len(ns.all_palettes(ns.load_state(skin)))
        d = ws.designer; d.outline_pct.set("6"); tw._note_select_cell("1"); tw._ctrls["note"]["vars"]["hex"].set("#123456"); settle(app, .15)
        called = []; nsui.simpledialog.askstring = lambda *a, **k: called.append(a) or "BAD NEW NAME"
        d.import_palette(); settle(app, .4)
        saved = ns.load_state(skin); edited = ns.palette_by_id(saved, "pastel")
        check(not called and edited["name"] == raw_pastel["name"] and edited["id"] == "pastel" and edited["colors"]["1"].lower().startswith("#123456") and edited.get("outline_pct") == 6.0, "Save palette updates Pastel itself in place: no name prompt, ID/original display name kept, colours and outline persisted; got called=%r colour=%r outline_pct=%r name=%r" % (called, edited["colors"]["1"], edited.get("outline_pct"), edited["name"]))
        check(len(ns.all_palettes(saved)) == n_before and not any(p["name"] in ("Pastel (2)", "BAD NEW NAME") for p in ns.all_palettes(saved)), "editing Pastel creates no copy or duplicate")
        check(all("builtin" not in p for p in ns.all_palettes(saved)) and all("builtin" not in p for p in saved["custom_palettes"].values()), "palette descriptors and stored records carry no builtin/custom classification")
        check(ns.FACTORY_PALETTES["pastel"]["name"] == "Pastel" and ns.FACTORY_PALETTES["pastel"]["colors"] == raw_pastel["colors"], "other skins' factory defaults remain unchanged")
        ws.show_notes(); settle(app, .3); captured.clear(); nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), "pastel"); settle(app)
        nsui.simpledialog.askstring = lambda *a, **k: "Aurora Pastel"
        captured[-1].invoke(1); settle(app, .35)
        renamed = ns.palette_by_id(ns.load_state(skin), "pastel")
        check(renamed["name"] == "Aurora Pastel" and renamed["colors"] == edited["colors"] and renamed["id"] == "pastel" and nt.palette_id == "pastel", "renaming the edited Pastel record keeps its ID and edited colours")
        check("Aurora Pastel" in [p["name"] for p in nt._palettes] and "Pastel" not in [p["name"] for p in nt._palettes], "palette cards refresh to the new name")
        captured.clear(); nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), "pastel"); settle(app)
        captured[-1].invoke(2); settle(app, .35)
        saved = ns.load_state(skin)
        check("pastel" not in saved["custom_palettes"] and ns.palette_by_id(saved, "pastel") is None and "deleted_builtin_palettes" not in saved, "deleting the record removes it from the library without a separate builtin tombstone")
        check("pastel" not in [p["id"] for p in nt._palettes] and nt.palette_id != "pastel" and ns.palette_by_id(saved, "vivid") is not None, "deleted palette disappears from cards/selection; other palettes stay available")

        print("== 2. 内置 Tap / LN 形状：右键重命名、删除 ==")
        nt.refresh_all(); settle(app)
        for which, lb, arr_name, original, alias in (("tap", nt.tap_lb, "_tap_shapes", "Tap- light", "Lumen Tap"), ("ln", nt.ln_lb, "_ln_shapes", "LN- nail", "Soft LN")):
            arr = getattr(nt, arr_name)
            original_desc = next(s for s in arr if s.get("id") == original)
            captured.clear(); nt._show_shape_menu(right_click(lb, [s["name"] for s in arr].index(original), app), which); settle(app)
            check(labels(captured[-1]) == ["重命名形状…", "删除形状…"], "%s built-in context offers Rename and Delete without geometry Edit: %r" % (which, labels(captured[-1])))
            nsui.simpledialog.askstring = lambda *a, **k: alias
            captured[-1].invoke(0); settle(app, .35)
            saved = ns.load_state(skin)
            renamed = ns.shape_by_name(saved, alias, which)
            choice = nt.tap_choice if which == "tap" else nt.ln_choice
            check(renamed is not None and renamed["id"] == original and renamed["builtin"] and saved["shape_aliases"].get(original) == alias and alias in [s["name"] for s in getattr(nt, arr_name)] and choice == ("shape", alias), "%s built-in renamed in list and selection while keeping stable ID" % which)
            check(renamed["tap_mask" if which == "tap" else "ln_mask"] == original_desc["tap_mask" if which == "tap" else "ln_mask"], "%s renamed built-in still points at the same bundled mask" % which)
            arr = getattr(nt, arr_name); captured.clear(); nt._show_shape_menu(right_click(lb, [s["name"] for s in arr].index(alias), app), which); settle(app)
            captured[-1].invoke(1); settle(app, .35)
            saved = ns.load_state(skin)
            choice = nt.tap_choice if which == "tap" else nt.ln_choice
            check(original in saved["deleted_builtin_shapes"] and original not in saved["shape_aliases"] and ns.shape_by_name(saved, alias, which) is None and original not in [s.get("id") for s in getattr(nt, arr_name)] and choice != ("shape", alias), "%s built-in deleted from library, aliases and selection" % which)
            check(ns.BUILTIN_SHAPES[original]["tap_mask" if which == "tap" else "ln_mask"] == original_desc["tap_mask" if which == "tap" else "ln_mask"], "%s bundled constant remains untouched after deletion" % which)
        check(str(nt._intro_lbl.cget("anchor")) == "w" and str(nt._intro_lbl.cget("justify")) == "left" and nt._intro_lbl.winfo_width() > nt._intro_lbl.winfo_reqwidth(), "top intro hint fills the row but anchors its wrapped text to the left: width=%r req=%r" % (nt._intro_lbl.winfo_width(), nt._intro_lbl.winfo_reqwidth()))
        check(not [m for m in messages if m[0] in ("showinfo", "showerror", "showwarning")], "no error dialogs while renaming/deleting built-ins: %r" % messages)
    finally:
        tk.Menu.tk_popup = orig_popup; nsui.simpledialog.askstring = old_ask; nsui.messagebox.askyesno = old_yes
        for k, v in old_errors.items():
            setattr(sc.messagebox, k, v)
finally:
    if app is not None:
        app.destroy()
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails:
    print("  -", f)
if not fails:
    print("BUILTIN PALETTE + SHAPE FREE MANAGEMENT TEST OK")
sys.exit(1 if fails else 0)
