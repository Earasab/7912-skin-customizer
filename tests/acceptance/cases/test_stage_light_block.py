# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""舞台灯光区块：判定线样式下方；自动识别当前已应用 Tap 配色（不用 H）；全列共享真实贴图透明度；改受管 StageLight PNG；环形模式全透明并恢复。"""
import os, re, hashlib, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import tweaks as tweaks_mod
from data import stage_light as sl
from data import column_colors as cc
from data.ini_model import SkinIni
from PIL import Image

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)
def rgba(s):
    return tuple(int(float(x)) for x in str(s).split(','))
def baked_max(root=None):
    with Image.open(os.path.join(root or skin, sl.STAGE_LIGHT_IMAGE + ".png")) as im:
        return im.convert("RGBA").getchannel("A").getextrema()[1]
tmp = tempfile.mkdtemp(prefix="stage-light-block-test-")
msgs = []
for name in ("showinfo", "showwarning", "showerror"):
    setattr(sc.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)) or "ok")
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    # 用一套明确且 Tap != LN H 的内置配色（Vivid）作为当前已应用颜色
    ns.apply_palette_choice(skin, "vivid")
    sc.apply_judge_style(skin, "line")  # 真实皮肤当前是环形模式；测试从已知的横线状态开始
    st = ns.load_state(skin); th, lh = ns._applied_halves(st)
    assert th and lh
    tap = {k: tuple(ns.parse_rgba(th["palette"]["colors"][k])[:3]) for k in ("1","2","S")}
    hcol = {k: tuple(ns.parse_rgba(th["palette"]["colors"][k+"H"])[:3]) for k in ("1","2","S")}
    print('Tap colours', tap, 'LN H colours', hcol)
    assert tap["2"] != hcol["2"] and tap["S"] != hcol["S"]
    old_ini = open(os.path.join(skin, "skin.ini"), encoding="utf-8-sig").read()
    old_hit = [SkinIni.load(os.path.join(skin,"skin.ini")).mania_sections()[i].get("HitPosition") for i in range(18)]
    old_lp = [SkinIni.load(os.path.join(skin,"skin.ini")).mania_sections()[i].get("LightPosition") for i in range(18)]
    img_hashes = {f: hashlib.sha256(open(os.path.join(skin, f),'rb').read()).hexdigest() for f in ("mania-stage-light.png","mania-stage-light-full.png")}
    stobj = sc.State(os.path.join(tmp, "state.json")); stobj.save()
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, val in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, val)
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, stobj, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_tweaks); app.update(); time.sleep(.8); app.update()
    tw = app.tab_tweaks

    print("== 1. 区块位置/外观：在判定线样式下方、Combo 上方；只有一个共享透明度 + 应用 ==")
    order = tw._content.pack_slaves()
    check(len(order) == 5, "Tweaks content now stacks top host + judge + stage light + combo + hit (5 direct frames): %d" % len(order))
    direct_titles = []
    for fr in order[1:]:
        direct_titles.append([w.cget("text") for w in fr.winfo_children() if w.winfo_class().lower() == "labelframe"])
    check(direct_titles == [["判定线样式"], ["舞台灯光"], ["Combo 数字（一组）"], ["Mania hit 贴图（逐个）"]], "stage light LabelFrame is immediately after judgment-line style, before Combo: %r" % direct_titles)
    stage_lf = next(w for w in walk(tw._content) if w.winfo_class().lower() == "labelframe" and w.cget("text") == "舞台灯光")
    btns = [b.cget("text") for b in walk(stage_lf) if b.winfo_class() == "Button"]
    check(btns == ["应用"], "stage light block has only a green Apply (no Restore defaults): %r" % btns)
    check(not [w for w in walk(stage_lf) if w.winfo_class() in ("Radiobutton", "Entry", "Spinbox")], "no color picker/entry/radios duplicated inside stage light block")
    check(not [w for w in walk(stage_lf) if w.winfo_class() == "TCombobox"], "no per-column / per-note dropdowns in stage light block")
    scales = [w for w in walk(stage_lf) if w.winfo_class() == "Scale"]
    check(len(scales) == 1 and scales[0] is tw._sl_opacity_sc, "exactly one shared opacity slider in stage light block")
    check(float(tw._sl_opacity_sc.cget("from")) == 0.0 and float(tw._sl_opacity_sc.cget("to")) == 100.0, "shared opacity slider spans 0-100%")
    top_text = " ".join(str(w.cget("text")) for w in tw.winfo_children() if w.winfo_class() == "Label") if False else ""
    # top intro label is the second direct child label; search all labels in tab for 六个板块
    labels = [str(w.cget("text")) for w in walk(tw) if w.winfo_class() == "Label"]
    check(any("六个板块同在一页" in s and "舞台灯光" in s for s in labels), "top Tweaks intro lists six sections including stage light")
    check(any("仅横线判定线样式生效" in s and "环形样式会自动隐藏舞台灯光" in s for s in labels), "stage light block notes ring-style auto hide")

    print("== 2. 自动识别当前 Tap 配色（1/2/S），不使用 LN H ==")
    check(tw._sl_colors == tap, "stage light UI loaded Tap colours from the applied palette: %r" % (tw._sl_colors,))
    sw = {k: tw._sl_swatches[k].cget("text") for k in ("1","2","S")}
    check("note 1" in sw["1"] and "#ffffff" in sw["1"] and "note 2" in sw["2"] and "#40cfff" in sw["2"] and "note S" in sw["S"] and "#ffcf40" in sw["S"], "swatches show auto Tap colours 1/2/S: %r" % sw)
    check(abs(float(tw._sl_opacity.get()) - 50.0) < 0.01, "initial line-mode opacity defaults to 50% when no opacity was saved before")
    check(abs(tweaks_mod.load_tweaks(skin).get("stage_light", {}).get("opacity", -1) - 0.5) < 1e-6, "default 50% is saved as stage_light.opacity 0.5")
    check(baked_max() == 128 and all(rgba(s.get("ColourLight1"))[3] == 255 for s in SkinIni.load(os.path.join(skin, "skin.ini")).mania_sections()), "first default launch bakes real texture alpha 128 (50%) and leaves ColourLight fourth field at 255")
    check("横线" in tw._sl_mode_hint.cget("text") and "生效" in tw._sl_mode_hint.cget("text"), "line mode hint says stage light is active")
    # set opacity to 60 and Apply
    tw._sl_opacity.set(60.0); app.update(); tw.apply_stage_light(); app.update(); time.sleep(.2); app.update()
    ini = SkinIni.load(os.path.join(skin, "skin.ini")); secs = ini.mania_sections(); mode4 = cc.mode_for_ini(ini)
    expected = {}
    for sec in secs:
        k = int(sec.get("Keys")); types = sc._column_colors(k, mode4)
        for i, t in enumerate(types):
            expected[(k, i)] = tap[str(t)]
    bad = []; bad_alpha = []; missing = []
    for sec in secs:
        k = int(sec.get("Keys"))
        for i in range(k):
            raw = sec.get(f"ColourLight{i+1}")
            if raw is None:
                missing.append((k,i)); continue
            got = rgba(raw)
            if got[:3] != expected[(k,i)]: bad.append((k,i,got[:3],expected[(k,i)]))
            if got[3] != 255: bad_alpha.append((k,i,got[3]))
    check(not missing and not bad and not bad_alpha, "all 18 sections/columns wrote Tap RGB with fourth field 255; actual baked alpha is 153 (60%%): missing=%d bad=%d bad-fourth=%d" % (len(missing),len(bad),len(bad_alpha)))
    s4 = ini.mania_for(4); s3 = ini.mania_for(3); s7 = ini.mania_for(7)
    check([rgba(s4.get("ColourLight%d"%i)) for i in (1,2,3,4)] == [(255,255,255,255),(255,255,255,255),(64,207,255,255),(64,207,255,255)], "4K uses the skin's [1,1,2,2] mapping (Tap 1/1/2/2)")
    check(rgba(s3.get("ColourLight1"))==(255,255,255,255) and rgba(s3.get("ColourLight2"))==(255,207,64,255) and rgba(s3.get("ColourLight3"))==(64,207,255,255), "3K maps 1/S/2 with Tap colours")
    check(rgba(s7.get("ColourLight4")) == (255,207,64,255) and baked_max() == 153, "7K centre S column uses Tap S (#ffcf40), not LN SH (#ffbf00)")
    check(rgba(s4.get("ColourLight3"))[:3] != hcol["2"], "light colour for 2-column comes from Tap 2 (#40cfff), not LN 2H (#00bfff)")
    check(all(sec.get("StageLight") == "mania-stage-light-baked" for sec in secs) and baked_max() == 153, "all [Mania] sections point StageLight at the managed baked texture with real max alpha 153")
    check(abs((tweaks_mod.load_tweaks(skin).get("stage_light") or {}).get("opacity", -1) - 0.6) < 1e-6, "desired opacity 0.6 saved in tweaks.json")
    check("已应用舞台灯光" in app.status.get() and "60" in app.status.get(), "status reports stage light applied at 60%%: %r" % app.status.get())
    ini2 = SkinIni.load(os.path.join(skin, "skin.ini"))
    check([s.get("HitPosition") for s in ini2.mania_sections()] == old_hit and [s.get("LightPosition") for s in ini2.mania_sections()] == old_lp, "HitPosition/LightPosition untouched by stage light Apply")
    check(all(hashlib.sha256(open(os.path.join(skin, f),'rb').read()).hexdigest()==img_hashes[f] for f in img_hashes), "stage light Apply keeps both shipped baseline PNGs byte-identical; only the managed baked PNG and ini change")
    check(not [m for m in msgs if m[0] in ("showerror","showwarning")], "no warning/error dialog during stage light apply")

    print("== 3. 切到环形模式：舞台灯光自动 alpha=0、滑块 0 且禁用；切回横线恢复 60% ==")
    tw._judge_var.set("ring"); app.update(); tw.apply_judge(); app.update(); time.sleep(.6); app.update()
    check(sc.current_judge_style(skin) == "ring", "judgement line style is now ring")
    ini_r = SkinIni.load(os.path.join(skin, "skin.ini"))
    ra = [(int(s.get("Keys")), i, rgba(s.get("ColourLight%d" % (i+1)))[3], rgba(s.get("ColourLight%d" % (i+1)))[:3]) for s in ini_r.mania_sections() for i in range(int(s.get("Keys")))]
    # Only check columns that exist (all do)
    check(all(a[2] == 255 for a in ra), "ring mode leaves ColourLight# fourth field at 255 (it is not the off switch) across all sections (sections=%d)" % len(ra))
    check(baked_max() == 0 and all(s.get("StageLight") == "mania-stage-light-baked" for s in ini_r.mania_sections()), "ring mode hides light for real: every pixel of baked StageLight alpha is 0")
    check(sl.current_opacity(skin) == 0.0, "measured actual opacity is 0 in every ring section")
    check(float(tw._sl_opacity.get()) == 0.0 and str(tw._sl_opacity_sc.cget("state")) == "disabled", "stage light block shows opacity 0 and disables the slider in ring mode")
    check("环形" in tw._sl_mode_hint.cget("text") and "隐藏" in tw._sl_mode_hint.cget("text"), "ring mode hint says stage light hidden automatically")
    check(abs(sl.get_saved_opacity(skin) - 0.6) < 1e-6, "desired opacity 0.6 remains remembered while hidden")
    tw._judge_var.set("line"); app.update(); tw.apply_judge(); app.update(); time.sleep(.3); app.update()
    check(sc.current_judge_style(skin) == "line", "judgement line style switched back to line")
    ini_l = SkinIni.load(os.path.join(skin, "skin.ini"))
    la = [rgba(s.get("ColourLight%d" % (i+1))) for s in ini_l.mania_sections() for i in range(int(s.get("Keys")))]
    check(all(a[3] == 255 for a in la) and baked_max() == 153, "line mode restores real baked alpha 153 (60%); ColourLight fourth field remains 255")
    check(abs(float(tw._sl_opacity.get()) - 60.0) < 0.01 and str(tw._sl_opacity_sc.cget("state")) == "normal" and "横线" in tw._sl_mode_hint.cget("text"), "stage light block returns to 60%% active in line mode")

    print("== 4. 环形模式里换配色并 Apply：RGB 更新、alpha 仍 0；回横线后用新 Tap 颜色 + 记住的 60% ==")
    ns.apply_palette_choice(skin, "pastel"); app.update()
    tw.reload_from_disk(); app.update(); time.sleep(.2); app.update()
    pp = {k: tuple(ns.parse_rgba(ns.FACTORY_PALETTES["pastel"]["colors"][k])[:3]) for k in ("1","2","S")}
    # apply_judge_style line? currently line; we need ring again for this test
    tw._judge_var.set("ring"); tw.apply_judge(); app.update(); time.sleep(.6); app.update()
    check(sc.current_judge_style(skin)=="ring" and float(tw._sl_opacity.get())==0.0, "ring again before palette-change apply")
    tw.apply_stage_light(); app.update(); time.sleep(.2); app.update()
    ini_p = SkinIni.load(os.path.join(skin, "skin.ini"))
    pp_sections = []; mode_p = cc.mode_for_ini(ini_p)
    for sec in ini_p.mania_sections():
        k=int(sec.get("Keys")); types=sc._column_colors(k, mode_p)
        for i,t in enumerate(types):
            got=rgba(sec.get("ColourLight%d"%(i+1)))
            if got[:3]!=pp[str(t)] or got[3]!=255 or baked_max()!=0: pp_sections.append((k,i,got,str(t)))
    check(not pp_sections, "after palette switch + Apply while ring: RGB all follow new Pastel Tap colours while real baked alpha stays 0 (%d mismatches)" % len(pp_sections))
    check(abs(sl.get_saved_opacity(skin) - 0.6) < 1e-6, "Applying in ring mode does not overwrite remembered opacity 0.6")
    tw._judge_var.set("line"); tw.apply_judge(); app.update(); time.sleep(.3); app.update()
    ini_pl=SkinIni.load(os.path.join(skin,"skin.ini"))
    got1=rgba(ini_pl.mania_for(4).get("ColourLight1")); got3=rgba(ini_pl.mania_for(4).get("ColourLight3"))
    check(got1==(255,255,255,255) and got3==(128,191,255,255) and baked_max()==153, "back to line restores real alpha 153 on the new Pastel Tap RGBs (4K col1=%r col3=%r)" % (got1,got3))
    check(not [m for m in msgs if m[0] in ("showerror","showwarning")], "no error/warning dialogs through ring/line switches and re-tinting")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("STAGE LIGHT BLOCK TEST OK")
sys.exit(1 if fails else 0)
