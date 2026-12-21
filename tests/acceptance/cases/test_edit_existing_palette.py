# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""在自定义页基于已有配色编辑：载入自定义配色后保存直接更新原记录；内置配色另存新配色；占位新建。"""
import os, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import note_designer_ui as ndui

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
tmp = tempfile.mkdtemp(prefix="edit-existing-palette-test-")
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
    p0 = ns.palette_by_id(ns.load_state(skin), "pastel")
    ent = ns.save_custom_palette(skin, "Nurture Old", p0["colors"], outline="#ffffff")
    assert "outline_pct" not in ns.palette_by_id(ns.load_state(skin), ent["id"])
    n0 = len(ns.all_palettes(ns.load_state(skin)))
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, stobj, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.5); app.update()
    ws = app.tab_notes; t = ws.notes; tw = app.tab_tweaks
    ws.show_designer(); app.update(); time.sleep(.3); app.update(); d = ws.designer

    print("== 1. 右侧已有配色栏：列出占位 + 内置 + 自定义 ==")
    vals = d.palette_edit_cb.cget("values")
    check(vals[0] == d._edit_placeholder and "Nurture Old" in vals and "Pastel" in vals, "dropdown has 新建配色 placeholder + existing palettes incl. custom Nurture Old")
    check(d.edit_palette_var.get() == d._edit_placeholder and d.edit_palette_id is None, "default is new-palette placeholder, no edit target")
    edit_box = d.palette_edit_cb.master
    check(edit_box.winfo_class().lower() == "labelframe" and edit_box.cget("text") == "已有配色", "existing-palette column is a 已有配色 LabelFrame")
    check(str(edit_box).startswith(str(tw._n_opacity_sc.master.master)) and edit_box.winfo_rootx() > tw._n_opacity_sc.master.winfo_rootx(), "已有配色 column is to the right of Opacity")

    print("== 2. 选择自定义配色：载入全部颜色/描边/宽度（旧配色缺 outline_pct 视为 0） ==")
    d.edit_palette_var.set("Nurture Old"); d._on_edit_palette_select(); app.update(); time.sleep(.15); app.update()
    check(d.edit_palette_id == ent["id"], "choosing custom Nurture Old sets edit target to its id")
    loaded = ns._palette_colors_from_controls(tw._note_controls)
    check(loaded == p0["colors"], "all 9 slot colours (RGBA) loaded into the nine-grid controls")
    check(d.outline_pct.get() == "0" and d.outline_color == "#ffffff" and d.outline_hex.get() == "#ffffff", "legacy palette without outline_pct loads outline width 0 + saved outline colour")
    check("已载入配色" in app.status.get() and "Nurture Old" in app.status.get(), "status says existing custom palette was loaded")

    print("== 3. 修改后点保存配色：原地更新原记录，不弹命名框、不生成 (2) ==")
    d.outline_pct.set("5")
    tw._note_select_cell("1"); tw._ctrls["note"]["vars"]["hex"].set("#123456"); app.update()
    check(tw._note_controls["1"]["color"].lower() == "#123456", "edited Note body colour is in the draft controls")
    old_ask = ndui.simpledialog.askstring; called = []
    def _fail_ask(*a, **k):
        called.append(a); return "BAD NEW NAME"
    ndui.simpledialog.askstring = _fail_ask
    msgs.clear()
    try:
        d.import_palette(); app.update(); time.sleep(.2); app.update()
    finally:
        ndui.simpledialog.askstring = old_ask
    st = ns.load_state(skin); u = ns.palette_by_id(st, ent["id"])
    check(not called, "saving an edited existing custom palette does NOT ask for a name")
    check(u is not None and u["name"] == "Nurture Old" and u.get("outline_pct") == 5.0 and u.get("outline") == "#ffffff", "original palette record updated in place with 5% white outline (name/id unchanged)")
    check(u["colors"]["1"].lower().startswith("#123456") and u["colors"]["1"][-2:].lower() == p0["colors"]["1"][-2:].lower() and u["colors"]["2"] == p0["colors"]["2"], "updated custom palette keeps edited body colour (with its original alpha) and all other original slot colours")
    check(len(ns.all_palettes(st)) == n0 and not any(x["name"] == "BAD NEW NAME" or x["name"] == "Nurture Old (2)" for x in ns.all_palettes(st)), "no new palette / (2) copy was created by the overwrite")
    check(d.edit_palette_id == ent["id"] and d.edit_palette_var.get() == "Nurture Old" and "已更新配色" in app.status.get() and "应用配色" in app.status.get(), "edit target stays selected; status says updated in place + Apply palette to write")
    check(not [m for m in msgs if m[0] in ("showerror", "showwarning")], "no error/warning dialogs during in-place update")

    print("== 4. 选回占位“新建配色”: 保存配色重新弹名并新建记录 ==")
    d.edit_palette_var.set(d._edit_placeholder); d._on_edit_palette_select(); app.update()
    check(d.edit_palette_id is None, "choosing 新建配色 clears edit target")
    old_ask = ndui.simpledialog.askstring; ndui.simpledialog.askstring = lambda *a, **k: "Fresh Palette"
    try:
        d.import_palette(); app.update(); time.sleep(.15); app.update()
    finally:
        ndui.simpledialog.askstring = old_ask
    st = ns.load_state(skin)
    check(any(x["name"] == "Fresh Palette" and not x.get("builtin") for x in ns.all_palettes(st)) and len(ns.all_palettes(st)) == n0 + 1, "with placeholder selected, Save palette asks a name and creates a new palette")
    check(d.edit_palette_id is None and d.edit_palette_var.get() == d._edit_placeholder and "新配色" in app.status.get(), "after new save dropdown returns to placeholder + status marks new palette")

    print("== 5. 内置配色可当起点，但保存为新的自定义配色（不改内置） ==")
    d.edit_palette_var.set("Pastel"); d._on_edit_palette_select(); app.update(); time.sleep(.15); app.update()
    check(d.edit_palette_id is None and ns._palette_colors_from_controls(tw._note_controls) == p0["colors"], "built-in Pastel loads its colours as a starting point but has no overwrite target")
    check("内置配色" in app.status.get() and "新的自定义配色" in app.status.get(), "status explains saving from a built-in will create a new custom palette")
    before = ns.load_state(skin); n_before = len(ns.all_palettes(before))
    old_ask = ndui.simpledialog.askstring; ndui.simpledialog.askstring = lambda *a, **k: "Pastel Copy"
    try:
        d.import_palette(); app.update(); time.sleep(.15); app.update()
    finally:
        ndui.simpledialog.askstring = old_ask
    after = ns.load_state(skin)
    check(any(x["name"] == "Pastel Copy" and not x.get("builtin") for x in ns.all_palettes(after)) and len(ns.all_palettes(after)) == n_before + 1, "saving built-in-based draft creates a new custom palette")
    check(ns.palette_by_id(after, "pastel")["colors"] == p0["colors"], "built-in Pastel remains unchanged")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("EDIT EXISTING PALETTE TEST OK")
sys.exit(1 if fails else 0)
