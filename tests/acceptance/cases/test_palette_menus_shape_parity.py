# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""配色操作归并 + 去掉新建配色；形状补齐 当前形状(重命名/删除) + 导入导出；顶层标签 note 方案。"""
import os, shutil, sys, tempfile, time, json
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import note_studio_ui as nsui

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)
def menu_labels(mb):
    m = mb.nametowidget(mb.cget("menu"))
    return [m.entrycget(i, "label") for i in range(2 if m.index("end") == 1 else m.index("end") + 1)]

tmp = tempfile.mkdtemp(prefix="menus-parity-test-")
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
    app.geometry("1280x860+20+10"); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.5); app.update()
    ws = app.tab_notes; t = ws.notes

    print("== 1. 顶层标签与配色操作菜单 ==")
    tabs = [app.notebook.tab(i, "text") for i in range(app.notebook.index("end"))]
    check(tabs[1] == "note 方案" and tabs == ["预设", "note 方案", ".ini 编辑器", "贴图调整", "操作日志"], "top-level Notes tab is renamed to note 方案: %r" % tabs)
    mbs = [w for w in walk(t) if w.winfo_class() == "Menubutton"]
    mbt = {m.cget("text"): m for m in mbs}
    check("当前配色… ▾" in mbt and "导入导出 ▾" in mbt and "更多配色… ▾" not in mbt, "palette toolbar now has 当前配色… and 导入导出 menus (旧更多配色 gone)")
    check(menu_labels(mbt["当前配色… ▾"]) == ["重命名当前配色…", "删除当前配色…"], "当前配色… contains rename / delete only; 编辑当前配色 removed")
    check(not hasattr(t, "edit_current_palette"), "edit_current_palette method removed from NotesTab")
    all_ie = [m for m in mbs if m.cget("text") == "导入导出 ▾" and any("配色" in x for x in menu_labels(m))]
    check(len(all_ie) == 1 and menu_labels(all_ie[0]) == ["导入配色 JSON…", "导出当前配色 JSON…"], "palette 导入导出 contains import / export only")
    btns = [w.cget("text") for w in walk(t) if w.winfo_class() == "Button"]
    check("新建配色…" not in btns and not hasattr(t, "new_palette"), "redundant 新建配色 button + method removed")
    # shape toolbar also has the same two-menu pattern
    sh_mbs = [m for m in mbs if m.cget("text") in ("当前形状… ▾", "导入导出 ▾")]
    check(any(m.cget("text") == "当前形状… ▾" for m in mbs), "shape toolbar has a 当前形状… menu")
    scm = next(m for m in mbs if m.cget("text") == "当前形状… ▾")
    check(menu_labels(scm) == ["重命名当前形状…", "删除选中形状…"], "当前形状… contains rename / delete")
    sio = [m for m in mbs if m.cget("text") == "导入导出 ▾" and any("形状" in x for x in menu_labels(m))]
    check(len(sio) == 1 and menu_labels(sio[0]) == ["导入形状 JSON…", "导出当前形状 JSON…"], "shape 导入导出 contains import / export JSON")

    print("== 2. 形状重命名 / 导出 / 导入 ==")
    # make a custom LN shape with own H directly
    ctr = {k: dict(v) for k, v in t.winfo_children()[0].master.master.master.master.master.master.master.master.master if False} if False else {k: dict(v) for k, v in ws.tweaks._note_controls.items()}
    lnshape = ns.shape_from_ln_design(skin, "Export LN Base", ctr, base_ln="LN- circle", include_head=True, outline_pct=0.0)
    t.refresh_all(); app.update()
    idx = [s["name"] for s in t._ln_shapes].index("Export LN Base")
    t.ln_lb.selection_clear(0, "end"); t.ln_lb.selection_set(idx); t._on_shape_select("ln"); app.update()
    check(t._active_shape == "ln" and t.ln_choice == ("shape", "Export LN Base"), "selecting the LN custom shape makes it the active shape")
    old_ask = nsui.simpledialog.askstring; nsui.simpledialog.askstring = lambda *a, **k: "Renamed LN"
    msgs.clear()
    try:
        t.rename_current_shape(); app.update()
    finally:
        nsui.simpledialog.askstring = old_ask
    sd = ns.load_state(skin); names = [s["name"] for s in sd["custom_shapes"].values()]
    check("Renamed LN" in names and "Export LN Base" not in names, "rename_current_shape renames the custom LN record")
    check(t.ln_choice == ("shape", "Renamed LN") and "Renamed LN" in [s["name"] for s in t._ln_shapes], "renamed LN is reflected in choice and LN list")
    # builtin rename rejected
    t.tap_lb.selection_clear(0, "end"); t.tap_lb.selection_set(0); t._on_shape_select("tap"); app.update()
    msgs.clear(); t.rename_current_shape(); app.update()
    check(any(m[0] == "showinfo" for m in msgs) and ns.all_tap_shapes(ns.load_state(skin))[0]["name"] == "Tap- bold", "built-in shape rename rejected with info; built-in name unchanged")
    # export active custom LN to JSON
    t.ln_lb.selection_clear(0, "end"); t.ln_lb.selection_set([s["name"] for s in t._ln_shapes].index("Renamed LN")); t._on_shape_select("ln"); app.update()
    outpath = os.path.join(tmp, "renamed_ln.json")
    old_save = nsui.filedialog.asksaveasfilename; nsui.filedialog.asksaveasfilename = lambda *a, **k: outpath
    msgs.clear()
    try:
        t.export_current_shape(); app.update()
    finally:
        nsui.filedialog.asksaveasfilename = old_save
    check(os.path.isfile(outpath) and not [m for m in msgs if m[0] == "showerror"], "custom LN exported to JSON without errors")
    data = json.load(open(outpath, encoding="utf-8"))
    check(data.get("kind") == "ln" and data.get("has_head") is True and data.get("ln_base") == "LN- circle" and "id" not in data and "builtin" not in data and data.get("name") == "Renamed LN", "exported LN JSON carries geometry/base/H info without internal id/builtin flags")
    # import JSON -> new custom shape with unique name, selected on LN side
    old_open = nsui.filedialog.askopenfilename; nsui.filedialog.askopenfilename = lambda *a, **k: outpath
    msgs.clear()
    try:
        t.import_shape_json(); app.update(); time.sleep(.15); app.update()
    finally:
        nsui.filedialog.askopenfilename = old_open
    sd = ns.load_state(skin); ln_names = [s["name"] for s in ns.all_ln_shapes(sd)]; newname = t.ln_choice[1]
    check(newname != "Renamed LN" and newname in ln_names and t._active_shape == "ln", "imported LN JSON becomes a new LN shape with unique name and is selected (%r)" % newname)
    newshape = ns.shape_by_name(sd, newname, "ln")
    check(newshape and newshape.get("has_head") and newshape.get("ln_base") == "LN- circle" and newshape.get("widths") == data.get("widths"), "imported shape preserves base/widths/H recipe")
    # builtin export rejected
    t.ln_lb.selection_clear(0, "end"); t.ln_lb.selection_set([s["name"] for s in t._ln_shapes].index("LN- square")); t._on_shape_select("ln"); app.update()
    msgs.clear(); t.export_current_shape(); app.update()
    check(any(m[0] == "showinfo" for m in msgs), "built-in shape export is rejected with info")
    # invalid JSON rejected cleanly
    badpath = os.path.join(tmp, "bad.json"); open(badpath, "w", encoding="utf-8").write('{"kind":"tap","name":"bad"}')
    old_open = nsui.filedialog.askopenfilename; nsui.filedialog.askopenfilename = lambda *a, **k: badpath; msgs.clear()
    try:
        t.import_shape_json(); app.update()
    finally:
        nsui.filedialog.askopenfilename = old_open
    check(any(m[0] == "showerror" for m in msgs), "malformed shape JSON is rejected with an error dialog, not a crash")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("PALETTE MENUS + SHAPE PARITY TEST OK")
sys.exit(1 if fails else 0)
