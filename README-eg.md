# 7912 v1.5 Player Guide — Skin & Skin Customizer

**7912 v1.5** is an osu!mania skin; **7912 Skin Customizer** is the graphical customization tool bundled with it. You don't need to copy files by hand to swap textures, apply presets, edit `skin.ini`, or make deeper customizations.

This guide only answers player questions: **what is in this skin, how does each tab work, and how do I undo changes?** For the "why was it designed this way", see the design notes linked at the end.

> Not sure how much you want to change? Look at the table below first and read only the tier you care about.

| If you only want to… | Read | Tabs used |
|---|---|---|
| Pick a ready-made look and start playing | **Tier 1** | Preset |
| Pair palettes and shapes in Notes, save whole schemes, or change Score Percent style and the mod icon set | **Tier 2** | Notes, Score Percent, Selection Mod |
| Change lane / judgement-line layout; create and save Note shapes/whole schemes; tune judgement-line style, Combo, or Hit | **Tier 3** | Notes (Custom Note schemes sub-tab), .ini editor, Tweaks |
| Undo a mistake / restore a backup | "Backup & restore" at the end | Operation log, "Restore last backup" at the bottom right |

---

## Before you start (launch & interface)

### Launching

| Method | File | Python required? |
|---|---|---|
| **Recommended** | `SkinCustomizer.exe` (single prebuilt file) | No |
| Alternative | `skin_customizer.py` | Python 3.10+ (with `tkinter`) and `Pillow` |

**Where to put it:**

- **Default: inside the skin root** — `7912 v1.5/7912 Skin Customizer/` (this folder ships with the skin package). The program treats the parent folder as the skin root.
- **Standalone use is supported too**: copy `7912 Skin Customizer/` anywhere (Desktop, a separate folder, etc.) and run it there. On first launch it automatically looks for osu! (stable or lazer) skins whose name contains `7912` and whose version is ≥ 1.5; when using lazer's "external editing", it also automatically finds the temporary export folder under `%LOCALAPPDATA%\Temp\<hash>\`.
- **Advice for lazer users**: before importing the skin into lazer, copy `7912 Skin Customizer/` to your Desktop or another separate folder and run it from there — that way lazer's import / external-edit export does not pull the program (presets, backups, etc.) into the skin. Keeping it inside the skin and running it there also works.
- If auto-detection fails, a **dialog asks you to choose the skin root manually**; it remembers the choice once made.

> The lower left shows three paths: **Output (skin root)**, **Source (assets)**, **Preset**. To change them: `Settings…` → each row's `Change…`; if you moved osu! or the skin: `Settings…` → `Relocate / re-detect all paths`.
>
> Language: `Settings…` → **Language** at the top (English / 中文); applies immediately.

### Interface overview

From top to bottom:

- **7 tabs at the top** (left to right: Preset / Notes / Score Percent / Selection Mod / .ini editor / Tweaks / Operation log); in the **Notes** tab, the `Preset Note schemes` and `Custom Note schemes` sub-tabs sit on the left, with one shared, always-present 7K big preview on the right (the nine-slot swatch strip is below it); drag the divider at the preview's left edge to resize the preview horizontally:

| Tab | Tier | In one sentence |
|---|---|---|
| **Preset** | Tier 1 | Pick a ready-made setup |
| **Notes** / **Score Percent** / **Selection Mod** | Tier 2 | ① Palette + ② Shape = ③ whole scheme (the left-hand Preset Note schemes tab is a three-step panel, sharing the 7K big preview on the right with Custom Note schemes) |
| **.ini editor** / **Tweaks** | Tier 3 | Edit layout and ini parameters; tune judgement-line style / Combo / Hit |
| **Operation log** | All tiers | See what the last operation changed and restore the backup from here |

- **Below**: the Output / Source / Preset paths + `Settings…` / `Restore last backup` buttons. `Restore last backup` switches to the rightmost **Operation log** tab; the actual **Restore this backup** button lives there.
- **At the very bottom**: a one-line status bar — transient notices only (`Ready.` / Applied / Restored / Saved / errors…); the detailed list is on the **Operation log** page.

> **Changes are only written to the skin after you press the corresponding button.** Just selecting, dragging, or changing the preview = not applied yet.
>
> Every operation that actually modifies the skin first saves a full-state snapshot automatically; if you click something wrong, go to **Operation log** to restore it (see "Backup & restore" at the end).

---

## Tier 1 | Just use a ready-made preset

> For: players who don't want to study parameters and just want a good-looking, comfortable setup to start playing.
> Tab used: **Preset**.

### How to use it

1. Open the program and go to the leftmost **Preset** tab.
2. Click a preset in the list on the left (use `Refresh` to reread the presets folder).
3. Click **Apply**. The categories the preset **actually stores** are restored to the skin in one go (look, layout, Score Percent, Selection Mod, etc.); categories the preset does not store are left as they are.
4. Enter the game (or make osu! reload the skin) and check it out.

| Button | What it does |
|---|---|
| **Apply** | Applies the selected preset to the skin (a snapshot of the current state is taken first; undoable); only restores categories the preset actually stores |
| **New preset** | Saves your current setup as a new preset (see below) |
| **Edit** | Rename / edit notes / change cover; untick a category to drop it |
| **Delete** | Deletes the selected preset (not recoverable) |
| **Refresh** | Rereads the presets folder |

**Clicked something wrong?** Bottom right of the window: **Restore last backup** → switches to **Operation log** → inside the page, bottom right: **Restore this backup**.

### The 8 bundled default presets at a glance

> Only the 8 bundled default presets are listed; if you or someone else saved extra presets, they will appear in the list as well.

| Preset | Legacy-format palette | Legacy-format Tap combination | Legacy-format LN combination | Width scheme | Judgement line Hit | Who it is for (one sentence) |
|---|---|---|---|---|---|---|
| **Default - Bar** | Pastel | Tap- bold | LN- nail | Fixed Playfield | 456 | Default brick-skin feel; a safe starting point for jumping right in |
| **Default - Circle** | Pastel | Provided by LN&Tap- circle | LN&Tap- circle | Fixed Playfield | 475 | Default round-skin look; round-ball tap and LN body in one |
| **For LN WALL player - Bar** | Monochrome | Tap- bold | LN- line | Fixed Playfield | 456 | For LN / wall players: brick skin + solid thin-line body |
| **For LN WALL player - Circle** | Pastel | LN&Tap- circle | LN- dash | Fixed Playfield | 475 | For LN / wall players: round skin + dotted thin-line body |
| **For NEW players** | Pastel | Tap- bold | LN- square | Fixed Lane | 456 | New to mania / want shorter, easier-to-read LNs |
| **For Mapper** | Monochrome | Tap- light | LN- classic | Fixed Lane (narrow) | 475 | For mappers / chart readers; classic 1px LN body + narrow lanes |
| **O2jam style** | Vivid | Tap- o2jam | LN- o2jam | Fixed Playfield | 456 | For O2jam fans: vivid palette + 12-frame animated LN body |
| **For Percy Players** | Pastel | Tap- bold | LN- percy | Fixed Playfield | 456 | For players who like the PERCY-style short-body LN |

How to read the table:

