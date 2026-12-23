# 7912 v1.5 User Guide

## Starting the program and the interface

`SkinCustomizer.exe` is a single-file build that does not require Python. `skin_customizer.py` is the source entry point and requires Python 3.10+, tkinter and Pillow. The native extension for OGG/MP3 audition, `vendor/_miniaudio.pyd`, targets CPython 3.12 / Windows x64. The packaged build includes miniaudio 1.73.

Current build: **v1.5 dev13**. EXE size: 34,730,355 bytes. SHA-256: `A33184ACB375C443C8CC862A46A5167454F91428B5DE8700B3253353D817C18D`.

By default, `7912 Skin Customizer` sits inside the skin root and treats its parent folder as the skin root. It can also run independently from any other folder. In Settings, **Skin root**, **Source assets** and **Preset library** choose the read/write locations. Path checking and saving are at the bottom of Settings. The interface language is also chosen there.

Across the top are five main pages: **Presets / Note schemes / .ini editor / Texture tweaks / Operation log**. On the right, one persistent preview dock is shared by all pages. Its top bar has the global **Keys (1–18K)** and **Aspect ratio** controls (16:9, 16:10, 4:3, 5:4, 5:3, 25:16, or values such as `1600x1024` or `1.5625`). Drag the vertical sash to resize the dock. The preview is a Pillow approximation, not the osu! renderer and not a substitute for an in-game screenshot.

The bottom status bar shows the output root, the latest status, **Hitsounds…** and **Settings…**. Longer labels, operations and errors appear in the status bar and operation log.

## Presets

A preset stores a reusable group of settings by category. Selecting a preset on the left shows its name, notes, saved-category summary and any included reference image in the middle, and its virtual preview on the right. The preview reads the preset and in-memory drafts; it does not change the skin.

There are five categories:

- **Note schemes**: palette, Tap shape, LN shape or a fixed special scheme.
- **.ini editor**: a full snapshot of the root `skin.ini` at save time, including layout, colours, judgement line, stage-light name and every key-count section.
- **Score Percent**: Default or Middle, plus the target key count for Middle.
- **Selection Mod**: Full or Simple icon set.
- **Texture tweaks**: desired stage-light opacity, Combo/Hit parameters and custom images.

Buttons: **New preset**, **Apply**, **Delete**, **Edit**, **Refresh**, **Export all .osk…**, **Export .osk…**. Select at least one category to save. Unticking and re-ticking a category snapshots the current skin again. Changing only the name, note or reference image does not rewrite saved categories.

The right preview layers the categories stored by the selected preset: Note schemes are evaluated from the actual palette/shapes or shown as a special scheme; INI uses the snapshot layout and colours; Score Percent uses the saved variant; stage light uses the snapshot RGB and saved opacity to build beams. Categories not stored in the preset follow the currently applied skin. After switching pages, the preview belongs to the active page.

**Apply** restores the preset and creates one operation snapshot before writing. Stage-light colours follow the applied Tap palette. Each `ColourLight#` is written with opaque fourth field 255. In line mode the managed texture is baked at the saved opacity; ring mode makes it fully transparent while retaining the desired opacity. Middle Score Percent is regenerated at apply time from the detected stable display mode, target key count and restored skin geometry.

Nine presets ship with the program: `For LN WALL player - Bar`, `For LN WALL player - Circle`, `For Mapper`, `For NEW players`, `For Percy Players`, `Default - Bar`, `Default - Circle`, `test` and `O2jam style`. They use different widths, judgement heights and palettes. O2jam is a fixed full-colour bitmap special scheme and is not palette-tinted. All nine save stage-light opacity 50%, and every `ColourLight#` fourth field is 255. Widths below refer to 4K:

| Preset | Style |
|---|---|
| For LN WALL player - Bar / Circle | Leaves visual room for an LN wall; Bar and Circle outline styles |
| For Mapper | Narrow 33-wide lanes with more reading room |
| For NEW players | Fixed 57-wide lanes, bright and clear |
| For Percy Players | Percy tapered tail and a narrower hold body |
| Default - Bar / Circle / test | Basic Bar or Circle styles |
| O2jam style | Saturated fixed-bitmap art pack |

