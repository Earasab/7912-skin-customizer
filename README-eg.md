# 7912 v1.5 Player Guide — Skin & Skin Customizer

**7912 v1.5** is an osu!mania skin; **7912 Skin Customizer** is the graphical customization tool bundled with it. You don't need to copy files by hand to swap textures, apply presets, edit `skin.ini`, or make deeper customizations.

This guide only answers player questions: **what is in this skin, how does each tab work, and how do I undo changes?** For the "why was it designed this way", see the design notes linked at the end.

> Not sure how much you want to change? Look at the table below first and read only the tier you care about.

| If you only want to… | Read | Tabs used |
|---|---|---|
| Pick a ready-made look and start playing | **Tier 1** | Preset |
| Pair palettes and shapes in Note schemes, then click Apply palette / Apply shape to stack them into the final look | **Tier 2** | Note schemes |
| Change lane / judgement-line layout; tune Score Percent, Selection Mod, judgement-line style, Stage light, Combo or Hit; create and save Note palettes/shapes | **Tier 3** | Note schemes (Custom Note schemes sub-tab), .ini editor, Tweaks |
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
> Language: `Settings…` → **Language** at the top (English / 中文). Choosing a language immediately rebuilds the whole UI and applies it — no restart is needed; you can switch back and forth and keep using all five tabs, the Custom Note page and the previews.

### Interface overview

From top to bottom:

- **5 tabs at the top** (with `.ini editor` enabled, left to right: Preset / Note schemes / .ini editor / Tweaks / Operation log; if the environment has no skin editor, the `.ini editor` tab is not shown); in the **Note schemes** tab, the `Preset Note schemes` and `Custom Note schemes` sub-tabs sit on the left, with one shared, always-present 7K big preview on the right (the frame holds the 7K preview canvas with one small footer note, **`Other adjustments are on the “Tweaks” tab`** (Chinese `其他调整项见“贴图调整”标签页`); it is not a nine-cell swatch strip — the old 9-slot colour display, swatch strip and colour labels remain removed); drag the divider at the preview's left edge to resize the preview horizontally:

| Tab | Tier | In one sentence |
|---|---|---|
| **Preset** | Tier 1 | Pick a ready-made setup |
| **Note schemes** | Tier 2 | ① Palette + ② Shape = the final look (the left-hand Preset Note schemes tab is a two-step panel, sharing the 7K big preview on the right with Custom Note schemes) |
| **.ini editor** / **Tweaks** | Tier 3 | Edit layout and ini parameters; Tweaks is one page with six sections: Score Percent → Selection Mod → Judgement line style → Stage light → Combo → Hit |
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

The note at the top of the Preset page reads:

> A preset bundles your current choices from the other tabs into one fixed combo.
>
> Set up Notes / skin.ini / Score Percent / Selection Mod / Texture tweaks the way you like, then click "New preset" to snapshot them.
>
> Applying a preset re-applies every category it stored; skipped categories are left untouched.

1. Open the program and go to the leftmost **Preset** tab.
2. Click a preset in the list on the left (use `Refresh` to reread the presets folder).
3. Click **Apply**. The categories the preset **actually stores** are restored to the skin in one go (look, layout, Score Percent, Selection Mod, Texture tweaks, etc.); categories the preset does not store are left as they are.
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
- **LightPosition is now unified in the presets:** all 9 presets (162 `[Mania]` sections in total) now have `LightPosition` == that section's `HitPosition`. Only the three differing presets — `Default - Circle`, `For LN WALL player - Circle` and `test` — were changed: 18 sections each, 54 in total, changing only `LightPosition` from 480 to 475; the other 6 presets were already equal and remain unchanged; that change touched only the LightPosition values above and left HitPosition unchanged. See the next bullet for the separate stage-light migration. This unifies the presets only: the current skin's `skin.ini` still governs its own values; opening the editor does not auto-change them, and only editing `HitPosition` syncs `LightPosition`.
- **All 9 bundled old presets have been migrated to Stage light 50%:** `For LN WALL player - Bar`, `For LN WALL player - Circle`, `For Mapper`, `Default - Bar`, `Default - Circle`, `For NEW players`, `test`, `O2jam style`, `For Percy Players`. Each now has `tweaks/tweaks.json` containing only `{"stage_light": {"opacity": 0.5}}`, and `preset.json` now has `"texture_tweaks": true`; names, legacy `notes` palette / Tap / LN, Score Percent, Selection Mod and covers are unchanged. In every `[Mania]` section (1–18K) of each preset's `skin.ini`, the RGB of `ColourLight1..N` comes from that preset's old Tap palette while keeping this skin's `_column_colors(k)` mapping (4K `[1,1,2,2]`, 3K `[1,S,2]`, 7K `[1,2,1,S,1,2,1]`, etc.), alpha is **128 (50%)** for all, and `StageLight` is `mania-stage-light-full`; `LightPosition` / `HitPosition` are unchanged (still equal within each preset, at its original 456 or 475), and the old Notes selection / images are unchanged. Legacy palette mappings: Monochrome Palette → monochrome (Tap 1/2/S all-white `#ffffff`); Pastel Palette → pastel (`#ffffff/#80bfff/#ffdf80`); Vivid Palette and O2jam style → vivid (`#ffffff/#40cfff/#ffcf40`). This was a completed one-time migration, not something re-run on every startup. Applying any of these old presets restores stage light with that preset's Tap colours + alpha 128 (50%) + the full-alpha baseline, the old Notes flow still works, and the root `tweaks.json` receives `stage_light.opacity = 0.5`.
- All 8 bundled default presets save the **line judgement line style**. Want an outline judgement line? Apply a preset first, then go to the **Judgement line style** section of **Tweaks** in Tier 3, choose **Outline judgement line style**, and click that section's **Apply**. To reuse it with one click later, save your own setup as a preset (see "Saving your own setup" below; remember to tick `.ini editor`).
- These 8 are **bundled presets in the legacy format**. They still apply in one click, using the old `palette / tap / ln` path and compatibility assets internally. The Tap/LN names in the table are the legacy combinations they store (such as `LN&Tap- circle` and `Tap- o2jam`), not the general shape list of the new library. `O2jam style` is also available as a **special scheme** made of fixed colour bitmaps: it does not take part in palette, outline or shape replacement.

### Creating / editing presets

The New preset / Edit preset dialog lists **5 categories** in this fixed order, with titles localized to the UI language: in English **`Note schemes`, `.ini editor`, `Score Percent`, `Selection Mod`, `Texture tweaks`**; in Chinese **`note 方案`, `.ini 编辑器`, `百分比`, `选择模组`, `贴图调整`**. At least one category must be ticked to save. The edit dialog size is **520×590** (the height is no longer the old 540).

- **Note schemes**: the current note palette and shapes; Note-scheme-owned state such as `note_studio`, `note_custom` and legacy `notes` is still saved and restored by this category.
- **.ini editor**: the full `skin.ini` snapshot (column widths, ColumnStart, HitPosition, `LightPosition`, `[Colours]`, the colours / current alpha of `ColourLight#`, `StageLight`, judgement-line mode and every other ini line).
- **Score Percent**: the selected percent style.
- **Selection Mod**: the selected mod icon version.
- **Texture tweaks**: handles `combo`, `hit` (including `tweaks/combo` and `tweaks/hit` custom images) and `stage_light` (the desired stage-light opacity) in `tweaks.json`; it does **not** include Note-scheme-owned `note_studio` / `note_custom` / legacy `notes` state.

The values beside the checkboxes are localized too: `Note schemes` shows `[palette name] Tap=shape name, LN=shape name` (Chinese uses `，` between the two parts; Tap / LN stay uppercase); `.ini editor` shows `current root skin.ini` (Chinese `当前根目录 skin.ini`); `Score Percent` shows translated variant names such as `Default (top-right)` / `Middle (wide transparent bar)` (Chinese `默认（右上角）` / `中间（宽透明长条）`), not the internal ids `default` / `middle`; `Selection Mod` shows `Full version` / `Simple version` (Chinese `完整版` / `简洁版`); `Texture tweaks` shows `Stage light 50%` (Chinese `舞台灯光 50%`). Empty values follow the UI language: English `— none stored` / `— nothing selected` / `— none` / `— (skip)`; Chinese `— 未保存` / `— 未选择` / `— 无` / `—（跳过）`; the immediate hint when unticked is `— will be skipped` / `— 将跳过`. The details summary (`preset_summary`) uses the same localized titles and values, e.g. English `Note schemes: ...`, `.ini editor: full snapshot`, `Score Percent: ...`, `Selection Mod: ...`, `Texture tweaks: ...`; Chinese `note 方案: ...`, `.ini 编辑器: 整份快照`, `百分比: ...`, `选择模组: ...`, `贴图调整: ...`.

A new preset's `tweaks/tweaks.json` is filtered by the ticked categories: `Note schemes` only → only Notes keys such as `notes` / `note_custom` / `note_studio`; `Texture tweaks` only → only `combo` / `hit` / `stage_light`; both → both groups. When `Texture tweaks` is unticked, the snapshot contains no Combo / Hit / stage-light data; when `Note schemes` is unticked, it contains no Notes data. `preset.json` records this category as `"texture_tweaks": true|false` (the field is written only when the category is explicitly chosen when saving); old files without the field use the old “automatic whole tweaks” compatibility rule. The snapshot is determined entirely by the ticked categories; there is no extra automatic bundling.

When creating a preset, whether `Texture tweaks` is ticked by default depends on whether the current `tweaks.json` contains `combo` / `hit` / `stage_light` opacity; this skin already has the stage-light 50% record after startup, so it is ticked by default. With nothing to store the value reads `— none` (Chinese `— 无`); unticking shows `— will be skipped` (Chinese `— 将跳过`), while skipped values in details read `— (skip)` (Chinese `—（跳过）`); with data it shows a summary such as `Texture tweaks: Stage light 50%` (Chinese `贴图调整: 舞台灯光 50%`), or with Combo / Hit something like `Combo, Hit (N), Stage light 50%` / `Combo, Hit (N), 舞台灯光 50%`.

**Fully restoring the stage light needs both `.ini editor` and `Texture tweaks` ticked:** the `.ini editor` category's `skin.ini` snapshot stores `StageLight`, the colour / current alpha of `ColourLight#`, `LightPosition` and every other ini line; `Texture tweaks` stores `stage_light.opacity`, Combo/Hit images and parameters. After applying a preset that contains stage-light data, the restored `stage_light.opacity` is synced into the root `skin.ini` according to the current judgement-line mode: line → that opacity (e.g. 50% → alpha 128), ring → alpha 0. So ticking only `Texture tweaks` still restores the opacity and sets the current ini alpha back to the saved desired value, but it does not change the `StageLight` filename or `ColourLight` colours (those belong to the `.ini editor` snapshot); ticking only `.ini editor` restores the full ini snapshot but does not touch `stage_light.opacity` or Combo/Hit images.

