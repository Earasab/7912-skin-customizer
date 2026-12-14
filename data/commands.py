"""skin.ini 参数 schema：每个字段的类型、默认值、中文说明。

移植自 OsuSkinMaker 的 skin_ini.py（MIT），并把 4K 的列色规则改成本皮肤
的做法：第 1、2 列白（note1），第 3、4 列蓝（note2），即 1,1,2,2。

用途：
- 参数面板据此生成控件（int / number / bool / rgb / rgba / list / choice / text）；
- 写 ini 时据此决定默认值；
- 元素目录据此显示"这个字段影响什么"。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Command:
    key: str
    type: str                 # text / int / number / bool / rgb / rgba / list / choice / keys
    label: str                # 中文名
    default: str = ""
    choices: tuple = ()       # choice 类型的选项说明
    help: str = ""


GENERAL_COMMANDS = [
    Command("Name", "text", "皮肤名称"),
    Command("Author", "text", "作者"),
    Command("Version", "text", "皮肤版本", "latest", help="1.0 / 2.x / latest"),
    Command("AnimationFramerate", "int", "动画帧率", "-1", help="-1 = 一秒放完全部帧"),
    Command("ComboBurstRandom", "bool", "连击图随机顺序", "0"),
    Command("CursorExpand", "bool", "光标点击放大", "1"),
    Command("CursorRotate", "bool", "光标旋转", "1"),
    Command("LayeredHitSounds", "bool", "叠加打击音", "1"),
]

COLOUR_COMMANDS = [
    Command("Combo1", "rgb", "连击色 1", "255,192,0"),
    Command("Combo2", "rgb", "连击色 2", "0,202,0"),
    Command("Combo3", "rgb", "连击色 3", "18,124,255"),
    Command("Combo4", "rgb", "连击色 4", "242,24,57"),
    Command("SongSelectActiveText", "rgb", "选中曲目文字色", "0,0,0"),
    Command("SongSelectInactiveText", "rgb", "未选曲目文字色", "255,255,255"),
]

FONT_COMMANDS = [
    Command("ComboPrefix", "text", "连击数字前缀", "score"),
    Command("ComboOverlap", "int", "连击数字重叠", "0"),
    Command("ScorePrefix", "text", "分数数字前缀", "score"),
    Command("ScoreOverlap", "int", "分数数字重叠", "0"),
]

# ---- [Mania] 区块字段 -------------------------------------------------------
MANIA_COMMANDS = [
    Command("Keys", "keys", "键数", "4"),
    Command("ColumnStart", "number", "左列起点", "136",
            help="第一列左缘距舞台左缘的距离（480 高坐标系）"),
    Command("ColumnWidth", "list", "每列宽度", "30", help="逗号分隔，可每列不同"),
    Command("ColumnSpacing", "list", "列间距", "0"),
    Command("ColumnLineWidth", "list", "列分隔线宽", "2"),
    Command("HitPosition", "int", "判定线高度", "402", help="0=顶，480=底"),
    Command("LightPosition", "int", "灯光高度", "413", help="一般略低于判定线"),
    Command("LightFramePerSecond", "int", "灯光动画帧率", ""),
    Command("ScorePosition", "int", "判定提示高度", "300", help="hitburst 的垂直位置"),
    Command("ComboPosition", "int", "连击计数高度", "111"),
    Command("BarlineHeight", "number", "小节线厚度", "1.2"),
    Command("ColourBarline", "rgb", "小节线颜色", "255,255,255"),
    Command("JudgementLine", "bool", "显示判定线", "1"),
    Command("ColourJudgementLine", "rgb", "判定线颜色", "255,255,255"),
    Command("ColourColumnLine", "rgba", "列分隔线颜色", "255,255,255,255"),
    Command("ColourHold", "rgba", "长条身体着色", "255,255,255,255"),
    Command("ColourBreak", "rgba", "休息段音符着色", "255,255,255,255"),
    Command("ColourKeyWarning", "rgb", "按键警告颜色", "255,255,255"),
    Command("SpecialStyle", "choice", "特殊样式", "0", ("0=无", "1=左/外", "2=右/内")),
    Command("ComboBurstStyle", "choice", "连击图位置", "1", ("0=左", "1=右", "2=两侧")),
    Command("SplitStages", "bool", "分离为两个舞台", "0"),
    Command("StageSeparation", "number", "舞台间距", "40"),
    Command("SeparateScore", "bool", "判定只显示在对应舞台", "1"),
    Command("KeysUnderNotes", "bool", "按键被音符覆盖", "0"),
    Command("UpsideDown", "bool", "始终倒置", "0"),
    Command("KeyFlipWhenUpsideDown", "bool", "倒置时翻转按键", "1"),
    Command("NoteFlipWhenUpsideDown", "bool", "倒置时翻转音符", "1"),
    Command("NoteBodyStyle", "choice", "长条身体样式", "1",
            ("0=拉伸", "1=从顶", "2=从底")),
    Command("WidthForNoteHeightScale", "number", "音符高度缩放基准宽", ""),
    Command("StageLeft", "text", "左舞台贴图", "", help="mania-stage-left"),
    Command("StageRight", "text", "右舞台贴图", "", help="mania-stage-right"),
    Command("StageBottom", "text", "底部舞台贴图", "", help="mania-stage-bottom"),
    Command("StageHint", "text", "判定线贴图", "", help="mania-stage-hint"),
    Command("StageLight", "text", "舞台灯光贴图", "", help="mania-stage-light"),
    Command("LightingN", "text", "单点灯光贴图", "", help="lightingN"),
    Command("LightingL", "text", "长条灯光贴图", "", help="lightingL"),
    Command("LightingNWidth", "number", "单点灯光宽度", ""),
    Command("LightingLWidth", "number", "长条灯光宽度", ""),
    Command("WarningArrow", "text", "警告箭头贴图", ""),
]

# 每列字段。Colour / ColourLight 从 1 起，NoteImage / KeyImage 从 0 起。
MANIA_COLUMN_COMMANDS = [
    Command("Colour{n1}", "rgba", "第{n1}列轨道颜色", "0,0,0,255"),
    Command("ColourLight{n1}", "rgb", "第{n1}列灯光颜色", "55,255,255"),
    Command("KeyImage{n0}", "text", "第{n1}列未按按键图"),
    Command("KeyImage{n0}D", "text", "第{n1}列按下按键图"),
    Command("NoteImage{n0}", "text", "第{n1}列音符图"),
    Command("NoteImage{n0}H", "text", "第{n1}列长条头图"),
    Command("NoteImage{n0}L", "text", "第{n1}列长条身图"),
    Command("NoteImage{n0}T", "text", "第{n1}列长条尾图"),
]

# 列 -> 用哪张 note 图（1 / 2 / S）。
# 本皮肤 4K 是「白白蓝蓝」，其余键数沿用 osu 的对称默认。
NOTE_LAYOUT = {
    1: ["1"],
    2: ["1", "1"],
    3: ["1", "S", "1"],
    4: ["1", "1", "2", "2"],
    5: ["1", "2", "S", "2", "1"],
    6: ["1", "2", "1", "1", "2", "1"],
    7: ["1", "2", "1", "S", "1", "2", "1"],
    8: ["1", "2", "1", "2", "2", "1", "2", "1"],
    9: ["1", "2", "1", "2", "S", "2", "1", "2", "1"],
    10: ["1", "2", "1", "2", "1", "1", "2", "1", "2", "1"],
    11: ["1", "2", "1", "2", "1", "S", "1", "2", "1", "2", "1"],
    12: ["1", "2", "1", "2", "1", "2", "2", "1", "2", "1", "2", "1"],
    13: ["1", "2", "1", "2", "1", "2", "S", "2", "1", "2", "1", "2", "1"],
    14: ["1", "2", "1", "2", "1", "2", "1", "1", "2", "1", "2", "1", "2", "1"],
    15: ["1", "2", "1", "2", "1", "2", "1", "S", "1", "2", "1", "2", "1", "2", "1"],
    16: ["1", "2", "1", "2", "1", "2", "1", "2", "2", "1", "2", "1", "2", "1", "2", "1"],
    17: ["1", "2", "1", "2", "1", "2", "1", "2", "S", "2", "1", "2", "1", "2", "1", "2", "1"],
    18: ["1", "2", "1", "2", "1", "2", "1", "2", "1", "1", "2", "1", "2", "1", "2", "1", "2", "1"],
}

NOTE_FILE = {"1": "mania-note1", "2": "mania-note2", "S": "mania-noteS"}


def note_color(keys: int, column: int) -> str:
    """某键数、某列用哪张 note 图（'1' / '2' / 'S'）。"""
    row = NOTE_LAYOUT.get(keys) or NOTE_LAYOUT[4]
    if column < 0 or column >= len(row):
        return "1"
    return row[column]


def mania_column_commands(keys: int) -> list:
    """展开某个键数的全部每列字段。"""
    out = []
    for cmd in MANIA_COLUMN_COMMANDS:
        for i in range(keys):
            out.append(Command(
                key=cmd.key.format(n0=i, n1=i + 1),
                type=cmd.type,
                label=cmd.label.format(n1=i + 1),
                default=cmd.default,
                choices=cmd.choices,
                help=cmd.help,
            ))
    return out


def mania_commands(keys: int) -> list:
    return list(MANIA_COMMANDS) + mania_column_commands(keys)


SCHEMA_BY_SECTION = {
    "General": GENERAL_COMMANDS,
    "Colours": COLOUR_COMMANDS,
    "Fonts": FONT_COMMANDS,
}
