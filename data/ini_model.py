"""skin.ini 的结构化模型：解析、保格式回写、按区块访问。

与旧版正则方案的区别：
- 注释、空行、无法识别的行都原样保留（Entry.raw）；
- 只有被 set() 改过的行才重新生成，其余行逐字节回写；
- 支持多个同名区块（[Mania] 每个键数一个）。

移植自 OsuSkinMaker 的 skin_ini.py（MIT），增加 raw 保格式逻辑。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Entry:
    """区块里的一行：命令、注释或空行。"""

    key: str = ""
    value: str = ""
    raw: str = ""            # 原始行文本；未修改时原样回写
    indent: str = ""         # 原行前导空白，改字段时保留缩进
    is_comment: bool = False
    dirty: bool = False      # set()/set_comment() 改过 -> 序列化时按 key/value/comment 重新生成
    comment: str = ""        # 行尾 // 后面的备注文字（不含 //）
    has_comment: bool = False  # 原行/已写行是否有行尾 //；空备注写成 " //"

    def text(self) -> str:
        if self.dirty:
            line = "%s%s: %s" % (self.indent, self.key, self.value) if self.key else self.value
            if self.has_comment:
                line += " //" + ((" " + self.comment) if self.comment else "")
            return line
        return self.raw


@dataclass
class Section:
    name: str
    entries: list = field(default_factory=list)

    def get(self, key: str) -> Optional[str]:
        low = key.lower()
        for e in self.entries:
            if not e.is_comment and e.key.lower() == low:
                return e.value
        return None

    def set(self, key: str, value: str) -> None:
        low = key.lower()
        for e in self.entries:
            if not e.is_comment and e.key.lower() == low:
                e.value = str(value)
                e.dirty = True
                return
        self.entries.append(Entry(key=key, value=str(value), dirty=True))

    def get_comment(self, key: str) -> str:
        low = key.lower()
        for e in self.entries:
            if not e.is_comment and e.key.lower() == low:
                return e.comment
        return ""

    def set_comment(self, key: str, comment: str) -> bool:
        """设置一行末尾的 // 备注；即使备注为空也保留 // 标记（表示用户明确清空过）。"""
        low = key.lower()
        for e in self.entries:
            if not e.is_comment and e.key.lower() == low:
                cm = str(comment or "").replace("\r", " ").replace("\n", " ").strip()
                if e.comment != cm or not e.has_comment:
                    e.comment = cm
                    e.has_comment = True
                    e.dirty = True
                return True
        return False

    def keys(self) -> list:
        return [e.key for e in self.entries if not e.is_comment]

    def remove(self, key: str) -> bool:
        low = key.lower()
        for i, e in enumerate(self.entries):
            if not e.is_comment and e.key.lower() == low:
                del self.entries[i]
                return True
        return False


@dataclass
class SkinIni:
    sections: list = field(default_factory=list)
    preamble: list = field(default_factory=list)   # 第一个 [区块] 之前的原始行
    bom: bool = False
    crlf: bool = False

    # -- 解析 --------------------------------------------------------------
    @classmethod
    def parse(cls, text: str) -> "SkinIni":
        ini = cls()
        current: Optional[Section] = None
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                if current is not None:
                    current.entries.append(Entry(is_comment=True, raw=raw))
                else:
                    ini.preamble.append(raw)
                continue
            if line.startswith("[") and line.endswith("]"):
                current = Section(name=line[1:-1].strip())
                ini.sections.append(current)
            elif line.startswith("//") or line.startswith("#"):
                if current is not None:
                    current.entries.append(Entry(is_comment=True, raw=raw))
                else:
                    ini.preamble.append(raw)
            elif ":" in line:
                key, _, rest = line.partition(":")
                value_part, sep, comment = rest.partition("//")
                value = value_part.strip()
                if current is not None:
                    indent = raw[:len(raw) - len(raw.lstrip())]
                    current.entries.append(
                        Entry(key=key.strip(), value=value, raw=raw, indent=indent,
                              comment=comment.strip() if sep else "", has_comment=bool(sep)))
                else:
                    ini.preamble.append(raw)
            else:
                if current is not None:
                    current.entries.append(Entry(is_comment=True, raw=raw))
                else:
                    ini.preamble.append(raw)
        return ini

    @classmethod
    def load(cls, path: str) -> "SkinIni":
        data = open(path, "rb").read()
        bom = data.startswith(b"\xef\xbb\xbf")
        text = data.decode("utf-8-sig" if bom else "utf-8", errors="replace")
        crlf = "\r\n" in text
        ini = cls.parse(text.replace("\r\n", "\n"))
        ini.bom = bom
        ini.crlf = crlf
        return ini

    # -- 序列化 ------------------------------------------------------------
    def serialize(self) -> str:
        lines = list(self.preamble)
        for sec in self.sections:
            lines.append("[%s]" % sec.name)
            for e in sec.entries:
                lines.append(e.text())
        return "\n".join(lines) + "\n"

    def save(self, path: str) -> None:
        text = self.serialize()
        if self.crlf:
            text = text.replace("\n", "\r\n")
        data = text.encode("utf-8")
        if self.bom:
            data = b"\xef\xbb\xbf" + data
        import os
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)

    # -- 便捷访问 ----------------------------------------------------------
    def section(self, name: str) -> Optional[Section]:
        low = name.lower()
        for sec in self.sections:
            if sec.name.lower() == low:
                return sec
        return None

    def sections_named(self, name: str) -> list:
        low = name.lower()
        return [s for s in self.sections if s.name.lower() == low]

    def get(self, section: str, key: str, default: Optional[str] = None) -> Optional[str]:
        sec = self.section(section)
        if sec is None:
            return default
        v = sec.get(key)
        return default if v is None else v

    def set(self, section: str, key: str, value: str) -> None:
        sec = self.section(section)
        if sec is None:
            sec = Section(name=section)
            self.sections.append(sec)
        sec.set(key, value)

    # -- mania -------------------------------------------------------------
    def mania_sections(self) -> list:
        return self.sections_named("Mania")

    def mania_for(self, keys: int) -> Optional[Section]:
        for sec in self.mania_sections():
            if (sec.get("Keys") or "").strip() == str(keys):
                return sec
        return None

    def key_counts(self) -> list:
        out = []
        for sec in self.mania_sections():
            k = (sec.get("Keys") or "").strip()
            if k.isdigit():
                out.append(int(k))
        return out
