# -*- coding: utf-8 -*-
from pathlib import Path as _Path
""".ini 行尾备注：参数树 Remark 列、每行可写备注存到 // 后、改值保留备注、清空不重种、重复加载不重复。"""
import os, re, shutil, sys, tempfile, time
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio_ui as _nsui_unused  # noqa: F401  (already import-safe)
from data.ini_model import SkinIni

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)
def walk(w):
    for c in w.winfo_children():
        yield c; yield from walk(c)

print("== 0. ini 模型：行尾 // 备注解析、改值保留、多次 // 保留、空标记 ==")
ini = SkinIni.parse("[Mania]\n   ColumnWidth: 82 // note one\n   ScorePosition: 100\n   ComboPosition: 200 // a // b\n")
sec = ini.mania_sections()[0]
check(sec.get("ColumnWidth") == "82" and sec.get_comment("ColumnWidth") == "note one", "parse key value + trailing comment separately")
sec.set("ColumnWidth", "90"); check(sec.text() == "" if False else ("ColumnWidth: 90 // note one" in ini.serialize()), "changing the value keeps its // comment")
check("ComboPosition: 200 // a // b" in ini.serialize(), "existing comment containing // is preserved byte-for-byte when untouched")
sec.set_comment("ScorePosition", "score note"); check("ScorePosition: 100 // score note" in ini.serialize(), "set_comment writes // after the value")
sec.set_comment("ScorePosition", ""); check(re.search(r"ScorePosition: 100 //\s*$", ini.serialize(), re.M) is not None and sec.get_comment("ScorePosition") == "", "clearing a remark keeps an empty // marker (so default rule won't be re-seeded)")
check(not sec.set_comment("NoSuchKey", "x"), "set_comment on a missing key returns False (no fabricated line)")

