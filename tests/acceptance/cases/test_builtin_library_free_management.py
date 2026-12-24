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
    ws = app.tab_notes; nt = ws.notes
    captured = []; messages = []
    tk.Menu.tk_popup = lambda menu, x, y: captured.append(menu)
    old_ask, old_yes = nsui.simpledialog.askstring, nsui.messagebox.askyesno
    old_errors = {k: getattr(sc.messagebox, k) for k in ("showinfo", "showwarning", "showerror")}
    nsui.messagebox.askyesno = lambda *a, **k: True
    for k in old_errors:
        setattr(sc.messagebox, k, lambda *a, _k=k, **x: messages.append((_k, a)) or "ok")
    try:
        print("== 1. 内置配色：右键重命名、删除 ==")
        raw_pastel = ns.palette_by_id(ns.load_state(skin), "pastel")
        captured.clear(); nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), "pastel"); settle(app)
        check(len(captured) == 1 and labels(captured[-1]) == ["重命名配色…", "删除配色…"], "built-in Pastel context offers Rename and Delete: %r" % (labels(captured[-1]) if captured else []))
        nsui.simpledialog.askstring = lambda *a, **k: "Aurora Pastel"
        captured[-1].invoke(0); settle(app, .35)
        renamed = ns.palette_by_id(ns.load_state(skin), "pastel")
        check(renamed["name"] == "Aurora Pastel" and renamed["colors"] == raw_pastel["colors"] and renamed["id"] == "pastel" and nt.palette_id == "pastel", "built-in Pastel renamed in place; ID and colours unchanged")
        check("Aurora Pastel" in [p["name"] for p in nt._palettes] and "Pastel" not in [p["name"] for p in nt._palettes], "palette cards refresh to the new built-in alias")
        captured.clear(); nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), "pastel"); settle(app)
        captured[-1].invoke(1); settle(app, .35)
        saved = ns.load_state(skin)
        check(saved["deleted_builtin_palettes"] == ["pastel"] and saved["palette_aliases"] == {} and ns.palette_by_id(saved, "pastel") is None, "deleting renamed built-in Pastel hides it and clears its alias")
        check("pastel" not in [p["id"] for p in nt._palettes] and nt.palette_id != "pastel" and ns.palette_by_id(saved, "vivid") is not None, "deleted built-in disappears from cards/selection; other built-ins stay available")
        check(ns.BUILTIN_PALETTES["pastel"]["name"] == "Pastel" and ns.BUILTIN_PALETTES["pastel"]["colors"] == raw_pastel["colors"], "built-in palette constants are not mutated")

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
