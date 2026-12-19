# 7912 Skin Customizer — User Guide

A small graphical tool: swap customizable parts of the **7912** osu!mania skin **without manually copying files** — key sprites, accuracy icon position, song-select mod icons, custom tint / opacity, Combo / hit texture tweaks — edit `skin.ini` directly with a live preview, and save a whole combination as a **preset** you can re-apply in one click.

---

## 1. Launch

| Method | File | Python required? |
|--------|------|------------------|
| **Recommended** | `SkinCustomizer.exe` (single file, pre-built) | No |
| Alternative | `skin_customizer.py` | Yes — Python 3.10+ (with `tkinter`) and `Pillow` |

**Where to put it:**

- **Default: inside the skin root** — `7912 v1.5/7912 Skin Customizer/` (the skin package ships with this folder). The program treats its parent folder as the skin root.
- **Standalone also works**: copy `7912 Skin Customizer/` anywhere (Desktop, a separate folder, …). On first launch it **finds osu!** (stable or lazer) automatically and uses the `Skins/` folder under it, looking for a skin whose name contains `7912` and whose version is ≥ 1.5; with lazer's "External edit" it also picks up the temp export under `%LOCALAPPDATA%\Temp\<hash>\` automatically.
- **For lazer users**: before importing the skin into lazer, copy `7912 Skin Customizer/` to the Desktop or another separate folder and run it there — that way importing the skin / external-edit exporting does not drag the program (~30 MB, with presets, backups, …) into the skin. Leaving it inside the skin also works.
- If auto-detection fails you get a **folder picker** for the skin root, and the choice is remembered.

> The bottom-left shows the three current paths: **Output (skin root)**, **Source (assets)**, **Presets**. To change them: `Settings…` → `Change…` on each row. If osu! or the skin moved: `Settings…` → `Relocate / re-detect all paths`.
>
> Language: `Settings…` → **Language** (English / 中文) at the top; it takes effect immediately.

---

## 2. Window overview

- **Top**: seven tabs (left to right): **Preset**, **Notes**, **Score Percent**, **Selection Mod**, **.ini editor**, **Tweaks**, **Operation log** (a permanently docked debug-log-style page: what the last operation overwrote / created / deleted + the `Restore this backup` button)
- **Below the tabs**: three path lines (output / assets / presets) + `Settings…` / `Restore last backup` buttons (`Restore last backup` simply switches to the rightmost **Operation log** tab, where the actual restore button lives)
- **Very bottom**: one-line status bar — transient notices only (`Ready.` / Applied / Restored / saved / layout, judgement-line, path, language switches / errors). It no longer repeats file counts, overwrite lists or restore details; those live only on the **Operation log** page

> **Press Apply to write.** Selecting without pressing Apply changes nothing.
>
> Preview ≠ write: editing parameters, dragging sliders or switching dropdowns only updates the live preview; the corresponding button writes the files.

---

## 3. Preset

A preset bundles the current choices from the other tabs (plus modified textures) into a named combo that can be re-applied in one click.

The preset folder (`presets/{id}/`) stores:

- `skin.ini`: full snapshot (including texture paths)
- modified textures in `tweaks/` (custom note scheme, modified combo/hit images) — unmodified ones are only referenced by path

**Buttons:**

| Button | What it does |
|---|---|
| **New preset** | Opens a dialog: name, note, tick the categories to store → Save |
| **Apply** | Applies the selected preset to the skin (whole-state snapshot first) |
| **Delete** | Deletes the selected preset (not recoverable) |
| **Edit** | Change name / note / cover; untick a category to drop it |
| **Refresh** | Re-reads the presets folder |

**New preset dialog:**

- **Preset name**: required
- **Preset description / note**: free text
- **Include categories**: `Notes` / `skin.ini` / `Score Percent` / `Selection Mod` (Combo/hit tweaks are stored automatically when present)
  - ticked = stored, unticked = skipped
  - at least one category must be ticked
- **Cover image**: optional; `Choose…` to pick one

> **Judgement line (line / ring) is not a separate category**: it is already written in `skin.ini` (`KeyImageN/ND` block, `StageHint`, `KeysUnderNotes`) and is saved/restored by the **full `skin.ini` snapshot** — visible in the Ini preview / snapshot. If a preset only ticks `Notes` (not `skin.ini`), it does not change the current judgement-line mode.

