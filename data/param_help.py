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

# English descriptions (same keys / structure as PARAM_HELP).
PARAM_HELP_EN = {
    "ColumnStart": (
        "Distance from the left edge of the stage to the first column",
        "Measured in the 480-high coordinate system. Smaller values push the whole playfield left.\n"
        "This skin's formula: ColumnStart = 326 − total width ÷ 2, putting the playfield at the 16:9 golden-ratio axis.",
    ),
    "ColumnWidth": (
        "Width of each column",
        "Comma separated; each column may differ (e.g. 70,70,70,70). The sum is the playfield width.\n"
        "Changing this also changes which long-note body drawer (L/<width>/) is used.",
    ),
    "ColumnSpacing": (
        "Gap between columns",
        "Comma separated, one fewer than the column count. 0 means touching columns.\n"
        "The 4+6K 10K layout uses negative values to overlap columns.",
    ),
    "ColumnLineWidth": (
        "Width of column separator lines",
        "Count is columns + 1 (one at each outer edge). 0 = no separators.",
    ),
    "SplitStages": (
        "Whether to split the keys into left/right stages",
        "1 = two separate stages with StageSeparation between them, common for 10K+ co-op charts.",
    ),
    "StageSeparation": (
        "Gap between the two stages",
        "Only applies when SplitStages = 1; same unit as ColumnStart.",
    ),
    "HitPosition": (
        "Vertical position of the judgement line",
        "0 = top of the stage, 480 = bottom. Notes are judged where they reach this line.\n"
        "osu default is 402; this skin uses 456 (Bar) or 480 (Circle).",
    ),
    "LightPosition": (
        "Vertical position of the hit light",
        "Usually slightly larger than HitPosition (lower) so the light starts below the judgement line.",
    ),
    "JudgementLine": (
        "Whether to draw the judgement line texture",
        "1 = show mania-stage-hint; 0 = hide.\n"
        "Even when hidden, the ColourLight hit light still shows.",
    ),
    "ColourJudgementLine": (
        "Colour of the judgement line",
        "RGB format (e.g. 255,255,255). Affects only the line itself, not the hit light.",
    ),
    "StageHint": (
        "Judgement line texture path",
        "Defaults to mania-stage-hint. Can point to a custom texture under Assets.",
    ),
    "StageLight": (
        "Stage light texture",
        "mania-stage-light: the always-on glow behind each lane, usually Additive blended.",
    ),
    "LightingN": (
        "Single-note hit light texture",
        "The flash shown near the judgement line when a tap note is hit (lightingN).",
    ),
    "LightingL": (
        "Hold-note hit light texture",
        "The light used when a hold note is hit (lightingL).",
    ),
    "LightingNWidth": (
        "Width of the single-note hit light",
        "Scale relative to the column width; empty means the texture's native size.",
    ),
    "LightingLWidth": (
        "Width of the hold-note hit light",
        "Scale relative to the column width; empty means the texture's native size.",
    ),
    "ColourLight": (
        "Tint of the hit light",
        "Multiplied with the light texture. Empty = no tint; white = texture colours unchanged.",
    ),
    "BarlineHeight": (
        "Thickness of barlines",
        "Height in the 480 coordinate system. 0 = no barlines.",
    ),
    "ColourBarline": (
        "Colour of barlines",
        "RGBA format. The last number is alpha (0-255).",
    ),
    "ScorePosition": (
        "Vertical position of the judgement popup",
        "Where the hitburst (300/100/miss image) appears.",
    ),
    "ComboPosition": (
        "Vertical position of the combo counter",
        "Where the on-screen combo number appears.",
    ),
    "NoteBodyStyle": (
        "How the hold body is drawn",
        "0 = stretch; 1 = tile from the top using the head height; 2 = tile from the bottom.\n"
        "lazer and stable interpret this slightly differently.",
    ),
    "UpsideDown": (
        "Flip the stage vertically",
        "1 = judgement line on top, notes fall downward (reverse / gimmick charts).",
    ),
    "KeysUnderNotes": (
        "Whether notes cover the key images",
        "0 = keys drawn above notes; 1 = notes cover keys.",
    ),
    "WidthForNoteHeightScale": (
        "Reference width for note height scaling",
        "When column widths differ, this width is used so all notes share the same height.",
    ),
    "SpecialStyle": (
        "Special layout style",
        "0 = none; 1/2 = left/right special column (depends on key count).",
    ),
    "ComboBurstStyle": (
        "Where combo bursts appear",
        "0 = left, 1 = right, 2 = both sides.",
    ),
    "Colour": (
        "Background colour of column N",
        "RGBA format, e.g. 0,0,0,204. Its alpha affects how visible the background image is.",
    ),
    "KeyImage": (
        "Key image for column N (released)",
        "Defaults to mania-key{1,2,S}. The pressed state uses KeyImage{n}D.",
    ),
    "KeyImageD": (
        "Key image for column N (pressed)",
        "Defaults to mania-key{1,2,S}D.",
    ),
    "NoteImage": (
        "Note image for column N",
        "Relative paths are supported (this skin points at Assets/Notes/…).\n"
        "note1/2/S are the white/blue/special colours.",
    ),
    "NoteImageH": (
        "Hold-note head image for column N",
        "Relative paths supported. Falls back to the regular note image when missing.",
    ),
    "NoteImageL": (
        "Hold-note body image for column N",
        "The texture is scaled by column width ×1.6; this skin pre-generates L/<width>/ drawers.",
    ),
    "NoteImageT": (
        "Hold-note tail image for column N",
        "Falls back to the head image when missing.",
    ),
}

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


