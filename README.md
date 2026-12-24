# 7912 v1.5 — osu!mania 皮肤与 Skin Customizer

**7912 v1.5** 是一套以读谱清晰、轻量和广泛适配为目标的 osu!mania 皮肤。**Skin Customizer** 是配套的图形化定制工具，让玩家和皮肤作者不用手动修改一堆贴图与配置，就能更换外观、调整布局并导出皮肤。

> 文档语言：**简体中文** · [English](README.en.md)

## 项目里有什么

| 内容 | 形态 | 用途 |
|---|---|---|
| **编辑皮肤的程序** | 完整程序 `.zip` 发行包 | 运行 Skin Customizer，调整配色、Note 形状、轨道布局、判定线、百分比、舞台灯光、Combo、Hit 和音效等 |
| **皮肤本体** | `.osk` | 完整的 osu!mania 皮肤；只想游玩时使用它，不必启动定制器 |
| **Python 源码** | `.py` 源码文件 | 阅读、审计或从源码运行 |
| **中文、英文手册** | `.md` | 详细说明程序每个页面、操作步骤、撤销与恢复 |
| **皮肤设计经验帖** | `.md` | 解释皮肤为什么这样设计：读谱取舍、配色、版面几何与长条渲染规律 |

### 编辑皮肤的程序：Skin Customizer

Skin Customizer 用 Python、Tkinter 和 Pillow 编写，提供实时皮肤预览、九套预设、配色与形状设计、`.ini` 编辑器、贴图调整、备份恢复、操作日志、只读皮肤体检和 `.osk` 导出。

- **发行形式**：当前最新版本 `1.5.0b3` 以完整程序 ZIP `7912-Skin-Customizer-1.5.0b3.zip` 发布。请完整解压得到 `7912 Skin Customizer/` 目录，再运行其中的 `SkinCustomizer.exe`；EXE、Python 源码、`data/`、`vendor/`、`presets/` 等文件要一起保留。
- **程序默认独立解压，位置由你决定**：发布包把完整程序 ZIP 与皮肤 OSK 分开提供，默认不把程序放进皮肤根目录。请完整解压并保留整个 `7912 Skin Customizer/` 文件夹，不要只拿走 EXE；你可以把它放在任意方便的位置，**stable 用户放哪里都可以，lazer 用户建议放在皮肤目录之外，编辑或导入会更方便**。EXE 虽内嵌运行库、可以自行启动，但九个随包预设及大量素材放在它外面的 `presets/` 等目录中；只拿 EXE 会得到空的预设库。首次运行会自动寻找已安装的皮肤，找不到就让你手动选择皮肤根目录；预设、配置和备份留在程序目录，只有应用修改时才写所选皮肤。源码文件需要按下方说明准备运行环境，不是免安装的EXE。
- **源码运行**：入口是 `skin_customizer.py`，需要 Python 3、Tkinter、Pillow、NumPy；音频试听使用随项目提供的 miniaudio。具体操作与目录说明见手册。

### 皮肤本体：`.osk`

`.osk` 是面向玩家的皮肤包，安装后直接获得这套外观，不需要运行定制器或安装 Python。它与 Skin Customizer 的程序 ZIP 是两个独立产物，请按需要选择。

### 文档

| 文档 | 简体中文 | English |
|---|---|---|
| 项目总览（本页） | [README.md](README.md) | [README.en.md](README.en.md) |
| Skin Customizer 使用说明 | [SkinCustomizer-使用说明-zh.md](SkinCustomizer-使用说明-zh.md) | [SkinCustomizer-User-Guide-en.md](SkinCustomizer-User-Guide-en.md) |
| osu!mania 皮肤设计经验帖 | [7912的osu!mania 皮肤设计经验帖.md](7912的osu!mania%20皮肤设计经验帖.md) | [7912-osu!mania-skin-design-experience-en.md](7912-osu!mania-skin-design-experience-en.md) |

使用说明面向玩家：有什么功能、每个页面怎么点、改坏了怎么恢复。设计经验帖面向想了解设计理由的玩家和皮肤作者：为什么身体要比头暗、为什么要区分 Tap 与 LN 头、为什么选择不同的轨道宽度和渲染方式，以及一套关于 `H / L / T` 的实测经验。

## 从哪里开始

- **只想使用皮肤**：在 [Releases](https://github.com/Earasab/7912-skin-customizer/releases) 下载对应版本的 `.osk`。
- **想修改皮肤**：下载最新的完整程序 ZIP，整个目录解压后运行其中的 `SkinCustomizer.exe`，不要只取出 EXE；详细步骤见使用说明。
- **想看源代码**：可直接在仓库中浏览源文件。
- **想了解为什么这样设计**：直接阅读设计经验帖；它不要求先读完使用说明。

## 版本与下载

当前最新版本为 **`1.5.0b3`**。各版本的下载与说明请前往 [Releases](https://github.com/Earasab/7912-skin-customizer/releases) 查看。

## 源码、生成方式与说明

- **项目源码由 DeepSeek-V4.1 flash 1214 生成。**
- **说明文档的内容由 AI 协助整理与撰写，并协助生成中英文版本**；其中包含作者实际使用、测试和反馈后确定的设计与功能。
- 中文与英文版本按同一内容维护。如果发现中英文表述不一致，或文档落后于程序，请在 Issues 中指出具体文件和段落。

---

**7912 v1.5** · osu!mania skin and Skin Customizer
