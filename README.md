# 7912 v1.5 — osu!mania Skin & Skin Customizer

**7912 v1.5** is an osu!mania skin built around readable chart play, a light footprint and broad compatibility. **Skin Customizer** is its graphical companion: players and skin authors can change the look, tune the layout and export the skin without editing textures and configuration files by hand.

> Documentation language: **English** · [简体中文](README.zh-CN.md)

## What this project contains

| Item | Form | Purpose |
|---|---|---|
| **The skin editor** | Complete `.zip` program package | Runs Skin Customizer to tune colours, Note shapes, lane layout, judgement line, score percentage, stage lights, Combo, Hit, sounds and more |
| **The skin itself** | `.osk` | The complete osu!mania skin; use it to play without launching the editor |
| **Python source** | `.py` source files | Reading, auditing or running from source |
| **Chinese and English manuals** | `.md` | Detailed descriptions of every page, workflow, undo and restore |
| **Skin design notes** | `.md` | Why the skin is designed this way: readability trade-offs, colour, geometry and LN rendering lessons |

### The skin editor: Skin Customizer

Skin Customizer is written in Python with Tkinter and Pillow. It provides a live skin preview, nine presets, palette and shape designers, an `.ini` editor, texture tweaks, backup and restore, an operation log, read-only skin diagnostics and `.osk` export.

- **Distribution:** the latest version `1.5.0b4` is available as the complete program ZIP `7912-Skin-Customizer-1.5.0b4.zip`. Extract the whole archive to obtain the `7912 Skin Customizer/` folder, then run `SkinCustomizer.exe` inside it. Keep the EXE together with the Python sources and the `data/`, `vendor/`, `presets/` and other accompanying folders.
- **The program is extracted separately by default, and you choose where it lives:** the release supplies the complete program ZIP separately from the skin OSK, and the program is not placed in the skin root by default. Extract everything and keep the whole `7912 Skin Customizer/` folder together; do not take the EXE alone. You may put the folder wherever is convenient: **stable users can keep it anywhere they like, while lazer users are advised to keep it outside the skin folder for easier editing or importing**. Although the EXE embeds its runtime libraries and can start by itself, the nine bundled presets and much supporting material live outside it in `presets/` and related folders; the EXE alone gives you an empty preset library. On first launch the program looks for an installed skin, or asks you to choose the skin root manually if detection fails. Presets, settings and backups stay in the program folder; the selected skin is written only when you apply changes. Source files need the runtime described below; they are not an install-free EXE.
- **From source:** the entry point is `skin_customizer.py` and requires Python 3, Tkinter, Pillow and NumPy. Miniaudio is included for audio audition. See the manual for usage and folder details.

### The skin itself: `.osk`

An `.osk` is the player-facing skin package. Install it to get the look, with no need to run the editor or install Python. It is a separate product from the Skin Customizer program ZIP; choose whichever you need.

### Documentation

| Document | English | Simplified Chinese |
|---|---|---|
| Project overview (this page) | [README.md](README.md) | [README.zh-CN.md](README.zh-CN.md) |
| Skin Customizer guide | [SkinCustomizer-User-Guide-en.md](SkinCustomizer-User-Guide-en.md) | [SkinCustomizer-使用说明-zh.md](SkinCustomizer-使用说明-zh.md) |
| osu!mania skin design experience | [7912-osu!mania-skin-design-experience-en.md](7912-osu!mania-skin-design-experience-en.md) | [7912的osu!mania 皮肤设计经验帖.md](7912的osu!mania%20皮肤设计经验帖.md) |

The guide is for players: what the program offers, what each page does and how to recover from a mistake. The design notes are for curious players and skin authors: why LN bodies are dimmer than heads, why Tap and LN heads must look different, why different lane-width models are used, and practical lessons about `H / L / T`.

## Where to start

- **Just want the skin:** download the `.osk` for the desired version from [Releases](https://github.com/Earasab/7912-skin-customizer/releases).
- **Want to customise it:** download the latest complete program ZIP, extract the whole folder and run `SkinCustomizer.exe` from inside it; do not take the EXE alone. Follow the guide for detailed steps.
- **Want to read the source code:** Browse the source files directly in the repository.
- **Want to understand the design:** read the design notes directly; no prior reading of the manual is required.

## Versions and downloads

The latest version is **`1.5.0b4`**. Visit [Releases](https://github.com/Earasab/7912-skin-customizer/releases) for downloads and release notes.

## Source and documentation

- The design and feature descriptions in the documentation come from the author's hands-on use, testing and feedback.
- The Chinese and English editions are maintained as counterparts. If the two editions disagree, or a document lags behind the program, please open an Issue naming the file and paragraph.

---

**7912 v1.5** · osu!mania skin and Skin Customizer