**Edit preset:**

- change name / note: edit → `Save`
- drop a category: untick → `Save`
- make a category use the *current* tab selection: untick then re-tick → `Save`

---

## 4. Notes

### Swap key sprites

1. Pick a **Palette**
2. Left list: **tap-note style** → **Apply Tap**
3. Right list: **long-note style** → **Apply Long**
4. Preview shows: tap notes (1/2/S), long-note heads (1H/2H/SH), long-note bodies (1L/2L/SL)

> Recommended order: **Apply Tap first, then Apply Long** (hold heads have priority; wrong order triggers a confirmation dialog).

### Judgement line mode (line / ring)

In the "Circle skin judgement line mode" box at the bottom of the Notes tab, **the radio only expresses which mode you want** (the hint shows `Current: …` / `Pending: …`). **Nothing happens until you click `Apply mode`** — this avoids regenerating textures while you click back and forth between the two radios.

- **Line mode**: `StageHint` points back at the read-only `Assets/JudgementLine/mania-stage-hint`, `KeysUnderNotes: 1`, the KeyImage block is removed.
- **Ring mode** (circle notes only): clicking Apply reads **every `[Mania]` section** of the current root `skin.ini` (each `ColumnWidth` / `HitPosition`) plus the alpha outline of the current circle ball texture, **dynamically bakes** a set of `ring-circle-w{W}-h{HIT}@2x.png` + `-glow@2x.png` into the writable `Custom/JudgementLine/`, then writes `KeyImageN` / `KeyImageND`, `StageHint: Assets/JudgementLine/empty`, `KeysUnderNotes: 0`.
  - Combinations already generated with the same recipe and ball outline are reused from cache (`manifest.json` records `W/HIT`, ball alpha signature, recipe version, pixel density). First 4K ring apply takes roughly 0.1–0.3 s.
  - **Auto-follow**: while ring mode is on, editing `ColumnWidth` / `HitPosition` in the `.ini editor`, pressing Apply Layout, applying a preset with different widths/heights, or switching to another circle texture (e.g. with more transparent padding) automatically re-bakes / re-points the rings inside the same snapshot transaction; generated files for widths no longer needed are removed. Switching back to a non-circle note style auto-switches to line mode.
  - **Ball size is detected dynamically**: the ring inner diameter is not hard-coded — it comes from the alpha bounding box of the current circle ball PNG (`NoteImage1`). Adding transparent padding around the ball shrinks the visible ball, and the ring shrinks/re-centres to match. The old "don't edit column widths in ring mode" footnote is gone.
  - **Static baked images**: the read-only `Assets/JudgementLine/ring-circle-*` stay in this intermediate version as a **pixel-exact validation golden + fallback**: only when dynamic generation fails and the ball still has the default outline (210×190 / alpha 190×190) does it fall back to them (status bar says `static fallback`). Dynamic output is pixel-identical to all 21 baked pairs. A final version can drop these static ring files (`empty.png` and the line `mania-stage-hint.png` are still required).
  - **Pixel density**: `@2x` at **3.2 px/unit** (2× the 1.6 logical density), which stays crisp at 1440p/2K; native 4K density is left for later.
  - **With presets**: there is no separate preset category — the mode rides inside the `skin.ini` snapshot. If a ring snapshot is applied together with a non-circle `Notes` selection, the preset automatically falls back to line mode and reports it as skipped in the status bar/warning. A preset without a `skin.ini` snapshot leaves the current mode untouched.

### Custom color (tint)

Tint a chosen part and adjust its opacity:

1. **Target**: pick what to tint — `note 1` / `note 2` / `note S` / `LN 1H` / `LN 2H` / `LN SH` / `LN 1L` / `LN 2L` / `LN SL`
2. **Color mode**: `RGB` (Hex + R/G/B + `Pick…`) / `HSL` (H°/S%/L%) / `OKLCH` (L/C/H°)
3. **Opacity**: 0–100 (100% = fully opaque)
4. Preview: the selected target after tinting (normal-proportion sprites such as the round balls keep their aspect ratio; only 1–4px strips / extremely long LN bodies are stretched into a swatch)
5. Press **Apply color** / **Restore default**

