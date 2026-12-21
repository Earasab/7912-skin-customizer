# -*- coding: utf-8 -*-
"""One-off migration: old presets get the stage-light baseline at 50% opacity.

Usage: python -X utf8 migrate_presets_stage_light.py <presets_dir> <repo_dir> <skin_root>
Idempotent: presets that already carry the ``texture_tweaks`` field are skipped.
"""
import json
import os
import sys


def _palette_for_old_name(ns, name):
    low = (name or "").lower()
    for pid in ("monochrome", "pastel", "vivid"):
        if pid in low:
            return ns.BUILTIN_PALETTES[pid]
    return None


def migrate(presets_dir, repo_dir, skin_root, log=print):
    if repo_dir not in sys.path:
        sys.path.insert(0, repo_dir)
    import skin_customizer as sc
    from data import note_studio as ns
    from data import stage_light as sl
    from data import column_colors as cc
    from data.ini_model import SkinIni

    full_light = os.path.join(skin_root, sl.STAGE_LIGHT_IMAGE + ".png")
    if not os.path.isfile(full_light):
        raise RuntimeError("missing baseline image: %s" % full_light)
    changed, skipped = [], []
    for folder in sorted(os.listdir(presets_dir)):
        pdir = os.path.join(presets_dir, folder)
        mpath = os.path.join(pdir, "preset.json")
        if not os.path.isdir(pdir) or not os.path.isfile(mpath):
            continue
        with open(mpath, "r", encoding="utf-8") as f:
            meta = json.load(f)
        if "texture_tweaks" in meta:
            skipped.append(meta.get("name", folder))
            continue
        pal_name = ((meta.get("notes") or {}).get("palette")) or ""
        pal = _palette_for_old_name(ns, pal_name)
        if pal is None:
            raise RuntimeError("unknown old palette for %r: %r" % (meta.get("name"), pal_name))
        colors = sl.colors_from_palette(pal)
        if not colors:
            raise RuntimeError("no Tap colours for palette %r" % pal_name)

        ini_path = os.path.join(pdir, "skin.ini")
        if os.path.isfile(ini_path):
            ini = SkinIni.load(ini_path)
            ini_mode = cc.mode_for_ini(ini)
            for sec in ini.mania_sections():
                keys = int(float(sec.get("Keys") or 0))
                for i, typ in enumerate(sc._column_colors(keys, ini_mode)):
                    r, g, b = colors[str(typ)]
                    sec.set("ColourLight%d" % (i + 1), "%d,%d,%d,128" % (r, g, b))
                sec.set("StageLight", sl.STAGE_LIGHT_IMAGE)
            ini.save(ini_path)

        tdir = os.path.join(pdir, "tweaks")
        tp = os.path.join(tdir, "tweaks.json")
        tdata = {}
        if os.path.isfile(tp):
            try:
                with open(tp, "r", encoding="utf-8") as f:
                    tdata = json.load(f)
            except Exception:
                tdata = {}
        tdata["stage_light"] = {"opacity": sl.DEFAULT_OPACITY}
        os.makedirs(tdir, exist_ok=True)
        with open(tp, "w", encoding="utf-8") as f:
            json.dump(tdata, f, indent=2, ensure_ascii=False)

        meta["texture_tweaks"] = True
        with open(mpath, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
        changed.append((meta.get("name", folder), pal_name, pal.get("name")))
        log("migrated %-30s palette=%-20s -> StageLight=%s, Tap tints, alpha=128, opacity=0.5"
            % (meta.get("name", folder), pal_name, sl.STAGE_LIGHT_IMAGE))
    return changed, skipped


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    done, kept = migrate(sys.argv[1], sys.argv[2], sys.argv[3])
    print("changed=%d skipped=%d" % (len(done), len(kept)))
