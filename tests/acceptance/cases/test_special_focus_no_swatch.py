# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""专用方案失焦：选中/预览/应用专用方案时上方 Tap/LN 列表不再保留蓝色选中；预览下方 swatch 颜色条已删除。"""
import os, re, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)

tmp = tempfile.mkdtemp(prefix="special-focus-test-")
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
    app.geometry("1280x860+20+10"); app.update(); app.notebook.select(app.tab_notes); app.update(); time.sleep(.55); app.update()
    ws = app.tab_notes; t = ws.notes

    print("== 1. 选择专用方案 -> 上方 Tap/LN 列表蓝色选中消失 ==")
    check(len(t.tap_lb.curselection()) > 0 and len(t.ln_lb.curselection()) > 0, "before choosing a special scheme both shape lists have a blue selection")
    t.fixed_var.set("O2jam style"); t._on_fixed_select(); app.update(); time.sleep(.15); app.update()
    check(t.fixed_id == "fx_o2jam" and t._candidate().get("fixed", {}).get("id") == "fx_o2jam", "selecting O2jam in the special dropdown switches the candidate preview to the special scheme")
    check(t.tap_lb.curselection() == () and t.ln_lb.curselection() == (), "selecting special scheme clears the blue selection in BOTH Tap and LN shape lists")
    # preview button should also clear, even if some selection was restored first
    t._restore_shape_selection(); t.preview_fixed(); app.update()
    check(t.tap_lb.curselection() == () and t.ln_lb.curselection() == (), "Preview special scheme also clears both shape-list selections")
    # apply should keep them cleared after refresh_all
    t.apply_fixed(); app.update(); time.sleep(.3); app.update()
    sd = ns.load_state(skin)
    check(sd.get("applied", {}).get("tap") == "fx_o2jam" and t.fixed_id == "fx_o2jam", "Apply special scheme applied fx_o2jam and kept fixed mode")
    check(t.tap_lb.curselection() == () and t.ln_lb.curselection() == (), "after Apply special (refresh_all) both shape lists remain cleared/unfocused")
    check(not [m for m in msgs if m[0] == "showerror"], "no error dialogs while selecting/previewing/applying special scheme")

    print("== 2. 离开专用方案后恢复普通形状候选与列表选中 ==")
    t._select_palette("pastel"); app.update(); time.sleep(.2); app.update()
    check(t.fixed_id is None and t.fixed_var.get() == "" and not t._candidate().get("fixed"), "clicking a palette card leaves special preview")
    check(len(t.tap_lb.curselection()) == 1 and len(t.ln_lb.curselection()) == 1, "leaving special mode restores the Tap/LN selection highlight to the current shapes")
    t.fixed_var.set("O2jam style"); t._on_fixed_select(); app.update()
    check(t.tap_lb.curselection() == () and t.ln_lb.curselection() == (), "selecting special again clears both lists")
    # user clicks a Tap shape in the listbox while in special mode
    idx = [s["name"] for s in t._tap_shapes].index("Tap- circle")
    t.tap_lb.selection_set(idx); t._on_shape_select("tap"); app.update(); time.sleep(.2); app.update()
    check(t.fixed_id is None and t.tap_choice == ("shape", "Tap- circle"), "clicking a Tap shape leaves special mode and picks Tap- circle")
    check(t.tap_lb.curselection() == (idx,) and len(t.ln_lb.curselection()) == 1, "both shape lists regain their matching selections after leaving special via a shape click")

    print("== 3. 预览框下方的九格颜色条已删除 ==")
    check(not hasattr(ws, "swatch_frame") and not hasattr(ws, "_swatch_labels"), "NotesWorkspace no longer creates swatch_frame / _swatch_labels")
    check(not hasattr(t, "_swatch_labels") and not hasattr(t, "_update_swatches"), "NotesTab has no swatch labels or updater left")
    children = ws.preview_canvas.master.winfo_children()
    note_lbl = [w for w in children if w.winfo_class() == "Label"]
    check(set(children) == {ws.preview_canvas} | set(note_lbl) and len(note_lbl) == 1 and "其他调整项见" in str(note_lbl[0].cget("text")) and "贴图调整" in str(note_lbl[0].cget("text")), "big preview frame contains the preview canvas + exactly one note pointing to the Tweaks tab (no colour labels): %r" % [str(w) for w in children])
    check(ws.preview_canvas.winfo_ismapped() and int(ws.preview_canvas.cget("height")) >= 500, "large 7K preview still exists and is visible")
    # ensure preview drawing path still runs fine
    t.refresh_preview(); app.update(); time.sleep(.25); app.update()
    check(not [m for m in msgs if m[0] in ("showerror", "showwarning")], "preview still refreshes without errors after removing the swatch bar")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("SPECIAL FOCUS + NO SWATCH TEST OK")
sys.exit(1 if fails else 0)