- **Bar / Circle** refer to the judgement-line base and geometry family of the setup: **Bar (brick / bar skin)** puts the judgement line at 456, **Circle (round skin)** puts it at 475 (leaving room below for the glow, moved up by 5 overall); the names come from the original design. The 475 here is **HitPosition**; the round skin's width base is covered in the next bullet.
- **Fixed Playfield (fixed total width)**: the overall stage width is fixed, so each lane gets narrower as the key count grows. **Fixed Lane (fixed per-lane width)**: each lane keeps its width, so the total width grows with the key count. The width scheme in the table applies to all key counts — it is not set for one particular K.
- The two **Circle** presets belong to the Fixed Playfield family but use the **480 base**: total width = `480 × 0.618 ≈ 296.6` (1–9K) / doubled (10–18K), so 4K = 74 wide / start 178, HitPosition 475.
- **For Mapper** belongs to the Fixed Lane family but uses **narrow 33 lanes**: every lane is 33 wide, centred at 1–16K and right-aligned at 17/18K so it does not exceed the 5:4 stage; HitPosition 475.
- Both of these are **special geometries shipped with presets**; the generic baselines for `Apply Layout` and the ColumnWidth generator in the `.ini editor` are still Fixed Lane 57 and Fixed Playfield 456×0.618 (see Tier 3).
- All 8 bundled default presets save the **line judgement line style**. Want an outline judgement line? Apply a preset first, then go to the **Judgement line style** sub-tab under **Tweaks** in Tier 3, choose **Outline judgement line style**, and click **Apply**. To reuse it with one click later, save your own setup as a preset (see "Saving your own setup" below; remember to tick `skin.ini`).
- These 8 are **bundled presets in the legacy format**. They still apply in one click, using the old `palette / tap / ln` path and compatibility assets internally. The Tap/LN names in the table are the legacy combinations they store (such as `LN&Tap- circle` and `Tap- o2jam`), not the general shape list of the new library. `O2jam style` is also available as a **special scheme** made of fixed colour bitmaps: it does not take part in palette, outline or shape replacement.

### Creating / editing presets

A preset = one complete setup. By default it can store four categories (at least one must be ticked to save):

- **Notes**: the current Notes shapes, palette and Tap / LN schemes
- **skin.ini**: a full `skin.ini` snapshot (column widths, ColumnStart, HitPosition, `[Colours]`, judgement-line mode, etc.)
- **Score Percent**: the selected Score Percent style
- **Selection Mod**: the selected mod icon version

In addition, **modified textures and state are saved automatically**: Combo / Hit adjustments, plus the Notes palette/shape/scheme libraries and applied state (`note_studio` in `tweaks/`); legacy Custom Note data is saved too if present. Untouched ones only keep their paths and are not copied. You can also name the preset, write notes, and choose a cover image.

- To change a saved preset: select it → `Edit` → change name / notes / cover, or untick / re-tick categories. To make a category use "whatever the tabs currently show": untick it, tick it again → `Save`.
- Applying a preset is a "full restore": `[General]`, `[Colours]`, judgement-line position, and judgement-line style all return to the saved values. If you only want to change column widths, don't use a whole preset — go to `.ini editor` in Tier 3.
- **The default presets do NOT clear your Combo / Hit customizations automatically**: the 8 bundled presets do not pack Combo/Hit adjusted images, so applying them only restores Notes / layout / Score Percent / Selection Mod (plus any whole schemes saved with the preset; legacy Custom Note snapshots remain compatible). Combo/Hit adjustments you applied earlier stay. To return Combo/Hit to factory state, go to the corresponding sub-tab in **Tweaks** and click **Restore defaults**.
- New whole schemes are saved with the preset: applying it restores the whole-scheme state and regenerates or links the scheme PNGs. Legacy Custom Note snapshots remain compatible; an old preset without the new Notes data only clears the Notes `applied` marker while keeping your palette and shape libraries. Outline judgement line is not a separate category — it is written in `skin.ini` and saved/restored with that snapshot. **Saving an outline style without ticking `skin.ini`** pops up a confirmation dialog (see "Notes schemes, legacy Custom Note, and outline judgement lines in presets" in Tier 3).
- **Use English letters / digits for preset names, or make sure your IME has committed the text**: with a Chinese IME, an uncommitted name may be saved as pinyin or the old name; select the preset and use `Edit` to rename it after saving.

---

## Tier 2 | A little customization (Notes / Score Percent / Selection Mod)

> For: players who want different Notes shapes and palettes, Score Percent style, or mod icons, without touching layout, ini, or deep texture tweaks.
> Tabs used: **Notes, Score Percent, Selection Mod** (left to right).

### Notes: colours, shapes, and schemes

**Notes** is a top-level tab: on the left are the two sub-tabs `Preset Note schemes` and `Custom Note schemes`; on the right is one always-present 7K big preview shared by both (with the nine-slot swatch strip below it). `Preset Note schemes` is organised as “palette + shape = scheme” in three steps: ① palette → ② shape → ③ scheme. ① A palette is one set of 9 colour slots + outline (shared by Tap / H / L); ② a shape is one Tap silhouette + one LN silhouette; ③ a scheme = ① palette + ② shape (a whole scheme). The entries below are only built-in presets you can pick here, or edit / create your own palette, shape or outline in `Custom Note schemes`; the nine cells are also the only palette editor.

**Three steps: ① palette → ② shape → ③ scheme**

- **① Palette — 9 colour slots + outline (one set shared by Tap and LN).** The “Quick palettes” bar is built dynamically from the palette library: each card draws nine colour-slot swatches and a name, so the built-in `Monochrome / Pastel / Vivid`, custom palettes and imported palettes all appear automatically; the selected card is highlighted. **Clicking a card changes colour only, never the shape**; a fresh Notes session starts with `Tap- bold` + `LN- nail`, and later palette clicks keep the shapes the player has chosen.
- **Editing or creating a palette loads it into the nine-grid editor.** Clicking `Edit current palette…` loads the current palette's nine colour slots / opacity + shared outline colour into the nine-grid editor of `Custom Note schemes` and switches to that sub-tab; `New palette…` directly loads a fresh palette: all nine colour slots are white at RGBA alpha 100%, with a pure-white shared outline. The nine-grid editor supports RGB / HSL / OKLCH, hex / the colour picker, an opacity slider, and width, height, corner radius and shared outline controls; it is the only palette editor. When done, use `Save current design as… ▾` → `Save as palette…` to save it as a new palette (a new palette enters the palette library only after saving). `More palette actions… ▾` still holds `Import palette JSON…`, `Export current palette JSON…` and `Delete current palette…` (built-in palettes refuse deletion; custom palettes ask for confirmation and deleting one does not affect existing scheme snapshots).
- **② Shape — one set = Tap silhouette + LN silhouette (presets; edit on the right).** Inside the same frame are two halves: the `Tap silhouette (built-in presets)` and `LN silhouette (built-in presets)` lists; the lists are not filtered by palette. Built-ins cover one half each; a unified shape you save (e.g. `My Shape`) carries Tap + H + LN together and appears in both columns. The two columns can select different silhouettes, or both select the same unified shape. The selected shapes are just the current part ② (colours live in ① and together they make the ③ scheme); `Delete selected shape…` removes the names selected in the Tap / LN silhouette list you last clicked: built-in shapes refuse deletion, custom shapes are deleted after confirmation, and existing whole-scheme snapshots stay intact (both halves of a unified shape share one record). The ② shape box only selects / deletes silhouettes — the scheme list and its save / apply / delete buttons are all in ③.
- **③ Scheme = ① palette + ② shape (whole scheme: a snapshot of that pairing).** The formula label shows the current pairing live, e.g. `palette “Pastel” + shape “Tap: Tap- bold / LN: LN- nail” = scheme`; when a saved whole scheme is selected it is prefixed `Selected whole scheme: `. Buttons: green `Generate & apply (Tap + LN)`, `Save current as whole scheme…` (name the scheme; only saves, does not apply), `Apply selected scheme`, `Delete selected scheme…` and `Refresh`. The `My schemes (whole: palette + Tap silhouette + LN silhouette; select one, then click Apply selected scheme)` list below contains whole schemes only; selecting one loads its snapshot into the candidate preview and formula without writing, and only `Apply selected scheme` writes both Tap / LN sides for real. The line below the list reads `N whole scheme(s); select one and click Apply selected scheme.` A whole scheme that is currently applied refuses deletion; deleting a whole scheme also removes its hidden half snapshots, while the palette and shape libraries stay.
- **The shared 7K big preview on the right**: both sub-tabs share the same canvas, which stays on the right; it reuses the SkinPreview renderer from the `.ini editor` and draws at 7K (falling back to 4K when the current ini has no 7K section). `Preset Note schemes` shows the candidate (palette / shape / scheme) preview; switching to `Custom Note schemes` shows the nine-grid draft live as a 7K preview (Tap + LN + outline). It previews only and writes nothing; the nine-slot swatch strip below the preview reads `1 / 2 / S / 1H / 2H / SH / 1L / 2L / SL` in order. Drag the divider at the preview's left edge to resize it horizontally: at a 1280 px wide window it starts at about 703 px for the left column / 540 px for the preview, and dragging the left column to about 1000 px leaves about 243 px for the preview; when the window is wide enough the left column stays at least about 600 px and the preview at least about 250 px, and a larger window allows wider dragging. After dragging, the preview for the active sub-tab redraws at the new width.
- **The bottom special-schemes area (palette cannot be changed)** has a dropdown and `Preview special` / `Apply special` / `Import external special…`. A special scheme is fixed colour artwork: built-in `O2jam style`, an imported external PNG folder, or a special scheme already present in legacy state; these can still be previewed, applied and saved with presets and do not take part in palette, outline or shape replacement. Custom Note schemes only save palettes, shapes or whole schemes and cannot create new special schemes. `Apply special` really writes to the skin and uses the same full-state snapshot.
- **Import external special…** takes a flat PNG folder (required `mania-note1.png / mania-note2.png / mania-noteS.png`; optional `…H.png`, `…L.png` or `…L-0.png / …L-1.png …` animation frames) and adds it only to the special library. The bitmaps are copied into the skin's `Custom/NoteStudio/fixed/<fx-id>/`, not linked to the original folder (which you may move or delete afterwards); applying copies them to `Custom/NoteStudio/rendered/<fx-id>/`; switching schemes never deletes the source library, and presets pack the source bitmaps.

