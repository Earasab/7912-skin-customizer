# -*- coding: utf-8 -*-
from pathlib import Path as _Path
"""middle 百分比：stable 窗口/全屏比例 + mania 面板中轴 动态生成透明长条。"""
import os
import re
import shutil
import sys
import tempfile
import time

from PIL import Image

D = str(_Path(__file__).resolve().parents[3])
R = str(_Path(__file__).resolve().parents[4])
sys.path.insert(0, D)
import skin_customizer as sc
from data.i18n import set_lang
from data.ini_model import SkinIni

fails = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


tmp = tempfile.mkdtemp(prefix="score-middle-test-")
app = None
try:
    set_lang("zh")
    skin = os.path.join(tmp, "skin")
    shutil.copytree(R, skin, ignore=shutil.ignore_patterns("7912 Skin Customizer"))
    model = sc.SkinModel(os.path.join(skin, "Assets"))
    mid = next(s for s in model.score_percent if s["name"] == "middle")
    win_cfg = os.path.join(tmp, "osu!.Tester.cfg")
    with open(win_cfg, "w", encoding="utf-8") as f:
        f.write("Fullscreen = 0\nWidth = 1280\nHeight = 1024\n"
                "WidthFullscreen = 1600\nHeightFullscreen = 1200\n"
                "token = should_never_be_needed\n")

    print("== 1. 官方字体宽度 + HUD 公式 ==")
    ini = SkinIni.load(os.path.join(skin, "skin.ini"))
    dw = sc._stable_accuracy_logical_width(skin, ini)
    check(abs(dw - 162.0) < 0.01, "reference four-digit 96.38 uses actual @2x score font logical widths (9=36.5, 6=36, 3=34, 8=35.5, dot=20, overlap=0): %r" % dw)
    c = sc._mania_centerline_info(ini, 4)
    check(c["center"] == 326.0 and c["left"] == 178.0 and c["right"] == 474.0,
          "fixed-playfield 4K playfield centre from skin.ini: %r" % c)
    cfg916 = os.path.join(tmp, "cfg169.cfg")
    with open(cfg916, "w", encoding="utf-8") as f:
        f.write("Fullscreen = 0\nWidth = 1280\nHeight = 720\n")
    m169 = sc.score_percent_middle_metrics(skin, 4, cfg916)
    check(m169["width"] == 1366, "16:9, 4K, fixed-playfield centre -> 1366px for four-digit baseline: %r" % m169["width"])
    mwin = sc.score_percent_middle_metrics(skin, 4, win_cfg)
    check((mwin["mode"], mwin["aspect_label"], mwin["width"], mwin["at2x_width"]) == ("windowed", "5:4", 663, 1326),
          "active windowed cfg 1280x1024 (5:4) -> 663x50 / 1326x100: %r" % {k: mwin[k] for k in ("mode", "aspect_label", "width", "at2x_width")})
    fs_cfg = os.path.join(tmp, "osu!.Tester.fs.cfg")
    with open(fs_cfg, "w", encoding="utf-8") as f:
        f.write("Fullscreen = 1\nWidth = 1280\nHeight = 1024\n"
                "WidthFullscreen = 1600\nHeightFullscreen = 1200\n")
    mfs = sc.score_percent_middle_metrics(skin, 4, fs_cfg)
    check((mfs["mode"], mfs["resolved_width"], mfs["resolved_height"], mfs["aspect_label"], mfs["width"]) ==
          ("fullscreen", 1600, 1200, "4:3", 774),
          "active fullscreen cfg 1600x1200 (4:3) -> 774px using WidthFullscreen/HeightFullscreen: %r" % {k: mfs[k] for k in ("mode", "aspect_label", "width")})
    check(mwin["width"] != mfs["width"], "windowed and fullscreen produce different widths from their running aspect")

    print("== 2. fixed lane / fixed playground 面板中轴 ==")
    sec4 = ini.mania_for(4)
    sec4.set("ColumnStart", "85")
    sec4.set("ColumnWidth", "57,57,57,57")
    sec7 = ini.mania_for(7)
    sec7.set("ColumnStart", "85")
    sec7.set("ColumnWidth", ",".join(["57"] * 7))
    ini.save(os.path.join(skin, "skin.ini"))
    mlane = sc.score_percent_middle_metrics(skin, 4, win_cfg)
    check(mlane["center_x"] == 199.0 and mlane["center_left"] == 85.0 and mlane["center_right"] == 313.0,
          "Fixed Lane 4K (ColumnStart 85, 4x57) -> playfield centre x=199.0, not 326: %r" % mlane["center_x"])
    check(mlane["width"] > 1000 and mlane["width"] != mwin["width"],
          "Fixed Lane moves the generated bar width away from fixed-playfield width: %r vs %r" % (mlane["width"], mwin["width"]))
    mlane7 = sc.score_percent_middle_metrics(skin, 7, win_cfg)
    check(abs(mlane7["center_x"] - 284.5) < 0.01 and mlane7["width"] != mlane["width"],
          "target 7K follows the 7K section (fixed-lane centre 284.5) and yields its own width: center=%r width=%r" % (mlane7["center_x"], mlane7["width"]))
    lane_ini = os.path.join(tmp, "fixed_lane.ini")
    shutil.copy2(os.path.join(skin, "skin.ini"), lane_ini)
    # restore fixed-playfield root for UI/apply checks
    shutil.copy2(os.path.join(R, "skin.ini"), os.path.join(skin, "skin.ini"))

    print("== 3. PNG 生成 / 透明 / dry-run / 动态识别 ==")
    old_bytes = open(os.path.join(skin, "score-percent.png"), "rb").read()
    dry = sc.apply_score_percent(skin, mid, dry_run=True, keys=4, stable_config=win_cfg)
    check(dry["width"] == 663 and dry["written"] == ["score-percent.png", "score-percent@2x.png"],
          "dry-run reports both generated files without touching root")
    check(open(os.path.join(skin, "score-percent.png"), "rb").read() == old_bytes, "dry-run leaves old score-percent.png untouched")
    info = sc.apply_score_percent(skin, mid, dry_run=False, keys=4, stable_config=win_cfg)
    for fn, exp in (("score-percent.png", (663, 50)), ("score-percent@2x.png", (1326, 100))):
        p = os.path.join(skin, fn)
        im = Image.open(p)
        check(im.size == exp and im.mode == "RGBA" and im.getchannel("A").getbbox() is None,
              "generated %s is %s RGBA and fully transparent" % (fn, exp))
    check(sc.detect_applied_score_percent(skin, model) == "middle",
          "detect_applied_score_percent recognises dynamically generated transparent middle by pixels, not old hash")
    default_variant = next(s for s in model.score_percent if s["name"] == "default")
    dinfo = sc.apply_score_percent(skin, default_variant, keys=4, stable_config=win_cfg)
    check(not dinfo.get("generated") and Image.open(os.path.join(skin, "score-percent.png")).size == (48, 50),
          "default variant still copies the original 48x50 icon (untouched behaviour)")
    check(sc.detect_applied_score_percent(skin, model) == "default", "detect_applied recognises default after copy")

    print("== 4. 预设保存/编辑/应用带目标键数，并在 ini 恢复后动态生成 ==")
    presets = os.path.join(tmp, "presets")
    os.makedirs(presets)
    meta = sc.save_preset(presets, "Mid4", None, None, "middle", None, None,
                          score_percent_keys=7)
    loaded = sc.load_presets(presets)[0]
    check(loaded.get("score_percent_keys") == 7, "save_preset persists score_percent_keys")
    edited = sc.edit_preset(presets, meta["id"], "Mid4", "", None, "remove", None,
                            "middle", None, None, score_percent_keys=4)
    check(edited.get("score_percent_keys") == 4, "edit_preset updates score_percent_keys")

    print("== 5. 界面：目标键数、实时检测提示、Apply 实际写入 ==")
    # 这些测试配置放在 temp 根目录，会让 UI 自动探测把它们当成 stable 配置；删掉后
    # 让 App 走真实安装目录的 osu!.<user>.cfg。
    for fp in (cfg916, win_cfg, fs_cfg):
        try:
            os.remove(fp)
        except OSError:
            pass
    state = sc.State(os.path.join(tmp, "state.json"))
    state.save()
    settings = sc.Settings(os.path.join(tmp, "settings.json"), base_dir=tmp)
    for k, v in (("skin_root", skin), ("source_root", os.path.join(skin, "Assets")),
                 ("presets_dir", presets), ("language", "zh")):
        settings.set(k, v)
    app = sc.App(model, skin, state, os.path.join(tmp, "backup"), settings, presets)
    app.geometry("1280x900+20+10")
    app.update()
    app.notebook.select(app.tab_tweaks)
    app.update()
    time.sleep(0.3)
    app.update()
    sp_tab = app.tab_sp
    sp_tab.var.set("middle")
    sp_tab.target_keys_var.set("4")
    app.update()
    sp_tab.refresh_preview()
    app.update()
    detail = sp_tab.detail_var.get()
    print("   UI detail:", detail.replace("\n", " | "))
    check("1280×1024" in detail and "窗口" in detail and "5:4" in detail,
          "UI detects the real stable config, active windowed resolution and 5:4 ratio")
    check("4K" in detail and "x=326.00" in detail, "UI shows playfield centreline for the selected 4K section")
    check("663×50" in detail and "1326×100" in detail, "UI previews exact generated 1x/@2x sizes before Apply")
    check(sp_tab.get_target_keys() == 4 and str(sp_tab.target_keys_cb.cget("state")) == "readonly",
          "target key count selector is readonly 1-18, default 4")
    sp_tab.apply()
    app.update()
    check(Image.open(os.path.join(skin, "score-percent.png")).size == (663, 50) and
          Image.open(os.path.join(skin, "score-percent@2x.png")).size == (1326, 100),
          "clicking Apply writes the dynamically sized transparent PNGs into the skin root")
    check(app.snapshot_selection()["score_percent"] == "middle" and app.snapshot_selection()["score_percent_keys"] == 4,
          "snapshot_selection captures middle + target key count for new presets")
    # 同时带 Fixed Lane skin.ini 快照的预设：必须先用恢复后的 ini 算中轴，再生成 middle。
    lm = sc.save_preset(presets, "LaneMid", None, lane_ini, "middle", None, None,
                        score_percent_keys=4)
    app.tab_preset.reload_presets()
    app.apply_preset(lm)
    app.update()
    exp_lane = sc.score_percent_middle_metrics(skin, 4)   # root ini 已恢复为 Fixed Lane 4K
    got_lane = Image.open(os.path.join(skin, "score-percent.png")).size
    check(exp_lane["center_x"] == 199.0 and got_lane == (exp_lane["width"], 50),
          "applying a preset restores its Fixed Lane skin.ini first and regenerates middle for the new centre/window ratio: %r -> %r" % (exp_lane["center_x"], got_lane))
    detail2 = app.tab_sp.detail_var.get()
    check("x=199.00" in detail2 and ("%d×50" % exp_lane["width"]) in detail2,
          "after preset apply the UI detail refreshes to the new Fixed Lane centre and generated size")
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
print("SCORE PERCENT MIDDLE DYNAMIC TEST OK")
