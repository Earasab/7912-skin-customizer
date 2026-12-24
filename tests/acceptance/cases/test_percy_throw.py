# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""Percy 长条投出像素：仅 LN- percy 生效、0..200、默认95、独立小预览+零投参照线、自定义 Note 页九格右侧框。"""
import os, sys, json, shutil, tempfile, time, traceback
import numpy as np
from PIL import Image
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0,D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns

fails=[]; msgs=[]
def check(c,m):
    print(("  OK   " if c else "  FAIL ")+m)
    if not c: fails.append(m)
def walk(w):
    for c in w.winfo_children(): yield c; yield from walk(c)
def top_alpha(path):
    im=Image.open(path).convert('RGBA'); a=np.asarray(im.getchannel('A')); return int(np.argmax(a.max(axis=1)>0)), im.size
for nm in ("showinfo","showwarning","showerror"):
    setattr(sc.messagebox,nm,lambda *a,_n=nm,**k: msgs.append((_n,a)) or "ok")
tmp=tempfile.mkdtemp(prefix='percy-throw-test-'); app=None
try:
    set_lang('zh'); skin=os.path.join(tmp,'skin'); shutil.copytree(R,skin,ignore=shutil.ignore_patterns('7912 Skin Customizer'))
    state=sc.State(os.path.join(tmp,'state.json')); state.save(); settings=sc.Settings(os.path.join(tmp,'settings.json'),base_dir=tmp)
    for k,v in (('skin_root',skin),('source_root',os.path.join(skin,'Assets')),('presets_dir',os.path.join(D,'presets')),('language','zh')): settings.set(k,v)
    app=sc.App(sc.SkinModel(os.path.join(skin,'Assets')),skin,state,os.path.join(tmp,'backup'),settings,os.path.join(D,'presets')); app.geometry('1280x900+20+10'); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.8); app.update()
    ws=app.tab_notes; d=ws.designer; ws.nb.select(d); app.update(); time.sleep(.4); app.update()
    print('== 1. 位置与外观：自定义 Note 方案 → 素材九格框内右侧独立框 ==')
    check(d._percy_panel_ready, "designer built Percy panel")
    lf=d._percy_canvas.master.master; top_row=lf.master
    check(lf.winfo_class().lower()=='labelframe', "LN L setting is a standalone LabelFrame (%s)" % lf.winfo_class())
    mat=next((w for w in top_row.winfo_children() if w.winfo_class().lower()=='labelframe' and ('素材' in str(w.cget('text')) or 'Source grid' in str(w.cget('text')))), None)
    check(mat is not None and str(lf.winfo_parent())==str(top_row), "LN L setting and 素材—九格 are sibling LabelFrames in the same parent (not nested)")
    check(mat is not None and lf.winfo_rootx() > mat.winfo_rootx()+mat.winfo_width()-2, "素材 is on the left and LN L setting is on the right (mat x=%d w=%d, lf x=%d)" % ((mat.winfo_rootx(),mat.winfo_width(),lf.winfo_rootx()) if mat else (0,0,0)))
    check(mat is not None and abs(lf.winfo_rooty()-mat.winfo_rooty())<=2, "素材 and LN L setting are aligned in the same row (y=%d vs %d)" % ((lf.winfo_rooty(),mat.winfo_rooty()) if mat else (0,0)))
    check(d._percy_canvas is not ws.preview_canvas and not str(d._percy_canvas).startswith(str(ws.preview_canvas)), "Percy preview is a separate small canvas, not the shared right-hand main preview")
    check(int(d._percy_canvas.cget('width'))<=260 and int(d._percy_canvas.cget('height'))<=150, "Percy preview is small (%sx%s)" % (d._percy_canvas.cget('width'),d._percy_canvas.cget('height')))
    scales=[w for w in walk(lf) if w.winfo_class()=='Scale']; btns=[str(w.cget('text')) for w in walk(lf) if w.winfo_class()=='Button']
    check(len(scales)==1 and scales[0] is d._percy_scale, "Percy block has exactly one slider")
    check(int(d._percy_scale.cget('from'))==0 and int(d._percy_scale.cget('to'))==200 and abs(float(d._percy_scale.cget('resolution'))-1.0)<1e-9, "slider range 0–200 px, step 1")
    check(btns==["应用"], "Percy block has one green Apply button: %r" % btns)
    lbs=[str(w.cget('text')) for w in walk(lf) if w.winfo_class()=='Label']
    title=str(lf.cget('text'))
    check('LN L 显示长度设置' in title and '只影响 LN- percy' in title, "title renamed to LN L 显示长度设置 with Percy-only scope: %r" % title)
    check(any('默认 95 px' in s and '74 px' in s and 'Tap- bold' in s and '37' in s for s in lbs), "hint states default 95 px and the 74 px track + Tap- bold Note H (~37 px) zero baseline: %r" % lbs)
    check(not any('只重渲染' in s or '其他形状不受影响' in s for s in lbs), "old bloated 'only re-renders 1L/2L/SL' line removed from the panel")
    check(int(d.percy_px_var.get())==95 and d._percy_val_lbl.cget('text')=='95 px', "initial slider value 95 px")
    items=d._percy_canvas.find_all(); texts=[d._percy_canvas.itemcget(i,'text') for i in items if d._percy_canvas.type(i)=='text']
    check(any('零投基准线' in s for s in texts) and any(d._percy_canvas.type(i)=='image' for i in items), "small preview contains an image and the cyan zero-inset reference line label")
    check(any(d._percy_canvas.type(i)=='line' for i in items), "canvas draws the zero-inset horizontal reference line")

    print('== 2. 拖动滑条实时刷新小预览；数值/参照线随 0 px 生效 ==')
    old_photo=d._percy_photo; d.percy_px_var.set(0); d._on_percy_scale('0'); app.update(); time.sleep(.15); app.update()
    check(d._percy_val_lbl.cget('text')=='0 px', "value label updates to 0 px immediately")
    check(d._percy_photo is not None and d._percy_photo is not old_photo, "small preview image is regenerated on slider change")
    items=d._percy_canvas.find_all(); check(any(d._percy_canvas.type(i)=='image' for i in items) and any(d._percy_canvas.type(i)=='line' for i in items), "image + zero-inset line remain after refresh")
    d.percy_px_var.set(200); d._on_percy_scale('200'); app.update(); check(d._percy_val_lbl.cget('text')=='200 px', "value label updates to 200 px")
    # no write before Apply
    check(ns.get_percy_throw_px(skin)==95 and 'percy_throw_px' not in (ns.load_state(skin) or {}), "moving slider only previews; it does not write the root until Apply")

    print('== 3. 点击应用：写入 0 px；实际重渲染 Percy L 顶部透明 0 行 =="')
    d.percy_px_var.set(0); d._on_percy_scale('0'); d.apply_percy_throw(); app.update(); time.sleep(.5); app.update()
    check(ns.get_percy_throw_px(skin)==0 and (ns.load_state(skin) or {}).get('percy_throw_px')==0, "Apply stores percy_throw_px=0 in note_studio state")
    st=ns.load_state(skin); ln=ns.scheme_by_id(st, (st.get('applied') or {}).get('ln'))
    check(ln and ns._ln_base_mask(ln.get('shape') or {})==ns.PERCY_MASK_NAME, "applied LN scheme is now a Percy-base shape (%r)" % (ln.get('shape',{}).get('name') if ln else None))
    files=st.get('applied',{}).get('files') or []; lpaths=[f for f in files if f.endswith('L.png') and os.path.isfile(os.path.join(skin,f))]
    check(len(lpaths)==3, "three rendered L body files exist for Percy (%d)" % len(lpaths))
    tops=[top_alpha(os.path.join(skin,f))[0] for f in sorted(lpaths)]
    check(tops==[0,0,0], "all three rendered Percy L images start at transparent row 0 (zero inset): %r" % tops)
    check(all(top_alpha(os.path.join(skin,f))[1]==(237,32800) for f in lpaths), "rendered L images keep 237×32800 size")
    check(int(d.percy_px_var.get())==0 and abs(float(d._percy_scale.get())-0.0)<1e-9, "slider remains at 0 after Apply")
    check(not [m for m in msgs if m[0] in ('showerror',)], "no error dialog while applying")

    print('== 4. 仅 Percy 受影响；Square/Nail 在其他投出值下保持原有顶部透明量 ==')
    sq=ns.render_ln_body(ns.BUILTIN_SHAPES['LN- square'],ns.FACTORY_PALETTES['pastel'],'1',percy_throw_px=0)
    nail=ns.render_ln_body(ns.BUILTIN_SHAPES['LN- nail'],ns.FACTORY_PALETTES['pastel'],'1',percy_throw_px=200)
    tops_sq=int(np.argmax(np.asarray(sq.getchannel('A')).max(axis=1)>0)); tops_n=int(np.argmax(np.asarray(nail.getchannel('A')).max(axis=1)>0))
    check(tops_sq==0 and tops_n==26, "Square top stays 0 and Nail top stays 26 regardless of Percy inset (got %d/%d)" % (tops_sq,tops_n))
    for px in (0,50,95,200):
        im=ns.render_ln_body(ns.BUILTIN_SHAPES['LN- percy'],ns.FACTORY_PALETTES['pastel'],'2',percy_throw_px=px); top,size=top_alpha(im.filename) if getattr(im,'filename',None) else (int(np.argmax(np.asarray(im.getchannel('A')).max(axis=1)>0)), im.size)
        check(top==px and size==(237,32800), "Percy at %d px renders top transparent rows=%d and keeps height 32800" % (px,px))

    print('== 5. 状态在其他 note_studio 保存操作中不丢失；默认值不污染 state ==')
    # default state with no key? after apply it exists. set back to 95 should disappear
    ns.set_percy_throw_px(skin,95); saved=ns.load_state(skin)
    check('percy_throw_px' not in saved or saved.get('percy_throw_px')==95, "setting back to default 95 normalizes stored value")
    # save a custom palette (calls save_state) and make sure non-default px survives
    ns.set_percy_throw_px(skin,37); ns.save_custom_palette(skin,'KeepPercyTest',ns.FACTORY_PALETTES['pastel']['colors'],outline='#ffffff')
    check(ns.get_percy_throw_px(skin)==37, "percy_throw_px survives another save_state operation (custom palette save)")
    app.destroy(); app=None
finally:
    try:
        if app is not None: app.destroy()
    except Exception: pass
    shutil.rmtree(tmp,ignore_errors=True)
print('\nFAILS:',len(fails))
for f in fails: print(' -',f)
if fails: sys.exit(1)
print('PERCY THROW TEST OK')
