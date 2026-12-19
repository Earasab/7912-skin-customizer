# 7912 v1.5 Player Guide — Skin & Skin Customizer

**7912 v1.5** is an osu!mania skin; **7912 Skin Customizer** is the graphical customization tool bundled with it. You don't need to copy files by hand to swap textures, apply presets, edit `skin.ini`, or make deeper customizations.

This guide only answers player questions: **what is in this skin, how does each tab work, and how do I undo changes?** For the "why was it designed this way", see the design notes linked at the end.

> Not sure how much you want to change? Look at the table below first and read only the tier you care about.

| If you only want to… | Read | Tabs used |
|---|---|---|
| Pick a ready-made look and start playing | **Tier 1** | Preset |
| Quickly change tap textures, Score Percent style, or the mod icon set | **Tier 2** | Notes, Score Percent, Selection Mod |
| Change lane / judgement-line layout; customize Note, judgement-line style, Combo, or Hit | **Tier 3** | .ini editor, Tweaks |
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

- **7 tabs at the top** (left to right), matching the three tiers:

| Tab | Tier | In one sentence |
|---|---|---|
| **Preset** | Tier 1 | Pick a ready-made setup |
| **Notes** / **Score Percent** / **Selection Mod** | Tier 2 | Quickly swap textures and styles |
| **.ini editor** / **Tweaks** | Tier 3 | Edit layout and ini parameters; customize Note / judgement-line / Combo / Hit |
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

| Preset | Palette | Tap scheme | LN scheme | Width scheme | Judgement line Hit | Who it is for (one sentence) |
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

### Creating / editing presets

A preset = one complete setup. By default it can store four categories (at least one must be ticked to save):

- **Notes**: palette + Tap scheme + LN scheme
- **skin.ini**: a full `skin.ini` snapshot (column widths, ColumnStart, HitPosition, `[Colours]`, judgement-line mode, etc.)
- **Score Percent**: the selected Score Percent style
- **Selection Mod**: the selected mod icon version

In addition, **modified textures are saved automatically**: Combo / Hit adjustments, Custom Note generated images and parameters (`tweaks/`); untouched ones only keep their paths and are not copied. You can also name the preset, write notes, and choose a cover image.

- To change a saved preset: select it → `Edit` → change name / notes / cover, or untick / re-tick categories. To make a category use "whatever the tabs currently show": untick it, tick it again → `Save`.
- Applying a preset is a "full restore": `[General]`, `[Colours]`, judgement-line position, and judgement-line style all return to the saved values. If you only want to change column widths, don't use a whole preset — go to `.ini editor` in Tier 3.
- **The default presets do NOT clear your Combo / Hit customizations automatically**: the 8 bundled presets do not pack Combo/Hit adjusted images, so applying them only restores Notes / layout / Score Percent / Selection Mod (plus any Custom Note packed with the preset). Combo/Hit adjustments you applied earlier stay. To return Combo/Hit to factory state, go to the corresponding sub-tab in **Tweaks** and click **Restore defaults**.
- If a preset stores Custom Notes: applying it restores the generated images and parameters together; a preset saved on a Notes baseline clears the current Custom Notes when applied. Outline judgement line is not a separate category — it is written in `skin.ini` and saved/restored with that snapshot. **Saving an outline style without ticking `skin.ini`** pops up a confirmation dialog (see "Custom Notes and outline judgement lines in presets" in Tier 3).
- **Use English letters / digits for preset names, or make sure your IME has committed the text**: with a Chinese IME, an uncommitted name may be saved as pinyin or the old name; select the preset and use `Edit` to rename it after saving.

---

## Tier 2 | A little customization (Notes / Score Percent / Selection Mod)

> For: players who want a different tap texture style, Score Percent style, or mod icons, without touching layout, ini, or deep texture tweaks.
> Tabs used: **Notes, Score Percent, Selection Mod** (left to right).

### Notes: swap tap and long-note textures

This tab combines "palette + Tap scheme + LN scheme" into the look of your keys. The preview on the right shows taps (1/2/S), LN heads (1H/2H/SH), and LN bodies (1L/2L/SL) separately.

