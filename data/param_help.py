"""skin.ini [Mania] 参数说明（仅依据 osu! 官方 wiki）。

官方页面：
https://osu.ppy.sh/wiki/en/Skinning/skin.ini#mania
源文件（2026-12）：ppy/osu-wiki ``wiki/Skinning/skin.ini/en.md`` 的 [Mania] 小节。
这里的中文是对官方英文原文的翻译，英文是原文的整理（Value / Default / Notes）；
不再写按本皮肤用法推测或自行补充的说法。

每个条目：(官方问题摘要, 值 / 官方默认值 / 官方备注)
"""

from __future__ import annotations

PARAM_HELP = {
    # ---- 轨道 ----
    "ColumnStart": (
        "左列从哪里开始？",
        "值：数字。\n默认：136。",
    ),
    "ColumnWidth": (
        "每一列各自的宽度是多少？",
        "值：逗号分隔的数字列表。\n默认：30。\n高键数或使用宽键时，官方建议保持较窄。",
    ),
    "ColumnSpacing": (
        "各列之间的间距分别是多少？",
        "值：逗号分隔的数字列表。\n默认：0。\n这是列与列之间的间距，空隙是透明的。",
    ),
    "ColumnLineWidth": (
        "各列分隔线各自有多粗？",
        "值：逗号分隔的数字列表。\n默认：2。",
    ),
    "SplitStages": (
        "是否把舞台拆成 2 个？",
        "值：0 或 1。\n0 = 不拆分 / 强制 SP。\n只要定义了这个值，它就是强制执行的值。\n"
        "每个大于 1 的键数都可以拆分（键数大于 9 时也可以合并）。",
    ),
    "StageSeparation": (
        "拆分时，两个舞台之间的距离是多少？",
        "值：数字。\n默认：40。\n拆分时两个舞台之间的距离。",
    ),
    # ---- 判定线 ----
    "HitPosition": (
        "判定线绘制在哪个高度？",
        "值：整数。\n默认：402。\nStageHint、LightingN 和 LightingL 绘制在这个高度。",
    ),
    "LightPosition": (
        "舞台灯光绘制在哪个高度？",
        "值：整数。\n默认：413。\n只对 StageLight 生效。",
    ),
    "JudgementLine": (
        "是否在 StageHint 上方额外绘制一条线？",
        "值：0 或 1。\n这是提示按键应在何时按下的线。",
    ),
    "ColourJudgementLine": (
        "计时线使用什么颜色？",
        "值：RGB。\n默认：255,255,255。",
    ),
    "StageHint": (
        "舞台提示图的文件名是什么？",
        "值：文本（图片路径 / 文件名）。\n这是图形化的判定线。",
    ),
    # ---- 光效 ----
    "StageLight": (
        "舞台灯光图的文件名是什么？",
        "值：文本（图片路径 / 文件名）。\n这是列的灯光。",
    ),
    "LightingN": (
        "音符打击光效图的文件名是什么？",
        "值：文本（图片路径 / 文件名）。",
    ),
    "LightingL": (
        "长条音符打击光效图的文件名是什么？",
        "值：文本（图片路径 / 文件名）。",
    ),
    "LightingNWidth": (
        "LightingN 对每一列分别使用什么宽度？",
        "值：逗号分隔的数字列表。\n默认：空。",
    ),
    "LightingLWidth": (
        "LightingL 对每一列分别使用什么宽度？",
        "值：逗号分隔的数字列表。\n默认：空。",
    ),
    "ColourLight": (
        "该列的光效使用什么颜色？",
        "值：RGB。\n默认：55,255,255。\n仅用于具体列（StageLight）；# 从 1 开始。",
    ),
    # ---- 小节线 ----
    "BarlineHeight": (
        "小节线有多粗？",
        "值：数字。\n默认：1.2。",
    ),
    "ColourBarline": (
        "小节分隔线使用什么颜色？",
        "值：RGB(a)。\n默认：255,255,255,255。\n一条 bar 就是一个完整小节。",
    ),
    # ---- 位置 ----
    "ScorePosition": (
        "hitbursts 在哪个高度出现？",
        "值：整数。\nhitbursts 会在舞台上垂直居中。",
    ),
    "ComboPosition": (
        "连击计数器在哪个高度出现？",
        "值：整数。\n连击计数器会在舞台上垂直居中。",
    ),
    "ColourHold": (
        "按住长条时，连击数字用什么颜色？",
        "值：R,G,B,A，每项 0～255。\n这是 ColourHold 染色，按住长条时的连击计数等元素会使用它。",
    ),
    # ---- 其他 ----
    "NoteBodyStyle": (
        "所有长条音符的身体使用什么样式？",
        "值：0、1 或 2。\n默认：1。\n需要皮肤版本 2.5 或更高；作用于所有列。\n"
        "官方版本 2.5 的说明：0 = 拉伸；1 = 从顶部向下平铺；2 = 从底部向上平铺。",
    ),
    "UpsideDown": (
        "舞台是否始终上下颠倒？",
        "值：0 或 1。\n默认：0。\n像 DDR / StepMania 那样？",
    ),
    "KeysUnderNotes": (
        "按键经过音符时，是否会被音符遮挡？",
        "值：0 或 1。\n默认：0。\n应视音符和按键的设计决定是否使用。",
    ),
    "WidthForNoteHeightScale": (
        "各列宽度不同时，所有音符应使用什么高度？",
        "值：数字。\n如果未定义，就使用最小列宽的高度比例。",
    ),
    "SpecialStyle": (
        "这个键数使用什么 SpecialStyle（如果适用）？",
        "值：0、1 或 2。\n默认：0。\n"
        "0 = 无；1 = 左侧（SP）或外侧（DP）轨道；2 = 右侧（SP）或内侧（DP）轨道。\n"
        "适用于大于 4 的偶数键数。\nDP 时以两个舞台之间的中心来判定位置。",
    ),
    "ComboBurstStyle": (
        "连击爆图应在哪一侧出现？",
        "值：0、1 或 2。\n默认：1。\n"
        "0 = 左，1 = 右，2 = 两侧（随机）。\n单词和数字都接受。\n"
        "在右侧半场时，连击爆图会翻转。",
    ),
    # ---- 每列字段 ----
    "Colour": (
        "该列轨道使用什么颜色？",
        "值：RGB(a)。\n默认：0,0,0,255。\n用于指定列的背景。\n# 从 1 开始。",
    ),
    "KeyImage": (
        "该列未按下的按键图文件名是什么？",
        "值：文本（图片路径）。\n用于指定列的未按下按键图。",
    ),
    "KeyImageD": (
        "该列按下的按键图文件名是什么？",
        "值：文本（图片路径）。\n用于指定列的按下按键图。",
    ),
    "NoteImage": (
        "该列的音符图文件名是什么？",
        "值：文本（图片路径）。\n用于指定列的音符图。",
    ),
    "NoteImageH": (
        "该列长条音符的头部图文件名是什么？",
        "值：文本（图片路径）。\n用于指定列的长条音符头部图。",
    ),
    "NoteImageL": (
        "该列长条音符的身体图文件名是什么？",
        "值：文本（图片路径）。\n用于指定列的长条音符身体图。",
    ),
    "NoteImageT": (
        "该列长条音符的尾部图文件名是什么？",
        "值：文本（图片路径）。\n用于指定列的长条音符尾部图。",
    ),
}

