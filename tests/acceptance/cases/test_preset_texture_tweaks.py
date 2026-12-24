# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""预设新增“贴图调整”项 + 9 套旧预设舞台灯光迁移到 50% 的临时环境测试。"""
import os, sys, json, shutil, tempfile, time, traceback
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); TMPD = str(_Path(__file__).resolve().parents[1] / "helpers")
sys.path.insert(0, D); sys.path.insert(0, TMPD)
import skin_customizer as sc
from data.i18n import set_lang
from data import tweaks as tk
from data import note_studio as ns
from data import stage_light as sl
from data import column_colors as cc
from data.ini_model import SkinIni
from migrate_presets_stage_light import migrate

fails=[]; msgs=[]
def check(c,m):
    print(("  OK   " if c else "  FAIL ")+m)
    if not c: fails.append(m)
def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)
def rgba(s): return tuple(int(float(x)) for x in str(s).split(','))
def toplevels(root): return [w for w in walk(root) if w.winfo_class() == "Toplevel"]
def checkbuttons(dlg):
    return [w for w in walk(dlg) if w.winfo_class() == "Checkbutton"]
def dialog_save(app, name=None, uncheck=()):
    app.update()
    dlgs=toplevels(app); assert len(dlgs)==1, [w.winfo_class() for w in app.winfo_children()]
    dlg=dlgs[0]; app.update()
    cbs=checkbuttons(dlg)
    # 设名字
    entries=[w for w in walk(dlg) if w.winfo_class()=="Entry"]
    if name and entries: entries[0].delete(0,"end"); entries[0].insert(0,name)
    for cb in cbs:
        txt=str(cb.cget("text"))
        if txt in uncheck:
            dlg.setvar(str(cb.cget("variable")), False)
    app.update()
    btn=next(w for w in walk(dlg) if w.winfo_class()=="Button" and str(w.cget("text")) in ("保存","Save"))
    btn.invoke(); app.update(); time.sleep(.15); app.update()
    assert not toplevels(app), "dialog still open after Save"

for nm in ("showinfo","showwarning","showerror","askyesno"):
    setattr(sc.messagebox, nm, lambda *a, _n=nm, **k: (msgs.append((_n,a)), "ok")[1] if _n=="askyesno" else msgs.append((_n,a)) or "ok")

