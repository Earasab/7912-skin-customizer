# 7912 Skin Customizer — User Guide

A small graphical tool: swap customizable parts of the **7912** osu!mania skin **without manually copying files** — key sprites, accuracy icon position, song-select mod icons, custom Note nine-grid, outline judgement line, Combo / hit texture tweaks — edit `skin.ini` directly with a live preview, and save a whole combination as a **preset** you can re-apply in one click.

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
- modified textures in `tweaks/` (`note_custom/` generated Custom Note images + `tweaks.json` nine-grid params, modified combo/hit images) — unmodified ones are only referenced by path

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
- **Include categories**: `Notes` / `skin.ini` / `Score Percent` / `Selection Mod` (Combo/Hit and Custom Note tweaks are stored automatically in `tweaks/` when present)
  - ticked = stored, unticked = skipped
  - at least one category must be ticked
- **Cover image**: optional; `Choose…` to pick one

> **Judgement line (Line / Outline) is not a separate category**: both styles are still written in `skin.ini` (`KeyImageN/ND` block, `StageHint`, `KeysUnderNotes`), saved/restored by the **full skin.ini snapshot**. With `Notes` ticked but `skin.ini` unticked, applying the preset does not change the judgement line style; however, saving a new preset in Outline style (or editing an Outline preset) with `skin.ini` unticked first asks for confirmation (see section 8). Custom Note generated images and nine-grid params are packed into `tweaks/` independently of skin.ini (frames are regenerated on apply, not packed).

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

### Applying the Notes baseline (overrides custom Note)

The Notes-tab buttons **Apply Tap / Apply Long** write only the Notes baseline textures. If any **custom Note** overrides were applied before, the same snapshot operation removes all of them (`tweaks.json["note_custom"]` cleared, `Custom/NoteCustom/` PNGs deleted, nine-grid cells back to defaults). The **judgement line style** stays whatever is selected in Tweaks: in Outline style it is regenerated automatically from the new baseline tap silhouettes (falling back to Line only if generation fails). **Combo / Hit are not touched.**

> The old "Custom color (tint)" and the Notes-tab "Circle skin judgement line mode" box were removed: tinting merged into the nine-cell Custom Note editor (per-cell color/opacity/width/height/radius), and judgement line style moved to Tweaks with two choices (Line / Outline), committed by the big **Apply all**. See section 8.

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

The **Tweaks** tab has exactly **four items** in sub-tabs: **Combo / Hit / Custom Note / Judgement line style**. Per-item Apply/Restore buttons are gone; only two big buttons sit at the bottom right:

| Button | Effect |
|---|---|
| **Apply all** | Commits all four items in one batch under a single snapshot transaction. If a write fails, the whole batch is rolled back and an error is reported — no half-applied state. |
| **Restore defaults** | Drops every custom Note override, restores Combo / Hit from `Custom/orig`, and switches the judgement line back to Line. The Notes palette/tap/ln selection is untouched. One snapshot; undoable with Restore last backup. |

### Combo numbers (one group)

- RGB / HSL / OKLCH colour, opacity 0–100, scale 10–300%, `@2x follows scale` (uncheck to set `@2x scale` separately); 0/1/2/3 preview.
- Big **Apply all** writes `combo-*.png` (incl. @2x) only when Combo params are non-default or Combo was applied before; the first real apply snapshots factory files into `Custom/orig/combo/`. Note/judgement-line-only applies never create `Custom/orig/` and never touch Combo files.

### Mania hit textures (per image)

- Pick `300 / 200 / 100 / 50 / 0 / 300g` from the dropdown; each key keeps its own colour / opacity / scale edits when you switch away and back.
- Big **Apply all** writes every key that is non-default or was applied before; the first real apply snapshots factory files into `Custom/orig/hit/`. **Restore defaults** restores all Hit factory images and resets widgets.
- Opacity 100% = solid opaque; original Combo digits are about 20% opaque and hit about 75%.

### Custom Note (3×3 nine-grid)

Cells are grouped by **note type** (not physical column): row 1 = `note 1` / `note 2` / `note S`; row 2 = `LN 1H` / `LN 2H` / `LN SH`; row 3 = `LN 1L` / `LN 2L` / `LN SL`. Every cell keeps its own parameters while you switch; cells marked `●` are currently customized and applied. Column mapping follows `_column_colors` (4K = `[1,1,2,2]`, no S; 5K/3K middle column is S, etc.).