**Order of operations:**

1. Choose a **Palette** first.
2. Pick a **Tap** style on the left → click **Apply Tap**.
3. Pick an **LN** style on the right → click **Apply Long**.
4. Enter the game / reload the skin to check.

> Recommended order: **apply Tap first, then Long** (LN heads have higher priority; if you apply them in the wrong order, a confirmation dialog appears).

**Palette:**

- **Monochrome**: monochrome blue family.
- **Pastel**: pastel / white family, visually softer.
- **Vivid**: vivid colours, pairs with the o2jam animated LN body.

The Tap / LN schemes available differ slightly per palette; the dropdown only shows the schemes that exist for the current palette. Common starting points: `Pastel + Tap- bold + LN- square` (same as For NEW players), `Monochrome + Tap- light + LN- classic` (same as For Mapper), `Pastel + LN&Tap- circle` (Default - Circle, round skin).

**Tap schemes (tap / LN head):**

| Scheme | Traits |
|---|---|
| `Tap- bold` | Thick block / brick-shaped tap; used by Default, For NEW players, For Percy, etc. |
| `Tap- light` | Thinner, lighter tap; used by For Mapper |
| `Tap- round` | Rounded tap shape |
| `Tap- o2jam` | O2jam-style tap; used by O2jam style (under the Vivid palette) |
| `LN&Tap- circle` | **Tap + H + L in one** round-ball scheme; selecting it provides both the tap and the round-ball LN (used by Default - Circle, For LN WALL - Circle) |

**LN schemes (long notes):**

| Scheme | Shape | Notes |
|---|---|---|
| `LN- classic` | Classic 1px | Classic LN with both H and L only 1px high; available in Monochrome and Pastel; used by For Mapper |
| `LN- o2jam` | Classic 1px · animated | L is a 12-frame animation (`-0…-11`); H is also 1px; Vivid only; used by O2jam style |
| `LN- square` | Short-body · base | Used by For NEW players; the pixel-exact head-to-tail baseline |
| `LN- nail` | Short-body · nail | Nail-shaped body tuned from square; used by Default - Bar |
| `LN- percy` | Short-body · PERCY | PERCY-style body shortened by about 100 px; used by For Percy Players |
| `LN&Tap- circle` | Short-body · round body | Round-ball tap/H/L in one; used by Default - Circle, For LN WALL - Circle |
| `LN- gradient` | Short-body · gradient | Semi-transparent gradient body |
| `LN- line` | Short-body · solid thin line | Solid thin-line body (128 px wide); Monochrome only; used by For LN WALL - Bar |
| `LN- dash` | Short-body · dotted thin line | Dotted white thin-line body (128 px wide); Pastel only; used by For LN WALL - Circle |

Two community terms:

- **Short-body ("投皮")**: a 32768-pixel ultra-long body (the community term; often called a PERCY skin in English) — it visually shortens the LN and eases reading pressure.
- **Classic 1px ("古典皮")**: classic schemes where both H and L are 1px high (classic / O2jam styles).

**Where the LN head (H) comes from:** if an LN scheme ships its own H, it uses that (e.g. o2jam, classic, circle); otherwise it uses the Tap scheme's H. When changing schemes, just follow "apply Tap first, then Long"; if a conflict confirmation appears, follow its prompt.

**Applying a Notes baseline overrides Tier-3 customizations:** **Apply Tap / Apply Long** only write the baseline Notes textures. If you previously made **Custom Notes** in Tier 3, applying here clears all Custom Note overrides (the nine cells return to default and generated images are removed); the **Outline judgement line style** stays and automatically redraws the rings/frames for the new baseline tap silhouettes; **Combo / Hit are unaffected**. So it is best to settle on your Notes baseline first, then do Tier-3 customizations.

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

> For: players who want to change lane widths / judgement-line position, edit `skin.ini` parameters directly, or customize Note, judgement-line style, Combo, and Hit.
> Tabs used: **.ini editor, Tweaks**. Read "Know the skin first" before changing anything.

### Know the skin first (assets & naming)

**What the skin root looks like:**