tmp=tempfile.mkdtemp(prefix="preset-tex-test-"); app=None
try:
    set_lang("zh"); skin=os.path.join(tmp,"skin"); shutil.copytree(R,skin,ignore=shutil.ignore_patterns("7912 Skin Customizer")); presets=os.path.join(tmp,"presets"); shutil.copytree(os.path.join(D,"presets"),presets)
    # 确认起始环境 line + 舞台灯光 50% + note_studio
    check(sc.current_judge_style(skin)=="line" and abs(sl.get_saved_opacity(skin)-0.5)<1e-6, "fixture starts in line mode with stage light 50%")
    state=sc.State(os.path.join(tmp,"state.json")); state.save(); settings=sc.Settings(os.path.join(tmp,"settings.json"),base_dir=tmp)
    for k,v in (("skin_root",skin),("source_root",os.path.join(skin,"Assets")),("presets_dir",presets),("language","zh")): settings.set(k,v)
    app=sc.App(sc.SkinModel(os.path.join(skin,"Assets")),skin,state,os.path.join(tmp,"backup"),settings,presets); app.geometry("1280x900+20+10"); app.update(); time.sleep(.8); app.update()
    pt=app.tab_preset; app.notebook.select(pt); app.update()
    print("== 1. 预设对话框出现第五项“贴图调整”，默认快照 Compose ==")
    snap=app.snapshot_selection(); check(snap.get("texture_tweaks") is True and "舞台灯光 50%" in snap.get("texture_tweaks_summary",""), "snapshot_selection exposes Texture tweaks summary: %r" % snap.get("texture_tweaks_summary"))
    pt._open_editor(None); app.update(); dlg=toplevels(app)[0]; app.update(); cbs=checkbuttons(dlg); titles=[str(c.cget("text")) for c in cbs]; labels=[str(w.cget("text")) for w in walk(dlg) if w.winfo_class()=="Label"]
    print('   checkboxes:',titles)
    check(titles == ["Note 方案",".ini 编辑器","百分比","选择模组","贴图调整"], "preset editor now has five categories matching the tab names: %r" % titles)
    check(any("舞台灯光 50%" in s for s in labels), "贴图调整 value label shows current Combo/Hit/stage light summary (舞台灯光 50%%)")
    txt_cb=next(c for c in cbs if str(c.cget("text"))=="贴图调整"); check(dlg.getvar(str(txt_cb.cget("variable"))) is True or str(dlg.getvar(str(txt_cb.cget("variable"))))=="1", "贴图调整 is ticked by default because stage light tweak exists")
    pt_labels=[str(w.cget("text")) for w in walk(pt) if w.winfo_class()=="Label"]
    check(any("其他页签" in s and "贴图调整" in s for s in pt_labels), "Preset page intro mentions Texture tweaks and other tabs")
    dialog_save(app,"FullTexture"); m1=next(p for p in pt.presets if p.get("name")=="FullTexture"); d1=m1["dir"]
    check(m1.get("texture_tweaks") is True, "new preset metadata records texture_tweaks=true")
    check(m1.get("notes") is not None and m1.get("columnwidth"), "new preset also kept default Notes + skin.ini categories")
    t1=json.load(open(os.path.join(d1,"tweaks","tweaks.json"),encoding="utf-8")); check("stage_light" in t1 and abs(t1["stage_light"]["opacity"]-0.5)<1e-6 and "note_studio" in t1, "new preset tweaks snapshot includes stage_light 0.5 plus Notes-owned note_studio: %r" % sorted(t1.keys()))
    s1=sc.preset_summary(m1); check("贴图调整: 舞台灯光 50%" in s1, "preset details summary shows 贴图调整: 舞台灯光 50%% (got %r)" % s1.splitlines()[-1])

    print("== 2. 取消勾选“贴图调整”：快照不含舞台灯光/Combo/Hit，但 Notes 状态仍保存 ==")
    pt._open_editor(None); app.update(); dlg=toplevels(app)[0]; app.update(); dialog_save(app,"NoTexture",uncheck=("贴图调整",)); m2=next(p for p in pt.presets if p.get("name")=="NoTexture"); d2=m2["dir"]
    check(m2.get("texture_tweaks") is False, "unchecked preset metadata records texture_tweaks=false")
    tp2=os.path.join(d2,"tweaks","tweaks.json"); t2=json.load(open(tp2,encoding="utf-8")) if os.path.isfile(tp2) else {}
    check("stage_light" not in t2 and "combo" not in t2 and "hit" not in t2, "unchecked snapshot excludes stage_light/combo/hit")
    check("note_studio" in t2, "Notes-owned note_studio remains in snapshot when Notes is still ticked")
    check("贴图调整: —（跳过）" in sc.preset_summary(m2), "preset summary marks 贴图调整 as skipped")
    # Editing toggled on again re-snapshots from current root
    pt._open_editor(m2); app.update(); dlg=toplevels(app)[0]; app.update(); cb=next(c for c in checkbuttons(dlg) if str(c.cget("text"))=="贴图调整"); dlg.setvar(str(cb.cget("variable")), True); app.update(); btn=next(w for w in walk(dlg) if w.winfo_class()=="Button" and str(w.cget("text")) in ("保存","Save")); btn.invoke(); app.update(); time.sleep(.15); app.update(); m2b=next(p for p in pt.presets if p.get("name")=="NoTexture"); t2b=json.load(open(os.path.join(m2b["dir"],"tweaks","tweaks.json"),encoding="utf-8"))
    check(m2b.get("texture_tweaks") is True and "stage_light" in t2b and "note_studio" in t2b, "editing and re-ticking 贴图调整 refreshes the snapshot to include stage_light + Notes data")
    # untick again to test actual application of texture-free preset
    pt._open_editor(m2b); app.update(); dlg=toplevels(app)[0]; app.update(); cb=next(c for c in checkbuttons(dlg) if str(c.cget("text"))=="贴图调整"); dlg.setvar(str(cb.cget("variable")), False); app.update(); btn=next(w for w in walk(dlg) if w.winfo_class()=="Button" and str(w.cget("text")) in ("保存","Save")); btn.invoke(); app.update(); time.sleep(.15); app.update(); m2c=next(p for p in pt.presets if p.get("name")=="NoTexture"); t2c=json.load(open(os.path.join(m2c["dir"],"tweaks","tweaks.json"),encoding="utf-8"))
    check(m2c.get("texture_tweaks") is False and "stage_light" not in t2c and "note_studio" in t2c, "re-unticking removes texture keys while preserving note_studio")

    print("== 3. 只勾“贴图调整”的新预设：只保存贴图数据；只恢复贴图调整、不动 Notes 状态 ==")
    pt._open_editor(None); app.update(); dlg=toplevels(app)[0]; app.update(); dialog_save(app,"TextureOnly",uncheck=("Note 方案",".ini 编辑器","百分比","选择模组")); m3=next(p for p in pt.presets if p.get("name")=="TextureOnly"); d3=m3["dir"]
    t3=json.load(open(os.path.join(d3,"tweaks","tweaks.json"),encoding="utf-8"))
    check(m3.get("texture_tweaks") is True and m3.get("notes") is None and m3.get("columnwidth") is None and m3.get("score_percent") is None and m3.get("selection_mod") is None, "texture-only preset stores only Texture tweaks category")
    check(set(t3.keys())=={"stage_light"}, "texture-only snapshot contains only stage_light (no note_studio): %r" % sorted(t3.keys()))
    # change root stage light to 80% and change note_studio draft/library marker; texture-only apply must restore only stage light
    colors=sl.current_tap_colors(skin) or sl.colors_from_palette(ns.FACTORY_PALETTES["vivid"])
    sl.apply_stage_light(skin,0.8,colors,mode="line"); sl.save_opacity(skin,0.8)
    before_ns=json.dumps((tk.load_tweaks(skin).get("note_studio") or {}), sort_keys=True)
    app.tab_tweaks.reload_from_disk(); app.update(); time.sleep(.2); app.update()
    app.apply_preset(m3); app.update(); time.sleep(.4); app.update()
    check(abs(sl.get_saved_opacity(skin)-0.5)<1e-6 and tk.load_tweaks(skin).get("stage_light",{}).get("opacity")==0.5, "applying texture-only preset restores stage_light opacity 0.5")
    ini=sc.SkinIni.load(os.path.join(skin,"skin.ini")); alphas=set(rgba(s.get("ColourLight1"))[3] for s in ini.mania_sections())
    check(alphas=={128} and all(s.get("StageLight")=="mania-stage-light-full" for s in ini.mania_sections()), "applying texture-only preset restores 50%% alpha (128) + full baseline, without touching notes")
    check(json.dumps((tk.load_tweaks(skin).get("note_studio") or {}), sort_keys=True)==before_ns, "texture-only apply leaves note_studio data untouched")

    print("== 4. 迁移 9 套旧预设：舞台灯光改 50%、颜色按各自 Tap 配色、StageLight 满 alpha 基准 ==")
    # 真实预设已迁移；临时测试把这个副本还原成迁移前的旧格式（无 texture_tweaks、无 tweaks 目录）
    old_names=("For LN WALL player - Bar","For LN WALL player - Circle","For Mapper","Default - Bar","Default - Circle","For NEW players","test","O2jam style","For Percy Players")
    for p in pt.presets:
        if p.get("name") in old_names:
            mp=os.path.join(p["dir"],"preset.json"); mj=json.load(open(mp,encoding="utf-8")); mj.pop("texture_tweaks",None); json.dump(mj,open(mp,"w",encoding="utf-8"),indent=2,ensure_ascii=False)
            td=os.path.join(p["dir"],"tweaks")
            if os.path.isdir(td): shutil.rmtree(td)
    pt.reload_presets(); app.update()
    done,kept=migrate(presets,D,skin,log=lambda s: None)
    check(len(done)==9 and len(kept)==3, "migration changed exactly the 9 old presets and skipped 3 new ones (changed=%d skipped=%d)" % (len(done),len(kept)))
    check(not any(k in ("FullTexture","NoTexture","TextureOnly") for n,_,_ in done), "new-format presets were not migrated")
    colors_map={"Monochrome Palette":"monochrome","Pastel Palette":"pastel","Vivid Palette":"vivid"}
    mig_bad=[]
    for p in pt.presets:
        if p.get("name") in ("FullTexture","NoTexture","TextureOnly"): continue
        d=p["dir"]; meta=json.load(open(os.path.join(d,"preset.json"),encoding="utf-8"))
        if meta.get("texture_tweaks") is not True: mig_bad.append((p["name"],"meta")); continue
        tw=json.load(open(os.path.join(d,"tweaks","tweaks.json"),encoding="utf-8"))
        if abs((tw.get("stage_light") or {}).get("opacity",-1)-0.5)>1e-6: mig_bad.append((p["name"],"opacity")); continue
        if set(tw.keys())!={"stage_light"}: mig_bad.append((p["name"],"keys",sorted(tw.keys()))); continue
        ini=sc.SkinIni.load(os.path.join(d,"skin.ini")); pid=colors_map[(p.get("notes") or {}).get("palette")]; tap_cols=sl.colors_from_palette(ns.FACTORY_PALETTES[pid])
        pmode=cc.mode_for_ini(ini)
        for sec in ini.mania_sections():
            k=int(sec.get("Keys"))
            if sec.get("StageLight")!="mania-stage-light-full": mig_bad.append((p["name"],"stage",k)); break
            for i,typ in enumerate(sc._column_colors(k,pmode)):
                got=rgba(sec.get("ColourLight%d"%(i+1)))
                if got!=tap_cols[str(typ)]+(128,): mig_bad.append((p["name"],"color",k,i,got,tap_cols[str(typ)])); break
    check(not mig_bad, "all 9 migrated presets: metadata + tweaks.json 0.5 + skin.ini StageLight/ColourLight RGBA(alpha128) consistent (%d issues) %r" % (len(mig_bad),mig_bad[:2]))
    # idempotent
    done2,kept2=migrate(presets,D,skin,log=lambda s: None); check(len(done2)==0 and len(kept2)==12, "migration is idempotent on a second run (changed=%d skipped=%d)" % (len(done2),len(kept2)))
    # summary for a migrated preset
    pt.reload_presets(); app.update(); pm=next(p for p in pt.presets if p.get("name")=="For LN WALL player - Circle")
    check("贴图调整: 舞台灯光 50%" in sc.preset_summary(pm), "migrated preset summary shows 贴图调整: 舞台灯光 50%%")
    # apply migrated Pastel preset after changing root stage light to 80% vivid
    vivid=sl.colors_from_palette(ns.FACTORY_PALETTES["vivid"]); sl.apply_stage_light(skin,0.8,vivid,mode="line"); sl.save_opacity(skin,0.8); app.update()
    msgs.clear(); app.apply_preset(pm); app.update(); time.sleep(.8); app.update()
    twroot=tk.load_tweaks(skin); ini=sc.SkinIni.load(os.path.join(skin,"skin.ini")); pastel=sl.colors_from_palette(ns.FACTORY_PALETTES["pastel"])
    check(abs((twroot.get("stage_light") or {}).get("opacity",-1)-0.5)<1e-6, "applying migrated old preset restores stage_light opacity 0.5")
    bad=[]; rmode=cc.mode_for_ini(ini)
    for sec in ini.mania_sections():
        k=int(sec.get("Keys"))
        if sec.get("StageLight")!="mania-stage-light-full": bad.append(("stage",k))
        for i,typ in enumerate(sc._column_colors(k,rmode)):
            if rgba(sec.get("ColourLight%d"%(i+1))) != pastel[str(typ)]+(128,): bad.append((k,i,rgba(sec.get("ColourLight%d"%(i+1))),pastel[str(typ)]))
    check(not bad, "applying migrated old preset yields Pastel Tap colours + alpha128 + full baseline across all K sections (%d bad) %r" % (len(bad),bad[:2]))
    check(all(float(sec.get("LightPosition"))==float(sec.get("HitPosition")) for sec in ini.mania_sections()), "migrated preset keeps LightPosition aligned with HitPosition")
    errs=[m for m in msgs if m[0] in ("showerror",)]
    check(not errs, "no error dialogs while applying migrated preset: %r" % (errs[:1],))
    app.destroy(); app=None
finally:
    try:
        if app is not None: app.destroy()
    except Exception: pass
    shutil.rmtree(tmp,ignore_errors=True)
print("\nFAILS:",len(fails))
for f in fails: print(" -",f)
if fails: sys.exit(1)
print("PRESET TEXTURE TWEAKS + MIGRATION TEST OK")