**Export .osk…** packages the applied result of one preset as a finished-skin ZIP. The skin name inside is `7912 v1.5 · preset name`. The archive contains the finished skin, not the customizer, backups, preset library or local asset paths. The editable preset remains in the preset library.

## Note schemes

The Note schemes page contains **Preset Note schemes** and **Custom Note schemes**. The core relationship is: **nine colour slots provide colour and opacity; a shape provides geometry/base type; NoteStudio combines them into the final textures.**

### Palettes

A palette has nine RGBA slots: Tap `1 / 2 / S`, hold heads `1H / 2H / SH`, and hold bodies `1L / 2L / SL`, plus a shared outline colour and optional outline width. Tap slots colour tap notes; H colours heads. Solid LNs use L; thin-line LNs use the H colour.

Built-in palettes:

| Palette | Tap 1 / 2 / S | H | L |
|---|---|---|---|
| Monochrome | All white, 100% | Light blue `#99ccff`, 100% | Deep blue `#3f9eff`, 50% |
| Pastel | White / light blue `#80bfff` / cream yellow `#ffdf80`, 80% | Matching hues, 100% | Pale blue-white / pale warm white, 50% |
| Vivid | White / cyan `#40cfff` / gold `#ffcf40`, 100% | White / deep cyan `#00bfff` / deep gold `#ffbf00`, 100% | Near-white or pale tints, 50% |

Each palette card shows nine colour swatches. Clicking a card only selects a candidate palette; the green **Apply palette** writes it to the skin. `+` creates a palette. **Import/export ▾** imports or exports palette JSON. Saving a custom palette selects it as a candidate; return to Presets and click **Apply palette** to apply it.

Colours are editable with `Hex:`, the colour picker, HSL sliders and numeric fields. **H is an angle from 0–360°, displayed with `°`; S and L are percentages from 0–100%, displayed with `%`.** The H slider is a continuous hue spectrum; S and L use horizontal sliders. Arrow keys nudge by 1 and clamp at the limits. Note body, outline, Combo, Hit and custom outline colours use these units. Outline width is 0–45%, shared by its numeric field and short slider; 0 turns it off.

Right-click or Ctrl+click a palette card:

- A **built-in palette** offers only **Rename palette…**. The new name is a local display alias. It does not change colours, ID, built-in status or the real `skin.ini`. The built-in `Pastel` can be shown as `Nascent` on this machine; entering `Pastel` restores the default display name. Conflicting names receive a suffix.
- A **custom/imported palette** offers **Edit palette…**, **Rename palette…** and **Delete palette…**. Edit jumps to the custom page and updates the record in place. Rename keeps its ID, colours and outline and updates internal scheme labels generated from it. Delete asks for confirmation.

Built-in and custom names remain unique through suffixes. References use stable IDs and colour snapshots, so renaming does not affect applied textures, scene references or shapes.

### Shapes

Shapes are split into Tap and LN. Built-ins include `Tap- bold`, `Tap- light`, `Tap- round`, `LN- nail`, `LN- percy`, `LN- square`, `LN- circle`, `LN- classic`, `LN- gradient`, `LN- line` and `LN- dash`. `LN- square` is a rebuilt plain rectangle; `LN- circle` and `LN- line` are rebuilt antialiased semicircular caps joined to straight bodies of the same width; `LN- nail` is a rebuilt antialiased pointed cone; `LN- dash` is a rebuilt series of equally round dots on a 37.5-row rhythm. Changing their width recalculates cap radius or cone height instead of stretching them into thin tall points. `LN- gradient` uses the native vertical Alpha fade, `LN- percy` keeps its native Alpha dome and scales it proportionally to the target width, and `LN- classic` is the fixed 1px-high classic line. Each shape becomes visible at its own calibrated top row: square row 28, gradient row 32 at its faint tip, nail row 28, circle row 52, line row 27, dash row 24. Percy zero throw starts at row 28; its slider is purely additive, so setting N adds exactly N rows. Default 100 starts at row 128 and maximum 200 at row 228. Every `LN-*` generation canvas is **128×32800**.

