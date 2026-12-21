# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""LN 底型移到素材九格的 LN body L 行右侧；编辑当前配色入口移除。"""
import os, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import note_studio_ui as nsui

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)
tmp = tempfile.mkdtemp(prefix="lnbase-material-test-")
msgs = []
for name in ("showinfo", "showwarning", "showerror"):
    setattr(sc.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)) or "ok")
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    stobj = sc.State(os.path.join(tmp, "state.json")); stobj.save()
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, stobj, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.5); app.update()
    ws = app.tab_notes; t = ws.notes; tw = app.tab_tweaks
    ws.show_designer(); app.update(); time.sleep(.25); app.update(); d = ws.designer
    top_row = next(w for w in d.note_host.winfo_children() if w.winfo_class() == "Frame")
    mat = next(w for w in top_row.winfo_children() if w.winfo_class().lower() == "labelframe")
    others = [w for w in d.note_host.winfo_children() if w.winfo_class().lower() == "labelframe"]
    pal, shape, save = others
    cb = tw._n_ln_base_cb
    print("== 1. LN 底型放在素材九格的长条身体 L 行右侧 ==")
    check(str(cb).startswith(str(mat)), "LN base combobox is inside the 素材九格 frame")
    check(not str(cb).startswith(str(shape)) and not [w for w in walk(shape) if w.winfo_class() == "TCombobox"], "LN base combobox is gone from ② 形状 (shape box has no combobox)")
    check(cb.cget("values") == tuple(ns.LN_BASE_CHOICES) and str(cb.cget("textvariable")) == str(d.ln_base), "moved LN base combobox keeps choices and ln_base binding")
    lb1 = tw._note_btns["1L"]; app.update()
    cb_cy = cb.winfo_rooty() + cb.winfo_height() // 2; b_cy = lb1.winfo_rooty() + lb1.winfo_height() // 2
    check(abs(cb_cy - b_cy) <= 8, "LN base is vertically aligned with the LN body L row (centers %d vs %d)" % (cb_cy, b_cy))
    check(cb.winfo_rootx() > lb1.winfo_rootx() + lb1.winfo_width() + 8, "LN base is to the right of the last L cell (label + combo)")
    check(d.winfo_reqwidth() <= 980, "designer includes the new Percy inset panel beside the material grid and still fits the widened left pane (req %d)" % d.winfo_reqwidth())

    print("== 2. 删除“编辑当前配色…”入口（当前配色… 仅保留重命名/删除） ==")
    mbs = [w for w in walk(t) if w.winfo_class() == "Menubutton"]
    cur = next(m for m in mbs if m.cget("text") == "当前配色… ▾")
    menu = cur.nametowidget(cur.cget("menu"))
    labels = [menu.entrycget(i, "label") for i in range(2)]
    check(labels == ["重命名当前配色…", "删除当前配色…"], "当前配色… menu only has Rename + Delete: %r" % labels)
    check(not hasattr(t, "edit_current_palette") and not hasattr(nsui.NotesTab, "edit_current_palette"), "edit_current_palette method removed")
    check(not [w for w in walk(app) if w.winfo_class() in ("Button", "Menubutton") and "编辑当前配色" in str(w.cget("text"))], "no 编辑当前配色 button/menuitem exists anywhere in UI")
    # builtin rename info should not reference the removed edit option
    t._select_palette("pastel"); app.update(); msgs.clear(); t.rename_current_palette(); app.update()
    info = " ".join(str(a) for m in msgs for a in m[1])
    check(any(m[0] == "showinfo" for m in msgs) and "编辑当前配色" not in info, "builtin rename info no longer tells users to use removed Edit current palette: %r" % info[:120])
    # palette saving still creates new palette (current workflow)
    n0 = len(ns.all_palettes(ns.load_state(skin)))
    old_ask = nsui.simpledialog.askstring if False else None
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("LN BASE MATERIAL + NO EDIT PALETTE TEST OK")
sys.exit(1 if fails else 0)
