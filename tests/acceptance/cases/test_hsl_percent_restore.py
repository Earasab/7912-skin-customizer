# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""恢复 HSL：Combo/Hit/自定义 Note 的 Note body 与 Outline 均在取色…右侧直接显示 H/S/L 三格，全部 0–100%（H% 为色相环比例），无模式选择/OKLCH。"""
import os, sys, shutil, tempfile, time, traceback
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0,D)
import skin_customizer as sc
from data.i18n import set_lang
from data import tweaks as tk

fails=[]
def check(c,m):
    print(("  OK   " if c else "  FAIL ")+m)
    if not c: fails.append(m)
def walk(w):
    for c in w.winfo_children(): yield c; yield from walk(c)
def txt(w):
    try: return str(w.cget("text"))
    except Exception: return ""
def hsv(v):
    return [v[k].get() for k in ("h","s","l")]
for nm in ("showinfo","showwarning","showerror"):
    setattr(sc.messagebox,nm,lambda *a,**k: "ok")
tmp=tempfile.mkdtemp(prefix='hsl-pct-test-'); app=None
try:
    set_lang('zh'); skin=os.path.join(tmp,'skin'); shutil.copytree(R,skin,ignore=shutil.ignore_patterns('7912 Skin Customizer'))
    stobj=sc.State(os.path.join(tmp,'state.json')); stobj.save(); settings=sc.Settings(os.path.join(tmp,'settings.json'),base_dir=tmp)
    for k,v in (("skin_root",skin),("source_root",os.path.join(skin,"Assets")),("presets_dir",os.path.join(D,"presets")),("language","zh")): settings.set(k,v)
    app=sc.App(sc.SkinModel(os.path.join(skin,"Assets")),skin,stobj,os.path.join(tmp,"backup"),settings,os.path.join(D,"presets")); app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_tweaks); app.update(); time.sleep(.7); app.update()
    tw=app.tab_tweaks; app.notebook.select(app.tab_notes); app.update(); ws=app.tab_notes; ws.show_designer(); app.update(); time.sleep(.3); app.update(); d=ws.designer
    print('== 1. 控件位置/格式：Combo、Hit、Note body、Outline 均为 取色… 右侧 H/S/L 三个百分比空 ==')
    for prefix in ("combo","hit","note"):
        v=tw._ctrls[prefix]["vars"]
        check(all(k in v for k in ("h","s","l")) and not any(k in v for k in ("ok_l","ok_c","ok_h")), "%s color controls expose h/s/l and no OKLCH vars" % prefix)
        # find row containing hex entry and pick button, inspect widgets order
        hex_var=str(v["hex"]); row=None
        for w in walk(app):
            if w.winfo_class()=="Entry" and str(w.cget("textvariable"))==hex_var:
                row=w.master; break
        check(row is not None, "%s row found" % prefix)
        rw=list(row.winfo_children()) if row else []
        labels=[txt(w) for w in rw if w.winfo_class()=="Label"]
        check(labels[:1]==["Hex:"] and labels[-6:]==["H","%","S","%","L","%"], f"{prefix} row labels are Hex: … H % S % L % (got {labels!r})")
        btn=next((w for w in rw if w.winfo_class()=="Button"),None); check(btn is not None and txt(btn)=="取色…", "%s keeps 取色… button" % prefix)
        hs_entries=[w for w in rw if w.winfo_class()=="Entry" and str(w.cget("textvariable")) in [str(v[k]) for k in ("h","s","l")]]
        check(len(hs_entries)==3 and all(e.winfo_rootx()>btn.winfo_rootx()+btn.winfo_width()-1 for e in hs_entries), "%s has three HSL entries all to the right of 取色…" % prefix)
        check(not [w for w in walk(tw) if w.winfo_class()=="Radiobutton" and any(x in txt(w) for x in ("RGB","HSL","OKLCH"))], "no color mode radio buttons in Tweaks")
        check(not [w for w in walk(tw) if "OKLCH" in txt(w) or "颜色模式" in txt(w)], "no OKLCH / color mode text in Tweaks")
    print('== 2. Hex/取色/HSL 双向同步且显示为 0–100% ==')
    v=tw._ctrls["note"]["vars"]; tw._note_select_cell("1"); app.update()
    v["hex"].set("#123456"); app.update()
    check(hsv(v)==["58.33","65.38","20.39"], "Note body Hex #123456 shows HSL percentages %r (not 0–255/0–360)" % hsv(v))
    # set HSL percent for pure blue H%=66.7 S%=100 L%=50
    v["h"].set("66.67"); v["s"].set("100"); v["l"].set("50"); app.update()
    check(tw._n_rgb==[0,0,255] and v["hex"].get()=="#0000ff", f"Note body typing H 66.7% S 100% L 50% produces #0000ff (rgb {tw._n_rgb})")
    check(tw._note_controls[tw._note_cell]["color"].lower()=="#0000ff", "Note body HSL editing updates current cell draft color")
    # white: percentages 0 / 0 / 100
    v["hex"].set("#ffffff"); app.update(); check(hsv(v)==["0","0","100"], f"white shows H 0% S 0% L 100% -> {hsv(v)}")
    # picker updates all fields: simulate pick returning red
    import tkinter.colorchooser as _cc
    orig=_cc.askcolor
    try:
        _cc.askcolor=lambda **k: ((255,0,0),"#ff0000")
        tw._pick("note"); app.update()
    finally: _cc.askcolor=orig
    check(tw._n_rgb==[255,0,0] and v["hex"].get()=="#ff0000" and hsv(v)==["0","100","50"], "取色… (red) updates Hex and HSL percentages: %r %r" % (v["hex"].get(),hsv(v)))
    # combo
    cv=tw._ctrls["combo"]["vars"]; tw._c_rgb[:]=[255,255,255]; tw._sync_inputs("combo"); app.update()
    check(hsv(cv)==["0","0","100"], "Combo white shows H 0% S 0% L 100%")
    cv["h"].set("66.67"); cv["s"].set("100"); cv["l"].set("50"); app.update()
    check(tw._c_rgb==[0,0,255] and cv["hex"].get()=="#0000ff", "Combo HSL% input updates RGB + Hex")
    hx=tw._ctrls["hit"]["vars"]; tw._h_key.set("300"); app.update(); hx["hex"].set("#ff8800"); app.update()
    hh,ss,ll=tk.rgb_to_hsl((255,136,0))
    check(hsv(hx)==[sc._hsl_pct_text(hh*100/360),sc._hsl_pct_text(ss),sc._hsl_pct_text(ll)], "Hit Hex #ff8800 shows HSL percentages %r" % hsv(hx))
    hx["h"].set("8.33"); hx["s"].set("100"); hx["l"].set("50"); app.update()
    check(tw._h_rgb==[255,127,0] and hx["hex"].get()=="#ff7f00", f"Hit HSL% input updates RGB + Hex (got {tw._h_rgb!r} {hx['hex'].get()!r})")
    print('== 3. 自定义 Note 描边行：取色…右侧 H/S/L 三个百分比空，双向联动 ==')
    out_box=next(w for w in walk(d.note_host) if w.winfo_class().lower()=="labelframe" and txt(w)=="描边")
    out_row=d.outline_btn.master
    entries=[w for w in out_row.winfo_children() if w.winfo_class()=="Entry"]
    check(len(entries)==4, "Outline row has Hex + H/S/L = 4 entries (got %d)" % len(entries))
    check(all(str(d.outline_hsl[k])==str(w.cget("textvariable")) for k,w in zip(("h","s","l"), entries[-3:])), "last three Outline entries bind to outline_hsl h/s/l")
    check(all(e.winfo_rootx()>d.outline_btn.winfo_rootx()+d.outline_btn.winfo_width()-1 for e in entries[-3:]), "Outline HSL entries are to the right of 取色…")
    check(not [w for w in walk(out_box) if w.winfo_class()=="Radiobutton" or "OKLCH" in txt(w) or "颜色模式" in txt(w)], "Outline box has no color mode / OKLCH controls")
    d.outline_hex.set("#0000ff"); app.update()
    check(d.outline_color=="#0000ff" and [d.outline_hsl[k].get() for k in ("h","s","l")]==["66.67","100","50"], "Outline Hex #0000ff updates HSL fields to %r" % [d.outline_hsl[k].get() for k in ("h","s","l")])
    d.outline_hsl["h"].set("33.33"); d.outline_hsl["s"].set("100"); d.outline_hsl["l"].set("50"); app.update()
    check(d.outline_color=="#00ff00" and d.outline_hex.get()=="#00ff00" and d.preview_spec()["palette"]["outline"]=="#00ff00", "Outline HSL% 33.3/100/50 -> #00ff00 updates color, Hex and preview palette")
    orig=_cc.askcolor
    try:
        from data import note_designer_ui as ndui
        ndui.colorchooser.askcolor=lambda **k: ((255,0,0),"#ff0000")
        d._pick_outline(); app.update()
    finally:
        ndui.colorchooser.askcolor=orig
    check(d.outline_color=="#ff0000" and [d.outline_hsl[k].get() for k in ("h","s","l")]==["0","100","50"], "Outline 取色… updates color and HSL %% fields")
    app.destroy(); app=None
finally:
    try:
        if app: app.destroy()
    except Exception: pass
    shutil.rmtree(tmp,ignore_errors=True)
print('\nFAILS:',len(fails))
for f in fails: print(' -',f)
if fails: sys.exit(1)
print('HSL PERCENT RESTORE TEST OK')
