# 7912 v1.5 — osu!mania 皮肤与 Skin Customizer

**7912 v1.5** 是一套以读谱清晰、轻量和广泛适配为目标的 osu!mania 皮肤。**Skin Customizer** 是配套的图形化定制工具，让玩家和皮肤作者不用手动修改一堆贴图与配置，就能更换外观、调整布局并导出皮肤。

> 文档语言：**简体中文** · [English](README.en.md)

## 项目里有什么

| 内容 | 形态 | 用途 |
|---|---|---|
| **编辑皮肤的程序** | 完整程序 `.zip` 发行包 | 运行 Skin Customizer，调整配色、Note 形状、轨道布局、判定线、百分比、舞台灯光、Combo、Hit 和音效等 |
| **皮肤本体** | `.osk` | 完整的 osu!mania 皮肤；只想游玩时使用它，不必启动定制器 |
| **Python 源码** | 纯 `.py` 源码归档 | 阅读、审计或从源码运行；各历史版本分别保存，不与皮肤本体混包 |
| **中文、英文手册** | `.md` | 详细说明程序每个页面、操作步骤、撤销与恢复 |
| **皮肤设计经验帖** | `.md` | 解释皮肤为什么这样设计：读谱取舍、配色、版面几何与长条渲染规律 |

### 编辑皮肤的程序：Skin Customizer

Skin Customizer 用 Python、Tkinter 和 Pillow 编写，提供实时皮肤预览、九套预设、配色与形状设计、`.ini` 编辑器、贴图调整、备份恢复、操作日志、只读皮肤体检和 `.osk` 导出。

- **发行形式**：最新公开版 `1.5.0b1` 以完整程序 ZIP `7912-Skin-Customizer-1.5.0b1.zip` 发布。请完整解压得到 `7912 Skin Customizer/` 目录，再运行其中的 `SkinCustomizer.exe`；EXE、Python 源码、`data/`、`vendor/`、`presets/` 等文件要一起保留。
- **程序默认独立解压，位置由你决定**：发布包把完整程序 ZIP 与皮肤 OSK 分开提供，默认不把程序放进皮肤根目录。请完整解压并保留整个 `7912 Skin Customizer/` 文件夹，不要只拿走 EXE；你可以把它放在任意方便的位置，**stable 用户放哪里都可以，lazer 用户建议放在皮肤目录之外，编辑或导入会更方便**。EXE 虽内嵌运行库、可以自行启动，但九个随包预设及大量素材放在它外面的 `presets/` 等目录中；只拿 EXE 会得到空的预设库。首次运行会自动寻找已安装的皮肤，找不到就让你手动选择皮肤根目录；预设、配置和备份留在程序目录，只有应用修改时才写所选皮肤。纯 `.py` 源码归档只用于阅读和存档，不是可独立运行的程序包。
- **源码运行**：入口是 `skin_customizer.py`，需要 Python 3、Tkinter、Pillow、NumPy；音频试听使用随项目提供的 miniaudio。具体操作与目录说明见手册。

### 皮肤本体：`.osk`

`.osk` 是面向玩家的皮肤包，安装后直接获得这套外观，不需要运行定制器或安装 Python。它和编辑器的程序 ZIP、源码 ZIP 是不同产物，不会混放在同一归档中。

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
- **想看源码或历史版本**：各 Release 的纯 `.py` 归档对应各自版本；早期备份只收录实际保存下来的程序、OSK 与文档，缺失的版本不补造。
- **想了解为什么这样设计**：直接阅读设计经验帖；它不要求先读完使用说明。

## 版本号

本项目从 `1.5.0b1` 起用 **PEP 440** 规范标识发布版本，GitHub Release 标签、附件名和现行程序版本号保持一致：

| PEP 440 版本 | 原开发版本 | 阶段 |
|---|---|---|
| `1.5.0.dev1` – `1.5.0.dev9` | dev1 – dev9 | 早期开发快照 |
| `1.5.0a1` – `1.5.0a4` | dev10 – dev13 | alpha 测试版 |
| **`1.5.0b1`** | 当前最新公开版 | 首个 beta 测试版；提供完整程序 ZIP、纯皮肤 OSK、源代码、README 与经验帖 |

版本号大小顺序即发布顺序。`1.5.0b1` 之后的内部开发版依次使用 `1.5.0b1.dev1`、`1.5.0b1.dev2`…（当前源码为 `1.5.0b1.dev3`），不创建公开 Release；只有明确指定发布的版本才会上传。更早的 `dev` 版本只作为源码或历史备份保存，不重新打包 EXE。

## 源码、生成方式与说明

- **项目源码由 DeepSeek-V4.1 flash 1214 生成。**
- **说明文档的内容由 AI 协助整理与撰写，并协助生成中英文版本**；其中包含作者实际使用、测试和反馈后确定的设计与功能。
- 中文与英文版本按同一内容维护。如果发现中英文表述不一致，或文档落后于程序，请在 Issues 中指出具体文件和段落。

---

**7912 v1.5** · osu!mania skin and Skin Customizer
