# -*- coding: utf-8 -*-
"""Real Tk: outline controls follow and save the selected material only."""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path as _Path

from PIL import Image

D = str(_Path(__file__).resolve().parents[3])
R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import note_designer_ui as ndui

fails = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


def settle(app, seconds=.2):
    end = time.time() + seconds
    while time.time() < end:
        app.update(); time.sleep(.02)


def pure(im, rgb):
    data = im.convert("RGBA").tobytes(); out = 0
    for i in range(0, len(data), 4):
        r, g, b, a = data[i:i + 4]
        if a >= 200 and abs(r - rgb[0]) < 12 and abs(g - rgb[1]) < 12 and abs(b - rgb[2]) < 12:
            out += 1
    return out


tmp = tempfile.mkdtemp(prefix="outline-per-slot-ui-"); app = None
old_ask = ndui.simpledialog.askstring
msgs = []
for name in ("showinfo", "showwarning", "showerror"):
    setattr(sc.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)) or "ok")
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin")
    shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    st = sc.State(os.path.join(tmp, "state.json")); st.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, st, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x860+10+10"); settle(app, .7); app.notebook.select(app.tab_notes); settle(app, .35)
    ws = app.tab_notes; nt = ws.notes; d = ws.designer; tw = d.tw
    ws.show_designer(); settle(app)
    check(d.edit_palette_id is None, "new draft starts with no existing palette overwrite target")
    tw._note_select_cell("1"); settle(app)
    check(d.outline_pct.get() == "0" and d.outline_color == "#ffffff", "new draft starts with white / 0% outline on note 1")
    d.outline_pct.set("8"); d.outline_hex.set("#ff0000"); settle(app)
    check(d.outline_color == "#ff0000" and d._outline_drafts["1"] == {"color": "#ff0000", "pct": 8.0}, "note 1 gets red / 8%% outline draft: %r" % (d._outline_drafts["1"],))
    tw._note_select_cell("2"); settle(app)
    check(d.outline_pct.get() == "0" and d.outline_color == "#ffffff", "switching to note 2 shows its own untouched white / 0%% outline, not note 1's red")
    d.outline_pct.set("4"); d.outline_hex.set("#0000ff"); settle(app)
    tw._note_select_cell("S"); settle(app)
    check(d.outline_pct.get() == "0" and d.outline_color == "#ffffff", "switching to note S still shows white / 0%%")
    tw._note_select_cell("1H"); settle(app)
    check(d.outline_pct.get() == "0" and d.outline_color == "#ffffff", "switching to LN head 1H keeps its own default")
    d.outline_pct.set("6"); d.outline_hex.set("#00ff00"); settle(app)
    tw._note_select_cell("1"); settle(app)
    check(d.outline_pct.get() == "8" and d.outline_color == "#ff0000" and d.outline_hex.get() == "#ff0000", "switching back restores note 1's red / 8%% draft with Hex/HSL controls in sync")
    check(d._outline_drafts["2"] == {"color": "#0000ff", "pct": 4.0} and d._outline_drafts["1H"] == {"color": "#00ff00", "pct": 6.0} and d._outline_drafts["S"] == {"color": "#ffffff", "pct": 0.0}, "each material retained its own outline colour/width draft: %r" % (d._outline_drafts,))
    spec = d.preview_spec(); pal = spec["palette"]
    check(pal["outline_pcts"]["1"] == 8.0 and pal["outline_pcts"]["2"] == 4.0 and pal["outline_pcts"]["S"] == 0.0 and pal["outline_pcts"]["1H"] == 6.0, "shared live preview receives the per-material outline maps")
    im1 = ns.render_tap_image(spec["tap"], pal, "1", "tap"); im2 = ns.render_tap_image(spec["tap"], pal, "2", "tap"); ims = ns.render_tap_image(spec["tap"], pal, "S", "tap")
    check(pure(im1, (255, 0, 0)) > 100 and pure(im1, (0, 0, 255)) == 0, "live draft preview: only Tap 1 shows the red outline")
    check(pure(im2, (0, 0, 255)) > 100 and pure(im2, (255, 0, 0)) == 0, "live draft preview: Tap 2 shows its own blue outline, not Tap 1's red")
    check(pure(ims, (255, 0, 0)) == 0 and pure(ims, (0, 0, 255)) == 0 and pure(ims, (0, 255, 0)) == 0, "live draft preview: unselected Tap S stays without an outline")
    h1 = ns.render_tap_image(spec["tap"], pal, "1", "head")
    check(pure(h1, (0, 255, 0)) > 100 and pure(h1, (255, 0, 0)) == 0, "live draft preview: LN head 1H independently uses green, not Tap 1's red")
    ndui.simpledialog.askstring = lambda *a, **k: "Selective Outline"
    d.import_palette(); settle(app, .45)
    stored = next((p for p in ns.all_palettes(ns.load_state(skin)) if p["name"] == "Selective Outline"), None)
    check(stored is not None and stored["colors"] == {k: "#ffffffff" for k in ns.COLOR_KEYS}, "saving creates the named palette without changing the nine body colours")
    check(stored["outline_pcts"] == {"1": 8.0, "2": 4.0, "S": 0.0, "1H": 6.0, "2H": 0.0, "SH": 0.0, "1L": 0.0, "2L": 0.0, "SL": 0.0}, "saved palette stores nine independent widths: %r" % stored.get("outline_pcts"))
    check(stored["outlines"]["1"] == "#ff0000" and stored["outlines"]["2"] == "#0000ff" and stored["outlines"]["1H"] == "#00ff00" and stored["outlines"]["S"] == "#ffffff", "saved palette stores nine independent outline colours: %r" % stored.get("outlines"))
    check((stored["outline_pct"], stored["outline"]) == (8.0, "#ff0000"), "legacy top-level fields describe the current cell for older readers; per-slot maps drive rendering")
    ws.show_notes(); settle(app, .3)
    nt.fixed_id = None; nt.fixed_var.set(""); nt.tap_choice = ("shape", "Tap- bold"); nt.ln_choice = ("shape", "LN- nail")
    nt._select_palette(stored["id"]); settle(app, .45); cand = nt._candidate(); cp = cand["tap"]["palette"]
    check(cp.get("outline_pcts") == stored["outline_pcts"] and cp.get("outlines") == stored["outlines"], "preset-page candidate preview keeps the per-material outline maps after save")
    check(nt._palette_id_for_snapshot(cp) == stored["id"], "candidate palette is matched back to its saved library record using per-slot outlines")
    # Loading that palette into the editor must restore each cell's own settings in the existing in-place flow.
    ws.show_designer(); settle(app); d.load_palette(stored); settle(app)
    tw._note_select_cell("1"); settle(app)
    check(d.outline_pct.get() == "8" and d.outline_color == "#ff0000" and d.outline_hex.get() == "#ff0000", "loading saved palette selects its first cell with red / 8%% outline")
    tw._note_select_cell("2"); settle(app)
    check(d.outline_pct.get() == "4" and d.outline_color == "#0000ff", "switching after load restores note 2's blue / 4%% outline")
    tw._note_select_cell("S"); settle(app)
    check(d.outline_pct.get() == "0" and d.outline_color == "#ffffff", "switching after load restores note S's white / 0%% outline")
finally:
    ndui.simpledialog.askstring = old_ask
    if app is not None:
        app.destroy()
    shutil.rmtree(tmp, ignore_errors=True)
if msgs:
    print("UI messages:", msgs[:3])
for f in fails:
    print("  -", f)
if not fails:
    print("NOTE OUTLINE PER-SELECTED-MATERIAL TEST OK")
sys.exit(1 if fails else 0)
