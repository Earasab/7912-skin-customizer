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
    "7912 Skin Customizer — 1.5.0b4": "7912 皮肤定制器 — 1.5.0b4",
    "Preset": "预设",
    "Notes": "音符",
    "Note schemes": "Note 方案",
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
    "A preset saves a fixed combination of the current choices from the other tabs: "
    "Note schemes, .ini editor, Score Percent, Selection Mod and Texture tweaks.\n"
    "Click \"New preset\" to save. Applying a preset restores only the categories it "
    "contains; the rest stay unchanged.":
        "预设会保存其他页签当前的固定组合：Note 方案、.ini 编辑器、百分比、选择模组、贴图调整。\n"
        "点「新建预设」保存；应用时只恢复预设包含的类别，其余保持原样。",
    "New preset": "新建预设",
    "full snapshot": "整份快照",
    "— (skip)": "—（跳过）",
    "current root skin.ini": "当前根目录 skin.ini",
    "— no root skin.ini": "— 根目录没有 skin.ini",
    "— none": "— 无",
    "— none stored": "— 未保存",
    "— nothing stored": "— 未保存",
    "— nothing selected": "— 未选择",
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
    "e.g. 1600x1024": "例如 1600x1024",
    "Where the accuracy / percentage icon is placed.":
        "百分比图标的位置：",
    "shown at the top-right corner.": "显示在右上角。",
    "generates a transparent bar so the accuracy digits sit on the mania playfield centre "
    "(not the screen centre), using osu!stable's current resolution and the skin.ini layout.":
        "生成透明长条，让准确率数字落在 mania 面板中轴（不是屏幕中轴）；"
        "按 osu!stable 当前分辨率和 skin.ini 布局计算。",
    "Target keys (middle):": "中间的目标键数：",
    "windowed": "窗口",
    "fullscreen": "全屏",
    "Detected osu! stable: {mode} {w}×{h} ({ratio}).":
        "检测到 osu! stable：{mode} {w}×{h}（{ratio}）。",
    "osu! stable config not found; falling back to 16:9. Check that the program can see osu!.exe and osu!.<user>.cfg.":
        "未找到 osu! stable 配置，暂按 16:9 生成。请确认程序能访问 osu!.exe 和 osu!.<用户名>.cfg。",
    "No {keys}K section in skin.ini; falling back to the built-in centre x=326.":
        "skin.ini 缺少 {keys}K 段，暂按内置中轴 x=326 生成。",
    "Playfield: {keys}K centre x={center:.2f} (extent {left:.1f}–{right:.1f} from skin.ini).":
        "打歌面板：{keys}K 中轴 x={center:.2f}（按 skin.ini 的范围 {left:.1f}–{right:.1f}）。",
    "middle texture to generate: {w}×{h} 1x, {w2}×{h2} @2x.":
        "将生成透明长条：{w}×{h}（1x），{w2}×{h2}（@2x）。",
    "alternative score-percent placement.": "其他百分比位置方案。",
    "Default (top-right)": "默认（右上角）",
    "Middle (wide transparent bar)": "中间（宽透明长条）",
    "Apply Score Percent": "应用百分比",
    # ---- Selection Mod tab ----
    "Which set of mod icons is used on the song-select screen.":
        "选曲界面的模组图标集：",
    "every mod icon includes its full mod-name caption.":
        "每个图标都带名称文字。",
    "compact icons without the name caption.": "只显示紧凑图标，不带名称。",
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
    "Current: %s": "当前：%s",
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
    "The ring judgement line currently only supports the circle note style.\n"
    "Apply LN&Tap- circle first (or switch to a Circle preset).":
        "圆环判定线目前只支持圆球（circle）音符样式。\n"
        "请先应用 LN&Tap- circle（或切到 Circle 预设）。",
    "Could not generate ring textures: %s": "无法生成圆环贴图：%s",
    "Judgement line switched to ring mode.": "判定线已切到圆环模式。",
    "Judgement line switched to ring mode (static fallback).": "判定线已切到圆环模式（使用静态烘焙图兜底）。",
    "Judgement line switched to line mode.": "判定线已切到横线模式。",
    "Note style is not the circle one — judgement line switched back to line mode.":
        "当前音符不是圆球样式——判定线已自动切回横线模式。",
    "Ring textures could not be regenerated — judgement line switched back to line mode: %s":
        "圆环贴图重新生成失败——判定线已自动切回横线模式：%s",

    # ---- judgement line mode frame (circle notes only) ----
    "Circle skin judgement line mode": "球皮的判定线模式切换",
    "Line mode": "横线模式",
    "Ring mode": "圆环模式",
    "Apply mode": "应用该模式",
    "Pending: %s (click Apply mode)": "待应用：%s（点「应用该模式」生效）",
    "Already in %s.": "当前已是%s。",
    "Switch judgement line mode → %s": "切换判定线模式 → %s",

    # ---- unified snapshot / restore log ----
    "Last operation / backup log": "上次操作 / 备份日志",
    "Operation log": "操作日志",
    "last operation / backup log": "上次操作 / 备份日志",
    "Time": "时间",
    "Last operation": "上次操作",
    "Skin root": "皮肤根目录",
    "Backup store": "备份位置",
    "Snapshot": "快照",
    "%d file(s) / %.2f MB — top-level files + Custom/** + state.json":
        "%d 个文件 / %.2f MB — 根目录顶层文件 + Custom/** + state.json",
    "Scope: top-level files of the skin root + Custom/** + state.json. "
    "Read-only Assets, presets and the program folder are not included.":
        "作用域：皮肤根目录顶层文件 + Custom/** + state.json；不含只读素材、预设、程序目录。",
    "The snapshot was taken right before the operation above; restoring = undoing that operation.":
        "快照取自上一步操作之前；恢复 = 精确撤销这次操作。",
    "This backup belongs to another skin folder; it cannot be restored into the current output root.":
        "这份备份来自另一个皮肤目录，不能恢复到当前输出根目录。",
    "WHAT THIS BACKUP RESTORES (snapshot vs. current skin)": "这次备份会还原什么（快照 ↔ 当前皮肤）",
    "overwritten — written back from this backup (%d)": "被覆盖 — 恢复时写回备份版本（%d 个）",
    "deleted — written back from this backup (%d)": "被删除 — 恢复时写回备份版本（%d 个）",
    "new files — moved to quarantine on restore (%d)": "新增文件 — 恢复时移入隔离区（%d 个）",
    "(none)": "（无）",
    "unchanged files: %d (not listed)": "未变化：%d 个文件（不列出）",
    "state.json — also restored with this backup:": "state.json — 也会随这次备份恢复：",
    "state.json — created by this operation (removed on restore):": "state.json — 这次操作新建的状态（恢复时删除）：",
    "state.json: no change": "state.json：未变化",
    "Restore is disabled: the backup belongs to another skin root.": "无法恢复：这份备份属于另一个皮肤根目录。",
    "Restore is disabled: some snapshot copies are missing.": "无法恢复：快照副本缺失。",
    "Snapshot history (newest first)": "快照历史（最新在前）",
    "Restore selected snapshot": "恢复选中快照",
    "Restore snapshot": "恢复快照",
    "History snapshot not found.": "找不到该历史快照。",
    "Pick any step to restore it. Restoring is itself saved as a new step; Undo/Redo can also be done from this list.":
        "选中任意一步即可回到当时状态；恢复操作本身也会记成新的一步，所以也可在这里重做。",
    "History appears after the first change.": "第一次改动后会在这里出现历史。",
    "Restore history snapshot #%s (undo: %s)": "恢复历史快照 #%s（撤销：%s）",
    "Restored selected snapshot.": "已恢复选中的历史快照。",
    "Export .osk…": "导出 .osk…",
    "Export all .osk…": "全部导出 .osk…",
    "Export all presets (.osk) to a folder…": "把全部预设导出为 .osk 到文件夹…",
    "osu! skin": "osu! 皮肤包",
    "Exported %d standalone skin package(s), without the Customizer program.":
        "已导出 %d 个独立皮肤包（不含 Customizer 程序）。",
    "files": "个文件",
    "Warnings:": "提醒：",
    "Exported: %s": "已导出：%s",
    "Overwrite %d existing .osk file(s) in this folder?": "该文件夹中已有 %d 个同名 .osk，要覆盖吗？",
    "Exported %d standalone skin packages.": "已导出 %d 个独立皮肤包。",
    "Hitsounds…": "音效…",
    "Hitsound editor": "Hitsound 音效编辑",
    "Replace WAV / OGG / MP3 hitsounds. Originals are kept once in Custom/orig/hitsounds; every change is snapshot-backed and appears in Operation log.":
        "可替换 WAV / OGG / MP3 打击音效。原件首次替换前备份到 Custom/orig/hitsounds；每次改动都会快照并记入操作日志。",
    "Group": "采样组", "Current file": "当前文件", "Format": "格式", "Size": "大小", "Status": "状态",
    "Replaced": "已替换", "Missing": "缺失", "Original / present": "原有 / 可用",
    "Select a hitsound.": "选择一个音效。", "Replace audio…": "替换音频…", "Restore this hitsound": "还原此音效",
    "Play": "试听", "Stop": "停止", "Restore all hitsounds": "还原全部音效",
    "Key: %s   |   Files: %s": "键名：%s   ｜   文件：%s", "none": "无",
    "Choose replacement audio": "选择替换音频", "Audio files": "音频文件（WAV/OGG/MP3）", "All files": "所有文件",
    "Unsupported audio file.": "不支持的音频文件。", "No audio backend available.": "没有可用的音频播放后端。",
    "Runtime diagnostics (recent non-fatal errors)": "运行诊断（最近的非致命错误）",
    "Refreshing may be incomplete; your applied files are unchanged.": "界面刷新可能不完整；已写入的皮肤文件未受影响。",
    "Some refresh steps failed — see Operation log for details.": "部分刷新步骤失败——详见「操作日志」的运行诊断。",
    "Run skin check": "重新体检", "Export diagnostics…": "导出诊断…", "Skin check": "皮肤体检",
    "Skin check could not run: %s": "皮肤体检无法运行：%s",
    "Skin check passed: %d checks, no errors or warnings.": "皮肤体检通过：%d 类检查，无错误或提醒。",
    "Skin check: %d error(s), %d warning(s) (%d check categories).": "皮肤体检：%d 个错误，%d 个提醒（%d 类检查）。",
    "Error": "错误", "Warning": "提醒",
    "The skin check is read-only. Export diagnostics for a redacted JSON report to share with an AI or for troubleshooting.":
        "体检只读，不改皮肤。遇到问题时点「导出诊断…」生成脱敏 JSON，可发给 AI 或用于排查。",
    "Save diagnostics report": "保存诊断报告", "Skin diagnostics export failed": "导出诊断失败",
    "Diagnostics report": "诊断报告",
    "Diagnostics exported:\n%s\n%.1f KB\n\nKnown personal paths are redacted. Review the JSON before sharing.":
        "诊断已导出：\n%s\n%.1f KB\n\n已脱敏已知的个人路径；分享前请自行检查 JSON 内容。",
    "Diagnostics exported: %s": "诊断已导出：%s",
    "Snapshot integrity check failed (checksum mismatch): %s\nRestore is disabled.":
        "快照校验失败（文件内容与备份记录不一致）：%s\n已停止恢复，未改动皮肤。",
    "Snapshot integrity check failed: %s\nRestore is disabled.":
        "快照校验失败：%s\n已停止恢复，未改动皮肤。",
    "This backup belongs to another skin folder; it cannot be restored here.":
        "这份备份来自另一个皮肤目录，不能在这里恢复。",
    "Current state already matches this snapshot — nothing to restore.":
        "当前状态已经与这份快照一致，无需恢复。",
    "Restore writes back %d file(s), moves %d newly created file(s) to quarantine%s → skin returns to the state before this operation.":
        "恢复会写回 %d 个文件、把 %d 个新增文件移入隔离区%s → 回到这次操作之前的状态。",
    " and state.json": "，并恢复 state.json",
    " and removes the newly created state.json": "，并删除这次操作新建的 state.json",
    "Restoring is itself recorded as the next operation, so clicking Restore again will undo the restore.":
        "恢复本身也会记作下一次操作，所以再点「恢复上次备份」可以撤销这次恢复。",
    "Restore this backup": "恢复这次备份",
    "No backup yet — apply something first (a note style, preset, judgement line mode, tint, texture tweaks…). "
    "The state before that operation will be saved here.":
        "还没有备份：先做一次会修改皮肤的操作（应用音符样式、预设、判定线模式、染色、贴图调整…），"
        "那次操作之前的状态会自动存到这里。",
    "This backup belongs to another skin folder:\n%s\nCurrent output: %s\nIt will not be restored here.":
        "这份备份来自另一个皮肤目录：\n%s\n当前输出：%s\n不会恢复到当前皮肤。",
    "(unknown operation)": "（未知操作）",
    "Restore last backup (undo: %s)": "恢复上次备份（撤销：%s）",
    "Restore last backup (redo: %s)": "恢复上次备份（重做：%s）",
    "Restored last backup: wrote back %d file(s), removed %d newly created file(s)%s.":
        "已恢复上次备份：写回 %d 个文件，删除 %d 个新增文件%s。",
    " and restored state.json": "，并恢复 state.json",
    " and removed the newly created state.json": "，并删除这次操作新建的 state.json",
    "(Click Restore last backup again to undo this restore.)": "（再点一次「恢复上次备份」可撤销这次恢复。）",
    "The backup changed while this log was open — reopening the current log.":
        "窗口打开期间备份已更新——正在重新打开当前日志。",
    "Some snapshot copies are missing (backup/latest/files is incomplete): %s\nRestore is disabled.":
        "快照副本缺失（backup/latest/files 不完整）：%s\n无法恢复。",
    "Snapshot of the state before the last operation. Restore = undo it (and is itself recorded as the next operation).":
        "快照记录的是上次操作之前的状态；恢复 = 撤销它（恢复本身也会被记为下一次操作）。",
    "Snapshots are recorded automatically before every operation that can change the skin.":
        "每次会修改皮肤的操作前，系统都会自动记录快照。",
    # operation labels stored in the snapshot manifest
    "Apply preset: %s": "应用预设：%s",
    "Apply Tap: %s / %s": "应用单点音符：%s / %s",
    "Apply Long: %s / %s": "应用长条音符：%s / %s",
    "Apply notes: %s / %s / %s": "应用音符路径：%s / %s / %s",
    "Apply color: %s": "应用染色：%s",
    "Restore default note path": "还原默认 note 路径",
    "Apply Score Percent: %s": "应用百分比：%s",
    "Apply Selection Mod: %s": "应用选择模组：%s",
    "Apply Hit: %s": "应用 Hit：%s",
    "Restore Hit: %s": "还原 Hit：%s",
    "Apply Layout: %s": "应用布局：%s",
    "Edit skin.ini: %s = %s": "编辑 skin.ini：%s = %s",
    "(removed)": "（删除）",
    "Apply failed": "应用失败",
    "Restore": "恢复",
    "Applied.": "已应用。",
    "Restored last backup.": "已恢复上次备份。",
    "Preset applied: %s": "已应用预设：%s",
    "Skipped: %s": "跳过：%s",
    "backup root": "备份根目录",
    "current output": "当前输出",
    "Customized (applied) — this cell overrides the Notes baseline.": "已自定义（已应用）— 该格覆盖 Notes 基准",
    "Customized; new parameter changes are not applied yet — click Apply all.": "已自定义；新改的参数还没应用 — 点「应用全部」写入",
    # ---- Tweaks v2: Combo / Hit / Custom Note / Judgement line style ----
    "Save preset": "保存预设",
    "Apply all": "应用全部",
    "Restore defaults": "恢复默认",
    "Apply texture tweaks": "应用贴图调整",
    "Restore texture tweaks defaults": "恢复贴图调整默认",
    "Texture tweaks applied.": "贴图调整已应用。",
    "Texture tweaks restored to defaults.": "贴图调整已恢复默认。",
    "Combo": "Combo",
    "Hit": "Hit",
    "Custom Note": "自定义 Note",
    "Four items: Combo, Hit, Custom Note and Judgement line style. The big Apply writes all four in one go; Restore defaults undoes every custom override.":
        "四项：Combo、Hit、自定义 Note、判定线样式。大「应用全部」一次写入四项；大「恢复默认」撤销全部自定义覆盖。",
    "Custom Note: nine cells by note type. Tap/H are generated from scratch (color, width, height, corner radius, opacity); LN bodies keep the currently applied style, recolor it cleanly and only scale width (color, width, opacity).":
        "自定义 Note：按 note 类型分九格。tap/H 从零生成（颜色、宽、高、圆角、透明度）；LN 身体保留当前应用的样式底色，只重新上色并横向缩放（颜色、宽、透明度）。",
    "Tap": "单点 tap",
    "LN head": "长条头 H",
    "LN body": "长条身体 L",
    "Width:": "宽：",
    "Height:": "高：",
    "Corner radius:": "圆角：",
    "Lock aspect (visible W:H)": "锁定宽高比（可见 W:H）",
    "Hint: cells left at their default values are not customized; they follow the current Notes scheme. Changing a previously customized cell back to its default values and clicking Apply all restores that cell.":
        "提示：参数保持默认值的格子不算自定义，沿用 Notes 当前方案；已自定义的格子改回默认值再点「应用全部」会撤销该格覆盖、恢复其 Notes 基准。",
    "Cell: %s — %s": "当前格：%s — %s",
    "Not customized — follows the current Notes scheme.": "未自定义（沿用 Notes 当前方案）",
    "Unsaved changes: will be written for this cell on Apply all.": "参数已修改，点「应用全部」后写入该格",
    "Customized (stored); equals default now — Apply all will drop this cell's override and restore Notes baseline.":
        "已自定义（已存储）；当前参数已回到默认值 — 点「应用全部」将撤销该格覆盖并恢复 Notes 基准。",
    "Line judgement line style": "横线判定线样式",
    "Outline judgement line style": "环形判定线样式",
    "Line style: the default horizontal mania-stage-hint. Outline style: a ring/frame around each column's current tap silhouette (per column; LN heads are not followed). Press Apply all to commit.":
        "横线样式：默认的水平 mania-stage-hint 判定线。环形样式：按每列当前生效的 tap 形状生成圆环或圆角方框（逐列独立；不跟随长条头 H）。设置后点「应用全部」生效。",
    "Pending: %s (click Apply all)": "待应用：%s（点「应用全部」生效）",
    "With the ring judgement line style, you should tick the current skin.ini. Are you sure you want to leave it unticked?":
        "在使用环形判定线方式的情况下，你应该勾选当前 skin.ini，你确定要不勾选吗？",
    # ---- Tweaks v2.1: per-tab Apply (drafts kept in memory, discarded on close); global Restore defaults ----
    "Apply Custom Note": "应用自定义 Note",
    "Apply judgement line style": "应用判定线样式",
    "No changes to apply.": "没有可应用的改动。",
    "Combo applied.": "Combo 已应用。",
    "Hit textures applied.": "Hit 贴图已应用。",
    "Custom Note applied.": "自定义 Note 已应用。",
    "Judgement line style applied.": "判定线样式已应用。",
    "Four items: Combo, Hit, Custom Note and Judgement line style. Each sub-tab has its own Apply: it writes only that tab's settings. Unapplied edits stay in memory while you switch tabs and are discarded when the app closes. Restore defaults (bottom right) resets all four items.":
        "四项：Combo、Hit、自定义 Note、判定线样式。每个子页签各有自己的「应用」：只写入当前页的设置；未应用的改动在切换子页签时留在内存里，关掉程序就丢弃。右下角「恢复默认」会把四项一起恢复默认。",
    "Hint: cells left at their default values are not customized; they follow the current Notes scheme. Changing a previously customized cell back to its default values and clicking Apply restores that cell.":
        "提示：参数保持默认值的格子不算自定义，沿用 Notes 当前方案；已自定义的格子改回默认值再点本页「应用」会撤销该格覆盖、恢复其 Notes 基准。",
    "Line style: the default horizontal mania-stage-hint. Outline style: a ring/frame around each column's current tap silhouette (per column; LN heads are not followed). Click Apply on this tab to commit.":
        "横线样式：默认的水平 mania-stage-hint 判定线。环形样式：按每列当前生效的 tap 形状生成圆环或圆角方框（逐列独立；不跟随长条头 H）。选好后点本页「应用」生效。",
    "Pending: %s (click Apply)": "待应用：%s（点本页「应用」生效）",
    "Unsaved changes: will be written for this cell when you click Apply.": "参数已修改，点本页「应用」后写入该格",
    "Customized (stored); equals default now — Apply will drop this cell's override and restore Notes baseline.":
        "已自定义（已存储）；当前参数已回到默认值 — 点本页「应用」将撤销该格覆盖并恢复 Notes 基准。",
    "Customized; new parameter changes are not applied yet — click Apply.": "已自定义；新改的参数还没应用 — 点本页「应用」写入",
    # ---- Tweaks v2.2: shared bottom Apply / Restore defaults act on current sub-tab only ----
    "Four items: Combo, Hit, Custom Note and Judgement line style. The Apply / Restore defaults buttons at the bottom right act only on the current sub-tab. Unapplied edits stay in memory while you switch tabs and are discarded when the app closes.":
        "四项：Combo、Hit、自定义 Note、判定线样式。右下角的「应用」/「恢复默认」只作用于当前子页签；未应用的改动在切换子页签时留在内存里，关掉程序就丢弃。",
    "Three items: Combo, Hit and Judgement line style. The Apply / Restore defaults buttons at the bottom right act only on the current sub-tab. Unapplied edits stay in memory while you switch tabs and are discarded when the app closes.":
        "三项：Combo、Hit、判定线样式。右下角的「应用」/「恢复默认」只作用于当前子页签；未应用的改动在切换子页签时留在内存里，关掉程序就丢弃。",
    "Five sections in one page: Score Percent, Selection Mod, Judgement line style, Combo and Hit. Scroll vertically when needed; each section has its own Apply buttons. Unapplied edits stay in memory and are discarded when the app closes.":
        "五个板块同在一页：百分比、选择模组、判定线样式、Combo、Hit。放不下时可上下滚动；每个板块都有自己的「应用」按钮。未应用的改动留在内存里，关掉程序就丢弃。",
    "Restore Custom Note defaults": "恢复自定义 Note 默认",
    "Restore judgement line style defaults": "恢复判定线样式默认",
    "Already at defaults.": "已经是默认值。",
    "Combo restored to defaults.": "Combo 已恢复默认。",
    "Hit textures restored to defaults.": "Hit 贴图已恢复默认。",
    "Custom Note restored to defaults.": "自定义 Note 已恢复默认。",
    "Judgement line style restored to defaults.": "判定线样式已恢复默认。",
    # ---- QA fixes: localized statuses / dialogs; ring width validation; ColumnWidth generator ----
    "Output (skin root) changed to: %s": "输出（皮肤根目录）已更改为：%s",
    "Source (assets) folder changed to: %s": "素材来源（assets）文件夹已更改为：%s",
    "Presets folder changed to: %s": "预设文件夹已更改为：%s",
    "Delete preset '%s'?\nThis removes its folder and cover image.": "删除预设“%s”？\n这会删除它的文件夹和封面图。",
    "Layout applied: %s%s": "布局已应用：%s%s",
    "Skin Editor: %s = %s (saved)": "皮肤编辑器：%s = %s（已保存）",
    # ---- dev9: Custom Note moved to the Note designer tab ----
    "Open Note designer": "打开 Note 设计",
    "Could not generate ring textures: invalid or missing ColumnWidth in the %dK section": "无法生成环/框贴图：%dK 段的 ColumnWidth 无效或缺失",
    "Could not generate ring textures: ColumnWidth %s in the %dK section is out of range (must be 1-480)": "无法生成环/框贴图：%dK 段的 ColumnWidth = %s 超出范围（需在 1–480）",
    "ColumnWidth generator — Fixed Lane (per-lane width)": "列宽一键生成 — Fixed Lane（每轨宽度）",
    "ColumnWidth generator — Fixed Playfield (panel total width)": "列宽一键生成 — Fixed Playfield（面板总宽）",
    "Enter the lane width; every key count uses it.": "填每轨宽度；所有键数都使用这个值。",
    "Enter the total width for 1–9K (10–18K uses 2×); 1–3K use 4K's lane width.": "填 1–9K 的面板总宽（10–18K 用 2 倍）；1–3K 沿用 4K 的轨宽。",
    "Generate & Apply": "生成并应用",
    "ColumnWidth generator": "列宽一键生成",
    "Enter a whole number 1–480 for the per-lane width.": "请输入 1–480 的整数作为每轨宽度。",
    "Enter a whole number 4–1600 for the panel total width.": "请输入 4–1600 的整数作为面板总宽。",
    "skin.ini or the 4K section is missing.": "缺少 skin.ini 或 4K 段。",
    "Generate ColumnWidth: %s": "生成列宽：%s",
    "ColumnWidth generator applied (%s): %s%s": "列宽生成已应用（%s）：%s%s",
    # ---- custom Note designer 4-section layout ----
    "Source grid — nine cells (pick a cell to edit)": "素材 — 九格（点格选择要改的内容）",
    "② Shape — geometry and LN base": "② 形状 — 几何与 LN 底型",
    "① Palette — colour, outline and opacity": "① 配色 — 颜色、描边与透明度",
    "Outline (Tap / H; L has none; 0 = off)": "描边（Tap / H；L 不加；0=关）",
    "Width %:": "宽度 %：",
    "LN base (L silhouette master; not outline):": "LN 底型（L 的形状母版，与描边无关）：",
    "Opacity (applies to colour and outline):": "透明度（同时作用于颜色本体与描边）：",
    "Save palette": "保存配色",
    "Save shape": "保存形状",
    "Into:": "存入：",
    "Unchanged — follows the current Notes look.": "未改动 — 跟随当前 Notes 配色与形状。",
    "Draft changed — click “Save palette” or “Save shape” below to save.": "草稿已修改 — 点下方「保存配色」或「保存形状」保存。",
    "Save Tap shape only": "仅保存Tap形状",
    "Save LN shape only": "仅保存LN形状",
    "Store Note H in the LN shape": "将 Note H 保存到 LN 形状中",
    "① Palette": "① 配色",
    "Note body": "Note 本体",
    "Outline": "描边",
    "Opacity": "透明度",
    "0 = off": "0=关",
    "LN base:": "LN 底型：",
    "Existing palette": "已有配色",
    "Edit from an existing palette:": "在已有配色基础上编辑：",
    "Remark": "备注",
    "Remark:": "备注：",
    "Save remark": "保存备注",
    "Same as LightPosition; editing this updates both.": "默认同 LightPosition；改这里它也同步。",
    "Changing this leaves HitPosition unchanged.": "改这里不会改 HitPosition。",
    "Add HitPosition/LightPosition rule remarks": "补充 HitPosition/LightPosition 规则备注",
    "Edit remark for %s": "编辑 %s 的备注",
    "Remark (saved after // in skin.ini; empty clears it)": "备注（写在 skin.ini 的 // 后面；留空即清除）",
    "This parameter has no line in the current [Mania] section yet. Set its value first.": "当前 [Mania] 段还没有这条参数的行；请先设置它的值，再写备注。",
    "Skin Editor: remark saved for %s": "皮肤编辑器：已保存 %s 的备注",
    "Skin Editor: HitPosition = %s; LightPosition follows to %s (saved)": "皮肤编辑器：HitPosition = %s；LightPosition 同步为 %s（已保存）",
    "Six sections on one page: Score Percent, Selection Mod, Judgement line style, Stage light, Combo and Hit. Scroll as needed; each block has its own Apply button and writes only when you click it.": "六个板块同在一页：百分比、选择模组、判定线样式、舞台灯光、Combo、Hit。按需上下滚动；每块点自己的「应用」才会写入皮肤。",
    "Stage light": "舞台灯光",
    "Line judgement line style only. Colour is detected automatically from the currently applied Tap colours (1 / 2 / S; LN H colours are not used). Opacity applies to all columns together. Ring style hides the stage light automatically. Per-column colours stay editable in the .ini editor.": "仅横线判定线样式生效。颜色自动取自当前已应用的 Tap 配色（1 / 2 / S，不取 LN 的 H 颜色）；透明度所有轨道共用。环形样式会自动隐藏舞台灯光。逐列颜色仍可在 .ini 编辑器里改。",
    "Tap colours:": "Tap 颜色：",
    "Current: ring judgement line — stage light hidden automatically (opacity 0%)": "当前：环形判定线 — 舞台灯光自动隐藏（透明度 0%）",
    "Current: line judgement line — stage light active": "当前：横线判定线 — 舞台灯光生效",
    "No applied Tap palette was found. Apply a note palette first.": "没有找到当前已应用的 Tap 配色。请先在 Note 方案里应用一套配色。",
    "Apply stage light": "应用舞台灯光",
    "Stage light applied: ring judgement line hides it automatically (opacity 0%).": "已应用舞台灯光：环形判定线自动隐藏（透明度 0%）。",
    "Stage light applied: Tap colours, opacity %d%%.": "已应用舞台灯光：按 Tap 配色，透明度 %d%%。",
    "Set stage light opacity": "设置舞台灯光透明度",
    "Default: Note H is saved to the Tap shape. Tick the box to include H when saving an LN shape.": "默认：Note H 存入 Tap 形状；勾选复选框后保存 LN 形状，Note H 一并存入 LN。",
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


def t_pair(text, *args):
    """Return (english, chinese) for a %-format template — used for snapshot
    operation labels, which are stored bilingually so the backup log always
    follows the CURRENT language even if it was recorded in the other one."""
    en = text
    zh = _ZH.get(text, text)
    if args:
        try:
            en = text % args
        except (TypeError, ValueError):
            en = text
        try:
            zh = zh % args
        except (TypeError, ValueError):
            pass
    return en, zh


def t_pair_lang(text, en_args=(), zh_args=()):
    """Like t_pair but the %-arguments themselves are localized (e.g. mode names)."""
    en = text % tuple(en_args) if en_args else text
    zh = _ZH.get(text, text)
    if zh_args:
        try:
            zh = zh % tuple(zh_args)
        except (TypeError, ValueError):
            pass
    return en, zh
