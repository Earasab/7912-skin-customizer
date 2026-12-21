# -*- coding: utf-8 -*-
"""Window size constraints: main window, scrollable settings, hitsound editor and preset editor."""
import os, sys, shutil, tempfile, time
from pathlib import Path as _Path
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0, D)
import tkinter as tk
from tkinter import ttk
import skin_customizer as sc
from data.i18n import set_lang

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)

def walk(w):
    for c in w.winfo_children():
        yield c
        yield from walk(c)

def visible_fraction(w, root):
    if not w.winfo_ismapped() or w.winfo_width() <= 1 or w.winfo_height() <= 1:
        return 0.0
    x0, y0 = w.winfo_rootx(), w.winfo_rooty(); x1, y1 = x0 + w.winfo_width(), y0 + w.winfo_height()
    area = max(1, w.winfo_width() * w.winfo_height())
    lx, ly = root.winfo_rootx(), root.winfo_rooty(); rx, ry = lx + root.winfo_width(), ly + root.winfo_height()
    cur = w
    while cur is not None and cur.winfo_exists():
        if cur is not root:
            lx = max(lx, cur.winfo_rootx()); ly = max(ly, cur.winfo_rooty())
            rx = min(rx, cur.winfo_rootx() + cur.winfo_width()); ry = min(ry, cur.winfo_rooty() + cur.winfo_height())
        cur = cur.master
    return max(0, min(x1, rx) - max(x0, lx)) * max(0, min(y1, ry) - max(y0, ly)) / float(area)

def settle(app, t=.3):
    end = time.time() + t
    while time.time() < end:
        app.update(); time.sleep(.02)

def top_named(app, title):
    return next((w for w in walk(app) if isinstance(w, tk.Toplevel) and w.title() == title and w.winfo_exists()), None)