- To change a saved preset: select it → `Edit` → change name / notes / cover, or untick / re-tick categories (including `Texture tweaks`). To make a category use "whatever the tabs currently show": untick it, tick it again → `Save`; unticking / re-ticking re-snapshots from the current root directory, while changing only the name / notes / cover never silently rewrites snapshots.
- Applying a preset is a "full restore": `[General]`, `[Colours]`, judgement-line position, judgement-line style and the other actually stored categories return to their saved values; to change only column widths, don't use a whole preset — go to `.ini editor` in Tier 3.
- **The bundled old presets' Texture tweaks contain only Stage light 50%, with no Combo/Hit images**: applying them therefore does not clear your existing Combo/Hit custom images (they stay); having been migrated, they restore stage light to each preset's matching Tap colours at 50%. A new preset with `Texture tweaks` ticked includes and restores the corresponding images and parameters if Combo/Hit exist at save time. To return Combo/Hit to factory state, go to the **Combo** / **Hit** frames in **Tweaks** and click **Restore defaults** inside each frame.
- New Note schemes palette / shape state is saved with the preset: `notes.studio` records the internal half-snapshot ids for the currently applied palette / shape, or `studio_draft` when there is an unapplied draft. Applying a preset restores the applied palette / shape (or applies the draft) and regenerates or links the generated images. Legacy Custom Note snapshots remain compatible; an old preset without the new Note schemes data only clears the Notes `applied` marker while keeping your palette and shape libraries. Outline judgement line is not a separate category — it is written in the `.ini editor` snapshot and saved/restored with it. **Saving an outline style without ticking `.ini editor`** pops up a confirmation dialog (see "Note schemes palettes / shapes, Texture tweaks, legacy Custom Note and outline judgement lines in presets" in Tier 3).
- **Use English letters / digits for preset names, or make sure your IME has committed the text**: with a Chinese IME, an uncommitted name may be saved as pinyin or the old name; select the preset and use `Edit` to rename it after saving.

---

## Tier 2 | A little customization (Note schemes)

> For: players who want different note palettes and shapes, without touching layout, ini, or deep texture tweaks.
> Tabs used: **Note schemes**.

### Note schemes: colours and shapes

**Note schemes** is a top-level tab: on the left are the two sub-tabs `Preset Note schemes` and `Custom Note schemes`; on the right is one always-present 7K big preview shared by both (the frame holds the 7K preview canvas with one small footer note, **`Other adjustments are on the “Tweaks” tab`** (Chinese `其他调整项见“贴图调整”标签页`); it is not a nine-cell swatch strip — the old 9-slot colour display, swatch strip and colour labels remain removed). **The large page title at the top of the `Preset Note schemes` sub-tab is also `Preset Note schemes`**. The grey intro at the top of that page wraps dynamically to the available width instead of using a fixed `wraplength=560` that broke lines halfway. `Preset Note schemes` is organised as “palette + shape = the final look” in two steps: ① palette → ② shape. ① A palette is one set of 9 colour slots + outline (a shared outline colour and an optional saved outline width; shared by Tap / H / L); ② a shape is one Tap silhouette + one LN silhouette. They apply separately and stack into the final look. The entries below are only built-in presets you can pick here, or edit / create your own palette, shape or outline in `Custom Note schemes`.

**Two steps: ① palette → ② shape (apply separately; they stack into the final look)**

- **① Palette — 9 colour slots + outline (one set shared by Tap and LN).** The “Quick palettes” bar is built dynamically from the palette library: each card draws nine colour-slot swatches and a name, so the built-in `Monochrome / Pastel / Vivid`, custom palettes and imported palettes all appear automatically; the selected card is highlighted. This row sits in a horizontally scrollable Canvas with a horizontal scrollbar below it: with many palettes (e.g. 10+), later cards do not disappear off-screen — drag the horizontal scrollbar to reach the last palette card. **Clicking a card changes colour only, never the shape, and only updates the candidate preview — nothing is written**; a fresh Note schemes session starts with `Tap- bold` + `LN- nail`, and later palette clicks keep the shapes the player has chosen. Besides its nine colour slots / opacity and shared outline colour, a palette can also optionally store an outline width `outline_pct` (0–45, 0 = off); built-in and older palettes have no such field. The palette frame's toolbar contains only the green **Apply palette** button, the `Current palette… ▾` dropdown and the `Import / Export ▾` dropdown. The candidate-preview hint (e.g. `Candidate preview: preview only, nothing written`) and the same-colour gap hint now sit on their own full-width row below the toolbar and wrap to the available width, instead of being squeezed into the button row at about 155 px wide. With a palette selected, click **Apply palette** to re-render the currently applied shape (if no shape has been applied yet, it uses the currently selected Tap / LN shapes).
- **Current palette… ▾ menu:** only two items, `Rename current palette…` and `Delete current palette…` (editing an existing palette now takes place in the `Existing palette` dropdown at the far right of ① Palette on the custom page). `Delete current palette…` asks for confirmation and refuses built-in palettes, saying only your saved or imported palettes can be deleted.
- **Rename current palette…** renames a custom / imported palette while keeping its id, colours, shared outline colour and outline width; duplicate names automatically get a suffix. Built-in `Monochrome / Pastel / Vivid` cannot be renamed or deleted, and the prompt says only your saved or imported palettes can be renamed / deleted. After a rename, the palette cards, lists and status bar refresh.
- **Import / Export ▾ menu:** in order `Import palette JSON…`, `Export current palette JSON…`; export writes `outline_pct` when the palette has it, and import accepts an optional `outline_pct`.
- **Creating / adjusting a palette:** go to ① Palette in `Custom Note schemes` (left column Note body / Outline, middle Opacity, rightmost Existing palette) and adjust colours directly. Load an existing custom / imported palette from the rightmost `Existing palette` dropdown and click **Save palette** to update the original record in place (no name prompt, no new copy); with the `(new palette)` placeholder or a built-in palette as the starting point, saving opens a name prompt and creates a new custom palette (duplicate names get a suffix). The initial nine cells are white at RGBA alpha 100%, with a pure-white shared outline and outline width 0. What is saved includes the 9 colour slots / opacity + shared outline colour + outline width `outline_pct`. See “Custom Note schemes” below for details.
- **② Shape — one set = Tap silhouette + LN silhouette (presets; edit on the right).** Inside the same frame are two halves: the `Tap silhouette (built-in presets)` and `LN silhouette (built-in presets)` lists; the lists are not filtered by palette. Built-ins cover one half each; the gray hint in the shape frame reads: “A Tap shape contains Note and Note H; an LN shape contains Note H and Note L. When both contain Note H, the LN shape's Note H takes priority.” Saving a shape now stores only the chosen side, which appears in the Tap or LN silhouette list accordingly. Tap+LN unified shapes saved by older versions (internal kind `both`) remain compatible and still appear in both columns, but are no longer created. The two columns can select different silhouettes. The selected shapes are just the current candidate for part ②; colours live in ①, and the two stack into the final look. The shape frame's toolbar contains only the green **Apply shape** button, `Current shape… ▾` and `Import / Export ▾`; with shapes selected, click **Apply shape** to re-render the currently applied palette (if no palette has been applied yet, it uses the currently selected palette).
- **Current shape… ▾ menu:** in order `Rename current shape…`, `Delete selected shape…`; both act on the current item of the column you last clicked (Tap silhouette or LN silhouette). Built-in shapes cannot be renamed or deleted; the prompt says only your saved / imported shapes can be changed. Renaming keeps the original id, geometry / LN base / H recipe; duplicate names get the old automatic `(2)` suffix, and the current Tap / LN selection follows the new name.
- **Shape-side Import / Export ▾ menu:** in order `Import shape JSON…`, `Export current shape JSON…`. Export applies only to the recently selected custom / imported shape; built-in shapes are refused (a built-in mask cannot be deserialised into a recipe). Import shape JSON validates the file and adds a new custom-shape record (see "Shape specifications and schemes" for the full fields and rules).
- **The shared 7K big preview on the right**: both sub-tabs share the same canvas, which stays on the right; it reuses the SkinPreview renderer from the `.ini editor` and draws at 7K (falling back to 4K when the current ini has no 7K section). `Preset Note schemes` shows the candidate (palette / shape) preview; switching to `Custom Note schemes` shows the nine-grid draft live as a 7K preview (Tap + LN + outline). It previews only and writes nothing; the preview frame holds the 7K preview canvas with one small footer note, **`Other adjustments are on the “Tweaks” tab`** (Chinese `其他调整项见“贴图调整”标签页`); it is not a nine-cell swatch strip — the old 9-slot colour display, swatch strip and colour labels remain removed (the old nine-slot swatch strip was removed because its simple L-slot colours could mislead about the actual L-body colour). Drag the divider at the preview's left edge to resize it horizontally: at a 1280 px wide window it starts at about 703 px for the left column / 540 px for the preview, and dragging the left column to about 1000 px leaves about 243 px for the preview; when the window is wide enough the left column stays at least about 600 px and the preview at least about 250 px, and a larger window allows wider dragging. After dragging, the preview for the active sub-tab redraws at the new width.
- **Preview slicing optimisation (no functional or visual change):** previously the preview-only `preview_overrides` rendered and PNG-encoded three full 237×32800 LN bodies on every draft / slider change, while `SkinPreview` actually consumes at most about two thousand rows from the top or bottom. Now preview-only temporary images follow the current 7K (4K if no 7K section) `NoteBodyStyle` and render only an **8192-row top slice (`style=1`, default)** or **8192-row bottom slice (`style=2`)**; their filenames carry the internal markers `.__pvslice_top_32800.png` / `.__pvslice_bottom_32800.png`. `SkinPreview` uses the virtual full height 32800 and crops in the original direction; `style=0` (stretch) is not cropped and still uses the full image. The composed slice pixels are byte-for-byte identical to the full image; formally applied shapes / presets / custom-scheme images actually written to disk still output the complete 237×32800, unchanged. Local reference: designer preview went from about 0.7–0.8 s to about 0.21–0.26 s (reference only, not a guarantee).
- **The bottom special-schemes area (palette cannot be changed)** has a dropdown and `Preview special` / `Apply special` / `Import external special (choose folder)…`. A special scheme is fixed colour artwork: built-in `O2jam style`, an imported external PNG folder, or a special scheme already present in legacy state; these can still be previewed, applied and saved with presets and do not take part in palette, outline or shape replacement. Custom Note schemes only save palettes or shapes and cannot create new special schemes. `Apply special` really writes to the skin and uses the same full-state snapshot.
- **Special schemes clear the shape-list highlights:** when you select, preview or apply a special scheme in `Preset Note schemes` (for example choose `O2jam style` from the dropdown, click `Preview special`, or click `Apply special`), the blue selection highlights in both the upper `Tap silhouette` / `LN silhouette` lists are cleared, so they no longer suggest those shapes are part of the special artwork; refreshing after `Apply special` also keeps both lists unhighlighted. Your previous shape choices stay in memory: clicking any palette card or selecting a shape leaves the special scheme and returns to the ordinary candidate, and the highlights in both lists return to their current corresponding Tap / LN shapes (selecting a shape also restores both lists as it leaves special mode).
- **Import external special (choose folder)…** chooses **one folder only** (not multiple files). Directly below the button inside the special-schemes frame is the grey format note: `Import format: choose ONE flat folder (no subfolders) containing PNGs with these fixed names: mania-note1.png, mania-note2.png, mania-noteS.png; plus the matching mania-note1L.png, mania-note2L.png, mania-noteSL.png (or consecutive animation frames starting at mania-note1L-0.png, numbered separately for 1L/2L/SL). mania-note1H.png, mania-note2H.png, mania-noteSH.png are optional and fall back to the matching Tap image when absent.` No Assets-style directory layout is needed — put the PNGs directly in that flat folder. The backend still only checks whether these filenames exist and does not validate image dimensions. It is added only to the special library: the bitmaps are copied into the skin's `Custom/NoteStudio/fixed/<fx-id>/`, not linked to the original folder (which you may move or delete afterwards); applying copies them to `Custom/NoteStudio/rendered/<fx-id>/`; switching schemes never deletes the source library, and presets pack the source bitmaps.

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
| `LN- percy` | Short-body PERCY style; tail inset adjustable 0–200 px (default 95 px, Note Studio only) | No |
| `LN- circle` | Short-body round ball | Yes |
| `LN- classic` | Classic thin line | Yes |
| `LN- line` | Solid thin line | No |
| `LN- dash` | Dotted thin line | No |