Tap, H and L colours and alpha come from the palette. An LN may carry its own head artwork or use the H supplied by the active Tap shape. Right-click or Ctrl+click a shape:

- Custom/imported shapes offer **Rename shape…** and **Delete shape…**. Shapes with editable geometry also offer **Edit shape…**.
- Built-in shapes do not support editing, renaming or deleting. Right-click shows no menu, and they cannot be exported.
- **New shape…** enters creation mode. Editable geometry can change width, height, corner radius and LN widths; saving for that side updates the same record in place.
- **Import shape JSON…** validates and adds a custom shape. **Export current shape JSON…** exports only custom shapes, without internal IDs.

The custom shape designer starts with nine cells. Tap/H expose width, height, corner radius and an aspect lock; an LN body exposes width and chooses its base type on the L row. Changing the LN base gives all three tracks that base's natural widths; each can then be adjusted independently. The save controls save a palette or a Tap/LN shape. **Save Note H into the LN shape** chooses whether that LN carries its own head. Without one, the active Tap shape supplies H.

### Applying schemes and special schemes

Choose a palette and shape, then click **Apply palette** and **Apply shape** separately. Applying a palette uses the currently applied shapes; applying a shape uses the currently applied colours. Only the next write combines them into final PNGs and updates `NoteImage*`, stored under `Custom/NoteStudio/rendered/<scheme-id>/`. The right preview shows the current candidates or nine-cell draft in real time; drafts are not written.

A **special scheme** is a fixed full-colour bitmap pack, such as built-in `O2jam style` or an imported external PNG folder. It does not use the nine-slot palette or shape replacement. It can be previewed, applied and stored in presets. Select one from the bottom drop-down, then preview or apply. Selecting a palette card or shape leaves special mode and returns to palette-plus-shape mode.

Internally, `tweaks.json → note_studio` stores custom palettes, shapes, special schemes, scheme snapshots and applied IDs. `schemes[].name` is an editor-internal label such as `palette name - shape name`. It is used for records and compatibility and never appears in gameplay. Editable items appear on the Note schemes page as cards, shape lists and the special-scheme drop-down.

### Per-column colours

Note, outline, Combo and Hit edits all support HSL, with H in degrees. The 4K split-colour buttons switch between inside/outside and left/right colouring and synchronise column colour mapping. Other key counts retain their own symmetric mapping. Stage-light colour synchronisation with a new Tap palette uses the same mapping.

## .ini editor

At left, the upper pane is a table of Mania parameters for the current key count; below it are built-in help and the edit fields for the selected parameter. The right side remains the shared preview. The top bar has **Layout**, **4+6K**, **Apply layout**, **Search:** and **Refresh**. Keys are chosen in the right dock's top bar; changing them switches the table section and clears unapplied drafts.

### Search and help

Search sits in the top toolbar and filters parameters of the current `[Mania]` section:

- It fuzzy-matches original English INI names only, with no custom aliases. Case is ignored; spaces, underscores and hyphens are ignored; British/American `colour/color` is normalised. For example `color hold`, `colourhold` and `colour h` all find `ColourHold`.
- Original groups are preserved and only matching rows remain. No match shows `(no matching parameters)`.
- Enter selects the first match and loads it into the editor. Esc clears the search and restores all groups.

Built-in explanations are fixed in the lower help pane. There are 56 Chinese and 56 English entries, covering every parameter and per-column variant listed by the editor. They are based on the official wiki/Blank template and adapted into operating guidance. For example, `ColourLight#` explains that stable reads only RGB while lazer reads fourth-field alpha, so the fourth field is saved as 255; adjust brightness in **Texture tweaks → Stage light**. `HitPosition` explains that editing it also synchronises `LightPosition`; `LightPosition` explains that editing it alone does not change `HitPosition`.

