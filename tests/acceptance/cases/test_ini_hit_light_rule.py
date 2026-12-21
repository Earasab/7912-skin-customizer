# -*- coding: utf-8 -*-
from pathlib import Path as _Path
""".ini 编辑器：Remark 行内列 + HitPosition/LightPosition 联动规则（改 Hit 同步 Light，改 Light 不动 Hit）。"""
import os, re, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)
def txt(w):
    try: return str(w.cget("text"))
    except Exception: return ""
tmp = tempfile.mkdtemp(prefix="ini-hit-light-test-")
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
    app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_skin); app.update(); time.sleep(.5); app.update()
    t = app.tab_skin
    sec = t._section()
    check(sec.get("HitPosition") is not None and sec.get("LightPosition") is not None, "ini editor opened with existing HitPosition / LightPosition rows (%r / %r)" % (sec.get("HitPosition"), sec.get("LightPosition")))

    print("== 1. 备注是参数表值和参数名右边的 Remark 列（不是独立侧栏），默认规则写入行尾 // ==")
    tree = t.tree
    check(tuple(tree.cget("columns")) == ("value", "remark"), "Treeview has value + remark columns: %r" % (tree.cget("columns"),))
    check([tree.heading(c, "text") for c in ("#0", "value", "remark")] == ["字段", "值", "备注"], "headings are 字段 / 值 / 备注 (remark is to the right of value)")
    check(tree.column("remark", "width") >= 200, "Remark column has room for notes")
    check(not [w for w in walk(t) if w.winfo_class().lower() == "labelframe" and w.cget("text") == "备注"], "the old standalone 备注 sidebar is gone")
    check(not [w for w in walk(t) if w.winfo_class() == "Label" and "默认相同" in txt(w)], "the old fixed sidebar rule text is gone")
    check(hasattr(t, "note_var") and hasattr(t, "note_entry"), "bottom edit area has a per-row Remark entry field")
    iid0 = {k: i for i, k in t._item_keys.items()}
    hn = t.tree.set(iid0["HitPosition"], "remark"); ln = t.tree.set(iid0["LightPosition"], "remark")
    check("默认同 LightPosition" in hn and "同步" in hn, "HitPosition row remark states equal-by-default + LightPosition follows: %r" % hn)
    check("不会改 HitPosition" in ln, "LightPosition row remark states it does not change HitPosition: %r" % ln)
    raw0 = open(t.ini_path(), encoding="utf-8-sig").read()
    check(re.search(r"(?m)^\s*HitPosition\s*:\s*475\s*//\s*默认同 LightPosition", raw0) is not None and re.search(r"(?m)^\s*LightPosition\s*:\s*480\s*//\s*改这里不会改 HitPosition", raw0) is not None, "rule remarks are persisted inline after // on the existing HitPosition/LightPosition lines (values untouched)")
    check(len(re.findall(r"(?m)^\s*(HitPosition|LightPosition)\s*:.*//", raw0)) == 36, "all 18 [Mania] sections got both HitPosition and LightPosition inline remarks (36 lines)")

    print("== 2. 实时编辑 HitPosition：pending/tree 同步 LightPosition，ini 还未写 ==")
    iid = {k: i for i, k in t._item_keys.items()}
    check(t.tree.set(iid["HitPosition"], "value") == sec.get("HitPosition") and t.tree.set(iid["LightPosition"], "value") == sec.get("LightPosition"), "tree displays the current ini values")
    t.tree.selection_set(iid["HitPosition"]); t._on_select(); app.update()
    t.edit_var.set("470"); app.update()
    check(t._pending.get("HitPosition") == "470" and t._pending.get("LightPosition") == "470", "typing HitPosition=470 mirrors 470 into pending LightPosition immediately")
    check(t.tree.set(iid["HitPosition"], "value") == "470" and t.tree.set(iid["LightPosition"], "value") == "470", "both tree rows immediately display 470 while preview is pending")
    check(t._section().get("HitPosition") == sec.get("HitPosition") and t._section().get("LightPosition") == sec.get("LightPosition"), "pending edit has not written the ini yet")
    t.apply_edit(); app.update(); time.sleep(.25); app.update()
    sec = t._section()
    check(sec.get("HitPosition") == "470" and sec.get("LightPosition") == "470", "Apply HitPosition=470 writes BOTH HitPosition and LightPosition as 470")
    raw = open(t.ini_path(), encoding="utf-8-sig").read()
    check(re.search(r"(?m)^\s*HitPosition\s*:\s*470\s*//.*默认同 LightPosition", raw) is not None and re.search(r"(?m)^\s*LightPosition\s*:\s*470\s*//.*不会改 HitPosition", raw) is not None, "saved skin.ini has both HitPosition/LightPosition = 470 and preserves their inline remarks after //")
    check("LightPosition" in app.status.get() and "同步" in app.status.get() and "470" in app.status.get(), "status reports LightPosition followed HitPosition: %r" % app.status.get())
    iid = {k: i for i, k in t._item_keys.items()}
    check(t.tree.set(iid["HitPosition"], "value") == "470" and t.tree.set(iid["LightPosition"], "value") == "470", "after reload both tree rows show 470")

    print("== 3. 改 LightPosition：只改 LightPosition，不反向改 HitPosition（实时与写盘） ==")
    t.tree.selection_set(iid["LightPosition"]); t._on_select(); app.update()
    t.edit_var.set("460"); app.update()
    check(t._pending.get("LightPosition") == "460" and "HitPosition" not in t._pending, "typing LightPosition=460 adds only LightPosition to pending")
    check(t.tree.set(iid["HitPosition"], "value") == "470" and t.tree.set(iid["LightPosition"], "value") == "460", "tree shows HitPosition 470 unchanged, LightPosition 460")
    t.apply_edit(); app.update(); time.sleep(.25); app.update()
    sec = t._section()
    check(sec.get("HitPosition") == "470" and sec.get("LightPosition") == "460", "Apply LightPosition=460 changes only LightPosition; HitPosition stays 470")
    check("LightPosition = 460" in app.status.get() and "HitPosition" not in app.status.get(), "status reports only LightPosition saved: %r" % app.status.get())

    print("== 4. 再次改 HitPosition：继续跟随；清空 HitPosition 时两行一起移除 ==")
    iid = {k: i for i, k in t._item_keys.items()}
    t.tree.selection_set(iid["HitPosition"]); t._on_select(); t.edit_var.set("466"); t.apply_edit(); app.update(); time.sleep(.2); app.update()
    sec = t._section(); check(sec.get("HitPosition") == "466" and sec.get("LightPosition") == "466", "HitPosition=466 again sets LightPosition=466")
    iid = {k: i for i, k in t._item_keys.items()}
    t.tree.selection_set(iid["HitPosition"]); t._on_select(); t.edit_var.set(""); app.update()
    check(t._pending.get("HitPosition") == "" and t._pending.get("LightPosition") == "", "clearing HitPosition also clears pending LightPosition in preview")
    t.apply_edit(); app.update(); time.sleep(.25); app.update()
    sec = t._section()
    check(sec.get("HitPosition") is None and sec.get("LightPosition") is None, "clearing HitPosition removes both rows (follows default removal)")
    check(not [m for m in msgs if m[0] in ("showerror", "showwarning")], "no error/warning dialogs during linked edits")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("INI HITPOSITION/LIGHTPOSITION RULE + REMARK TEST OK")
sys.exit(1 if fails else 0)
