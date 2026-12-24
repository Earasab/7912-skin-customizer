# -*- coding: utf-8 -*-
"""Right-click edit/rename/delete on palettes and shapes; geometric shapes update in place."""
import os, sys, shutil, tempfile, time
from pathlib import Path as _Path
from types import SimpleNamespace
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0, D)
import tkinter as tk
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import note_studio_ui as nsui
from data import note_designer_ui as ndui

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def walk(w):
    for c in w.winfo_children():
        yield c
        yield from walk(c)
def settle(app, seconds=.3):
    end = time.time() + seconds
    while time.time() < end:
        app.update(); time.sleep(.02)
def labels(menu):
    return [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)]
def right_click(lb, index, app):
    lb.see(index); app.update_idletasks(); box = lb.bbox(index)
    return SimpleNamespace(y=box[1] + max(1, box[3] // 2), x_root=120, y_root=120)

tmp = tempfile.mkdtemp(prefix="note-context-edit-test-"); app = None
popup_orig = tk.Menu.tk_popup
try:
    set_lang("zh"); skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)

    controls = {}
    for i, typ in enumerate(("1", "2", "S")):
        controls[typ] = {"color": "#ffffff", "width": 72 - i * 6, "height": 35, "radius": 20, "opacity": 100}
        controls[typ + "H"] = {"color": "#ffffff", "width": 90, "height": 46 - i * 2, "radius": 100, "opacity": 100}
        controls[typ + "L"] = {"color": "#ffffff", "width": 66 - i * 4, "opacity": 100}
    tap_saved = ns.shape_from_tap_design(skin, "Geo Tap", controls, outline_pct=2.0)
    for i, typ in enumerate(("1", "2", "S")):
        controls[typ + "H"].update({"width": 80 + i * 3, "height": 40, "radius": 90 + i})
        controls[typ + "L"]["width"] = 70 - i * 5
    ln_saved = ns.shape_from_ln_design(skin, "Geo LN", controls, base_ln="LN- circle", include_head=True, outline_pct=3.0)
    base_pal = ns.palette_by_id(ns.load_state(skin), "pastel")
    custom_colors = dict(base_pal["colors"]); custom_colors["1"] = "#123456ff"
    pal_saved = ns.save_custom_palette(skin, "Context Palette", custom_colors, outline="#abcdef", outline_pct=7.0)

    state = sc.State(os.path.join(tmp, "state.json")); state.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, state, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x860+0+0"); settle(app, .8); app.notebook.select(app.tab_notes); settle(app, .4)
    ws = app.tab_notes; nt = ws.notes; tw = app.tab_tweaks; d = ws.designer
    captured = []
    tk.Menu.tk_popup = lambda menu, x, y: captured.append(menu)

    print("== 1. 旧的下拉按钮和多余预览说明已从界面消失 ==")
    mb_texts = [str(w.cget("text")) for w in walk(nt) if w.winfo_class() == "Menubutton"]
    check(mb_texts == ["导入导出 ▾", "导入导出 ▾"], "palette/shape toolbars retain only Import / Export menus: %r" % mb_texts)
    ws.show_designer(); settle(app, .25)
    check(not hasattr(d, "palette_edit_cb") and not any(w.winfo_class() == "TCombobox" for w in walk(tw._n_opacity_sc.master.master)), "Custom Note schemes has no Existing palette selector")
    ws.show_notes(); settle(app, .25)
    bad_words = ("只改预览", "只预览", "不写盘", "preview only", "nothing written")
    shown_texts = []
    for w in walk(ws):
        try:
            if w.winfo_ismapped(): shown_texts.append(str(w.cget("text")))
        except Exception:
            pass
    check(not any(any(bad in txt.lower() for bad in bad_words) for txt in shown_texts), "no visible preview box or hint says preview-only / does not write")
    nt._update_hint({"tap": {"palette": {"colors": {"1": "#ff0000ff", "2": "#00ff00ff", "S": "#0000ffff"}}, "shape": {"gap": False}}})
    settle(app, .12)
    check(nt.hint_var.get() == "" and not nt._hint_lbl.winfo_manager(), "normal candidate preview is silent")
    nt._update_hint({"tap": {"palette": {"colors": {"1": "#ffffffff", "2": "#ffffffff", "S": "#ffffffff"}}, "shape": {"gap": False}}})
    check("同色" in nt.hint_var.get() and nt._hint_lbl.winfo_manager(), "real overlap warning still appears")
    nt._update_hint({"tap": {"palette": {"colors": {"1": "#ff0000ff", "2": "#00ff00ff", "S": "#0000ffff"}}, "shape": {"gap": False}}})
    check(not nt._hint_lbl.winfo_manager(), "leaving the warning hides the hint row again")

    print("== 2. 配色卡片右键：编辑 / 重命名 / 删除 ==")
    before = open(os.path.join(skin, "tweaks.json"), "rb").read()
    nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), pal_saved["id"]); settle(app, .15)
    check(len(captured) == 1 and labels(captured[-1]) == ["编辑配色…", "重命名配色…", "删除配色…"], "custom palette right-click has Edit / Rename / Delete in order: %r" % (labels(captured[-1]) if captured else []))
    check(nt.palette_id == pal_saved["id"], "right-click targets that card and makes it the candidate")
    captured[-1].invoke(0); settle(app, .4)
    check(ws.is_designer_active() and d.edit_palette_id == pal_saved["id"], "Edit palette jumps to Custom Note schemes with this custom palette as overwrite target")
    loaded_colors = ns._palette_colors_from_controls(tw._note_controls)
    check(loaded_colors == custom_colors, "palette edit loads all 9 RGBA slots: %r" % loaded_colors)
    check(abs(float(d.outline_pct.get()) - 7.0) < .01 and d.outline_color == "#abcdef", "palette edit loads outline colour/width: pct=%r colour=%r" % (d.outline_pct.get(), d.outline_color))
    check(open(os.path.join(skin, "tweaks.json"), "rb").read() == before, "opening palette edit alone writes nothing")
    ws.show_notes(); settle(app, .3)
    nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), "pastel"); settle(app, .15)
    check(len(captured) == 2 and labels(captured[-1]) == ["编辑配色…", "重命名配色…", "删除配色…"] and nt.palette_id == "pastel", "Pastel has the same Edit / Rename / Delete menu as any palette")
    captured[-1].invoke(0); settle(app, .4)
    check(ws.is_designer_active() and d.edit_palette_id == "pastel" and ns._palette_colors_from_controls(tw._note_controls) == ns.palette_by_id(ns.load_state(skin), "pastel")["colors"], "Edit palette opens Pastel itself as the overwrite target, not a built-in starting-point copy")
    ws.show_notes(); settle(app, .3)
    nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), pal_saved["id"])
    check(len(captured) == 3 and labels(captured[-1]) == ["编辑配色…", "重命名配色…", "删除配色…"], "custom palette context reopens with all actions")
    old_ask = nsui.simpledialog.askstring; nsui.simpledialog.askstring = lambda *a, **k: "Context Renamed"
    try:
        captured[-1].invoke(1); settle(app, .35)
    finally:
        nsui.simpledialog.askstring = old_ask
    check(ns.palette_by_id(ns.load_state(skin), pal_saved["id"])["name"] == "Context Renamed" and nt.palette_id == pal_saved["id"], "context Rename updates the right-clicked custom palette")
    nt._show_palette_menu(SimpleNamespace(x_root=120, y_root=120), pal_saved["id"])
    old_yes = nsui.messagebox.askyesno; nsui.messagebox.askyesno = lambda *a, **k: True
    try:
        captured[-1].invoke(2); settle(app, .35)
    finally:
        nsui.messagebox.askyesno = old_yes
    check(ns.palette_by_id(ns.load_state(skin), pal_saved["id"]) is None, "context Delete removes the right-clicked custom palette")

    print("== 3. 形状列表右键：内置只显示重命名/删除，不显示编辑 ==")
    nt.refresh_all(); settle(app, .3)
    for which, lb, target in (("tap", nt.tap_lb, "Tap- bold"), ("ln", nt.ln_lb, "LN- circle")):
        arr = nt._tap_shapes if which == "tap" else nt._ln_shapes
        captured.clear(); nt._show_shape_menu(right_click(lb, [s["name"] for s in arr].index(target), app), which); settle(app, .2)
        check(len(captured) == 1 and labels(captured[-1]) == ["重命名形状…", "删除形状…"], "%s built-in context omits Edit entirely: %r" % (which, labels(captured[-1]) if captured else []))
        check(nt._active_shape == which and (nt.tap_choice[1] if which == "tap" else nt.ln_choice[1]) == target, "%s right-click selects the built-in row as the action target" % which)
    captured.clear(); nt._show_shape_menu(right_click(nt.tap_lb, nt.tap_lb.size() - 1, app), "tap")
    check(not captured, "right-click on the New shape… action row opens no edit menu")
    nt.refresh_preview(); settle(app, .3)

    print("== 4. 自定义 Tap：右键编辑载入几何，保存更新同一记录 ==")
    names = [s["name"] for s in nt._tap_shapes]; captured.clear(); nt._show_shape_menu(right_click(nt.tap_lb, names.index("Geo Tap"), app), "tap"); settle(app, .2)
    check(labels(captured[-1]) == ["编辑形状…", "重命名形状…", "删除形状…"], "custom Tap context has Edit / Rename / Delete")
    captured[-1].invoke(0); settle(app, .45)
    check(ws.is_designer_active() and d.edit_shape_id == tap_saved["id"] and d.edit_shape_kind == "tap", "Edit shape jumps to the designer targeting Geo Tap")
    geom_ok = all(abs(tw._note_controls[t]["width"] - tap_saved["taps"][t]["width"]) < .01 and abs(tw._note_controls[t]["height"] - tap_saved["taps"][t]["height"]) < .01 and abs(tw._note_controls[t]["radius"] - tap_saved["taps"][t]["radius"]) < .01 for t in ns.TAP_TYPES)
    head_ok = all(abs(tw._note_controls[t + "H"]["width"] - tap_saved["heads"][t]["width"]) < .01 for t in ns.TAP_TYPES)
    check(geom_ok and head_ok and tw._note_cell == "1", "Tap 1/2/S geometry and H recipes load into the draft; first editable cell is selected: got=%r saved taps=%r heads=%r cell=%r" % ({t: {k: tw._note_controls[t].get(k) for k in ("width", "height", "radius")} for t in ns.TAP_TYPES}, tap_saved["taps"], {t: tap_saved["heads"][t]["width"] for t in ns.TAP_TYPES}, tw._note_cell))
    check(abs(float(d.outline_pct.get()) - 2.0) < .01, "shape's outline width is loaded with its geometry")
    tw._note_controls["1"]["width"] = 48.0
    tw._note_sync_widgets(); settle(app, .15)
    called = []; old_ask = ndui.simpledialog.askstring
    ndui.simpledialog.askstring = lambda *a, **k: called.append(a) or "BAD"
    try:
        d.import_shape("tap"); settle(app, .5)
    finally:
        ndui.simpledialog.askstring = old_ask
    st = ns.load_state(skin); raw = st["custom_shapes"].get(tap_saved["id"])
    check(not called and raw and raw["name"] == "Geo Tap" and raw["taps"]["1"]["width"] == 48.0 and raw["taps"]["2"]["width"] == tap_saved["taps"]["2"]["width"], "saving edited Tap updates the same id/name in place without asking a name")
    check(len([s for s in st["custom_shapes"].values() if s.get("name", "").startswith("Geo Tap")]) == 1 and len(st["custom_shapes"]) == 2, "no duplicate Tap shape is created")
    check(d.edit_shape_id == tap_saved["id"] and "已更新形状" in app.status.get() and "应用形状" in app.status.get(), "edit target stays active and status explains in-place update + Apply shape")

    print("== 5. 自定义 LN：底型/三轨宽度/H 一并载入，改底型与宽度后原地更新 ==")
    ws.show_notes(); settle(app, .35); names = [s["name"] for s in nt._ln_shapes]; captured.clear(); nt._show_shape_menu(right_click(nt.ln_lb, names.index("Geo LN"), app), "ln"); settle(app, .2)
    check(labels(captured[-1]) == ["编辑形状…", "重命名形状…", "删除形状…"], "custom LN context has Edit / Rename / Delete")
    captured[-1].invoke(0); settle(app, .45)
    check(ws.is_designer_active() and d.edit_shape_id == ln_saved["id"] and d.edit_shape_kind == "ln" and tw._note_cell == "1L", "Edit LN jumps to designer targeting Geo LN, with first LN cell selected")
    check(d.ln_base.get() == "LN- circle" and d.save_h_ln.get() is True and abs(float(d.outline_pct.get()) - 3.0) < .01, "LN base circle, save-H checkbox and outline width reflect the saved shape: base=%r saveH=%r pct=%r" % (d.ln_base.get(), d.save_h_ln.get(), d.outline_pct.get()))
    check(all(abs(tw._note_controls[t + "L"]["width"] - ln_saved["widths"][t]) < .01 for t in ns.TAP_TYPES), "all three LN body widths load from the saved shape")
    check(all(abs(tw._note_controls[t + "H"]["width"] - ln_saved["heads"][t]["width"]) < .01 for t in ns.TAP_TYPES), "LN-owned H geometry loads when has_head is true")
    d.ln_base.set("LN- dash"); settle(app, .2)
    for t, width in zip(ns.TAP_TYPES, (41.0, 37.0, 31.0)):
        tw._note_controls[t + "L"]["width"] = width
    tw._note_controls["1H"]["width"] = 77.0
    tw._note_sync_widgets(); settle(app, .15)
    called = []; ndui.simpledialog.askstring = lambda *a, **k: called.append(a) or "BAD"
    try:
        d.import_shape("ln"); settle(app, .5)
    finally:
        ndui.simpledialog.askstring = old_ask
    st = ns.load_state(skin); raw = st["custom_shapes"].get(ln_saved["id"])
    check(not called and raw and raw["name"] == "Geo LN" and raw["kind"] == "ln" and raw["ln_base"] == "LN- dash", "saving edited LN updates same id/name and stores the newly chosen base")
    check([raw["widths"][t] for t in ns.TAP_TYPES] == [41.0, 37.0, 31.0] and raw.get("has_head") is True and raw["heads"]["1"]["width"] == 77.0, "updated LN keeps H ownership and stores edited body widths + H width")
    check(len(st["custom_shapes"]) == 2 and st["custom_shapes"][tap_saved["id"]]["name"] == "Geo Tap", "LN update leaves the Tap shape and record count untouched")
finally:
    tk.Menu.tk_popup = popup_orig
    try:
        if app is not None: app.destroy()
    except Exception: pass
    shutil.rmtree(tmp, ignore_errors=True)

print("\nFAILS:", len(fails))
for f in fails: print(" -", f)
if fails: sys.exit(1)
print("CONTEXT MENUS + IN-PLACE GEOMETRIC SHAPE EDIT TEST OK")
