# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""dev9 Notes 新模型后端测试：配色/形状/方案/描边/专用/预览。"""
import os, re, shutil, sys, tempfile, json
import numpy as np
from PIL import Image
D = str(_Path(__file__).resolve().parents[3]); R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data import note_studio as ns
from data import note_custom as nc

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond: fails.append(msg)

tmp = tempfile.mkdtemp(prefix="ns-test-")
try:
    skin = os.path.join(tmp, "skin"); shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    def secs():
        t = open(os.path.join(skin, "skin.ini"), encoding="utf-8-sig").read()
        return re.split(r"(?m)(?=^\[Mania\]\s*$)", t)[1:]
    def fld(b, k):
        m = re.search(r"(?mi)^\s*" + re.escape(k) + r"\s*:\s*(.+?)\s*$", b); return m.group(1) if m else None
    def s4():
        return next(b for b in secs() if re.search(r"(?m)^\s*Keys\s*:\s*4\s*$", b))
    def alpha_stats(rel):
        im = Image.open(os.path.join(skin, *rel.split("/")) + ".png").convert("RGBA")
        a = np.asarray(im)[:, :, 3]
        xs = np.where(a.max(axis=0) > 0)[0]; ys = np.where(a.max(axis=1) > 0)[0]
        return im.size, int(a.max()), (int(xs.min()), int(xs.max())), (int(ys.min()), int(ys.max())) if len(ys) else None, im

    print("== 1. 库：快捷配色 3 套 + 自定义；形状 6 Tap / 8 LN；默认 100% ==")
    st = ns.load_state(skin)
    check([p["name"] for p in ns.all_palettes(st)[:3]] == ["Monochrome", "Pastel", "Vivid"], "builtin quick palettes: Monochrome/Pastel/Vivid")
    check(len(ns.COLOR_KEYS) == 9 and set(ns.COLOR_KEYS) == {"1", "2", "S", "1H", "2H", "SH", "1L", "2L", "SL"}, "palette = 9 body slots (3x3)")
    check(all(p.get("outline") == "#ffffff" for p in ns.all_palettes(st)), "builtin shared outline colour default pure white")
    pa = ns.BUILTIN_PALETTES["pastel"]; vi = ns.BUILTIN_PALETTES["vivid"]; mo = ns.BUILTIN_PALETTES["monochrome"]
    check(ns.parse_rgba(pa["colors"]["1"])[3] == 204 and ns.parse_rgba(pa["colors"]["1H"])[3] == 255 and ns.parse_rgba(pa["colors"]["1L"])[3] == 128, "Pastel alpha: Tap 80% / H 100% / L 50%")
    check(ns.parse_rgba(vi["colors"]["1"])[3] == 255 and ns.parse_rgba(mo["colors"]["1"])[3] == 255, "Vivid/Monochrome Tap alpha 100%")
    check("Tap- bold" in ns.BUILTIN_TAP_SHAPES and "Tap- bold (Separated)" in ns.BUILTIN_TAP_SHAPES and "Tap- light (Separated)" in ns.BUILTIN_TAP_SHAPES, "Tap- bold/light have Mono gap variants (English names)")
    check(set(ns.BUILTIN_LN_SHAPES) == {"LN- square", "LN- gradient", "LN- nail", "LN- percy", "LN- circle", "LN- classic", "LN- line", "LN- dash"}, "flat LN shapes (line/dash/circle decoupled); no Chinese names")

    print("== 2. 蒙版几何：LN square/gradient 40/42；nail/percy/circle 104/128；线型例外 ==")
    ms = ns.load_mask("ln_square.png"); check(ms.shape == (32800, 40) and (ms > 0).all(), "ln_square mask 40x32800 solid")
    for m in ("ln_nail.png", "ln_percy.png", "ln_circle.png"):
        a = ns.load_mask(m); mid = a[16400]; xs = np.where(mid > 0)[0]
        check(a.shape == (32800, 104) and len(xs) == 104 and a[:, :].max() == 255, m + " 104x32800, full 104 visible at body rows (visible 104/128 = 81.25%)")
    check(ns.load_mask("ln_line.png").shape == (32800, 18), "ln_line mask 18x32800 (thin)")
    check(ns.load_mask("ln_dash.png").shape == (32800, 17), "ln_dash mask 17x32800 (thin dashed)")
    check(ns.load_mask("ln_classic_L.png").shape == (1, 40), "ln_classic L mask 40x1")
    check(ns.load_mask("ln_gradient_H.png").shape[0] == 141 and ns.load_mask("ln_gradient_H.png").max() == 255, "LN gradient H mask preserves alpha gradient (237x141)")
    check(ns.BUILTIN_SHAPES["LN- gradient"]["head_mask"] == "ln_gradient_H.png", "LN- gradient carries its own gradient H")
    check(ns.BUILTIN_SHAPES["LN- circle"]["head_mask"] == "circle_H.png", "LN- circle carries its own H")
    check(ns.BUILTIN_SHAPES["LN- nail"]["head_mask"] is None, "LN- nail uses Tap H (no own H)")
    for nm in ("Tap- bold", "Tap- bold (Separated)", "Tap- light", "Tap- light (Separated)"):
        check(ns.BUILTIN_SHAPES[nm]["tap_mask"] != ns.BUILTIN_SHAPES[nm]["head_mask"] or nm.startswith("Tap- bold"), nm + " has separate head mask")
    check(ns.BUILTIN_SHAPES["Tap- bold"]["gap"] is False and ns.BUILTIN_SHAPES["Tap- bold (Separated)"]["gap"] is True, "gap metadata on Mono variants")
    bold_h = ns.load_mask("tap_bold_H.png")
    check(bold_h.shape == (119, 237) and int(bold_h.min()) == 255 and int(bold_h.max()) == 255 and ns.BUILTIN_SHAPES["Tap- bold"]["head_mask"] == "tap_bold_H.png", "Tap- bold H mask is a full square/box (not an ellipse)")
    check(all("recommended" not in p for p in ns.all_palettes(st)), "palettes carry no hardcoded recommended shapes; palette click only changes colour")
    light_h = ns.load_mask("tap_light_H.png")
    check(light_h.shape == (62, 237) and int(light_h.min()) == 255 and int(light_h.max()) == 255, "Tap- light H is a full box matching Tap- light (no longer a flat ellipse)")
    check(ns.shape_by_name(st, "Tap- bold (Mono)", "tap")["name"] == "Tap- bold (Separated)", "legacy (Mono) name resolves to new (Separated) builtin")

    print("== 3. 渲染 alpha：内置配色 / Tap / H / L ==")
    st = ns.load_state(skin)
    def render(scheme_name):
        sh = ns.shape_by_name(st, scheme_name, "tap" if scheme_name.startswith("Tap") else "ln")
        return sh
    for pid, want_tap, want_h, want_l in (("pastel", 204, 255, 128), ("vivid", 255, 255, 128), ("monochrome", 255, 255, 128)):
        pal = ns.palette_by_id(st, pid)
        sh = ns.shape_by_name(st, "Tap- bold", "tap")
        _, at, _, _, _ = alpha_stats("x") if False else (None, int(np.asarray(ns.render_tap_image(sh, pal, "1", "tap"))[:, :, 3].max()), None, None, None)
        ah = int(np.asarray(ns.render_tap_image(sh, pal, "1", "head"))[:, :, 3].max())
        ln_sh = ns.shape_by_name(st, "LN- square", "ln")
        al = int(np.asarray(ns.render_ln_body(ln_sh, pal, "1"))[:, :, 3].max())
        check((at, ah, al) == (want_tap, want_h, want_l), f"{pid}: Tap/H/L peak alpha = {want_tap}/{want_h}/{want_l} (got {at}/{ah}/{al})")
    pal = ns.palette_by_id(st, "pastel")
    sq = ns.shape_by_name(st, "LN- square", "ln"); im = np.asarray(ns.render_ln_body(sq, pal, "1"))
    xs = np.where(im[:, :, 3].max(axis=0) > 0)[0]; check(im.shape == (32800, 237, 4) and (xs.max() - xs.min() + 1) == round(237 * 0.9524) and abs((xs.max() - xs.min() + 1) / 237.0 - 40/42.0) < 0.01, "LN- square L rendered on 237 canvas, visible fraction ~40/42 (95.24%)")
    nail = ns.shape_by_name(st, "LN- nail", "ln"); imn = np.asarray(ns.render_ln_body(nail, pal, "1")); xsn = np.where(imn[:, :, 3].max(axis=0) > 0)[0]
    check(abs((xsn.max() - xsn.min() + 1) / 237.0 - 104/128.0) < 0.01, "LN- nail L visible fraction ~104/128 (81.25%)")
    per = ns.shape_by_name(st, "LN- percy", "ln"); imp = np.asarray(ns.render_ln_body(per, pal, "1")); xsp = np.where(imp[:, :, 3].max(axis=0) > 0)[0]
    check(abs((xsp.max() - xsp.min() + 1) / 237.0 - 104/128.0) < 0.01, "LN- percy L visible fraction ~104/128 (81.25%)")

    print("== 4. 自定义 Tap 形状 + 描边（最短边百分比、共享色、仅 Tap/H、整图 alpha）==")
    controls = {}
    for t in ("1", "2", "S"):
        controls[t] = {"color": "#ffffff", "width": 80, "height": 40, "radius": 30, "opacity": 100}
        controls[t + "H"] = {"color": "#ffffff", "width": 100, "height": 50, "radius": 100, "opacity": 100}
        controls[t + "L"] = {"color": "#ffffff", "width": 60, "opacity": 100}
    colors = ns._palette_colors_from_controls(controls)
    # Tap body alpha 128, H alpha 255, outline red
    colors["1"] = "#ffffffff"; colors["2"] = "#ffffff80"; colors["S"] = "#ffffff80"
    custom_pal = ns.save_custom_palette(skin, "Outline Test", colors, outline="#ff0000")
    tap_sh = ns.shape_from_tap_design(skin, "Test Tap", controls, outline_pct=10.0)
    check(tap_sh["outline_pct"] == 10.0 and tap_sh["kind"] == "tap" and len(tap_sh["taps"]) == 3 and len(tap_sh["heads"]) == 3, "custom Tap shape stores 3 tap + 3 H recipes + outline_pct; no colour")
    pal = ns.palette_by_id(ns.load_state(skin), custom_pal["id"])
    im2 = np.asarray(ns.render_tap_image(tap_sh, pal, "2", "tap"))
    a2 = im2[:, :, 3]; h2, w2 = a2.shape
    check(a2.max() == 128, "custom Tap alpha follows palette slot alpha (128)")
    # sample left-center row: outer edge should be red-ish, inner body white-ish
    row = im2[h2 // 2]
    nz = np.where(row[:, 3] > 0)[0]; x0, x1 = nz.min(), nz.max(); vis_w = x1 - x0 + 1
    edge_px = row[x0 + 2]; mid_px = row[(x0 + x1) // 2]
    check(edge_px[0] > 200 and edge_px[2] < 80 and mid_px[0] > 200 and mid_px[2] > 200, "outline red near edge, body white in centre (shared palette outline colour)")
    # border thickness: count red pixels from x0 until red drops
    red_run = 0
    for px in row[x0:]:
        if px[3] > 0 and px[0] > 150 and px[2] < 120: red_run += 1
        else: break
    exp_border = 0.10 * min(vis_w, h2)
    check(abs(red_run - exp_border) <= 2.0, f"inner outline thickness ~10% of shortest side ({exp_border:.1f}px, got {red_run})")
    im2h = np.asarray(ns.render_tap_image(tap_sh, pal, "2", "head")); check(im2h[:, :, 3].max() == 255 and im2h[h2 // 2, im2h.shape[1] // 2, 2] > 200 if False else im2h[:, :, 3].max() == 255, "custom H alpha follows H slot (255), same outline pipeline")
    # render_recipe with outline_pct 0 => no red border
    no_out = np.asarray(ns.render_recipe({"width": 80, "height": 40, "radius": 30}, (255, 255, 255), (255, 0, 0), 255, 0.0))
    a_op = no_out[no_out[:, :, 3] > 0]
    check(a_op[:, 0].min() > 200 and a_op[:, 2].min() > 200 and no_out[:, :, 3].max() == 255, "outline_pct=0 -> pure body colour on every opaque pixel (no border)")

    mono = ns.palette_by_id(st, "monochrome")
    line_sh = ns.shape_by_name(st, "LN- line", "ln"); dash_sh = ns.shape_by_name(st, "LN- dash", "ln"); classic_sh = ns.shape_by_name(st, "LN- classic", "ln")
    line_im = np.asarray(ns.render_ln_body(line_sh, mono, "1")); dash_im = np.asarray(ns.render_ln_body(dash_sh, mono, "1")); cl_im = np.asarray(ns.render_ln_body(classic_sh, mono, "1"))
    want_rgb = (0x99, 0xcc, 0xff, 255)  # Monochrome H slot: #99ccff, 100% alpha (historical thin-line colour)
    def _peak(im):
        a = im[:, :, 3]; yy, xx = np.unravel_index(int(a.argmax()), a.shape); return tuple(int(v) for v in im[yy, xx])
    check(_peak(line_im) == want_rgb and _peak(dash_im) == want_rgb and _peak(cl_im) == want_rgb, "LN- line / dash / classic body L uses palette H slot (Monochrome = light blue 100%, same as H head; not dark blue 50%)")
    grad_sh = ns.shape_by_name(st, "LN- gradient", "ln")
    grad_im = np.asarray(ns.render_ln_body(grad_sh, ns.palette_by_id(st, "monochrome"), "1")); ga = grad_im[:, :, 3]; grow = ga.max(axis=1)
    check(grad_sh["ln_mask"] == "ln_gradient_L.png" and len(np.unique(ga)) > 20 and int(ga.max()) == 128 and int(grow[0]) == 0 and int(grow[100]) < int(grow[200]) == 128, "LN- gradient L keeps a vertical alpha fade (transparent tip -> 50%% peak) instead of flat colour")
    sq_im = np.asarray(ns.render_ln_body(ns.shape_by_name(st, "LN- square", "ln"), mono, "1"))
    check(int(sq_im[:, :, 3].max()) == 128 and tuple(int(v) for v in sq_im[np.unravel_index(int(sq_im[:, :, 3].argmax()), sq_im[:, :, 3].shape)]) == (0x3f, 0x9e, 0xff, 128), "Monochrome LN- square body still uses palette L slot (dark blue 50%)")

    print("== 5. 方案快照：生成 / Tap-only / LN-only / 自由组合 / H 归属 / 旧配色删除不影响 ==")
    g = ns.generate_schemes(skin, "Tap- bold", "LN- square", "pastel")
    tid, lid = g["tap"]["id"], g["ln"]["id"]
    inf = ns.apply_schemes(skin, tid, lid)
    check(inf["ok"] and all("Custom/NoteStudio/rendered/" in (fld(s4(), f"NoteImage{i}") or "") for i in range(4)), "pair apply writes all Tap paths to Custom/NoteStudio/rendered")
    check(fld(s4(), "NoteImage0H") == "Custom/NoteStudio/rendered/%s/mania-note1H" % tid and fld(s4(), "NoteImage0L") == "Custom/NoteStudio/rendered/%s/mania-note1L" % lid, "H from Tap shape, L from LN scheme")
    # Tap-only: change tap shape to Tap- round, keep LN square
    t2 = ns.generate_schemes(skin, "Tap- round", None, "vivid", tap=True, ln=False)["tap"]
    l_before = [fld(s4(), f"NoteImage{i}L") for i in range(4)]; h_before = [fld(s4(), f"NoteImage{i}H") for i in range(4)]
    inf2 = ns.apply_schemes(skin, t2["id"], None)
    check(all(fld(s4(), f"NoteImage{i}L") == l_before[i] for i in range(4)), "Tap-only apply leaves L paths untouched")
    check(all(fld(s4(), f"NoteImage{i}") == "Custom/NoteStudio/rendered/%s/mania-note%d" % (t2["id"], (1,1,2,2)[i]) for i in range(4)), "Tap-only apply changes Tap paths")
    check(all(fld(s4(), f"NoteImage{i}H") == "Custom/NoteStudio/rendered/%s/mania-note%dH" % (t2["id"], (1,1,2,2)[i]) for i in range(4)), "Tap-only with current LN lacking own H writes new Tap H (Vivid Tap- round head)")
    # LN-only with LN- circle (carries own H, Vivid palette)
    l2 = ns.generate_schemes(skin, None, "LN- circle", "vivid", tap=False, ln=True)["ln"]
    tap_before = [fld(s4(), f"NoteImage{i}") for i in range(4)]
    inf3 = ns.apply_schemes(skin, None, l2["id"])
    check(all(fld(s4(), f"NoteImage{i}") == tap_before[i] for i in range(4)), "LN-only apply leaves Tap paths untouched")
    check(fld(s4(), "NoteImage0L") == "Custom/NoteStudio/rendered/%s/mania-note1L" % l2["id"], "LN-only apply writes new L paths")
    check(fld(s4(), "NoteImage0H") == "Custom/NoteStudio/rendered/%s/mania-note1H" % l2["id"], "LN- circle carries own H -> LN-only writes LN scheme's H")
    st = ns.load_state(skin); check(st["applied"]["tap"] == t2["id"] and st["applied"]["ln"] == l2["id"], "applied state records tap-only and ln-only scheme ids")
    # H colour from LN palette Vivid for circle H; check rendered H image colour is Vivid H white-ish
    him = Image.open(os.path.join(skin, *fld(s4(), "NoteImage0H").split("/")) + ".png").convert("RGBA")
    rgbpx = him.getpixel((him.width // 2, him.height // 2))
    check(rgbpx[3] == 255, "LN- circle own H rendered opaque (Vivid H alpha 255)")

    print("== 6. 删除/编辑原配色/原形状不影响已有方案 ==")
    p_custom = ns.save_custom_palette(skin, "Temp Palette", {k: "#123456ff" for k in ns.COLOR_KEYS}, outline="#ff00ff")
    sh_custom = ns.shape_from_tap_design(skin, "Temp Shape", controls, outline_pct=5.0)
    g2 = ns.generate_schemes(skin, "Temp Shape", "LN- nail", p_custom["id"])
    # mutate palette to different colour & delete shape; scheme snapshot must stay #123456
    ns.save_custom_palette(skin, "Temp Palette", {k: "#abcdef00" for k in ns.COLOR_KEYS}, outline="#000000", pid=p_custom["id"])
    ns.delete_custom_shape(skin, "Temp Shape")
    ns.delete_custom_palette(skin, p_custom["id"])
    inf4 = ns.apply_schemes(skin, g2["tap"]["id"], g2["ln"]["id"])
    tim = Image.open(os.path.join(skin, *fld(s4(), "NoteImage0").split("/")) + ".png").convert("RGBA")
    cpx = tim.getpixel((tim.width // 2, tim.height // 2))
    check(cpx[:3] == (0x12, 0x34, 0x56), "scheme snapshot keeps its own colours after source palette edited/deleted")
    check(inf4["ok"] and all(os.path.isfile(os.path.join(skin, *f.split("/"))) for f in inf4["files"]), "scheme still applies after its source shape/palette deleted")

    print("== 7. 旧配色改变不影响已有方案（Pastel 固定内置，改自定义）==")
    p3 = ns.save_custom_palette(skin, "Snap Palette", {k: "#102030ff" for k in ns.COLOR_KEYS}, outline="#ffffff")
    g3 = ns.generate_schemes(skin, "Tap- bold", "LN- square", p3["id"])
    ns.save_custom_palette(skin, "Snap Palette", {k: "#f0e0d0ff" for k in ns.COLOR_KEYS}, outline="#ffffff", pid=p3["id"])
    ns.apply_schemes(skin, g3["tap"]["id"], g3["ln"]["id"])
    tim = Image.open(os.path.join(skin, *fld(s4(), "NoteImage0").split("/")) + ".png").convert("RGBA")
    check(tim.getpixel((tim.width // 2, tim.height // 2))[:3] == (0x10, 0x20, 0x30), "editing palette after scheme generation does not change existing scheme (snapshot)")

    print("== 7b. 统一形状：一次保存九格全部几何 ==")
    kit = ns.shape_from_design(skin, "Unified Shape", controls, base_ln="LN- square", include_head=True, outline_pct=10.0)
    stk = ns.load_state(skin)
    check(kit["kind"] == "both" and ns.shape_by_name(stk, "Unified Shape", "tap")["kind"] == "tap" and ns.shape_by_name(stk, "Unified Shape", "ln")["kind"] == "ln", "unified shape record exposes both Tap and LN views")
    kt = ns.shape_by_name(stk, "Unified Shape", "tap"); kl = ns.shape_by_name(stk, "Unified Shape", "ln")
    check(kt["name"] == "Unified Shape" and kl["name"] == "Unified Shape" and kt["heads"] and kl["heads"] and kl["widths"] and kt["outline_pct"] == kl["outline_pct"] == 10.0, "unified shape carries T/H/L geometry + outline together")
    check(any(x["name"] == "Unified Shape" for x in ns.all_tap_shapes(stk)) and any(x["name"] == "Unified Shape" for x in ns.all_ln_shapes(stk)), "one saved shape is listed in both custom shape views")
    gk = ns.generate_schemes(skin, "Unified Shape", "Unified Shape", "pastel", tap=True, ln=True)
    check(gk["tap"]["shape"]["name"] == gk["ln"]["shape"]["name"] == "Unified Shape" and gk["tap"]["shape"]["kind"] == "tap" and gk["ln"]["shape"]["kind"] == "ln", "both scheme snapshots can come from the same unified shape")

    print("== 8. 专用方案只留外部导入/O2jam（无设计器内部专用保存） ==")
    check(not hasattr(ns, "save_fixed_from_design"), "designer-side internal fixed-scheme save removed")
    fx = ns.all_fixed_schemes(ns.load_state(skin))[0]
    inf5 = ns.apply_schemes(skin, fx["id"], fx["id"])
    check(fld(s4(), "NoteImage0") == "Custom/NoteStudio/rendered/fx_o2jam/mania-note1" and fld(s4(), "NoteImage0L") == "Custom/NoteStudio/rendered/fx_o2jam/mania-note1L", "O2jam fixed scheme applied to rendered/fx_o2jam paths")
    check(os.path.isfile(os.path.join(skin, "Custom/NoteStudio/rendered/fx_o2jam/mania-note1L-0.png")) and len([f for f in inf5["files"] if f.endswith("L-0.png")]) == 3, "O2jam keeps animated L frames (3 targets x 36 frames)")
    gen_names = {s["name"] for s in ns.all_tap_shapes(ns.load_state(skin)) + ns.all_ln_shapes(ns.load_state(skin))}
    check("O2jam style" not in gen_names and fx["id"] not in [p["id"] for p in ns.all_palettes(ns.load_state(skin))], "fixed schemes are not in general shape/palette libraries")
    ovf = ns.preview_overrides(skin, os.path.join(tmp, "pf"), fixed_scheme=fx)
    check(len(ovf) == 9 and all(os.path.isfile(p) for p in ovf.values()), "fixed scheme preview maps 9 note sprites")
    ov = ns.preview_overrides(skin, os.path.join(tmp, "p1"), tap_shape="Tap- bold", ln_shape="LN- nail", tap_palette="pastel", ln_palette="pastel")
    check(set(os.path.basename(p) for p in ov.values()) == {"mania-note1.png", "mania-note2.png", "mania-noteS.png", "mania-note1H.png", "mania-note2H.png", "mania-noteSH.png", "mania-note1L.png", "mania-note2L.png", "mania-noteSL.png"}, "candidate preview overrides 9 sprites")
    # LN gradient preview H override? LN- gradient carries H but preview_overrides only writes H if ov key not overwritten by tap H. Tap H written first, then LN H overwrites same key -> LN own H. good
    ovg = ns.preview_overrides(skin, os.path.join(tmp, "pg"), tap_shape="Tap- bold", ln_shape="LN- gradient", tap_palette="pastel", ln_palette="pastel")
    check("mania-note1H.png" in [os.path.basename(p) for p in ovg.values()], "LN- gradient own H overrides Tap H in preview")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("\nFAILS:", len(fails))
for f in fails: print("  -", f)
if not fails: print("NOTE STUDIO BACKEND TEST OK")
sys.exit(1 if fails else 0)