| Button | What it does |
|---|---|
| **Apply color** | Tints the target → writes derived textures to `Custom/notes/{id}/` → points that target's paths in `skin.ini` at them → refreshes the `.ini editor` preview |
| **Restore default** | Points the paths back at `Assets/Notes/...` and clears the custom color parameters |

> Tinting is **multiplicative** (source color × target color, alpha preserved): solid sprites become the target color; the alpha gradient of hold bodies is kept.
> Only the chosen target is changed; everything else stays as-is. `T` (tail cap) is a transparent placeholder and is not tinted.
> The originals in `Assets/` are never modified.

---

## 5. Score Percent

- **Default (top-right)**: percentage at the top-right, under the score
- **Middle (wide transparent bar)**: a wide transparent `score-percent.png` is the `%` glyph at the end of the accuracy text in lazer, drawn at the texture's intrinsic size — the wider it is, the further left the accuracy digits sit; it is **not** stretched or force-centred by the screen aspect
- **Aspect**: moved to the `.ini editor` top toolbar (same row as Keys / Client / Layout); `16:9` `16:10` `4:3` `5:4` `5:3` `25:16`, or type `1600x1024` / `1.5625`. It only changes the aspect ratio of the preview screen, never the intrinsic size of `score-percent.png`

| Button | What it does |
|---|---|
| **Apply Score Percent** | Copies the selected assets to the skin root (vanilla + @2x together) |

---

## 6. Selection Mod

- **Full version**: icons with full mod-name captions
- **Simple version**: compact icons

| Button | What it does |
|---|---|
| **Apply Selection Mod** | Applies the selected mod icon set |

---

## 7. .ini editor

Left: **live preview**. Right: **parameter table** and **parameter help**.

### Top controls

| Control / button | What it does |
|---|---|
| **Keys** | 1–18K; switching updates the preview and the parameter table to that key count's `[Mania]` section |
| **Client** | `stable` / `lazer` (affects some help texts and hints) |
| **Aspect** | Preview screen aspect ratio: `16:9` `16:10` `4:3` `5:4` `5:3` `25:16`, or type `1600x1024` / `1.5625` (previously on the Score Percent tab; now on the same row as Keys / Client / Layout) |
| **Layout** | `Fixed Lane` / `Fixed Playfield` (rules below) |
| **4+6K** | 10K only: switches to the 4+6 layout (ten 100-wide lanes with negative spacing) |
| **Apply Layout** | Writes the current layout rule into the root `skin.ini` (all key-count sections) |
| **Refresh** | Re-reads the root `skin.ini` and syncs the dropdown to the actual layout |

**Layout rules (default values — do not edit lightly):**

| Layout | Rule |
|---|---|
| **Fixed Lane** | all key counts: `ColumnStart = 85`, lane width **57** (9K total 513, right edge 598); 10–18K also 57, overflow is left to osu's scaling |
| **Fixed Playfield** | total width = `456 × 0.618` (1–9K) / doubled (10–18K); lane = total ÷ keys (rounded); `ColumnStart = 326 − total/2` (326 is the 16:9 golden-ratio point, 61.8% from the right); 4K = width 70 / start 186 |

> The dropdown is only the **preview/edit target**: selecting Fixed Lane while the file is still Fixed Playfield shows the Fixed-Lane rule values in the table and preview — **without writing anything**. Press **Apply Layout** to write it.
> **Refresh** or a restart syncs the dropdown back to the file's actual layout.

> **score-percent is shown the way lazer really draws it**: `score-percent.png` is the `%` glyph of the accuracy text (lazer's `LegacySpriteText` maps `%` to `percent`). Its size = the texture's 1x logical size × `LegacyAccuracyCounter.Scale` (0.6 × 0.96), and the whole "digits + %" is right-aligned 17px from the HUD's right edge (x768 base). A wide transparent bar (the `middle` variant) therefore just pushes the accuracy digits left by its own intrinsic width — **the preview does not lock the digits to the panel centre and does not stretch the bar by the screen aspect** (this tool has no such auto-fit algorithm, and lazer doesn't do that either). Changing Aspect only changes the preview screen's aspect ratio; the percentage texture keeps its intrinsic size.

