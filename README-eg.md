# 7912 v1.5 Player Guide — Skin & Skin Customizer

**7912 v1.5** is an osu!mania skin; **7912 Skin Customizer** is the graphical customization tool bundled with it. You don't need to copy files by hand to swap textures, apply presets, edit `skin.ini`, or make deeper customizations.

This guide only answers player questions: **what is in this skin, how does each tab work, and how do I undo changes?** For the "why was it designed this way", see the design notes linked at the end.

> Not sure how much you want to change? Look at the table below first and read only the tier you care about.

| If you only want to… | Read | Tabs used |
|---|---|---|
| Pick a ready-made look and start playing | **Tier 1** | Preset |
| Pair palettes and shapes in Note schemes, then click Apply palette / Apply shape to stack them into the final look | **Tier 2** | Note schemes |
| Change lane / judgement-line layout; tune Score Percent, Selection Mod, judgement-line style, Stage light, Combo or Hit; create and save Note palettes/shapes | **Tier 3** | Note schemes (Custom Note schemes sub-tab), .ini editor, Tweaks |
| Undo a mistake / restore a backup | "Backup & restore" at the end | Operation log (restore buttons and multi-step history live inside it) |

---

## Before you start (launch & interface)

### Launching

| Method | File | Python required? |
|---|---|---|
| Prebuilt, no Python needed | `SkinCustomizer.exe` (single file) | No |
| **Latest source (the version this guide describes)** | `skin_customizer.py` | Python 3.10+ (with `tkinter`), `Pillow` and `numpy`; the Stable preview ships `vendor/osu_toolbox` (MIT) and `vendor/pygame` 2.6.1 (LGPL, native extensions for **CPython 3.12 / Windows x64**), while the OGG/MP3 audition extension `vendor/_miniaudio.pyd` also targets CPython 3.12 / Windows x64. Other Python versions can run the rest but need matching native dependencies; the no-Python packaged EXE is the easiest option |

> **Version and build:** this source is **`v1.5_dev11`** (development codename dev11, not a formal v1.5 release): on the verified stable dev10 delivery baseline, the persistent preview now renders the actually applied skin with the **MIT-licensed OSU-Toolbox v0.3.3 Stable legacy renderer**. This round implements Stable only; Lazer is not implemented and no selectable Lazer entry is offered. The `SkinCustomizer.exe` beside it is the previous delivery checkpoint (Stable for applied skin; draft projection added in source below is not in that package yet; packaging resumes when development is complete): **2026-12-21 22:27:14, 38,044,810 bytes, SHA-256 `65013D2ACA1C056C51CA7A0655E0BD71428F6B089AA4A780A0FCEA39357BEA61`**. It includes dev9 simplification, data fixes, preview optimizations, multi-step history, standalone `.osk`, diagnostics, the thin-LN fix, window sizing and adaptive scrollbars, palette `+` / shape `New shape…` entry points, right-click edit/rename/delete with in-place geometric shape editing, Percy keyboard nudging, removal of redundant preview-only captions, and bundled miniaudio 1.73 (OGG/MP3 audition independent of system MCI). This final dev10 build also completes **H/S/L sliders for all four colour rows: Note body, Outline, Combo and Hit** (H is the real hue spectrum; S/L are 0–100%), while the outline-width short slider stays **0–45%**, and adds a **`4K lanes: Outside/Inside ⇄` / `Left/Right ⇄`** quick toggle on Preset Note schemes. All 12 shipped hitsounds are OGG; the converted `normal-hitnormal.ogg` is now classified as **original**, not replaced. This final build also contains two fixes driven by a real osu! stable capture: **the ring generator strips trailing `//` comments before reading HitPosition, so the actual 475 no longer falls back to 402 and stale h402 ring assets are regenerated/repointed at h475; stage-light opacity is actually baked into the managed `mania-stage-light-baked.png`, fully transparent in ring mode and restored to the remembered percentage in line mode**. The final UI also merges the two in-house canvases (Note schemes and INI editor) into **one persistent right-hand preview dock shared by all five top-level tabs**, with a single `Keys` (1–18K) + `Aspect` pair. It switches between Note candidates, nine-grid drafts, Note drafts embedded in Tweaks, pending INI edits and the actual applied skin on other tabs. The obsolete fixed “Big preview (7K, shared)” heading/footer and the non-functional INI `stable/lazer` Client dropdown are removed. That intermediate EXE was also checked with `--stable-preview-selftest <skin folder>` in an isolated sandbox: the vendored `ManiaRenderer` produced two 640×360 RGB frames with 16,078 changed pixels, while hashes of the rendered skin files stayed unchanged; full `--selftest` and a real OGG `--audio-selftest` also passed. The EXE is a build artifact and never rebuilds automatically; the packaged skin check warns when it is older than runtime sources.

**Where to put it:**

- **Default: inside the skin root** — `7912 v1.5/7912 Skin Customizer/` (this folder ships with the skin package). The program treats the parent folder as the skin root.
- **Standalone use is supported too**: copy `7912 Skin Customizer/` anywhere (Desktop, a separate folder, etc.) and run it there. On first launch it automatically looks for osu! (stable or lazer) skins whose name contains `7912` and whose version is ≥ 1.5; when using lazer's "external editing", it also automatically finds the temporary export folder under `%LOCALAPPDATA%\Temp\<hash>\`.
- **Advice for lazer users**: before importing the skin into lazer, copy `7912 Skin Customizer/` to your Desktop or another separate folder and run it from there — that way lazer's import / external-edit export does not pull the program (presets, backups, etc.) into the skin. Keeping it inside the skin and running it there also works.
- If auto-detection fails, a **dialog asks you to choose the skin root manually**; it remembers the choice once made.

> The lower left always shows one line: the active **Output (skin root)** path. Full **Source (assets)** and **Preset** paths live in `Settings…`. To change paths: `Settings…` → each row's `Change…`; if you moved osu! or the skin: `Settings…` → `Relocate / re-detect all paths`.
>
> Language: `Settings…` → **Language** at the top (English / 中文). Choosing a language immediately rebuilds the whole UI and applies it — no restart is needed; you can switch back and forth and keep using all five tabs, the Custom Note page and the previews.

### Interface overview

From top to bottom:

- **Main window = five top-level tabs on the left + one persistent real Stable preview dock on the right.** Tabs are Preset / Note schemes / .ini editor / Tweaks / Operation log. The dock header has the single shared **Keys** (1–18K, default 4K) and **Aspect** (preset or typed ratio) controls. Its status line reads **`Stable · OSU-Toolbox v0.3.3`** on applied-skin pages. The applied skin is composited to an RGB frame by the vendored upstream `osu_toolbox.render.renderer.ManiaRenderer` through its production `render_frame_state` order, at a target of about 60 FPS (high-resolution timing during animation, 10 ms schedule; measured about 59.5 FPS here, around 2 ms upstream composition once warm). About 144/165 Hz is not reachable through the current Tk/PhotoImage display chain: measured ceiling was about 81 FPS at about 54% of one core; the bottleneck is per-frame image presentation and timer granularity, not the upstream compositor. The `Animate` checkbox pauses on the current real frame with zero renderer calls and resumes when checked. In a 20 s run over 8,439 frames only one current Tk object stayed alive; working set moved 0.49 MB with no growth tied to frame count. This is neither the in-house Pillow `SkinPreview` nor official osu!lazer. At 1024×680 the dock keeps about 250 px and the main pages about 750 px; drag the vertical sash to resize.

| Tab | Tier | In one sentence |
|---|---|---|
| **Preset** | Tier 1 | Pick a ready-made setup |
| **Note schemes** | Tier 2 | ① Palette + ② Shape = the final look (the left-hand Preset Note schemes tab is a two-step panel, sharing the main-window persistent preview on the right with Custom Note schemes, with Keys/Aspect selectable in the dock) |
| **.ini editor** / **Tweaks** | Tier 3 | Edit layout and ini parameters; Tweaks is one page with six sections: Score Percent → Selection Mod → Judgement line style → Stage light → Combo → Hit |
| **Operation log** | All tiers | See what the last operation changed and restore any step from snapshot history (the latest 30 pre-change states are retained) |

- **Below**: one Output (skin root) path line + `Hitsounds…` / `Settings…` buttons. Source and preset paths live in Settings. `Hitsounds…` opens the separate hitsound editor. Backup restoration now lives only in **Operation log**; the duplicate global restore button was removed.
- **At the very bottom**: a one-line status bar — transient notices only (`Ready.` / Applied / Restored / Saved / errors…); the detailed list is on the **Operation log** page.
- **Window sizing and adaptive scrollbars**: main window minimum **1024×680**; `Settings…` defaults to about 600×540 with a **480×320** minimum and a pinned footer `Close`; `Hitsounds…` minimum **760×460**; preset editor dialogs measure content (at least **440×460**). `data/autohide.py` centralizes scrollbar visibility from the live scroll range: hidden when the viewport fits everything, shown only on overflow, hidden again after enlarging. Orientation follows content flow: the left-to-right palette strip scrolls horizontally; top-to-bottom lists, trees, logs and forms scroll vertically. Palette strip, preset list, hitsound table, INI tree, Operation log history/text, Tweaks page and Settings all use this mechanism rather than permanent bars.

> **Changes are only written to the skin after you press the corresponding button.** Just selecting, dragging, or changing the preview = not applied yet.
>
> Every operation that actually modifies the skin first saves a full-state snapshot automatically; if you click something wrong, go to **Operation log** to restore it (see "Backup & restore" at the end).

---

## Tier 1 | Just use a ready-made preset

> For: players who don't want to study parameters and just want a good-looking, comfortable setup to start playing.
> Tab used: **Preset**.

### How to use it

The note at the top of the Preset page reads:

> A preset saves a fixed combination of the current choices from the other tabs: Note schemes, .ini editor, Score Percent, Selection Mod and Texture tweaks.
> Click "New preset" to save. Applying a preset restores only the categories it contains; the rest stay unchanged.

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

**Standalone `.osk` export:** the preset toolbar also has `Export .osk…` (selected preset) and `Export all .osk…` (all nine bundled presets, one package each). A `.osk` is just a standalone skin ZIP without the program. The exporter copies the current skin into a disposable temp folder, applies the chosen preset there with the same semantics as **Apply**, rewrites `skin.ini → [General] Name` to `7912 v1.5 · <preset name>`, and atomically writes the archive. It contains gameplay files only (root textures/audio/`skin.ini` plus any `Custom/` assets the preset needs) — never the Customizer exe/Python/presets/backups/history/state, `settings.json`, `tweaks.json`, or `Custom/orig`. The real skin and its snapshots are untouched. Exporting to an existing `.osk` replaces it only after the new archive is complete; a failed batch stops with earlier packages left in place. Missing referenced assets are reported in the completion message. The all-presets command produces nine separate skins, not one merged skin.

**Clicked something wrong?** Open the always-present **Operation log** tab → bottom-right **Restore this backup**; for earlier states select an entry in snapshot history and restore it.

### The 9 bundled presets at a glance

> Nine presets ship with the program: eight common presets plus the `test` control. If you or someone else saved extra presets, they will appear in the list as well.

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
| **test** | Pastel | Tap- bold | LN- square | Fixed Playfield (480 base) | 475 | Bundled test / comparison setup: round-skin 4K geometry (74 wide, start 178) with brick-shaped Tap and square LN |