# English versions of the stable/lazer differences.
CLIENT_DIFF_EN = {
    "NoteBodyStyle": (
        "stable: 0 = stretch, 1 = tile from top, 2 = tile from bottom (default 1).\n"
        "lazer: 0 = stretch; any other value tiles from the top (separate implementation).\n"
        "When unset, lazer stretches for Version < 2.5 and uses the non-zero branch for >= 2.5."
    ),
    "JudgementLine": (
        "lazer shows the judgement line by default when unset; stable hides it.\n"
        "Write 1 or 0 explicitly to make both clients agree."
    ),
    "LightFramePerSecond": (
        "lazer treats unset as 60 and <= 0 as 24. stable has no such default."
    ),
    "ScorePosition": (
        "stable default is 325 when unset; lazer default is 300.\n"
        "lazer actually reads this value for the hitburst."
    ),
    "ColourHold": (
        "lazer parses and preserves this field but does not render it — treat it as stable-only."
    ),
    "SpecialStyle": (
        "lazer stores this field for import/export stability and does not implement the mania layout."
    ),
    "ColumnStart": (
        "lazer has no equivalent for some stable-only layout fields (ColumnStart / ColumnRight / "
        "SplitStages / SpecialStyle), so positions may differ in lazer."
    ),
}


def client_diff_for(key: str, lang=None):
    """返回字段的 stable/lazer 差异说明（没有则 None）。"""
    from data.i18n import get_lang
    lang = lang or get_lang()
    table = CLIENT_DIFF if lang == "zh" else CLIENT_DIFF_EN
    if key in table:
        return table[key]
    import re
    base = re.sub(r"\d+", "", key)
    if base in table:
        return table[base]
    return None


def help_for(key: str, lang=None):
    """按字段名查说明，自动去掉列号后缀（NoteImage3H -> NoteImageH）。"""
    from data.i18n import get_lang
    lang = lang or get_lang()
    table = PARAM_HELP if lang == "zh" else PARAM_HELP_EN
    if key in table:
        return table[key]
    import re
    base = re.sub(r"\d+$", "", key)                  # ColumnStart1 -> ColumnStart
    if base in table:
        return table[base]
    # NoteImage3H / KeyImage12D / ColourLight4 这类：去掉中间的数字
    base2 = re.sub(r"(?<=[A-Za-z])\d+(?=[A-Z]?$)", "", key)
    if base2 in table:
        return table[base2]
    return None