Two community terms:

- **Short-body ("投皮")**: a 32768-pixel ultra-long body (the community term; often called a PERCY skin in English) — it visually shortens the LN and eases reading pressure.
- **Classic ("古典皮")**: very thin classic line shapes such as classic.

**Where H comes from:** every built-in Tap shape has a `head_mask`. Among built-in LN shapes, `LN- circle / LN- gradient / LN- classic` still own their H; the other built-in LN shapes have no `head_mask` and use Tap H. **Custom LN shapes no longer gain H automatically from their base:** by default they do not save H (`has_head=false`) and store only the L body / base / widths. Only when “Store Note H in the LN shape” is ticked and `Save shape ▾` → `Save LN shape only` is chosen is the nine-grid H recipe stored in that LN shape as well (`has_head=true`, `heads` = the nine-grid H geometry), for every LN base (including `LN- circle` / `LN- classic`). At apply time, if the selected LN shape has its own H (built-in, or custom with H saved by the tick), use its own H instead of Tap H; otherwise the currently applied Tap shape's H is used (never tied to an old LN's H). H colour and opacity come from the palette's H slot. The thin-line Ls of `LN- line / LN- dash / LN- classic` also keep using the H slot with the same colour and transparency as H; other LN bodies use the L slot (`LN- gradient`'s L keeps a vertical alpha gradient, 50% peak).

**Saving and applying: ① palette + ② shape = the final look.**

With a palette selected click **Apply palette**, with shapes selected click **Apply shape**. They are applied to the skin separately and stack; applying either one first never erases the other. Changing a selection only updates the candidate preview and writes nothing.

- **Apply palette** (leftmost in the ① palette toolbar, before `Current palette… ▾`): re-renders the **currently applied shape** with the selected palette; if no shape has been applied yet, it uses the currently selected Tap / LN shapes. On success the UI syncs to the applied palette / shape.
- **Apply shape** (leftmost in the ② shape toolbar, before `Current shape… ▾`): re-renders the **currently applied palette** with the selected shapes; if no palette has been applied yet, it uses the currently selected palette. On success the UI syncs to the applied palette / shape as well.

Both go through the full-state snapshot and can be undone with **Restore last backup**; when the ring judgement line is on it automatically redraws from the new Tap silhouette. To change only Tap or LN colours, edit the matching slots in the `Custom Note schemes` nine-grid editor (Tap slots `1/2/S`, H slots `1H/2H/SH`, L slots `1L/2L/SL`): choose a target custom palette in the rightmost `Existing palette` dropdown and click the green **Save palette** button to update it in place, or keep `(new palette)` / start from a built-in palette to save a new one. Then select the palette here and click **Apply palette**. To try a shape, just select it and click **Apply shape**. Palettes and shapes are each saved to their libraries on the custom page; come back here, select, and click the corresponding buttons. Generated images go to `Custom/NoteStudio/rendered/<scheme-id>/`, and `skin.ini`'s `NoteImage*` fields point to them; on a later apply, old generated images are collected by the existing backup / snapshot mechanism.

**Same-colour lane hint:** if Tap 1/2/S share one colour (as in Monochrome) but a shape without gaps is selected (for example `Tap- bold`), the hint suggests a separated/gapped shape (e.g. `Tap- bold (Separated)`). This is only a hint — it neither blocks nor changes the shape automatically.

**Old and new workflows and compatibility:** the old palette-filtered dropdowns and separate Tap / LN apply buttons have been replaced by the controls above. The 9 bundled old presets (including test) remain in the preset library and still apply in one click through the old path / compatibility layer, with their old assets still shipped. The currently applied palette / shape is stored internally as two Tap / LN half snapshots, used only for implementation, undo and old-state compatibility; legacy half-scheme state / old presets can still be read, previewed and applied (compatibility), but there is no half-scheme entry in the UI and old records are not shown. Old records in `schemes` are no longer displayed and do not affect the new “Apply palette / Apply shape” workflow. If you previously applied temporary overrides through the old Custom Note flow, applying a new palette / shape or saving an asset (palette / shape) in `Custom Note schemes` clears those overrides; an outline judgement line also redraws from the new Tap silhouettes, while **Combo / Hit are unaffected**. To design your own note palettes and shapes, switch to the `Custom Note schemes` sub-tab on this page; `Tweaks` is now one page with six sections (Score Percent, Selection Mod, Judgement line style, Stage light, Combo, Hit) and no sub-tabs.

### Saving your setup from this tier

After setting up Note palettes / shapes, or Score Percent / Selection Mod / Combo / Hit / Stage light on the Tweaks page, to restore them with one click later: go back to **Preset** in Tier 1 → `New preset` → tick **`Note schemes` / `Score Percent` / `Selection Mod`**, and additionally tick **`.ini editor`** for the layout, judgement line and full ini snapshot and / or **`Texture tweaks`** for Combo/Hit images and parameters plus the desired stage-light opacity (fully restoring stage light needs both) → Save. Applying this preset later restores the categories it stored.

---

## Tier 3 | Deep customization (.ini editor / Tweaks)

> For: players who want to change lane widths / judgement-line position, edit `skin.ini` parameters directly, tune Score Percent / Selection Mod / judgement-line style / Stage light / Combo / Hit, or create and save Note palettes / shapes.
> Tabs used: **.ini editor, Tweaks; plus the `Custom Note schemes` sub-tab of Note schemes**. Read "Know the skin first" before changing anything.

### Know the skin first (assets & naming)

**What the skin root looks like:**

