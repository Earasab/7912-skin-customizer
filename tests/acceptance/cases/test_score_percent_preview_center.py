# -*- coding: utf-8 -*-
"""Real Tk: middle score-percent preview shows the accuracy digits centred on the target mania axis."""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path as _Path

D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)

def settle(app, seconds=.25):
    end = time.time() + seconds
    while time.time() < end:
        app.update(); time.sleep(.02)

tmp = tempfile.mkdtemp(prefix="percent-preview-center-"); app = None
try:
    set_lang("zh"); skin = os.path.join(tmp, "skin")
    shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    model = sc.SkinModel(os.path.join(skin, "Assets"))
    metrics = sc.score_percent_middle_metrics(skin, keys=4)
    assert metrics["width"] == 663 and abs(metrics["center_x"] - 326.0) < 1e-9 and metrics["aspect_label"] == "5:4", metrics
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")), ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    state = sc.State(os.path.join(tmp, "state.json")); state.save()
    app = sc.App(model, skin, state, os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("2400x1280+15+15"); settle(app, .9)
    app.aspect_var.set(metrics["aspect_label"]); app.preview_keys_var.set("7"); settle(app, .2)
    app.notebook.select(app.tab_tweaks); settle(app, .25)
    sp = app.tab_sp; sp.var.set("middle"); sp.target_keys_var.set("4"); settle(app, .7)
    preview = app._get_shared_preview(); canvas = preview.canvas
    image = preview.asset_overrides.get("score-percent")
    check(image is not None and image.size == (663, 50) and image.convert("RGBA").getchannel("A").getbbox() is None, "preview uses the fully transparent generated 663x50 middle draft over a 7K display")
    cw, ch = canvas.winfo_width(), canvas.winfo_height(); aspect = preview.aspect; margin = 20
    aw, ah = cw - 2 * margin, ch - 2 * margin
    if aw / ah > aspect:
        screen_h = ah; screen_w = ah * aspect
    else:
        screen_w = aw; screen_h = aw / aspect
    sx = (cw - screen_w) / 2; sy = (ch - screen_h) / 2; scale = screen_h / 480.0
    axis = sx + metrics["center_x"] * scale
    acc_y = sy + 60 / 1.6 * scale
    tagged = canvas.find_withtag("pick:score-0")
    acc_items = [i for i in tagged if abs(canvas.coords(i)[1] - acc_y) < .6]
    boxes = [canvas.bbox(i) for i in acc_items]
    check(len(acc_items) == len(preview.acc_text) and all(boxes), "found all rendered accuracy glyphs in the real Tk canvas: %r" % (len(acc_items),))
    left = min(b[0] for b in boxes); right = max(b[2] for b in boxes); center = (left + right) / 2.0
    delta = center - axis
    print("   canvas=%dx%d aspect=%s display_keys=%r target_keys=%r scale=%.3f panel_axis=%.2f acc_text=%r bbox=(%d..%d) center=%.2f delta=%+.2f px" % (cw, ch, preview.aspect_label, getattr(preview, "_keys", None), sp.get_target_keys(), scale, axis, preview.acc_text, left, right, center, delta))
    check(abs(delta) <= 1.5, "97.80 accuracy digits are centred on the target 4K playfield axis (tolerance 1.5 px): delta=%+.2f px" % delta)
    bar = canvas.find_withtag("pick:score-percent")
    if bar:
        bb = canvas.bbox(bar[0]); print("   transparent middle bar bbox=%r" % (bb,))
    # Original visible % stays on the ordinary right-aligned HUD path (no middle centering applied).
    sp.var.set("default"); settle(app, .7)
    default_img = preview.asset_overrides.get("score-percent")
    check(default_img is not None and default_img.size == (48, 50) and default_img.convert("RGBA").getchannel("A").getbbox() is not None, "default 48x50 visible percent icon remains on the ordinary right-anchored HUD path")
finally:
    if app is not None:
        app.destroy()
    shutil.rmtree(tmp, ignore_errors=True)
for f in fails:
    print("  -", f)
if fails:
    sys.exit(1)
print("SCORE PERCENT MIDDLE PREVIEW CENTERING OK")