```
7912 v1.5/
  skin.ini                    # all configuration (column widths, judgement-line position, colours, NoteImage paths…)
  tweaks.json                 # applied Tweaks parameters (Combo/Hit/Custom Note)
  Assets/                     # read-only assets; the program never modifies this
    Notes/
      Monochrome Palette/ · Pastel Palette/ · Vivid Palette/
        Tap- bold/ · Tap- light/ · Tap- round/ · Tap- o2jam/ · LN&Tap- circle/
        LN- classic/ · LN- square/ · LN- nail/ · LN- percy/ · LN- gradient/ · LN- line/ · LN- dash/ · LN- o2jam/
          mania-note1.png / 2.png / S.png     # tap itself
          mania-note1H.png / …                # LN head H (when the scheme provides one)
          mania-note1L.png / … or L-0..-11.png # LN body L (single image, or o2jam's 12-frame animation)
    JudgementLine/
      mania-stage-hint.png    # line judgement-line texture (default)
      empty.png               # 1×1 transparent (used as StageHint in outline style to turn off the line)
  Custom/                     # the only writable derived area; created/maintained by the program (do not delete orig/ or cache indexes by hand)
    NoteCustom/               # Custom Note generated images (tap/H as tap-*.png; LN body as ln-*.png or animation frames)
    JudgementLine/            # dynamically generated rings/frames (ring-circle-* / ring-shape-*, with -glow; cache manifest)
    orig/combo/               # Combo factory snapshot (saved the first time Combo adjustments are applied)
    orig/hit/                 # Hit factory snapshot
```

**Naming you must know:**

- **The three note types 1 / 2 / S**: they are not "which column", but three texture types — normal / second / special column. How each key count maps to them is decided by the skin layout: for example, 4K actually uses `1,1,2,2` (no S), while the middle lane at 3K / 5K is S. That is why the **Custom Note** 3×3 grid is split by note type, not by physical lane.
- **mania-note suffixes**: `mania-note1/2/S.png` is the tap itself; `…H.png` is the LN head; `…L.png` is the LN body; `…T.png` (in the skin root) is the shared transparent tail texture (T), 256×1 transparent by default and not something you need to change per scheme.
- **T exists only once, in the skin root**: `mania-note1T.png / mania-note2T.png / mania-noteST.png` are the global transparent tails; preset `skin.ini` files do not write `NoteImageXT` mappings.
- **Names in `skin.ini`**: `NoteImageN` is that column's tap, `NoteImageNH` is its LN head, and `NoteImageNL` is its LN body (N is the physical column number, starting at 0). These are the fields changed by the `.ini editor` and by applying **Custom Note**. When editing paths yourself, remember: `NoteImage0` is column 1, not "note 1".
- **`Assets/` is read-only, `Custom/` is writable**: all replacements and generated images go into `Custom/`; original images and preset images are never modified. `Custom/orig/` is the factory reference for Combo/Hit, and the indexes in `Custom/JudgementLine/` are the ring/frame cache — do not delete them by hand; use **Restore defaults** or **Restore last backup** when you need cleanup.
- **Colour and opacity are not a tint multiply**: custom Note tap/H are generated from the parameters from scratch; the LN body keeps the current base style's alpha shape / gradient / animation, with only a colour swap and horizontal rescale. The old "Custom color (tint)" feature has been merged into Custom Note; `Custom/notes/` is no longer generated.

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

### Tweaks

The **Tweaks** tab has **4 sub-tabs** (left to right): **Combo / Hit / Custom Note / Judgement line style**. All four share **the same pair of buttons at the bottom right of the page**:

| Button (same position as before) | What it does |
|---|---|
| **Apply** | **Applies only the current sub-tab**; it does not apply edits you have not applied on other tabs |
| **Restore defaults** | **Resets only the current sub-tab to defaults**; it does not touch the other three tabs' settings, applied state, or unapplied drafts |

