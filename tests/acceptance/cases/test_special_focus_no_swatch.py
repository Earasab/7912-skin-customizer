# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""专用方案：选中下拉项即预览并清除形状高亮；重复预览按钮已删除；外部方案支持右键重命名/删除。"""
import os, re, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)

tmp = tempfile.mkdtemp(prefix="special-focus-test-")
msgs = []
for name in ("showinfo", "showwarning", "showerror"):
    setattr(sc.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)) or "ok")
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    stobj = sc.State(os.path.join(tmp, "state.json")); stobj.save()
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, stobj, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x860+20+10"); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.55); app.update()
    ws = app.tab_notes; t = ws.notes
    o2_name = next(f["name"] for f in t._fixed if f["id"] == "fx_o2jam")
    if t.fixed_id:  # the copied live skin may currently have a special scheme applied; start from an ordinary palette candidate
        t._select_palette(t._palettes[0]["id"]); app.update(); time.sleep(.15); app.update()

    print("== 1. 选择专用方案 -> 上方 Tap/LN 列表蓝色选中消失 ==")
    check(len(t.tap_lb.curselection()) > 0 and len(t.ln_lb.curselection()) > 0, "before choosing a special scheme both shape lists have a blue selection")
    t.fixed_var.set(o2_name); t._on_fixed_select(); app.update(); time.sleep(.15); app.update()
    check(t.fixed_id == "fx_o2jam" and t._candidate().get("fixed", {}).get("id") == "fx_o2jam", "selecting O2jam in the special dropdown switches the candidate preview to the special scheme")
    check(t.tap_lb.curselection() == () and t.ln_lb.curselection() == (), "selecting special scheme clears the blue selection in BOTH Tap and LN shape lists")
    # Selecting the dropdown item itself previews; the redundant Preview special button is gone.
    check(not hasattr(t, "preview_fixed") and not any(str(w.cget("text")) == "预览专用方案" for w in t.fixed_cb.master.winfo_children() if w.winfo_class() == "Button"), "redundant Preview special button and method are removed; dropdown selection alone previews")
    # apply should keep them cleared after refresh_all
    t.apply_fixed(); app.update(); time.sleep(.3); app.update()
    sd = ns.load_state(skin)
    check(sd.get("applied", {}).get("tap") == "fx_o2jam" and t.fixed_id == "fx_o2jam", "Apply special scheme applied fx_o2jam and kept fixed mode")
    check(t.tap_lb.curselection() == () and t.ln_lb.curselection() == (), "after Apply special (refresh_all) both shape lists remain cleared/unfocused")
    check(not [m for m in msgs if m[0] == "showerror"], "no error dialogs while selecting/applying special scheme")

    print("== 2. 离开专用方案后恢复普通形状候选与列表选中 ==")
    t._select_palette("pastel"); app.update(); time.sleep(.2); app.update()
    check(t.fixed_id is None and t.fixed_var.get() == "" and not t._candidate().get("fixed"), "clicking a palette card leaves special preview")
    check(len(t.tap_lb.curselection()) == 1 and len(t.ln_lb.curselection()) == 1, "leaving special mode restores the Tap/LN selection highlight to the current shapes")
    t.fixed_var.set(o2_name); t._on_fixed_select(); app.update()
    check(t.tap_lb.curselection() == () and t.ln_lb.curselection() == (), "selecting special again clears both lists")
    # user clicks a Tap shape in the listbox while in special mode
    idx = [s["name"] for s in t._tap_shapes].index("Tap- circle")
    t.tap_lb.selection_set(idx); t._on_shape_select("tap"); app.update(); time.sleep(.2); app.update()
    check(t.fixed_id is None and t.tap_choice == ("shape", "Tap- circle"), "clicking a Tap shape leaves special mode and picks Tap- circle")
    check(t.tap_lb.curselection() == (idx,) and len(t.ln_lb.curselection()) == 1, "both shape lists regain their matching selections after leaving special via a shape click")

    print("== 3. 预览框下方的九格颜色条已删除 ==")
    check(not hasattr(ws, "swatch_frame") and not hasattr(ws, "_swatch_labels"), "NotesWorkspace no longer creates swatch_frame / _swatch_labels")
    check(not hasattr(t, "_swatch_labels") and not hasattr(t, "_update_swatches"), "NotesTab has no swatch labels or updater left")
    children = ws.preview_canvas.master.winfo_children()
    note_lbl = [w for w in children if w.winfo_class() == "Label" and w.keys() and "其他调整项见" in str(w.cget("text"))]
    check(ws.preview_canvas is app.preview_canvas and ws.preview_canvas.master is app._preview_pane and not note_lbl, "Notes uses the main-window shared preview dock; obsolete footer labels are gone: %r" % [str(w) for w in children])
    check(ws.preview_canvas.winfo_ismapped() and ws.preview_canvas.winfo_height() >= 500, "shared preview exists and is visible beside Notes")
    # ensure preview drawing path still runs fine
    t.refresh_preview(); app.update(); time.sleep(.25); app.update()
    check(not [m for m in msgs if m[0] in ("showerror", "showwarning")], "preview still refreshes without errors after removing the swatch bar")

    print("== 4. 外部专用方案：下拉列表右键重命名 / 删除 ==")
    from types import SimpleNamespace
    ext = os.path.join(tmp, "outside artwork"); os.makedirs(ext)
    for base in ("mania-note1", "mania-note2", "mania-noteS"):
        for suffix in (".png", "H.png", "L.png"):
            with open(os.path.join(ext, base + suffix), "wb") as f:
                f.write(b"test artwork")
    imported = ns.import_fixed_from_folder(skin, "External Demo", ext)
    t.refresh_all(); app.update()
    pop = str(t.fixed_cb.tk.call("ttk::combobox::PopdownWindow", t.fixed_cb)); pop_list = pop + ".f.l"
    tags = [str(x) for x in t.fixed_cb.tk.call("bindtags", pop_list)]
    pop_tag = next((x for x in tags if x.startswith("FixedSchemePopup_")), "")
    check(bool(pop_tag) and bool(t.fixed_cb.bind_class(pop_tag, "<Button-3>")), "the expanded combobox listbox has the right-click binding")
    idx = next(i for i, f in enumerate(t._fixed) if f["id"] == imported["id"])
    import tkinter as tk
    original_popup = tk.Menu.tk_popup; posted_menus = []
    tk.Menu.tk_popup = lambda menu, *a, **k: posted_menus.append(menu)
    def open_popup_menu():
        # Post the real popup listbox so Tk populates row geometry, then deliver a real right-button event to it.
        t.fixed_cb.tk.call("ttk::combobox::Post", t.fixed_cb); app.update()
        bbox = t.fixed_cb.tk.call(pop_list, "bbox", idx)
        x, y = int(bbox[0]) + int(bbox[2]) // 2, int(bbox[1]) + int(bbox[3]) // 2
        before = len(posted_menus)
        t.fixed_cb.tk.call("event", "generate", pop_list, "<Button-3>", "-x", x, "-y", y, "-rootx", 300, "-rooty", 300)
        app.update()
        return len(posted_menus) == before + 1
    old_ask = sc.simpledialog.askstring; old_yes = sc.messagebox.askyesno
    sc.simpledialog.askstring = lambda *a, **k: "Renamed Demo"
    sc.messagebox.askyesno = lambda *a, **k: True
    try:
        check(open_popup_menu() and t.fixed_id == imported["id"] and t.fixed_var.get() == "External Demo" and len(posted_menus) == 1, "right-clicking a list row selects that imported scheme and opens its menu")
        labels = [t._context_menu.entrycget(i, "label") for i in range(t._context_menu.index("end") + 1)]
        check(labels == ["重命名专用方案…", "删除专用方案…"], "imported special menu offers Rename and Delete: %r" % labels)
        t._context_menu.invoke(0); app.update()
        renamed = next((f for f in ns.all_fixed_schemes(ns.load_state(skin)) if f["id"] == imported["id"]), None)
        check(renamed is not None and renamed["name"] == "Renamed Demo" and t.fixed_var.get() == "Renamed Demo", "Rename updates the library, dropdown and selected display name")
        check(os.path.isfile(os.path.join(skin, *imported["dir_rel"].split("/"), "mania-note1.png")), "renaming keeps the copied artwork and its stable id")
        idx = next(i for i, f in enumerate(t._fixed) if f["id"] == imported["id"])
        check(open_popup_menu(), "renamed scheme can be opened from the popup list again")
        t._context_menu.invoke(1); app.update()
        state = ns.load_state(skin)
        check(not any(f["id"] == imported["id"] for f in state["fixed_schemes"]) and not os.path.exists(os.path.join(skin, *imported["dir_rel"].split("/"))), "Delete removes the library entry and its copied source folder")
        check(t.fixed_id is None and t.fixed_var.get() == "", "deleted scheme is no longer selected in the dropdown")
        t.fixed_var.set(o2_name); t._on_fixed_select(); app.update(); t._context_menu = None
        before = len(posted_menus)
        t._show_fixed_menu(SimpleNamespace(widget=t.fixed_cb, x_root=200, y_root=200))
        builtin_labels = [t._context_menu.entrycget(i, "label") for i in range(t._context_menu.index("end") + 1)]
        check(len(posted_menus) == before + 1 and builtin_labels == ["重命名专用方案…", "删除专用方案…"], "built-in O2jam also offers Rename and Delete")
        t._context_menu.invoke(0); app.update()
        renamed_state = ns.load_state(skin)
        renamed_o2 = next((f for f in renamed_state["fixed_schemes"] if f["id"] == "fx_o2jam"), None)
        check(t.fixed_id == "fx_o2jam" and t.fixed_var.get() == "Renamed Demo" and renamed_o2 is not None and renamed_o2["name"] == "Renamed Demo" and "builtin" not in renamed_o2, "O2jam is renamed as an ordinary shared-library record")
        t._show_fixed_menu(SimpleNamespace(widget=t.fixed_cb, x_root=200, y_root=200)); t._context_menu.invoke(1); app.update()
        deleted_state = ns.load_state(skin)
        check(not any(f["id"] == "fx_o2jam" for f in deleted_state["fixed_schemes"]) and not any(f["id"] == "fx_o2jam" for f in t._fixed) and t.fixed_var.get() == "" and "deleted_builtin_fixed" not in deleted_state, "deleting O2jam removes the same record type; it disappears from library and dropdown")
        check(os.path.isfile(os.path.join(skin, "Custom", "NoteStudio", "rendered", "fx_o2jam", "mania-note1.png")), "deleting O2jam leaves the rendered artwork already applied to the skin")
    finally:
        tk.Menu.tk_popup = original_popup; sc.simpledialog.askstring = old_ask; sc.messagebox.askyesno = old_yes
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("SPECIAL FOCUS + NO SWATCH TEST OK")
sys.exit(1 if fails else 0)
