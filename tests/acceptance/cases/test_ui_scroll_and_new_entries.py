# -*- coding: utf-8 -*-
"""Scrollbars appear only on overflow; palette + / shape New… rows jump to the designer."""
import os, sys, shutil, tempfile, time
from pathlib import Path as _Path
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0, D)
import tkinter as tk
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data.autohide import needs_scrollbar

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)

def walk(w):
    for c in w.winfo_children():
        yield c
        yield from walk(c)

def settle(app, t=.25):
    end = time.time() + t
    while time.time() < end:
        app.update(); time.sleep(.02)

def sync_ok(owner, auto, label):
    view = owner.yview() if hasattr(owner, "yview") else owner.xview()
    need = needs_scrollbar(*view)
    check(auto._visible == need and bool(auto.bar.winfo_ismapped()) == need,
          "%s: bar visible=%s matches overflow=%s view=%r" % (label, auto.bar.winfo_ismapped(), need, view))

tmp = tempfile.mkdtemp(prefix="autohide-entries-test-"); app = None
try:
    set_lang("zh"); skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    state = sc.State(os.path.join(tmp, "state.json")); state.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, state, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x860+0+0"); settle(app, .8)

    print("== 1. 主窗口右下角不再有重复的恢复按钮；操作日志里的恢复仍在 ==")
    global_buttons = [str(w.cget("text")) for w in walk(app._global_bar) if w.winfo_class() == "Button"]
    check("恢复上次备份" not in global_buttons and set(global_buttons) == {"音效…", "设置…"}, "global bar keeps only Hitsounds + Settings: %r" % global_buttons)
    check(str(app.tab_log.restore_btn.cget("text")) == "恢复这次备份" and str(app.tab_log.history_restore_btn.cget("text")) == "恢复选中快照",
          "Operation log still owns both restore actions")

    print("== 2. 各原生滚动条：内容放得下隐藏，溢出出现，再放下再次隐藏 ==")
    app.notebook.select(app.tab_notes); settle(app, .45); ws = app.tab_notes; nt = ws.notes
    check(not nt._quick_xbar.winfo_ismapped() and not nt._quick_xscroll._visible, "palette strip with 4 fitting cards has no scrollbar")
    for i in range(12):
        ns.save_custom_palette(skin, "Scroll %02d" % i, {k: "#%02x%02x%02xff" % (40 + i * 8, 100, 180) for k in ns.COLOR_KEYS}, outline="#ffffff")
    nt.refresh_all(); settle(app, .5)
    check(nt._quick_xbar.winfo_ismapped() and nt._quick_xscroll._visible and nt._quick_canvas.xview()[1] < 1.0, "palette strip reveals its horizontal scrollbar when cards overflow")
    nt._quick_canvas.xview_moveto(1.0); settle(app, .2)
    check(nt._quick_canvas.xview()[1] > .999, "auto-hidden scrollbar still reaches the last palette card")

    pt = app.tab_preset; app.notebook.select(pt); settle(app, .35); original_rows = pt.listbox.size(); check(not pt._preset_scroll._visible and not pt._preset_scroll.bar.winfo_ismapped(), "preset list (fits its expanded height) hides its scrollbar")
    for i in range(80): pt.listbox.insert("end", "Extra preset row %d" % i)
    settle(app); sync_ok(pt.listbox, pt._preset_scroll, "preset list overflow")
    check(pt._preset_scroll._visible, "preset list shows scrollbar after extra rows overflow the full page height")
    pt.listbox.delete(original_rows, "end"); settle(app); sync_ok(pt.listbox, pt._preset_scroll, "preset list fits again")
    check(not pt._preset_scroll._visible, "preset list hides scrollbar again after extra rows removed")

    log = app.tab_log; app.notebook.select(log); settle(app, .6)
    check(not log._history_scroll._visible and not log._history_scroll.bar.winfo_ismapped(), "empty history list has no scrollbar")
    for i in range(12): log.history_list.insert("end", "history row %d" % i)
    settle(app); check(log._history_scroll._visible and log._history_scroll.bar.winfo_ismapped(), "history list shows scrollbar once rows overflow its 5 lines")
    log.history_list.delete(0, "end"); settle(app); check(not log._history_scroll._visible and not log._history_scroll.bar.winfo_ismapped(), "history scrollbar hides after emptying")
    log.text.configure(state="normal"); log.text.delete("1.0", "end"); log.text.insert("end", "one short line\n"); log.text.configure(state="disabled"); settle(app)
    check(not log._text_scroll._visible and not log._text_scroll.bar.winfo_ismapped(), "one short log line fits the narrower log pane beside the persistent preview without a scrollbar")
    log.text.configure(state="normal"); log.text.insert("end", "".join("overflow %03d\n" % i for i in range(100))); log.text.configure(state="disabled"); settle(app)
    check(log._text_scroll._visible and log._text_scroll.bar.winfo_ismapped(), "long log text shows scrollbar again")
    log.refresh(); settle(app, .4)

    app.notebook.select(app.tab_tweaks); settle(app, .5); tw = app.tab_tweaks
    sync_ok(tw._scroll, tw._page_scroll, "Tweaks tall page")
    check(tw._page_scroll._visible, "Tweaks page taller than viewport keeps its scrollbar visible")
    app.notebook.select(app.tab_skin); settle(app, .5)
    sync_ok(app.tab_skin.tree, app.tab_skin._tree_scroll, "INI tree")

    app.open_settings(); settle(app); dlg = next(w for w in walk(app) if isinstance(w, tk.Toplevel) and w.title() == "设置")
    dlg.geometry("600x820+0+0"); settle(app, .45)
    check(not dlg._settings_scroll._visible and not dlg._settings_scroll.bar.winfo_ismapped(), "tall Settings hides its new scrollbar")
    dlg.geometry("480x320+0+0"); settle(app, .45)
    check(dlg._settings_scroll._visible and dlg._settings_scroll.bar.winfo_ismapped(), "short Settings reveals the scrollbar")
    dlg.geometry("600x820+0+0"); settle(app, .45)
    check(not dlg._settings_scroll._visible and not dlg._settings_scroll.bar.winfo_ismapped(), "enlarged Settings hides scrollbar again")
    dlg.destroy(); settle(app)

    hd = app.open_hitsound_editor(); settle(app, .45); win = hd.win
    check(not hd._table_scroll._visible and not hd._table_scroll.bar.winfo_ismapped(), "12 fitting hitsound rows hide table scrollbar")
    for i in range(15):
        with open(os.path.join(skin, "normal-hitextra%02d.wav" % i), "wb") as f: f.write(b"RIFF\x00\x00\x00\x00WAVEfmt ")
    hd.refresh(); settle(app, .35)
    view = hd.tree.yview(); check(len(hd.tree.get_children()) == 27 and hd._table_scroll._visible and hd._table_scroll.bar.winfo_ismapped() and needs_scrollbar(*view),
                                 "extra hitsounds reveal vertical scrollbar (rows=%d view=%r)" % (len(hd.tree.get_children()), view))
    check(hd.tree.winfo_rootx() < hd._table_scroll.bar.winfo_rootx(), "restored hitsound scrollbar stays on the right, not over the tree")
    hd.close(); settle(app)

    print("== 3. 配色浅灰加号：若原在编辑旧配色则切到新建模式，但不写盘 ==")
    app.notebook.select(ws); settle(app, .35); ws.show_notes(); settle(app, .4)
    plus = nt._quick_add_btn
    check(str(plus.cget("text")) == "+" and str(plus.cget("bg")).lower() == "#e4e4e4", "palette strip ends with a light-gray + button")
    nt._quick_canvas.xview_moveto(1.0); settle(app, .2)
    check(plus.winfo_ismapped() and plus.winfo_rootx() >= nt._quick_canvas.winfo_rootx(), "+ button sits inside the scrollable palette row")
    d = ws.designer; d.edit_palette_id = "pal_previous_edit"; d.edit_palette_var.set("Nurture")
    before_state = open(os.path.join(skin, "tweaks.json"), "rb").read()
    plus.invoke(); settle(app, .45)
    check(ws.is_designer_active(), "clicking palette + switches to Custom Note schemes")
    check(d.edit_palette_id is None and d.edit_palette_var.get() == d._edit_placeholder, "palette + resets edit target to (new palette)")
    check(open(os.path.join(skin, "tweaks.json"), "rb").read() == before_state, "merely opening the palette designer writes nothing")
    ws.show_notes(); settle(app, .4)

    print("== 4. Tap/LN 列表最后一行都是“新建形状…”；点击只跳转，不改当前选择 ==")
    label = "新建形状…"
    check(nt.tap_lb.get("end") == label and nt.tap_lb.size() == len(nt._tap_shapes) + 1, "Tap list ends with New shape… after %d real shapes" % len(nt._tap_shapes))
    check(nt.ln_lb.get("end") == label and nt.ln_lb.size() == len(nt._ln_shapes) + 1, "LN list ends with New shape… after %d real shapes" % len(nt._ln_shapes))
    for which, lb, arr_name in (("tap", nt.tap_lb, "_tap_shapes"), ("ln", nt.ln_lb, "_ln_shapes")):
        ws.show_notes(); settle(app, .3)
        before_tap, before_ln, before_active = nt.tap_choice, nt.ln_choice, nt._active_shape
        before_shapes = ns.load_state(skin).get("custom_shapes", {})
        lb.see("end"); lb.selection_clear(0, "end"); lb.selection_set("end"); nt._on_shape_select(which); settle(app, .45)
        check(ws.is_designer_active(), "%s New shape… jumps to Custom Note schemes" % which)
        check(nt.tap_choice == before_tap and nt.ln_choice == before_ln and nt._active_shape == before_active, "%s New shape… does not replace either selected shape" % which)
        names_now = [s["name"] for s in getattr(nt, arr_name)]
        want_idx = names_now.index((before_tap if which == "tap" else before_ln)[1])
        check(lb.curselection() == (want_idx,), "%s list restores the real current selection (index %d) instead of leaving action row highlighted: %r" % (which, want_idx, lb.curselection()))
        check(ns.load_state(skin).get("custom_shapes", {}) == before_shapes, "%s New shape… creates no shape by itself" % which)
    ws.show_notes(); settle(app, .3)
    check(nt.tap_lb.curselection() and nt.ln_lb.curselection(), "back on preset page both real current shapes still have their blue selection")
finally:
    try:
        if app is not None: app.destroy()
    except Exception: pass
    shutil.rmtree(tmp, ignore_errors=True)

print("\nFAILS:", len(fails))
for f in fails: print(" -", f)
if fails: sys.exit(1)
print("SCROLL AUTOHIDE + NEW ENTRYPOINTS TEST OK")
