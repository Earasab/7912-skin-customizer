# -*- coding: utf-8 -*-
"""Percy + every palette slider: click focuses, arrows nudge; outline 0–50; HSL 0–100; H spectrum."""
import os, sys, shutil, tempfile, time
from pathlib import Path as _Path
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0, D)
import tkinter as tk
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data.scale_controls import HueSpectrumScale

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def settle(app, seconds=.2):
    end = time.time() + seconds
    while time.time() < end:
        app.update(); time.sleep(.02)
def key(widget, app, name):
    widget.focus_force(); app.update_idletasks(); widget.event_generate(name); app.update()

tmp = tempfile.mkdtemp(prefix="palette-sliders-test-"); app = None
try:
    set_lang("zh"); skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    state = sc.State(os.path.join(tmp, "state.json")); state.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, state, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+0+0"); settle(app, .8); app.notebook.select(app.tab_notes); settle(app, .5)
    ws = app.tab_notes; tw = app.tab_tweaks; d = ws.designer
    ws.show_designer(); settle(app, .4)

    print("== 1. LN L 显示长度：点一下滑块后左右/上下键每次 1 px，边界夹紧且只改预览 ==")
    ps = d._percy_scale
    check(str(ps.cget("takefocus")) in ("1", "True", "true"), "Percy length slider is keyboard-focusable")
    before_state = open(os.path.join(skin, "tweaks.json"), "rb").read()
    ps.event_generate("<Button-1>", x=56, y=8); app.update()
    check(ps.focus_get() is ps, "clicking Percy slider gives it keyboard focus (focus=%r)" % (ps.focus_get(),))
    v0 = int(round(float(d.percy_px_var.get())))
    key(ps, app, "<Right>"); vr = int(round(float(d.percy_px_var.get()))); check(vr == min(ns.PERCY_MAX_THROW, v0 + 1) and d._percy_val_lbl.cget("text") == "%d px" % min(ns.PERCY_MAX_THROW, v0 + 1), "Right increases Percy length and updates its px label (v0=%d vr=%d label=%r)" % (v0, vr, d._percy_val_lbl.cget("text")))
    v1 = int(round(float(d.percy_px_var.get())))
    key(ps, app, "<Left>"); vl = int(round(float(d.percy_px_var.get()))); check(vl == v1 - 1, "Left decreases Percy length by one (v1=%d vl=%d)" % (v1, vl))
    key(ps, app, "<Up>"); vu = int(round(float(d.percy_px_var.get()))); check(vu == vl + 1, "Up also increases by one (vl=%d vu=%d)" % (vl, vu))
    key(ps, app, "<Down>"); vd = int(round(float(d.percy_px_var.get()))); check(vd == vu - 1, "Down also decreases by one (vu=%d vd=%d)" % (vu, vd))
    d.percy_px_var.set(ns.PERCY_MAX_THROW); key(ps, app, "<Right>"); check(d.percy_px_var.get() == ns.PERCY_MAX_THROW, "Percy upper bound clamps at %d px" % ns.PERCY_MAX_THROW)
    d.percy_px_var.set(ns.PERCY_MIN_THROW); key(ps, app, "<Left>"); check(d.percy_px_var.get() == ns.PERCY_MIN_THROW, "Percy lower bound clamps at %d px" % ns.PERCY_MIN_THROW)
    check(open(os.path.join(skin, "tweaks.json"), "rb").read() == before_state and ns.get_percy_throw_px(skin) == ns.PERCY_DEFAULT_THROW, "keyboard movement is preview-only until Apply")
    d.sync_percy_controls()

    print("== 2. 描边宽度：数值框配 0–45% 短滑条，支持四方向键及夹紧 ==")
    ws.show_designer(); settle(app, .35)
    ow = d.outline_width_scale
    check(ow.winfo_class() == "Scale" and float(ow.cget("from")) == 0.0 and float(ow.cget("to")) == 45.0 and str(ow.cget("orient")) == "horizontal", "outline Width %% has a short horizontal 0–45%% Scale: len=%s" % ow.cget("length"))
    check(int(float(ow.cget("length"))) <= 110, "outline slider is compact (length %s px)" % ow.cget("length"))
    ow.event_generate("<Button-1>", x=50, y=8); app.update()
    check(ow.focus_get() is ow, "clicking outline width slider gives it keyboard focus")
    a = int(round(float(d.outline_pct.get()))); key(ow, app, "<Right>"); b = int(round(float(d.outline_pct.get())))
    check(b == min(45, a + 1), "Right nudges outline width by 1%% (%d → %d)" % (a, b))
    key(ow, app, "<Left>"); check(int(round(float(d.outline_pct.get()))) == b - 1, "Left nudges outline width back by 1%%")
    d.outline_pct.set("44"); key(ow, app, "<Right>"); check(float(d.outline_pct.get()) == 45.0, "outline slider reaches 45%")
    key(ow, app, "<Right>"); check(float(d.outline_pct.get()) == 45.0, "outline slider stops at 45%")
    d.outline_pct.set("0"); key(ow, app, "<Left>"); check(float(d.outline_pct.get()) == 0.0, "outline slider stops at 0%")
    check(ns.norm_outline_pct(45) == 45.0 and ns.norm_outline_pct(50) == 45.0 and ns.norm_outline_pct(-3) == 0.0, "backend normalizes outline width to 0–45% (including 45% saves unchanged)")
    check(ns.OUTLINE_PCT_MAX == 45.0, "renderer/shape outline cap shares the 45% limit")

    print("== 3. H/S/L：输入框后各有 0–100% 短滑条；H 自带光谱并支持拖动/键盘 ==")
    ctl = tw._ctrls["note"]; vars_ = ctl["vars"]; scales = ctl["scales"]
    check(set(scales) == {"h", "s", "l"} and isinstance(scales["h"], HueSpectrumScale) and scales["s"].winfo_class() == "Scale" and scales["l"].winfo_class() == "Scale", "Note body gets H spectrum + S/L Scale sliders")
    osl = d.outline_hsl_scales
    check(set(osl) == {"h", "s", "l"} and isinstance(osl["h"], HueSpectrumScale) and osl["s"].winfo_class() == "Scale" and osl["l"].winfo_class() == "Scale", "Outline HSL also gets its own H spectrum + S/L Scale sliders")
    check(all(osl[k].winfo_ismapped() and osl[k].winfo_rootx() >= d.outline_hsl_entries[k].winfo_rootx() for k in ("h", "s", "l")), "all three outline sliders are visible after their numeric entries")
    for prefix in ("combo", "hit"):
        cs = tw._ctrls[prefix]["scales"]
        check(set(cs) == {"h", "s", "l"} and isinstance(cs["h"], HueSpectrumScale) and cs["s"].winfo_class() == "Scale" and cs["l"].winfo_class() == "Scale", "%s colour row also has H spectrum + S/L short sliders" % prefix)
    check(isinstance(scales["h"], tk.Canvas) and scales["h"].type(scales["h"]._image_item) == "image" and int(scales["h"].cget("width")) == 60, "H slider is a compact canvas with the painted spectrum image")
    check(float(scales["s"].cget("from")) == 0.0 and float(scales["s"].cget("to")) == 100.0 and int(float(scales["s"].cget("length"))) <= 60, "S slider is a short 0–100% Scale")
    check(float(scales["l"].cget("from")) == 0.0 and float(scales["l"].cget("to")) == 100.0 and int(float(scales["l"].cget("length"))) <= 60, "L slider is a short 0–100% Scale")
    hue = scales["h"]
    vars_["hex"].set("#ff0000"); app.update()
    # A mid-track click on the spectrum paints a green/cyan-ish hue, not greyscale.
    hue.event_generate("<Button-1>", x=31, y=8); app.update()
    hv = float(vars_["h"].get()); r, g, b = tw._n_rgb
    check(46 <= hv <= 56 and g > r + 100 and b > r + 80, "clicking mid-spectrum chooses its hue (H%%=%.1f RGB=%r)" % (hv, (r, g, b)))
    check(hue.focus_get() is hue, "click focuses H spectrum slider for keyboard control")
    h0 = int(round(float(vars_["h"].get()))); key(hue, app, "<Right>"); h1 = int(round(float(vars_["h"].get())))
    check(h1 == min(100, h0 + 1) and vars_["hex"].get().startswith("#"), "Right nudges H by 1%% and updates Hex (%d → %d, %s)" % (h0, h1, vars_["hex"].get()))
    key(hue, app, "<Left>"); check(int(round(float(vars_["h"].get()))) == h1 - 1, "Left nudges H back by 1%%")
    vars_["h"].set("99"); key(hue, app, "<Right>"); check(float(vars_["h"].get()) == 100.0, "H spectrum clamps at 100%")
    vars_["h"].set("0"); key(hue, app, "<Left>"); check(float(vars_["h"].get()) == 0.0, "H spectrum clamps at 0%")

    # S and L: start from neutral grey so both directions have room.
    vars_["hex"].set("#808080"); app.update()
    ss = scales["s"]; ss.event_generate("<Button-1>", x=25, y=8); app.update()
    check(ss.focus_get() is ss, "clicking S slider gives it keyboard focus")
    s0 = int(round(float(vars_["s"].get()))); rgb0 = tuple(tw._n_rgb); key(ss, app, "<Right>")
    check(int(round(float(vars_["s"].get()))) == min(100, s0 + 1) and tuple(tw._n_rgb) != rgb0, "Right nudges Saturation by 1%% and changes RGB")
    s1 = int(round(float(vars_["s"].get()))); key(ss, app, "<Left>"); check(int(round(float(vars_["s"].get()))) == s1 - 1, "Left nudges Saturation back by 1%%")
    vars_["s"].set("99"); key(ss, app, "<Right>"); check(float(vars_["s"].get()) == 100.0, "Saturation slider reaches and stops at 100%")
    vars_["s"].set("0"); key(ss, app, "<Left>"); check(float(vars_["s"].get()) == 0.0, "Saturation slider stops at 0%")

    vars_["hex"].set("#808080"); app.update(); ls = scales["l"]; ls.event_generate("<Button-1>", x=25, y=8); app.update()
    check(ls.focus_get() is ls, "clicking L slider gives it keyboard focus")
    l0 = int(round(float(vars_["l"].get()))); rgb0 = tuple(tw._n_rgb); key(ls, app, "<Right>")
    check(int(round(float(vars_["l"].get()))) == min(100, l0 + 1) and tuple(tw._n_rgb) != rgb0, "Right nudges Lightness by 1%% and changes RGB")
    l1 = int(round(float(vars_["l"].get()))); key(ls, app, "<Left>"); check(int(round(float(vars_["l"].get()))) == l1 - 1, "Left nudges Lightness back by 1%%")
    vars_["l"].set("99"); key(ls, app, "<Right>"); check(float(vars_["l"].get()) == 100.0, "Lightness slider reaches and stops at 100%")
    vars_["l"].set("0"); key(ls, app, "<Left>"); check(float(vars_["l"].get()) == 0.0, "Lightness slider stops at 0%")
    vars_["hex"].set("#c86432"); app.update()
    thumb = hue.coords(hue._thumb); x = (float(thumb[0]) + float(thumb[2])) / 2.0
    check(3.0 <= x <= 5.5, "H spectrum thumb follows Hex edits (center x=%.1f h=%s for orange)" % (x, vars_["h"].get()))
    check(tw._note_controls[tw._note_cell]["color"].lower() == vars_["hex"].get().lower(), "palette draft follows slider edits (%s)" % tw._note_controls[tw._note_cell]["color"])
    check(open(os.path.join(skin, "tweaks.json"), "rb").read() == before_state, "moving palette sliders only updates the preview/draft; nothing is written until Save palette")

    print("== 3b. 描边 HSL：光谱/饱和度/亮度滑条同样驱动描边色并支持键盘 ==")
    oh = d.outline_hsl; ohs = d.outline_hsl_scales
    d.outline_hex.set("#ff0000"); app.update()
    ohs["h"].event_generate("<Button-1>", x=31, y=8); app.update()
    hval = float(oh["h"].get()); rgb = tuple(int(d.outline_color[i:i + 2], 16) for i in (1, 3, 5))
    check(46 <= hval <= 56 and rgb[1] > rgb[0] + 100 and rgb[2] > rgb[0] + 80 and d.outline_hex.get().lower() == d.outline_color.lower(), "outline H spectrum click changes outline colour to cyan-green (%s, H=%s)" % (d.outline_color, oh["h"].get()))
    check(ohs["h"].focus_get() is ohs["h"], "outline H spectrum receives keyboard focus on click")
    a = int(round(float(oh["h"].get()))); key(ohs["h"], app, "<Right>"); check(int(round(float(oh["h"].get()))) == min(100, a + 1) and d.outline_hex.get().lower() == d.outline_color.lower(), "Right nudges outline hue by 1% and updates outline colour")
    a = int(round(float(oh["h"].get()))); key(ohs["h"], app, "<Left>"); check(int(round(float(oh["h"].get()))) == a - 1, "Left nudges outline hue back by 1%")
    oh["h"].set("0"); key(ohs["h"], app, "<Left>"); check(float(oh["h"].get()) == 0.0, "outline H stops at 0%")
    d.outline_hex.set("#808080"); app.update()
    os_ = ohs["s"]; os_.event_generate("<Button-1>", x=25, y=8); app.update()
    check(os_.focus_get() is os_, "outline S slider receives keyboard focus on click")
    s0 = int(round(float(oh["s"].get()))); rgb0 = tuple(int(d.outline_color[i:i + 2], 16) for i in (1, 3, 5)); key(os_, app, "<Right>")
    rgb1 = tuple(int(d.outline_color[i:i + 2], 16) for i in (1, 3, 5))
    check(int(round(float(oh["s"].get()))) == min(100, s0 + 1) and rgb1 != rgb0, "Right nudges outline saturation and changes outline colour (%s → %s)" % (rgb0, rgb1))
    a = int(round(float(oh["s"].get()))); key(os_, app, "<Left>"); check(int(round(float(oh["s"].get()))) == a - 1, "Left nudges outline saturation back by 1%")
    oh["s"].set("99"); key(os_, app, "<Right>"); check(float(oh["s"].get()) == 100.0, "outline S reaches 100%")
    oh["s"].set("0"); key(os_, app, "<Left>"); check(float(oh["s"].get()) == 0.0, "outline S stops at 0%")
    d.outline_hex.set("#808080"); app.update(); ol = ohs["l"]; ol.event_generate("<Button-1>", x=25, y=8); app.update()
    check(ol.focus_get() is ol, "outline L slider receives keyboard focus on click")
    l0 = int(round(float(oh["l"].get()))); rgb0 = tuple(int(d.outline_color[i:i + 2], 16) for i in (1, 3, 5)); key(ol, app, "<Right>")
    rgb1 = tuple(int(d.outline_color[i:i + 2], 16) for i in (1, 3, 5))
    check(int(round(float(oh["l"].get()))) == min(100, l0 + 1) and rgb1 != rgb0, "Right nudges outline lightness and changes outline colour (%s → %s)" % (rgb0, rgb1))
    a = int(round(float(oh["l"].get()))); key(ol, app, "<Left>"); check(int(round(float(oh["l"].get()))) == a - 1, "Left nudges outline lightness back by 1%")
    oh["l"].set("99"); key(ol, app, "<Right>"); check(float(oh["l"].get()) == 100.0, "outline L reaches 100%")
    oh["l"].set("1"); key(ol, app, "<Left>"); check(float(oh["l"].get()) == 0.0, "outline L stops at 0%")
    d.outline_hex.set("#abcdef"); app.update(); thumb = ohs["h"].coords(ohs["h"]._thumb); center = (float(thumb[0]) + float(thumb[2])) / 2.0
    check(center > 10.0 and d.outline_hsl_entries["h"].winfo_ismapped() and d.outline_hsl_entries["l"].winfo_ismapped(), "outline H indicator and numeric fields follow Hex edits (center x=%.1f)" % center)
    check(open(os.path.join(skin, "tweaks.json"), "rb").read() == before_state, "outline HSL slider moves still only edit the draft before Save palette")

    print("== 3c. Combo 与 Hit 的 HSL 滑条同样可见、联动颜色并支持键盘 ==")
    app.notebook.select(tw); settle(app, .35)
    for prefix, attr in (("combo", "_c_rgb"), ("hit", "_h_rgb")):
        ctl2 = tw._ctrls[prefix]; v2 = ctl2["vars"]; hs2 = ctl2["scales"]
        check(all(hs2[k].winfo_ismapped() for k in ("h", "s", "l")), "%s H/S/L sliders are visible beside their entries" % prefix)
        v2["hex"].set("#ff0000"); app.update()
        hs2["h"].event_generate("<Button-1>", x=31, y=8); app.update(); rgb = tuple(getattr(tw, attr))
        check(46 <= float(v2["h"].get()) <= 56 and rgb[1] > rgb[0] + 80 and rgb[2] > rgb[0] + 60, "%s H spectrum click changes its RGB to a green-cyan hue (%r)" % (prefix, rgb))
        check(hs2["h"].focus_get() is hs2["h"], "%s H spectrum takes keyboard focus on click" % prefix)
        a = int(round(float(v2["h"].get()))); key(hs2["h"], app, "<Right>"); check(int(round(float(v2["h"].get()))) == min(100, a + 1), "%s Right nudges hue by 1%%" % prefix)
        v2["hex"].set("#808080"); app.update()
        for k2 in ("s", "l"):
            sl2 = hs2[k2]; sl2.event_generate("<Button-1>", x=25, y=8); app.update()
            check(sl2.focus_get() is sl2, "%s %s slider gets keyboard focus" % (prefix, k2.upper()))
            a = int(round(float(v2[k2].get()))); rgb0 = tuple(getattr(tw, attr)); key(sl2, app, "<Right>"); rgb1 = tuple(getattr(tw, attr))
            check(int(round(float(v2[k2].get()))) == min(100, a + 1) and rgb1 != rgb0, "%s Right nudges %s and updates RGB (%r → %r)" % (prefix, k2.upper(), rgb0, rgb1))
            a = int(round(float(v2[k2].get()))); key(sl2, app, "<Left>"); check(int(round(float(v2[k2].get()))) == a - 1, "%s Left nudges %s back" % (prefix, k2.upper()))
        check(open(os.path.join(skin, "tweaks.json"), "rb").read() == before_state, "%s sliders remain draft-only before Apply" % prefix)

    print("== 4. 原有百分比滑条同样保留键盘微调 ==")
    app.notebook.select(app.tab_notes); settle(app, .25)
    old = tw._n_opacity_sc; old.focus_force(); app.update(); old.set(50); app.update(); base = int(round(float(tw._n_opacity.get())))
    key(old, app, "<Right>"); nxt = int(round(float(tw._n_opacity.get()))); check(nxt == base + 1, "existing shared percent-scale helper still nudges with Right (base=%r next=%r focus=%r)" % (base, nxt, old.focus_get()))
    key(old, app, "<Left>"); check(int(round(float(tw._n_opacity.get()))) == base, "existing helper nudges back with Left")
finally:
    try:
        if app is not None: app.destroy()
    except Exception: pass
    shutil.rmtree(tmp, ignore_errors=True)

print("\nFAILS:", len(fails))
for f in fails: print(" -", f)
if fails: sys.exit(1)
print("PERCY + PALETTE SLIDERS KEYBOARD TEST OK")