How to read the table:

- **Bar / Circle** refer to the judgement-line base and geometry family of the setup: **Bar (brick / bar skin)** puts the judgement line at 456, **Circle (round skin)** puts it at 475 (leaving room below for the glow, moved up by 5 overall); the names come from the original design. The 475 here is **HitPosition**; the round skin's width base is covered in the next bullet.
- **Fixed Playfield (fixed total width)**: the overall stage width is fixed, so each lane gets narrower as the key count grows. **Fixed Lane (fixed per-lane width)**: each lane keeps its width, so the total width grows with the key count. The width scheme in the table applies to all key counts — it is not set for one particular K.
- The two **Circle** presets belong to the Fixed Playfield family but use the **480 base**: total width = `480 × 0.618 ≈ 296.6` (1–9K) / doubled (10–18K), so 4K = 74 wide / start 178, HitPosition 475.
- **For Mapper** belongs to the Fixed Lane family but uses **narrow 33 lanes**: every lane is 33 wide, centred at 1–16K and right-aligned at 17/18K so it does not exceed the 5:4 stage; HitPosition 475.
- Both of these are **special geometries shipped with presets**; the generic baselines for `Apply Layout` and the ColumnWidth generator in the `.ini editor` are still Fixed Lane 57 and Fixed Playfield 456×0.618 (see Tier 3).
- **LightPosition is now unified in the presets:** all 9 presets (162 `[Mania]` sections in total) now have `LightPosition` == that section's `HitPosition`. Only the three differing presets — `Default - Circle`, `For LN WALL player - Circle` and `test` — were changed: 18 sections each, 54 in total, changing only `LightPosition` from 480 to 475; the other 6 presets were already equal and remain unchanged; that change touched only the LightPosition values above and left HitPosition unchanged. See the next bullet for the separate stage-light migration. This unifies the presets only: the current skin's `skin.ini` still governs its own values; opening the editor does not auto-change them, and only editing `HitPosition` syncs `LightPosition`.
- **All 9 bundled old presets have been migrated to Stage light 50%:** `For LN WALL player - Bar`, `For LN WALL player - Circle`, `For Mapper`, `Default - Bar`, `Default - Circle`, `For NEW players`, `test`, `O2jam style`, `For Percy Players`. Each now has `tweaks/tweaks.json` containing only `{"stage_light": {"opacity": 0.5}}`, and `preset.json` now has `"texture_tweaks": true`; names, legacy `notes` palette / Tap / LN, Score Percent, Selection Mod and covers are unchanged. In every `[Mania]` section (1–18K) of each preset's `skin.ini`, the RGB of `ColourLight1..N` comes from that preset's old Tap palette while keeping this skin's `_column_colors(k)` mapping (4K `[1,1,2,2]`, 3K `[1,S,2]`, 7K `[1,2,1,S,1,2,1]`, etc.), alpha is **128 (50%)** for all, and `StageLight` is `mania-stage-light-full`; `LightPosition` / `HitPosition` are unchanged (still equal within each preset, at its original 456 or 475), and the old Notes selection / images are unchanged. Legacy palette mappings: Monochrome Palette → monochrome (Tap 1/2/S all-white `#ffffff`); Pastel Palette → pastel (`#ffffff/#80bfff/#ffdf80`); Vivid Palette and O2jam style → vivid (`#ffffff/#40cfff/#ffcf40`). This was a completed one-time migration, not something re-run on every startup. Applying any of these old presets restores stage light with that preset's Tap colours + alpha 128 (50%) + the full-alpha baseline, the old Notes flow still works, and the root `tweaks.json` receives `stage_light.opacity = 0.5`.
- All 9 bundled presets save the **line judgement line style**. Want an outline judgement line? Apply a preset first, then go to the **Judgement line style** section of **Tweaks** in Tier 3, choose **Outline judgement line style**, and click that section's **Apply**. To reuse it with one click later, save your own setup as a preset (see "Saving your own setup" below; remember to tick `.ini editor`).
- These 9 are **bundled presets in the legacy format**. They still apply in one click, using the old `palette / tap / ln` path and compatibility assets internally. The Tap/LN names in the table are the legacy combinations they store (such as `LN&Tap- circle` and `Tap- o2jam`), not the general shape list of the new library. `O2jam style` is also available as a **special scheme** made of fixed colour bitmaps: it does not take part in palette, outline or shape replacement.

### Creating / editing presets

The New preset / Edit preset dialog lists **5 categories** in this fixed order, with titles localized to the UI language: in English **`Note schemes`, `.ini editor`, `Score Percent`, `Selection Mod`, `Texture tweaks`**; in Chinese **`note 方案`, `.ini 编辑器`, `百分比`, `选择模组`, `贴图调整`**. At least one category must be ticked to save. The edit dialog size is **520×590** (the height is no longer the old 540).

- **Note schemes**: the current note palette and shapes; Note-scheme-owned state such as `note_studio`, `note_custom` and legacy `notes` is still saved and restored by this category.
- **.ini editor**: the full `skin.ini` snapshot (column widths, ColumnStart, HitPosition, `LightPosition`, `[Colours]`, the colours / current alpha of `ColourLight#`, `StageLight`, judgement-line mode and every other ini line).
- **Score Percent**: the selected percent style; the chosen middle target key count is also saved as `score_percent_keys` metadata (1–18, default 4K). The dialog display name stays `Middle (wide transparent bar)`; the key count does not change it.
- **Selection Mod**: the selected mod icon version.
- **Texture tweaks**: handles `combo`, `hit` (including `tweaks/combo` and `tweaks/hit` custom images) and `stage_light` (the desired stage-light opacity) in `tweaks.json`; it does **not** include Note-scheme-owned `note_studio` / `note_custom` / legacy `notes` state.

The values beside the checkboxes are localized too: `Note schemes` shows `[palette name] Tap=shape name, LN=shape name` (Chinese uses `，` between the two parts; Tap / LN stay uppercase); `.ini editor` shows `current root skin.ini` (Chinese `当前根目录 skin.ini`); `Score Percent` shows translated variant names such as `Default (top-right)` / `Middle (wide transparent bar)` (Chinese `默认（右上角）` / `中间（宽透明长条）`), not the internal ids `default` / `middle`; `Selection Mod` shows `Full version` / `Simple version` (Chinese `完整版` / `简洁版`); `Texture tweaks` shows `Stage light 50%` (Chinese `舞台灯光 50%`). Empty values follow the UI language: English `— none stored` / `— nothing selected` / `— none` / `— (skip)`; Chinese `— 未保存` / `— 未选择` / `— 无` / `—（跳过）`; the immediate hint when unticked is `— will be skipped` / `— 将跳过`. The details summary (`preset_summary`) uses the same localized titles and values, e.g. English `Note schemes: ...`, `.ini editor: full snapshot`, `Score Percent: ...`, `Selection Mod: ...`, `Texture tweaks: ...`; Chinese `note 方案: ...`, `.ini 编辑器: 整份快照`, `百分比: ...`, `选择模组: ...`, `贴图调整: ...`.

A new preset's `tweaks/tweaks.json` is filtered by the ticked categories: `Note schemes` only → only Notes keys such as `notes` / `note_custom` / `note_studio`; `Texture tweaks` only → only `combo` / `hit` / `stage_light`; both → both groups. When `Texture tweaks` is unticked, the snapshot contains no Combo / Hit / stage-light data; when `Note schemes` is unticked, it contains no Notes data. `preset.json` records this category as `"texture_tweaks": true|false` (the field is written only when the category is explicitly chosen when saving); old files without the field use the old “automatic whole tweaks” compatibility rule. The snapshot is determined entirely by the ticked categories; there is no extra automatic bundling.

When creating a preset, whether `Texture tweaks` is ticked by default depends on whether the current `tweaks.json` contains `combo` / `hit` / `stage_light` opacity; this skin already has the stage-light 50% record after startup, so it is ticked by default. With nothing to store the value reads `— none` (Chinese `— 无`); unticking shows `— will be skipped` (Chinese `— 将跳过`), while skipped values in details read `— (skip)` (Chinese `—（跳过）`); with data it shows a summary such as `Texture tweaks: Stage light 50%` (Chinese `贴图调整: 舞台灯光 50%`), or with Combo / Hit something like `Combo, Hit (N), Stage light 50%` / `Combo, Hit (N), 舞台灯光 50%`.

**A middle preset does not store a fixed width:** when creating a preset, `snapshot_selection` captures the current target key count and saving / editing writes `score_percent_keys`; old presets without the field use 4K. When applying a preset that stores `middle`, the program first restores that preset's `.ini editor` category `skin.ini` snapshot (if present), then generates dynamically from the restored target-skin geometry and the osu! stable display resolution detected at that time — it never copies a fixed-width middle bitmap.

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

**Note schemes** is a top-level tab containing the `Preset Note schemes` and `Custom Note schemes` sub-tabs. Its right-hand preview comes from the main-window dock (no hard-coded 7K, no old title/footer). **The `Preset Note schemes` sub-tab keeps its same-named page title**. Its dev9 grey intro now reads: `Pick a palette and a shape, then click Apply palette and Apply shape separately. They stack into the final look without replacing each other. To edit, import or create your own, switch to “Custom Note schemes” above.` The intro wraps to the available width. `Preset Note schemes` is organised as “palette + shape = the final look” in two steps: ① palette → ② shape. ① A palette is one set of 9 colour slots + shared outline (a shared outline colour and an optional saved outline width; shared by Tap / H / L); ② choose one Tap and one LN shape to form a set. They apply separately and stack into the final look. Palette cards and shape lists come from the current libraries, so built-in, custom and imported entries can all appear here; editing lives in the `Custom Note schemes` sub-tab above.

**Two steps: ① palette → ② shape (apply separately; they stack into the final look)**