- Every **Apply** / **Restore defaults** is a separate operation with its own snapshot; use **Restore last backup** to undo the most recent one.
- **Draft rules**: edit parameters on one tab but switch to another without clicking **Apply** — the draft stays in memory and is still there when you come back. Even if you click **Apply** or **Restore defaults** on another tab, this draft is neither cleared nor applied along with it. **Unapplied drafts are discarded when you close the program** (only states you have clicked **Apply** for are kept). When you apply a preset on the Preset tab, apply Notes again, or restore a backup, the sub-tabs refresh from what is actually on disk, and unapplied drafts are cleared too.
- Each tab's **Restore defaults** only handles itself: Combo returns to white / 100% / 100%; Hit returns all images to factory; Custom Note clears all overrides; Judgement line returns to the line style. To reset all four, click **Restore defaults** once on each of the four sub-tabs. The default presets do not clear your Combo/Hit adjustments (see Tier 1).

#### Combo numbers (one group)

- Colour mode RGB / HSL / OKLCH, opacity 0–100, scale 10–300%, `@2x follows scale` (untick it to adjust `@2x scale` separately); 0/1/2/3 previews.
- Click **Apply** on this tab: `combo-*.png` (including @2x) is written only if the parameters are non-default or Combo was applied before. The first real apply saves the root original images into `Custom/orig/combo/`. Changing only Note/judgement-line settings does not create `Custom/orig/` or touch Combo files.
- Click **Restore defaults** on this tab: copies the factory Combo images back from `Custom/orig/combo/` (if Combo was never applied, it only resets the controls); the other three tabs are untouched.

#### Mania hit textures (per image)

- Pick `300 / 200 / 100 / 50 / 0 / 300g` from the dropdown; adjust colour / opacity / scale independently for each image. **Switching the dropdown does not lose the other image's edits**: edit 300, switch to 200 and edit it — the 300 draft is still there, and still there when you switch back.
- Click **Apply** on this tab: writes every hit key on the Hit tab that is "non-default or previously applied" together (not only the image selected in the dropdown); the first real apply saves the originals into `Custom/orig/hit/`.
- Click **Restore defaults** on this tab: copies all Hit images from orig back to factory, clears all Hit drafts on this tab, and resets the controls.
- Opacity 100% = fully opaque solid colour; the original Combo numbers are about 20% opaque and Hit about 75%; pushing to 100% makes them fully opaque.

#### Custom Note (3×3 grid)

Split into nine cells by **note type** (not by physical lane): row 1 = `note 1` / `note 2` / `note S`; row 2 = `LN 1H` / `LN 2H` / `LN SH`; row 3 = `LN 1L` / `LN 2L` / `LN SL`. Each cell keeps its own parameters and does not reset when you switch cells; cells marked `●` are the custom cells currently applied.

**Parameters (all 0–100%)**

- Top two rows (6 tap / H cells): **colour, width, height, radius, opacity**. tap / H are generated from scratch as rounded rectangles: default white, width 100%, height 50%, radius 0%, opacity 80% (alpha 204). Aspect ratio is locked to the visible w:h (2:1) by default; width/height can be 0 (invisible, still draggable back), and at 0 the last non-zero ratio is kept. Radius 100% = `min(w,h)/2`.
- Third row (3 LN body cells): **colour, width, opacity** (no height / radius). The LN body is based on that target's **currently applied base style** (gradient / pattern / animation frames / 1px line / classic / dash / square / o2jam …): the original alpha shape and gradient/animation are preserved; alpha is used only as a mask for a **pure colour swap** (RGB = chosen colour, not multiplied with the original), and only width is changed horizontally. Default white, opacity 50% (absolute peak), width = the base style's current visible width (circle 75%, square 94%, dash 13%, classic 95%, o2jam 100%, …).

**What "default" means, and the per-cell rules**

- Default = "this cell has no custom override and follows the current Notes scheme"; tap/H are **generated from scratch and do not read palette / originals**; the LN body is recalculated from the original style every time and does not stack on the previous customization.
- Clicking **Apply** on this tab decides per cell:
  1. Parameters ≠ defaults → generate/overwrite that cell; all section/column fields for that note type in ini point to `Custom/NoteCustom/...`;
  2. Parameters = defaults and the cell currently has a custom override → **drop that cell's override**; the fields return to that cell's saved Notes baseline images and the old generated images are deleted;
  3. Parameters = defaults and the cell has no override → do nothing at all.
