# -*- coding: utf-8 -*-
"""4K lane-colour button on Preset Note schemes: live ini toggle, preview, persistence and undo data."""
import os, sys, shutil, tempfile, time
from pathlib import Path as _Path
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0, D)
import tkinter as tk
import skin_customizer as sc
from data.i18n import set_lang
from data import column_colors as cc
from data import note_studio as ns
from data import stage_light as sl
from data.ini_model import SkinIni

fails=[]
def check(cond,msg):
    print(('  OK   ' if cond else '  FAIL ')+msg)
    if not cond: fails.append(msg)
def settle(app,t=.35):
    end=time.time()+t
    while time.time()<end:
        app.update(); time.sleep(.02)
def fields(sec,names): return {n:sec.get(n) for n in names}
def types(sec,suffix=''):
    out=[]
    for i in range(4):
        raw=(sec.get('NoteImage%d%s'%(i,suffix)) or '').rsplit('/',1)[-1].lower()
        out.append('1' if 'note1' in raw else ('2' if 'note2' in raw else 'S' if 'notes' in raw else '?'))
    return out
PERCOL=['NoteImage%d%s'%(i,s) for i in range(4) for s in ('','H','L','T')]+['KeyImage%d%s'%(i,s) for i in range(4) for s in ('','D')]+['ColourLight%d'%i for i in range(1,5)]
tmp=tempfile.mkdtemp(prefix='4k-color-toggle-test-'); app=None
try:
    set_lang('zh'); skin=os.path.join(tmp,'skin'); shutil.copytree(R,skin,ignore=shutil.ignore_patterns('7912 Skin Customizer'))
    settings=sc.Settings(os.path.join(tmp,'settings.json'),base_dir=tmp)
    for k,v in (('skin_root',skin),('source_root',os.path.join(skin,'Assets')),('presets_dir',os.path.join(D,'presets')),('language','zh')): settings.set(k,v)
    st=sc.State(os.path.join(tmp,'state.json')); st.save()
    app=sc.App(sc.SkinModel(os.path.join(skin,'Assets')),skin,st,os.path.join(tmp,'backup'),settings,os.path.join(D,'presets'))
    app.geometry('1280x860+0+0'); settle(app,.8); app.notebook.select(app.tab_notes); settle(app,.5)
    ws=app.tab_notes; nt=ws.notes; tw=app.tab_tweaks
    root=skin; path=os.path.join(root,'skin.ini')

    print('== 1. 入口位于预设 Note 方案配色工具行，显示当前实际模式 ==')
    initial_mode=cc.mode_for_root(root); initial_label=cc.label(initial_mode,True) if initial_mode else '自定义'
    check(str(nt.column_mode_btn.cget('text'))=='4K 分轨：%s ⇄'%initial_label, 'button initially reports the real current root mode (%s): %r'%(initial_mode,nt.column_mode_btn.cget('text')))
    check(nt.column_mode_btn.winfo_ismapped() and nt.column_mode_btn.master.master is nt._quick_canvas.master.master, 'button sits in the main palette toolbar on Preset Note schemes')
    check(cc.pattern(4)==['1','2','2','1'] and cc.pattern(4,cc.LEFT_RIGHT)==['1','1','2','2'], 'default mapping is Inside / Outside 1-2-2-1; Left / Right is 1-1-2-2')
    if initial_mode != cc.LEFT_RIGHT:
        # Real skin was fixed to Inside/Outside during live testing; start this round-trip check from Left/Right.
        norm=nt.toggle_4k_column_mode(); settle(app,.9); check(norm and norm.get('ok') and cc.mode_for_root(root)==cc.LEFT_RIGHT,'test starts from a real Left / Right ini state')
    before=SkinIni.load(path); s4=before.mania_for(4); orig4=fields(s4,PERCOL); orig_plain=fields(s4,['Colour%d'%i for i in range(1,5)]); orig_other=[(s.name,[(e.key,e.value,e.is_comment) for e in s.entries]) for s in before.mania_sections() if s.get('Keys')!='4']
    check(types(s4)==['1','1','2','2'] and types(s4,'H')==['1','1','2','2'] and types(s4,'L')==['1','1','2','2'], 'before: 4K Tap/H/L paths are Left / Left / Right / Right')
    check([s4.get('ColourLight%d'%i) for i in (1,2,3,4)]==[s4.get('ColourLight1'),s4.get('ColourLight1'),s4.get('ColourLight3'),s4.get('ColourLight3')], 'before: 4K stage-light RGB also uses two + two')

    print('== 2. 点一下按钮：即时改为内外分色，Note/H/L/尾图/环图/颜色一起换轨 ==')
    first=nt.toggle_4k_column_mode(); settle(app,.9)
    check(first and first.get('ok') and first.get('after')==cc.INSIDE_OUTSIDE, 'one click reports Left / Right → Inside / Outside')
    check(str(nt.column_mode_btn.cget('text'))=='4K 分轨：内外分色 ⇄', 'button text updates to Inside / Outside')
    after=SkinIni.load(path); t4=after.mania_for(4)
    check(cc.mode_for_ini(after)==cc.INSIDE_OUTSIDE and types(t4)==['1','2','2','1'] and types(t4,'H')==['1','2','2','1'] and types(t4,'L')==['1','2','2','1'], 'ini NoteImage/H/L now map columns to 1-2-2-1')
    check([t4.get('NoteImage%dT'%i) for i in range(4)]==[orig4['NoteImage0T'],orig4['NoteImage3T'],orig4['NoteImage2T'],orig4['NoteImage1T']], 'optional T tails follow columns 2 and 4 swap')
    check([t4.get('KeyImage%d'%i) for i in range(4)]==[orig4['KeyImage0'],orig4['KeyImage3'],orig4['KeyImage2'],orig4['KeyImage1']], 'KeyImage0..3 follow the same lane swap')
    check([t4.get('KeyImage%dD'%i) for i in range(4)]==[orig4['KeyImage0D'],orig4['KeyImage3D'],orig4['KeyImage2D'],orig4['KeyImage1D']], 'pressed KeyImageD textures follow too')
    check([t4.get('ColourLight%d'%i) for i in (1,2,3,4)]==[orig4['ColourLight1'],orig4['ColourLight4'],orig4['ColourLight3'],orig4['ColourLight2']], 'ColourLight1..4 become outer A / inner B / inner B / outer A')
    check([t4.get('Colour%d'%i) for i in (1,2,3,4)]==[orig_plain['Colour1'],orig_plain['Colour4'],orig_plain['Colour3'],orig_plain['Colour2']], 'per-lane Colour1..4 also follow')
    after_other=[(s.name,[(e.key,e.value,e.is_comment) for e in s.entries]) for s in after.mania_sections() if s.get('Keys')!='4']
    check(orig_other==after_other, 'all non-4K [Mania] sections are unchanged field-for-field')
    check(all(t4.get(k) not in (None,'') for k in PERCOL if orig4.get(k) not in (None,'')), 'all originally present per-column fields remain present')

    print('== 3. 预览与后续应用保持当前模式 ==')
    vals={k:t4.get(k) for k in t4.keys()}; check(cc.mode_from_values(vals)==cc.INSIDE_OUTSIDE, 'preview value detector reads Inside / Outside from live ini')
    check(cc.mode_for_root(root)==cc.INSIDE_OUTSIDE, 'generators detect persisted mode from skin.ini, not a hidden global')
    ap=nt.apply_palette(); settle(app,1.0)
    check(ap is not None, 'subsequent Apply palette succeeds')
    applied=SkinIni.load(path); a4=applied.mania_for(4)
    check(types(a4)==['1','2','2','1'] and types(a4,'H')==['1','2','2','1'] and types(a4,'L')==['1','2','2','1'], 'applying a Note palette/shape keeps the 4K mapping 1-2-2-1')
    # Stage-light generator consumes live mode as well.
    pal_colors={'1':(11,22,33),'2':(44,55,66),'S':(77,88,99)}
    res=sl.apply_stage_light(root,0.5,pal_colors,mode='line'); check(res.get('ok') and res.get('sections',0)>0,'Stage light apply succeeds under Inside / Outside')
    sl4=SkinIni.load(path).mania_for(4)
    cols=[sl4.get('ColourLight%d'%i) for i in range(1,5)]
    check(cols==['11,22,33,255','44,55,66,255','44,55,66,255','11,22,33,255'] and sl.current_opacity(root)>0.49, '4K stage-light RGB follows 1-2-2-1; fourth field stays 255 and real texture opacity is ~50%%: %r'%cols)

    print('== 4. 再点一次回到左右分色；写入走可恢复快照 ==')
    second=nt.toggle_4k_column_mode(); settle(app,.7)
    check(second and second.get('ok') and second.get('after')==cc.LEFT_RIGHT and str(nt.column_mode_btn.cget('text'))=='4K 分轨：左右分色 ⇄', 'second click returns to Left / Right and updates button')
    back=SkinIni.load(path).mania_for(4)
    check(types(back)==['1','1','2','2'] and types(back,'H')==['1','1','2','2'] and types(back,'L')==['1','1','2','2'], 'Note/H/L paths return to Left-Left-Right-Right after round trip')
    # Stage-light apply above refreshed the RGB values; only the grouped pattern matters here.
    cl=[back.get('ColourLight%d'%i) for i in (1,2,3,4)]; check(cl[0]==cl[1] and cl[2]==cl[3] and cl[0]!=cl[2], 'ColourLight grouping is back to [A,A,B,B]: %r'%cl)
    import json
    backup=_Path(tmp)/'backup'
    man=json.loads((backup/'latest'/'manifest.json').read_text(encoding='utf-8')); check(man.get('tag')=='notes.column_colors.toggle','latest snapshot is tagged notes.column_colors.toggle: %r'%man.get('tag'))
    hist=list((backup/'history').iterdir()); check(len(hist)>=2, 'both toggles are recorded in snapshot history (%d entries)'%len(hist))
finally:
    try:
        if app is not None: app.destroy()
    except Exception: pass
    shutil.rmtree(tmp,ignore_errors=True)
print('\nFAILS:',len(fails))
for f in fails: print(' -',f)
if fails: sys.exit(1)
print('4K LANE COLOUR TOGGLE TEST OK')
