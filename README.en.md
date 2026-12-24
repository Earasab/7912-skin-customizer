# 7912 v1.5 — osu!mania Skin & Skin Customizer

**7912 v1.5** is an osu!mania skin built around readable chart play, a light footprint and broad compatibility. **Skin Customizer** is its graphical companion: players and skin authors can change the look, tune the layout and export the skin without editing textures and configuration files by hand.

> Documentation language: **English** · [简体中文](README.md)

## What this project contains

| Item | Form | Purpose |
|---|---|---|
| **The skin editor** | Complete `.zip` program package | Runs Skin Customizer to tune colours, Note shapes, lane layout, judgement line, score percentage, stage lights, Combo, Hit, sounds and more |
| **The skin itself** | `.osk` | The complete osu!mania skin; use it to play without launching the editor |
| **Python source** | `.py`-only source archives | Reading, auditing or running from source; every historical version is stored separately from the skin body |
| **Chinese and English manuals** | `.md` | Detailed descriptions of every page, workflow, undo and restore |
| **Skin design notes** | `.md` | Why the skin is designed this way: readability trade-offs, colour, geometry and LN rendering lessons |

### The skin editor: Skin Customizer

Skin Customizer is written in Python with Tkinter and Pillow. It provides a live skin preview, nine presets, palette and shape designers, an `.ini` editor, texture tweaks, backup and restore, an operation log, read-only skin diagnostics and `.osk` export.

- **Distribution:** the latest public release `1.5.0b3` is published as the complete program ZIP `7912-Skin-Customizer-1.5.0b3.zip`. Extract the whole archive to obtain the `7912 Skin Customizer/` folder, then run `SkinCustomizer.exe` inside it. Keep the EXE together with the Python sources and the `data/`, `vendor/`, `presets/` and other accompanying folders.
- **The program is extracted separately by default, and you choose where it lives:** the release supplies the complete program ZIP separately from the skin OSK, and the program is not placed in the skin root by default. Extract everything and keep the whole `7912 Skin Customizer/` folder together; do not take the EXE alone. You may put the folder wherever is convenient: **stable users can keep it anywhere they like, while lazer users are advised to keep it outside the skin folder for easier editing or importing**. Although the EXE embeds its runtime libraries and can start by itself, the nine bundled presets and much supporting material live outside it in `presets/` and related folders; the EXE alone gives you an empty preset library. On first launch the program looks for an installed skin, or asks you to choose the skin root manually if detection fails. Presets, settings and backups stay in the program folder; the selected skin is written only when you apply changes. The pure `.py` source archive is for reading and archiving, not a stand-alone runnable package.
- **From source:** the entry point is `skin_customizer.py` and requires Python 3, Tkinter, Pillow and NumPy. Miniaudio is included for audio audition. See the manual for usage and folder details.

### The skin itself: `.osk`

An `.osk` is the player-facing skin package. Install it to get the look, with no need to run the editor or install Python. It is a separate artifact from the editor's program ZIP and source ZIP; the different kinds of files are never mixed inside one archive.

### Documentation

| Document | English | Simplified Chinese |
|---|---|---|
| Project overview (this page) | [README.en.md](README.en.md) | [README.md](README.md) |
| Skin Customizer guide | [SkinCustomizer-User-Guide-en.md](SkinCustomizer-User-Guide-en.md) | [SkinCustomizer-使用说明-zh.md](SkinCustomizer-使用说明-zh.md) |
| osu!mania skin design experience | [7912-osu!mania-skin-design-experience-en.md](7912-osu!mania-skin-design-experience-en.md) | [7912的osu!mania 皮肤设计经验帖.md](7912的osu!mania%20皮肤设计经验帖.md) |

The guide is for players: what the program offers, what each page does and how to recover from a mistake. The design notes are for curious players and skin authors: why LN bodies are dimmer than heads, why Tap and LN heads must look different, why different lane-width models are used, and practical lessons about `H / L / T`.

## Where to start

- **Just want the skin:** download the `.osk` for the desired version from [Releases](https://github.com/Earasab/7912-skin-customizer/releases).
- **Want to customise it:** download the latest complete program ZIP, extract the whole folder and run `SkinCustomizer.exe` from inside it; do not take the EXE alone. Follow the guide for detailed steps.
- **Want source or historical versions:** each Release's `.py`-only archive belongs to that specific version. Earlier backups contain only the programs, OSKs and documents that actually survived; missing versions have not been invented.
- **Want to understand the design:** read the design notes directly; no prior reading of the manual is required.

## Versioning

Starting with `1.5.0b1`, releases follow **PEP 440**. GitHub Release tags, asset names and the current program version use the same identifiers:

| PEP 440 version | Original development version | Stage |
|---|---|---|
| `1.5.0.dev1` – `1.5.0.dev9` | dev1 – dev9 | Early development snapshots |
| `1.5.0a1` – `1.5.0a4` | dev10 – dev13 | Alpha prereleases |
| `1.5.0b1` | First beta prerelease | Ships the complete program ZIP, pure-skin OSK, source code, README files and design notes |
| `1.5.0b2` | Beta with unified asset libraries | Unifies palettes and special schemes as ordinary library records while only shapes keep the built-in geometry-edit distinction; adds asset rename/delete, in-place editing of any palette, the new default palette name Nascent, and fixes the intro hint alignment. Ships the complete program ZIP, pure-skin OSK, source code, all bilingual docs |
| **`1.5.0b3`** | Latest public release | Uses title-case `Note` consistently in main and sub-tabs; Custom Note outline colour and width are independent per selected Tap/H material through drafts, preview, saved palettes and shapes; stage light follows the actual colours of applied fixed special artwork and corrects stale ini values; Hit defaults to white / 75% maximum opacity / 100% scale; centres the sample digits in the middle score-percent preview. Ships the complete program ZIP, pure-skin OSK, source code and all bilingual docs |

Version order is release order. Only versions explicitly designated for publication are uploaded as public Releases. Unreleased builds after `1.5.0b1` used the internal names `1.5.0b1.dev1`…`1.5.0b1.dev4`; the later internal builds `1.5.0b2.dev1` and `1.5.0b2.dev2` also had no separate public Release and are included in this `1.5.0b3`. After each public release, unpublished internal development builds increment dev after that released version: the current source and latest public release are `1.5.0b3`, and later unpublished builds start at `1.5.0b3.dev1`, `1.5.0b3.dev2`, … without creating a public Release. After the next public release, internal builds restart from that new version plus `.dev1`. Earlier `dev` versions are preserved only as source snapshots or historical backups and are not being repacked as EXEs.

## Source, authorship and documentation

- **The project source code was generated by DeepSeek-V4.1 flash 1214.**
- **Documentation content was organised and written with AI assistance, and the Chinese and English editions were generated with that assistance.** It also incorporates the design and feature decisions made through the author's hands-on use, testing and feedback.
- The Chinese and English editions are maintained as counterparts. If the two editions disagree, or a document lags behind the program, please open an Issue naming the file and paragraph.

---

**7912 v1.5** · osu!mania skin and Skin Customizer
