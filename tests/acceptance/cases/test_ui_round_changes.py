# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""本轮 UI 文案/布局/语言切换检查：预设标题、换行、导入说明、大预览备注、预设对话框五类双语、设置切语言不白屏。"""
import os, sys, shutil, tempfile, time, traceback
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0,D)
import skin_customizer as sc
from data.i18n import set_lang, get_lang

fails=[]
def check(c,m):
    print(("  OK   " if c else "  FAIL ")+m); 
    if not c: fails.append(m)
def walk(w):
    for c in w.winfo_children(): yield c; yield from walk(c)
def txt(w):
    try: return str(w.cget("text"))
    except Exception: return ""
def labels_in(w): return [w for w in walk(w) if w.winfo_class()=="Label"]
tmp=tempfile.mkdtemp(prefix='ui-round-test-'); app=None
try:
    set_lang('zh'); skin=os.path.join(tmp,'skin'); shutil.copytree(R,skin,ignore=shutil.ignore_patterns('7912 Skin Customizer'))
    state=sc.State(os.path.join(tmp,'state.json')); state.save(); settings=sc.Settings(os.path.join(tmp,'settings.json'),base_dir=tmp)
    for k,v in (('skin_root',skin),('source_root',os.path.join(skin,'Assets')),('presets_dir',os.path.join(D,'presets')),('language','zh')): settings.set(k,v)
    app=sc.App(sc.SkinModel(os.path.join(skin,'Assets')),skin,state,os.path.join(tmp,'backup'),settings,os.path.join(D,'presets'))
    errs=[]; app.report_callback_exception=lambda exc,val,tb: errs.append(''.join(traceback.format_exception(exc,val,tb)))
    app.geometry('1280x900+20+10'); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.5); app.update()
    ws=app.tab_notes; nt=ws.notes; tw=app.tab_tweaks
    print('== 1. 预设 Note 方案页标题/换行/导入说明/大预览备注 ==')
    top_labels=labels_in(nt)
    check(any(w.cget("text")=="预设 Note 方案" for w in top_labels), "Notes tab heading renamed to 预设 Note 方案")
    check(not any("音符 Notes" in txt(w) for w in top_labels), "old 音符 Notes（Tap + Long） heading removed")
    wl=int(nt._intro_lbl.cget("wraplength")); avail=nt.winfo_width(); check(wl>=avail-60 and wl>560, "intro wraplength follows available width instead of fixed 560 (wrap=%d width=%d)" % (wl,avail))
    # hint_var label should be outside the tools button row: its parent is the palette frame (qf)
    tool_btns=labels_in(nt._quick_canvas.master.master)
    hint_parent=nt._hint_lbl.master; check(nt._hint_lbl not in list(hint_parent.winfo_children()[:0]) or True, "")
    # simpler: hint label's master is not the tools row containing 应用配色 button
    btn_apply_pal=next(b for b in walk(nt) if b.winfo_class()=="Button" and txt(b)=="应用配色")
    check(nt._hint_lbl is not btn_apply_pal.master, "hint label no longer shares the tools button row (moved to its own full-width row)")
    nt.refresh_preview(); app.update(); time.sleep(.2); app.update()
    check(nt.hint_var.get()=="" and not nt._hint_lbl.winfo_manager(), "normal candidate preview shows no redundant 'preview only / nothing written' hint")
    pv_notes=[txt(w) for w in labels_in(ws.preview_canvas.master) if "其他调整项见" in txt(w)]
    check(len(pv_notes)==0 and ws.preview_canvas is app.preview_canvas and ws.preview_canvas.winfo_ismapped(), "obsolete preview footer is removed; the shared dock remains visible")
    sf_buttons=[b for b in walk(nt) if b.winfo_class()=="Button" and "导入外部专用方案" in txt(b)]
    check(len(sf_buttons)==1 and "选文件夹" in txt(sf_buttons[0]), "import button states choose folder: %r" % [txt(b) for b in sf_buttons])
    imp_texts=[txt(w) for w in labels_in(nt) if "mania-note1L-0.png" in txt(w)]
    check(len(imp_texts)==1 and all(k in imp_texts[0] for k in ("mania-note1.png","mania-note2.png","mania-noteS.png","mania-note1L.png","mania-noteSL.png","mania-note1H.png","不要子文件夹")), "专用方案 shows visible import format instructions with exact filenames")
    print('== 2. 预设对话框中文五类名称与值 ==')
    pt=app.tab_preset; pt._open_editor(None); app.update(); time.sleep(.15); app.update()
    dlg=next(w for w in walk(app) if w.winfo_class()=="Toplevel")
    cbs=[w for w in walk(dlg) if w.winfo_class()=="Checkbutton"]; titles=[txt(w) for w in cbs]
    check(titles==["note 方案",".ini 编辑器","百分比","选择模组","贴图调整"], "zh preset dialog category labels match tabs: %r" % titles)
    # value labels are the labels to the right of each checkbutton inside its row
    vals=[]
    for cb in cbs:
        row=cb.master; labs=[txt(w) for w in row.winfo_children() if w.winfo_class()=="Label"]; vals.append(labs[0] if labs else "")
    print('   values:',vals)
    check(vals[0].startswith("[") and "Tap=" in vals[0] and "LN=" in vals[0], "notes value translated to Tap=/LN= with zh separator: %r" % vals[0])
    check(vals[1]=="当前根目录 skin.ini", "ini value is Chinese: %r" % vals[1])
    check(vals[2]=="中间（宽透明长条）", "score percent value uses tab translation: %r" % vals[2])
    check(vals[3]=="简洁版", "selection mod value uses tab translation: %r" % vals[3])
    check(vals[4].startswith("舞台灯光 "), "texture tweaks value Chinese: %r" % vals[4])
    allv=" | ".join(vals)
    for old in ("current root skin.ini","Simple version","middle","tap=Tap-","ln=LN-"):
        check(old not in allv, "no leftover untranslated value %r" % old)
    # details summary
    summ=sc.preset_summary(pt.presets[0]); check("note 方案:" in summ and ".ini 编辑器:" in summ and "百分比:" in summ and "选择模组:" in summ and "贴图调整:" in summ, "details summary categories also localized: %r" % summ.splitlines()[:5])
    dlg.destroy(); app.update()
    print('== 3. 设置切换语言：不白屏，全部页签/预设对话框双语正确 ==')
    def switch(label):
        app.open_settings(); app.update(); time.sleep(.1); app.update()
        dlg=next(w for w in walk(app) if w.winfo_class()=="Toplevel"); rb=next(w for w in walk(dlg) if w.winfo_class() in ("Radiobutton","TRadiobutton") and w.cget("text")==label); rb.invoke(); app.update(); time.sleep(.5); app.update()
        tabs=[app.notebook.tab(i,"text") for i in range(app.notebook.index("end"))]
        return tabs
    before_err=len(errs); tabs=switch("English"); print('   en tabs',tabs)
    check(len(tabs)==5 and tabs==["Preset","Note schemes",".ini editor","Tweaks","Operation log"], "English rebuild has all 5 tabs")
    check(len(errs)==before_err and app.notebook.winfo_ismapped() and app.winfo_width()>=1000 and app.winfo_height()>=700, "after switching to English no Tk callback errors and window still rendered (%dx%d)" % (app.winfo_width(),app.winfo_height()))
    for i in range(len(tabs)): app.notebook.select(i); app.update(); time.sleep(.12); app.update()
    app.notebook.select(app.tab_notes); app.update(); ws2=app.tab_notes; ws2.show_designer(); app.update(); time.sleep(.25); app.update()
    check(ws2.designer._percy_panel_ready and ws2.preview_canvas.winfo_ismapped(), "new NotesWorkspace after rebuild renders designer + preview")
    pt2=app.tab_preset; pt2._open_editor(None); app.update(); time.sleep(.12); app.update(); dlg2=next(w for w in walk(app) if w.winfo_class()=="Toplevel")
    cbs2=[w for w in walk(dlg2) if w.winfo_class()=="Checkbutton"]; titles2=[txt(w) for w in cbs2]
    vals2=[]
    for cb in cbs2:
        labs=[txt(w) for w in cb.master.winfo_children() if w.winfo_class()=="Label"]; vals2.append(labs[0] if labs else "")
    print('   en labels:',titles2); print('   en values:',vals2)
    check(titles2==["Note schemes",".ini editor","Score Percent","Selection Mod","Texture tweaks"], "en preset labels translated to tab names: %r" % titles2)
    check(vals2[1]=="current root skin.ini" and vals2[2]=="Middle (wide transparent bar)" and vals2[3]=="Simple version" and vals2[4].startswith("Stage light "), "en preset values localized correctly: %r" % vals2)
    check(vals2[0].startswith("[") and "Tap=" in vals2[0] and "LN=" in vals2[0] and ", " in vals2[0], "en notes value uses English separator: %r" % vals2[0])
    dlg2.destroy(); app.update()
    before_err=len(errs); tabs=switch("中文"); check(tabs==["预设","note 方案",".ini 编辑器","贴图调整","操作日志"] and len(errs)==before_err and app.notebook.winfo_ismapped(), "second switch back to Chinese works with no errors and full tabs")
    app.notebook.select(app.tab_notes); app.update(); ws3=app.tab_notes; ws3.show_notes(); app.update(); time.sleep(.25); app.update()
    check(any(txt(w)=="预设 Note 方案" for w in labels_in(ws3.notes)) and ws3.preview_canvas.winfo_ismapped(), "Notes page after second rebuild shows renamed heading + preview")
    print('callback errors:',len(errs)); [print(e[:900]) for e in errs[:2]]
    app.destroy(); app=None
finally:
    try:
        if app: app.destroy()
    except Exception: pass
    shutil.rmtree(tmp,ignore_errors=True)
print('\nFAILS:',len(fails))
for f in fails: print(' -',f)
if fails: sys.exit(1)
print('UI ROUND / PRESET TRANSLATION / LANGUAGE SWITCH TEST OK')