- There is no dirty flag for "touched a widget" and no per-cell restore button. To undo a customized cell, set it back to default parameters and click **Apply** on this tab.
- Writes are scoped by note type only: `NoteImage{i}` (tap), `NoteImage{i}H` (H), `NoteImage{i}L` (L); other targets are not overwritten, and neither the originals in `Assets/Notes` nor the Notes presets are changed.
- Click **Restore defaults** on this tab: clears all `note_custom` overrides, deletes the generated images in `Custom/NoteCustom/`, and resets the nine cells' controls to defaults; Combo / Hit / judgement-line style are unaffected.
- **Interaction with the outline judgement line**: if the judgement line is currently outline style, then after **Apply** or **Restore defaults** on this tab changes/restores tap shapes, the rings/frames are redrawn automatically from the new per-column tap silhouettes (it does not change the judgement-line style, nor does it apply a pending judgement-line selection). Only if generation fails does it switch back to the line style and tell you.
- Preview: a lightweight 4-lane diagram showing the current cell's note width/height/radius/colour/opacity and how close it sits to neighbouring lanes, plus a rough indication of the stroke position under (including pending) outline style. Dragging sliders / changing parameters does not generate 2K images.

#### Judgement line style

The fourth sub-tab has just two radio options plus `Current: …` / `Pending: …` hints: **Line judgement line style** (default `Assets/JudgementLine/mania-stage-hint`, `KeysUnderNotes: 1`, no KeyImage block) and **Outline judgement line style** (`StageHint: empty`, `KeysUnderNotes: 0`, writes `KeyImageN/ND` per column). Changing the radio only selects; click **Apply** on this tab to write it. Click **Restore defaults** on this tab to return to line style and clear the pending selection (the other three tabs and their drafts are untouched).

- **No longer circle-only**: outline style draws a ring or rounded-rectangle frame from **each column's currently effective tap silhouette**, one `KeyImage{i}` per column (different columns in the same `[Mania]` section can have different shapes; each section uses its own `ColumnWidth` / `HitPosition`).
  - Uncustomized columns: follow the current Notes baseline tap — the default circle gets the pixel-exact circle recipe (`ring-circle-w{W}-h{HIT}`); other baselines (Tap-bold/light/round/o2jam…) generate a rounded frame / ring from the alpha outer silhouette (`ring-shape-<hash>-w{W}-h{HIT}`).
  - Customized columns: use the custom generated shape (colour-independent; only the alpha silhouette / radius / width and height are used).
  - **LN heads H do not take part in the ring/frame**; the outline follows taps only. Changing 1H/2H/SH to another shape does not make the outline hug H.
- **Stroke rule**: outline thickness is fixed at `t = 1.6 × W / 74`. Outer stroke → inner stroke transitions **synchronously on all four sides**: when the gap between the shape and the lane edge is `m ≥ t`, the whole stroke is drawn outside the silhouette (outer stroke); as `m` shrinks, the outer part is clipped by the lane edge to `m` and the remaining `t-m` is drawn inside the silhouette; at `m=0` (100% width) all four sides are inner stroke, flush with the edge without spilling into neighbouring lanes.
- **Auto-follow**: while outline style is on, the following operations regenerate / repoint `KeyImageN/ND` from the latest ini and current tap silhouettes within the same snapshot, and clean up generated images that are no longer needed:
  - clicking **Apply** on this tab again (e.g. after changing the baseline Notes or layout widths);
  - clicking **Apply** or **Restore defaults** on the **Custom Note** tab;
  - changing `ColumnWidth` / `HitPosition` or clicking **Apply Layout** in the `.ini editor`;
  - applying a preset that changes widths/heights, re-applying Notes, restoring a backup, etc.
  - If generation fails, it switches back to the line style automatically and says so in the status bar.
- **Do not edit/delete the generated files by hand**: rings/frames and their cache live in `Custom/JudgementLine/` and are generated/cleaned by the program as needed; the read-only `Assets/JudgementLine/ring-circle-*` files are used for factory validation / failure fallback, not as day-to-day runtime files.

