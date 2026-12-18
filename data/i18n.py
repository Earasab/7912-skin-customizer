"""UI language support: English (default) / Chinese.

The program is written in English; Chinese is a translation layer.
`t("English text")` returns the Chinese translation when the UI language is
"zh", otherwise the English text itself. Keys are the English strings, so the
English build never needs a separate table.

Technical identifiers (skin.ini field names such as ColumnStart, asset names,
"stable"/"lazer") are intentionally kept as-is in both languages.
"""

from __future__ import annotations

_LANG = "en"

_ZH = {
    # ---- window / tabs ----
    "7912 Skin Customizer — v1.5": "7912 皮肤定制器 — v1.5",
    "Preset": "预设",
    "Notes": "音符",
    "Score Percent": "百分比",
    "Selection Mod": "选择模组",
    ".ini editor": ".ini 编辑器",
    "Settings…": "设置…",
    "Restore last backup": "恢复上次备份",
    "Ready.": "就绪。",
    "Output (skin root):": "输出（皮肤根目录）：",
    "Source (assets):": "素材来源（assets）：",
    "Presets:": "预设：",
    # ---- settings dialog ----
    "Settings": "设置",
    "Output (skin root) — edited files are WRITTEN here":
        "输出（皮肤根目录）— 修改后的文件写入这里",
    "Source (assets) — materials are READ from here":
        "素材来源（assets）— 从这里读取素材",
    "Presets folder — presets are saved / loaded here":
        "预设文件夹 — 预设的保存 / 读取位置",
    "Change…": "更改…",
    "Relocate / re-detect all paths": "重新检测全部路径",
    "Use this after moving the skin folder or this program: re-scans based on "
    "the program's current location (asks you to pick a folder if it cannot "
    "find one).":
        "移动皮肤文件夹或本程序后使用：按程序当前位置重新扫描路径（找不到时会让你选择文件夹）。",
    "Settings stored at:": "设置保存在：",
    "Close": "关闭",
    "Language": "语言",
    "English": "英文",
    "中文": "中文",
    "Language change takes effect immediately.": "切换语言后立即生效。",
    # ---- .ini editor ----
    "Keys:": "键数：",
    "Client:": "客户端：",
    "Layout:": "布局：",
    "Apply Layout": "应用布局",
    "Refresh": "刷新",
    "Parameters": "参数",
    "Field": "字段",
    "Value": "值",
    "Edit the selected parameter above": "选中上方参数后可编辑",
    "Parameter help": "参数说明",
    "Select a parameter in the table above": "在上方参数表中选中一项",
    "Apply": "应用",
    "Fixed Lane": "固定轨道",
    "Fixed Playfield": "固定舞台",
    "Selection": "选择",
    "Edit %s": "编辑 %s",
    "New value (empty = remove the line, back to osu default)":
        "新值（留空 = 删除该行，回到 osu 默认）",
    "osu official default: %s": "osu 官方默认值：%s",
    "【stable / lazer differences】": "【stable / lazer 差异】",
    "(no help yet)": "（暂无说明）",
    "This field has no notes yet.\n\nosu official wiki:\n%s":
        "这个字段还没有整理说明。\n\nosu 官方 wiki：\n%s",
    "Reference: %s": "参考：%s",
    "Head override notice": "长条头部覆盖提示",
    "Apply tap only": "仅应用单点",
    "Tap + LN head": "单点 + 长条头",
    "LN head still pending": "长条头部残留提示",
    "Apply LN only": "仅应用长条",
    "Select at least one category to store.": "请至少选择一个要保存的类别。",
    "No backup found.": "未找到备份。",
    "This folder does not look like a material folder (no Notes/ or other material categories found).\nUse it anyway?":
        "这个文件夹看起来不像素材文件夹（没有找到 Notes/ 或其他素材类别）。\n仍要使用吗？",
    "Backup is empty.": "备份为空。",
    "Nothing matched the selected target.": "未找到匹配所选目标的贴图字段。",
    # ---- Preset tab ----
    "A preset bundles your current choices from the other four tabs into one fixed combo.\n"
    "Set up Notes / skin.ini / Score Percent / Selection Mod the way you like, "
    "then click \"New preset\" to snapshot them. Applying a preset re-applies every "
    "category it stored; skipped categories are left untouched.":
        "预设会把你在其他四个页签里的当前选择打包成一个固定组合。\n"
        "先按喜好设置 音符 / skin.ini / 百分比 / 选择模组，再点“新建预设”把它们快照下来。\n"
        "应用预设会重新应用它保存的每个类别；未保存的类别保持原样。",
    "New preset": "新建预设",
    "Delete": "删除",
    "Edit": "编辑",
    "Saved presets": "已保存的预设",
    "Details": "详情",
    "(no cover)": "（无封面）",
    "Preset name:": "预设名称：",
    "Preset description / note:": "预设描述 / 备注：",
    "Include categories (uncheck to skip):": "包含类别（取消勾选则跳过）：",
    "— will be skipped": "— 将跳过",
    "Cover image:": "封面图片：",
    "Choose…": "选择…",
    "Save": "保存",
    "Cancel": "取消",
    "Select a preset to see its contents.": "选择一个预设以查看内容。",
    "No presets yet. Click \"New preset\" to create one.":
        "还没有预设。点击“新建预设”创建一个。",
    "Edit preset": "编辑预设",
    "Delete preset": "删除预设",
    "Apply preset": "应用预设",
    "Select a preset first.": "请先选择一个预设。",
    "Preset '%s' updated.": "预设“%s”已更新。",
    "Preset '%s' saved.": "预设“%s”已保存。",
    "Preset '%s' deleted.": "预设“%s”已删除。",
    "Could not save preset:\n%s": "无法保存预设：\n%s",
    # ---- Notes tab ----
    "Notes (tap + long)": "音符（单点 + 长条）",
    "Palette:": "配色：",
    "Tap-note style": "单点音符样式",
    "Apply Tap": "应用单点",
    "Long-note style": "长条样式",
    "Apply Long": "应用长条",
    "Preview": "预览",
    "Tap notes (1/2/S)": "单点音符（1/2/S）",
    "Long note heads (1H/2H/SH)": "长条头部（1H/2H/SH）",
    "Long note bodies (1L/2L/SL)": "长条身体（1L/2L/SL）",
    "Select a tap-note style first.": "请先选择一个单点音符样式。",
    "Select a long-note style first.": "请先选择一个长条样式。",
    # ---- Score Percent tab ----
    "Aspect:": "画面比例：",
    "Enter e.g. 1600x1024; shared with the .ini editor preview":
        "（可输入 1600x1024；.ini editor 的预览共用此比例）",
    "Where the accuracy / percentage icon is placed.":
        "准确率 / 百分比数字的显示位置。",
    "shown at the top-right corner.": "显示在右上角。",
    "a wider transparent image places the icon at the horizontal centre of a "
    "General-width playfield under 16:9, at the same vertical height as the default.":
        "用更宽的透明图把百分比数字顶到面板水平中轴（16:9 黄金分割宽面板），垂直位置与默认一致。",
    "alternative score-percent placement.": "其他百分比位置方案。",
    "Default (top-right)": "默认（右上角）",
    "Middle (16:9 centered)": "中间（16:9 居中）",
    "Apply Score Percent": "应用百分比",
    # ---- Selection Mod tab ----
    "Which set of mod icons is used on the song-select screen.":
        "选曲界面使用的模组图标集。",
    "every mod icon includes its full mod-name caption.":
        "每个模组图标都带完整名称文字。",
    "compact icons without the name caption.": "不带名称文字的紧凑图标。",
    "alternative mod icon set.": "另一套模组图标。",
    "Full version": "完整版",
    "Simple version": "简洁版",
    "Apply Selection Mod": "应用选择模组",
    # ---- Notes custom color ----
    "Custom color (tint)": "自定义颜色（染色）",
    "Target:": "目标：",
    "(only the selected note/LN part is tinted)": "（只对所选 note/LN 部分染色）",
    "Color mode:": "颜色模式：",
    "Pick…": "取色…",
    "Opacity:": "透明度：",
    "Apply color": "应用颜色",
    "Restore default": "还原默认",
    "Select a tap or long-note style first.": "请先选择单点或长条样式。",
    "Applied: %s": "已应用：%s",
    "Restored default note path.": "已还原为默认 note 路径。",
    "Nothing to restore.": "没有可还原的内容。",
    # ---- Tweaks tab ----
    "Tweaks": "贴图调整",
    "Texture tweaks": "贴图调整",
    "Combo numbers and mania hit textures: tint, opacity and size. "
    "Apply overwrites the skin root files (originals are kept in Custom/orig).":
        "Combo 数字与 mania hit 贴图：颜色（染色）、透明度、尺寸。"
        "应用会覆盖皮肤根目录文件（原图保存在 Custom/orig）。",
    "Combo numbers (one group)": "Combo 数字（一组）",
    "@2x follows scale": "@2x 跟随缩放",
    "@2x scale:": "@2x 缩放：",
    "Scale:": "缩放：",
    "Apply Combo": "应用 Combo",
    "Restore Combo": "还原 Combo",
    "Mania hit textures (per image)": "Mania hit 贴图（逐个）",
    "Hit image:": "Hit 贴图：",
    "Apply Hit": "应用 Hit",
    "Restore Hit": "还原 Hit",
    "Applied: %d file(s)": "已应用：%d 个文件",
    "Restored %d file(s)": "已还原 %d 个文件",
    "No originals to restore (Custom/orig missing).": "没有可还原的出厂图（Custom/orig 缺失）。",
    # ---- parameter groups ----
    "Tracks": "轨道",
    "Judgement line": "判定线",
    "Light": "光效",
    "Note images": "音符贴图",
    "Key images": "按键贴图",
    "Barline": "小节线",
    "Position": "位置",
    "Other": "其他",

    # ---- judgement line style (line / hollow ring) ----
    "Judgement line style": "判定线样式",
    "The ring judgement line currently only supports the ball (circle) note style.\n"
    "Apply LN&Tap- circle first (or switch to a Circle preset).":
        "圆环判定线目前只支持圆球（circle）音符样式。\n"
        "请先应用 LN&Tap- circle（或切到 Circle 预设）。",
    "Missing ring textures: %s\nPlease make sure the skin contains the pre-baked Assets/JudgementLine folder.":
        "缺少圆环贴图：%s\n请确认皮肤里有预烘焙的 Assets/JudgementLine 目录。",
    "Judgement line switched to ring mode.": "判定线已切到圆环模式。",
    "Judgement line switched to line mode.": "判定线已切到横线模式。",
    "Note style is not the ball (circle) one — judgement line switched back to line mode.":
        "当前音符不是圆球样式——判定线已自动切回横线模式。",
}

_ZH_ALIASES = {
    "轨道": "Tracks",
    "判定线": "Judgement line",
    "光效": "Light",
    "音符贴图": "Note images",
    "按键贴图": "Key images",
    "小节线": "Barline",
    "位置": "Position",
    "其他": "Other",
}


def set_lang(lang):
    global _LANG
    _LANG = lang if lang in ("en", "zh") else "en"


def get_lang():
    return _LANG


def t(text, **kw):
    """Translate an English UI string to the current language."""
    out = _ZH.get(text, text) if _LANG == "zh" else text
    if kw:
        try:
            out = out.format(**kw)
        except (KeyError, IndexError, ValueError):
            pass
    return out