- **① Palette — 9 colours + shared outline.** The quick-palette bar is generated from the palette library: each card draws nine swatches and a name, covering built-in `Monochrome / Pastel / Vivid`, custom and imported palettes, with the selected card highlighted. Cards are laid out left to right; when they all fit, even the horizontal scrollbar is hidden, and it appears only on overflow (drag it or use the wheel to reach the end). The light-gray **`+`** after the cards opens `Custom Note schemes` in new-palette mode without changing existing records. **Clicking a card only selects candidate colours and never changes the shape**; later palette clicks keep the chosen Tap/LN shapes. A palette can store nine colours / opacity, a shared outline colour and `outline_pct` (**0–45%**, 0 = off; built-ins and older palettes omit it). The toolbar contains the green **Apply palette** button, `Import / Export ▾`, and a quick **`4K lanes: Left/Right ⇄` / `Inside/Outside ⇄`** toggle showing the real current mode; clicking switches immediately (details below). A normal candidate shows no “preview only / nothing written” caption; only real guidance such as the Tap 1/2/S same-colour overlap hint or the fixed-art special-scheme note appears. Click **Apply palette** to re-render the currently applied shapes (or the selected candidates if none were applied yet).
- **Palette right-click menu:** right-click any palette card (built-ins included), or Ctrl+click, to select it and open **`Edit palette…` / `Rename palette…` / `Delete palette…`**. The toolbar has no `Current palette… ▾` dropdown.
- **Edit palette…** jumps directly to `Custom Note schemes`: a custom/imported palette is loaded as the overwrite target, so saving updates that record in place. A built-in palette is only an editable starting point; saving creates a new custom palette and never changes the built-in. **Rename palette…** keeps the id, colours, outline and width, adding a suffix on duplicate names; built-ins refuse rename/delete with an explanation. **Delete palette…** confirms first and then removes the custom palette. Cards, lists and status refresh afterwards.
- **Import / Export ▾:** `Import palette JSON…`, `Export current palette JSON…`; export writes `outline_pct` when present and import accepts that optional field (capped at 45%).
- **Creating / adjusting a palette:** click the light-gray `+` at the end of the palette strip for a new palette, or right-click an existing card → `Edit palette…`. ① Palette in `Custom Note schemes` now has only Note body, Outline and Opacity frames — the duplicate `Existing palette` selector is gone. After editing a custom palette’s colours, outline or width, **Save palette** updates it in place (no name prompt, no copy); new-palette mode or starting from a built-in prompts for a name and saves a new custom palette. Initial cells are white at RGBA alpha 100%, with a pure-white outline and width 0. Outline width and H/S/L now have short sliders beside their numeric entries.
- **② Shape — pick one Tap and one LN to form a set.** The two lists (`Tap shapes`, `LN shapes`) contain built-in, custom and imported shapes on their respective sides. The gray note says Tap shapes cover Tap + H; LN shapes cover H + L; if both include H, the LN head wins. Both white list boxes end with a persistent **`New shape…`** action row that opens the custom designer in new-shape mode. Saving stores only the chosen side; legacy unified `both` records still display in both lists but are no longer created. Selected shapes are candidates; colours live in ① and the two layers stack. The toolbar contains only the green **Apply shape** button and `Import / Export ▾`; there is no `Current shape… ▾` dropdown. Click **Apply shape** to re-render the current applied palette (or the selected candidates if none were applied).
- **Shape right-click menu:** right-click an actual Tap or LN row (or Ctrl+click); it becomes selected and the action target. **User-saved or imported geometric shapes** (kind `tap` / `ln`) show **`Edit shape…` / `Rename shape…` / `Delete shape…`**. **Built-in shapes use alpha masks, so their menu omits `Edit shape…`**; rename/delete remain and still explain that built-ins cannot be changed. `New shape…` is an action row, not a shape, and opens no context menu.
- **Import / Export ▾:** `Import shape JSON…`, `Export current shape JSON…`; export applies only to the selected custom/imported shape and built-ins are refused. Import validates and adds a custom-shape record. JSON keeps kind, name, geometry/base/head recipes and outline_pct (capped at 45%), but not internal id/builtin.
- **Every preview uses the real Stable backend, including unsaved drafts:** Preset Note candidates, Custom Note nine-grid drafts, custom Note controls embedded in Tweaks, and pending INI edits are projected into a private temporary skin view. Candidate PNGs overwrite the corresponding temporary note files and pending INI values go into the temporary `skin.ini`; the same `OSU-Toolbox ManiaRenderer` renders the animated frame and the status reads **`Stable · OSU-Toolbox v0.3.3 · unsaved draft`**. The real skin and editor baseline stay unchanged; clearing the draft returns to the read-only applied root. Its built-in demo timeline places falling taps, LNs, key presses and HUD on a 1–18K skin for inspection. It is not an imported beatmap/replay and is not evidence for score, judgement or real gameplay accuracy.
- **Preview slicing optimisation (no functional or visual change):** previously the preview-only `preview_overrides` rendered and PNG-encoded three full 237×32800 LN bodies on every draft / slider change, while `SkinPreview` actually consumes at most about two thousand rows from the top or bottom. Now preview-only temporary images follow the current 7K (4K if no 7K section) `NoteBodyStyle` and render only an **8192-row top slice (`style=1`, default)** or **8192-row bottom slice (`style=2`)**; their filenames carry the internal markers `.__pvslice_top_32800.png` / `.__pvslice_bottom_32800.png`. `SkinPreview` uses the virtual full height 32800 and crops in the original direction; `style=0` (stretch) is not cropped and still uses the full image. The composed slice pixels are byte-for-byte identical to the full image; formally applied shapes / presets / custom-scheme images actually written to disk still output the complete 237×32800, unchanged. Local reference: designer preview went from about 0.7–0.8 s to about 0.21–0.26 s (reference only, not a guarantee).
- **The bottom special-schemes area (palette cannot be changed)** has a dropdown and `Preview special` / `Apply special` / `Import external special (choose folder)…`. A special scheme is fixed colour artwork: built-in `O2jam style`, an imported external PNG folder, or a special scheme already present in legacy state; these can still be previewed, applied and saved with presets and do not take part in palette, outline or shape replacement. Custom Note schemes only save palettes or shapes and cannot create new special schemes. `Apply special` really writes to the skin and uses the same full-state snapshot.
- **Special schemes clear the shape-list highlights:** when you select, preview or apply a special scheme in `Preset Note schemes` (for example choose `O2jam style` from the dropdown, click `Preview special`, or click `Apply special`), the blue selection highlights in both the upper `Tap silhouette` / `LN silhouette` lists are cleared, so they no longer suggest those shapes are part of the special artwork; refreshing after `Apply special` also keeps both lists unhighlighted. Your previous shape choices stay in memory: clicking any palette card or selecting a shape leaves the special scheme and returns to the ordinary candidate, and the highlights in both lists return to their current corresponding Tap / LN shapes (selecting a shape also restores both lists as it leaves special mode).
- **Import external special (choose folder)…** chooses **one folder only** (not multiple files). Directly below the button inside the special-schemes frame is the shorter grey format note: `Import: choose ONE flat folder (no subfolders). Put mania-note1.png, mania-note2.png, mania-noteS.png, plus mania-note1L.png, mania-note2L.png, mania-noteSL.png (or consecutive frames starting at mania-note1L-0.png, numbered separately for 1L/2L/SL). Optional: mania-note1H.png, mania-note2H.png, mania-noteSH.png; if absent, the matching Tap image is used.` No Assets-style directory layout is needed — put the PNGs directly in that flat folder. The backend still only checks whether these filenames exist and does not validate image dimensions. It is added only to the special library: the bitmaps are copied into the skin's `Custom/NoteStudio/fixed/<fx-id>/`, not linked to the original folder (which you may move or delete afterwards); applying copies them to `Custom/NoteStudio/rendered/<fx-id>/`; switching schemes never deletes the source library, and presets pack the source bitmaps.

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

- **Apply palette** (the green button in the ① palette toolbar): re-renders the **currently applied shapes** with the selected palette; if no shapes were applied yet, it uses the selected Tap/LN candidates. On success the UI syncs to the applied palette/shapes.
- **Apply shape** (the green button in the ② shape toolbar): re-renders the **currently applied palette** with the selected shapes; if no palette was applied yet, it uses the selected palette. On success the UI syncs to the applied palette/shapes.

Both use full-state snapshots and can be undone from **Operation log**; with a ring judgement line active it follows the new Tap shape automatically. To change only Tap or LN colours, edit the matching slots in `Custom Note schemes` (Tap `1/2/S`, H `1H/2H/SH`, L `1L/2L/SL`). To change an existing custom palette, right-click its card → `Edit palette…`, edit, and **Save palette** updates it in place; the `+` button starts a new palette. To change a saved custom geometric shape, right-click its Tap/LN row → `Edit shape…`; saving the matching side updates the same record in place. Saving only changes the library and selects the candidate — go back to **Apply palette** / **Apply shape** to write the skin. Generated images go under `Custom/NoteStudio/rendered/<scheme-id>/` and `skin.ini` points to them; old outputs are managed by backups/snapshots.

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
- **Shapes, palettes and rendering**: a general shape is a colourless alpha mask or geometry; a palette holds nine RGBA slots, one shared outline colour and optional `outline_pct` (**0–45%** of the shortest side). Rendering takes each target’s colour and alpha from its slot without tint-multiplying; legacy `Custom/notes/` is not generated. The next section covers fixed-art special schemes.

### Shape specifications and schemes (Note schemes in depth)

**Shapes and palettes are two layers of data:**

- A shape describes only an alpha mask or geometry (width/height/radius/outline width), with no colour. Built-in shape masks live in the program's `data/note_masks/*.png` and total about 85 KB. Saving a shape from the designer now stores only the chosen side (Tap shape or LN shape): a Tap shape records the nine-grid Tap T + H geometry, its own H recipe and outline width; an LN shape by default records the L body base and three L widths and stores no H (`has_head=false`). Only when “Store Note H in the LN shape” is ticked and `Save LN shape only` is chosen is the nine-grid H geometry (`heads`) stored with `has_head=true`, for every base. Neither side includes colour or opacity. Tap+LN unified shapes saved by older versions (internal kind `both`) remain compatible. A shape record also stores its own `outline_pct` outline width, used as the fallback when the palette has not saved a width.
- A newly saved Tap shape appears only in the Tap silhouette list of `Preset Note schemes`, and a newly saved LN shape only in the LN silhouette list (old both shapes remain compatible and appear in both columns, but are no longer created). The two columns can select different shapes, and either can be paired with any palette and stacked into the final look; legacy custom Tap-only / LN-only shapes remain compatible.
- **Shape management and right-click menus:** the ② shape toolbar has only **Apply shape** and `Import / Export ▾`. Right-click an actual list row to select it and open the menu: saved/imported geometric shapes get `Edit shape…`, `Rename shape…`, `Delete shape…`; built-ins are alpha masks and **omit Edit entirely**. Rename preserves id, geometry/base/H recipe and appends `(2)` on clashes; built-ins cannot be renamed or deleted and explain that only your own shapes can be changed. The persistent `New shape…` row is an action, not a shape.
- **Editing a custom shape (in place):** right-click a geometric custom shape → `Edit shape…` to jump to `Custom Note schemes` with its geometry loaded. Tap loads widths/heights/radii for 1/2/S and H; LN loads its base and three body widths, and when it owns H also loads that H geometry and ticks `Store Note H in the LN shape`. Its outline width is loaded too. After editing, choose the matching side in `Save shape ▾`: the same id/name is updated with no name prompt or duplicate, and status says it was updated in place; click **Apply shape** on the preset page to use it. `New shape…` (or starting from the palette `+`) clears the shape edit target. Legacy unified `both` records are not offered single-side editing but can still be renamed/deleted/exported.
- **Import shape JSON rules:** accepts a bare descriptor or `{"shape": descriptor}`; validates kind ∈ tap / ln / both, numeric Tap `taps` fields, LN `ln_base` as a built-in LN base with complete numeric `widths`, and valid numeric `heads` fields; invalid JSON shows an error without crashing. Import saves a new custom shape (new id; duplicate names get a suffix), selects the matching Tap / LN side for the kind, and sets the active shape column to that side; legacy both is still importable and compatible (shown in both columns), but designer saves never create new both shapes. This is shape JSON, not the special-scheme PNG-folder import at the bottom. The JSON `has_head` / `heads` fields still work as before: `has_head` decides whether H is present, and hand-edited or imported JSON is handled by these fields; when saving a shape through the UI, H is controlled only by the Save-area checkbox.
A palette file stores nine RGBA slots in a 3×3 grid — Tap `1/2/S`, H `1H/2H/SH`, L `1L/2L/SL` — plus a shared outline colour (default `#ffffff`, alpha follows the target body) and optional `outline_pct` (**0–45%** of the shortest side, 0 = off). Click **Save palette**: a custom/imported record opened through right-click `Edit palette…` updates in place (same id/name, no copy); saving from `+`, new-palette mode or a built-in starting point prompts for a name and creates a new palette, with suffixes on duplicates. Older palettes without `outline_pct` load it as 0 so a width can be added.
- **Effective outline-width priority:** if the palette saved `outline_pct`, the palette's width wins; if the palette has no such field (built-in Monochrome / Pastel / Vivid, older palettes, or imported JSON without a width), it falls back to the shape's own `outline_pct` (custom shapes / old behaviour). When the effective width is >0, built-in shapes (Tap / H alpha masks such as `Tap- bold`) are also outlined by eroding inward from the mask's outermost alpha edge and compositing with the body into one RGBA image; previously only custom recipe shapes could have an outline. **The LN body L still has no outline.**
- **Colour sources:** Tap uses the Tap slot and H uses the H slot; the solid Ls of `LN- square / LN- nail / LN- percy / LN- circle` use the L slot; `LN- gradient`'s L takes its colour from the L slot and keeps a vertical alpha gradient (transparent tip → 50% peak); the thin-line Ls of `LN- line / LN- dash / LN- classic` keep using the H slot, matching the LN head's colour and transparency to preserve their original look.
- The built-in palette slots keep their original alpha: Pastel Tap / H / L slots are 80% / 100% / 50%; Vivid and Monochrome are 100% / 100% / 50%. You can save, rename, import/export and delete custom palettes and shapes; an applied look does not change when its source palette / shape is later edited or deleted.

