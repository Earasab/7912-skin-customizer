"""skin.ini 参数的中文说明。

来源：osu! 官方 wiki（Skinning / skin.ini）与 osu-skin-skills 的元素数据库，
按本皮肤的实际用法改写。键名不带列号（如 NoteImage 覆盖 NoteImage0/1/…），
列号由调用方在显示时补上。

每个条目：(一句话摘要, 补充说明)
"""

from __future__ import annotations

PARAM_HELP = {
    # ---- 轨道 ----
    "ColumnStart": (
        "第一列左缘到舞台左缘的距离",
        "单位是 480 高坐标系。数值越小，整个面板越靠左。\n"
        "本皮肤的公式：ColumnStart = 326 − 面板总宽 ÷ 2，让面板在 16:9 下居中。",
    ),
    "ColumnWidth": (
        "每列的宽度",
        "逗号分隔，可以每列不同（如 70,70,70,70）。所有列加起来就是面板总宽。\n"
        "改这个会同时影响长条身贴图（L）该用哪个宽度档。",
    ),
    "ColumnSpacing": (
        "列与列之间的空隙",
        "逗号分隔，数量比列数少一个。0 表示列紧挨着。\n"
        "4+6K 的特殊 10K 布局会用负值制造重叠。",
    ),
    "ColumnLineWidth": (
        "列分隔线的宽度",
        "数量是列数 + 1（左右边缘各一条）。0 表示不画分隔线。",
    ),
    "SplitStages": (
        "是否把键位拆成左右两个舞台",
        "1 = 拆成两个独立舞台（中间留 StageSeparation 的间距），常用于 10K+ 双人谱。",
    ),
    "StageSeparation": (
        "两个舞台之间的间距",
        "只在 SplitStages = 1 时生效，单位同 ColumnStart。",
    ),
    # ---- 判定线 ----
    "HitPosition": (
        "判定线的垂直位置",
        "0 = 舞台顶部，480 = 底部。音符落到这条线时判定。\n"
        "osu 官方默认 402；本皮肤用 456（砖皮/条皮）或 480（圆皮）。",
    ),
    "LightPosition": (
        "打击光效的垂直位置",
        "通常比 HitPosition 稍大（更靠下），让光效从判定线下方亮起。",
    ),
    "JudgementLine": (
        "是否绘制判定线贴图",
        "1 = 显示 mania-stage-hint；0 = 隐藏。\n"
        "隐藏后玩家仍能看到 ColourLight 的光效，只是没有那条线。",
    ),
    "ColourJudgementLine": (
        "判定线的颜色",
        "RGB 格式（如 255,255,255）。只影响判定线本身，不影响光效。",
    ),
    "StageHint": (
        "判定线贴图文件名",
        "默认 mania-stage-hint。可以指向 Assets 里的自定义贴图。",
    ),
    # ---- 光效 ----
    "StageLight": (
        "舞台灯光贴图",
        "mania-stage-light：整条轨道背后的常亮灯光，通常用 Additive 混合。",
    ),
    "LightingN": (
        "单点打击光效贴图",
        "音符被判定时在判定线附近闪一下的图（lightingN）。",
    ),
    "LightingL": (
        "长条打击光效贴图",
        "长按音符被判定时使用的光效（lightingL）。",
    ),
    "LightingNWidth": (
        "单点光效的宽度",
        "相对列宽的缩放比例；留空表示使用贴图原始尺寸。",
    ),
    "LightingLWidth": (
        "长条光效的宽度",
        "相对列宽的缩放比例；留空表示使用贴图原始尺寸。",
    ),
    "ColourLight": (
        "打击光效的着色",
        "与光效贴图相乘。留空 = 不染色；白色 = 完全按贴图原色。",
    ),
    # ---- 小节线 ----
    "BarlineHeight": (
        "小节线的厚度",
        "480 坐标系下的高度。0 表示不显示小节线。",
    ),
    "ColourBarline": (
        "小节线的颜色",
        "RGBA 格式。最后一个数是透明度（0-255）。",
    ),
    # ---- 位置 ----
    "ScorePosition": (
        "判定提示的垂直位置",
        "打出 300/100/miss 时跳出的判定图（hitburst）的高度。",
    ),
    "ComboPosition": (
        "连击数字的垂直位置",
        "屏幕上的 combo 计数出现的高度。",
    ),
    # ---- 其他 ----
    "NoteBodyStyle": (
        "长条身体的绘制方式",
        "0 = 拉伸填满；1 = 按头部贴图高度从上往下平铺；2 = 从下往上。\n"
        "lazer 与 stable 对它的解释略有差异。",
    ),
    "UpsideDown": (
        "舞台上下翻转",
        "1 = 判定线在顶部、音符从上往下落（脚本/4K 反向玩法）。",
    ),
    "KeysUnderNotes": (
        "按键图是否被音符覆盖",
        "0 = 按键画在音符之上；1 = 音符盖住按键。",
    ),
    "WidthForNoteHeightScale": (
        "音符高度缩放基准宽度",
        "列宽不一致时，用它指定参考列宽，让所有音符高度一致。",
    ),
    "SpecialStyle": (
        "特殊样式",
        "0 = 无；1/2 = 左右特殊排列（视键数而定）。",
    ),
    "ComboBurstStyle": (
        "连击图的出现位置",
        "0 = 左，1 = 右，2 = 两侧。",
    ),
    # ---- 每列字段 ----
    "Colour": (
        "第 N 列轨道的背景色",
        "RGBA 格式，如 0,0,0,204。轨道底色的透明度会影响背景图可见度。",
    ),
    "KeyImage": (
        "第 N 列按键图（未按下）",
        "默认 mania-key{1,2,S}。按下状态用 KeyImage{n}D。",
    ),
    "KeyImageD": (
        "第 N 列按键图（按下）",
        "默认 mania-key{1,2,S}D。",
    ),
    "NoteImage": (
        "第 N 列音符图",
        "支持相对路径（本皮肤用 Assets/Notes/… 指向共享贴图库）。\n"
        "note1/2/S 分别对应白/蓝/特殊色。",
    ),
    "NoteImageH": (
        "第 N 列长条头部图",
        "同理支持相对路径。缺失时回退到同列普通音符。",
    ),
    "NoteImageL": (
        "第 N 列长条身体图",
        "贴图会按列宽 ×1.6 缩放；本皮肤为每个宽度档预生成了 L/<宽>/ 目录。",
    ),
    "NoteImageT": (
        "第 N 列长条尾部图",
        "缺失时回退到长条头部。",
    ),
}

