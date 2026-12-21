# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""预览性能优化验证：仅预览的 LN 身体临时图裁成顶部/底部 8192 行，
仍按虚拟全高 32800 计算；与完整图合成的结果像素一致；正式应用仍输出 237×32800。"""
import os
import shutil
import sys
import tempfile
import time

from PIL import Image, ImageChops

D = str(_Path(__file__).resolve().parents[3])
R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data import note_studio as ns

fails = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


tmp = tempfile.mkdtemp(prefix="notes-slice-test-")
app = None
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin")
    shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    state = sc.State(os.path.join(tmp, "state.json"))
    state.save()
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")),
                 ("presets_dir", os.path.join(D, "presets")), ("language", "zh")):
        settings.set(k, v)
    app = sc.App(sc.SkinModel(os.path.join(skin, "Assets")), skin, state,
                 os.path.join(tmp, "backup"), settings, os.path.join(D, "presets"))
    app.geometry("1280x900+20+10")
    app.update()
    app.notebook.select(app.tab_notes)
    app.update()
    time.sleep(0.5)
    app.update()
    ws = app.tab_notes
    nt = ws.notes
    check(nt._ln_preview_clip() == ("top", ns.LN_PREVIEW_SLICE_ROWS),
          "default NoteBodyStyle=1 uses top preview slice")
    t0 = time.perf_counter()
    nt.refresh_preview()
    app.update()
    print("  first preset preview after slice: %.3fs" % (time.perf_counter() - t0))
    ov = list(nt._preview_cache.values())[-1]
    l1 = ov["mania-note1L"]
    im = Image.open(l1)
    check(os.path.basename(l1) == "mania-note1L.__pvslice_top_32800.png", "preview override filename carries slice marker")
    check(im.size == (237, ns.LN_PREVIEW_SLICE_ROWS), "preview L file is trimmed to 8192 rows (was 32800): %r" % (im.size,))
    legacy_probe = sc.SkinPreview(ws.preview_canvas, None, skin, show_default=False)
    pim = legacy_probe._open_img_or_none(l1)
    check(getattr(pim, "_skin_full_height", None) == 32800 and getattr(pim, "_skin_preview_slice", None) == "top",
          "preview renderer sees virtual full height 32800 and top slice orientation")
    cand = nt._candidate()
    ln = cand["ln"]
    full_im = ns.render_ln_body(ln["shape"], ln["palette"], "1")
    full_path = os.path.join(tmp, "fullL.png")
    full_im.save(full_path)
    check(full_im.size == (237, 32800), "full LN body renderer remains 237x32800")
    for style, sliced_path in ((1, l1),):
        legacy_probe.clear_img_cache()
        a, _ = legacy_probe._build_hold_body(full_path, style, 60.0, 288.0, 33.0, 1.2, (255, 255, 255, 255))
        legacy_probe.clear_img_cache()
        b, _ = legacy_probe._build_hold_body(sliced_path, style, 60.0, 288.0, 33.0, 1.2, (255, 255, 255, 255))
        check(a.tobytes() == b.tobytes(), "style 1: synthesized hold body from full vs top-sliced preview is bit-identical")
    clipdir = os.path.join(tmp, "clip2")
    o2 = ns.preview_overrides(skin, clipdir, tap_scheme=cand.get("tap"), ln_scheme=ln,
                              ln_body_clip=("bottom", ns.LN_PREVIEW_SLICE_ROWS),
                              tap_palette=ln["palette"], ln_palette=ln["palette"])
    bpath = o2["mania-note1L"]
    check(os.path.basename(bpath) == "mania-note1L.__pvslice_bottom_32800.png" and Image.open(bpath).size == (237, 8192),
          "style 2 bottom-slice preview file generated")
    legacy_probe.clear_img_cache()
    a, _ = legacy_probe._build_hold_body(full_path, 2, 60.0, 288.0, 33.0, 1.2, (255, 255, 255, 255))
    legacy_probe.clear_img_cache()
    b, _ = legacy_probe._build_hold_body(bpath, 2, 60.0, 288.0, 33.0, 1.2, (255, 255, 255, 255))
    check(a.tobytes() == b.tobytes(), "style 2: synthesized hold body from full vs bottom-sliced preview is bit-identical")
    # Designer new-spec refresh should be noticeably trimmed:
    ws.show_designer()
    app.update()
    time.sleep(0.3)
    app.update()
    d = ws.designer
    nt.refresh_designer_preview(d)
    app.update()
    times = []
    for val in (95.0, 90.0, 85.0):
        d.tw._n_opacity.set(val)
        t0 = time.perf_counter()
        nt.refresh_designer_preview(d)
        app.update()
        times.append(time.perf_counter() - t0)
    print("  designer new-spec refreshes: %s" % ["%.3fs" % x for x in times])
    check(max(times) < 1.25, "real Stable draft rebuilds stay within the measured interactive bound (<1.25s each; includes projecting the full skin and reloading upstream assets)")
    # Actual game-facing apply path still renders full 32800 rows:
    ns.apply_shape_choice(skin, "Tap- circle", "LN- square", fallback_palette_id="pastel")
    st2 = ns.load_state(skin)
    f = next(x for x in st2["applied"]["files"] if x.endswith("mania-note1L.png"))
    check(Image.open(os.path.join(skin, f)).size == (237, 32800),
          "real Apply shape still writes full-size 237x32800 L image")
finally:
    try:
        if app is not None:
            app.destroy()
    except Exception:
        pass
    shutil.rmtree(tmp, ignore_errors=True)

print("\nFAILS:", len(fails))
for f in fails:
    print(" -", f)
if fails:
    sys.exit(1)
print("NOTES PREVIEW SLICE TEST OK")
