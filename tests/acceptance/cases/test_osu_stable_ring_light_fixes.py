# -*- coding: utf-8 -*-
"""Real-skin-copy acceptance for the two bugs seen in osu! stable: ring height and false-off lights."""
import json, os, shutil, sys, tempfile, time
from pathlib import Path as _Path
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0, D)
from PIL import Image
import skin_customizer as sc
from data.i18n import set_lang
from data import judge_rings as jr
from data import stage_light as sl
from data.ini_model import SkinIni

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def settle(app, seconds=.5):
    end = time.time() + seconds
    while time.time() < end:
        app.update(); time.sleep(.02)
def rgba(s): return [int(v.strip()) for v in s.split(",")]
def alpha_info(root):
    p = os.path.join(root, sl.STAGE_LIGHT_IMAGE + ".png")
    if not os.path.isfile(p): return None
    with Image.open(p) as im:
        a = im.convert("RGBA").getchannel("A")
        return a.getextrema(), im.size

tmp = tempfile.mkdtemp(prefix="osu-stable-fixes-test-"); app = None
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin")
    shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")),
                 ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    st = sc.State(os.path.join(tmp, "state.json")); st.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, st,
                 os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+0+0"); settle(app, .8)
    tw = app.tab_tweaks; app.notebook.select(tw); settle(app, .5)
    root = skin; path = os.path.join(root, "skin.ini")
    baseline_hash = __import__("hashlib").sha256(open(os.path.join(root, "mania-stage-light-full.png"), "rb").read()).hexdigest()

    print("== 1. osu stable 实机症状的两条根因：带注释的 HitPosition 被读错；alpha0 仍指向满 alpha 贴图 ==")
    parsed = jr.parse_sections(root)
    check(parsed and all(x["hit"] == 475.0 for x in parsed), "all %d generated-geometry sections now parse HitPosition=475 despite trailing // comments" % len(parsed))
    check(sc.current_judge_style(root) == "ring" and tw._sl_opacity_sc.cget("state") == "disabled" and abs(float(tw._sl_opacity.get())) < .01, "fixture stays ring; UI still honestly shows 0% and disabled for the off state")
    info = alpha_info(root)
    check(info is not None and info[0] == (0, 0), "managed StageLight texture exists and every alpha pixel is 0 in ring mode: %r" % (info,))
    ini = SkinIni.load(path); secs = ini.mania_sections()
    check(all(s.get("StageLight") == "mania-stage-light-baked" for s in secs), "every section's StageLight now points at the actually transparent baked image (%d sections)" % len(secs))
    check(all(int(s.get("ColourLight%d" % (i + 1)).split(",")[3]) == 255 for s in secs for i in range(int(s.get("Keys")))), "ColourLight RGB stays intact and fourth field is consistently 255, never used as an off switch")
    check(abs(sl.get_saved_opacity(root) - .5) < 1e-6 and abs(float(tw._sl_opacity.get())) < .01, "ring still remembers desired 50%% while actual alpha is zero")
    check(open(os.path.join(root, "mania-stage-light-full.png"), "rb").read().__len__() > 0 and __import__("hashlib").sha256(open(os.path.join(root, "mania-stage-light-full.png"), "rb").read()).hexdigest() == baseline_hash, "the shipped full-alpha reference PNG is untouched")

    print("== 2. 再应用环形判定线：按 475 重生成真实环图，清掉 402 的旧引用 ==")
    check(tw.apply_judge() is True, "Apply outline judgement line succeeds")
    settle(app, 1.0)
    ini = SkinIni.load(path); secs = ini.mania_sections()
    refs = [s.get("KeyImage%d%s" % (i, suf)) for s in secs for i in range(int(s.get("Keys"))) for suf in ("", "D") if s.get("KeyImage%d%s" % (i, suf))]
    badrefs = sorted({x for x in refs if not x.endswith(("-h475", "-h475-glow"))})
    check(refs and not badrefs and not any("-h402" in x for x in refs), "all %d KeyImage/KeyImageD references use regenerated h475 assets (unexpected: %r)" % (len(refs), badrefs[:4]))
    mf = json.loads((_Path(root) / "Custom" / "JudgementLine" / "manifest-shape.json").read_text(encoding="utf-8"))
    check(mf["entries"] and all(e.get("hit") == 475.0 and e.get("w") for e in mf["entries"].values()), "manifest entries were rebuilt for actual HitPosition 475 (%d shapes)" % len(mf["entries"]))
    bad_files=[]; max_margin_normal=0; max_margin_glow=0
    for base, ent in mf["entries"].items():
        for f in ent.get("files", []):
            p = _Path(root) / "Custom" / "JudgementLine" / f
            if not p.is_file(): bad_files.append((f, "missing")); continue
            with Image.open(p) as im:
                a = im.convert("RGBA").getchannel("A"); bb = a.getbbox()
                if not bb: bad_files.append((f, "empty")); continue
                margin = im.height - bb[3]
                if f.endswith("-glow@2x.png"): max_margin_glow = max(max_margin_glow, margin)
                else: max_margin_normal = max(max_margin_normal, margin)
                if margin > 24: bad_files.append((f, "floats %dpx above bottom" % margin))
    check(not bad_files, "every referenced generated PNG exists, is nonempty and sits at the bottom instead of floating (%d bad) %r" % (len(bad_files), bad_files[:2]))
    check(max_margin_normal <= 24 and max_margin_glow <= 24, "worst bottom transparent margin: normal %dpx, pressed glow %dpx (old h402 normal margin was 245px)" % (max_margin_normal, max_margin_glow))
    one = next(f for f in mf["entries"].values() if f.get("w") == 74.0)
    with Image.open(_Path(root) / "Custom" / "JudgementLine" / one["files"][0]) as im:
        check(im.size == (237, 258), "74-wide current note ring canvas is 237x258, matching the reference osu-sized geometry rather than stale 237x491: %r" % (im.size,))
    check(tw.apply_judge() is True and sc.current_judge_style(root) == "ring", "re-applying ring with fresh assets remains stable")

    print("== 3. 横线恢复记住的 50%，软件显示与实际贴图一致；调 60% 也真实改变贴图 ==")
    tw._judge_var.set("line"); settle(app, .2)
    check(tw.apply_judge() is True, "Apply line judgement line succeeds")
    settle(app, .6)
    info = alpha_info(root)
    check(info is not None and info[0] == (0, 128), "line mode baked texture max alpha is 128 (~50%%), verified from pixels: %r" % (info,))
    check(sc.current_judge_style(root) == "line" and tw._sl_opacity_sc.cget("state") == "normal" and abs(float(tw._sl_opacity.get()) - 50.0) < .1, "UI returns to enabled 50%%")
    check(any(s.get("StageLight") == "mania-stage-light-baked" for s in SkinIni.load(path).mania_sections()), "line mode references the half-alpha baked texture")
    tw._sl_opacity.set(60.0); settle(app, .2); tw.apply_stage_light(); settle(app, .6)
    info = alpha_info(root)
    check(info is not None and info[0] == (0, 153), "raising opacity to 60%% changes actual baked pixel alpha to max 153: %r" % (info,))
    check(abs(sl.get_saved_opacity(root) - .6) < 1e-6, "60%% remembered")
    s4 = SkinIni.load(path).mania_for(4)
    cl = [rgba(s4.get("ColourLight%d" % i)) for i in range(1, 5)]
    check(all(c[3] == 255 for c in cl), "ColourLight fourth field stays 255; real transparency lives in texture, not ignored ini alpha")
    check(len({tuple(c[:3]) for c in cl}) == 2, "RGB still has two distinct Tap-derived lane colours: %r" % (cl,))

    print("== 4. 再切回环形：真正归零且保留 60%；回横线恢复 60% ==")
    tw._judge_var.set("ring"); settle(app, .2); tw.apply_judge(); settle(app, .6)
    info = alpha_info(root)
    check(info is not None and info[0] == (0, 0), "ring again bakes fully transparent texture even after 60%% line setting: %r" % (info,))
    check(tw._sl_opacity_sc.cget("state") == "disabled" and abs(float(tw._sl_opacity.get())) < .01 and abs(sl.get_saved_opacity(root) - .6) < 1e-6, "UI shows off/0%% disabled while 60%% is remembered")
    tw._judge_var.set("line"); settle(app, .2); tw.apply_judge(); settle(app, .6)
    info = alpha_info(root)
    check(info is not None and info[0] == (0, 153) and abs(float(tw._sl_opacity.get()) - 60.0) < .1, "returning to line restores actual max alpha 153 and UI 60%%: %r" % (info,))
    check(tw.apply_stage_light() is True and sl.current_opacity(root) > .59, "Apply stage light stays consistent when judged by real texture alpha")
finally:
    try:
        if app is not None: app.destroy()
    except Exception:
        pass
    shutil.rmtree(tmp, ignore_errors=True)
print("\nFAILS:", len(fails))
for f in fails: print(" -", f)
if fails: sys.exit(1)
print("OSU STABLE RING + STAGE LIGHT FIX TEST OK")