### Parameter table

- **Click a row**: edit box + help appear below (including the osu default and stable/lazer differences)
- **Edit the value**: the preview updates instantly (pending), **but nothing is written**
- **Press Apply (or Enter)**: writes that value into the current key-count section of the root `skin.ini` (only that line changes; the rest keeps its formatting)
- **Changing Keys / Layout / Refresh**: clears un-applied pending edits

| Button | What it does |
|---|---|
| **Apply** (parameter area) | Writes the one parameter being edited into the current key-count section |
| **Apply Layout** | Writes the whole layout geometry (ColumnStart/ColumnWidth/ColumnSpacing/ColumnLineWidth, …) into all key-count sections |
| **Refresh** | Re-reads `skin.ini`; discards un-applied edits |

> ⚠️ Press `Apply` after editing a parameter, or it stays a preview; switching away clears it.

---

## 8. Tweaks

Adjust the root's **Combo numbers** and **mania hit textures**: color, opacity, size.

### Combo numbers (one group)

- **Color mode**: RGB / HSL / OKLCH
- **Opacity**: 0–100
- **Scale**: 10–300%
- **`@2x follows scale`**: ticked = @2x uses the same scale; unticked = a separate `@2x scale` slider
- Preview: 0/1/2/3 thumbnails

### Mania hit textures (per image)

- **Hit image**: dropdown `300 / 200 / 100 / 50 / 0 / 300g`
- Each image independently: color / opacity / scale
- Preview: the current hit image

| Button | What it does |
|---|---|
| **Apply Combo** | Overwrites the root `combo-*.png` (including @2x) with the Combo adjustments |
| **Restore Combo** | Restores Combo to the factory images (from `Custom/orig/combo/`) |
| **Apply Hit** | Overwrites the current hit image with its adjustments |
| **Restore Hit** | Restores the hit images to the factory ones (from `Custom/orig/hit/`) |

**How it works:**

- Before the first apply, the root originals are saved to **`Custom/orig/`** (factory snapshot)
- Apply regenerates from the factory snapshot and overwrites the root files (repeated edits never stack)
- **Opacity 100% = fully opaque**: the original combo digits are only ~20% opaque and hits ~75%; 100% makes them fully opaque
- After applying, the `.ini editor` preview is refreshed

> ⚠️ Do not delete `Custom/orig/` — it is the factory reference for Restore. If it is missing, Restore reports that there are no factory originals to restore (it never substitutes uncertain images). Use Restore last backup to undo the most recent operation, or re-apply Combo/Hit once while the root images are still the factory ones to recreate `orig/`.

---

## 9. Backup & restore (one unified snapshot)

| Feature | What it does |
|---|---|
| **Auto snapshot** | Before every operation that can change the skin (Apply preset / notes / layout / score percent / selection mod / judgement line mode / tint / Combo / Hit / Restore default / Restore Combo, Hit / `.ini` parameter edits…), the whole writable state *before* the operation is saved to `backup/latest/`; rings that are re-baked/cleaned while ring mode is on are part of the same transaction |
| **Restore last backup** (bottom-right) | Switches to the **always-present rightmost** "Operation log" tab (debug-log style): what the last operation overwrote, deleted, or newly created, and which `state.json` keys changed. The actual restore button ("Restore this backup", bottom-right of the page) performs the restore. With no snapshot the page shows guidance and disables the button |
| **Restore = exact undo** | Writes back overwritten/deleted files; removes files created by that operation (e.g. tint output under `Custom/notes/…`, `Custom/orig/…`); restores `state.json` (`last_tap` / `last_ln` / `judge_style`); refreshes every tab (Notes selection, judgement line mode, `.ini` editor) |
| **The restore itself can be undone** | The pre-restore state becomes the new `backup/latest`: click Restore last backup → Restore this backup again to undo the restore (the log label shows "Restore last backup (undo/redo: …)") |
| **`Custom/orig/`** | Factory snapshot of Combo / Hit used by Restore Combo / Restore Hit (also inside the snapshot scope) |
| **Notes → Restore default** | Points note paths back at `Assets/...` (originals were never modified; tint files previously generated under `Custom/notes/…` stay until a snapshot restore removes them as files created by that operation) |