### Parameters and editing

Groups include tracks, judgement line, lighting, Note images, Key images, barline, positions, colours, other, per-column flips and hitsound overrides.

- **Click a row**: its edit field and built-in help appear below. The right-hand **Remark** column shows that line's own user `//` comment.
- **Change a value**: typing updates the preview as a draft without writing. Click **Apply** or press Enter to save it to the current `[Mania]` section.
- **HitPosition link**: applying a changed `HitPosition` in this editor also writes `LightPosition`. Editing only `LightPosition` does not write back. Clearing `HitPosition` removes both lines. Ordinary layout operations do not rewrite unrelated values.
- **Refresh / change keys**: rereads disk and clears unapplied drafts. Layout and 4+6K only choose generator baselines; they do not change values by themselves.
- **ColourLight#**: enter RGB or RGBA; saving normalises the fourth field to 255. It controls colour only; opacity belongs to the baked texture.
- **Per-column flips/styles**: `KeyFlipWhenUpsideDown#`, `NoteFlipWhenUpsideDown#` and its per-column `H/L/T` variants, and `NoteBodyStyle#` override global settings per column. A missing column value falls back to global. Flips also require `UpsideDown`. The Pillow preview supports these overrides. Hitsound override keys are editable but produce no visual change. `ColourBreak` and `ColourKeyWarning` do not mean every gameplay state is fully simulated by the preview.

The **Remark** column stores only user comments. Editing writes `//` at the end of that line; double-clicking the Remark cell also edits it. Saving an empty remark leaves `//` to mark an explicit clear. The program does not automatically write built-in documentation as comments. A remark can only be saved on an existing parameter line; set its value first. Changing a value or saving a remark preserves the line's existing comment.

### Layout and column widths

**Apply layout** writes one general baseline to every key-count section:

- **Fixed Lane**: every key count uses `ColumnStart = 85` and lane width 57 (9K total 513, right edge 598). 10–18K also use 57 and osu scales the overflow.
- **Fixed Playfield**: total width is about `456 × 0.618 = 281.8` (double for 10–18K). Lane width is total÷K rounded to whole pixels; `ColumnStart = 326 − actual total/2`. 4K gives width 70 and start 186. The 326 anchor comes from the 61.8% golden section on a 16:9 canvas.

The 4+6K option makes 10K use a wide four-lane plus six-lane compact layout. When ticked, it reflects whether 10K already has negative `ColumnSpacing`. Only **Apply layout** writes; use the generator to change widths alone.

Selecting the `ColumnWidth` row opens **ColumnWidth generator**, which reads the top Layout mode. Fixed Lane takes each lane width (integer 1–480). Fixed Playfield takes the total width for 1–9K (integer 4–1600): 4–9K divide total by K; 10–18K use twice the baseline; 1–3K reuse the 4K lane width. One operation writes `ColumnStart` and `ColumnWidth`, clears negative spacing and writes related separator fields, without changing colours, `HitPosition` or images. When ring judgement style is active, changing geometry regenerates rings automatically.

### Further colour and per-column parameters

`Colour1…ColourN` is each lane's background colour and may include alpha; Pillow fills with RGB. `ColourHold` is the combo-number colour while holding an LN. `ColourLight#` is each lane's stage-light RGB, with fourth field fixed at 255. `ColourBarline`, `ColourJudgementLine` and `ColourColumnLine` control their respective lines. `ColourKeyWarning` is the pre-game key hint; `ColourBreak` is the combo colour after a break. `NoteBodyStyle` and its per-column versions choose LN body behaviour.

## Texture tweaks

This is one vertically scrollable page with six blocks, each with a green **Apply**: **Score Percent → Selection Mod → Judgement line style → Stage light → Combo numbers (one group) → Mania hit textures (individually)**. Each block writes only its own files. Combo and Hit also have red **Restore defaults**. The right preview reflects the current draft in real time.