**Special schemes:**

- A **special scheme** is fixed colour artwork from one of three sources: built-in `O2jam style`, an imported external special PNG folder, or a special scheme already present in legacy state. It can still be previewed, applied and saved with presets and does not take part in palette, outline or shape replacement. External whole-package artwork can only be imported as a special scheme, not split into the palette / shape libraries; Custom Note schemes only save palettes or shapes and cannot create new special schemes.
- Applying a palette or shape generates PNGs under `Custom/NoteStudio/rendered/<scheme-id>/` and points `skin.ini`'s `NoteImage*` fields there; on a later apply, old generated images are collected by the existing backup/snapshot mechanism. Source bitmaps for imported or legacy special schemes live in the skin's `Custom/NoteStudio/fixed/<fx-id>/`; applying only copies them read-only to `rendered/<fx-id>/`, switching schemes never deletes the source library, and presets pack the source bitmaps along with the preset.

**Unified LN body L geometry (same for all palettes):**

The table lists the **normalised reference geometry and width fraction**, not the pixel canvas of the PNG written to disk. Note Studio generates into one **237×32800** canvas and centres the content horizontally: `square` at 95.24% is about 226 px wide, while `nail / percy / circle` at 81.25% are about 193 px wide (rounded to whole pixels). Do not treat the reference widths below as output-file widths.

