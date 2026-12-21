# -*- coding: utf-8 -*-
from pathlib import Path as _Path
""".ini 编辑器参数帮助：只依据 osu! 官方 wiki [Mania] 原文整理，不残留自写/第三方说明。"""
import os, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
import data.param_help as ph

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)

print("== 1. 所有参数表字段都有官方说明；中英键一致；文案无自写/推测残留 ==")
check(set(ph.PARAM_HELP) == set(ph.PARAM_HELP_EN), "zh and en help tables cover the same %d keys" % len(ph.PARAM_HELP))
for k in sc.SkinEditorTab.PARAM_GROUPS:
    for key in k[1]:
        check(ph.help_for(key, "zh") is not None and ph.help_for(key, "en") is not None, "help exists for %s" % key)
for key in ("Colour1", "ColourLight2", "NoteImage3H", "KeyImage12D", "NoteImage4T"):
    check(ph.help_for(key, "zh") is not None, "indexed key resolves: %s -> %s" % (key, ph.help_for(key, "zh")[0]))
alltext = "\n".join(a + "\n" + b for lang in (ph.PARAM_HELP, ph.PARAM_HELP_EN) for a, b in lang.values())
for bad in ("本皮肤用 456", "通常比 HitPosition 稍大", "让光效从判定线下方亮起", "Additive 混合", "本皮肤的公式", "×1.6", "默认 mania-key", "默认 mania-stage-hint", "1 = 显示 mania-stage-hint", "只是没有那条线", "打出 300/100/miss"):
    check(bad not in alltext, "invented/skin-specific phrase removed: %r" % bad)
check(ph.WIKI_URL == "https://osu.ppy.sh/wiki/en/Skinning/skin.ini#mania", "reference link points at the official skin.ini [Mania] page")
check(not hasattr(ph, "CLIENT_DIFF") and not hasattr(ph, "client_diff_for"), "third-party stable/lazer difference data removed from help module")

print("== 2. 出问题的 LightPosition 及其他重点条目改为官方口径 ==")
zh = ph.PARAM_HELP; en = ph.PARAM_HELP_EN
check(zh["LightPosition"] == ("舞台灯光绘制在哪个高度？", "值：整数。\n默认：413。\n只对 StageLight 生效。"), "LightPosition zh is the official question/value/default/note only")
check(en["LightPosition"] == ("On which height should the stage lights be drawn at?", "Value: integer.\nDefault: 413.\nThis is only for StageLight."), "LightPosition en is the official wording")
check(zh["HitPosition"][1] == "值：整数。\n默认：402。\nStageHint、LightingN 和 LightingL 绘制在这个高度。", "HitPosition: 402 + StageHint/LightingN/LightingL drawn at this height (no skin-specific 456/480)")
check(zh["JudgementLine"][0] == "是否在 StageHint 上方额外绘制一条线？" and "按键应在何时按下" in zh["JudgementLine"][1], "JudgementLine now correctly says an additional line above StageHint (not toggling StageHint texture)")
check("两侧（随机）" in zh["ComboBurstStyle"][1] and "翻转" in zh["ComboBurstStyle"][1] and "默认：1。" in zh["ComboBurstStyle"][1], "ComboBurstStyle includes official default 1, random Both, accepted words/values, flipping")
check("SP" in zh["SpecialStyle"][1] and "DP" in zh["SpecialStyle"][1] and "外侧" in zh["SpecialStyle"][1] and "内侧" in zh["SpecialStyle"][1], "SpecialStyle includes official SP/DP lane mapping")
check("版本 2.5" in zh["NoteBodyStyle"][1] and "0 = 拉伸" in zh["NoteBodyStyle"][1], "NoteBodyStyle notes skin version 2.5+ and stretch modes")
check("255,255,255,255" in zh["ColourBarline"][1] and "完整小节" in zh["ColourBarline"][1], "ColourBarline official default + meaning of bar")
check("402" not in zh["LightPosition"][1] and "413" not in zh["HitPosition"][1], "defaults are not crossed between HitPosition and LightPosition")

v = {}
tmp = tempfile.mkdtemp(prefix="param-help-test-")
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    stobj = sc.State(os.path.join(tmp, "state.json")); stobj.save()
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, val in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, val)
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, stobj, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_skin); app.update(); time.sleep(.7); app.update()
    t = app.tab_skin; iid = {k: i for i, k in t._item_keys.items()}
    def select_help(key):
        t.tree.selection_set(iid[key]); t._on_select(); app.update()
        return t.doc_title.cget("text"), t.doc_sub.cget("text"), t.doc_text.get("1.0", "end").strip()
    print("== 3. .ini 编辑器实际显示：只有 wiki 摘要/正文 + 官方链接，不再拼第三方默认值/差异 ==")
    title, sub, body = select_help("LightPosition")
    print("   LightPosition help:\n   title=%r\n   sub=%r\n   body=%r" % (title, sub, body))
    check(title == "LightPosition" and sub == "舞台灯光绘制在哪个高度？", "help title/summary use the official question for LightPosition")
    check("值：整数。" in body and "默认：413。" in body and "只对 StageLight 生效。" in body, "help body shows official value/default/note")
    check("通常比" not in body and "稍大" not in body and "判定线下方" not in body, "the invented LightPosition sentence is gone from UI")
    check("osu 官方默认值" not in body and "stable / lazer" not in body and "【stable" not in body, "no third-party default line or client-diff section is appended")
    check(ph.WIKI_URL in body and body.rstrip().endswith(ph.WIKI_URL), "reference line links to the official wiki page")
    title, sub, body = select_help("HitPosition")
    check(sub == "判定线绘制在哪个高度？" and "默认：402。" in body and "StageHint、LightingN 和 LightingL" in body and "456" not in body and "480（圆皮）" not in body, "HitPosition UI help is official only (402; no skin-specific 456/480)")
    title, sub, body = select_help("JudgementLine")
    check(sub.startswith("是否在 StageHint 上方额外绘制一条线") and "0 或 1" in body and "隐藏" not in body and "1 = 显示" not in body, "JudgementLine UI help corrected against official wiki")
    title, sub, body = select_help("ComboBurstStyle")
    check("两侧（随机）" in body and "默认：1。" in body and "翻转" in body, "ComboBurstStyle UI help carries official notes/default")
    title, sub, body = select_help("ScorePosition")
    check("hitbursts 会在舞台上垂直居中" in body and "stable: 325" not in body and "osu 官方默认值" not in body, "ScorePosition no longer shows unsourced stable/lazer default claim")
    check(not t._catalog if hasattr(t, "_catalog") else True, "no runtime catalog is needed for the wiki-only help")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("PARAM HELP OFFICIAL WIKI TEST OK")
sys.exit(1 if fails else 0)
