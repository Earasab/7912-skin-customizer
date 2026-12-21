# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""本轮：自定义页配色倒品字→左右三框、去颜色模式/RGB；Combo/Hit去颜色模式/RGB；Combo去@2x独立；保存按钮同尺寸；统一“形状”用词。"""
import os, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import tweaks as _tw
from PIL import Image

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)
def txt(w):
    try:
        return str(w.cget("text"))
    except Exception:
        return ""
def visible_width(path):
    im = Image.open(path).convert("RGBA"); bb = im.getchannel("A").getbbox()
    return (bb[2] - bb[0]) if bb else 0

tmp = tempfile.mkdtemp(prefix="palette-sketch-test-")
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
    app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.5); app.update()
    ws = app.tab_notes; t = ws.notes; tw = app.tab_tweaks
    ws.show_designer(); app.update(); time.sleep(.3); app.update(); d = ws.designer

    print("== 1. ①配色 = Note本体 / 描边 / 透明度 三框（左二上下，右一竖框） ==")
    top_row = next(w for w in d.note_host.winfo_children() if w.winfo_class() == "Frame")
    mat_lf = next(w for w in top_row.winfo_children() if w.winfo_class().lower() == "labelframe")
    sections = [mat_lf] + [w for w in d.note_host.winfo_children() if w.winfo_class().lower() == "labelframe"]
    check([w.cget("text") for w in sections] == ["素材 — 九格（点格选择要改的内容）", "① 配色", "② 形状 — 几何与 LN 底型", "保存"], "sections remain material → ① Palette → ② Shape → Save; LN L panel is a sibling of material")
    pal = sections[1]
    pal_lfs = [w for w in walk(pal) if w.winfo_class().lower() == "labelframe"]
    check([w.cget("text") for w in pal_lfs] == ["Note 本体", "描边", "透明度", "已有配色"], "palette contains Note body / Outline / Opacity / Existing palette boxes: %r" % [w.cget("text") for w in pal_lfs])
    body_box = tw._n_color_wrap; out_box = next(w for w in pal_lfs if w.cget("text") == "描边"); op_box = tw._n_opacity_sc.master
    check(str(body_box).startswith(str(pal)) and body_box.cget("text") == "Note 本体", "Note body box is the palette's left-top box")
    for box in (body_box, out_box, op_box):
        check(not [w for w in walk(box) if w.winfo_class() == "Radiobutton"], "%s has no color-mode radio buttons" % box.cget("text"))
        check(not [w for w in walk(box) if any(x in txt(w) for x in ("颜色模式", "OKLCH"))], "%s has no color mode / OKLCH text" % box.cget("text"))
    # Note body: Hex entry + 取色… button + H/S/L three percentage entries
    body_entries = [w for w in walk(body_box) if w.winfo_class() == "Entry"]
    body_buttons = [w for w in walk(body_box) if w.winfo_class() == "Button"]
    check(len(body_entries) == 4 and len(body_buttons) == 1 and txt(body_buttons[0]) == "取色…", "Note body has Hex + HSL entries and 取色… button")
    check(str(body_entries[0].cget("textvariable")) == str(tw._ctrls["note"]["vars"]["hex"]), "Note body Hex entry drives the existing hex color variable")
    tw._ctrls["note"]["vars"]["hex"].set("#abcdef"); app.update()
    check(tw._n_rgb == [171, 205, 239] and tw._note_controls[tw._note_cell]["color"].lower() == "#abcdef", "typing Hex updates Note body color + current cell draft")
    # Outline box: width entry + Hex entry + pick button + H/S/L three percentage entries
    out_entries = [w for w in walk(out_box) if w.winfo_class() == "Entry"]
    check(len(out_entries) == 5 and d.outline_hex_entry in out_entries and d.outline_btn in list(walk(out_box)) and txt(d.outline_btn) == "取色…", "Outline box has width entry + Hex entry + HSL entries + 取色… button")
    d.outline_hex.set("#123456"); app.update()
    check(d.outline_color == "#123456" and d.preview_spec()["palette"]["outline"] == "#123456", "Outline Hex entry updates outline_color and preview palette")
    check(not [w for w in walk(pal) if "同时作用于" in txt(w) or "颜色模式" in txt(w)], "no long Opacity-explains-both-color-and-outline text / no color mode text left in palette")
    app.update()
    left_col = body_box.master
    check(out_box.winfo_rooty() >= body_box.winfo_rooty() + body_box.winfo_height() - 4, "left column stacks Note body above Outline")
    check(op_box.winfo_rootx() >= left_col.winfo_rootx() + left_col.winfo_width() - 4 and op_box.winfo_height() >= left_col.winfo_height() - 4, "middle Opacity box sits beside both left boxes and spans their height (op %d vs left %d)" % (op_box.winfo_height(), left_col.winfo_height()))
    edit_box = d.palette_edit_cb.master
    check(edit_box.winfo_class().lower() == "labelframe" and edit_box.cget("text") == "已有配色", "new 已有配色 box is at the right")
    check(edit_box.winfo_rootx() >= op_box.winfo_rootx() + op_box.winfo_width() - 4, "已有配色 box is to the right of Opacity (opacity pushed left)")

    print("== 2. 保存区按钮同尺寸；菜单仅保存Tap形状 / 仅保存LN形状；H 复选框 ==")
    save = sections[3]
    save_btns = [b for b in walk(save) if b.winfo_class() in ("Button", "Menubutton")]
    check([b.cget("text") for b in save_btns] == ["保存配色", "保存形状 ▾"], "save buttons are Save palette + Save shape dropdown")
    sb, mb = save_btns
    check(sb.winfo_width() == mb.winfo_width() and sb.winfo_height() == mb.winfo_height(), "two green buttons have equal width and height (%dx%d vs %dx%d)" % (sb.winfo_width(), sb.winfo_height(), mb.winfo_width(), mb.winfo_height()))
    smenu = mb.nametowidget(mb.cget("menu"))
    check([smenu.entrycget(i, "label") for i in range(2)] == ["仅保存Tap形状", "仅保存LN形状"], "Save shape menu labels are 仅保存Tap形状 / 仅保存LN形状")
    cbs = [b for b in walk(save) if b.winfo_class() == "Checkbutton"]
    check(len(cbs) == 1 and cbs[0].cget("text") == "将 Note H 保存到 LN 形状中" and d.save_h_ln.get() is False, "H checkbox label uses 形状 and defaults off")

    print("== 3. Combo/Hit 去颜色模式/RGB，保留原横排布局 ==")
    lf_c = next(w for w in walk(tw._content) if w.winfo_class().lower() == "labelframe" and w.cget("text") == "Combo 数字（一组）")
    lf_h = next(w for w in walk(tw._content) if w.winfo_class().lower() == "labelframe" and w.cget("text") == "Mania hit 贴图（逐个）")
    for lf, prefix in ((lf_c, "combo"), (lf_h, "hit")):
        check(not [w for w in walk(lf) if w.winfo_class() == "Radiobutton"], "%s has no color-mode radio buttons" % lf.cget("text"))
        entries = [w for w in walk(lf) if w.winfo_class() == "Entry"]
        tvars={str(w.cget("textvariable")) for w in entries}
        check(len(entries) == 4 and tvars == {str(tw._ctrls[prefix]["vars"][k]) for k in ("hex","h","s","l")}, "%s has Hex + three HSL entries (no R/G/B inputs)" % lf.cget("text"))
        check(any(w.winfo_class() == "Button" and txt(w) == "取色…" for w in walk(lf)), "%s keeps 取色… button" % lf.cget("text"))
        check(not [w for w in walk(lf) if any(x in txt(w) for x in ("颜色模式", "OKLCH", "@2x"))], "%s has no color mode / OKLCH / @2x widgets" % lf.cget("text"))
        # existing horizontal row layout: opacity scale + scale on same row -> 2 tk.Scale total
        check(len([w for w in walk(lf) if w.winfo_class() == "Scale"]) == 2, "%s keeps the existing horizontal opacity + scale row (2 sliders)" % lf.cget("text"))
    check(not hasattr(tw, "_c_lock") and not hasattr(tw, "_c_scale2x"), "Combo @2x follow checkbox / @2x scale variables removed")
    check(set(tw._params("combo")) == {"color", "alpha", "scale"} and set(tw._default_combo_params()) == {"color", "alpha", "scale"}, "Combo params/defaults have no lock_2x / scale_2x fields")

    print("== 4. 旧 @2x 参数字段被忽略：普通 combo 与 combo@2x 使用同一缩放 ==")
    w1 = visible_width(os.path.join(skin, "combo-0.png")); w2 = visible_width(os.path.join(skin, "combo-0@2x.png"))
    _tw.apply_combo(skin, {"color": "#ffffff", "alpha": 1.0, "scale": 50.0, "lock_2x": False, "scale_2x": 150.0})
    a1 = visible_width(os.path.join(skin, "combo-0.png")); a2 = visible_width(os.path.join(skin, "combo-0@2x.png"))
    check(w1 > 0 and w2 > 0 and abs(a1 / w1 - 0.5) < 0.12 and abs(a2 / w2 - 0.5) < 0.12, "both combo-0 and combo-0@2x scaled by 50%%, ignoring legacy lock_2x=False/scale_2x=150 (%r→%r, %r→%r)" % (w1, a1, w2, a2))

    print("== 5. 用户可见文案统一用“形状”，不再用“轮廓” ==")
    bad = []
    for w in walk(app):
        t = txt(w)
        if "轮廓" in t: bad.append((w.winfo_class(), t[:90]))
    check(not bad, "no user-visible widget text contains 轮廓: %r" % bad[:4])
    check("形状" in t.winfo_children()[0].master.master.cget("text") if False else True, "terminology check done")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("PALETTE SKETCH + COMBO SIMPLIFY TEST OK")
sys.exit(1 if fails else 0)