```
7912 v1.5/
  skin.ini                    # all configuration (column widths, judgement-line position, colours, NoteImage paths…)
  tweaks.json                 # applied state belonging to Notes (notes / note_custom / note_studio) and to Texture tweaks (combo / hit / stage_light.opacity)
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
      rendered/<scheme-id>/   # generated PNGs from applied palettes / shapes; copies made when a special scheme is applied (Tap/H/L; animation frames)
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
- **Names in `skin.ini`**: `NoteImageN` is that column's tap, `NoteImageNH` is its LN head, and `NoteImageNL` is its LN body (N is the physical column number, starting at 0). These are the fields changed by the `.ini editor` and by applying a new palette / shape on the Note schemes tab (the new state points at generated images under `Custom/NoteStudio/rendered/`). When editing paths yourself, remember: `NoteImage0` is column 1, not "note 1".
- **`Assets/` is read-only, `Custom/` is writable**: all replacements and generated images go into `Custom/`; original images and preset images are never modified. `Custom/NoteStudio/` is the generated-output area for applied palettes / shapes, while `Custom/NoteCustom/` exists only for legacy Custom Note compatibility. `Custom/orig/` is the factory reference for Combo/Hit, and the indexes in `Custom/JudgementLine/` are the ring/frame cache — do not delete them by hand; use **Restore defaults** or **Restore last backup** when you need cleanup.
- **Shapes, palettes and rendering**: a general shape is a colourless alpha mask or geometry; a palette file holds nine RGBA slots plus one shared outline colour and an optional outline width `outline_pct` (0–45, % of the shortest side). Rendering takes each target's colour and alpha from its slot rather than tint-multiplying, and `Custom/notes/` is no longer generated. The next section explains special schemes.

### Shape specifications and schemes (Note schemes in depth)

**Shapes and palettes are two layers of data:**

- A shape describes only an alpha mask or geometry (width/height/radius/outline width), with no colour. Built-in shape masks live in the program's `data/note_masks/*.png` and total about 85 KB. Saving a shape from the designer now stores only the chosen side (Tap shape or LN shape): a Tap shape records the nine-grid Tap T + H geometry, its own H recipe and outline width; an LN shape by default records the L body base and three L widths and stores no H (`has_head=false`). Only when “Store Note H in the LN shape” is ticked and `Save LN shape only` is chosen is the nine-grid H geometry (`heads`) stored with `has_head=true`, for every base. Neither side includes colour or opacity. Tap+LN unified shapes saved by older versions (internal kind `both`) remain compatible. A shape record also stores its own `outline_pct` outline width, used as the fallback when the palette has not saved a width.
- A newly saved Tap shape appears only in the Tap silhouette list of `Preset Note schemes`, and a newly saved LN shape only in the LN silhouette list (old both shapes remain compatible and appear in both columns, but are no longer created). The two columns can select different shapes, and either can be paired with any palette and stacked into the final look; legacy custom Tap-only / LN-only shapes remain compatible.
- **Shape management and the Preset toolbar:** the ② Shape toolbar has only the green **Apply shape**, `Current shape… ▾` and `Import / Export ▾`. `Current shape… ▾` lists `Rename current shape…`, `Delete selected shape…`; both act on the current item of the column you last clicked (Tap silhouette / LN silhouette). Built-in shapes cannot be renamed or deleted; the prompt says only your saved or imported shapes can be changed. Renaming keeps the original id, geometry / LN base / H recipe; duplicate names get the old automatic `(2)` suffix, and the current Tap / LN selection follows the new name. There is no “new shape” button or “Edit current shape…” menu item: to change geometry, switch to `Custom Note schemes`, edit, then create a new shape with `Save shape ▾`.
- **Shape JSON import / export:** the shape-side `Import / Export ▾` lists `Import shape JSON…`, `Export current shape JSON…`. Rename / delete / export apply only to custom or imported shapes; built-in shapes refuse export (a built-in mask cannot be deserialised into a recipe), and rename / delete are refused too. `Export current shape JSON…` exports the most recently selected record (kind=tap / ln, or legacy-compatible both): it includes kind, name and geometry recipes (Tap: taps / heads / has_head / gap / outline_pct; LN: ln_base / widths / has_head / heads / gap / outline_pct, etc.), without the internal id or builtin flag; the default filename is `<shape name>.json`.
- **Import shape JSON rules:** accepts a bare descriptor or `{"shape": descriptor}`; validates kind ∈ tap / ln / both, numeric Tap `taps` fields, LN `ln_base` as a built-in LN base with complete numeric `widths`, and valid numeric `heads` fields; invalid JSON shows an error without crashing. Import saves a new custom shape (new id; duplicate names get a suffix), selects the matching Tap / LN side for the kind, and sets the active shape column to that side; legacy both is still importable and compatible (shown in both columns), but designer saves never create new both shapes. This is shape JSON, not the special-scheme PNG-folder import at the bottom. The JSON `has_head` / `heads` fields still work as before: `has_head` decides whether H is present, and hand-edited or imported JSON is handled by these fields; when saving a shape through the UI, H is controlled only by the Save-area checkbox.
- A palette file stores a 3×3 set of nine RGBA slots — Tap `1/2/S`, H `1H/2H/SH`, L `1L/2L/SL` — plus one **shared outline colour** (default `#ffffff`; outline alpha follows the target body's alpha) and an optional **outline width** `outline_pct` (0–45, % of the shortest side, 0 = off). Each slot has its own colour and alpha; the initial nine cells for direct editing in `Custom Note schemes` are white at RGBA alpha 100% (255), with a pure-white shared outline and outline width 0. Click the green **Save palette** button: a custom / imported palette selected in the rightmost `Existing palette` dropdown is updated in place (its id and name are kept; no new copy is made), while the `(new palette)` placeholder or a built-in starting point creates a new record and asks for a name (new duplicate names get a suffix). Built-in palettes and older palettes have no `outline_pct` field, and an imported palette JSON without the field is treated the same way; when loaded into the editor from the `Existing palette` dropdown, that field shows as 0 and a width can be added there.
- **Effective outline-width priority:** if the palette saved `outline_pct`, the palette's width wins; if the palette has no such field (built-in Monochrome / Pastel / Vivid, older palettes, or imported JSON without a width), it falls back to the shape's own `outline_pct` (custom shapes / old behaviour). When the effective width is >0, built-in shapes (Tap / H alpha masks such as `Tap- bold`) are also outlined by eroding inward from the mask's outermost alpha edge and compositing with the body into one RGBA image; previously only custom recipe shapes could have an outline. **The LN body L still has no outline.**
- **Colour sources:** Tap uses the Tap slot and H uses the H slot; the solid Ls of `LN- square / LN- nail / LN- percy / LN- circle` use the L slot; `LN- gradient`'s L takes its colour from the L slot and keeps a vertical alpha gradient (transparent tip → 50% peak); the thin-line Ls of `LN- line / LN- dash / LN- classic` keep using the H slot, matching the LN head's colour and transparency to preserve their original look.
- The built-in palette slots keep their original alpha: Pastel Tap / H / L slots are 80% / 100% / 50%; Vivid and Monochrome are 100% / 100% / 50%. You can save, rename, import/export and delete custom palettes and shapes; an applied look does not change when its source palette / shape is later edited or deleted.

**Special schemes:**

- A **special scheme** is fixed colour artwork from one of three sources: built-in `O2jam style`, an imported external special PNG folder, or a special scheme already present in legacy state. It can still be previewed, applied and saved with presets and does not take part in palette, outline or shape replacement. External whole-package artwork can only be imported as a special scheme, not split into the palette / shape libraries; Custom Note schemes only save palettes or shapes and cannot create new special schemes.
- Applying a palette or shape generates PNGs under `Custom/NoteStudio/rendered/<scheme-id>/` and points `skin.ini`'s `NoteImage*` fields there; on a later apply, old generated images are collected by the existing backup/snapshot mechanism. Source bitmaps for imported or legacy special schemes live in the skin's `Custom/NoteStudio/fixed/<fx-id>/`; applying only copies them read-only to `rendered/<fx-id>/`, switching schemes never deletes the source library, and presets pack the source bitmaps along with the preset.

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

On the left is a **live preview**; on the right, the upper part is the **parameter-table area** and below it is **parameter help**. The parameter tree in the parameter-table area is a three-column Treeview: the left tree column `Field`, the middle `Value`, and the right `Remark`; each remark is bound to its parameter row and shows that row's own remark. The value and remark edit fields for the selected parameter sit below the tree; the bottom parameter help is unchanged.

**Top controls:**

| Control / button | What it does |
|---|---|
| **Keys** | 1–18K; switching changes the preview and the parameter table to that key count's `[Mania]` section |
| **Client** | `stable` / `lazer` dropdown; parameter help follows the official wiki and is not split by this selection |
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

- **Click a row**: an edit field for that parameter + the official-wiki parameter help appear below. The help covers 34 fields and is based only on the `[Mania]` section of osu!'s official wiki `Skinning/skin.ini` (ppy/osu-wiki `wiki/Skinning/skin.ini/en.md`; English follows the official wording, and the Chinese text translates it): field name + official question summary + official Value / Default / Notes (whichever exist; Default appears in the body only when the wiki states it) + a final `Reference: https://osu.ppy.sh/wiki/en/Skinning/skin.ini#mania`. There is no extra automatic default line and no separate client-differences block.
- **Change the value**: the preview updates immediately (pending), but **nothing is written to the file**; when changing `HitPosition`, the pending value and preview also mirror `LightPosition` right away (see the linkage below).
- **Press `Apply` (in the parameter area) or Enter**: writes the value into the current key-count section of the root `skin.ini` (normally only that line changes and the rest of the formatting is preserved; `HitPosition` is the exception and also writes `LightPosition` — see the linkage below).
- **Switch Keys / Refresh**: pending un-applied edits are cleared (switching Layout / 4+6K only updates the generator hint and does not clear pending edits).

| Button | What it does |
|---|---|
| **Apply (parameter area)** | Writes the parameter currently being edited into the current key-count section; ordinary parameters write only their own row, while `HitPosition` also writes `LightPosition` (see the linkage below) |
| **Apply Layout** | Writes the whole layout geometry (ColumnStart/ColumnWidth/ColumnSpacing/ColumnLineWidth, etc.) into all key-count sections |
| **Refresh** | Rereads `skin.ini`; discards un-applied changes |

> Remember to press `Apply` after editing a parameter, otherwise it is only a preview; switching Keys or refreshing clears the pending value (switching Layout / 4+6K does not).

**Remark column and trailing `//` remarks:**

- **Editing:** selecting a row loads both its value edit field and its `Remark:` input (the remark input is below the value edit field and `Apply`, next to the `Save remark` button). Type in `Remark:` and press Enter or click `Save remark` to write that row's remark and refresh; double-clicking a parameter row's `Remark` cell opens a popup prefilled with the current remark (double-clicking the `Value` cell still edits the value). The bottom input and the popup ultimately use the same save logic.
- **Stored after `//`:** the remark is written after the `//` at the end of that parameter line in `skin.ini`, for example `   HitPosition: 475 // ...` and `   ColumnWidth: 74,74,74,74 // ...`. The parser keeps the text after a trailing `//` as that entry's comment (it is no longer discarded). Untouched lines keep their raw text; rewriting a line after a value change keeps its original `//` remark. If the remark text contains more `//`, only the first `//` is the separator and the rest is kept; remarks cannot contain newlines (single-line entry / dialog; newlines become spaces).
- **Every row can have one, but only when the current `[Mania]` section already has that parameter line:** remarks are read/written for the `[Mania]` section matching the current Keys; switching Keys / refreshing shows only that section's own trailing remarks. If the row shows `—` (the section has not written this parameter line), saving a remark prompts you to set that value first and does not invent a new line.
- **Empty remark:** saving an empty remark keeps an empty ` //` marker and the Remark column shows blank. This distinguishes “explicitly cleared by the user” from “never had a remark” and prevents the default rule remark from being seeded back later. You can write a remark again to overwrite it.
- **Default rule remarks (seeded on first opening the editor):** the first time the `.ini editor` is opened (`reload_ini`), each existing `[Mania]` section's `HitPosition` and `LightPosition` lines get their default rule remark when the line has no trailing `//` yet, and `skin.ini` is written (one-time migration). Lines that already have a custom trailing remark are not overwritten, and no parameter values are changed; however, the longer default HitPosition remark written by the previous version, if still present, is migrated to the shorter sentence above on the next `reload_ini`, while remarks edited by the user are not touched. Defaults: HitPosition line `Same as LightPosition; editing this updates both.`; LightPosition line `Changing this leaves HitPosition unchanged.` (Chinese defaults: HitPosition `默认同 LightPosition；改这里它也同步。`; LightPosition `改这里不会改 HitPosition。`). These are actual trailing `//` remarks written into the file.

**HitPosition / LightPosition linkage (manual edits in the .ini editor only):**

- **Changing HitPosition:** while typing in the edit field (plain text editing and the double-click popup both go through the same `_on_edit_text` / `apply_edit`), the pending value and preview immediately mirror `LightPosition` to the same value, and both rows in the parameter tree show it at once — but nothing is written to `skin.ini` yet. Pressing `Apply` writes both `HitPosition` and `LightPosition` in `[Mania]` to the new value; the status bar reads `Skin Editor: HitPosition = %s; LightPosition follows to %s (saved)` (Chinese: `皮肤编辑器：HitPosition = %s；LightPosition 同步为 %s（已保存）`). Value edits preserve each row's original trailing `//` remark (for example, after changing `HitPosition` to 470 both rows still carry their respective default rule remarks).
- **Clearing HitPosition:** clearing `HitPosition` and applying (an empty value = delete that line) also removes the `LightPosition` line, returning both rows to the default missing state; setting `HitPosition` again writes both again.
- **Changing LightPosition:** changes only `LightPosition` itself and **does not change `HitPosition` back**; HitPosition keeps its original value in pending and in the tree, and only LightPosition is written to disk; the status bar stays the ordinary message, for example `Skin Editor: LightPosition = 460 (saved)` (Chinese: `皮肤编辑器：LightPosition = 460（已保存）`).
- **“Equal by default” does not force old values:** opening the editor never rewrites existing different values in `skin.ini` (for example, an existing 475 / 480 difference is preserved as is); seeding the default rule remarks writes only trailing `//` comments and changes no parameter value; only actually editing `HitPosition` and applying syncs the two to the same value. Afterwards `LightPosition` can still be changed on its own, making them differ again.
- Only manual editing in the `.ini editor` gets this linkage; ordinary parameters still write only their own row, and other modules (`Apply Layout`, outline judgement line, ColumnWidth generator, etc.) are unchanged.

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

`Custom Note schemes` is the left-hand sub-tab of **Note schemes**, next to `Preset Note schemes`; on the right is still the shared 7K live preview with a draggable divider for horizontal resizing. Below the page title there is only one short description: “The nine-grid is the source: pick a cell above, then edit ① Palette for colour, outline and opacity and ② Shape for size / silhouette. After saving, return to Preset Note schemes and Apply palette / Apply shape — they stack.”

**Four top-level `tk.LabelFrame` sections from top to bottom: Source (with the LN L length setting on the same row) → ① Palette → ② Shape → Save.** The Source nine-grid frame and the **LN L length setting** are two peer `LabelFrame`s on the same row: Source (nine-grid + LN base) on the left, LN L length setting on the right; it is not a child of the Source frame.

**Source grid — nine cells (pick a cell to edit)**

At the top inside the frame is the 3×3 grid: columns `1 / 2 / S`, rows `Tap / LN head / LN body`; click a cell to edit it (the dark-blue highlight follows the selected cell). Pick a cell first, then adjust it in the sections below. To the right of the LN body L row (`1L / 2L / SL`) is the `LN base:` read-only dropdown, with options `LN- square / LN- nail / LN- percy / LN- circle / LN- classic / LN- line / LN- dash`; it is part of the source-grid frame, vertically aligned with that row, and is not in the ② Shape frame. At the bottom is one short status line: unchanged cells read `Cell: … — Unchanged — follows the current Notes look.`; modified drafts read `Cell: … — Draft changed — click “Save palette” or “Save shape” below to save.`.

| Row | Cells | Source-frame control | Adjustable in ① Palette | Adjustable in ② Shape |
|---|---|---|---|---|
| Tap | `1 / 2 / S` | — | colour, opacity, shared outline | width, height, corner radius, lock aspect |
| LN head H | `1H / 2H / SH` | — | colour, opacity, shared outline | width, height, corner radius, lock aspect |
| LN body L | `1L / 2L / SL` | right of L row: read-only `LN base:` dropdown | colour, opacity (L has no outline) | width (height, corner radius and lock hidden) |

- Tap / H default to white, width 100%, height 50%, radius 0% and **opacity 100% (255)**. Aspect ratio is locked to the visible w:h (2:1) by default; width/height can be 0 (invisible, still draggable back; at 0 the last non-zero ratio is kept); radius 100% = `min(w,h)/2`. Each cell keeps its own values when you switch cells.
- LN bodies default to white and **opacity 100%**, with width taken from the visible proportion of the current LN base; colour and opacity are set in ① Palette and width in ② Shape; the LN base is chosen to the right of the L row in the source grid, while height / corner radius / lock are hidden. The solid Ls of square / nail / percy / circle use the L slot; `LN- gradient`'s L takes its colour from the L slot and keeps a vertical alpha gradient (50% peak); the thin-line Ls of `LN- line / dash / classic` keep using the H slot, preserving their original match with the LN head's colour.
- The dark-blue selection highlight on the nine-cell buttons moves to the newly clicked cell every time; switching back from an L cell to an H / Tap cell re-homes the “Lock aspect (visible W:H)” control inside the ② Shape frame, avoiding the parent-container error. The nine-grid draft is shown live in the shared 7K preview on the right.

**LN L length setting (LN- percy only)**

- **Placement:** at the top, a peer `LabelFrame` on the right of the **Source grid — nine cells (pick a cell to edit)** frame and on the same row: Source (nine-grid + `LN base`) on the left, LN L length setting on the right. It is always shown, independent of whether `LN base` currently selects `LN- percy`; it exists only on the `Custom Note schemes` page, not on the `Preset Note schemes` page and not in the ② Shape frame.
- **UI:** on the left is a separate small preview `Canvas` (logical 164×112, dark background); on the right are the `Inset:` slider (0–200 px, step 1, default 95 px), a value label (e.g. `95 px`), the green **Apply** button below it and the grey explanation: `0 px = zero inset (flush with the other LN shapes); default 95 px. The zero line assumes a 74 px widest track (e.g. the test preset) with Tap- bold's Note H (about 37 px high); other track widths or Note H shapes may differ slightly.` Basis: among the 9 bundled presets the widest 4K track is 74 px (`test`, `Default - Circle`, `For LN WALL player - Circle`), the narrowest 33 px; Tap- bold's Note H source is 237×119, about 37 px high when displayed on a 74 px track — so zero inset is not exact for every track width / Note H.
- **Small preview:** completely separate from the shared 7K big preview on the right; it draws the three `1L / 2L / SL` Percy tail caps with the current draft palette (rounded capsule shape, real per-column colour / alpha), taking the top 260 rows of the mask. At y=24 a cyan dashed line is labelled `zero-inset line`; the caps move up and down with the slider. Dragging the slider only refreshes this small preview and the `N px` label in real time — nothing is written and the big 7K preview is not refreshed. Clicking **Apply** writes to disk and refreshes the big preview / other UI.
- **Meaning of the inset:** the generated Percy L keeps N fully transparent rows at the top, then moves the original Percy tapered tail cap (content starts at row 95) to row N; missing bottom rows are filled with the solid body, and the excess tail is cropped when the value grows. Output stays **237×32800**, and only the three L images `mania-note1L / 2L / SL` change; Tap and H are untouched. The measured default transparent top area is **95 rows** (matching the default 95 px); 0 px starts the cap at row 0 (zero inset).
- **Scope:** only LN shapes whose base mask is `ln_percy.png` — built-in `LN- percy`, or a custom LN shape using `LN- percy` as its LN base. Other shapes (`LN- square / nail / gradient / line / dash / circle / classic` etc.) are unaffected (Square keeps top transparent 0, Nail 26, etc.). The old `For Percy Players` preset is a legacy asset snapshot; it does not use this Note Studio rendering and is not changed by this slider.
- **Apply and persistence:** the value is stored in `tweaks.json → note_studio.percy_throw_px`, an integer 0–200; the default 95 is not written (keeping state clean), other note_studio save operations (Save palette / shape, Apply shape, etc.) preserve it, and it is saved / restored with the Notes snapshot in presets; startup, applying a preset and restoring a backup synchronize the slider from the saved disk value. Clicking **Apply** saves the current slider value to state: if the currently applied LN scheme uses the Percy base, it is re-rendered with the same shape geometry; otherwise the LN shape is switched / generated as built-in `LN- percy` (using the palette from the currently applied palette snapshot, or the current draft palette if no palette has been applied yet), the Tap half stays unchanged, and a new / existing Percy scheme is generated and linked. The operation is committed through `_finish_studio_apply`, undoable and logged; the success status bar reads `Apply Percy tail inset: N px` (Chinese: `应用 Percy 投出像素：N px`). After applying, the three L images have N transparent rows at the top (for example 0).

**① Palette**

- Below Source and above the ② Shape frame. Inside are four frames: the left column has two small frames, **Note body** above **Outline**; the middle is one tall **Opacity** frame spanning the height of the two left frames; the rightmost is **Existing palette**. In `Note body`, the colour row from left to right is a `Hex:` entry, the `Pick…` button, an `H` entry + `%`, an `S` entry + `%`, and an `L` entry + `%` (`Hex: [..] [Pick…] H [..] % S [..] % L [..] %`); in `Outline`, below the `Width %:` entry (0–45) and its `0 = off` marker, there is the same `Hex:` + `Pick…` + H / S / L trio (each followed by `%`). Type Hex directly or click `Pick…` to open the system colour picker; there are still no R / G / B input fields, and there is no OKLCH or colour-mode choice (no RGB / HSL / OKLCH radio, dropdown or hidden mode variable). In the middle, `Opacity` has only the opacity slider and percentage; it still applies to both the colour body and the outline.
- **The three HSL fields are 0–100% percentages:** each field keeps at most two decimal places and trims trailing zeros / the decimal point when displayed (e.g. `0`, `50`, `66.67`, `100`). `H%` is the hue-ring proportion (hue angle ÷ 360 × 100): pure blue is `H%=66.67, S%=100, L%=50`; values are no longer shown as 0–360° or 0–255 / 0–240 numbers. `S%` / `L%` are the usual saturation / lightness percentages. Internally `_tw.rgb_to_hsl` still returns an angle in 0–360, and the UI converts back with `H% × 3.6` on commit.
- **Live updates:** editing Hex updates RGB and all three H / S / L fields; editing any of H, S or L recalculates RGB / Hex in real time and refreshes the Note cell draft and shared 7K preview, and Combo / Hit preview drafts refresh in real time as well; choosing a colour with `Pick…` updates Hex and H / S / L together. An HSL edit in `Outline` updates the shared outline colour (`outline_color`), `outline_hex` and the preview's outline colour; `load_palette`, choosing an existing palette or loading a custom palette also synchronises all three HSL fields. Invalid input is ignored as before (the last valid colour stays).
- **`Existing palette` dropdown (rightmost frame):** the line above the dropdown reads `Edit from an existing palette:`, and the dropdown itself is read-only, defaulting to the placeholder `(new palette)`. The other choices are every name in the current palette library: built-in `Monochrome / Pastel / Vivid`, the user's `Nurture` and other custom palettes, and imported palettes. Selecting one immediately loads its 9 colour slots / opacity, shared outline colour and outline width into the nine-grid editor; a palette without an `outline_pct` field loads that field as 0 (so older palettes such as `Nurture` saved without an outline width can have one added this way).
- **Choosing a custom / imported palette → update in place:** with such a palette selected in the dropdown, clicking the green **Save palette** button directly updates the original palette record (`ns.update_custom_palette`): the original id, name and `builtin=false` are kept, and the current nine-grid 9 colour slots / opacity + shared outline colour + outline width `outline_pct` are written back. **No name prompt appears and no `(2)` copy is created**; after success the dropdown still shows that palette. On load the status bar reads `Loaded palette “%s”; Save palette updates this palette. Use Apply palette on Preset Note schemes to write it to the skin.`; on success it reads `Updated palette: %s (saved in place; use Apply palette on Preset Note schemes to apply it)`.
- **Choosing a built-in palette or `(new palette)` → create:** a built-in palette can be loaded into the nine-grid as a starting point, but it does not become an overwrite target and the built-in itself is left unchanged; **Save palette** opens a name prompt titled `Save palette` and creates a new custom palette (the load status is `Loaded built-in palette “%s”; Save palette will create a new custom palette.`). Choosing the `(new palette)` placeholder clears the edit target; Save palette also asks for a name and creates a new record without overwriting any existing palette. After success the dropdown returns to `(new palette)` and the status is `Saved palette: %s (new palette)`. Duplicate names for a new palette still get a suffix.
- **Dropdown refresh and re-apply:** the dropdown choices refresh when the palette library changes (save / rename / delete / import / preset refresh etc.); if the palette currently shown in the dropdown is renamed or deleted, the dropdown returns to `(new palette)` and clears the edit target. Updating in place changes only the palette library and selects it for the candidate preview; **it does not automatically rewrite the palette applied to the skin or the snapshot saved in existing presets**. To write it to the skin, still go back to `Preset Note schemes`, select the palette and click **Apply palette**.
- The outline width is saved with the palette as `outline_pct` (0–45, % of the shortest side, 0 = off); for the effective width the palette's saved `outline_pct` wins, and only a palette without the field (built-in / older palettes, or imported JSON without a width) falls back to the shape's own `outline_pct`. When the effective width is >0, Tap / H are outlined by eroding inward from the alpha contour (built-in masks too), and the shared outline colour is saved with the palette as well; **L has no outline at all**, and the opacity slider controls both the colour body and the outline.
- The nine-grid draft is shown live in the shared 7K big preview (Tap + LN + outline); both the draft and final PNG erode inward from the alpha outer contour — custom recipes use `render_recipe`, and built-in shape alpha masks follow the same erode / compose rules. This page has no separate Apply button: edits to the nine cells stay as a draft, and actually applying to the skin happens back in `Preset Note schemes`.

**② Shape — geometry and LN base**

- Below the ① Palette frame. The section heading is still `② Shape — geometry and LN base`, but the LN base dropdown now lives to the right of the L row in the source grid; this frame now contains only the three sliders `Width`, `Height` and `Corner radius`, plus `Lock aspect (visible W:H)` below them. Tap / H cells expose width, height, corner radius and lock; LN body cells expose only width, with height, corner radius and lock hidden.
- The `LN base` dropdown to the right of the L row in the source grid chooses the **L body silhouette master** of a custom LN shape (the matching built-in mask, resampled by `render_ln_body` to the L widths) and its default width; saving an LN shape uses this choice. H ownership is set explicitly by the Save-area checkbox and is unrelated to the LN base. It is not an outline option: L not taking an outline does not make this setting useless.
- **Save Tap shape only** → always saves the nine-grid Tap T + H geometry and outline width, and **does not save LN bodies**; the checkbox does not affect Tap, and a Tap shape always carries its own H recipe (`heads`).
- **Save LN shape only** → by default saves only the L body base / widths, no Tap T and no H (`has_head=false`); H then comes from the currently applied Tap shape. Only after ticking `Store Note H in the LN shape` in the Save area and then clicking `Save shape ▾` → `Save LN shape only` is the nine-grid H recipe stored in that LN shape too (`has_head=true`, `heads` = the nine-grid H geometry); from then on, applying that LN shape uses its H instead of Tap H. **It is independent of the LN base:** every base (`LN- square / LN- nail / LN- circle / LN- classic` etc.) stores no H by default, and `LN- circle` / `LN- classic` no longer include H automatically.
- **H priority at apply time:** every built-in Tap shape has a `head_mask`; among built-in LN shapes, `LN- circle / LN- gradient / LN- classic` still own H while the other built-in LN shapes have no `head_mask` and use Tap H. Custom LN shapes have no H by default and only count as own-H when saved with `has_head=true`. When applied, an LN shape's own H (built-in, or custom saved with the box ticked) takes priority over Tap H; otherwise the currently applied Tap shape's H is used (never tied to an old LN's H). H colour and opacity come from the palette's H slot.

**Save**

- The Save frame is below ② Shape. On the left of its control row are **two same-size green buttons** (116×30 px each, same width and height with the same green, font, padding and raised border): the ordinary **Save palette** button and the **Save shape ▾** Menubutton (with its own menu: `Save Tap shape only`, `Save LN shape only`), plus, to its right, the **unchecked checkbox `Store Note H in the LN shape`**. The clicked menu item chooses the target side; there is no extra target dropdown and no ordinary save-shape button. Either item still opens a name prompt (title `Save as Tap shape` for Tap, `Save as LN shape` for LN). The checkbox is unchecked by default: without it, choosing Save LN shape only stores just the L body / base / widths and no H; tick it first and then choose Save LN shape only to store the nine-grid H recipe in that LN shape too (for every base); saving a Tap shape always includes H and the checkbox has no effect on Tap. `Save palette` writes the 9 colour slots / opacity + shared outline colour + outline width `outline_pct` (0–45) to the palette library and does not save a shape: when the rightmost `Existing palette` dropdown holds a custom / imported palette, it updates that record in place (keeping its id and name, with no name prompt and no `(2)` copy); with `(new palette)` or a built-in starting point, it opens a name prompt and creates a new record (duplicate names get a suffix). `Save shape ▾` saves only the chosen side and no longer creates a palette or a unified shape as a side effect; after saving, only the list entry on the just-saved side is selected automatically, never both, and the active shape column also follows that saved side. This page has no separate “new shape” button: palette and shape creation both use the Save area.
- **Where a saved shape goes:** `Save Tap shape only` creates an entry only in the Tap silhouette list (`all_tap_shapes`); `Save LN shape only` creates an entry only in the LN silhouette list (`all_ln_shapes`). No new kind=both shape is generated. Both-kind shapes saved by older versions remain compatible and still appear in both columns (compatibility only, no longer created).
- **Fixed short hint** (one line below the Save buttons; it does not change with the selection): `Default: Note H is saved to the Tap shape. Tick the box to include H when saving an LN shape.` After saving, the status bar shows: Tap — “Saved Tap shape: … (Tap T + H geometry; LN bodies not saved)”; LN with the box ticked — “Saved LN shape: … (base …; Note H saved into LN as requested)”; LN without it — “Saved LN shape: … (base …; Note H not saved — the applied Tap shape's H is used)”.
- **After saving and special schemes:** saved palettes and shapes each enter their own library and can be reused with any pairing; go back to `Preset Note schemes`, select a palette and click `Apply palette`, select shapes and click `Apply shape` — the two stack into the final look. Special schemes remain only for fixed artwork: built-in `O2jam style`, external special PNG folder imports and special schemes already present in legacy state; in-app design uses the two kinds — palette and shape — and cannot create a new special scheme.
- **Cleanup on save:** any old temporary Custom Note override (`Custom/NoteCustom` and `note_custom` applied markers) is cleared, while the nine-cell draft values stay; then return to the `Preset Note schemes` sub-tab to apply it.
- **Names:** custom shape, palette and special-scheme names stay English (for example the `Mono` suffix); no Chinese translations are supplied, and saving a new palette or a shape asks for an English name (updating a palette in place shows no name prompt).
- **Legacy flow:** directly applying/restoring the old Custom Note nine cells exists only in the old implementation (with no UI entry), for old-preset/old-state compatibility; legacy Custom Note snapshots packed in old presets can still be restored by that compatibility path.

### Tweaks

**Tweaks** is a top-level tab with **no sub-tabs**: it is one vertically scrollable page that stacks six sections directly from top to bottom: **Score Percent → Selection Mod → Judgement line style → Stage light → Combo → Hit**. A vertical scrollbar sits on the right and the mouse wheel also scrolls; at 1280×860 the content is taller than the viewport and scrolls up and down.

The note at the top of the page reads: “Six sections in one page: Score Percent, Selection Mod, Judgement line style, Stage light, Combo and Hit. Scroll vertically when needed; each section has its own Apply buttons. Unapplied edits stay in memory and are discarded when the app closes.”

- All six sections now use the same `tk.LabelFrame` grey titled frame: **Score Percent**, **Selection Mod**, **Judgement line style**, **Stage light**, **Combo numbers (one group)** and **Mania hit textures (per image)**. Score Percent and Selection Mod no longer use a recessed panel / custom large heading — the title is shown by the outer LabelFrame, with the original inner controls and callbacks unchanged. Each section's Apply button still acts only on that module.
- In all six sections the apply buttons sit at the bottom right inside the frame: Score Percent, Selection Mod, Judgement line style and Stage light each have only a green **Apply**; the Score Percent and Selection Mod buttons now share the same font size / colours / padding as the others and have moved from the left radio area to the bottom right (no longer directly below the radio options). The bottom right inside the Combo and Hit frames still holds the pair of green **Apply** + red **Restore defaults**.
- Judgement line style has only the line / outline choices, so it has no **Restore defaults** button and keeps only a green **Apply** at the bottom right inside its frame. Stage light likewise has only a single green **Apply** and no **Restore defaults**. Only Combo and Hit have **Restore defaults**: Combo returns to white / 100% / 100%, Hit returns all images to factory, and each handles only its own section. The default presets do not clear Combo/Hit adjustments (see Tier 1).
- Every **Apply** / **Restore defaults** is a separate operation with its own snapshot; use **Restore last backup** to undo the most recent one.
- **Draft rules**: unapplied edits stay in memory and are discarded when you close the program (only states you have clicked **Apply** are kept). When you apply a preset, apply a new palette / shape in the `Preset Note schemes` sub-tab, or restore a backup, the Combo / Hit / judgement-line / stage-light controls refresh from what is actually on disk, and unapplied drafts are cleared too. The `Custom Note schemes` nine cells are separate design drafts kept when you save assets; directly applying/restoring the old Custom Note has no UI entry and exists only for old-preset/old-state compatibility.

#### Score Percent

Two styles; click the green **Apply** at the bottom right of this section to write them (the original + `@2x` are copied together):

- **Default (top right)**: the percent sign sits at the top right, below the score.
- **Middle (wide transparent bar)**: in lazer, `score-percent.png` is the `%` glyph at the end of the accuracy text and is drawn at the texture's intrinsic size — the wider the image, the further left the accuracy digits are pushed. It is not stretched with the aspect ratio and not forced to the centre.

#### Selection Mod

Two styles; click the green **Apply** at the bottom right of this section to write them:

- **Full version**: icons with the full mod names.
- **Simple version**: simplified icons.

#### Judgement line style

The Judgement line style section has just two radio options plus `Current: …` / `Pending: …` hints: **Line judgement line style** (default `Assets/JudgementLine/mania-stage-hint`, `KeysUnderNotes: 1`, no KeyImage block) and **Outline judgement line style** (`StageHint: empty`, `KeysUnderNotes: 0`, writes `KeyImageN/ND` per column). Changing the radio only selects; click the green **Apply** at the bottom right inside the Judgement line style frame to write it. There is no **Restore defaults** button here (only the line / outline choices); other sections and their drafts are untouched.

- **No longer circle-only**: outline style draws a ring or rounded-rectangle frame from **each column's currently effective tap silhouette**, one `KeyImage{i}` per column (different columns in the same `[Mania]` section can have different shapes; each section uses its own `ColumnWidth` / `HitPosition`).
  - Ordinary columns: follow the currently effective Tap shape in Note schemes — a round ball gets the pixel-exact circle recipe (`ring-circle-w{W}-h{HIT}`); other shapes (Tap-bold/light/round/circle etc.) generate a rounded frame / ring from the alpha outer silhouette (`ring-shape-<…>-w{W}-h{HIT}`).
  - Applied Notes palettes / shapes with custom shapes: likewise only use the currently effective shape's alpha silhouette / radius / width and height, never its colour.
  - **LN heads H do not take part in the ring/frame**; the outline follows taps only. Changing 1H/2H/SH to another shape does not make the outline hug H.
- **Stroke rule**: outline thickness is fixed at `t = 1.6 × W / 74`. Outer stroke → inner stroke transitions **synchronously on all four sides**: when the gap between the shape and the lane edge is `m ≥ t`, the whole stroke is drawn outside the silhouette (outer stroke); as `m` shrinks, the outer part is clipped by the lane edge to `m` and the remaining `t-m` is drawn inside the silhouette; at `m=0` (100% width) all four sides are inner stroke, flush with the edge without spilling into neighbouring lanes.
- **Auto-follow**: while outline style is on, the following operations regenerate / repoint `KeyImageN/ND` from the latest ini and current tap silhouettes within the same snapshot, and clean up generated images that are no longer needed:
  - clicking **Apply** at the bottom right inside the Judgement line style frame again (e.g. after changing the Notes palette / shape or layout widths);
  - applying a new palette / shape in Note schemes (after Tap shapes change);
  - changing `ColumnWidth` / `HitPosition` or clicking **Apply Layout** in the `.ini editor`;
  - applying a preset that changes widths/heights, restoring a backup, etc.
  - If generation fails, it switches back to the line style automatically and says so in the status bar.
- **Do not edit/delete the generated files by hand**: rings/frames and their cache live in `Custom/JudgementLine/` and are generated/cleaned by the program as needed; the read-only `Assets/JudgementLine/ring-circle-*` files are used for factory validation / failure fallback, not as day-to-day runtime files.

#### Stage light

Placed directly below **Judgement line style** and above **Combo numbers**. It changes only rendering parameters in the root `skin.ini` (`ColourLight#` / `StageLight`) and **does not change any PNG bytes**; per-column colour editing stays in the `.ini editor`, and `LightPosition` is still adjusted there too (no position control is added here).

- **UI:** the frame contains only the grey explanation, read-only Tap colour swatches (`note 1 #rrggbb` / `note 2 #rrggbb` / `note S #rrggbb`, with the actual colour as background; when no palette is available they show `—` and prompt you to apply one), **one** shared `Opacity:` slider (0–100% + percentage label), the current-mode hint, and a single green **Apply** at the bottom right; there is no **Restore defaults**, no custom colour input, and no dropdown / radio to choose note 1/2/S or columns. The grey text reads: `Line judgement line style only. Colour is detected automatically from the currently applied Tap colours (1 / 2 / S; LN H colours are not used). Opacity applies to all columns together. Ring style hides the stage light automatically. Per-column colours stay editable in the .ini editor.`
- **Colour source and per-column mapping:** colours come automatically from the currently **applied** Tap palette (the RGB of the `1 / 2 / S` RGBA slots in the Tap half-snapshot from `note_studio._applied_halves()`; LN H colours are not used), not from an unapplied candidate preview palette. If no palette has been applied yet, it falls back to the palette currently selected in Note schemes; if none is available, it asks you to apply a palette first. Each column gets Tap 1/2/S via the existing `_column_colors(k)` mapping (this skin: 4K = `[1,1,2,2]`, 3K = `[1,S,2]`, 7K = `[1,2,1,S,1,2,1]`; other key counts follow the same function).
- **What Apply writes:** for all 18 `[Mania]` sections (1–18K), it writes `ColourLight1..N: R,G,B,A` column by column; RGB is that column's Tap colour and **opacity is shared by all columns**: slider 0–100%, `A = round(percentage × 255 / 100)` (100% → 255, 60% → 153). When `mania-stage-light-full.png` exists, every section's `StageLight` is set to `mania-stage-light-full` (the full-alpha 161×193 baseline, alpha 0 at the top and 255 at the bottom; it replaces the default `mania-stage-light` 0–52 alpha baseline). It does not change `HitPosition` / `LightPosition`, does not write an unapplied Note palette, and does not change any PNG. The desired opacity is stored in `tweaks.json` under `stage_light.opacity` (0–1). Success status bar: `Stage light applied: Tap colours, opacity 60%.` (`%d`); in ring mode: `Stage light applied: ring judgement line hides it automatically (opacity 0%).`
- **Default 50%:** `DEFAULT_OPACITY = 0.5`, and `tweaks.json`'s `stage_light.opacity` is 0–1. When `stage_light.opacity` has never been saved: on startup in line mode, the tool automatically writes and remembers 50% (`alpha = 128 = round(0.5 × 255)`) to `ColourLight#` of every column in every `[Mania]` section (RGB is kept), with the slider showing 50% and enabled; in ring mode, it writes alpha 0, shows the slider at 0% and disables it, and remembers the desired default 50% (not 0, and not the ini's previous alpha / 255 such as 255); switching back to line restores 50% (alpha 128). If a saved `stage_light.opacity` already exists (for example the user set 60%), startup keeps that value and does not overwrite it with 50%. The slider's initial value comes only from saved `stage_light.opacity` (50% if absent); it is no longer inferred from the first `ColourLight#` alpha in the current ini.
- **Current line mode (`line`):** stage light is active and the slider is enabled; its initial value follows the rule above (the saved value, otherwise 50%). After adjusting it, click **Apply** to write; clicking **Apply** in line mode updates the saved desired opacity to the current slider value. Mode hint: `Current: line judgement line — stage light active`.
- **Current ring mode (`ring`):** the alpha of every `ColourLight#` is automatically set to 0 (RGB is kept), hiding the stage light; the slider automatically shows 0% and is disabled (cannot be dragged). Hint: `Current: ring judgement line — stage light hidden automatically (opacity 0%)`.
- **Switching and restoring:** clicking **Apply** in Judgement line style (or any other `apply_judge_style` path entering ring) first saves the previous desired opacity in `tweaks.json` (for example 60% on line → 0.6), then writes every alpha as 0; switching back to line restores every alpha from the remembered opacity (60% → 153) and re-enables the slider. When a saved value already exists (for example 60%), startup and line / ring switches use it: line uses the saved value, ring still forces alpha 0 and disables the slider, and switching back to line restores the saved value. When nothing has been saved yet, startup sync follows the 50% default above (line writes alpha 128; ring remembers a desired 50% but writes alpha 0); this startup sync is recorded in the Operation log as “Set stage light opacity”. Changing the Tap palette in ring and clicking Stage light **Apply** updates only RGB: alpha stays 0 and the saved desired opacity is not overwritten by 0; repeatedly refreshing rings in ring mode also does not replace the desired opacity with 0. Ring mode changes the alpha of `ColourLight#` but not its RGB, and not `LightPosition`; the `StageLight` pointer is only set to the full-alpha baseline when Stage light **Apply** is clicked and `mania-stage-light-full.png` exists.
- **Preview:** the stage-light preview is multiplied by the alpha of `ColourLight#` (not just RGB); it uses `LightPosition` (not `HitPosition`), is drawn at column width × texture aspect ratio with its bottom aligned to `LightPosition` (the anchor is mirrored when `UpsideDown` is on). So after switching to ring (alpha zero), stage light is hidden in the preview too, and opacity changes are reflected accurately.

#### Combo numbers (one group)

- The colour input is a `Hex:` entry + `Pick…` button followed directly by three H / S / L percentage fields (each followed by `%`, 0–100%, with the same formatting and update rules as above); plus opacity 0–100 and scale 10–300%; 0/1/2/3 previews. It keeps the original horizontal layout: `Hex:` / `Pick…` / H / S / L on one row, opacity + scale on the next (it does not use Note's four-frame palette layout).
- Ordinary combo textures and `@2x` textures always use the same single scale value; there is no separate `@2x` scale or follow option. Combo and Hit now share the same structure (colour / opacity / one scale).
- Compatibility: legacy `lock_2x` / `scale_2x` fields stored in old state are ignored and no longer take effect.
- Click **Apply** at the bottom right inside the Combo frame: `combo-*.png` (including @2x) is written only if the parameters are non-default or Combo was applied before. The first real apply saves the root original images into `Custom/orig/combo/`. Changing only Note/judgement-line settings does not create `Custom/orig/` or touch Combo files.
- Click **Restore defaults** at the bottom right inside the Combo frame: copies the factory Combo images back from `Custom/orig/combo/` (if Combo was never applied, it only resets the controls); other sections are untouched.

#### Mania hit textures (per image)

- Pick `300 / 200 / 100 / 50 / 0 / 300g` from the dropdown; adjust colour (`Hex:` entry + `Pick…`, followed on the right by the three H / S / L percentage fields), opacity and scale independently for each image. It keeps the horizontal layout: `Hex:` / `Pick…` / H / S / L on one row, opacity + scale on the next (no Note four-frame palette layout); Hit still uses one single scale. **Switching the dropdown does not lose the other image's edits**: edit 300, switch to 200 and edit it — the 300 draft is still there, and still there when you switch back.
- Click **Apply** at the bottom right inside the Hit frame: writes every hit key in the Hit section that is "non-default or previously applied" together (not only the image selected in the dropdown); the first real apply saves the originals into `Custom/orig/hit/`.
- Click **Restore defaults** at the bottom right inside the Hit frame: copies all Hit images from orig back to factory, clears all Hit drafts in this section, and resets the controls.
- Opacity 100% = fully opaque solid colour; the original Combo numbers are about 20% opaque and Hit about 75%; pushing to 100% makes them fully opaque.

#### Note schemes palettes / shapes, Texture tweaks, legacy Custom Note, and outline judgement lines in presets

- Presets now have **5 categories**, with dialog titles localized to the UI language: English **`Note schemes` / `.ini editor` / `Score Percent` / `Selection Mod` / `Texture tweaks`**, Chinese **`note 方案` / `.ini 编辑器` / `百分比` / `选择模组` / `贴图调整`**; at least one category must be ticked to save.
- **Texture tweaks** handles only `combo` / `hit` / `stage_light`; `note_studio` / `note_custom` / legacy `notes` still belong to `Note schemes`. A new preset's `tweaks/tweaks.json` is filtered by the ticked categories (`Note schemes` only → Notes keys only; `Texture tweaks` only → only `combo/hit/stage_light`; both → both groups), and `preset.json`'s `"texture_tweaks": true|false` records that category; old files without the field use the old automatic-whole-tweaks compatibility rule. See "Creating / editing presets" in Tier 1 for the exact stage-light relationship.
- **Note schemes palette / shape state is saved with presets**: `notes.studio` records the internal half-snapshot ids corresponding to the currently applied palette / shape; if there is an unapplied draft it records `studio_draft`. `note_studio` in the `tweaks/` snapshot stores the palette and shape libraries, special schemes and applied state (`custom_palettes / custom_shapes / schemes / fixed_schemes / applied`). Applying a preset restores the applied palette / shape (or applies the draft) and regenerates or links the generated images. Ring/frame generated images are not packed; they are regenerated on apply from the final Tap silhouettes and W/HIT, avoiding stale sizes or shapes.
- **Legacy formats still work**: the 9 bundled old presets (including `test`; old `palette / tap / ln` form) stay applicable, and their stage light has already been migrated uniformly to 50% (see Tier 1); the old `Assets/Notes` assets still ship (thin-line/dash/classic Ls still match H's colour; see "Shape specifications and schemes"). When a preset has no `note_studio`, only its `applied` marker is cleared; the player's palette, shape and special-scheme libraries are kept. An old preset carrying `tweaks/note_custom/` still restores its generated images and parameters through the old flow; an old preset saved on a Notes baseline (with no legacy Custom Note snapshot) can still clear the current legacy Custom Note overrides. The new Custom Note schemes workflow does not create those legacy overrides directly; the main flow uses the `note_studio` state above.
- **Confirmation dialog**: when creating a new preset while the current style is outline, or editing a preset whose saved style is outline, without the `.ini editor` category ticked → clicking Save pops up `askokcancel`:

  > With the ring judgement line style, you should tick the current skin.ini. Are you sure you want to leave it unticked?

  Cancel → stay in the dialog; OK → save, but the preset **does not include** the judgement-line style or layout-related ring/frame generated images / snapshots (no `skin.ini` snapshot of the `.ini editor` category is stored). Applying that preset does not change the current judgement-line style; the other ticked categories (such as `Note schemes` and `Texture tweaks`) still apply from their own snapshots. Line style does not trigger the dialog. Old presets (missing the `texture_tweaks` field) remain compatible under the old rules.

---

## Backup & restore (all tiers)

| Feature | What it does |
|---|---|
| **Automatic snapshot** | Before every operation that modifies the skin (applying a preset / applying a Notes palette or shape / saving, deleting or importing Notes assets / picking a palette / layout / Score Percent / Selection Mod / **Apply** or **Restore defaults** in any Tweaks section / editing a parameter in `.ini`…), the entire "writable skin state before the operation" is saved into `backup/latest/`. In Tweaks, all file writes, generation, and cleanup from one **Apply** or **Restore defaults** belong to the same snapshot transaction; if any step fails, the whole batch is rolled back and an error is shown — never half-applied. |
| **Restore last backup** (bottom right of the window) | Switches to the **rightmost, always-present** **Operation log** tab: it lists which files the last operation overwrote/deleted, which files it added, and what changed in `state.json`. The **Restore this backup** button at the bottom right inside the page is what actually restores; with no snapshot, the page shows guidance and disables the button. |
| **Restore = exact undo** | Writes back overwritten/deleted files; deletes files added by that operation (such as generated images or special bitmaps under `Custom/NoteStudio/…`, legacy Custom Note `Custom/NoteCustom/…`, ring/frame generated images, Combo/Hit `Custom/orig/…`); restores `tweaks.json` `note_studio`/`note_custom`/`combo`/`hit`/`stage_light` parameters and `state.json` (`last_tap` / `last_ln` / `judge_style`) as well; and refreshes the tabs (Note schemes selection, Tweaks widgets/judgement line, `.ini editor`). |
| **A restore can itself be undone** | The state before a restore is also recorded as the new `backup/latest`: clicking **Restore last backup** → **Restore this backup** again undoes the restore you just did (the operation name in the log reads "Restore last backup (undo/redo: …)"). |
| **`Custom/orig/`** | Factory snapshots for Combo / Hit, used by **Restore defaults** inside the Combo / Hit frames (and inside the snapshot scope). |
| **Legacy Custom Note cleanup** | Direct nine-cell apply/restore defaults exists only in the old implementation (with no UI entry), for old-preset/old-state compatibility. In the main flow, applying a new palette / shape in `Preset Note schemes` or saving an asset (palette / shape) in `Custom Note schemes` clears old temporary overrides while keeping the nine-cell draft, judgement-line style and Combo/Hit. |

**What a snapshot records:**

- **Status bar vs. Operation log**: the bottom status bar gives one line of transient feedback for the current page (`Ready.`, Applied, Restored, Saved, switched, error…); it lists no files, no times, and cannot restore. The **Operation log** page is the persistent record of the last operation plus the restore entry point.
- **Scope**: **all top-level files** in the skin root (`skin.ini`, `tweaks.json`, Combo/Hit, score-percent, selection-mod icons…) + `Custom/**` (generated palette / shape output and special bitmaps in `NoteStudio/`, legacy `NoteCustom/` images, factory snapshots in orig, rings/frames and cache in `JudgementLine/`) + `state.json`.
- **Excluded**: read-only assets (`Assets/Notes`, `Assets/JudgementLine`, etc.), presets, `settings.json`, and the program itself.
- **No change = no slot consumed**: an operation that produced no change at all (for example clicking **Restore defaults** while everything is already default) does not overwrite the previous snapshot.
- **All extra files are removed on restore**: on restore, any file in scope that exists now but not in the snapshot (including files you manually placed there after the operation) is deleted — the "Added files" section of the log lists them one by one; read it before restoring.
- **One slot**: `backup/latest/` keeps only the most recent operation; there is no history stack, and older states cannot be restored.
- **Cleared on skin change**: after changing the output root / relocating in Settings, the old snapshot is cleared (so a backup from skin A is never restored into skin B).

> A full snapshot is about 206 files / 1 MB (larger after applying Notes palettes / shapes, using legacy Custom Note or generating ring/frame images, and adjusting Combo/Hit). That is what lets restore do "what the log says will be restored, is restored".
>
> To get back to a clean default: click **Restore defaults** inside both the Combo and Hit frames in **Tweaks**; for Judgement line style choose **Line judgement line style** and click **Apply**, then choose your palette / shape in Note schemes or apply a default preset (default presets do not clear Combo/Hit adjustments). Do not delete `Custom/orig/` by hand; without it there are no factory images to restore.

---

## Note schemes / FAQ

1. **Press Apply when you're done**: for palette work go directly to the `Custom Note schemes` sub-tab and use ① Palette (left column Note body / Outline, middle Opacity, rightmost Existing palette) to change colour, outline and opacity (the initial nine cells are white at RGBA alpha 100%, with a pure-white shared outline and outline width 0). The `Current palette… ▾` menu on the preset page still has only rename / delete; editing lives in the `Existing palette` dropdown on the right of the custom page. That read-only dropdown defaults to `(new palette)`: choose a custom / imported palette and **Save palette** updates that record in place (no name prompt and no new copy); only the placeholder default or a built-in starting point opens a name prompt and creates a new custom palette (built-ins cannot be overwritten; new names get a suffix on duplicates). The outline width is saved with the palette too: the palette's `outline_pct` wins, so save a 5% width together with the palette. After saving, still go back to `Preset Note schemes`, select the palette and click **Apply palette** — saving changes only the palette library, not the applied textures or snapshots inside saved presets. Just clicking palette cards or shapes only changes the candidate preview and writes nothing; to write to the skin, select a palette and click **Apply palette**, or select shapes and click **Apply shape** (for special schemes, `Apply special`). To change only Tap or LN colours, edit the matching slots in the nine-grid editor (Tap `1/2/S`, H `1H/2H/SH`, L `1L/2L/SL`): load the target custom palette in the `Existing palette` dropdown and save to update it in place, or keep `(new palette)` to save a new one; then click **Apply palette**. To try a shape, just select it and click **Apply shape**. `Custom Note schemes` has no separate Apply button: edits to the nine cells stay automatically as a draft. Save a shape with the green **`Save shape ▾`** menu: choose `Save Tap shape only` or `Save LN shape only` (the clicked item chooses the side and still opens a name prompt; there is no extra target dropdown). Saving Tap saves Tap T + H and no LN body (the checkbox does not affect Tap). Saving LN by default stores only the L body / base / widths (the LN base is chosen to the right of the L row in the source grid) and no H, so H comes from the currently applied Tap shape; only after ticking “Store Note H in the LN shape” in the Save area and clicking `Save shape ▾` → `Save LN shape only` is the nine-grid H recipe stored in that LN shape too (for every base; `LN- circle` / `LN- classic` no longer include H automatically). At apply time, an LN shape's own H (built-in, or custom with the box ticked) takes priority over Tap H. There is no separate “new shape” button: palettes and shapes are both created from the Save area on the custom page. Then return to `Preset Note schemes` and apply the palette / shape separately. **Tweaks** is now one vertically scrollable page; each section has its own green **Apply** (only Combo / Hit also have `Restore defaults`); unapplied edits are kept only in memory for this run and are lost when the program closes.
2. **Apply Layout ≠ Apply in the parameter area**: the former writes the whole layout (all key counts); the latter normally writes one field for the current key count — the one exception is `HitPosition`, which also writes `LightPosition` (see the .ini editor in Tier 3).
3. **One palette + one shape set = the final look**: ① palette colours are shared by Tap / H / L; to change only Tap or LN colours, edit the matching slot in the nine-grid editor, choose the target custom palette in the rightmost `Existing palette` dropdown and click **Save palette** to update it in place (or keep `(new palette)` to save a new one), then click **Apply palette**; to try a shape, just select it and click **Apply shape** — no need to save anything else first. Re-applying a palette keeps the currently applied shapes, and re-applying shapes keeps the currently applied palette; applying either first never erases the other. Drag the divider at the left edge of the shared preview on the right to resize it horizontally; it shows the current candidate or the nine-grid draft.
4. **Do not run two instances at the same time** (they would both write `skin.ini` and backups).
5. **Switch skins or restart osu! after applying**: osu! caches textures. stable reads the `Skins` folder directly — just reload the skin in-game; lazer works on a **copy made at import time** (it does not read the skins directory live), so after updating, delete the old entry / re-import the new skin, otherwise you will still see the old look from when you imported it.
6. **Aspect** is in the `.ini editor` top toolbar (preview only; it does not change the size of Score Percent textures).
7. **The only writable area is `Custom/`**; `Assets/` is read-only. Do not delete `Custom/orig/` (factory snapshots) or the cache indexes in `Custom/JudgementLine/` by hand; **Restore defaults** or applying a new Notes palette / shape cleans up generated images that are no longer needed, and all originals stay untouched in the read-only `Assets/`.
8. **Presets grow in size according to their categories**: a new preset copies Combo/Hit custom images only when `Texture tweaks` is ticked and such data exists; with only `Note schemes` ticked it saves the Note-scheme-owned applied palette / shape state (or a draft), regenerated on apply; `.ini editor` stores the full ini snapshot. A bundled old preset's `Texture tweaks` contains only the Stage light 50% record, with no Combo/Hit images.
9. **Moving the program**: `presets/`, `settings.json`, and `state.json` live in the program folder; copying only the exe will not bring your presets along. In standalone mode the skin path is stored as an absolute path; if you move osu!, use `Settings…` → `Relocate / re-detect all paths`.
10. **Old presets / old backups**: the 9 bundled old presets (including `test`) and old presets without the new `note_studio` data still apply; these 9 presets' stage light was migrated once to 50% (`texture_tweaks: true`, snapshot with only `stage_light.opacity: 0.5`, and their `skin.ini` has `ColourLight#` alpha 128 with the full-alpha `StageLight` baseline) and is not re-migrated on every startup; an old preset with no `note_studio` only clears the Notes `applied` marker and keeps your palette / shape / special-scheme libraries. If a preset name is cut off by an IME in rare cases, select the preset and use `Edit` to rename it.
11. **Where are shape rename and shape JSON import/export?** In the ② Shape toolbar of `Preset Note schemes`: `Current shape… ▾` → `Rename current shape…` / `Delete selected shape…` both act on the current item of the column you last clicked (Tap silhouette / LN silhouette); built-in shapes cannot be renamed or deleted, and the prompt says only your saved / imported shapes can be changed. Renaming keeps the id, geometry / LN base / H recipe; duplicate names automatically get the old `(2)` suffix, and the current Tap / LN selection follows the new name. `Import / Export ▾` → `Export current shape JSON…` exports the current custom / imported shape (kind=tap / ln or legacy both, with kind / name and geometry recipes but no internal id / builtin; built-in shapes are refused because their masks cannot be deserialised into a recipe). `Import shape JSON…` accepts a bare descriptor or `{"shape": descriptor}`, validates the kind, numeric fields and LN base, and adds a new custom shape (new id, duplicate suffix, selects the matching Tap / LN side and sets the active shape column); legacy both can still be imported and shown in both columns, but designer saves never create new both shapes. This is not the special-scheme PNG-folder import at the bottom. There is no separate “new shape” button; like palette creation, the entry is the Save area on the custom page: `Save shape ▾` → `Save Tap shape only` / `Save LN shape only`. The JSON `has_head` / `heads` fields still decide whether H is present; when saving through the UI, H is controlled only by the Save-area checkbox.

---

## File structure

```
7912 Skin Customizer/
  SkinCustomizer.exe    # packaged main program
  skin_customizer.py    # source
  data/
    note_studio.py      # shapes / palettes / specials / shape JSON import-export / rendering / apply
    note_studio_ui.py   # Note schemes page, preset palette/shape menus and shared 7K big preview
    note_designer_ui.py # Custom Note schemes (source grid, palette, shape and save area)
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
  tweaks.json             # applied state belonging to Notes (notes / note_custom / note_studio) and to Texture tweaks (combo / hit / stage_light.opacity)
  Custom/                 # the only writable derived area (created on first palette / shape apply / import / Combo, Hit tweak / outline apply; inside snapshot scope)
  NoteStudio/
    rendered/<scheme-id>/ # generated PNGs from applied palettes / shapes; copies made when a special scheme is applied (Tap/H/L; animation frames)
    fixed/<fx-id>/      # source bitmaps for imported or legacy special schemes
  NoteCustom/           # kept only for legacy Custom Note compatibility
  orig/combo/           # Combo factory snapshot
  orig/hit/             # Hit factory snapshot
  JudgementLine/        # dynamically generated rings/frames (ring-circle-* / ring-shape-* + cache manifest)
Assets/                 # read-only assets
  Notes/ …              # originals (likewise for score-percent / selection-mod)
  JudgementLine/        # line mania-stage-hint, empty; ring-circle-* for validation / failure fallback only
```

> `note_studio.percy_throw_px` in `tweaks.json` is the inset in pixels for the **LN L length setting** (integer 0–200, default 95; the default value is not written, keeping state clean).

---

## Want to know "why it's designed this way"?

This guide covers only **how to use it and what is in it**. For the design thinking, reading trade-offs, and why the geometry/opacity values are what they are, see the companion design notes: **[7912的osu!mania 皮肤设计经验帖.md](7912的osu!mania%20皮肤设计经验帖.md)** (in Chinese; for skin designers and curious players — not required reading before using the tool).