| Shape | Reference base width; visible width / fraction | Normalisation |
|---|---|---|
| `LN- square` | base 42; visible 40 (≈95.24%, 1 transparent px on each side) | L is solid colour from the palette's L slot (50% / 128 in built-in palettes); the old 32 width was normalised; output canvas is 237×32800 |
| `LN- gradient` | base 42; visible 40 (≈95.24%) | L keeps its vertical alpha gradient (transparent tip → 50% / 128 peak, colour from the palette's L slot); output canvas is 237×32800 |
| `LN- nail`, `LN- percy`, `LN- circle` | base 128; visible 104 (≈81.25%) | L alpha comes from the palette's L slot (50% / 128 in built-in palettes); nail went from 100 visible to 104; percy / circle went from a 138 reference canvas to 128; output canvas is 237×32800 |
| `LN- line` / `LN- dash` / `LN- classic` | about 18 / about 17 visible; classic is 42×1 | Excluded from the 104 normalisation; L keeps using the palette's H slot (same colour and transparency as the LN head H) |
| `LN- o2jam` (special) | Fixed 256×1 animation, 12 frames per target | Kept as shipped; 36 frames over 3 targets |

The original 138 width of `LN- percy` and 128 width of `LN- nail` were only historical canvas differences; both are normalised to 128 / 104. `LN- gradient`'s H keeps its own alpha gradient, and its L also restores a vertical alpha gradient (transparent tip → 50% peak, colour from the L slot); all other new outlines and bodies are solid colour with no gradients, preserving only antialiased edge alpha; L has no outline at all.

The read-only `Assets/Notes/<palette>/<scheme>/` files still ship for old presets/skins and have been updated accordingly. `LN- gradient`'s L keeps its restored vertical alpha gradient (transparent tip → peak normalised to 50% / 128, colour from the L slot); the L normalisation for `LN- square / nail / percy / circle` stays as in the table above. `LN- line / LN- dash / LN- classic` Ls have their original colours and alpha restored, matching the H slot (under Monochrome: `#99ccff`, 100%), not dark blue at 50%.

### Stable preview backend (OSU-Toolbox v0.3.3, MIT)

- **Source and licence:** [XYboxl/OSU-Toolbox](https://github.com/XYboxl/OSU-Toolbox), tag `v0.3.3`, commit `616a86536c24c836506eda04c906af671276513e`, Copyright (c) 2026 Difficile, MIT License. Shipped with [vendor/LICENSE-OSU-Toolbox.txt](vendor/LICENSE-OSU-Toolbox.txt), [vendor/NOTICE-OSU-Toolbox.txt](vendor/NOTICE-OSU-Toolbox.txt) and per-file SHA-256 manifest [vendor/OSU-Toolbox-v0.3.3.files.json](vendor/OSU-Toolbox-v0.3.3.files.json).
- **What is reused:** 18 unmodified upstream Python source files under `vendor/osu_toolbox/`: renderer, skin ini/asset resolvers, legacy constants/math, mania timeline and the pure frame-state compositor in `video/ffmpeg.py`. Its GUI, WebView, chart conversion, speed change, replay editor and external FFmpeg executable are not included; preview writes no files and encodes no video.
- **Adapters:** `render/stable_toolbox_preview.py` loads the upstream renderer for the current root/key count/aspect, materializes a private temporary projection for unsaved PNG/INI drafts (then destroys it), supplies the built-in demo-motion state and returns RGB; `data/stable_preview.py` schedules applied-skin animation about every 10 ms with high-resolution timing (measured about 59.5 FPS). **Unsaved draft updates are manual:** candidate/color/geometry/Tweaks Note/INI edits only mark the preview stale and enable the `Update preview` button below the dock; they do not automatically rebuild. Clicking it synchronously rebuilds the upstream renderer once (about 0.86 s here, so the main thread waits), then plays the latest real draft. Leaving drafts/clearing them still refreshes the applied skin automatically. Tests cover applied, image-draft and ini-draft output, exact delegation and unchanged real-skin hashes. Backend failures are shown, never silently replaced by Pillow.
- **Dependency:** pygame 2.6.1 (LGPLv2.1) is bundled with docs/tests/headers/stubs pruned; its notices and bundled SDL-family licence texts are under `vendor/pygame-licenses/` and `vendor/pygame-2.6.1.dist-info/METADATA`. numpy and Pillow are still required.
- **Scope:** every persistent preview (applied skin, Note candidates/nine-grid drafts, Note drafts embedded in Tweaks and pending INI edits) now uses the Stable legacy backend. Official lazer and imported `.osu/.osr` playback are not implemented; the demo motion checks skin visuals, not gameplay score.

### .ini editor

The whole workspace at right is the **parameter table (top) + parameter help (bottom)**, with a horizontal sash between them. There is no duplicate page-local preview at left; all tabs use the persistent main-window dock.

**Page toolbar and shared preview controls:**

| Control / button | What it does |
|---|---|
> dev11 rendering status: the old non-functional `stable/lazer` dropdown remains removed. Applied-skin pages now use the real **OSU-Toolbox Stable legacy** renderer and show that backend truthfully. A separate Lazer option will be added only after a real Lazer backend exists; none is clickable now. INI pending values are also rendered by Stable from the private projected root and visibly marked as an unsaved draft.
| **Keys (in the right dock header)** | 1–18K; this is the shared preview key count. Changing it also moves this page’s parameter table to that `[Mania]` section and clears pending edits from the previous K |
| **Aspect (in the right dock header)** | Preview screen ratio: `16:9` `16:10` `4:3` `5:4` `5:3` `25:16`, or type `1600x1024` / `1.5625`; Note drafts, INI drafts and other tabs’ applied-skin preview all update from this one value |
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
- The dark-blue selection highlight on the nine-cell buttons moves to the newly clicked cell every time; switching back from an L cell to an H / Tap cell re-homes the “Lock aspect (visible W:H)” control inside the ② Shape frame, avoiding the parent-container error. The nine-grid draft is shown live in the main persistent preview on the right.

**LN L length setting (LN- percy only)**

- **Placement:** at the top, a peer `LabelFrame` on the right of the **Source grid — nine cells (pick a cell to edit)** frame and on the same row: Source (nine-grid + `LN base`) on the left, LN L length setting on the right. It is always shown, independent of whether `LN base` currently selects `LN- percy`; it exists only on the `Custom Note schemes` page, not on the `Preset Note schemes` page and not in the ② Shape frame.
- **UI:** on the left is a separate small preview `Canvas` (logical 164×112, dark background); on the right are the `Inset:` slider (0–200 px, step 1, default 95 px), a value label (e.g. `95 px`), the green **Apply** button below it and the grey explanation: `0 px = zero inset; default 95 px. Baseline: 74 px widest track + Tap- bold Note H (about 37 px); other widths or H shapes may differ slightly.` Basis: among the 9 bundled presets the widest 4K track is 74 px (`test`, `Default - Circle`, `For LN WALL player - Circle`), the narrowest 33 px; Tap- bold's Note H source is 237×119, about 37 px high when displayed on a 74 px track — so zero inset is not exact for every track width / Note H.
- **Small preview and keyboard:** separate from the main persistent preview; it draws the three `1L / 2L / SL` Percy caps with the current draft palette (top 260 mask rows), with the cyan dashed `zero-inset line` at y=24. **Click the Inset slider once to focus it, then ←/→ or ↓/↑ nudges 1 px at a time, repeats while held, and clamps to 0–200 px**; mouse click/drag also works. Moving it refreshes only this small preview and the `N px` label; nothing is written until **Apply**, which also refreshes the big preview and other UI.
- **Meaning of the inset:** the generated Percy L keeps N fully transparent rows at the top, then moves the original Percy tapered tail cap (content starts at row 95) to row N; missing bottom rows are filled with the solid body, and the excess tail is cropped when the value grows. Output stays **237×32800**, and only the three L images `mania-note1L / 2L / SL` change; Tap and H are untouched. The measured default transparent top area is **95 rows** (matching the default 95 px); 0 px starts the cap at row 0 (zero inset).
- **Scope:** only LN shapes whose base mask is `ln_percy.png` — built-in `LN- percy`, or a custom LN shape using `LN- percy` as its LN base. Other shapes (`LN- square / nail / gradient / line / dash / circle / classic` etc.) are unaffected (Square keeps top transparent 0, Nail 26, etc.). The old `For Percy Players` preset is a legacy asset snapshot; it does not use this Note Studio rendering and is not changed by this slider.
- **Apply and persistence:** the value is stored in `tweaks.json → note_studio.percy_throw_px`, an integer 0–200; the default 95 is not written (keeping state clean), other note_studio save operations (Save palette / shape, Apply shape, etc.) preserve it, and it is saved / restored with the Notes snapshot in presets; startup, applying a preset and restoring a backup synchronize the slider from the saved disk value. Clicking **Apply** saves the current slider value to state: if the currently applied LN scheme uses the Percy base, it is re-rendered with the same shape geometry; otherwise the LN shape is switched / generated as built-in `LN- percy` (using the palette from the currently applied palette snapshot, or the current draft palette if no palette has been applied yet), the Tap half stays unchanged, and a new / existing Percy scheme is generated and linked. The operation is committed through `_finish_studio_apply`, undoable and logged; the success status bar reads `Apply Percy tail inset: N px` (Chinese: `应用 Percy 投出像素：N px`). After applying, the three L images have N transparent rows at the top (for example 0).

**① Palette**

Below Source and above ② Shape. ① Palette now contains only three frames: the left column stacks **Note body** above **Outline**, and the middle **Opacity** frame spans their height. **The `Existing palette` frame and dropdown are gone**; open an existing palette through right-click `Edit palette…` on its preset-page card. In `Note body`, the row reads: `Hex:` entry, `Pick…` button, then H/S/L each as numeric entry + `%` + a short slider. In `Outline`, the `Width %:` numeric entry is followed by a **0–45% short slider** and `0 = off`; its colour row likewise has `Hex:`, `Pick…`, and three HSL entries with short sliders. There are still no R/G/B entries, OKLCH or colour-mode radios. Opacity remains one slider + percentage, affecting both body and outline.
**Slider specifications and keyboard:** the outline-width slider is an ordinary horizontal `Scale`, **0–45%** in 1% steps, sharing the variable with the numeric entry; storage/rendering clamp to 0–45%. Each of the three tiny H/S/L sliders follows its numeric entry: S and L are horizontal `Scale`s over **0–100%**; H is a compact custom **spectrum slider** whose track is the full hue rainbow with a white outlined indicator, so clicking or dragging directly chooses hue. Every new slider can be clicked to focus and nudged by 1 with ←/→ or ↓/↑, clamping at 0/45/100. Numeric entries still accept decimals and drive the sliders.
**Live updates:** editing Hex updates RGB, the H/S/L entries, all three sliders and the H-spectrum indicator; editing an entry or dragging/nudging a slider recomputes RGB/Hex live and refreshes the Note cell draft and main persistent preview; the colour picker syncs everything. Outline width/colour update the preview immediately. Invalid input is ignored as before. Slider movement only edits the draft: **Save palette** writes the library, then **Apply palette** on the preset page writes the skin.
**Loading a palette through right-click:** on the preset page right-click a custom/imported palette → `Edit palette…`; this page opens with its nine RGBA slots, shared outline colour and width loaded, and saving updates that record in place without a name prompt or duplicate. Older palettes without `outline_pct` load it as 0 so the width can be filled in.
**Starting from a built-in palette:** right-click a built-in palette → `Edit palette…` loads its colours as a starting point but sets no overwrite target. Built-ins are never modified; **Save palette** prompts for a name and creates a new custom palette (duplicates get a suffix).
**Palette plus:** the light-gray `+` at the end of the preset-page palette strip opens this designer with the edit target cleared, in new-palette mode. Saving prompts for a name and creates a new record; click `+` again to start another.
**After saving:** an in-place update only changes the palette library and selects it as the candidate, never the skin. Saving a new palette returns the edit target to new-palette mode. Go back to `Preset Note schemes` and click **Apply palette** to apply it.
The outline width is saved with the palette as `outline_pct` (**0–45%**, % of the shortest side, 0 = off). The palette’s saved value wins; only a palette without the field (built-ins, older palettes, imported JSON without width) falls back to the shape’s own `outline_pct`. For a positive width, Tap/H are outlined by eroding inward from the alpha contour (built-in masks too); the shared outline colour is stored with the palette, **L is never outlined**, and the Opacity slider affects the colour body and outline together.
The nine-grid draft is shown live in the main persistent preview (Tap + LN + outline); draft and final PNG erode inward from the alpha contour. Custom recipes use `render_recipe`, while built-in alpha masks use the same erosion/compositing rules. There is no separate Apply button on this page: saving adds to the library or updates a record in place, then go to the preset page for **Apply palette** or **Apply shape**.

**② Shape — geometry and LN base**

- Below the ① Palette frame. The section heading is still `② Shape — geometry and LN base`, but the LN base dropdown now lives to the right of the L row in the source grid; this frame now contains only the three sliders `Width`, `Height` and `Corner radius`, plus `Lock aspect (visible W:H)` below them. Tap / H cells expose width, height, corner radius and lock; LN body cells expose only width, with height, corner radius and lock hidden.
- The `LN base` dropdown to the right of the L row in the source grid chooses the **L body silhouette master** of a custom LN shape (the matching built-in mask, resampled by `render_ln_body` to the L widths) and its default width; saving an LN shape uses this choice. **Actually changing the LN base resets all three draft body widths (`1L / 2L / SL`) to that base's native width** — for example `LN- line` 14.06%, `LN- dash` 13.28%, `LN- square` 95.24%. Thin line / dash drafts therefore stay as thin as the native preset preview instead of inheriting the previous base's width (such as ~94% from the applied circle body) and being stretched fat; saving the shape uses those reset widths too. Manual width edits still work afterward: refreshing the preview or editing colours with the same base does not reset them; only a real base change loads the new base defaults. H ownership is set explicitly by the Save-area checkbox and is unrelated to the LN base. It is not an outline option: L not taking an outline does not make this setting useless.
- **Save Tap shape only** → always saves the nine-grid Tap T + H geometry and outline width, and **does not save LN bodies**; the checkbox does not affect Tap, and a Tap shape always carries its own H recipe (`heads`).
- **Save LN shape only** → by default saves only the L body base / widths, no Tap T and no H (`has_head=false`); H then comes from the currently applied Tap shape. Only after ticking `Store Note H in the LN shape` in the Save area and then clicking `Save shape ▾` → `Save LN shape only` is the nine-grid H recipe stored in that LN shape too (`has_head=true`, `heads` = the nine-grid H geometry); from then on, applying that LN shape uses its H instead of Tap H. **It is independent of the LN base:** every base (`LN- square / LN- nail / LN- circle / LN- classic` etc.) stores no H by default, and `LN- circle` / `LN- classic` no longer include H automatically.
- **H priority at apply time:** every built-in Tap shape has a `head_mask`; among built-in LN shapes, `LN- circle / LN- gradient / LN- classic` still own H while the other built-in LN shapes have no `head_mask` and use Tap H. Custom LN shapes have no H by default and only count as own-H when saved with `has_head=true`. When applied, an LN shape's own H (built-in, or custom saved with the box ticked) takes priority over Tap H; otherwise the currently applied Tap shape's H is used (never tied to an old LN's H). H colour and opacity come from the palette's H slot.

**Save**

The Save frame sits below ② Shape. It still has two same-size green buttons **Save palette** and **Save shape ▾** (`Save Tap shape only` / `Save LN shape only`) plus the `Store Note H in the LN shape` checkbox. Creating a new shape still asks for a name; when editing a same-kind custom record opened through right-click `Edit shape…`, the matching save action updates that id/name in place with no name prompt or duplicate, and status reports `Updated shape… Apply shape`. The LN H checkbox defaults off (do not store H); loading an LN that owns H ticks it automatically so saving preserves that H, and unticking removes it on save. **Save palette** writes nine colours/opacity, shared outline colour and `outline_pct` (0–45%) to the palette library only. New entries start at the palette `+` or `New shape…` at the end of each shape list; right-click existing items to edit, rename or delete.
- **Where a saved shape goes:** `Save Tap shape only` creates an entry only in the Tap silhouette list (`all_tap_shapes`); `Save LN shape only` creates an entry only in the LN silhouette list (`all_ln_shapes`). No new kind=both shape is generated. Both-kind shapes saved by older versions remain compatible and still appear in both columns (compatibility only, no longer created).
- **Fixed short hint** (one line below the Save buttons; it does not change with the selection): `Default: Note H is saved to the Tap shape. Tick the box to include H when saving an LN shape.` After saving, the status bar shows: Tap — “Saved Tap shape: … (Tap T + H geometry; LN bodies not saved)”; LN with the box ticked — “Saved LN shape: … (base …; Note H saved into LN as requested)”; LN without it — “Saved LN shape: … (base …; Note H not saved — the applied Tap shape's H is used)”.
- **After saving and special schemes:** saved palettes and shapes each enter their own library and can be reused with any pairing; go back to `Preset Note schemes`, select a palette and click `Apply palette`, select shapes and click `Apply shape` — the two stack into the final look. Special schemes remain only for fixed artwork: built-in `O2jam style`, external special PNG folder imports and special schemes already present in legacy state; in-app design uses the two kinds — palette and shape — and cannot create a new special scheme.
- **Cleanup on save:** any old temporary Custom Note override (`Custom/NoteCustom` and `note_custom` applied markers) is cleared, while the nine-cell draft values stay; then return to the `Preset Note schemes` sub-tab to apply it.
- **Names:** custom shape, palette and special-scheme names stay English (for example the `Mono` suffix); no Chinese translations are supplied, and saving a new palette or a shape asks for an English name (updating a palette in place shows no name prompt).
- **Legacy flow:** directly applying/restoring the old Custom Note nine cells exists only in the old implementation (with no UI entry), for old-preset/old-state compatibility; legacy Custom Note snapshots packed in old presets can still be restored by that compatibility path.

### Tweaks

**Tweaks** is a top-level tab with **no sub-tabs**: one vertically scrollable page stacking six sections: Score Percent → Selection Mod → Judgement line style → Stage light → Combo → Hit. Its vertical scrollbar uses the same automatic mechanism — shown when content exceeds the viewport and hidden when everything fits — and the mouse wheel works. Every percent slider here shares the keyboard rule: click the thumb, then arrow keys nudge by 1 and clamp at the bounds.

The top note (shortened in dev9) reads: “Six sections on one page: Score Percent, Selection Mod, Judgement line style, Stage light, Combo and Hit. Scroll as needed; each block has its own Apply button and writes only when you click it.” Score Percent and Selection Mod option descriptions now use localized display names in Chinese instead of leaking internal English labels such as `Default (top-right)` or `Full version`; the persistent footer keeps only one Output (skin root) line.

- All six sections now use the same `tk.LabelFrame` grey titled frame: **Score Percent**, **Selection Mod**, **Judgement line style**, **Stage light**, **Combo numbers (one group)** and **Mania hit textures (per image)**. Score Percent and Selection Mod no longer use a recessed panel / custom large heading — the title is shown by the outer LabelFrame, with the original inner controls and callbacks unchanged. Each section's Apply button still acts only on that module.
- In all six sections the apply buttons sit at the bottom right inside the frame: Score Percent, Selection Mod, Judgement line style and Stage light each have only a green **Apply**; the Score Percent and Selection Mod buttons now share the same font size / colours / padding as the others and have moved from the left radio area to the bottom right (no longer directly below the radio options). The bottom right inside the Combo and Hit frames still holds the pair of green **Apply** + red **Restore defaults**.
- Judgement line style has only the line / outline choices, so it has no **Restore defaults** button and keeps only a green **Apply** at the bottom right inside its frame. Stage light likewise has only a single green **Apply** and no **Restore defaults**. Only Combo and Hit have **Restore defaults**: Combo returns to white / 100% / 100%, Hit returns all images to factory, and each handles only its own section. The default presets do not clear Combo/Hit adjustments (see Tier 1).
- Every **Apply** / **Restore defaults** is a separate operation with its own snapshot; use **Restore last backup** to undo the most recent one.
- **Draft rules**: unapplied edits stay in memory and are discarded when you close the program (only states you have clicked **Apply** are kept). When you apply a preset, apply a new palette / shape in the `Preset Note schemes` sub-tab, or restore a backup, the Combo / Hit / judgement-line / stage-light controls refresh from what is actually on disk, and unapplied drafts are cleared too. The `Custom Note schemes` nine cells are separate design drafts kept when you save assets; directly applying/restoring the old Custom Note has no UI entry and exists only for old-preset/old-state compatibility.

#### Score Percent

Two styles; click the green **Apply** at the bottom right of this section to write them:

- **Default (top right)**: the percent sign sits at the top right, below the score. It always copies the original 48×50 icon (together with `@2x`), unchanged.
- **Middle (wide transparent bar)**: only applying this style **dynamically generates** a fully transparent `score-percent.png` (W×50) and `score-percent@2x.png` (2W×100). The width W is calculated at apply time from osu! stable's current aspect ratio, the playfield centreline for the target key count, and the current accuracy-digit fonts, so the accuracy digits sit at the **centre of the mania playfield**. It is not a fixed-width image and it does not target the centre of the screen; the preview Aspect in the `.ini editor` does not change it directly.

**Actual current state:** this style is applied in the real root. The current stable config is windowed 1280×1024 (5:4), and the 4K Fixed Playfield centre in the current `skin.ini` is x=326. Measured `score-percent.png` is **663×50** and `score-percent@2x.png` is **1326×100**, both fully transparent RGBA. The old static assets `Assets/score-percent/middle/score-percent.png` (1320×50) and its `@2x` (2640×100) remain only as source / fallback artwork and are no longer copied directly for middle. Applying creates a backup first; use **Restore last backup** to undo.

**1. Read osu! stable's current display mode and resolution**

- The program automatically searches upward from the output skin directory, the program directory and the current directory for an osu! install directory containing `osu!.*.cfg` (also checking `%LOCALAPPDATA%\osu!` and `%APPDATA%\osu!`). It picks the newest `osu!.<user>.cfg`, excluding the installer `osu!.cfg` and `.cfg.<digits>` backups. Only display fields are read; the whole config and sensitive fields are never recorded.
- `Fullscreen` is true (fullscreen) → use `WidthFullscreen` / `HeightFullscreen`, falling back to `Width` / `Height` only if missing; false (windowed) → use `Width` / `Height`, falling back to the fullscreen sizes only if missing. Thus it uses the resolution of the actually running mode — not a fixed 16:9, and not always the windowed or always the fullscreen size.
- Current config on this machine: `Fullscreen=0`, `Width=1280`, `Height=1024`, `WidthFullscreen=1600`, `HeightFullscreen=1200` → the UI detects windowed **1280×1024 (5:4)**; switching stable to fullscreen and applying again gives **1600×1200 (4:3)**. When no config is found it falls back to 16:9 and says so explicitly in the grey detection text — it does not pretend detection succeeded.

**2. Compute the playfield centreline from the current `skin.ini`**

- Read the target key count's `[Mania] Keys:N` section in the root `skin.ini`, and derive the real left/right extent from `ColumnStart`, `ColumnWidth` and `ColumnSpacing`; `SplitStages:1` + `StageSeparation` is also supported. If the right edge exceeds the logical screen width for the current aspect, the panel is compressed from `ColumnStart` to fit the right edge by stable's rule before computing the centreline. Both Fixed Playfield and Fixed Lane layouts use their real geometry; the centreline is no longer treated as the screen centre or a fixed 326.
- Examples: bundled `test` / `Default - Circle` 4K (`ColumnStart=178`, 4×74) → extent 178–474, centre 326; `For NEW players` / Fixed Lane 4K (`ColumnStart=85`, 4×57) → extent 85–313, centre 199; the same layout at 7K → 85 + 7×57, extent 85–484, centre 284.5.
- **Target key count:** one `score-percent.png` is shared by all key counts, while Fixed Lane centres may differ between K values (Fixed Playfield is usually the same). The Score Percent section adds a read-only dropdown **`Target keys (middle):`** (Chinese `中间的目标键数：`; values 1–18, default 4) to choose the key count to align to; Fixed Lane players should pick the K they mainly play. It is an explicit choice, not hidden state.

**3. Detection text in the UI and when it regenerates**

- Selecting Middle (wide transparent bar) shows the read-only target-key dropdown and live grey detection text below the radio options. On this machine now (windowed 1280×1024, 5:4, 4K Fixed Playfield) it reads:
  - `Detected osu! stable: windowed 1280×1024 (5:4).`
  - `Playfield: 4K centre x=326.00 (extent 178.0–474.0 from skin.ini).`
  - `middle texture to generate: 663×50 1x, 1326×100 @2x.`
  The Chinese UI reads `检测到 osu! stable：窗口 1280×1024（5:4）。`、`打歌面板：4K 中轴 x=326.00（按 skin.ini 的范围 178.0–474.0）。`、`将生成透明长条：663×50（1x），1326×100（@2x）。`. The mode displays `windowed` / `fullscreen` (Chinese `窗口` / `全屏`). If no config is found: `osu! stable config not found; falling back to 16:9. Check that the program can see osu!.exe and osu!.<user>.cfg.`; if the target K section is missing: `No {keys}K section in skin.ini; falling back to the built-in centre x=326.` (Chinese has matching prompts).
- Switching to the Tweaks tab, changing middle / the target key count, or applying all refresh the detection text; **the actual generation re-reads the inputs when the green Apply for Score Percent is clicked**. So after switching stable between windowed / fullscreen or editing `skin.ini` (Fixed Lane / Fixed Playfield layout), come back to this page to see the new sizes, then click the green **Apply** to write the new texture. The preview on the right remains a static illustrative screenshot; the grey detection text gives the accurate size.

**4. Width formula and known limits**

- stable's accuracy HUD uses logical height x=768, scale `0.576` (0.6×0.96) and a 10-unit right margin from the screen edge to right-align “accuracy digits + score-percent glyph”; a wider transparent bar pushes the digits further left. Production uses the four-digit accuracy reference string `96.38` (four digits plus the decimal point). The total digit logical width is read from the actual `ScorePrefix` digit images in the root (prefer `@2x/2`, then 1x), accounting for `[Fonts] ScoreOverlap` (default 0). The current 7912 fonts are `9=36.5, 6=36, 3=34, 8=35.5, dot=20`, total logical width **162.0**; changing fonts or ScoreOverlap changes it too. The HUD constants were historically checked against the bundled legacy 16:9 screenshot with the old six-digit `100.00` reference: that old six-digit reference yields **1355 px at 16:9** (the legacy static 1320 px bar sits about 18 px to the right in that screenshot). That is a **16:9 + six-digit** historical check, not a current output size. Production uses the four-digit `96.38` baseline; the current 5:4, 4K Fixed Playfield geometry yields **663 px**. Compared with keeping the six-digit baseline on that same 5:4 geometry, the four-digit bar is about 11.75 logical pixels wider — 663 px after rounding. Do not mix baselines or aspect ratios. The four-digit bar centres common accuracies such as `96.38%`.
- Transparent-bar logical width `W = ((768 × aspect) − 10 − playfield centre × 1.6 − 0.576 × total digit width ÷ 2) ÷ 0.576`, rounded to an integer pixel with a minimum of 1 px. It writes root `score-percent.png` (W×50) and `score-percent@2x.png` (2W×100), both fully transparent RGBA. The target is the centre of the mania playfield, not the centre of the screen.
- Checked examples (all with the four-digit `96.38` baseline): current windowed 5:4 + 4K Fixed Playfield → **663×50 / @2x 1326×100**; the same config in fullscreen 4:3 → **774×50 / @2x 1548×100**; under the same 5:4, Fixed Lane 4K centre 199 → about **1016** wide and 7K centre 284.5 → **778** (different centres produce different widths); 16:9 + 4K Fixed Playfield → **1366 px**. At apply time the UI detection text is the authority.
- **Limits:** one shared texture cannot align to different Fixed Lane key-count centres at once, hence the target-key choice; centring uses the production four-digit `96.38` baseline (four digits plus the decimal point), centring common four-digit accuracies such as `96.38%`, while other digit counts or display precisions (e.g. `99.99` or `100.00`) have slightly different widths and may be a little off — no claim of permanent pixel-perfect centring for every accuracy string. After switching stable's display mode or resolution, or changing the layout, you must click the green **Apply** for Score Percent again to generate the new size. The preview Aspect at the top of `.ini editor` affects only the preview and is not written directly into the percent texture.
- **Detection and application flow:** dynamic middle width varies with the config, so it can no longer be recognised by an MD5 match with the static image; a fully transparent `score-percent.png` in the root is now recognised as middle, so it stays selected after switching tabs or restarting. Formal applies still use the unified snapshot; preset / backup / undo flows are unchanged.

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
- **Coordinate parsing and real-runtime fix:** `HitPosition` / `ColumnWidth` parsing takes only the numeric text before `//`. In the real ini, `HitPosition: 475 // …` failed whole-line `float()` and silently fell back to 402, so rings were baked as `h402` while osu hit at 475 and everything looked too high. It now regenerates for 475: a 74-wide canvas is 237×258 (the stale file was 237×491 with roughly 245 px of extra transparent bottom), leaving a normal bottom margin around 10–15 px. All `KeyImageN/ND` references point to the current-size assets.
- **Do not edit/delete the generated files by hand**: rings/frames and their cache live in `Custom/JudgementLine/` and are generated/cleaned by the program as needed; the read-only `Assets/JudgementLine/ring-circle-*` files are used for factory validation / failure fallback, not as day-to-day runtime files.


#### Stage light

Placed directly below **Judgement line style** and above **Combo numbers**. Colour is still driven by `skin.ini` `ColourLight#` RGB; **opacity is not controlled by the fourth ini number**: the official osu wiki defines `ColourLight#` as RGB, and a real stable capture proves that `R,G,B,0` still leaves a full-alpha base beam visible. The tool now manages per-column colour and actual texture opacity separately and no longer reports a fake off state from an ignored ini alpha.

- **UI:** read-only applied-Tap colour swatches, one shared `Opacity:` slider (0–100%, keyboard-nudgeable), current-mode hint and the single green **Apply**; no custom colour box or per-column dropdown. In ring mode it shows 0% and is disabled because the beam is now really hidden.
- **Colours and lane mapping:** RGB comes from the currently applied Tap palette slots `1/2/S`, never from an unapplied candidate or LN H. Lane mapping reads the current `skin.ini` 4K mode: Inside/Outside `[1,2,2,1]` by default, switchable to Left/Right `[1,1,2,2]`; 3K/7K and other counts follow `data/column_colors.py`.
- **What Apply writes:** for every one of the 18 `[Mania]` sections, each lane gets `ColourLight#: R,G,B,255` where RGB is its Tap colour; the fourth field stays 255 and is no longer treated as opacity. The read-only baseline `mania-stage-light-full.png` (161×193, white, alpha gradient up to 255) is scaled to the requested opacity and saved as the managed root texture **`mania-stage-light-baked.png`**; every `StageLight` field points to `mania-stage-light-baked`. Both shipped baseline PNGs remain byte-for-byte untouched; only the managed PNG and ini change. Desired opacity remains in `tweaks.json → stage_light.opacity` (0–1).
- **Real alpha formula:** in line mode `level = round(opacity × 255)` (50%→128, 60%→153, 100%→255), and baked pixels use `A_out = round(A_base × level / 255)`. In ring mode `level=0`: every alpha pixel of the texture is zero, genuinely fully transparent. The displayed percentage, remembered value and measured maximum alpha now share this one level instead of writing an ineffective ini field.
- **Default and memory:** with nothing saved, the default is 50%: line startup bakes roughly half alpha and remembers 0.5; ring startup remembers desired 0.5 while the actual texture stays fully transparent. A saved value (e.g. 60%) survives startup and hidden ring mode; returning to line restores level 153. Changing Tap colours and applying while ring updates RGB and confirms a transparent beam without overwriting the remembered 60%.
- **Switching/restoring:** the judge-panel Apply, `.ini editor` layout/judge edits and preset/backup sync all rebake for the active mode. Entering ring makes the beam fully transparent; returning to line restores the remembered percentage. A missing baseline or failed bake is reported (or falls back to line), never disguised as “off”.
- **Preview and verification:** both applied-skin and unsaved-draft previews now use OSU-Toolbox v0.3.3 Stable legacy rendering (see below); old Pillow no longer drives the persistent dock. Upstream README also notes its legacy video renderer does not fully reproduce every Stable presentation detail: score, judgement boundaries and some HUD animation can differ; background video/storyboards are unsupported and mods are incomplete. This software reuses only the offline rendering core and makes no claim of official gameplay verification. StageLight alpha is still checked against real files and the player-supplied live capture: transparent for ring, remembered percentage for line; final live appearance needs a manual skin reload by the player.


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

## Hitsound editor (all tiers)

Click **`Hitsounds…`** at the bottom right to open a separate window; it adds no top-level tab and stops audition when closed. The list covers the 12 standard mania hitsounds (`normal / soft / drum` × `hitnormal / hitwhistle / hitfinish / hitclap`) plus same-pattern extra audio files actually present at the skin root. Each row shows the current file, format, size and state (original/present, replaced, missing); double-click to audition.

- **Replace audio…** accepts only local `.wav / .ogg / .mp3`, checks non-empty/reasonable size/basic magic and matching extension, and **does not transcode** — importing OGG writes `.ogg`, never OGG bytes into a `.wav`. If a basename currently has several formats, all are archived and removed from the root before writing the new format, avoiding ambiguous same-name priorities. Replacement runs through the unified snapshot transaction and becomes one history step.
- **Originals and restore:** before the first replacement of a key, the factory root file is copied under its original name to `Custom/orig/hitsounds/`; later replacements or format changes never overwrite that first original. `Restore this hitsound` removes the tool's current format and restores every originally present format and its bytes; for a key originally missing, restoring simply removes the added audio. `Restore all hitsounds` restores all managed keys in one operation. A missing/damaged original is reported rather than borrowed from `backup/latest`; snapshot history / Restore last backup can also undo replacements.
- **State:** `tweaks.json → hitsounds → <key>` records only `originals` (original filenames, sizes, SHA-256) and `current` (current filename, format, size, SHA-256); it does not change `skin.ini` sample-set settings.
- **Audition (fixed in dev10):** WAV uses the standard-library asynchronous `winsound` player. **OGG/MP3 decode in memory with the bundled lightweight `miniaudio 1.73` (`vendor/miniaudio.py` + `_miniaudio.pyd`, using bundled `cffi`) to PCM and play through Windows WASAPI.** MCI and separately installed codecs are not used. `Stop` closes the playback device, a new audition stops the previous one first, and closing the Hitsounds window stops playback. Decoding/playback is memory-only and never rewrites or transcodes root audio; only validated local WAV/OGG/MP3 can be auditioned. Verification: 73 unit/synthetic regressions (including real tiny OGG/MP3 decoding); source and the frozen one-file EXE both ran `--audio-selftest`, actually opened WASAPI, played OGG, MP3 and `normal-hitnormal.ogg`, and stopped successfully (backend/device verification, not a human listening score). All 12 standard hitsounds in the shipped skin are `.ogg`. The former `normal-hitnormal.wav` was encoded to `normal-hitnormal.ogg` (libvorbis q6, 48 kHz stereo, about 0.1638 s, 9,069 bytes) and is now treated as an **original factory sound**: the real skin’s `tweaks.json → hitsounds` no longer records it and `Custom/orig/hitsounds/` keeps no old WAV for Restore to bring back; the Hitsounds window shows Original / available and `replaced=false`. Earlier conversion snapshots remain in Operation-log history for historical undo. Other replacement/original-archive rules are unchanged; root audio is picked up by osu! stable on reload/switch, while lazer needs re-importing.

---

## Backup & restore (all tiers)

| Feature | What it does |
|---|---|
| **Automatic snapshot** | Before every operation that modifies the skin (applying a preset / applying a Notes palette or shape / saving, deleting or importing Notes assets / picking a palette / layout / Score Percent / Selection Mod / **Apply** or **Restore defaults** in any Tweaks section / editing a parameter in `.ini`…), the entire "writable skin state before the operation" is saved into `backup/latest/`. In Tweaks, all file writes, generation, and cleanup from one **Apply** or **Restore defaults** belong to the same snapshot transaction; if any step fails, the whole batch is rolled back and an error is shown — never half-applied. |
| **Operation log → Restore this backup** | Open the always-present rightmost **Operation log** tab: the history list can restore any selected snapshot, and `Restore this backup` at bottom right restores the latest. The duplicate global `Restore last backup` button was removed. With no snapshot the button is disabled. **Before restoring, copy sizes and SHA-256 are verified against the manifest.** Missing or mismatched copies stop the restore and leave the skin untouched. |
| **Restore = exact undo** | Writes back overwritten/deleted files; deletes files added by that operation (such as generated images or special bitmaps under `Custom/NoteStudio/…`, legacy Custom Note `Custom/NoteCustom/…`, ring/frame generated images, Combo/Hit `Custom/orig/…`); restores `tweaks.json` `note_studio`/`note_custom`/`combo`/`hit`/`stage_light` parameters and `state.json` (`last_tap` / `last_ln` / `judge_style`) as well; and refreshes the tabs (Note schemes selection, Tweaks widgets/judgement line, `.ini editor`). |
| **A restore can itself be undone** | The state before a restore is recorded as the new `backup/latest`; click **Restore this backup** again to undo that restore (the historical operation name reads “Restore last backup (undo/redo: …)”). |
| **Snapshot history** (above the log text) | Every committed change also archives its pre-operation state as `backup/history/000001/`, `000002/`…, newest first, showing id, time and the operation that step undoes. The latest **30** entries are kept; file data is shared by hard links rather than whole duplicated directories. Select any entry and click `Restore selected snapshot` (or double-click) to return to that state, not only the previous one. |
| **`Custom/orig/`** | Factory snapshots for Combo / Hit, used by **Restore defaults** inside the Combo / Hit frames; `Custom/orig/hitsounds/` separately keeps first-replaced hitsound originals. Both are inside the snapshot scope. |
| **Legacy Custom Note cleanup** | Direct nine-cell apply/restore defaults exists only in the old implementation (with no UI entry), for old-preset/old-state compatibility. In the main flow, applying a new palette / shape in `Preset Note schemes` or saving an asset (palette / shape) in `Custom Note schemes` clears old temporary overrides while keeping the nine-cell draft, judgement-line style and Combo/Hit. |

**What a snapshot records:**

- **Status bar vs. Operation log**: the bottom status bar gives one line of transient feedback for the current page (`Ready.`, Applied, Restored, Saved, switched, error…); it lists no files, no times, and cannot restore. The **Operation log** page is the persistent record of the last operation plus the restore entry point.
- **Scope**: **all top-level files** in the skin root (`skin.ini`, `tweaks.json`, Combo/Hit, score-percent, selection-mod icons…) + `Custom/**` (generated palette / shape output and special bitmaps in `NoteStudio/`, legacy `NoteCustom/` images, factory snapshots in orig, rings/frames and cache in `JudgementLine/`) + `state.json`.
- **Excluded**: read-only assets (`Assets/Notes`, `Assets/JudgementLine`, etc.), presets, `settings.json`, and the program itself.
- **No change = no slot consumed**: an operation that produced no change at all (for example clicking **Restore defaults** while everything is already default) does not overwrite the previous snapshot.
- **All extra files are removed on restore**: on restore, any file in scope that exists now but not in the snapshot (including files you manually placed there after the operation) is deleted — the "Added files" section of the log lists them one by one; read it before restoring.
- **Latest + bounded history**: `backup/latest/` still represents the most recent operation, so the original **Restore last backup** behaves as before; `backup/history/` additionally keeps the latest 30 pre-change states. Restoring any historical entry also records the pre-restore state as a new entry, so selecting a newer entry gives multi-step undo **and** redo. Each entry is integrity-checked against its manifest, copy sizes and SHA-256 before restoring; a damaged entry or one belonging to another skin root is refused without touching the current skin. States older than the retained 31st are pruned. An existing `latest` from an older version remains usable, but states it overwrote before upgrading cannot be reconstructed.
- **Cleared on skin change**: after changing the output root / relocating in Settings, latest, any pending capture and the whole history are cleared (so a backup from skin A is never restored into skin B).
- **Non-fatal refresh errors are visible**: if a tab switch, preview refresh or log redraw fails, or an uncaught Tk callback exception occurs, the status bar reports it and the bottom of Operation log shows up to 20 recent diagnostics (time, stage, error). These are UI diagnostics only; they do not change already-written skin files.
- **Skin check and diagnostics export**: the bottom of the same page shows the read-only `Skin check` result and a `Run skin check` button. It checks that `skin.ini` parses; Mania-referenced images exist and are readable; `@2x` files have a 1x fallback and double its dimensions; hitsound headers are valid; `tweaks.json` / `state.json` parse; and the latest snapshot is intact. Errors/warnings are listed individually; a clean result is one line. `Export diagnostics…` writes UTF-8 **JSON** (`7912.skin-customizer.diagnostics/1`) containing runtime mode, Python/Pillow/numpy/Tk versions, entry EXE size/time/SHA-256, UI geometry and language, health results, up to 20 recent runtime errors with time/stage/truncated traceback, and recent operation/history summaries. Known program, skin, home and temp roots are replaced with `<PROGRAM>` / `<SKIN>` / `<HOME>` / `<TEMP>` and other host absolute paths with `<HOST_PATH>`. Only the JSON file you choose is written; no audio, images or raw full configs are attached. Review it before sharing.

> A full snapshot is about 206 files / 1 MB (larger after applying Notes palettes / shapes, using legacy Custom Note or generating ring/frame images, and adjusting Combo/Hit). That is what lets restore do "what the log says will be restored, is restored".
>
> To get back to a clean default: click **Restore defaults** inside both the Combo and Hit frames in **Tweaks**; for Judgement line style choose **Line judgement line style** and click **Apply**, then choose your palette / shape in Note schemes or apply a default preset (default presets do not clear Combo/Hit adjustments). Do not delete `Custom/orig/` by hand; without it there are no factory images to restore.

---

## Caveats & FAQ

1. **Press Apply when you're done**: tune colours, opacity, outline width and the H/S/L sliders in ① Palette of `Custom Note schemes` (only Note body / Outline / Opacity). Start a new palette from the light-gray `+` at the end of the preset-page palette strip; edit an existing custom palette by right-clicking its card → `Edit palette…`, then **Save palette** updates it in place (built-ins are only a starting point and are saved as a new palette). Saving changes only the palette library, never applied textures or saved preset snapshots; return to `Preset Note schemes` and click **Apply palette**. To change only Tap or LN colours, edit the matching grid slots (Tap `1/2/S`, H `1H/2H/SH`, L `1L/2L/SL`). To create a shape, click `New shape…` at the end of the Tap/LN list and choose `Save shape ▾` for Tap only or LN only. To edit your own saved/imported geometric shape, right-click its row → `Edit shape…`; built-in alpha-mask shapes do not show Edit. There is no separate Apply button in `Custom Note schemes`; the draft updates the shared preview live, and saved palettes/shapes are applied from the preset page.
2. **Apply Layout ≠ Apply in the parameter area**: the former writes the whole layout (all key counts); the latter normally writes one field for the current key count — the one exception is `HitPosition`, which also writes `LightPosition` (see the .ini editor in Tier 3).
3. **One palette + one shape set = the final look**: ① palette colours are shared by Tap / H / L. To change only Tap or LN colours, edit the corresponding slots in the nine-grid editor. Edit an existing custom palette via right-click `Edit palette…`, or start a new one with `+`; click **Apply palette** on the preset page to write it. To switch shapes select them and click **Apply shape**; saved custom geometric shapes can be edited in place via right-click `Edit shape…`, while built-ins cannot be edited. Re-applying a palette keeps the currently applied shapes, and re-applying shapes keeps the currently applied palette; applying either first never erases the other. Drag the divider at the left edge of the shared preview to resize it horizontally.
4. **Do not run two instances at the same time** (they would both write `skin.ini` and backups).
5. **Switch skins or restart osu! after applying**: osu! caches textures. stable reads the `Skins` folder directly — just reload the skin in-game; lazer works on a **copy made at import time** (it does not read the skins directory live), so after updating, delete the old entry / re-import the new skin, otherwise you will still see the old look from when you imported it.
6. **Aspect** in the `.ini editor` top toolbar affects only the preview. The middle texture's size is determined dynamically when **Apply** is clicked for Score Percent, from the osu! stable display mode / resolution detected then, the `skin.ini` playfield centreline for the target key count, and the current digit fonts. To update its size, return to the Score Percent section of Tweaks and click the green **Apply** again.
7. **The only writable area is `Custom/`**; `Assets/` is read-only. Do not delete `Custom/orig/` (factory snapshots) or the cache indexes in `Custom/JudgementLine/` by hand; **Restore defaults** or applying a new Notes palette / shape cleans up generated images that are no longer needed, and all originals stay untouched in the read-only `Assets/`.
8. **Presets grow in size according to their categories**: a new preset copies Combo/Hit custom images only when `Texture tweaks` is ticked and such data exists; with only `Note schemes` ticked it saves the Note-scheme-owned applied palette / shape state (or a draft), regenerated on apply; `.ini editor` stores the full ini snapshot. A bundled old preset's `Texture tweaks` contains only the Stage light 50% record, with no Combo/Hit images.
9. **Moving the program**: `presets/`, `settings.json`, and `state.json` live in the program folder; copying only the exe will not bring your presets along. In standalone mode the skin path is stored as an absolute path; if you move osu!, use `Settings…` → `Relocate / re-detect all paths`.
10. **Old presets / old backups**: the 9 bundled old presets (including `test`) and old presets without the new `note_studio` data still apply; these 9 presets' stage light was migrated once to 50% (`texture_tweaks: true`, snapshot with only `stage_light.opacity: 0.5`, and their `skin.ini` has `ColourLight#` alpha 128 with the full-alpha `StageLight` baseline) and is not re-migrated on every startup; an old preset with no `note_studio` only clears the Notes `applied` marker and keeps your palette / shape / special-scheme libraries. If a preset name is cut off by an IME in rare cases, select the preset and use `Edit` to rename it.
11. **Where are shape rename and shape JSON import/export?** In the ② Shape toolbar of `Preset Note schemes`: `Current shape… ▾` → `Rename current shape…` / `Delete selected shape…` both act on the current item of the column you last clicked (Tap silhouette / LN silhouette); built-in shapes cannot be renamed or deleted, and the prompt says only your saved / imported shapes can be changed. Renaming keeps the id, geometry / LN base / H recipe; duplicate names automatically get the old `(2)` suffix, and the current Tap / LN selection follows the new name. `Import / Export ▾` → `Export current shape JSON…` exports the current custom / imported shape (kind=tap / ln or legacy both, with kind / name and geometry recipes but no internal id / builtin; built-in shapes are refused because their masks cannot be deserialised into a recipe). `Import shape JSON…` accepts a bare descriptor or `{"shape": descriptor}`, validates the kind, numeric fields and LN base, and adds a new custom shape (new id, duplicate suffix, selects the matching Tap / LN side and sets the active shape column); legacy both can still be imported and shown in both columns, but designer saves never create new both shapes. This is not the special-scheme PNG-folder import at the bottom. There is no separate “new shape” button; like palette creation, the entry is the Save area on the custom page: `Save shape ▾` → `Save Tap shape only` / `Save LN shape only`. The JSON `has_head` / `heads` fields still decide whether H is present; when saving through the UI, H is controlled only by the Save-area checkbox.

---

## File structure

```
7912 Skin Customizer/
  SkinCustomizer.exe    # single-file main program rebuilt from the current sources
  skin_customizer.py    # source
  data/
    note_studio.py      # shapes / palettes / specials / shape JSON import-export / rendering / apply
    note_studio_ui.py   # Note schemes page, preset palette/shape menus and main-window persistent preview
    preview_pane.py    # persistent dock: single Keys/Aspect pair, backend status and shared Canvas
    stable_preview.py  # throttled Tk display for StableToolboxBackend, applied and unsaved drafts
    note_designer_ui.py # Custom Note schemes (source grid, palette, shape and save area)
    note_masks/*.png    # built-in shape alpha masks (about 85 KB)
    backup.py           # latest/pending/history, integrity checks, restore
    hitsounds.py        # hitsound catalog, audio header validation, replace/original restore, audition backend
    hitsound_ui.py      # standalone hitsound editor window
    osk_export.py       # isolated-copy preset application and atomic .osk packaging
    preset_apply.py     # read-only plan/operation order shared by App preset apply and .osk export
    diagnostics.py      # read-only skin health check and privacy-redacted JSON report
    column_colors.py    # 4K Inside/Outside vs Left/Right mapping, detection from skin.ini, safe lane-2/lane-4 swap
    autohide.py         # one overflow-driven show/hide mechanism for scrollbars, restoring original layout order
    scale_controls.py   # shared arrow-key nudging, hue-spectrum H slider and compact percent sliders
  vendor/
    miniaudio.py        # pyminiaudio 1.73 (MIT): in-memory OGG/MP3 decoding and playback device
    _miniaudio.pyd      # native decoder/playback extension bundled into the EXE
    LICENSE-miniaudio.txt
    osu_toolbox/        # unmodified OSU-Toolbox v0.3.3 (MIT) legacy Stable rendering subset
    pygame/             # pruned pygame 2.6.1 offscreen Surface/image runtime and native DLLs
    pygame-licenses/    # pygame LGPL and bundled SDL-family licence texts
    LICENSE-OSU-Toolbox.txt / NOTICE-OSU-Toolbox.txt / OSU-Toolbox-v0.3.3.files.json
  render/
    stable_toolbox_preview.py # upstream ManiaRenderer adapter + built-in skin-inspection timeline
    mania_skin_preview.py     # old Pillow SkinPreview, no longer used by the persistent dock
  tests/
    test_*.py           # 73 unit/synthetic regressions (including six new Stable tests: source integrity, real frame, animation reuse, rebuild, projected draft pixels/isolation and no fallback) (including real OGG/MP3 decoding via miniaudio): python -X utf8 -m unittest discover -s tests -p "test_*.py"
    run_acceptance.py   # runs 26 real-Tk acceptance scripts serially (real skin is copied, never written); -k, --verbose, --log-dir
  README-zh.md / README-eg.md
  presets/              # presets (travel with the program)
  backup/               # latest/{manifest.json, files/, state.json}, history/<id>/, temporary .pending/
  settings.json         # paths + language
  state.json            # last applied tap/LN + judgement-line style
```

Skin root (`7912 v1.5/`):

```
skin.ini                # root configuration (written by the .ini editor)
  tweaks.json             # Notes (notes / note_custom / note_studio), Texture tweaks (combo / hit / stage_light.opacity), and hitsounds replacement records
  Custom/                 # the only writable derived area (created on first palette / shape apply / import / Combo, Hit tweak / outline apply; inside snapshot scope)
  NoteStudio/
    rendered/<scheme-id>/ # generated PNGs from applied palettes / shapes; copies made when a special scheme is applied (Tap/H/L; animation frames)
    fixed/<fx-id>/      # source bitmaps for imported or legacy special schemes
  NoteCustom/           # kept only for legacy Custom Note compatibility
  orig/combo/           # Combo factory snapshot
  orig/hit/             # Hit factory snapshot
  orig/hitsounds/       # first-replaced hitsound originals, stored by original filename (never overwritten)
  JudgementLine/        # dynamically generated rings/frames (ring-circle-* / ring-shape-* + cache manifest)
Assets/                 # read-only assets
  Notes/ …              # originals (likewise for score-percent / selection-mod)
  JudgementLine/        # line mania-stage-hint, empty; ring-circle-* for validation / failure fallback only
```

> `note_studio.percy_throw_px` in `tweaks.json` is the inset in pixels for the **LN L length setting** (integer 0–200, default 95; the default value is not written, keeping state clean).

---

## Want to know "why it's designed this way"?

This guide covers only **how to use it and what is in it**. For the design thinking, reading trade-offs, and why the geometry/opacity values are what they are, see the companion design notes: **[7912的osu!mania 皮肤设计经验帖.md](7912的osu!mania%20皮肤设计经验帖.md)** (in Chinese; for skin designers and curious players — not required reading before using the tool).