**What the snapshot covers**

- **Status bar vs. Operation log**: the bottom status bar is a **one-line transient notice for the current tab** (`Ready.`, Applied, Restored, saved, switched, error…); it lists no files, no timestamps and has no restore control. The **Operation log** page is the **persistent, detailed record of the last operation plus the restore entry**. They only share a short confirmation that something was applied/restored — counts and lists are no longer duplicated. The three path lines under the tabs and `Skin root` in the log both point at the output skin (the log uses it to prove which skin the snapshot belongs to).
- **Scope**: every top-level file of the skin root (`skin.ini`, `tweaks.json`, Combo/Hit, score-percent, selection-mod icons…) + `Custom/**` (tint outputs, orig factory snapshots, `JudgementLine/` generated rings + manifest) + `state.json`.
- **Not included**: read-only material folders (`Assets/Notes`, `Assets/JudgementLine` etc.), presets, `settings.json`, the program itself.
- **No change, no overwrite**: an operation that changes nothing (e.g. Restore default on an untinted skin) keeps the previous snapshot.
- **Every extra file gets removed**: on restore, any file in scope that is not in the snapshot (including files you manually dropped in after the operation) is deleted — the "new files" section of the log lists each one, so check it before restoring.
- **One slot**: `backup/latest/` holds only the most recent operation; there is no history stack.
- **Changing the output root clears it**: switching the skin root in Settings / Relocate drops the old snapshot so skin A's backup can never be restored into skin B.
- **Layout**: `backup/latest/manifest.json` (operation label / time / root / file hashes / state hash) + `backup/latest/files/<relative path>` + `backup/latest/state.json`.

> A full snapshot is about 206 files / 1 MB (a bit more after tints or Combo/Hit) — that is what lets restore match the log exactly. The old gaps (only a few touched files backed up, `tweaks.json`/`state.json` missing, newly created files left behind, `current_notes_selection=None` after tint → Restore default → Restore backup) are all fixed.

---

## 10. Things to watch out for

1. **Press Apply after changing things**: selecting/editing without pressing the button writes nothing; switching away clears pending edits.
2. **Apply Layout ≠ parameter Apply**: the former writes the whole layout (all key counts); the latter writes one field of the current key count.
3. **Apply Tap first, then Apply Long** (wrong order triggers a confirmation dialog).
4. **Don't run two instances at once** (both would write `skin.ini` and backups).
5. **Switch skins or restart osu! after applying**: osu! caches textures.
6. **Moving the program**: `presets/`, `settings.json`, `state.json` live next to the program; copying only the exe won't bring presets. In standalone mode the skin path is absolute — if osu! moves, use `Settings…` → `Relocate / re-detect all paths`.
7. **`Custom/` is the only writable area; `Assets/` is read-only material.** Don't manually delete `Custom/orig/` (factory snapshots) or `Custom/JudgementLine/manifest.json` (cache index). Restore default only re-points notes at `Assets/`; it does not delete derived tint files.
8. **Presets get bigger**: modified textures are copied into the preset folder (modified only).
9. To go back to the default textures: `Restore` for Combo/Hit; `Restore default` for Notes.

---

## 11. File layout

```
7912 Skin Customizer/
  SkinCustomizer.exe    # packaged program
  skin_customizer.py    # source
  README-zh.md / README-eg.md
  presets/              # presets (travel with the program)
  backup/               # one-slot snapshot: latest/{manifest.json, files/, state.json}
  settings.json         # paths + language
  state.json            # last applied tap/LN styles
```

Skin root (`7912 v1.5/`):

```
skin.ini                # root config (written by the .ini editor)
tweaks.json             # texture tweak parameters
Custom/                 # the only writable derived area (created on demand; inside snapshot scope)
  notes/{id}/…          # custom note color scheme (derived PNGs + meta.json + mapping.json)
  orig/combo/           # Combo factory snapshot
  orig/hit/             # Hit factory snapshot
  JudgementLine/        # dynamically generated ring textures (ring-circle-*.png + manifest.json)
Assets/                 # read-only materials
  Notes/ …              # originals (score-percent / selection-mod likewise)
  JudgementLine/        # line mania-stage-hint, empty; static ring golden library kept for this intermediate version
```
