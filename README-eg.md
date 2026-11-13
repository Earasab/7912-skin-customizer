# 7912 Skin Customizer — User Guide (v1.4)

A small graphical tool that lets you swap customizable parts of the **7912 v1.4** osu!mania skin **without manually copying files** — key sprites, lane width, accuracy-icon position, and song-select mod icons — and save a combination as a **preset** you can re-apply with one click.

---

## 1. How to launch

There are two ways, with identical results:

| Method | File | Python required? |
|--------|------|------------------|
| **Recommended** | `SkinCustomizer.exe` (single file, pre-built) | No |
| Alternative | `skin_customizer.py` | Yes — Python 3.10+ (with `tkinter`) and `Pillow` |

**Placement (important):** put this whole folder inside the skin root, i.e.:

```
osu!/Skins/7912 v1.4/
  └─ Skin Customizer/        ← the program goes here
       ├─ SkinCustomizer.exe
       ├─ skin_customizer.py
       └─ README.md
```

The program automatically treats **the parent folder of this one** as the skin root (it should contain `Notes/`, `skin.ini`, etc.).

> **If you run the program from somewhere else:** on first launch it will pop up a window asking you to pick the skin root folder. That choice is saved in `settings.json`, so you won't be asked again.
>
> **Portable paths:** the skin root, assets folder and preset folder recorded in `settings.json` are always stored **relative to the program's own folder** (e.g. `..`, `..\Assets`, `presets`). Copy the whole skin folder to another computer — even with osu! installed at a completely different path — and everything works on first launch, built-in presets included. Only if you point the preset folder to another drive is an absolute path stored.
>
> **Auto-relocate on stale paths:** on every launch the three remembered folders are re-validated (the skin root must really look like a skin — it holds a `skin.ini`, the material categories, or any `mania-*.png` — so a folder that merely happens to exist is never mistaken for one). If the skin or the program folder was moved and a remembered path no longer checks out, the program **re-locates it automatically from its current position** and shows a one-time dialog stating old → new; only when auto-detection fails does it ask you to pick a folder. You can also force a re-scan any time via **Settings → "Relocate / re-detect all paths"**. The bar at the bottom of the window always shows the three resolved absolute paths, so it is never a guess where files get written.

After launch the window is about 1280×700: five tabs on the left, and a **Restore last backup** button at the bottom-right.

---

## 2. The five tabs at a glance

Left-to-right order:

1. **Preset** — bundles the current choices of the other four tabs into one named combo
2. **Column Width**
3. **Notes** (key sprites: tap + long)
4. **Score Percent** (accuracy-icon position)
5. **Selection Mod** (song-select mod icons)

> Changing a selection in a tab does **nothing** until you click that tab's **Apply** button.

---

## 3. Recommended operation order

### Scenario A — build a combo from scratch, then save it
1. Open **Column Width**, pick a lane-width scheme → click **Apply Column Width**.
2. Open **Notes**, first pick a **Palette** (Monochrome / Pastel / Vivid), then a tap-note style → click **Apply Tap**, then a long-note style → click **Apply Long**.
3. Open **Score Percent**, pick a position → click **Apply Score Percent**.
4. Open **Selection Mod**, pick a version → click **Apply Selection Mod**.
5. Switch to the **Preset** tab → click **New preset**, give it a name and note, tick the categories to include → **Save**. Re-apply anytime with one click.

### Scenario B — use an existing preset
1. Open the **Preset** tab and select a preset from the list on the left.
2. The **Details** panel on the right shows its cover, note, and the exact choices per category.
3. Click **Apply** to push that whole combo onto the skin.

### Scenario C — tweak just one item
Use that tab's **Apply** button directly; it won't affect the other parts you've already applied.

---

## 4. Presets — detailed

A preset is just a named bundle of "the current choices in the four tabs."

### New preset
The dialog fields:
- **Preset name** (required; blank falls back to a default name).
- **Preset description / note** (free text).
- **Include categories** — four checkboxes: Notes / Column Width / Score Percent / Selection Mod.
  - Next to each is shown the **current tab selection**.
  - **Checked** = save this category; **unchecked** = don't save it.
  - At least one category must be checked to save.
- **Cover image** (optional) — click **Choose…** to pick an image shown in the Details panel.

### Apply
Select it in the list → click **Apply**. Each category is written to the skin (and auto-backed-up).

### Edit
The dialog is almost the same as New, but shows the **stored values**:
- To **rename / re-note**: just edit and click Save — the category choices are left untouched.
- To **drop a category**: uncheck it → Save.
- To **make a category use the CURRENT tab selection**: uncheck then re-check it; its label changes to "current tab selection" → Save.
- **Cover**: by default the old cover is kept; only if you click **Choose…** and pick a new image is it replaced.

### Delete
Select → click **Delete** (not recoverable — be careful).

### Refresh
If preset files were changed outside the program, click **Refresh** to re-read the list.

> Presets are stored in the `presets/` folder next to the program. You can point the preset folder elsewhere via Settings (see §7).

---

## 5. Notes per tab

