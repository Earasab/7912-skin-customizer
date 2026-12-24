# -*- coding: utf-8 -*-
"""Real Tk: with fixed artwork applied, Stage light swatches and skin.ini follow its Tap colours."""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path as _Path

D = str(_Path(__file__).resolve().parents[3])
R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns
from data import stage_light as sl
from data.ini_model import SkinIni

fails = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


def settle(app, seconds=.25):
    end = time.time() + seconds
    while time.time() < end:
        app.update(); time.sleep(.02)


tmp = tempfile.mkdtemp(prefix="stage-follows-fixed-ui-"); app = None
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin")
    shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    state_before = ns.load_state(skin); applied = state_before.get("applied") or {}
    fixed_ids = {f["id"] for f in ns.all_fixed_schemes(state_before)}
    fid = next((fid for fid in (applied.get("tap"), applied.get("ln")) if fid in fixed_ids), None)
    check(fid is not None, "copied live skin currently has fixed artwork applied: %r" % fid)
    expected = sl.colors_from_fixed_art(skin, fid)
    old_ini = sl.colors_from_active_ini(skin)
    check(expected is not None and (old_ini is None or expected != old_ini), "artwork-derived Tap colours exist and differ from stale legacy ini colours: expected=%r old=%r" % (expected, old_ini))
    check(sl.current_tap_colors(skin) == expected, "current_tap_colors follows applied fixed artwork instead of returning no palette")
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    stobj = sc.State(os.path.join(tmp, "state.json")); stobj.save()
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, stobj, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x860+10+10"); settle(app, .7); app.notebook.select(app.tab_tweaks); settle(app, .45)
    tw = app.tab_tweaks; nt = app.tab_notes.notes
    check(abs(float(tw._h_alpha.get()) - 75.0) < 1e-6 and all(abs(float(v["alpha"]) - 0.75) < 1e-6 for v in tw._tp["hit"].values()), "Mania Hit opacity controls default to 75%% for every hit type: %r" % tw._h_alpha.get())
    check(not sl.applied_colours_need_sync(skin), "opening Tweaks automatically replaces stale green ColourLight values with the applied artwork colours")
    check(tw._sl_colors == expected, "Tweaks stage-light block uses fixed-art Tap colours, not the old green palette: %r" % (tw._sl_colors,))
    wanted = {k: "note %s  #%02x%02x%02x" % ((k,) + tuple(expected[k])) for k in ("1", "2", "S")}
    shown = {k: str(tw._sl_swatches[k].cget("text")) for k in ("1", "2", "S")}
    check(shown == wanted, "left green swatches now show the new artwork colours: %r" % shown)
    check(tw._sl_swatches["2"].cget("bg") != tw._sl_swatches["S"].cget("bg") or expected["2"] == expected["S"], "distinct Tap types can show distinct new artwork colours")
    # Re-applying that special scheme must also write its colours into skin.ini for the real game stage light.
    check(nt.fixed_id == fid, "Notes tab still targets the applied fixed scheme")
    nt.apply_fixed(); settle(app, .8)
    ini = SkinIni.load(os.path.join(skin, "skin.ini"))
    from data import column_colors as cc
    mode4 = cc.mode_for_ini(ini); bad = []; sections = 0
    for sec in ini.mania_sections():
        k = int(sec.get("Keys") or 0)
        if not 1 <= k <= 18:
            continue
        sections += 1
        types = sc._column_colors(k, mode4)
        for i, typ in enumerate(types):
            got = sl._rgba(sec.get("ColourLight%d" % (i + 1)))[:3]
            if got != expected[str(typ)]:
                bad.append((k, i + 1, got, expected[str(typ)]))
    check(sections > 0 and not bad, "applying the fixed scheme writes its Tap artwork RGB to every active column: sections=%d bad=%r" % (sections, bad[:3]))
    check(tw._sl_colors == expected and {k: str(tw._sl_swatches[k].cget("text")) for k in ("1", "2", "S")} == wanted, "Tweaks swatches still match after automatic post-apply refresh")
finally:
    if app is not None:
        app.destroy()
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails:
    print("  -", f)
if not fails:
    print("STAGE LIGHT FOLLOWS FIXED ARTWORK TEST OK")
sys.exit(1 if fails else 0)
