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
        "值：整数。\n默认：402。\nStageHint、LightingN 和 LightingL 绘制在这个高度。\n"
        "默认与 LightPosition 相同；在编辑器里修改 HitPosition 时，LightPosition 会同步更新，避免判定线和舞台灯分离。",
    ),
    "LightPosition": (
        "舞台灯光绘制在哪个高度？",
        "值：整数。\n默认：413。\n只对 StageLight 生效。\n修改 LightPosition 不会改变 HitPosition。",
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
        "值：RGB。\n默认：55,255,255。\n仅用于具体列（StageLight）；# 从 1 开始。\n"
        "为什么第四项强制写成255：osu! stable 只读取 RGB，不使用第四项作透明度；lazer 则会读取并应用第四项 alpha。"
        "把第四项统一为255，才能让两个客户端的实际灯光一致，不会在 lazer 里被重复压暗。这里只负责颜色。\n"
        "要调整舞台灯光透明度，请到「贴图调整 → 舞台灯光」调整；工具会把透明度静态烘焙进 StageLight 贴图。",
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
    "ColumnRight": (
        "列最多可以绘制到哪个位置？",
        "值：数字。\n默认：19。\n这是面板列可以延伸到的右边界。",
    ),
    "LightFramePerSecond": (
        "舞台灯光的动画使用多少帧每秒？",
        "值：数字。\n控制 Mania 舞台上灯光动画的帧率。",
    ),
    "StageLeft": ("左侧舞台边框使用哪张图片？", "值：文本（图片路径或文件名前缀）。\n这是舞台左侧前景边框。"),
    "StageRight": ("右侧舞台边框使用哪张图片？", "值：文本（图片路径或文件名前缀）。\n这是舞台右侧前景边框。"),
    "StageBottom": ("舞台底部装饰使用哪张图片？", "值：文本（图片路径或文件名前缀）。\n这是画在舞台底部的装饰图。"),
    "WarningArrow": ("开始前的警告箭头使用哪张图片？", "值：文本（图片路径或文件名前缀）。\n这是 Mania 开始前提示用的箭头。"),
    "ColourColumnLine": (
        "列之间的分隔线用什么颜色？",
        "值：RGB(a)。\n默认：255,255,255,255。\n这是分隔各列的线；第四项可选透明度。",
    ),
    "ColourKeyWarning": (
        "开始前的按键提示用什么颜色？",
        "值：RGB。\n默认：0,0,0。\n这是游戏开始前按键绑定提示的颜色。",
    ),
    "ColourBreak": (
        "断连时连击计数器显示什么颜色？",
        "值：RGB。\n默认：255,0,0。\n连击中断后，连击数字使用这个颜色。",
    ),
    "KeyFlipWhenUpsideDown": (
        "舞台上下颠倒时，按键图片是否跟着垂直翻转？",
        "值：0 或 1。\n可作为全局设置；在命令末尾加列号（从0开始）可单独控制该列。\n逐列设置优先于全局设置。",
    ),
    "NoteFlipWhenUpsideDown": (
        "舞台上下颠倒时，音符图片是否跟着垂直翻转？",
        "值：0 或 1。\n可作为全局设置；末尾加列号（从0开始）可单独控制该列。\n逐列设置优先于全局设置。",
    ),
    "NoteFlipWhenUpsideDownH": ("倒置时，该列的长条头图是否垂直翻转？", "值：0 或 1。\n这是 NoteFlipWhenUpsideDown 的逐列 H（头图）变体。"),
    "NoteFlipWhenUpsideDownL": ("倒置时，该列的长条身体图是否垂直翻转？", "值：0 或 1。\n这是 NoteFlipWhenUpsideDown 的逐列 L（长条身体）变体。"),
    "NoteFlipWhenUpsideDownT": ("倒置时，该列的尾帽图是否垂直翻转？", "值：0 或 1。\n这是 NoteFlipWhenUpsideDown 的逐列 T（尾帽）变体。"),
    "SeparateScore": (
        "分离舞台时，两边是否分别显示得分反馈？",
        "值：0 或 1。\n与 SplitStages 配合使用；开启后命中反馈按对应舞台显示。",
    ),
    "Hit0": ("Mania 的 Miss 判定使用哪个音效覆盖？", "值：音效文件名或路径。\n这是 Mania 模式下该判定值的 hitsound 覆盖命令。"),
    "Hit50": ("Mania 的 50 判定使用哪个音效覆盖？", "值：音效文件名或路径。\n这是 Mania 模式下该判定值的 hitsound 覆盖命令。"),
    "Hit100": ("Mania 的 100 判定使用哪个音效覆盖？", "值：音效文件名或路径。\n这是 Mania 模式下该判定值的 hitsound 覆盖命令。"),
    "Hit200": ("Mania 的 200 判定使用哪个音效覆盖？", "值：音效文件名或路径。\n这是 Mania 模式下该判定值的 hitsound 覆盖命令。"),
    "Hit300": ("Mania 的 300 判定使用哪个音效覆盖？", "值：音效文件名或路径。\n这是 Mania 模式下该判定值的 hitsound 覆盖命令。"),
    "Hit300g": ("Mania 的 300g（彩300）判定使用哪个音效覆盖？", "值：音效文件名或路径。\n这是 Mania 模式下 MAX／300g 判定值的 hitsound 覆盖命令。"),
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
        "StageHint, LightingN, and LightingL are drawn at this position.\n"
        "Defaults to the same value as LightPosition; editing HitPosition here also updates LightPosition so the judgement line and stage light do not separate.",
    ),
    "LightPosition": (
        "On which height should the stage lights be drawn at?",
        "Value: integer.\nDefault: 413.\nThis is only for StageLight.\nChanging LightPosition leaves HitPosition unchanged.",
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
        "Value: RGB.\nDefault: 55,255,255.\nColumn specific (StageLight). # starts at 1.\n"
        "Why is the fourth field always saved as 255? osu! stable reads only RGB and does not use the fourth field for opacity; lazer reads and applies that alpha. "
        "Keeping it at 255 makes the rendered lighting consistent between both clients and avoids dimming it twice in lazer. This setting controls colour only.\n"
        "To adjust stage-light opacity, use Tweaks → Stage light. The tool bakes the opacity into the StageLight texture.",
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
    "ColumnRight": ("Up to which point can columns be drawn?", "Value: number.\nDefault: 19.\nThis is the right boundary up to which the columns can extend."),
    "LightFramePerSecond": ("How many frames per second should the stage light animation use?", "Value: number.\nControls the frame rate of the stage light animation in osu!mania."),
    "StageLeft": ("Which image is used for the left stage border?", "Value: text (path or filename prefix).\nThis is the left stage foreground border."),
    "StageRight": ("Which image is used for the right stage border?", "Value: text (path or filename prefix).\nThis is the right stage foreground border."),
    "StageBottom": ("Which image is used as the bottom stage decoration?", "Value: text (path or filename prefix).\nThis is the decoration drawn at the bottom of the stage."),
    "WarningArrow": ("Which image is used for the warning arrow before play starts?", "Value: text (path or filename prefix).\nThis is the arrow shown as a warning before osu!mania starts."),
    "ColourColumnLine": ("What colour should the lines separating columns use?", "Value: RGB(a).\nDefault: 255,255,255,255.\nThe optional fourth value controls opacity."),
    "ColourKeyWarning": ("What colour should the key binding reminders use?", "Value: RGB.\nDefault: 0,0,0.\nThis is the colour of the keybinding hints before the game starts."),
    "ColourBreak": ("What colour should the combo counter use after a combo break?", "Value: RGB.\nDefault: 255,0,0.\nThe combo numbers use this colour when the combo is broken."),
    "KeyFlipWhenUpsideDown": ("Should key images be flipped vertically when the stage is upside down?", "Value: 0 or 1.\nWorks globally; append a zero-based column index to override one column.\nThe per-column value takes precedence over the global value."),
    "NoteFlipWhenUpsideDown": ("Should note images be flipped vertically when the stage is upside down?", "Value: 0 or 1.\nWorks globally; append a zero-based column index to override one column.\nThe per-column value takes precedence over the global value."),
    "NoteFlipWhenUpsideDownH": ("Should this column's hold head image be flipped when upside down?", "Value: 0 or 1.\nPer-column H (head) variant of NoteFlipWhenUpsideDown."),
    "NoteFlipWhenUpsideDownL": ("Should this column's hold body image be flipped when upside down?", "Value: 0 or 1.\nPer-column L (hold body) variant of NoteFlipWhenUpsideDown."),
    "NoteFlipWhenUpsideDownT": ("Should this column's hold tail image be flipped when upside down?", "Value: 0 or 1.\nPer-column T (tail) variant of NoteFlipWhenUpsideDown."),
    "SeparateScore": ("Should score feedback be shown separately for each stage when stages are split?", "Value: 0 or 1.\nUsed with SplitStages; hit feedback is shown for the corresponding stage."),
    "Hit0": ("Which hitsound override should play for a mania miss?", "Value: sound filename or path.\nMania hitsound override for this judgement value."),
    "Hit50": ("Which hitsound override should play for a mania 50?", "Value: sound filename or path.\nMania hitsound override for this judgement value."),
    "Hit100": ("Which hitsound override should play for a mania 100?", "Value: sound filename or path.\nMania hitsound override for this judgement value."),
    "Hit200": ("Which hitsound override should play for a mania 200?", "Value: sound filename or path.\nMania hitsound override for this judgement value."),
    "Hit300": ("Which hitsound override should play for a mania 300?", "Value: sound filename or path.\nMania hitsound override for this judgement value."),
    "Hit300g": ("Which hitsound override should play for a mania 300g (MAX)?", "Value: sound filename or path.\nMania hitsound override for the MAX / 300g judgement."),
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
