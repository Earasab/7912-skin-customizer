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
    # ---- parameter groups ----
    "Tracks": "轨道",
    "Judgement line": "判定线",
    "Light": "光效",
    "Note images": "音符贴图",
    "Key images": "按键贴图",
    "Barline": "小节线",
    "Position": "位置",
    "Other": "其他",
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