### Score Percent

- **Default (top-right)**: copies the default 48×50 icon and its @2x version.
- **Middle (wide transparent bar)**: generates a fully transparent `score-percent.png` (W×50) and `@2x` (2W×100), placing the accuracy number at the mania playfield centre. Apply reads the current actual osu! stable display mode and resolution, target key count, current `skin.ini` geometry and actual font. The preview Aspect is not the generation input. Target keys are 1–18, default 4.
- Width is derived from stable's right-aligned accuracy HUD, using the four-digit reference `96.38`. Other digit counts or precision may differ slightly; one image aligns only the selected target key count. If stable config is missing, generation assumes 16:9 and the grey status explains the fallback. The status refreshes when selecting Middle, changing target keys or applying.
- Apply writes real files under a backup snapshot. The right preview immediately shows the selected Default/Middle draft and the actual applied result.

### Selection Mod

Choose **Full** or **Simple**. Full includes each icon's name text; Simple shows compact icons without names. Apply writes the corresponding root icons.

### Judgement line

Options are **Line judgement line style** and **Ring judgement line style**. Line uses `StageHint` or the managed line image. Ring generates rings/outlines matched to each key count, lane width and `HitPosition`: separate textures per width, even HD dimensions and an unsuffixed 1x version. Outline rings deduplicate by effective alpha silhouette, so colour-only differences reuse the same shape. Applying style, changing widths/HitPosition or other geometry-dependent settings regenerates rings from the new parameters. Ring mode automatically hides stage lights.

### Stage light

Visible only with the line judgement line. The block shows read-only current Tap colour chips, one shared **Opacity** slider from 0–100%, current-mode status and green **Apply**. Default opacity is 50%, stored in `tweaks.json → stage_light.opacity`.

- **Colour**: automatically follows the applied Tap palette's `1/2/S` colours. With NoteStudio applied records, those colours are authoritative. Fixed/O2jam schemes without applied records derive `1/2/S` RGB from the actual `skin.ini` `ColourLight#` values, never an unapplied candidate palette. Applying a new palette automatically synchronises light colours and re-bakes in the current mode. You can also adjust opacity here and click Apply.
- **Stable/lazer consistency**: osu! stable uses only `ColourLight#` RGB and ignores alpha in its fourth field. Lazer reads and applies that alpha. This tool always writes `RGB,255`; visible opacity comes exclusively from the managed texture, giving both clients the same result.
- **Baking**: the read-only full-alpha baseline `mania-stage-light-full.png` (161×193 white gradient) is never modified. The program scales its alpha by desired opacity and writes `mania-stage-light-baked.png`; every section's `StageLight` points to that managed name, and the fourth `ColourLight` field stays 255. In line mode `level=round(opacity×255)`: 50% gives maximum alpha 128. In ring mode `level=0`, the whole image is transparent, the slider is disabled at 0%, and desired opacity is remembered. Switching back to Line restores it.
- Adjust opacity only in this block, not by changing the fourth INI field to 128. The preview uses the baked texture's alpha and only tints RGB with `ColourLight`, without multiplying alpha again.

### Combo numbers

The right dock previews the large combo digits in real time. Controls: colour (Hex/picker/HSL, **H in 0–360° and S/L in 0–100%**), opacity 0–100% and scale 10–300%. Defaults are white, **25% opacity**, scale 100%. The default draft normalises the shipped ~20–22%-alpha combo art so 100% is genuinely solid and 25% reaches maximum alpha about 64. Nothing is written until Apply.

Changing colour, opacity or scale replaces only the Combo-number layer on the right canvas. The first full draw records positions and dimensions; later edits delete and recreate only those digit items, leaving background, lanes, notes, LNs and lines untouched. Scale recomputes both displayed height and centre so display size matches the draft. The left `0123` swatch previews the group. Apply writes the actual combo PNGs and parameters. **Restore defaults** restores factory art and white/25%/100%. The @2x combo uses the same scale.

### Hit textures