WIKI_URL = "https://osu.ppy.sh/wiki/en/Skinning/skin.ini/Mania"

# stable 与 lazer 行为不同的字段（来源：osu-skin-skills 的 stable-vs-lazer.md）
CLIENT_DIFF = {
    "NoteBodyStyle": (
        "stable：0 = 拉伸，1 = 从顶平铺，2 = 从底平铺（默认 1）。\n"
        "lazer：0 = 拉伸；其它值一律按从顶平铺处理（独立实现）。\n"
        "未配置时 lazer 在 Version < 2.5 用拉伸，>= 2.5 用非 0 分支。"
    ),
    "JudgementLine": (
        "lazer 未配置时默认显示判定线；stable 未配置时不显示。\n"
        "想两个客户端一致，就显式写 1 或 0。"
    ),
    "LightFramePerSecond": (
        "lazer 未配置时按 60 处理；配置 <= 0 时按 24 处理。stable 无此默认。"
    ),
    "ScorePosition": (
        "stable 未配置默认 325；lazer 未配置默认 300。\n"
        "lazer 的判定图片实际读取这个值。"
    ),
    "ColourHold": (
        "lazer 能解析并保留这个字段，但当前渲染不使用它——按 stable 专属处理。"
    ),
    "SpecialStyle": (
        "lazer 只为导入/导出稳定性保存这个字段，当前不实现对应的 mania 渲染。"
    ),
    "ColumnStart": (
        "lazer 对部分 stable 专属布局字段（ColumnStart / ColumnRight / "
        "SplitStages / SpecialStyle）没有等价实现，切到 lazer 可能看到位置差异。"
    ),
}


def client_diff_for(key: str):
    """返回字段的 stable/lazer 差异说明（没有则 None）。"""
    if key in CLIENT_DIFF:
        return CLIENT_DIFF[key]
    import re
    base = re.sub(r"\d+", "", key)
    if base in CLIENT_DIFF:
        return CLIENT_DIFF[base]
    return None


def help_for(key: str):
    """按字段名查说明，自动去掉列号后缀（NoteImage3H -> NoteImageH）。"""
    if key in PARAM_HELP:
        return PARAM_HELP[key]
    import re
    base = re.sub(r"\d+$", "", key)                  # ColumnStart1 -> ColumnStart
    if base in PARAM_HELP:
        return PARAM_HELP[base]
    # NoteImage3H / KeyImage12D / ColourLight4 这类：去掉中间的数字
    base2 = re.sub(r"(?<=[A-Za-z])\d+(?=[A-Z]?$)", "", key)
    if base2 in PARAM_HELP:
        return PARAM_HELP[base2]
    return None