The Tap / LN shapes below are only built-in presets — a starting point: players can sculpt their own shapes, adjust outlines or create new ones in the `Custom Note schemes` sub-tab.

**Tap shapes (6 built-in):**

| Shape | Traits |
|---|---|
| `Tap- bold` | Thick block / brick-shaped base tap; Tap and H share the same solid box silhouette |
| `Tap- bold (Separated)` | Separated boxes with horizontal gaps, suited to Monochrome palettes where 1/2/S share one colour |
| `Tap- light` | Thinner, lighter tap; Tap and H both use the same thin box silhouette |
| `Tap- light (Separated)` | Thin separated boxes with horizontal gaps, suited to Monochrome palettes where 1/2/S share one colour |
| `Tap- round` | Rounded-rectangle tap |
| `Tap- circle` | Circular tap |

The legacy `(Mono)` shape-name suffix in old saves remains an alias for the corresponding `(Separated)` built-in shapes.

**LN shapes (8 built-in):**

| Shape | Form | Has its own H? |
|---|---|---|
| `LN- square` | Short-body base | No |
| `LN- gradient` | Short-body; L has a vertical alpha gradient (transparent tip → 50% peak, colour from the palette's L slot); H keeps its alpha gradient | Yes |
| `LN- nail` | Short-body nail | No |
| `LN- percy` | Short-body PERCY style | No |
| `LN- circle` | Short-body round ball | Yes |
| `LN- classic` | Classic thin line | Yes |
| `LN- line` | Solid thin line | No |
| `LN- dash` | Dotted thin line | No |

Two community terms:

- **Short-body ("投皮")**: a 32768-pixel ultra-long body (the community term; often called a PERCY skin in English) — it visually shortens the LN and eases reading pressure.
- **Classic ("古典皮")**: very thin classic line shapes such as classic.

**Where the LN head (H) comes from:** when an LN shape package contains its own H (`LN- circle`, `LN- gradient`, `LN- classic`), its own H is used; otherwise the Tap shape package's H is used. The palette's H slot decides the colour and opacity of H. Thin-line Ls in `LN- line / LN- dash / LN- classic` also come from the H slot, matching H's colour and transparency; the other LN bodies use the L slot (`LN- gradient`'s L keeps its vertical alpha gradient, peaking at 50%).

**Saving and applying: a whole scheme = ① palette + ② shape.**

A whole scheme = the current palette + Tap silhouette + LN silhouette. Choose a palette in ① (or edit / create one), choose the Tap and LN silhouettes in ②, and the ③ formula label shows the current pairing live. Selecting a saved entry under “My schemes” also loads its snapshot into the candidate preview and formula — but nothing has been written yet.

- `Save current as whole scheme…`: names and saves the current palette + Tap silhouette + LN silhouette into the “My schemes” list only; it does not change the skin textures. If the same pairing is already saved, the existing whole scheme is reused.
- `Generate & apply (Tap + LN)`: when the current palette + shape pairing is unsaved, it automatically saves (or reuses) a whole scheme (e.g. `Pastel · Tap- bold + LN- nail`) and applies its Tap and LN halves. If a whole scheme is already selected, it applies that scheme directly. `Apply selected scheme` writes both halves of the same whole scheme to the skin. All applies use the full-state snapshot, so you can restore the last backup.

**A whole scheme is a snapshot:** one whole scheme stores its palette, Tap silhouette and LN silhouette together (internally carried by two hidden half snapshots). Later edits to or deletion of the source palette / shape do not change it; the source palette / shape remain and can be deleted separately. To recolour only Tap or LN, edit the corresponding slot in the `Custom Note schemes` nine-grid editor (Tap slots `1/2/S`, H slots `1H/2H/SH`, L slots `1L/2L/SL`), save a new palette with `Save as palette…`, then pair it into a new whole scheme — no half scheme is needed. An applied whole scheme cannot be deleted; deleting a whole scheme also removes its hidden half snapshots, while the palette / shape libraries remain. Generated images go to `Custom/NoteStudio/rendered/<scheme-id>/`, and `skin.ini`'s `NoteImage*` fields point to them; on a later apply, old generated images are collected by the existing backup/snapshot mechanism.

**Same-colour lane hint:** if Tap 1/2/S share one colour (as in Monochrome) but a shape without gaps is selected (for example `Tap- bold`), the hint suggests a separated/gapped shape (e.g. `Tap- bold (Separated)`). This is only a hint — it neither blocks nor changes the shape automatically.

**Old and new workflows and compatibility:** the old palette-filtered Notes dropdowns and separate Tap / LN apply buttons have been replaced by the controls above. The 8 old bundled presets remain in the preset library and still apply in one click through the old path / compatibility layer, with their old assets still shipped. A whole scheme is stored internally as one record holding two hidden Tap / LN half snapshots; the UI only shows whole schemes. Legacy half-scheme state / old presets can still be read, previewed and applied (compatibility), but are no longer shown as selectable half schemes. If you previously applied temporary overrides through the old Custom Note flow, applying a new whole scheme or saving an asset / scheme in `Custom Note schemes` clears those overrides; an outline judgement line also redraws from the new Tap silhouettes, while **Combo / Hit are unaffected**. To design Notes, switch to the `Custom Note schemes` sub-tab on this page; `Tweaks` has only the three sub-tabs Combo / Hit / Judgement line style.

### Score Percent

Two styles; click **Apply Score Percent** to write them (the original + `@2x` are copied together):

- **Default (top right)**: the percent sign sits at the top right, below the score.
- **Middle (wide transparent bar)**: in lazer, `score-percent.png` is the `%` glyph at the end of the accuracy text and is drawn at the texture's intrinsic size — the wider the image, the further left the accuracy digits are pushed. It is not stretched with the aspect ratio and not forced to the centre.

### Selection Mod

Two styles; click **Apply Selection Mod** to write them:

- **Full version**: icons with the full mod names.
- **Simple version**: simplified icons.

### Saving your setup from this tier

After tweaking Notes / Score Percent / Selection Mod, to restore them with one click later: go back to **Preset** in Tier 1 → `New preset` → tick **Notes / Score Percent / Selection Mod** (also tick `skin.ini` if you want the layout / judgement line saved) → Save. Applying this preset later restores the whole setup.

---