#### Custom Notes and outline judgement lines in presets

- Presets still have **4 categories** (Notes / skin.ini / Score Percent / Selection Mod); there is no fifth category.
- If there are Custom Note overrides when saving a preset: the **generated images of customized cells** (tap/H images, LN body images, including animation frames) and the `tweaks.json["note_custom"]` parameter state are packed together into the preset under `tweaks/note_custom/`; uncustomized cells keep following the preset's Notes / skin.ini baseline. Ring/frame generated images are not packed; they are regenerated on preset apply from the final tap silhouettes and W/HIT, avoiding stale sizes or shapes.
- Applying a preset with customizations: after the ini snapshot / Notes rewrites, the custom state and generated images are realigned to the root ini so they are not overwritten by the Notes baseline.
- Applying a preset saved on a Notes baseline (no Custom Note snapshot): clears the current Custom Note state and generated images, and restores the preset's Notes baseline / line-style snapshot.
- **Confirmation dialog**: when creating a new preset while the current style is outline, or editing a preset whose saved style is outline, without `skin.ini` ticked → clicking Save pops up `askokcancel`:

  > With the ring judgement line style, you should tick the current skin.ini. Are you sure you want to leave it unticked?

  Cancel → stay in the dialog; OK → save, but the preset **does not include** the judgement-line style or layout-related ring/frame generated images / snapshots (no `skin.ini` stored). Applying that preset does not change the current judgement-line style; it only saves/applies pure image content such as sizes, Custom Notes, Combo/Hit. Line style does not trigger the dialog. Old presets (without tweaks images / Custom Note state) remain compatible.

---

## Backup & restore (all tiers)

| Feature | What it does |
|---|---|
| **Automatic snapshot** | Before every operation that modifies the skin (applying a preset / Notes / layout / Score Percent / Selection Mod / **Apply** or **Restore defaults** on the current Tweaks sub-tab / editing a parameter in `.ini`…), the entire "writable skin state before the operation" is saved into `backup/latest/`. In Tweaks, all file writes, generation, and cleanup from one **Apply** or **Restore defaults** belong to the same snapshot transaction; if any step fails, the whole batch is rolled back and an error is shown — never half-applied. |
| **Restore last backup** (bottom right of the window) | Switches to the **rightmost, always-present** **Operation log** tab: it lists which files the last operation overwrote/deleted, which files it added, and what changed in `state.json`. The **Restore this backup** button at the bottom right inside the page is what actually restores; with no snapshot, the page shows guidance and disables the button. |
| **Restore = exact undo** | Writes back overwritten/deleted files; deletes files added by that operation (such as Custom Note `Custom/NoteCustom/…`, ring/frame generated images, Combo/Hit `Custom/orig/…`); restores `tweaks.json` `note_custom`/`combo`/`hit` parameters and `state.json` (`last_tap` / `last_ln` / `judge_style`) as well; and refreshes the tabs (Notes selection, Tweaks widgets/judgement line, `.ini editor`). |
| **A restore can itself be undone** | The state before a restore is also recorded as the new `backup/latest`: clicking **Restore last backup** → **Restore this backup** again undoes the restore you just did (the operation name in the log reads "Restore last backup (undo/redo: …)"). |
| **`Custom/orig/`** | Factory snapshots for Combo / Hit, used by **Restore defaults** on their respective tabs (and inside the snapshot scope). |
| **Custom Note defaults** | Clicking **Restore defaults** on the **Custom Note** sub-tab in **Tweaks** clears all `note_custom` overrides and returns the nine cells' controls to defaults; it only clears this item and does not touch Combo/Hit/judgement line. Applying Tap/Long again on the Notes tab also clears Custom Notes, but keeps the judgement-line style. |

**What a snapshot records:**

