# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""本轮：保存形状拆分(Tap/LN + H归属自动规则) + Tweaks 5块统一 LabelFrame/按钮右下。"""
import os, re, shutil, sys, tempfile, time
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

def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)

def ini_text(skin):
    return open(os.path.join(skin, "skin.ini"), encoding="utf-8-sig").read()
def s4(skin):
    return next(b for b in re.split(r"(?m)(?=^\[Mania\]\s*$)", ini_text(skin))[1:] if re.search(r"(?m)^\s*Keys\s*:\s*4\s*$", b))
def fld(b, k):
    m = re.search(r"(?mi)^\s*" + re.escape(k) + r"\s*:\s*(.+?)\s*$", b)
    return m.group(1) if m else None

tmp = tempfile.mkdtemp(prefix="split-shape-test-")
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
    ws = app.tab_notes; t = ws.notes; tw = app.tab_tweaks
    ws.show_designer(); app.update(); time.sleep(.2); app.update(); d = ws.designer

    print("== 1. H 默认存 Tap；显式 include_head 才存进 LN，与 LN 底型无关 ==")
    # backend: LN-only base square has no H, circle has own H
    pal = ns.palette_by_id(ns.load_state(skin), "pastel")
    ctr = {k: dict(v) for k, v in tw._note_controls.items()}
    sq = ns.shape_from_ln_design(skin, "Probe LN Square", ctr, base_ln="LN- square", outline_pct=2.0)
    ci = ns.shape_from_ln_design(skin, "Probe LN Circle", ctr, base_ln="LN- circle", outline_pct=2.0)
    cih = ns.shape_from_ln_design(skin, "Probe LN Circle H", ctr, base_ln="LN- circle", include_head=True, outline_pct=2.0)
    tp = ns.shape_from_tap_design(skin, "Probe Tap", ctr, outline_pct=2.0)
    check(sq["kind"] == "ln" and not sq.get("has_head") and not sq.get("heads"), "LN square save -> kind ln, has_head False, no heads")
    check(ci["kind"] == "ln" and not ci.get("has_head") and not ci.get("heads"), "LN circle save with default include_head=False -> NO own H (base type no longer decides)")
    check(cih["kind"] == "ln" and cih.get("has_head") and set(cih.get("heads", {})) == set(ns.TAP_TYPES), "LN save with explicit include_head=True -> includes H recipe even for circle base")
    check(tp["kind"] == "tap" and tp.get("has_head") and set(tp.get("heads", {})) == set(ns.TAP_TYPES), "Tap save -> kind tap, includes Tap T + H recipe")
    # apply with Tap H: LN-square's H should be written from the Tap half
    info = ns.apply_shape_choice(skin, "Probe Tap", "Probe LN Square", fallback_palette_id="pastel")
    sd = ns.load_state(skin); ath, alh = ns._applied_halves(sd)
    check(ath["kind"] == "tap" and alh["kind"] == "ln" and not alh["shape"].get("has_head"), "apply shape produces Tap + LN halves; LN square half has no own H")
    check(fld(s4(skin), "NoteImage0H") and (sd["applied"]["tap"] + "/mania-note1H") in fld(s4(skin), "NoteImage0H"), "ini H path points to the Tap half H when LN square has no own H (%s)" % fld(s4(skin), "NoteImage0H"))
    info = ns.apply_shape_choice(skin, "Probe Tap", "Probe LN Circle H", fallback_palette_id="pastel")
    sd = ns.load_state(skin); ath, alh = ns._applied_halves(sd)
    check(alh["shape"].get("has_head") and (sd["applied"]["ln"] + "/mania-note1H") in fld(s4(skin), "NoteImage0H"), "applying explicit LN-H shape writes the LN half H path (%s)" % fld(s4(skin), "NoteImage0H"))

    print("== 2. 设计器保存按钮：保存配色 + 保存形状自带 Tap/LN 菜单 ==")
    # new four-section layout: material grid at top -> palette -> shape -> save
    top_row = next(w for w in d.note_host.winfo_children() if w.winfo_class() == "Frame")
    mat_lf = next(w for w in top_row.winfo_children() if w.winfo_class().lower() == "labelframe")
    sections = [mat_lf] + [w for w in d.note_host.winfo_children() if w.winfo_class().lower() == "labelframe"]
    check([w.cget("text") for w in sections] == ["素材 — 九格（点格选择要改的内容）", "① 配色", "② 形状 — 几何与 LN 底型", "保存"], "designer sections are in source → ① palette → ② shape → save order")
    save_buttons = [b for b in walk(sections[3]) if b.winfo_class() in ("Button", "Menubutton")]
    check([b.cget("text") for b in save_buttons] == ["保存配色", "保存形状 ▾"], "save box has Save palette + a Save shape dropdown button, no separate target combobox")
    shape_mb = save_buttons[1]
    smenu = shape_mb.nametowidget(shape_mb.cget("menu"))
    check([smenu.entrycget(i, "label") for i in range(2)] == ["仅保存Tap形状", "仅保存LN形状"], "Save shape menu directly contains Tap shape / LN shape options")
    check(all(b.winfo_class() != "TCombobox" for b in walk(sections[3])), "the old 存入 Tap/LN combobox is gone from the save box")
    check(hasattr(d, "outline_btn") and d.outline_btn.winfo_exists() and str(d.outline_btn).startswith(str(sections[1])), "outline controls now live inside the ① palette section")
    check(str(d.tw._n_color_wrap).startswith(str(sections[1])) and str(d.tw._n_opacity_sc).startswith(str(sections[1])), "color mode inputs and opacity also live inside ① palette")
    check(str(d.tw._n_w_frame).startswith(str(sections[2])), "shape widths/height/radius live inside ② shape")
    app.update()
    note_box=d.tw._n_color_wrap; out_y=d.outline_btn.winfo_rooty(); op_box=d.tw._n_opacity_sc.master
    check(out_y > note_box.winfo_rooty() + note_box.winfo_height() - 5, "palette left column: Note body box is above the Outline box")
    check(op_box.winfo_rootx() > note_box.winfo_rootx() + note_box.winfo_width() - 5 and op_box.winfo_height() >= note_box.winfo_height() * 1.5, "palette right column: Opacity box sits right of both left boxes and spans their height")
    check("Note H" in d.save_hint_var.get() and ("勾选" in d.save_hint_var.get() or "Tick the box" in d.save_hint_var.get()), "static save hint explains default H→Tap and optional H with LN via checkbox")
    cbs = [b for b in walk(sections[3]) if b.winfo_class() == "Checkbutton"]
    check(len(cbs) == 1 and cbs[0].cget("text") == "将 Note H 保存到 LN 形状中" and d.save_h_ln.get() is False, "save box has the small unchecked '将 Note H 保存到 LN 轮廓中' checkbox")
    before = {sid: s.get("kind") for sid, s in ns.load_state(skin)["custom_shapes"].items()}
    old_ask = ndui.simpledialog.askstring
    try:
        ndui.simpledialog.askstring = lambda *a, **k: "Split Tap"
        msgs.clear(); d.import_shape("tap"); app.update(); time.sleep(.15); app.update()
        d.ln_base.set("LN- square")
        ndui.simpledialog.askstring = lambda *a, **k: "Split LN Square"; msgs.clear(); d.import_shape("ln"); app.update(); time.sleep(.15); app.update()
        d.ln_base.set("LN- circle"); d.save_h_ln.set(True)
        ndui.simpledialog.askstring = lambda *a, **k: "Split LN Circle"; msgs.clear(); d.import_shape("ln"); app.update(); time.sleep(.15); app.update()
    finally:
        ndui.simpledialog.askstring = old_ask
    sd = ns.load_state(skin); cs = sd["custom_shapes"]
    byname = {s["name"]: s for s in cs.values()}
    check(byname.get("Split Tap", {}).get("kind") == "tap", "Save Tap created a kind=tap record only")
    check(byname.get("Split LN Square", {}).get("kind") == "ln" and not byname["Split LN Square"].get("has_head"), "Save LN(square) created kind=ln record without H")
    check(byname.get("Split LN Circle", {}).get("kind") == "ln" and byname["Split LN Circle"].get("has_head"), "LN circle saved with checkbox ticked -> created kind=ln record WITH its own H")
    # circle with checkbox ticked includes H; unchecked circle (above) was saved before ticking and had no H
    check(not byname["Split LN Square"].get("has_head"), "LN square saved with checkbox unticked -> still no own H")
    check(all(s.get("kind") != "both" for s in cs.values()), "no new kind=both combined shape was created by the split save buttons")
    tapnames = [s["name"] for s in ns.all_tap_shapes(sd)]; lnnames = [s["name"] for s in ns.all_ln_shapes(sd)]
    check("Split Tap" in tapnames and "Split Tap" not in lnnames, "Split Tap appears only in the Tap shape list")
    check("Split LN Square" in lnnames and "Split LN Square" not in tapnames and "Split LN Circle" in lnnames and "Split LN Circle" not in tapnames, "both LN saves appear only in the LN shape list")
    check(t.tap_choice == ("shape", "Split Tap") and t.ln_choice == ("shape", "Split LN Circle"), "left lists select the just-saved side only (Tap choice %r, LN choice %r)" % (t.tap_choice, t.ln_choice))
    check(not [m for m in msgs if m[0] == "showerror"], 'no error dialogs during split saves: %r' % msgs)
    # Save palette only button handler still works by direct call with mocked name (skip actual visual click)
    ndui.simpledialog.askstring = lambda *a, **k: "Only Palette Test"
    try:
        d.import_palette(); app.update(); time.sleep(.1); app.update()
    finally:
        ndui.simpledialog.askstring = old_ask
    check(any(p["name"] == "Only Palette Test" for p in ns.all_palettes(ns.load_state(skin))), "Save palette only still creates a palette (and no extra shape)")
    check(len(ns.load_state(skin)["custom_shapes"]) == len(cs), "palette-only save created no extra shape")

    print("== 3. Tweaks 5 个区域全部同款 LabelFrame、Apply 在各自框右下角 ==")
    app.notebook.select(app.tab_tweaks); app.update(); time.sleep(.2); app.update()
    lfs = [w for w in walk(tw._content) if w.winfo_class().lower() == "labelframe"]
    titles = [w.cget("text") for w in lfs]
    check(titles == ["百分比", "选择模组", "判定线样式", "舞台灯光", "Combo 数字（一组）", "Mania hit 贴图（逐个）"], "all six blocks are tk.LabelFrame in order: %r" % titles)
    for lf in lfs:
        bs = [b for b in walk(lf) if b.winfo_class() == "Button" and b.cget("text") in ("应用", "恢复默认")]
        apps = [b for b in bs if b.cget("text") == "应用"]
        check(len(apps) == 1 and apps[0].pack_info().get("side") == "right" and apps[0].cget("bg") == "#2e7d32", "%s has one green Apply packed to the right" % lf.cget("text"))
        if lf.cget("text") in ("Combo 数字（一组）", "Mania hit 贴图（逐个）"):
            check(any(b.cget("text") == "恢复默认" for b in bs), "%s keeps Restore defaults inside frame" % lf.cget("text"))
        else:
            check(not any(b.cget("text") == "恢复默认" for b in bs), "%s has no Restore defaults" % lf.cget("text"))
    check(len([w for w in tw._top_host.pack_slaves() if w.winfo_class().lower() == "labelframe"]) == 2, "top host children themselves are LabelFrames (not groove frames)")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("SPLIT SHAPE + UNIFORM TWEAKS TEST OK")
sys.exit(1 if fails else 0)