## Tier 3 | Deep customization (.ini editor / Tweaks)

> For: players who want to change lane widths / judgement-line position, edit `skin.ini` parameters directly, or create and save Note shapes/whole schemes, tune judgement-line style, Combo, and Hit.
> Tabs used: **.ini editor, Tweaks; plus the `Custom Note schemes` sub-tab of Notes**. Read "Know the skin first" before changing anything.

### Know the skin first (assets & naming)

**What the skin root looks like:**

```
7912 v1.5/
  skin.ini                    # all configuration (column widths, judgement-line position, colours, NoteImage paths…)
  tweaks.json                 # applied parameters plus Notes shape/palette/scheme libraries
  Assets/                     # read-only assets; the program never modifies this
    Notes/<palette>/<scheme>/ # compatibility assets for old presets/skins; LN body L is normalised
      mania-note1.png / 2.png / S.png        # tap itself
      mania-note1H.png / …                   # LN head H (when the scheme provides one)
      mania-note1L.png / … or L-0..-11.png   # LN body L (single image, or o2jam's 12-frame animation)
    JudgementLine/
      mania-stage-hint.png    # line judgement-line texture (default)
      empty.png               # 1×1 transparent (used as StageHint in outline style to turn off the line)
  Custom/                     # the only writable derived area; created/maintained by the program (do not delete orig/ or cache indexes by hand)
    NoteStudio/
      rendered/<scheme-id>/   # generated general-scheme PNGs; copies made when a special scheme is applied (Tap/H/L; animation frames)
      fixed/<fx-id>/          # source bitmaps for imported or legacy special schemes
    NoteCustom/               # kept only for legacy Custom Note compatibility
    JudgementLine/            # dynamically generated rings/frames (ring-circle-* / ring-shape-*, with -glow; cache manifest)
    orig/combo/               # Combo factory snapshot (saved the first time Combo adjustments are applied)
    orig/hit/                 # Hit factory snapshot
```

**Naming you must know:**

- **The three note types 1 / 2 / S**: they are not "which column", but three texture types — normal / second / special column. How each key count maps to them is decided by the skin layout: for example, 4K actually uses `1,1,2,2` (no S), while the middle lane at 3K / 5K is S. That is why the `Custom Note schemes` sub-tab's 3×3 grid is split by note type, not by physical lane.
- **mania-note suffixes**: `mania-note1/2/S.png` is the tap itself; `…H.png` is the LN head; `…L.png` is the LN body; `…T.png` (in the skin root) is the shared transparent tail texture (T), 256×1 transparent by default and not something you need to change per scheme.
- **T exists only once, in the skin root**: `mania-note1T.png / mania-note2T.png / mania-noteST.png` are the global transparent tails; preset `skin.ini` files do not write `NoteImageXT` mappings.
- **Names in `skin.ini`**: `NoteImageN` is that column's tap, `NoteImageNH` is its LN head, and `NoteImageNL` is its LN body (N is the physical column number, starting at 0). These are the fields changed by the `.ini editor` and by applying a new scheme on Notes (new schemes point at generated images under `Custom/NoteStudio/rendered/`). When editing paths yourself, remember: `NoteImage0` is column 1, not "note 1".
- **`Assets/` is read-only, `Custom/` is writable**: all replacements and generated images go into `Custom/`; original images and preset images are never modified. `Custom/NoteStudio/` is the new scheme output area, while `Custom/NoteCustom/` exists only for legacy Custom Note compatibility. `Custom/orig/` is the factory reference for Combo/Hit, and the indexes in `Custom/JudgementLine/` are the ring/frame cache — do not delete them by hand; use **Restore defaults** or **Restore last backup** when you need cleanup.
- **Shapes, palettes and rendering**: a general shape is a colourless alpha mask or geometry; a palette file holds nine RGBA slots plus one shared outline colour. Rendering takes each target's colour and alpha from its slot rather than tint-multiplying, and `Custom/notes/` is no longer generated. The next section explains general versus special schemes.

### Shape specifications and schemes (Notes in depth)

**Shapes and palettes are two layers of data:**