**Parameters (all 0–100%)**

- First two rows (6 tap / H cells): **colour, width, height, corner radius, opacity**. Tap/H are generated **from scratch** as rounded rectangles: default white, width 100%, height 50%, radius 0%, opacity 80% (alpha 204). Visible W:H aspect is locked by default (2:1); width/height may be 0 (invisible, still draggable back), keeping the last non-zero ratio. Radius 100% = `min(w,h)/2`.
- Third row (3 LN body cells): **colour, width, opacity** (no height/radius). The body is based on **the currently applied base style** (gradient / pattern / animation frames / 1px line / classic / dash / square / o2jam …): original alpha shape, gradient and animation are preserved, only RGB is replaced by the chosen colour (solid, not multiplied), and only the horizontal width is scaled. Default white, opacity 50% (absolute peak), width = the base style's current visible width (circle 75%, square 94%, dash 13%, classic 95%, o2jam 100%, …).

**Default semantics & per-cell Apply all rules**

- "Default" means "this cell has no custom override and follows the current Notes scheme": tap/H generate from scratch and never read the palette/source image; LN bodies are recomputed from the base style each time, never stacked on a previous customization.
- Big **Apply all** decides per cell:
  1. params ≠ default → generate/overwrite that cell; every `[Mania]` section/column of that note type points at `Custom/NoteCustom/...` in `skin.ini`;
  2. params == default and the cell currently has a custom override → **drop that override**, restore the saved Notes baseline fields for the cell and delete old generated PNGs;
  3. params == default and the cell has no override → do nothing at all.
- No "touched widget" dirty flag and no per-cell reset button. To undo one cell, set it back to its default values and click Apply all.
- Only fields for that note type are written: `NoteImage{i}` (tap), `NoteImage{i}H` (H), `NoteImage{i}L` (L). Other targets stay as they are; source files under `Assets/Notes` and preset images are never modified.
- Preview: a light 4-lane vector sketch of the current cell's note size/radius/colour/opacity and closeness to neighbouring lanes; it also sketches where the outline stroke would sit when Outline style is selected. Dragging sliders never generates 2K files.

### Judgement line style

The fourth sub-tab holds two radios plus `Current: …` / `Pending: …` hints: **Line judgement line style** (default `Assets/JudgementLine/mania-stage-hint`, `KeysUnderNotes: 1`, no KeyImage block) and **Outline judgement line style** (`StageHint: empty`, `KeysUnderNotes: 0`, per-column `KeyImageN/ND`). Selecting a radio is only a choice; big **Apply all** commits it.

- **No longer circle-only**: Outline style uses each column's **currently effective tap silhouette** to draw a ring or a rounded-rectangle frame; one `KeyImage{i}` per column (different columns in the same `[Mania]` section may differ; each section uses its own `ColumnWidth` / `HitPosition`).
  - Uncustomized columns follow the Notes baseline tap: the default circle keeps the legacy `ring-circle-w{W}-h{HIT}` pixel-exact recipe (matches all 21 baked reference pairs); other baselines (Tap-bold/light/round/o2jam…) get a frame/ring from their alpha outer contour.
  - Customized columns use the custom-generated shape (only its alpha silhouette/radius/size matters, not colour).
  - **LN heads H are never followed**; the ring only follows taps. Changing 1H/2H/SH to another shape does not make the ring hug H.
