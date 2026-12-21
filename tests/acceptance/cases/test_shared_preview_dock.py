# -*- coding: utf-8 -*-
"""One persistent right-hand preview across all top-level tabs, with one shared Keys/Aspect pair."""
import os, shutil, sys, tempfile, time
from pathlib import Path as _Path
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4]); sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data.stable_preview import DRAFT_STATUSES, STABLE_STATUS

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def settle(app, seconds=.5):
    end = time.time() + seconds
    while time.time() < end:
        app.update(); time.sleep(.02)
def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)
def wait_for(app, pred, seconds=5.0):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        if pred(): return True
        time.sleep(.03)
    return bool(pred())
def stable_live(app, keys=None, aspect=None):
    dock = app._stable_preview; r = dock.backend._renderer; c = app.preview_canvas
    if not (dock.active and r is not None and dock._photo is not None and len(c.find_all()) == 1): return False
    if keys is not None and r.key_count != keys: return False
    if aspect is not None and r.height != max(2, int(round(640 / float(aspect) / 2.0)) * 2): return False
    return dock.last_status == STABLE_STATUS

tmp = tempfile.mkdtemp(prefix="shared-preview-dock-"); app = None
try:
    set_lang("zh"); skin = os.path.join(tmp, "skin")
    shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    st = sc.State(os.path.join(tmp, "state.json")); st.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, st, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+10+10"); settle(app, 1.2)
    ws = app.tab_notes; nt = ws.notes; ink = app.tab_skin; tw = app.tab_tweaks; canvas = app.preview_canvas

    print("== 1. 一块主窗口级右侧常驻画布，覆盖五个一级页；旧 7K 标题和多余脚注已删 ==")
    check(app._workspace is not None and app.notebook.master is app._workspace and app._preview_pane.master is app._workspace, "notebook and preview dock are siblings in the main horizontal workspace")
    check(ws.preview_canvas is canvas and ink.canvas is canvas and app._preview_pane.canvas is canvas, "Notes workspace, INI editor and dock all reference the exact same Canvas object")
    wait_for(app, lambda: stable_live(app, 4, 16/9))
    r = app._stable_preview.backend._renderer
    check(stable_live(app, 4, 16/9) and type(r).__module__ == "osu_toolbox.render.renderer" and type(r).__name__ == "ManiaRenderer", "applied skin is now drawn by the vendored upstream OSU-Toolbox ManiaRenderer, not the in-house Pillow renderer")
    labels = [str(w.cget("text")) for w in walk(app) if w.winfo_class() in ("Label", "TLabelframe", "Labelframe") and w.keys() and "text" in w.keys()]
    check(not any("大预览" in s or "Big preview" in s or "7K，共用" in s for s in labels), "obsolete big-preview / fixed-7K heading is gone")
    check(not any("其他调整项见" in s for s in labels), "obsolete 'other adjustments are on Tweaks' footer is gone")
    for name, tab in (("预设", app.tab_preset), ("note 方案", ws), (".ini 编辑器", ink), ("贴图调整", tw), ("操作日志", app.tab_log)):
        app.notebook.select(tab); settle(app, .38)
        if tab is ws:
            live = wait_for(app, lambda: not app._stable_preview.active and len(canvas.find_all()) > 20 and app._stable_preview.last_status in DRAFT_STATUSES)
            detail = "draft approximation explicitly labelled"
        else:
            live = wait_for(app, lambda: stable_live(app, 4, 16/9))
            detail = "real Stable renderer active"
        check(app.notebook.index("current") >= 0 and canvas.winfo_ismapped() and app._preview_pane.winfo_ismapped() and canvas.winfo_width() >= 240 and live, "%s: dock stays visible beside active tab, canvas %dx%d, %s" % (name, canvas.winfo_width(), canvas.winfo_height(), detail))

    print("== 2. 键数与比例只有预览栏这一套可见控件；INI 页不再假装能切 stable/lazer ==")
    pane = app._preview_pane
    check(pane.keys_var is app.preview_keys_var and [str(x) for x in pane.keys_cb.cget("values")] == [str(i) for i in range(1, 19)] and str(pane.keys_cb.cget("state")) == "readonly", "Keys combobox in the dock offers 1–18 and is the one shared preview variable: %r %r" % (pane.keys_cb.cget("values"), pane.keys_cb.cget("state")))
    check(pane.aspect_var is app.aspect_var and [str(x) for x in pane.aspect_cb.cget("values")] == ["16:9", "16:10", "4:3", "5:4", "5:3", "25:16"] and str(pane.aspect_cb.cget("state")) == "normal", "Aspect combobox is in the dock and accepts presets or typed custom ratios: %r %r" % (pane.aspect_cb.cget("values"), pane.aspect_cb.cget("state")))
    top = ink.winfo_children()[0]; top_labels = [str(w.cget("text")).strip() for w in top.winfo_children() if w.winfo_class() == "Label" and "text" in w.keys()]
    top_combos = [w for w in top.winfo_children() if w.winfo_class() == "TCombobox"]
    check(not any(x.startswith("Client") or x.startswith("Aspect") or x.startswith("Keys") for x in top_labels) and len(top_combos) == 1, "INI toolbar no longer duplicates Keys/Aspect and no longer shows a fake Client selector; only Layout combo + 4+6K checkbox remain: %r, %d combos" % (top_labels, len(top_combos)))
    check(not hasattr(ink, "mode_var") and not any("Client" in str(w.cget("text")) for w in top.winfo_children() if w.winfo_class() == "Label" and "text" in w.keys()), "the inert Client selector and its variable are removed, not merely hidden")

    print("== 3. Note 方案直接选 4K/7K 并看候选；改 5:4 立刻按新比例重画 ==")
    app.notebook.select(ws); settle(app, .7)
    app.preview_keys_var.set("4"); settle(app, .75)
    p = nt._preview
    check(p is not None and p._keys == 4 and nt._preview_keys == 4 and app._shared_preview_mode == "notes", "Note preview follows dock Keys=4 instead of hard-coded 7K")
    check(p is not None and bool(p.note_overrides), "Note preview still uses candidate/draft asset overrides through the shared SkinPreview")
    app.preview_keys_var.set("7"); settle(app, .75)
    check(nt._preview._keys == 7 and app.preview_keys_var.get() == "7", "changing the dock dropdown from 4 to 7 redraws the same Notes candidate as 7K")
    app.aspect_var.set("5:4"); settle(app, .75)
    check(abs(nt._preview.aspect - 1.25) < 1e-6 and nt._preview.aspect_label == "5:4", "Note preview immediately adopts the dock's 5:4 ratio (1.25), not a hidden 16:9")

    print("== 4. 切到 .ini 编辑器沿用同一个 7K / 5:4；未应用草稿只在该页参与预览 ==")
    app.notebook.select(ink); settle(app, .8)
    check(app._shared_preview_mode == "ini" and ink._keys() == 7 and wait_for(app, lambda: stable_live(app, 7, 1.25)), "INI editor with no pending edits shows the applied skin through the real Stable renderer at 7K / 5:4")
    ink._pending["HitPosition"] = "430"; ink.render(); settle(app, .2)
    check(not app._stable_preview.active and ink._overrides().get("HitPosition") == "430" and ink.preview._keys == 7 and not ink.preview.note_overrides, "INI pending draft is still Pillow-only, explicitly marked as draft, and does not masquerade as Stable output")
    ink._pending.clear(); ink.render()
    check(wait_for(app, lambda: stable_live(app, 7, 1.25)), "clearing the INI draft hands the dock back to the Stable backend")

    print("== 5. 切换到贴图调整／预设／日志看磁盘上的实际成品，不残留 Note 候选或未应用 INI 草稿 ==")
    for name, tab in (("贴图调整", tw), ("预设", app.tab_preset), ("操作日志", app.tab_log)):
        settle(app, .2); app.notebook.select(tab); settle(app, .8)
        check(app._shared_preview_mode == "actual" and not ink.preview.note_overrides and wait_for(app, lambda: stable_live(app, 7, 1.25)), "%s requests the applied skin: real Stable frame, no Note overrides or Pillow draft" % name)
    app.aspect_var.set("16:10")
    check(wait_for(app, lambda: stable_live(app, 7, 1.6)) and app.preview_canvas.winfo_ismapped(), "ratio change while on another tab rebuilds the upstream renderer for 16:10")
    app.notebook.select(ws); settle(app, .8)
    check(abs(nt._preview.aspect - 1.6) < 1e-6 and app.preview_keys_var.get() == "7", "returning to Notes keeps the same dock ratio and key count")

    print("== 6. Tweaks 里的自定义 Note 草稿也路由到同一画布；切走后恢复实际成品 ==")
    app.notebook.select(tw); settle(app, .6)
    ws.schedule_designer_preview(); settle(app, .9)
    check(app._shared_preview_mode == "notes" and nt._preview.note_overrides and len(canvas.find_all()) > 20 and not app._stable_preview.active and app._stable_preview.last_status in DRAFT_STATUSES, "editing the Note draft embedded in Tweaks renders its Pillow overrides, marked as a non-Stable draft")
    app.notebook.select(app.tab_preset)
    check(wait_for(app, lambda: stable_live(app, 7, 1.6)) and app._shared_preview_mode == "actual" and not ink.preview.note_overrides, "leaving Tweaks restores the applied-skin Stable renderer; no sticky candidate")

    print("== 7. 最小窗口 1024×680：右侧仍常驻，左侧主要页至少保留其可用宽度 ==")
    app.geometry("1024x680+10+10"); settle(app, .9)
    check(app.winfo_width() == 1024 and canvas.winfo_width() >= 235 and app._preview_pane.winfo_ismapped(), "at 1024×680 the dock remains visible with a usable canvas: %dx%d" % (canvas.winfo_width(), canvas.winfo_height()))
    for name, tab in (("预设", app.tab_preset), ("贴图调整", tw), ("note 方案", ws), (".ini 编辑器", ink)):
        app.notebook.select(tab); settle(app, .3)
        check(tab.winfo_width() >= min(746, app.notebook.winfo_width()) if name in ("预设", "贴图调整") else tab.winfo_width() >= 700, "%s keeps working width beside dock: %d×%d" % (name, tab.winfo_width(), tab.winfo_height()))
finally:
    try:
        if app is not None: app.destroy()
    except Exception:
        pass
    shutil.rmtree(tmp, ignore_errors=True)
print("\nFAILS:", len(fails))
for f in fails: print(" -", f)
if fails: sys.exit(1)
print("SHARED PREVIEW DOCK TEST OK")