### Column Width
Three schemes (the folder names can be renamed freely — see the note below):
- **Fixed Playfield**: total width stays roughly constant by key count — ~480×0.618≈297px for 1–9K (lanes narrow as keys increase); for 10–18K it is the 2-PLAYER / CO-OP mode and DOUBLES to ~594px (10K lane ≈ 5K lane, 12K lane ≈ 6K lane…), with minor rounding because each lane must be an integer pixel.
- **Fixed Lane**: each single lane keeps a FIXED width, so more keys = wider total playfield.
- **Fixed Playfield (4+6K)**: based on Fixed Playfield (same width rule); only its 10K uses a special 4+6 layout predefined in the asset folder, applied as-is by the program with no extra handling.

> 💡 You can rename these three folders (under `Assets/ColumnWidth/`) **however you like** — the program decides "which width logic" and "which one is currently applied" from the `skin.ini` CONTENT, not the folder name. After renaming, functionality, preview, restore, and presets all keep working; the description sentence is simply regenerated from content, with no side effects.

After picking one, **Apply Column Width** replaces `skin.ini` in the skin root.

**Advanced — manual layout (Apply Layout):**
The right side has a gameplay preview canvas you can drag directly, or type four values:
- `ColumnWidth`, `ScorePosition`, `ComboPosition`, `Hit/Light Position`
- Click **Apply Layout** to write the root `skin.ini` **directly, taking effect immediately**, without touching the three Column Width source preset folders.

**Which file is the editing base?** Decided by whether all four boxes are filled (a live orange / green indicator sits under the inputs):
- **Any box left blank** → the **root `skin.ini` itself** is the base (incremental edit): blanks keep root's current value, and preset-specific logic (e.g. the 4+6K 10K force-write) does not apply.
- **All four filled** → the **left-selected preset** is the base (full layout): the preset's `skin.ini` values are applied first, then your typed values overlay on top and are written into root.

> ⚠️ See Caution 2 below: **Apply Column Width overwrites any manual layout done via Apply Layout.**

### Notes
1. Pick a **Palette** first.
2. Left list = **tap-note style** → click **Apply Tap** (blue).
3. Right list = **long-note style** → click **Apply Long** (purple).
4. The preview on the right updates live: tap notes (1/2/S), long-note heads (1H/2H/SH), long-note bodies.

> ⚠️ See Caution 1 below: long-note heads have higher priority than tap heads; wrong order triggers a warning.

### Score Percent
- **Default**: default top-right corner.
- **Middle**: centered (horizontally centered under 16:9 widescreen, same vertical height).
Pick one → click **Apply Score Percent**.

### Selection Mod
- **Full version**: icons with full mod-name captions.
- **Simple version**: compact icons.
Pick one → click **Apply Selection Mod**.

---

## 6. Safety nets (against slip-ups)

- **Every Apply auto-backs-up**: files about to be replaced are copied into `backup/` with a timestamp.
- **One-click restore**: the **Restore last backup** button (bottom-right) undoes the **most recent** Apply.
- **Delete-then-write**: when switching long-note styles, old long-note body images (including o2jam's animated L-0~L-11 frames) are deleted before the new ones are written, so no stale animation frames linger.

---

## 7. Cautions (please read first)

1. **Long-note heads have top priority.** If you apply a long note first and then a tap note, the tap head may not cover the long-note head, and the program warns you. Recommended order: **Apply Tap first, then Apply Long**. When a conflict dialog appears:
   - "Apply tap only" = swap tap only, keep the old long-note head;
   - "Tap + LN head" = swap both tap and long-note head (recommended);
   - "Apply LN only" = swap long-note body only, keep the old long-note head (appears when the new long-note style has no head images of its own);
   - "Cancel" = do nothing.

2. **Apply Column Width overwrites manual layout.** If you used Apply Layout to tweak `skin.ini` by hand, then click Apply Column Width, your manual tweak is replaced by the preset version. Want "preset width + custom layout"? **Apply Column Width first, then do Apply Layout** (or just use Apply Layout and skip the preset).

3. **Restore last backup only undoes the MOST RECENT Apply.** It does not roll back across multiple applies. To recover an earlier state, go into `backup/`, find the timestamped folder, and restore those files manually.

4. **Don't run two instances at once.** Two instances would write `skin.ini` and `backup/` simultaneously and could conflict or corrupt backups.

5. **Restart / switch skins to see changes.** osu! caches skin assets; after applying, switch to another skin and back, or restart osu!, for the new sprites to refresh.

6. **Move the program together with `presets/`.** Presets live in `presets/` next to the program. If you copy `SkinCustomizer.exe` elsewhere, the presets won't follow (unless you point the preset folder to the original location in Settings). `settings.json` (skin root + preset folder) also sits next to the program; those paths are stored **relative to the program folder**, so as long as you copy the whole skin folder together, it works on any machine and any drive letter.

7. **Always click Apply after changing a tab.** Selecting in a list or radio without clicking Apply leaves the skin files unchanged.

---

## 8. File structure (inside this folder)

```
Skin Customizer/
  SkinCustomizer.exe   # the built program (double-click to run, no Python)
  skin_customizer.py   # the same source (run with Python; edit this to change features)
  README.md            # this guide
  presets/             # auto-created; your saved presets
  backup/              # auto-created; timestamped backups of every Apply
  settings.json        # auto-created; remembers skin root and preset folder (relative paths, portable)
  state.json           # auto-created; remembers last-applied tap/long choices
```

---

Made for the **7912 v1.4** osu!mania skin.