- **Stroke rule**: stroke thickness is fixed at `t = 1.6 × W / 74`. The outer stroke transitions to an inner stroke **on all four sides simultaneously**: when the horizontal margin to the lane edge `m ≥ t`, the whole stroke lies outside the silhouette; as `m` shrinks, the outside part is clipped to `m` at the lane edge and the remaining `t-m` is drawn inside the silhouette; at `m=0` (width 100%) all four sides are inner stroke, flushing with the lane edge and never overlapping a neighbouring lane.
- **Fully transparent column** (tap width or height is 0): no frame/ring is generated for that column and its `KeyImage` line is omitted; other columns are normal. Outline mode remains valid as long as any normal column exists.
- **Auto-follow**: while Outline mode is active, editing `ColumnWidth` / `HitPosition` in the .ini editor, clicking Apply Layout, applying a preset with different widths/heights, undo/redo, or re-applying Notes all regenerate/repoint `KeyImageN/ND` in the same snapshot transaction and clean obsolete size files; only if generation fails does it automatically fall back to Line with a status message.
- **Static fallback**: read-only `Assets/JudgementLine/ring-circle-*` remain the pixel-exact validation library for the 21 legacy circle pairs. Only when every column is still the default circle and dynamic generation fails does it fall back to those static files (status notes `static fallback`); the next successful apply bridges back to dynamic assets in `Custom/JudgementLine/`.
- **Assets**: `Custom/JudgementLine/ring-circle-*` (default circle) and `ring-shape-<hash>-w{W}-h{HIT}*` (generic silhouettes), each with `-glow@2x.png`; cache index `manifest-shape.json` (legacy `manifest.json` still records circle-only entries for compatible readers). First full generation takes roughly 1–3 s; re-applying unchanged parameters reuses cache (no ini write, no redraw).

### Custom Note and Outline style in presets

- Presets still have **4 categories** (Notes / skin.ini / Score Percent / Selection Mod); no fifth category.
- When saving a preset while custom Note overrides exist, the **generated images of customized cells** (tap/H, LN bodies incl. animation frames) and the `tweaks.json["note_custom"]` state are packed into `tweaks/note_custom/`. Uncustomized cells keep following the preset's Notes / skin.ini baseline. Outline frame PNGs are not packed; applying the preset regenerates them from the final tap silhouettes and W/HIT so no stale size/shape remains.
- Applying a preset with custom Note: after the ini snapshot / Notes rewrite, the custom state and images are re-aligned to the root ini — not overwritten by the Notes baseline.
- Applying a preset saved on the Notes baseline (no `note_custom` snapshot): clears current custom Note state and generated PNGs and restores the preset baseline / Line snapshot.
- **Confirmation dialog**: when saving a new preset while Outline style is active, or editing a preset whose stored style is Outline, but `skin.ini` is unticked → `askokcancel`:
  > With the ring judgement line style, you should tick the current skin.ini. Are you sure you want to leave it unticked?

  (Chinese UI: `在使用环形判定线方式的情况下，你应该勾选当前 skin.ini，你确定要不勾选吗？`)

  Cancel stays in the dialog; OK saves, but the preset does **not** include the judgement line style or layout-related frame PNGs / skin.ini snapshot. Applying that preset does not change the current judgement line style; it still saves/applies sizes, custom Note and Combo/Hit image content. Line style never prompts. Old presets without tweaks/custom Note remain compatible.

---

## 9. Backup & restore (one unified snapshot)

| Feature | What it does |
|---|---|
| **Auto snapshot** | Before every operation that can change the skin (Apply preset / notes / layout / score percent / selection mod / big Apply all / big Restore defaults / .ini edits…) the full writable skin state is stored in `backup/latest/`. Custom Note generation, outline generation/cleanup, Combo/Hit and ini writes of Apply all share one snapshot transaction (a failed batch rolls back entirely). |
| **Restore last backup** (bottom-right) | Switches to the **always-present rightmost** "Operation log" tab (debug-log style): what the last operation overwrote, deleted, or newly created, and which `state.json` keys changed. The actual restore button ("Restore this backup", bottom-right of the page) performs the restore. With no snapshot the page shows guidance and disables the button |
| **Restore = exact undo** | Writes back overwritten/deleted files; removes files created by that operation (e.g. Custom Note output under `Custom/NoteCustom/…`, outline frame PNGs, Combo/Hit `Custom/orig/…`); restores `state.json` (`last_tap` / `last_ln` / `judge_style`) and tweaks params; refreshes every tab (Notes selection, Tweaks nine-grid/judge radio, .ini editor preview, operation log). |
| **The restore itself can be undone** | The pre-restore state becomes the new `backup/latest`: click Restore last backup → Restore this backup again to undo the restore (the log label shows "Restore last backup (undo/redo: …)") |
| **`Custom/orig/`** | Factory snapshot of Combo / Hit used by big Restore defaults to restore Combo/Hit (also inside the snapshot scope) |
| **Custom Note → Restore defaults** | Big Restore defaults drops all `note_custom` overrides, deletes `Custom/NoteCustom/` PNGs and resets nine-grid widgets in one snapshot. Notes-tab Apply Tap / Apply Long only drops custom Note overrides; it never touches judgement line style or Combo/Hit. |