- **Status bar vs. Operation log**: the bottom status bar gives one line of transient feedback for the current page (`Ready.`, Applied, Restored, Saved, switched, error…); it lists no files, no times, and cannot restore. The **Operation log** page is the persistent record of the last operation plus the restore entry point.
- **Scope**: **all top-level files** in the skin root (`skin.ini`, `tweaks.json`, Combo/Hit, score-percent, selection-mod icons…) + `Custom/**` (Custom Note generated images in `NoteCustom/`, factory snapshots in orig, rings/frames and cache in `JudgementLine/`) + `state.json`.
- **Excluded**: read-only assets (`Assets/Notes`, `Assets/JudgementLine`, etc.), presets, `settings.json`, and the program itself.
- **No change = no slot consumed**: an operation that produced no change at all (for example clicking **Restore defaults** while everything is already default) does not overwrite the previous snapshot.
- **All extra files are removed on restore**: on restore, any file in scope that exists now but not in the snapshot (including files you manually placed there after the operation) is deleted — the "Added files" section of the log lists them one by one; read it before restoring.
- **One slot**: `backup/latest/` keeps only the most recent operation; there is no history stack, and older states cannot be restored.
- **Cleared on skin change**: after changing the output root / relocating in Settings, the old snapshot is cleared (so a backup from skin A is never restored into skin B).

> A full snapshot is about 206 files / 1 MB (larger after Custom Note LN bodies, ring/frame images, and Combo/Hit). That is what lets restore do "what the log says will be restored, is restored".
>
> To get back to a clean default: click **Restore defaults** once on each of the four sub-tabs in **Tweaks**, then re-apply the Notes baseline you want (default presets do not clear Combo/Hit adjustments). Do not delete `Custom/orig/` by hand; without it there are no factory images to restore.

---

## Notes / FAQ

1. **Press Apply when you're done**: just selecting / editing without pressing the button writes nothing. **Apply / Restore defaults** in `Tweaks` affect only the **current sub-tab**; unapplied edits are kept only in memory for this run and are lost when the program closes.
2. **Apply Layout ≠ Apply in the parameter area**: the former writes the whole layout (all key counts); the latter writes one field for the current key count.
3. **Apply Tap first, then Long** (if the order is wrong, a confirmation dialog appears).
4. **Do not run two instances at the same time** (they would both write `skin.ini` and backups).
5. **Switch skins or restart osu! after applying**: osu! caches textures. stable reads the `Skins` folder directly — just reload the skin in-game; lazer works on a **copy made at import time** (it does not read the skins directory live), so after updating, delete the old entry / re-import the new skin, otherwise you will still see the old look from when you imported it.
6. **Aspect** is in the `.ini editor` top toolbar (preview only; it does not change the size of Score Percent textures).
7. **The only writable area is `Custom/`**; `Assets/` is read-only. Do not delete `Custom/orig/` (factory snapshots) or the cache indexes in `Custom/JudgementLine/` by hand; **Restore defaults** / applying Notes cleans up generated images that are no longer needed, and all originals stay untouched in the read-only `Assets/`.
8. **Presets grow in size**: modified images are copied into the preset folder (only the modified ones).
9. **Moving the program**: `presets/`, `settings.json`, and `state.json` live in the program folder; copying only the exe will not bring your presets along. In standalone mode the skin path is stored as an absolute path; if you move osu!, use `Settings…` → `Relocate / re-detect all paths`.
10. **Old presets / old backups**: old presets (without tweaks snapshots) still apply normally. If a preset name is cut off by an IME in rare cases, select the preset and use `Edit` to rename it.

---

## File structure

```
7912 Skin Customizer/
  SkinCustomizer.exe    # packaged main program
  skin_customizer.py    # source
  README-zh.md / README-eg.md
  presets/              # presets (travel with the program)
  backup/               # one-slot snapshot: latest/{manifest.json, files/, state.json}
  settings.json         # paths + language
  state.json            # last applied tap/LN + judgement-line style
```

Skin root (`7912 v1.5/`):

```
skin.ini                # root configuration (written by the .ini editor)
tweaks.json             # applied Tweaks parameters (Combo/Hit/Custom Note)
Custom/                 # the only writable derived area (created on first Custom Note / Combo, Hit / outline apply; inside snapshot scope)
  NoteCustom/           # Custom Note generated images (tap/H tap-*.png, LN body ln-*.png / o2jam animation frames)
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