tmp = tempfile.mkdtemp(prefix="ini-row-remark-test-")
msgs = []
for name in ("showinfo", "showwarning", "showerror"):
    setattr(sc.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)) or "ok")
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    # add an existing inline comment on one unaffected row to ensure load/edit preserves it
    ip = os.path.join(skin, "skin.ini"); s0 = open(ip, encoding="utf-8-sig").read()
    s0 = re.sub(r"(?m)^(\s*ScorePosition\s*:\s*[^\n/]+?)\s*$", r"\1 // pre-existing score note", s0, count=1)
    open(ip, "w", encoding="utf-8-sig", newline="").write(s0)
    stobj = sc.State(os.path.join(tmp, "state.json")); stobj.save()
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, stobj, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+20+10"); app.update(); app.notebook.select(app.tab_skin); app.update(); time.sleep(.7); app.update()
    t = app.tab_skin; tree = t.tree
    table_w = tree.winfo_width()
    print("   tree width=%s, columns=%s" % (table_w, [tree.column(c, "width") for c in ("#0", "value", "remark")]))
    check(table_w >= 480 and tree.column("remark", "width") >= 220, "at 1280 width the three columns fit the ini table with a usable Remark column")
    iid = {k: i for i, k in t._item_keys.items()}
    sec = t._section()

    print("== 1. 预置备注已写到 // 后，可按行看到；其它行可自由写备注 ==")
    check(t.tree.set(iid["HitPosition"], "remark").startswith("默认同 LightPosition"), "HitPosition row shows its rule remark in the Remark column")
    # pick a non-rule row that exists in the section
    key = "ColumnWidth"
    cur_val = sec.get(key)
    check(key in iid and cur_val is not None, "test row ColumnWidth exists in the current [Mania] section (value %r)" % cur_val)
    t.tree.selection_set(iid[key]); t._on_select(); app.update()
    check(t.note_var.get() == sec.get_comment(key), "selecting a row loads its remark into the Remark entry")
    t.note_var.set("每行备注测试 // 带双斜杠也保留"); t.apply_note(); app.update(); time.sleep(.2); app.update()
    raw = open(ip, encoding="utf-8-sig").read()
    check(any(l.rstrip().endswith("// 每行备注测试 // 带双斜杠也保留") for l in raw.splitlines()), "apply_note saves the remark inline after // in the current [Mania] section (extra // inside isn't lost)")
    check(t._section().get(key) == cur_val, "saving a remark does not change the parameter value")
    iid = {k: i for i, k in t._item_keys.items()}
    check(t.tree.set(iid[key], "remark") == "每行备注测试 // 带双斜杠也保留", "after reload the row's Remark column shows the saved text")
    check("已保存 ColumnWidth 的备注" in app.status.get(), "status reports remark saved: %r" % app.status.get())

    print("== 2. 改一个已有备注的参数值：原备注保留；既有 // 备注不被吞 ==")
    sp_cur = t._section().get("ScorePosition"); new_sp = str(int(float(sp_cur)) + 1)
    t.tree.selection_set(iid["ScorePosition"]); t._on_select(); app.update()
    t.note_var.set("pre-existing score note"); t.apply_note(); app.update(); time.sleep(.2); app.update()
    iid = {k: i for i, k in t._item_keys.items()}
    check(t._section().get_comment("ScorePosition") == "pre-existing score note" and t.tree.set(iid["ScorePosition"], "remark") == "pre-existing score note", "an inline // comment saved through the editor is read back as that row's remark")
    t.tree.selection_set(iid["ScorePosition"]); t._on_select(); app.update()
    check(t.note_var.get() == "pre-existing score note", "selecting the row loads its existing remark into the Remark entry")
    t.edit_var.set(new_sp); app.update()
    t.apply_edit(); app.update(); time.sleep(.2); app.update()
    raw = open(ip, encoding="utf-8-sig").read()
    check(any(l.lstrip().startswith("ScorePosition") and l.rstrip().endswith("// pre-existing score note") for l in raw.splitlines()), "editing ScorePosition's value preserves its pre-existing inline remark")
    check(t._section().get("ScorePosition") == new_sp, "ScorePosition value actually changed")
    iid = {k: i for i, k in t._item_keys.items()}
    check(t.tree.set(iid["ScorePosition"], "remark") == "pre-existing score note", "tree still shows the remark after value save/reload")
    check(t.tree.set(iid[key], "remark") == "每行备注测试 // 带双斜杠也保留", "ColumnWidth remark still present after another row's value edit/reload")

    print("== 3. 双击备注列对应编辑器：弹窗预填当前备注并保存 ==")
    t.tree.selection_set(iid["ScorePosition"]); t._on_select(); app.update()
    old_ask = ndui_ask = sc.simpledialog.askstring
    seen = {}
    def fake_ask(*a, **k):
        seen["title"] = a[0] if a else k.get("title"); seen["initial"] = k.get("initialvalue"); return "双击修改的备注"
    sc.simpledialog.askstring = fake_ask
    try:
        t._edit_note_dialog(); app.update(); time.sleep(.2); app.update()
    finally:
        sc.simpledialog.askstring = old_ask
    raw = open(ip, encoding="utf-8-sig").read()
    check(seen.get("initial") == "pre-existing score note", "remark dialog is prefilled with the existing remark")
    check(any(l.lstrip().startswith("ScorePosition") and l.rstrip().endswith("// 双击修改的备注") for l in raw.splitlines()), "remark dialog saves the new inline remark")
    iid = {k: i for i, k in t._item_keys.items()}
    check(t.tree.set(iid["ScorePosition"], "remark") == "双击修改的备注", "Remark column refreshed after dialog save")

    print("== 4. 清空规则行备注后不重新种回；其它行空备注写 // 标记；重复 reload 不重复写 ==")
    t.tree.selection_set(iid["HitPosition"]); t._on_select(); t.note_var.set(""); t.apply_note(); app.update(); time.sleep(.2); app.update()
    iid = {k: i for i, k in t._item_keys.items()}
    check(t.tree.set(iid["HitPosition"], "remark") == "", "cleared HitPosition remark shows empty in the column")
    raw = open(ip, encoding="utf-8-sig").read()
    check(re.search(r"(?m)^\s*HitPosition\s*:\s*\d+\s*//\s*$", raw) is not None, "cleared rule remark keeps the empty // marker and HitPosition value is intact")
    n_before = raw.count("默认同 LightPosition")
    t.reload_ini(); app.update(); time.sleep(.2); app.update()
    iid = {k: i for i, k in t._item_keys.items()}
    raw2 = open(ip, encoding="utf-8-sig").read()
    check(t.tree.set(iid["HitPosition"], "remark") == "", "after reload the deliberately cleared HitPosition remark is NOT re-seeded")
    check(raw2.count("默认同 LightPosition") == n_before == 17, "no duplicate rule seeding after reloads (17 remaining other sections, not 18)")
    # clearing an ordinary row's remark leaves a // marker; re-adding works
    t.tree.selection_set(iid["ColumnWidth"]); t._on_select(); t.note_var.set(""); t.apply_note(); app.update(); time.sleep(.2); app.update()
    raw = open(ip, encoding="utf-8-sig").read()
    check(any(l.lstrip().startswith("ColumnWidth") and l.rstrip().endswith("//") for l in raw.splitlines()), "clearing ordinary row's remark leaves // marker")
    iid = {k: i for i, k in t._item_keys.items()}
    check(t.tree.set(iid["ColumnWidth"], "remark") == "", "ordinary row's Remark column is blank after clear")
    t.tree.selection_set(iid["ColumnWidth"]); t._on_select(); t.note_var.set("重新写备注"); t.apply_note(); app.update(); time.sleep(.2); app.update()
    raw = open(ip, encoding="utf-8-sig").read()
    check(any(l.lstrip().startswith("ColumnWidth") and l.rstrip().endswith("// 重新写备注") for l in raw.splitlines()), "can write a new remark to the same row after clearing")

    print("== 5. 不存在的参数行不能写备注、不伪造新行 ==")
    missing = next((k for k in t._item_keys.values() if sec.get(k) is None), None)
    if missing is not None:
        iid = {k: i for i, k in t._item_keys.items()}
        t.tree.selection_set(iid[missing]); t._on_select(); msgs.clear(); t.note_var.set("不该写入"); t.apply_note(); app.update()
        raw = open(ip, encoding="utf-8-sig").read()
        check(any(m[0] == "showinfo" for m in msgs) and not any(e.key.lower() == missing.lower() for e in t._section().entries) and "不该写入" not in raw, "remark on a parameter that has no ini line is refused with info and doesn't add a line (%s)" % missing)
    check(not [m for m in msgs if m[0] in ("showerror", "showwarning")], "all remark operations finish without error/warning dialogs")
    app.destroy(); print("\nFAILS:", len(fails))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails: print("  -", f)
if not fails: print("INI ROW REMARKS (INLINE //) TEST OK")
sys.exit(1 if fails else 0)