**What the snapshot covers**

- **Status bar vs. Operation log**: the bottom status bar is a **one-line transient notice for the current tab** (`Ready.`, Applied, Restored, saved, switched, error…); it lists no files, no timestamps and has no restore control. The **Operation log** page is the **persistent, detailed record of the last operation plus the restore entry**. They only share a short confirmation that something was applied/restored — counts and lists are no longer duplicated. The three path lines under the tabs and `Skin root` in the log both point at the output skin (the log uses it to prove which skin the snapshot belongs to).
- **Scope**: every top-level file of the skin root (`skin.ini`, `tweaks.json`, Combo/Hit, score-percent, selection-mod icons…) + `Custom/**` (`NoteCustom/` output, orig factory snapshots, `JudgementLine/` generated outlines + manifests) + `state.json`.
- **Not included**: read-only material folders (`Assets/Notes`, `Assets/JudgementLine` etc.), presets, `settings.json`, the program itself.
- **No change, no overwrite**: an operation that changes nothing (e.g. Restore defaults while everything is already default) keeps the previous snapshot.
- **Every extra file gets removed**: on restore, any file in scope that is not in the snapshot (including files you manually dropped in after the operation) is deleted — the "new files" section of the log lists each one, so check it before restoring.
- **One slot**: `backup/latest/` holds only the most recent operation; there is no history stack.
- **Changing the output root clears it**: switching the skin root in Settings / Relocate drops the old snapshot so skin A's backup can never be restored into skin B.
- **Layout**: `backup/latest/manifest.json` (operation label / time / root / file hashes / state hash) + `backup/latest/files/<relative path>` + `backup/latest/state.json`.

> A full snapshot is about 206 files / 1 MB (larger after custom LN bodies / outline frames / Combo/Hit) — that is what lets restore match the log exactly. The old gaps (only a few touched files backed up, `tweaks.json`/`state.json` missing, newly created files left behind, `current_notes_selection=None` after tint → Restore default → Restore backup) are all fixed.

---

## 10. Things to watch out for

1. **Press Apply after changing things**: selecting/editing without pressing the button writes nothing; switching away clears pending edits.
2. **Apply Layout ≠ parameter Apply**: the former writes the whole layout (all key counts); the latter writes one field of the current key count.
3. **Apply Tap first, then Apply Long** (wrong order triggers a confirmation dialog).
4. **Don't run two instances at once** (both would write `skin.ini` and backups).
5. **Switch skins or restart osu! after applying**: osu! caches textures.
6. **Moving the program**: `presets/`, `settings.json`, `state.json` live next to the program; copying only the exe won't bring presets. In standalone mode the skin path is absolute — if osu! moves, use `Settings…` → `Relocate / re-detect all paths`.
7. **`Custom/` is the only writable area; `Assets/` is read-only material.** Don't manually delete `Custom/orig/` (factory snapshots) or the manifest files in `Custom/JudgementLine/` (cache index). Restore defaults / Notes apply clean up obsolete generated output; source files under read-only `Assets/` are never modified. Restore default only re-points notes at `Assets/`; it does not delete derived tint files.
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
Custom/                 # the only writable derived area (created on first Custom Note / Combo or Hit apply / Outline mode; inside snapshot scope)
  NoteCustom/           # Custom Note output (tap/H tap-*.png, LN bodies ln-*.png / o2jam animation frames)
  orig/combo/           # Combo factory snapshot
  orig/hit/             # Hit factory snapshot
  JudgementLine/        # generated outline assets (ring-circle-* / ring-shape-* + manifest-shape.json; manifest.json holds circle entries only for legacy readers)
Assets/                 # read-only materials
  Notes/ …              # originals (score-percent / selection-mod likewise)
  JudgementLine/        # line mania-stage-hint, empty; static ring golden library kept for this intermediate version
```