Choose `300 / 200 / 100 / 50 / 0 / 300g` from the drop-down; each has independent colour, opacity and scale, with H in degrees and S/L in percent. Switching selections keeps each image's draft. The small preview shows the selected image. The large right preview redraws only the currently selected Hit draft, default opacity 100%. Apply writes changed Hit images; Restore defaults resets all Hit images individually.

### Writing and safety

Every Apply uses an independent backup snapshot. The preview refreshes immediately after writing. Disk rescans clear decoded source caches but keep PhotoImages still owned by the shared canvas alive, so no resize is needed to restore an image. Unapplied parameters are in memory only and disappear when the program closes; each block writes only through its Apply button. The right preview is approximate; final appearance is what osu loads.

## Hitsound editor

The bottom **Hitsounds…** button opens the editor for standard/soft/drum groups and individual hitsounds. WAV/OGG/MP3 are accepted and copied byte-for-byte without transcoding. Originals are saved under `Custom/orig/hitsounds/` before first replacement and can be restored. Audition uses system winsound for WAV and bundled miniaudio for compressed files. Missing files, replaced and original states are tracked; changes use operation snapshots.

## Operation log, backups and diagnostics

**Operation log** records a snapshot before every real disk write and keeps the most recent 30. Select an entry and **Restore selected snapshot**, or use **Restore latest backup** at lower right. A restore is itself a new snapshot. Sizes and SHA-256 are verified before restoring; a mismatch stops with an error.

Export operation records and runtime diagnostics from this page. The built-in read-only **skin diagnostics** checks missing assets, versions, environment and traceback details and can export a redacted JSON without changing the skin. Errors and uncaught Tk callbacks are shown in status and collected for diagnostics.

## Files and assets

The program reads and writes the parent of its own folder as the actual skin root. Common locations:

- `skin.ini`: root configuration. `[Mania]` sections are keyed by `Keys:N` for 1–18K. Preview and writes read actual values.
- `Custom/NoteStudio/rendered/`: generated textures and per-scheme-ID directories.
- `Custom/orig/`: pre-replacement originals. `Custom/notes/` and similar folders hold custom generated resources.
- `tweaks.json`: Combo/Hit parameters, desired stage-light opacity, `note_studio` libraries and internal records.
- `Custom/NoteStudio/fixed/`: imported fixed-bitmap special schemes.
- Preset library: each preset has `preset.json`, optional `skin.ini` snapshot, `tweaks/` custom images and parameters, and a reference image.
- `skin_customizer.py`, `data/`, `render/`, `vendor/`: source and bundled dependencies.

`Assets/` is an asset source, not usually the path of finished outputs. Generated textures go to the root or `Custom/`; pre-write snapshots make disk changes undoable.

## Common questions

1. **Why does changing a number not change the real game?** Drafts update only the preview. Click that block's Apply to write. Applying a preset writes only the categories it stores.
2. **Why does changing HitPosition in the INI not move the ring?** Ring position is baked into generated textures. Geometry changes trigger regeneration; the preview reads actual disk textures. Use the corresponding Apply or refresh to regenerate.
3. **Why not set stage-light opacity to 128 in the INI?** Stable ignores the fourth field; lazer multiplies by it. Consistent appearance requires fourth field 255, with opacity baked into the managed texture from Texture tweaks → Stage light.
4. **Why did renaming Pastel not change its colours?** Built-in palette rename is a local display alias. Colours and ID stay unchanged. To change colours, create or save a custom palette.
5. **Why does right-clicking a built-in shape show nothing?** Built-in Alpha masks and geometry do not support in-place edit, rename or delete. Menus list only supported actions.
6. **Why does the preview differ slightly from the game?** Pillow is an approximate static scene simulating chosen states; it does not fully reproduce live backgrounds, HUD, animation or every parameter. Final acceptance is the actual osu display.
7. **How do I share a look?** Select the preset and use **Export .osk…** for a finished skin. To keep editing, retain the preset library and local assets; the exported pack is self-contained.