- A shape describes only an alpha mask or geometry (width/height/radius/outline width), with no colour. Built-in shape masks live in the program's `data/note_masks/*.png` and total about 85 KB. A unified shape saved by `Save as shape…` is the whole nine-grid: one record holds the Tap T row + H row + LN L row geometry (`ln_base` base shape, three L widths, three H geometries, Tap width/height/radius, shared outline width; internal kind `both`), with no colour or opacity.
- A saved unified shape appears under the same name in both the `Tap silhouette (built-in presets)` and `LN silhouette (built-in presets)` lists of `Preset Note schemes`: both columns can select it (taking its Tap and LN halves together), or each column can select a different shape; it can still pair with any palette to form a whole scheme. Legacy custom Tap-only / LN-only shapes remain compatible.
- A palette file stores a 3×3 set of nine RGBA slots — Tap `1/2/S`, H `1H/2H/SH`, L `1L/2L/SL` — plus one **shared outline colour** (default `#ffffff`; outline alpha follows the target body's alpha). Each slot has its own colour and alpha; new palette colours default to RGBA alpha 100% (255).
- **Colour sources:** Tap uses the Tap slot and H uses the H slot; the solid Ls of `LN- square / LN- nail / LN- percy / LN- circle` use the L slot; `LN- gradient`'s L takes its colour from the L slot and keeps a vertical alpha gradient (transparent tip → 50% peak); the thin-line Ls of `LN- line / LN- dash / LN- classic` keep using the H slot, matching the LN head's colour and transparency to preserve their original look.
- The built-in palette slots keep their original alpha: Pastel Tap / H / L slots are 80% / 100% / 50%; Vivid and Monochrome are 100% / 100% / 50%. You can create, edit, save and delete custom palettes and shapes; existing schemes do not change when their source assets are later edited or deleted.

**Whole schemes and special schemes:**

- A **whole scheme** is a snapshot of the current palette + Tap silhouette + LN silhouette, frozen when generated; one record internally stores two hidden Tap / LN half snapshots, and the UI only shows whole schemes under “My schemes”. Source palettes / shapes remain and can be deleted separately; later palette or shape edits do not change an existing whole scheme.
- A **special scheme** is fixed colour artwork from one of three sources: built-in `O2jam style`, an imported external special PNG folder, or a special scheme already present in legacy state. It can still be previewed, applied and saved with presets and does not take part in palette, outline or shape replacement. External whole-package artwork can only be imported as a special scheme, not split into the general shape/palette libraries; Custom Note schemes only save palettes, shapes or whole schemes and cannot create new special schemes.
- Applying a scheme generates PNGs under `Custom/NoteStudio/rendered/<scheme-id>/` and points `skin.ini`'s `NoteImage*` fields there; on a later apply, old generated images are collected by the existing backup/snapshot mechanism. Source bitmaps for imported or legacy special schemes live in the skin's `Custom/NoteStudio/fixed/<fx-id>/`; applying only copies them read-only to `rendered/<fx-id>/`, switching schemes never deletes the source library, and presets pack the source bitmaps along with the preset.

**Unified LN body L geometry (same for all palettes):**

| Shape | L canvas / visible width | Normalisation |
|---|---|---|
| `LN- square` | 42×32800; visible 40 (x=1–40, 1 transparent px on each side) | L is solid colour from the palette's L slot (50% / 128 in built-in palettes); the old 32 width (Pastel / Vivid) is now 42 |
| `LN- gradient` | 42×32800; visible 40 (x=1–40, 1 transparent px on each side) | L keeps its vertical alpha gradient (transparent tip → 50% / 128 peak, colour from the palette's L slot); the old 32 width (Pastel / Vivid) is now 42 |
| `LN- nail`, `LN- percy`, `LN- circle` | 128×32800; visible 104 (x=12–115) | L alpha comes from the palette's L slot (50% / 128 in built-in palettes); nail goes from 100 visible to 104; percy / circle go from a 138 canvas to 128 |
| `LN- line` / `LN- dash` / `LN- classic` | about 18 / about 17 visible; classic is 42×1 | Excluded from the 104 normalisation; L keeps using the palette's H slot (same colour and transparency as the LN head H) |
| `LN- o2jam` (special) | Fixed 256×1 animation, 12 frames per target | Kept as shipped; 36 frames over 3 targets |

The original 138 width of `LN- percy` and 128 width of `LN- nail` were only historical canvas differences; both are normalised to 128 / 104. `LN- gradient`'s H keeps its own alpha gradient, and its L also restores a vertical alpha gradient (transparent tip → 50% peak, colour from the L slot); all other new outlines and bodies are solid colour with no gradients, preserving only antialiased edge alpha; L has no outline at all.

The read-only `Assets/Notes/<palette>/<scheme>/` files still ship for old presets/skins and have been updated accordingly. `LN- gradient`'s L keeps its restored vertical alpha gradient (transparent tip → peak normalised to 50% / 128, colour from the L slot); the L normalisation for `LN- square / nail / percy / circle` stays as in the table above. `LN- line / LN- dash / LN- classic` Ls have their original colours and alpha restored, matching the H slot (under Monochrome: `#99ccff`, 100%), not dark blue at 50%.

### .ini editor

On the left is a **live preview**; on the right are the **parameter table** and **parameter help**.

**Top controls:**

| Control / button | What it does |
|---|---|
| **Keys** | 1–18K; switching changes the preview and the parameter table to that key count's `[Mania]` section |
| **Client** | `stable` / `lazer` (affects some parameter help and hints) |
| **Aspect** | Preview screen aspect ratio: `16:9` `16:10` `4:3` `5:4` `5:3` `25:16`, or type `1600x1024` / `1.5625` |
| **Layout** | Chooses the baseline used by **Apply Layout** / the **ColumnWidth generator**: `Fixed Lane` / `Fixed Playfield` (see the table below); it does not recognize the current ini and does not change the preview or file automatically |
| **4+6K** | Used with the buttons above: only 10K uses the special 4+6 layout (10 lanes of width 100 + negative spacing overlap). On opening / refreshing the ini it reflects whether 10K already has a negative `ColumnSpacing`; the Layout dropdown is not auto-synced |
| **Apply Layout** | Writes the baseline selected in the Layout dropdown into the root `skin.ini` (all key-count sections; handles 10K too when 4+6K is ticked) |
| **Refresh** | Rereads the root `skin.ini` and discards un-applied pending edits; only the 4+6K checkbox is synced — the Layout dropdown keeps the baseline you selected |

**Layout rules (the two generic baselines for `Apply Layout` and the ColumnWidth generator):**

| Layout | Rule |
|---|---|
| **Fixed Lane** | All key counts: `ColumnStart = 85`, each lane **57** wide (9K total width 513, right edge 598); 10–18K are also 57, and osu! scales the overflow itself |
| **Fixed Playfield** | Total width = `456 × 0.618` (1–9K) / double that (10–18K); each lane = total width ÷ key count, rounded; `ColumnStart = 326 − total width/2` (326 is the 16:9 golden-section point at 61.8% from the right); 4K = width 70 / start 186 |

> **Special preset geometries (not separate Apply Layout options):** the two round-skin presets belong to the Fixed Playfield family but use the **480 base** (`480 × 0.618 ≈ 296.6`): 4K = 74 wide / start 178, HitPosition 475; For Mapper belongs to the Fixed Lane family but uses **33** per lane (centred at 1–16K, right-aligned at 17/18K), HitPosition 475. These live only in the presets' `skin.ini` snapshots.
>
> The Layout dropdown and 4+6K **do not identify or classify the current ini**: they only choose which baseline **Apply Layout** and the **ColumnWidth generator** use. Changing the dropdown does not change the preview, parameter table, or file — it only updates the generator hint; the table and preview always show the actual values in `skin.ini` (plus your pending edit).
>
> Only clicking **Apply Layout** writes the selected baseline into every key-count section — in essence it resets the layout to the generic baseline. So clicking it while a round-skin / For Mapper preset is loaded overwrites 74/178 or the 33 narrow lanes with 70/186 or 57. To tweak just one thing, edit the parameter directly or use the **ColumnWidth generator** below.
>
> In the default presets, the Bar family puts the judgement line at 456; this skin's Circle-family presets put it at 475 (room for the ring glow below); For Mapper uses judgement line 475 and narrow lanes of 33.

**Working with the parameter table:**

- **Click a row**: an edit field for that parameter + parameter help appears below (including osu!'s official default, stable/lazer differences).
- **Change the value**: the preview updates immediately (pending), but **nothing is written to the file**.
- **Press `Apply` (in the parameter area) or Enter**: writes the value into the current key-count section of the root `skin.ini` (only that line changes; the rest of the formatting is preserved).
- **Switch Keys / Refresh**: pending un-applied edits are cleared (switching Layout / 4+6K only updates the generator hint and does not clear pending edits).

| Button | What it does |
|---|---|
| **Apply (parameter area)** | Writes the one parameter currently being edited into the current key-count section |
| **Apply Layout** | Writes the whole layout geometry (ColumnStart/ColumnWidth/ColumnSpacing/ColumnLineWidth, etc.) into all key-count sections |
| **Refresh** | Rereads `skin.ini`; discards un-applied changes |

> Remember to press `Apply` after editing a parameter, otherwise it is only a preview; switching Keys or refreshing clears the pending value (switching Layout / 4+6K does not).

**ColumnWidth generator:**

When the `ColumnWidth` row is selected, a "ColumnWidth generator" appears below the edit box. It uses the **Layout** dropdown above as its mode; enter a whole number and click **Generate & Apply** to write all key-count sections at once:

| Mode | The number you enter | Generation rule |
|---|---|---|
| **Fixed Lane** | The width of each lane | Every key count uses this lane width; `ColumnStart = 85` |
| **Fixed Playfield** | The panel total width for 1–9K | 4–9K: each lane width = total width ÷ K, rounded; 10–18K: total width is **doubled**; **1–3K: lane width is fixed to the 4K lane width** (not total ÷ K); `ColumnStart = 326 − actual total width (lane width × K)/2` |

- Scope: applies to **4–18K** in one go; 1–3K follow 4K as in the table (Fixed Lane also uses the width you entered).
- It also writes `ColumnStart`, clears negative `ColumnSpacing`, and writes `SplitStages` / `ColumnLineWidth` per the baseline; `NoteImage`, colours, and `HitPosition` are left alone. Example: Fixed Playfield `300` → 4K 75 wide / start 176; 1–3K all 75 wide; 5K 60 / 176; 9K 33 / 178; 10K 60 / 26; 17K 35 / 29; 18K 33 / 29.
- Validation: Fixed Lane accepts integers **1–480** (per-lane width); Fixed Playfield accepts integers **4–1600** (1–9K total width). Invalid input shows a warning and writes nothing. With a very small total width (e.g. 4), each lane width is clamped to at least 1, so zero-width lanes are never generated.
- **4+6K**: when ticked and 10K is already in the special 4+6K layout, the generator leaves 10K untouched and only changes the other K values; if 10K is not yet 4+6K, it first generates the special 4+6K 10K layout. With 4+6K unticked, 10K is generated as a normal 10K and the standard NoteImage mapping is restored.
- Each **Generate & Apply** is a separate operation (one snapshot, undoable via **Restore last backup**); with an outline judgement line active it auto-follows, and on failure it reports and falls back to the line style.

> If the outline judgement line is active, changing `ColumnWidth` / `HitPosition` / applying a layout / generating column widths regenerates the rings/frames for the new geometry automatically; generation failure (including an invalid, missing, or out-of-range ColumnWidth outside 1–480) switches back to the line style and reports it in the status bar.
>
> **Only Pastel Palette ships 4+6K assets**: enabling 4+6K under Vivid / O2jam etc. temporarily uses Pastel's 4+6K atlas for 10K; turning 4+6K off restores the standard mapping for the original palette.

### Custom Note schemes

`Custom Note schemes` is the left-hand sub-tab of the **Notes** tab, alongside `Preset Note schemes`; on the right is the 7K big preview shared by both sub-tabs. This is the workshop for editing palettes, sculpting new shapes / outlines or saving new assets — and it is the only palette editor. The instructions, outline row, LN base-shape row, save menu + hint, and nine-cell design controls are laid out for the narrower left column; the shared preview on the right shows the nine-grid draft live as a 7K Tap + LN + outline preview. The divider between the left column and the shared preview can be dragged to resize the preview horizontally, and the preview redraws at the new width. The nine-grid editor supports RGB / HSL / OKLCH, hex / the colour picker, an opacity slider, and width, height, corner radius and shared outline controls; `Edit current palette…` or `New palette…` on the preset page load the palette here, and when done you save it with `Save current design as… ▾` → `Save as palette…`. This tab also cannot apply or restore overrides on the current skin directly; the old implementation is kept only for old-preset/old-state compatibility, with no UI entry.

**Nine-cell design controls (by note type, 3×3):**

| Row | Cells | Adjustable parameters |
|---|---|---|
| Tap | `1 / 2 / S` | colour, width, height, corner radius, opacity |
| LN head H | `1H / 2H / SH` | colour, width, height, corner radius, opacity |
| LN body L | `1L / 2L / SL` | colour, width, opacity |

- Tap / H default to white, width 100%, height 50%, radius 0% and **opacity 100% (255)**. Aspect ratio is locked to the visible w:h (2:1) by default; width/height can be 0 (invisible, still draggable back; at 0 the last non-zero ratio is kept); radius 100% = `min(w,h)/2`. Each cell keeps its own values when you switch cells.
- LN bodies default to white and **opacity 100%**, with width taken from the visible proportion of the current LN base shape. Each cell only edits colour, width and opacity. The solid Ls of square / nail / percy / circle use the L slot; `LN- gradient`'s L takes its colour from the L slot and keeps a vertical alpha gradient (50% peak); the thin-line Ls of `LN- line / dash / classic` keep using the H slot, preserving their original match with the LN head's colour.

**Shared outline (Tap and H only):**

- `Outline width (% of shortest side):` 0–45, where 0 = off: the shape's outermost alpha contour is eroded inward; the remaining outer rim takes the shared outline colour and the interior takes the body colour, merged into one RGBA image rather than a solid fill with an outline layer stacked on top. Thickness is a percentage of the target's shortest side and scales proportionally on high-resolution redraws, not in old pixel units. Values outside 0–45 are rejected.
- `shared outline colour` defaults to pure white and is saved with the palette. Outline and body each use a solid colour and share the whole image's alpha (determined by the target slot's colour alpha). **L has no outline at all.**
- The nine-grid draft is shown live in the shared 7K big preview on the right (Tap + LN + outline); the draft and final PNG both use the same `render_recipe` renderer (likewise eroding inward from the alpha outer contour).
- The nine-grid hint follows the draft state: unchanged cells read **Not customized — follows the current Notes scheme.**; a modified draft reads **Draft changed — kept in these nine cells; click the green “Save current design as…” button to save it as a palette, shape or whole scheme.** This page has no separate Apply button: edits to the nine cells are kept automatically as a draft; saving assets uses the green `Save current design as… ▾` menu, and actually applying to the skin happens back in `Preset Note schemes` via `Generate & apply (Tap + LN)` / `Apply selected scheme`.

**LN base shape and H geometry:**

- The `LN base shape` dropdown lists `LN- square / LN- nail / LN- percy / LN- circle / LN- classic / LN- line / LN- dash` and remains part of the unified shape: it chooses the base mask used by the LN half when saving a shape.
- The LN half of a unified shape always brings its own H geometry from the nine-grid: the H's shape, width/height and radius come from the 1H/2H/SH parameters, while its colour and alpha come from the palette's H slots.

**The `Save current design as… ▾` menu (saves to the general libraries):**

| Menu item | Design values saved | Result |
|---|---|---|
| `Save as palette…` (9 colours + outline, reusable with any shape) | Nine-grid colours and current opacity as RGBA + current shared outline colour | Added to the quick-palette library |
| `Save as shape…` (all nine cells: Tap + H + LN geometry, reusable with any palette) | All nine-grid geometry: the Tap T row and H row width / height / radius, the three L widths + `ln_base` base shape + shared outline width; colour and opacity are excluded | Saved as one unified shape record (internal kind `both`, with both a Tap half and an LN half); the same name appears in both the Tap silhouette and LN silhouette lists |
| `Save as whole scheme…` (ready to use: fixes current shape + palette) | The Tap half + LN half of that same unified shape plus the current palette, saved directly as one whole scheme | Adds that shape and palette to the general libraries and saves one whole scheme directly (with its hidden half snapshots underneath); shown in the `Preset Note schemes` “My schemes” list to select / apply |

- **Shape / whole scheme versus special schemes:** `Save as shape…` saves only the whole nine-grid geometry (no colour or opacity); colours are saved separately as a palette. After saving, the same shape name appears in both the Tap silhouette and LN silhouette lists; both columns can select it or each can select a different shape; legacy custom Tap-only / LN-only shapes remain compatible. `Save as whole scheme…` directly saves the Tap / LN halves of that same unified shape with the current palette as one whole scheme (the UI only shows the whole scheme under “My schemes”; its hidden half snapshots stay internal) and adds that shape and palette to the general libraries. Special schemes remain only for fixed artwork: built-in `O2jam style`, external special PNG folder imports and special schemes already present in legacy state; in-app design uses the three kinds — palette, shape and whole scheme — and cannot create a new special scheme. After saving, select and apply in `Preset Note schemes`.
- **Cleanup on save:** any old temporary Custom Note override (`Custom/NoteCustom` and `note_custom` applied markers) is cleared, while the nine-cell draft values stay; then return to the `Preset Note schemes` sub-tab to apply it.
- **Names:** custom shape, palette and scheme names stay English (for example the `Mono` suffix); no Chinese translations are supplied, and save prompts ask for an English name.
- **Legacy flow:** directly applying/restoring the old Custom Note nine cells exists only in the old implementation (with no UI entry), for old-preset/old-state compatibility; legacy Custom Note snapshots packed in old presets can still be restored by that compatibility path.

### Tweaks

**Tweaks** is a top-level tab with only **3 sub-tabs** (left to right): **Combo / Hit / Judgement line style**. All three sub-tabs share **the same pair of buttons at the bottom right of the page**:

| Button (same position as before) | What it does |
|---|---|
| **Apply** | **Applies only the current sub-tab**; it does not apply edits you have not applied on other tabs |
| **Restore defaults** | **Resets only the current sub-tab to defaults**; it does not touch other sub-tabs' settings, applied state, or unapplied drafts |

- Every **Apply** / **Restore defaults** is a separate operation with its own snapshot; use **Restore last backup** to undo the most recent one.
- **Draft rules**: edit parameters on one tab but switch to another without clicking **Apply** — the draft stays in memory and is still there when you come back. Even if you click **Apply** or **Restore defaults** on another tab, this draft is neither cleared nor applied along with it. **Unapplied drafts are discarded when you close the program** (only states you have clicked **Apply** for are kept). When you apply a preset on the Preset tab, apply a new scheme in the `Preset Note schemes` sub-tab, or restore a backup, the Combo / Hit / judgement-line controls refresh from what is actually on disk, and unapplied drafts are cleared too. The `Custom Note schemes` nine cells are separate design drafts kept when you save assets; directly applying/restoring the old Custom Note has no UI entry and exists only for old-preset/old-state compatibility.
- Each tab's **Restore defaults** only handles itself: Combo returns to white / 100% / 100%; Hit returns all images to factory; Judgement line returns to the line style. To reset all three, click **Restore defaults** once on each of the three sub-tabs. The default presets do not clear your Combo/Hit adjustments (see Tier 1).

#### Combo numbers (one group)

- Colour mode RGB / HSL / OKLCH, opacity 0–100, scale 10–300%, `@2x follows scale` (untick it to adjust `@2x scale` separately); 0/1/2/3 previews.
- Click **Apply** on this tab: `combo-*.png` (including @2x) is written only if the parameters are non-default or Combo was applied before. The first real apply saves the root original images into `Custom/orig/combo/`. Changing only Note/judgement-line settings does not create `Custom/orig/` or touch Combo files.
- Click **Restore defaults** on this tab: copies the factory Combo images back from `Custom/orig/combo/` (if Combo was never applied, it only resets the controls); other sub-tabs are untouched.

#### Mania hit textures (per image)

- Pick `300 / 200 / 100 / 50 / 0 / 300g` from the dropdown; adjust colour / opacity / scale independently for each image. **Switching the dropdown does not lose the other image's edits**: edit 300, switch to 200 and edit it — the 300 draft is still there, and still there when you switch back.
- Click **Apply** on this tab: writes every hit key on the Hit tab that is "non-default or previously applied" together (not only the image selected in the dropdown); the first real apply saves the originals into `Custom/orig/hit/`.
- Click **Restore defaults** on this tab: copies all Hit images from orig back to factory, clears all Hit drafts on this tab, and resets the controls.
- Opacity 100% = fully opaque solid colour; the original Combo numbers are about 20% opaque and Hit about 75%; pushing to 100% makes them fully opaque.

#### Judgement line style

The Judgement line style sub-tab has just two radio options plus `Current: …` / `Pending: …` hints: **Line judgement line style** (default `Assets/JudgementLine/mania-stage-hint`, `KeysUnderNotes: 1`, no KeyImage block) and **Outline judgement line style** (`StageHint: empty`, `KeysUnderNotes: 0`, writes `KeyImageN/ND` per column). Changing the radio only selects; click **Apply** on this tab to write it. Click **Restore defaults** on this tab to return to line style and clear the pending selection (other sub-tabs and their drafts are untouched).

- **No longer circle-only**: outline style draws a ring or rounded-rectangle frame from **each column's currently effective tap silhouette**, one `KeyImage{i}` per column (different columns in the same `[Mania]` section can have different shapes; each section uses its own `ColumnWidth` / `HitPosition`).
  - Ordinary columns: follow the currently effective Tap shape on Notes — a round ball gets the pixel-exact circle recipe (`ring-circle-w{W}-h{HIT}`); other shapes (Tap-bold/light/round/circle etc.) generate a rounded frame / ring from the alpha outer silhouette (`ring-shape-<…>-w{W}-h{HIT}`).
  - Notes schemes with custom shapes: likewise only use the currently effective shape's alpha silhouette / radius / width and height, never its colour.
  - **LN heads H do not take part in the ring/frame**; the outline follows taps only. Changing 1H/2H/SH to another shape does not make the outline hug H.
- **Stroke rule**: outline thickness is fixed at `t = 1.6 × W / 74`. Outer stroke → inner stroke transitions **synchronously on all four sides**: when the gap between the shape and the lane edge is `m ≥ t`, the whole stroke is drawn outside the silhouette (outer stroke); as `m` shrinks, the outer part is clipped by the lane edge to `m` and the remaining `t-m` is drawn inside the silhouette; at `m=0` (100% width) all four sides are inner stroke, flush with the edge without spilling into neighbouring lanes.
- **Auto-follow**: while outline style is on, the following operations regenerate / repoint `KeyImageN/ND` from the latest ini and current tap silhouettes within the same snapshot, and clean up generated images that are no longer needed:
  - clicking **Apply** on this tab again (e.g. after changing the Notes scheme or layout widths);
  - applying a new scheme on Notes (after Tap shapes change);
  - changing `ColumnWidth` / `HitPosition` or clicking **Apply Layout** in the `.ini editor`;
  - applying a preset that changes widths/heights, restoring a backup, etc.
  - If generation fails, it switches back to the line style automatically and says so in the status bar.
- **Do not edit/delete the generated files by hand**: rings/frames and their cache live in `Custom/JudgementLine/` and are generated/cleaned by the program as needed; the read-only `Assets/JudgementLine/ring-circle-*` files are used for factory validation / failure fallback, not as day-to-day runtime files.

#### Notes schemes, legacy Custom Note, and outline judgement lines in presets

- Presets still have **4 categories** (Notes / skin.ini / Score Percent / Selection Mod); there is no fifth category.
- **New whole schemes are saved with presets**: `notes.studio` records the selected whole scheme (with the underlying Tap / LN half-snapshot ids); `note_studio` in the `tweaks/` snapshot stores the palette/shape libraries, schemes, special schemes and applied state (`custom_palettes / custom_shapes / schemes / fixed_schemes / applied`). Applying a preset restores the whole-scheme state and regenerates or links its PNGs. Ring/frame generated images are not packed; they are regenerated on apply from the final Tap silhouettes and W/HIT, avoiding stale sizes or shapes.
- **Legacy formats still work**: the 8 old bundled presets (old `palette / tap / ln` form) stay applicable, and the old `Assets/Notes` assets still ship (thin-line/dash/classic Ls still match H's colour; see "Shape specifications and schemes"). When a preset has no `note_studio`, only its `applied` marker is cleared; the player's palette, shape and scheme libraries are kept. An old preset carrying `tweaks/note_custom/` still restores its generated images and parameters through the old flow; an old preset saved on a Notes baseline (with no legacy Custom Note snapshot) can still clear the current legacy Custom Note overrides. The new Custom Note schemes workflow does not create those legacy overrides directly; the main flow uses the `note_studio` schemes above.
- **Confirmation dialog**: when creating a new preset while the current style is outline, or editing a preset whose saved style is outline, without `skin.ini` ticked → clicking Save pops up `askokcancel`:

  > With the ring judgement line style, you should tick the current skin.ini. Are you sure you want to leave it unticked?

  Cancel → stay in the dialog; OK → save, but the preset **does not include** the judgement-line style or layout-related ring/frame generated images / snapshots (no `skin.ini` stored). Applying that preset does not change the current judgement-line style; it only saves/applies pure image content such as sizes, Notes schemes (or legacy Custom Note), Combo/Hit. Line style does not trigger the dialog. Old presets (without tweaks images / legacy Custom Note state) remain compatible.

---

## Backup & restore (all tiers)

| Feature | What it does |
|---|---|
| **Automatic snapshot** | Before every operation that modifies the skin (applying a preset / applying a Notes scheme / saving, deleting or importing Notes assets / picking a palette / layout / Score Percent / Selection Mod / **Apply** or **Restore defaults** on the current Tweaks sub-tab / editing a parameter in `.ini`…), the entire "writable skin state before the operation" is saved into `backup/latest/`. In Tweaks, all file writes, generation, and cleanup from one **Apply** or **Restore defaults** belong to the same snapshot transaction; if any step fails, the whole batch is rolled back and an error is shown — never half-applied. |
| **Restore last backup** (bottom right of the window) | Switches to the **rightmost, always-present** **Operation log** tab: it lists which files the last operation overwrote/deleted, which files it added, and what changed in `state.json`. The **Restore this backup** button at the bottom right inside the page is what actually restores; with no snapshot, the page shows guidance and disables the button. |
| **Restore = exact undo** | Writes back overwritten/deleted files; deletes files added by that operation (such as generated images or special bitmaps under `Custom/NoteStudio/…`, legacy Custom Note `Custom/NoteCustom/…`, ring/frame generated images, Combo/Hit `Custom/orig/…`); restores `tweaks.json` `note_studio`/`note_custom`/`combo`/`hit` parameters and `state.json` (`last_tap` / `last_ln` / `judge_style`) as well; and refreshes the tabs (Notes selection, Tweaks widgets/judgement line, `.ini editor`). |
| **A restore can itself be undone** | The state before a restore is also recorded as the new `backup/latest`: clicking **Restore last backup** → **Restore this backup** again undoes the restore you just did (the operation name in the log reads "Restore last backup (undo/redo: …)"). |
| **`Custom/orig/`** | Factory snapshots for Combo / Hit, used by **Restore defaults** on their respective tabs (and inside the snapshot scope). |
| **Legacy Custom Note cleanup** | Direct nine-cell apply/restore defaults exists only in the old implementation (with no UI entry), for old-preset/old-state compatibility. In the main flow, applying a new scheme in `Preset Note schemes` or saving an asset/scheme in `Custom Note schemes` clears old temporary overrides while keeping the nine-cell draft, judgement-line style and Combo/Hit. |

**What a snapshot records:**

- **Status bar vs. Operation log**: the bottom status bar gives one line of transient feedback for the current page (`Ready.`, Applied, Restored, Saved, switched, error…); it lists no files, no times, and cannot restore. The **Operation log** page is the persistent record of the last operation plus the restore entry point.
- **Scope**: **all top-level files** in the skin root (`skin.ini`, `tweaks.json`, Combo/Hit, score-percent, selection-mod icons…) + `Custom/**` (scheme output and special bitmaps in `NoteStudio/`, legacy `NoteCustom/` images, factory snapshots in orig, rings/frames and cache in `JudgementLine/`) + `state.json`.
- **Excluded**: read-only assets (`Assets/Notes`, `Assets/JudgementLine`, etc.), presets, `settings.json`, and the program itself.
- **No change = no slot consumed**: an operation that produced no change at all (for example clicking **Restore defaults** while everything is already default) does not overwrite the previous snapshot.
- **All extra files are removed on restore**: on restore, any file in scope that exists now but not in the snapshot (including files you manually placed there after the operation) is deleted — the "Added files" section of the log lists them one by one; read it before restoring.
- **One slot**: `backup/latest/` keeps only the most recent operation; there is no history stack, and older states cannot be restored.
- **Cleared on skin change**: after changing the output root / relocating in Settings, the old snapshot is cleared (so a backup from skin A is never restored into skin B).

> A full snapshot is about 206 files / 1 MB (larger after applying Notes schemes, using legacy Custom Note or generating ring/frame images, and adjusting Combo/Hit). That is what lets restore do "what the log says will be restored, is restored".
>
> To get back to a clean default: click **Restore defaults** once on each of the three sub-tabs (Combo / Hit / Judgement line style) in **Tweaks**, then choose your Notes scheme or apply a default preset (default presets do not clear Combo/Hit adjustments). Do not delete `Custom/orig/` by hand; without it there are no factory images to restore.

---

## Notes / FAQ

1. **Press Apply when you're done**: for recolouring or a new palette, start with `Edit current palette…` / `New palette…` in `Preset Note schemes`: they load the palette into the nine-grid editor in `Custom Note schemes` (the only palette editor). Change colours / opacity / outline there, then save with `Save current design as… ▾` → `Save as palette…` and go back to `Preset Note schemes` to select and apply it. Just clicking palette cards or shapes only changes the candidate; to write to the skin, press `Generate & apply (Tap + LN)` or `Apply selected scheme` (for special schemes, `Apply special`). To change only Tap or LN colours, edit the matching slots in the nine-grid editor (Tap `1/2/S`, H `1H/2H/SH`, L `1L/2L/SL`), save a new palette and pair it into a new whole scheme. `Custom Note schemes` has no separate Apply button: edits to the nine cells stay automatically as a draft; save a shape with `Save as shape…` (all nine-cell geometry at once) or a whole scheme with `Save as whole scheme…`, then apply them back in `Preset Note schemes`. **Apply / Restore defaults** in `Tweaks` affect only the **current sub-tab**; unapplied edits are kept only in memory for this run and are lost when the program closes.
2. **Apply Layout ≠ Apply in the parameter area**: the former writes the whole layout (all key counts); the latter writes one field for the current key count.
3. **One palette + one shape set = one whole scheme**: ① palette colours are shared by Tap / H / L; to change only Tap or LN colours, edit the matching slot in the nine-grid editor and save a new palette / pair a new whole scheme. The ③ “My schemes” list contains whole schemes only; selecting one loads its snapshot into the candidate preview and formula, and `Apply selected scheme` is what writes it. Drag the divider at the left edge of the shared preview on the right to resize it horizontally; it shows the current candidate or the nine-grid draft.
4. **Do not run two instances at the same time** (they would both write `skin.ini` and backups).
5. **Switch skins or restart osu! after applying**: osu! caches textures. stable reads the `Skins` folder directly — just reload the skin in-game; lazer works on a **copy made at import time** (it does not read the skins directory live), so after updating, delete the old entry / re-import the new skin, otherwise you will still see the old look from when you imported it.
6. **Aspect** is in the `.ini editor` top toolbar (preview only; it does not change the size of Score Percent textures).
7. **The only writable area is `Custom/`**; `Assets/` is read-only. Do not delete `Custom/orig/` (factory snapshots) or the cache indexes in `Custom/JudgementLine/` by hand; **Restore defaults** or applying a new Notes scheme cleans up generated images that are no longer needed, and all originals stay untouched in the read-only `Assets/`.
8. **Presets grow in size**: modified images from Combo/Hit, etc. are copied into the preset folder (only the modified ones); new Notes schemes save shape/palette snapshots and are regenerated on apply.
9. **Moving the program**: `presets/`, `settings.json`, and `state.json` live in the program folder; copying only the exe will not bring your presets along. In standalone mode the skin path is stored as an absolute path; if you move osu!, use `Settings…` → `Relocate / re-detect all paths`.
10. **Old presets / old backups**: the 8 old bundled presets and old presets without the new `note_studio` data still apply; an old preset with no `note_studio` only clears the Notes `applied` marker and keeps your palette/shape/scheme libraries. If a preset name is cut off by an IME in rare cases, select the preset and use `Edit` to rename it.

---

## File structure

```
7912 Skin Customizer/
  SkinCustomizer.exe    # packaged main program
  skin_customizer.py    # source
  data/
    note_studio.py      # shapes / palettes / schemes / specials / rendering / apply
    note_studio_ui.py   # Notes page, Preset Note schemes and shared 7K big preview
    note_designer_ui.py # Custom Note schemes (the only palette editor) and its save menu
    note_masks/*.png    # built-in shape alpha masks (about 85 KB)
  README-zh.md / README-eg.md
  presets/              # presets (travel with the program)
  backup/               # one-slot snapshot: latest/{manifest.json, files/, state.json}
  settings.json         # paths + language
  state.json            # last applied tap/LN + judgement-line style
```

Skin root (`7912 v1.5/`):

```
skin.ini                # root configuration (written by the .ini editor)
tweaks.json             # applied parameters plus Notes library/scheme state (Combo/Hit, note_studio…)
Custom/                 # the only writable derived area (created on first scheme apply / import / Combo, Hit tweak / outline apply; inside snapshot scope)
  NoteStudio/
    rendered/<scheme-id>/ # generated general-scheme PNGs; copies made when a special scheme is applied (Tap/H/L; animation frames)
    fixed/<fx-id>/      # source bitmaps for imported or legacy special schemes
  NoteCustom/           # kept only for legacy Custom Note compatibility
  orig/combo/           # Combo factory snapshot
  orig/hit/             # Hit factory snapshot
  JudgementLine/        # dynamically generated rings/frames (ring-circle-* / ring-shape-* + cache manifest)
Assets/                 # read-only assets
  Notes/ …              # originals (likewise for score-percent / selection-mod)
  JudgementLine/        # line mania-stage-hint, empty; ring-circle-* for validation / failure fallback only
```

---

## Want to know "why it's designed this way"?

This guide covers only **how to use it and what is in it**. For the design thinking, reading trade-offs, and why the geometry/opacity values are what they are, see the companion design notes: **[7912的osu!mania 皮肤设计经验帖.md](7912的osu!mania%20皮肤设计经验帖.md)** (in Chinese; for skin designers and curious players — not required reading before using the tool).