tmp = tempfile.mkdtemp(prefix="window-sizes-test-"); app = None
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    state = sc.State(os.path.join(tmp, "state.json")); state.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, state, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x860+0+0"); settle(app, .7)

    print("== 1. 主窗口：过小尺寸被限制，最小尺寸下各页主要按钮仍完整可见 ==")
    check(app.minsize() == (1024, 680), "main window advertises minimum 1024x680: %r" % (app.minsize(),))
    app.geometry("800x500+0+0"); settle(app)
    check(app.winfo_width() >= 1024 and app.winfo_height() >= 680, "requesting 800x500 is clamped to at least 1024x680: %dx%d" % (app.winfo_width(), app.winfo_height()))
    app.geometry("1024x680+0+0"); settle(app)
    for tab in app.notebook.tabs():
        name = app.notebook.tab(tab, "text"); app.notebook.select(tab); settle(app)
        page = app.nametowidget(tab)
        btns = [w for w in walk(page) if w.winfo_class() == "Button" and w.winfo_ismapped() and w.winfo_width() > 1]
        vis = [str(w.cget("text")) for w in btns if visible_fraction(w, app) >= .92]
        if name == "贴图调整":
            scrollers = [w for w in walk(page) if w.winfo_class() == "TScrollbar" and w.winfo_ismapped()]
            check(len(scrollers) >= 1 and len(vis) >= 1, "Tweaks keeps its visible scrollbar and top Apply button at minimum size")
        elif name == "操作日志":
            check(all(any(k in s for s in vis) for k in ("重新体检", "导出诊断", "恢复这次备份", "恢复选中快照")),
                  "Operation log keeps all four action buttons at minimum size: %r" % vis)
        else:
            check(len(vis) >= 4 and all(visible_fraction(w, app) >= .92 for w in btns), "%s primary buttons visible at minimum size (%d)" % (name, len(vis)))
    check(app._status_bar.winfo_ismapped() and app._global_bar.winfo_ismapped()
          and app._status_bar.winfo_rooty() + app._status_bar.winfo_height() <= app.winfo_rooty() + app.winfo_height(),
          "status bar and global bar stay inside main window at minimum size")

    print("== 2. 设置：底部按钮固定；内容在缩小后滚动可及 ==")
    app.open_settings(); settle(app); dlg = top_named(app, "设置")
    check(dlg is not None, "Settings dialog opens")
    close = next(w for w in walk(dlg) if w.winfo_class() == "Button" and str(w.cget("text")) == "关闭")
    canv = next(w for w in walk(dlg) if w.winfo_class() == "Canvas")
    sbars = [w for w in walk(dlg) if w.winfo_class() == "TScrollbar"]
    check(dlg.minsize() == (480, 320), "Settings minimum size is 480x320: %r" % (dlg.minsize(),))
    check(bool(sbars) and sbars[0].winfo_ismapped(), "Settings shows a vertical scrollbar")
    dlg.geometry("480x320+0+0"); settle(app)
    check(dlg.winfo_width() == 480 and dlg.winfo_height() == 320, "Settings can shrink to its declared minimum: %dx%d" % (dlg.winfo_width(), dlg.winfo_height()))
    check(visible_fraction(close, dlg) >= .98, "Close stays fully visible at small height (fraction %.2f)" % visible_fraction(close, dlg))
    reloc = next(w for w in walk(dlg) if w.winfo_class() == "Button" and str(w.cget("text")) == "重新检测全部路径")
    top_before = canv.yview()
    check(top_before[1] < .999, "content is taller than the small viewport and scrollable: %r" % (top_before,))
    canv.yview_moveto(1.0); settle(app)
    check(canv.yview()[1] > .95 and visible_fraction(reloc, dlg) >= .9, "bottom Relocate button becomes reachable after scrolling: %r" % (canv.yview(),))
    dlg.destroy(); settle(app)

    print("== 3. 音效窗口：不能缩到按钮/关闭被裁掉 ==")
    hd = app.open_hitsound_editor(); settle(app); win = hd.win
    check(win.minsize()[0] >= 760 and win.minsize()[1] >= 460, "hitsound minimum size covers content: %r" % (win.minsize(),))
    win.geometry("500x300+0+0"); settle(app)
    check(win.winfo_width() >= 760 and win.winfo_height() >= 460, "hitsound window clamps 500x300 request: %dx%d" % (win.winfo_width(), win.winfo_height()))
    hclose = next(w for w in walk(win) if w.winfo_class() == "Button" and str(w.cget("text")) == "关闭")
    check(all(visible_fraction(w, win) >= .98 for w in (hd.replace_btn, hd.play_btn, hd.stop_btn, hclose)), "hitsound Replace/Play/Stop/Close all fully visible at minimum")
    hd.close(); settle(app)

    print("== 4. 新建/编辑预设弹窗：不能缩到保存/取消被裁掉 ==")
    pt = app.tab_preset; pt._open_editor(None); settle(app); dlg = top_named(app, "新建预设")
    check(dlg is not None and dlg.minsize()[0] >= 440 and dlg.minsize()[1] >= 460, "preset editor minimum covers content: %r" % (dlg.minsize() if dlg else None,))
    dlg.geometry("300x240+0+0"); settle(app)
    save = next(w for w in walk(dlg) if w.winfo_class() == "Button" and str(w.cget("text")) == "保存")
    cancel = next(w for w in walk(dlg) if w.winfo_class() == "Button" and str(w.cget("text")) == "取消")
    check(dlg.winfo_width() >= 440 and dlg.winfo_height() >= 460 and visible_fraction(save, dlg) >= .98 and visible_fraction(cancel, dlg) >= .98,
          "preset Save/Cancel stay visible after shrink request: %dx%d, fractions %.2f/%.2f" % (dlg.winfo_width(), dlg.winfo_height(), visible_fraction(save, dlg), visible_fraction(cancel, dlg)))
    dlg.destroy(); settle(app)
finally:
    try:
        if app is not None: app.destroy()
    except Exception:
        pass
    shutil.rmtree(tmp, ignore_errors=True)

print("\nFAILS:", len(fails))
for f in fails: print(" -", f)
if fails: sys.exit(1)
print("WINDOW SIZE TEST OK")
