# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""本轮：Tweaks 五块同页 + 按钮归位；Notes 去通用方案(应用配色/应用形状) + 配色重命名 + 3个旧 bug 回归。"""
import os, re, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import note_studio_ui as nsui
from data import note_designer_ui as ndui
from PIL import Image

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)

def walk(w):
    for c in w.winfo_children():
        yield c
        yield from walk(c)

def read_ini(skin):
    return open(os.path.join(skin, "skin.ini"), encoding="utf-8-sig").read()

def s4(skin):
    return next(b for b in re.split(r"(?m)(?=^\[Mania\]\s*$)", read_ini(skin))[1:] if re.search(r"(?m)^\s*Keys\s*:\s*4\s*$", b))

def fld(b, k):
    m = re.search(r"(?mi)^\s*" + re.escape(k) + r"\s*:\s*(.+?)\s*$", b)
    return m.group(1) if m else None

tmp = tempfile.mkdtemp(prefix="ns-apply-test-")
msgs = []
for name in ("showinfo", "showwarning", "showerror"):
    setattr(sc.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)) or "ok")
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    _st0 = ns.load_state(skin); _st0["applied"] = {}; ns.save_state(skin, _st0)  # 真实皮肤已有用户应用记录；临时拷贝恢复“尚无已应用形状”的测试前提
    state_path = os.path.join(tmp, "state.json"); stobj = sc.State(state_path); stobj.save()
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, stobj, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x860+20+10"); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.55); app.update()
    ws = app.tab_notes; t = ws.notes; tw = app.tab_tweaks

    print("== 1. 主页面 / Tweaks 五块 ==")
    tabs = [app.notebook.tab(i, "text") for i in range(app.notebook.index("end"))]
    check(tabs == ["预设", "Note 方案", ".ini 编辑器", "贴图调整", "操作日志"], "top-level tabs are 5: %s" % tabs)
    check(str(app.tab_sp).startswith(str(tw)) and str(app.tab_sm).startswith(str(tw)), "Score Percent & Selection Mod live inside Tweaks (not top-level tabs)")
    check(not hasattr(tw, "_sub") and len(tw._top_host.pack_slaves()) == 2, "Tweaks has no sub-notebook; top host holds the two moved blocks")
    order = tw._content.pack_slaves()
    check(len(order) == 5 and len(order[0].pack_slaves()) == 2, "Tweaks page stacks percent, selection mod, judge, stage light, combo, hit in one scroll content")
    # find LabelFrames and check their action buttons
    lfs = [w for w in walk(tw._content) if w.winfo_class().lower() == "labelframe"]
    bytext = {w.cget("text"): w for w in lfs}
    jm = [b.cget("text") for b in walk(bytext["判定线样式"]) if b.winfo_class() == "Button"]
    cm = [b.cget("text") for b in walk(bytext["Combo 数字（一组）"]) if b.winfo_class() == "Button"]
    hm = [b.cget("text") for b in walk(bytext["Mania hit 贴图（逐个）"]) if b.winfo_class() == "Button"]
    check("应用" in jm and "恢复默认" not in jm, "judge box: only Apply inside the frame, no Restore defaults (%s)" % jm)
    check("应用" in cm and "恢复默认" in cm, "Combo: Apply + Restore defaults are inside its frame")
    check("应用" in hm and "恢复默认" in hm, "Hit: Apply + Restore defaults are inside its frame")
    top_apps = [b for b in walk(tw._top_host) if b.winfo_class() == "Button" and b.cget("text") == "应用"]
    check(len(top_apps) == 2 and all(b.cget("bg") == "#2e7d32" for b in top_apps), "Percent & Selection Mod now use the same green Apply button as the lower blocks")
    check(tw._scroll.winfo_height() < tw._content.winfo_reqheight() and tw._scroll.cget("scrollregion"), "Tweaks content taller than viewport, vertical scrollregion present")
    tw._scroll.yview_moveto(1.0); app.update(); check(tw._scroll.yview()[1] == 1.0, "Tweaks scroll reaches the bottom (Hit block)")
    tw._scroll.yview_moveto(0.0); app.update()

    print("== 2. 去通用方案：只保留 ①配色 / ②形状，各自应用 ==")
    check(not hasattr(t, "schemes_lb") and not hasattr(t, "formula_var") and not hasattr(t, "generate_and_apply"), "scheme list / formula / generate-apply are gone from NotesTab")
    check(hasattr(t, "apply_palette") and hasattr(t, "apply_shape") and not hasattr(ns, "save_whole_scheme") and not hasattr(ndui.NoteDesignerTab, "import_common_scheme"), "whole-scheme backend & designer save entry removed; apply palette/shape exist")
    # choose vivid + Tap-round/LN-circle, apply palette first with no applied shape yet -> uses current chosen shapes
    t._select_palette("vivid"); app.update()
    t.tap_lb.selection_clear(0, "end"); t.tap_lb.selection_set([x["name"] for x in t._tap_shapes].index("Tap- round")); t._on_shape_select("tap")
    t.ln_lb.selection_clear(0, "end"); t.ln_lb.selection_set([x["name"] for x in t._ln_shapes].index("LN- circle")); t._on_shape_select("ln"); app.update()
    msgs.clear(); t.apply_palette(); app.update(); time.sleep(.3); app.update(); st = ns.load_state(skin); th, lh = ns._applied_halves(st)
    check(not [m for m in msgs if m[0] == "showerror"] and th and lh, "Apply palette completes without error dialogs")
    check(th["shape"]["name"] == "Tap- round" and lh["shape"]["name"] == "LN- circle", "first Apply palette (no applied shape yet) uses the currently selected Tap- round + LN- circle")
    check(th["palette"]["colors"] == ns.palette_by_id(st, "vivid")["colors"] and "Vivid" in app.status.get() and fld(s4(skin), "NoteImage0") == "Custom/NoteStudio/rendered/%s/mania-note1" % st["applied"]["tap"], "palette colors written and paths redirected (status=%r)" % app.status.get())
    # now select a different palette + different shapes; Apply palette must keep applied shapes (not pending ones)
    t.tap_lb.selection_clear(0, "end"); t.tap_lb.selection_set([x["name"] for x in t._tap_shapes].index("Tap- circle")); t._on_shape_select("tap")
    t.ln_lb.selection_clear(0, "end"); t.ln_lb.selection_set([x["name"] for x in t._ln_shapes].index("LN- square")); t._on_shape_select("ln"); app.update()
    t._select_palette("pastel"); t.apply_palette(); app.update(); time.sleep(.3); app.update(); st = ns.load_state(skin); th, lh = ns._applied_halves(st)
    check(th["palette"]["colors"] == ns.palette_by_id(st, "pastel")["colors"] and th["shape"]["name"] == "Tap- round" and lh["shape"]["name"] == "LN- circle", "Apply palette recolors the currently applied shapes and does not apply pending shape changes")
    check(t.tap_choice == ("shape", "Tap- round") and t.ln_choice == ("shape", "LN- circle") and t.palette_id == "pastel", "after palette apply the candidate reflects applied shapes + applied palette")
    # select new shapes; Apply shape must keep applied Pastel palette (even if we select Vivid in UI without applying it)
    t.tap_lb.selection_clear(0, "end"); t.tap_lb.selection_set([x["name"] for x in t._tap_shapes].index("Tap- circle")); t._on_shape_select("tap")
    t.ln_lb.selection_clear(0, "end"); t.ln_lb.selection_set([x["name"] for x in t._ln_shapes].index("LN- square")); t._on_shape_select("ln"); app.update()
    t._select_palette("vivid"); app.update()   # pending palette, not applied
    t.apply_shape(); app.update(); time.sleep(.3); app.update(); st = ns.load_state(skin); th, lh = ns._applied_halves(st)
    check(th["shape"]["name"] == "Tap- circle" and lh["shape"]["name"] == "LN- square", "Apply shape applies the newly selected Tap- circle + LN- square")
    check(th["palette"]["colors"] == ns.palette_by_id(st, "pastel")["colors"] and t.palette_id == "pastel", "Apply shape keeps the previously applied Pastel palette, not the pending Vivid selection; candidate resyncs to Pastel")
    check("应用形状" in app.status.get() and "Tap- circle" in app.status.get(), "Apply shape status reports the applied silhouettes: %r" % app.status.get())
    check(fld(s4(skin), "NoteImage0") == "Custom/NoteStudio/rendered/%s/mania-note1" % st["applied"]["tap"] and fld(s4(skin), "NoteImage0L") == "Custom/NoteStudio/rendered/%s/mania-note1L" % st["applied"]["ln"], "ini paths point at the newly applied Tap/LN halves")
    pn = t.preset_notes(); check(pn and pn.get("studio", {}).get("tap") == st["applied"]["tap"] and pn.get("studio", {}).get("ln") == st["applied"]["ln"], "preset capture references applied palette+shape halves")

    print("== 3. 配色重命名 ==")
    p0 = ns.palette_by_id(ns.load_state(skin), "pastel")
    old_ask = nsui.simpledialog.askstring; nsui.simpledialog.askstring = lambda *a, **k: "Never Builtin"
    msgs.clear()
    try:
        t.rename_current_palette(); app.update()
    finally:
        nsui.simpledialog.askstring = old_ask
    check(not [m for m in msgs if m[0] in ("showinfo", "showerror")] and ns.palette_by_id(ns.load_state(skin), "pastel")["name"] == "Never Builtin" and ns.palette_by_id(ns.load_state(skin), "pastel")["colors"] == p0["colors"], "built-in palette can be renamed as a display alias without changing its colours")
    # save custom palette then rename it
    pal = ns.save_custom_palette(skin, "Rename Me", p0["colors"], outline=p0["outline"], pid="pal_for_rename_test")
    t.refresh_all(); t._select_palette(pal["id"]); app.update()
    old_ask = nsui.simpledialog.askstring; nsui.simpledialog.askstring = lambda *a, **k: "Renamed Palette"
    try:
        t.rename_current_palette(); app.update()
    finally:
        nsui.simpledialog.askstring = old_ask
    st = ns.load_state(skin); rp = ns.palette_by_id(st, pal["id"])
    check(rp["name"] == "Renamed Palette" and rp["colors"] == pal["colors"] and rp["outline"] == pal["outline"], "custom palette rename keeps id/colors/outline and updates its name")
    check(any(x["name"] == "Renamed Palette" for x in t._palettes) and "Renamed Palette" in app.status.get(), "palette cards/list refreshed to show new name")

    print("== 4. 旧 bug1: 深蓝高亮跟随点击；旧 bug2: 5% 描边存配色后回预设页可见；bug3: 配色卡片横向滚动 ==")
    ws.show_designer(); app.update(); time.sleep(.15); app.update()
    tw._note_select_cell("1"); app.update(); tw._note_select_cell("1L"); app.update()
    check(tw._note_btns["1L"].cget("bg") == "#1565c0" and tw._note_btns["1"].cget("bg") != "#1565c0", "highlight moves from cell 1 to 1L")
    tw._note_select_cell("2H"); app.update()
    check(tw._note_btns["2H"].cget("bg") == "#1565c0" and tw._note_btns["1L"].cget("bg") != "#1565c0" and tw._note_cell == "2H", "highlight moves to 2H and target cell follows")
    tw._note_select_cell("1"); app.update()
    ws.designer.outline_pct.set("5"); ws.designer.outline_color = "#ff00aa"
    old_ask = ndui.simpledialog.askstring; ndui.simpledialog.askstring = lambda *a, **k: "Outline Five"
    try:
        ws.designer.import_palette(); app.update(); time.sleep(.15); app.update()
    finally:
        ndui.simpledialog.askstring = old_ask
    st = ns.load_state(skin); p5 = next((x for x in ns.all_palettes(st) if x["name"] == "Outline Five"), None)
    check(p5 is not None and p5.get("outline_pct") == 5.0 and p5.get("outline") == "#ff00aa", "saving palette stores 5% outline width and colour")
    ws.show_notes(); app.update(); time.sleep(.25); app.update()
    t.tap_choice = ("shape", "Tap- bold"); t.ln_choice = ("shape", "LN- nail"); t.fixed_id = None; t.fixed_var.set("")
    t._select_palette(p5["id"]); app.update(); time.sleep(.45); app.update(); cand = t._candidate()
    check(cand["tap"]["palette"].get("outline_pct") == 5.0, "preset candidate keeps palette's 5% outline setting")
    im = Image.open(t._preview.note_overrides["mania-note1"]).convert("RGBA"); mid = im.height // 2
    edge = next((im.getpixel((x, mid)) for x in range(im.width) if im.getpixel((x, mid))[3] > 0), None)
    check(edge is not None and edge[:3] == (255, 0, 170), "shared 7K preview on preset page shows the outline edge (%r)" % (edge,))
    for i in range(12):
        ns.save_custom_palette(skin, "Many %02d" % i, {k: "#%02x%02x%02xff" % (40 + i * 10, 80 + i * 5, 150) for k in ns.COLOR_KEYS}, outline="#ffffff")
    t.refresh_all(); app.update(); app.update_idletasks(); app.update()
    bbox = t._quick_canvas.bbox("all"); cw = t._quick_canvas.winfo_width()
    check(t._quick_xbar.winfo_ismapped() and bbox is not None and bbox[2] > cw and t._quick_canvas.xview()[1] < 1.0, "palette strip overflows into a working horizontal scrollbar (%d cards)" % len(t._quick_btns))
    t._quick_canvas.xview_moveto(1.0); app.update(); app.update_idletasks(); app.update()
    check(t._quick_canvas.xview()[1] == 1.0, "palette strip reaches the last card by horizontal scroll")
    app.destroy(); print("\\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("NOTES APPLY + RENAME + TWEAKS BUTTONS TEST OK")
sys.exit(1 if fails else 0)
