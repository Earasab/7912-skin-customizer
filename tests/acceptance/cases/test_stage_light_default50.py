# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""舞台灯光默认透明度：未保存过→横线50%(128)/环形0；已保存→保留用户值。"""
import os, re, shutil, sys, tempfile, time, traceback
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import tweaks as tk
from data import note_studio as ns
from data import stage_light as sl
from data.ini_model import SkinIni
from PIL import Image

def alpha_all(skin):
    ini=SkinIni.load(os.path.join(skin,"skin.ini"))
    with Image.open(os.path.join(skin,sl.STAGE_LIGHT_IMAGE+".png")) as im:
        level=im.convert("RGBA").getchannel("A").getextrema()[1]
    return [level for s in ini.mania_sections() for i in range(int(s.get("Keys")))]

def reset_no_saved(skin, mode, alpha=255):
    data=tk.load_tweaks(skin); data.pop("stage_light",None); tk.save_tweaks(skin,data)
    sc.apply_judge_style(skin, mode)  # this would write default; override after to simulate old state
    data=tk.load_tweaks(skin); data.pop("stage_light",None); tk.save_tweaks(skin,data)
    ini=SkinIni.load(os.path.join(skin,"skin.ini"))
    for sec in ini.mania_sections():
        k=int(sec.get("Keys"))
        for i in range(k):
            p=[x.strip() for x in sec.get("ColourLight%d"%(i+1)).split(",")]
            sec.set("ColourLight%d"%(i+1), "%s,%s,%s,%d"%(p[0],p[1],p[2],alpha))
    ini.save(os.path.join(skin,"skin.ini"))
    return sc.current_judge_style(skin)

def launch(skin, tmp):
    state=sc.State(os.path.join(tmp,"state.json")); state.save()
    settings=sc.Settings(os.path.join(tmp,"settings.json"),base_dir=tmp)
    for k,v in (("skin_root",skin),("source_root",os.path.join(skin,"Assets")),("presets_dir",os.path.join(D,"presets")),("language","zh")): settings.set(k,v)
    app=sc.App(sc.SkinModel(os.path.join(skin,"Assets")),skin,state,os.path.join(tmp,"backup"),settings,os.path.join(D,"presets")); app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_tweaks); app.update(); time.sleep(.8); app.update()
    return app

fails=[]
def check(c,m):
    print(("OK   " if c else "FAIL ")+m)
    if not c: fails.append(m)