WIKI_URL = "https://osu.ppy.sh/wiki/en/Skinning/skin.ini#mania"

# English descriptions: official wiki wording for Questions / Value / Default / Notes.
PARAM_HELP_EN = {
    "ColumnStart": (
        "Where does the left column start?",
        "Value: number.\nDefault: 136.",
    ),
    "ColumnWidth": (
        "What widths do all columns have individually?",
        "Value: comma-split list with numbers.\nDefault: 30.\n"
        "It is suggested to keep this thin if high keycounts or wide keys are used.",
    ),
    "ColumnSpacing": (
        "What is the distance between all columns individually?",
        "Value: comma-split list with numbers.\nDefault: 0.\n"
        "This is the spacing between the columns. The gap will be transparent.",
    ),
    "ColumnLineWidth": (
        "How thick are the column separators individually?",
        "Value: comma-split list with numbers.\nDefault: 2.",
    ),
    "SplitStages": (
        "Should the stage be split into 2 stages?",
        "Value: 0 or 1.\n0 = no splitting / forced SP.\nThis value is forced, if defined.\n"
        "Each keycount higher than 1 can be split (or merged, if count is higher than 9).",
    ),
    "StageSeparation": (
        "What distance apart should the 2 stages be when split?",
        "Value: number.\nDefault: 40.\nThe distance between the two stages, if split.",
    ),
    "HitPosition": (
        "On which height should the judgement line be drawn at?",
        "Value: integer.\nDefault: 402.\n"
        "StageHint, LightingN, and LightingL are drawn at this position.",
    ),
    "LightPosition": (
        "On which height should the stage lights be drawn at?",
        "Value: integer.\nDefault: 413.\nThis is only for StageLight.",
    ),
    "JudgementLine": (
        "Should an additional line be drawn above the StageHint?",
        "Value: 0 or 1.\nThis is the hint for when the keys should be pressed.",
    ),
    "ColourJudgementLine": (
        "What colour should be used for the timing line?",
        "Value: RGB.\nDefault: 255,255,255.",
    ),
    "StageHint": (
        "What is the name of the stage hint image?",
        "Value: text (path to image).\nThis is the graphical judgement line.",
    ),
    "StageLight": (
        "What is the name of the stage light image?",
        "Value: text (path to image).\nThis is the column lighting.",
    ),
    "LightingN": (
        "What is the name of the note lighting image?",
        "Value: text (path to image).",
    ),
    "LightingL": (
        "What is the name of the hold note lighting image?",
        "Value: text (path to image).",
    ),
    "LightingNWidth": (
        "Which widths should LightingN use for all columns individually?",
        "Value: comma-split list with numbers.\nDefault: (empty).",
    ),
    "LightingLWidth": (
        "Which widths should LightingL use for all columns individually?",
        "Value: comma-split list with numbers.\nDefault: (empty).",
    ),
    "ColourLight": (
        "What colour should be used for the column's lighting?",
        "Value: RGB.\nDefault: 55,255,255.\nColumn specific (StageLight). # starts at 1.",
    ),
    "BarlineHeight": (
        "How thick is the barline?",
        "Value: number.\nDefault: 1.2.",
    ),
    "ColourBarline": (
        "What colour should be used for the bar separator?",
        "Value: RGB(a).\nDefault: 255,255,255,255.\nA bar is one full measure.",
    ),
    "ScorePosition": (
        "On which height should the hitbursts appear at?",
        "Value: integer.\nThe hitbursts will be vertically centred on the stage.",
    ),
    "ComboPosition": (
        "On which height should the combo counter appear at?",
        "Value: integer.\nThe combo counter will be vertically centred on the stage.",
    ),
    "ColourHold": (
        "What colour are combo numbers while a hold note is held?",
        "Value: R,G,B,A, each 0–255.\nThis is the ColourHold tint used for elements such as the combo counter while holding.",
    ),
    "NoteBodyStyle": (
        "What style should be used for all hold note bodies?",
        "Value: 0, 1, or 2.\nDefault: 1.\nRequires skin version 2.5 or higher. All columns.\n"
        "From the official 2.5 notes: 0 = stretch, 1 = cascade from top, 2 = cascade from bottom.",
    ),
    "UpsideDown": (
        "Should the stage always be upside down?",
        "Value: 0 or 1.\nDefault: 0.\nAct like DDR/StepMania?",
    ),
    "KeysUnderNotes": (
        "Should the keys be covered by notes when passing them?",
        "Value: 0 or 1.\nDefault: 0.\nShould be used depending on note and key designs.",
    ),
    "WidthForNoteHeightScale": (
        "Which height should all notes have if columns have individual widths?",
        "Value: number.\nIf not defined, the height scale of the smallest column width is used.",
    ),
    "SpecialStyle": (
        "What SpecialStyle is used for this keycount if available?",
        "Value: 0, 1, or 2.\nDefault: 0.\n"
        "0 = none; 1 = left (SP) or outer (DP) lane; 2 = right (SP) or inner (DP) lane.\n"
        "For even keycounts, more than 4.\nFor DP, the centre between the stages is used for determining positions.",
    ),
    "ComboBurstStyle": (
        "On what side should the comboburst appear?",
        "Value: 0, 1, or 2.\nDefault: 1.\n"
        "0 = Left; 1 = Right; 2 = Both (random).\nYou can use the words or values, both are accepted.\n"
        "Combobursts will be flipped on the right stage half.",
    ),
    "Colour": (
        "What colour should be used for the column's lane?",
        "Value: RGB(a).\nDefault: 0,0,0,255.\nFor the specific column's background. # starts at 1.",
    ),
    "KeyImage": (
        "What is the name of the column's unpressed key image?",
        "Value: text (path to image).\nThis is for the specific column's idle key image.",
    ),
    "KeyImageD": (
        "What is the name of the column's pressed key image?",
        "Value: text (path to image).\nThis is for the specific column's pressed key image.",
    ),
    "NoteImage": (
        "What is the name of the column's note image?",
        "Value: text (path to image).\nThis is for the specific column's note image.",
    ),
    "NoteImageH": (
        "What is the name of the column's hold note head image?",
        "Value: text (path to image).\nThis is for the specific column's hold note head image.",
    ),
    "NoteImageL": (
        "What is the name of the column's hold note body image?",
        "Value: text (path to image).\nThis is for the specific column's hold note body image.",
    ),
    "NoteImageT": (
        "What is the name of the column's hold note tail image?",
        "Value: text (path to image).\nThis is for the specific column's hold note tail image.",
    ),
}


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