try:
    set_lang("zh")
    print("== A. 没有保存透明度 + 横线 + 旧 alpha 255 → 启动自动 50% (128) ==")
    tmp=tempfile.mkdtemp(prefix="sl-default-line-"); app=None
    try:
        skin=os.path.join(tmp,"skin"); shutil.copytree(R,skin,ignore=shutil.ignore_patterns("7912 Skin Customizer"))
        check(reset_no_saved(skin,"line")=="line","precondition: line mode, no saved opacity, ColourLight alpha 255")
        check(int(SkinIni.load(os.path.join(skin,"skin.ini")).mania_sections()[0].get("ColourLight1").split(",")[3])==255 and sl.get_saved_opacity(skin) is None,"precondition confirmed: ColourLight fourth field 255, no saved opacity")
        app=launch(skin,tmp); tt=app.tab_tweaks
        check(set(alpha_all(skin))=={128},"startup in line mode writes default alpha 128 (50%%) to all columns")
        check(abs(sl.get_saved_opacity(skin)-0.5)<1e-6,"default opacity stored as 0.5")
        check(abs(float(tt._sl_opacity.get())-50.0)<0.01 and str(tt._sl_opacity_sc.cget("state"))=="normal","UI slider shows 50% and is enabled in line mode")
        check("横线" in tt._sl_mode_hint.cget("text") and "生效" in tt._sl_mode_hint.cget("text"),"line hint active")
    finally:
        try:
            if app: app.destroy()
        except Exception: pass
        shutil.rmtree(tmp,ignore_errors=True)

    print("== B. 没有保存透明度 + 环形 + 旧 alpha 255 → 启动 0%；切回横线恢复默认 50% ==")
    tmp=tempfile.mkdtemp(prefix="sl-default-ring-"); app=None
    try:
        skin=os.path.join(tmp,"skin"); shutil.copytree(R,skin,ignore=shutil.ignore_patterns("7912 Skin Customizer"))
        check(reset_no_saved(skin,"ring")=="ring","precondition: ring mode, no saved opacity, ColourLight alpha 255")
        check(int(SkinIni.load(os.path.join(skin,"skin.ini")).mania_sections()[0].get("ColourLight1").split(",")[3])==255 and sl.get_saved_opacity(skin) is None,"precondition confirmed: ColourLight fourth field 255, no saved opacity")
        app=launch(skin,tmp); tt=app.tab_tweaks
        check(set(alpha_all(skin))=={0},"startup in ring mode hides stage light (alpha 0) across all columns")
        check(abs(sl.get_saved_opacity(skin)-0.5)<1e-6,"ring startup stores desired default 0.5 (not 0)")
        check(abs(float(tt._sl_opacity.get()))<1e-6 and str(tt._sl_opacity_sc.cget("state"))=="disabled","ring UI shows 0% and slider disabled")
        tt._judge_var.set("line"); app.update(); tt.apply_judge(); app.update(); time.sleep(.3); app.update()
        check(sc.current_judge_style(skin)=="line","switched back to line")
        check(set(alpha_all(skin))=={128},"line mode restores the default 50% (alpha 128) for every column")
        check(abs(float(tt._sl_opacity.get())-50.0)<0.01 and str(tt._sl_opacity_sc.cget("state"))=="normal","UI shows 50% and enabled again")
    finally:
        try:
            if app: app.destroy()
        except Exception: pass
        shutil.rmtree(tmp,ignore_errors=True)

    print("== C. 已保存的用户透明度 60% → 启动保留，不被新默认 50% 覆盖 ==")
    tmp=tempfile.mkdtemp(prefix="sl-default-saved-"); app=None
    try:
        skin=os.path.join(tmp,"skin"); shutil.copytree(R,skin,ignore=shutil.ignore_patterns("7912 Skin Customizer"))
        # 用真实 R 的已保存 0.5 改成一个明确的用户值 0.6，并把 ini alpha 对应到 153
        data=tk.load_tweaks(skin); data.setdefault("stage_light",{})["opacity"]=0.6; tk.save_tweaks(skin,data)
        # 强制 line 但不让它把 alpha 重置回 saved（直接移除后设置）：
        sc.apply_judge_style(skin,"line")
        ini=SkinIni.load(os.path.join(skin,"skin.ini"))
        for sec in ini.mania_sections():
            k=int(sec.get("Keys"))
            for i in range(k):
                p=[x.strip() for x in sec.get("ColourLight%d"%(i+1)).split(",")]; sec.set("ColourLight%d"%(i+1), "%s,%s,%s,153"%(p[0],p[1],p[2]))
        ini.save(os.path.join(skin,"skin.ini"))
        app=launch(skin,tmp); tt=app.tab_tweaks
        check(set(alpha_all(skin))=={153},"saved user value keeps alpha 153 (60%%) on startup (not reset to 128)")
        check(abs(float(tt._sl_opacity.get())-60.0)<0.01 and abs(sl.get_saved_opacity(skin)-0.6)<1e-6,"UI and saved value stay 60%%")
    finally:
        try:
            if app: app.destroy()
        except Exception: pass
        shutil.rmtree(tmp,ignore_errors=True)
    print("\nFAILS:",len(fails))
finally:
    for f in fails: print(" -",f)
if fails: sys.exit(1)
print("STAGE LIGHT DEFAULT 50% TEST OK")
