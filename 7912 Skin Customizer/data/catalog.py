"""皮肤元素目录：查询 osu_skin.db，并把当前皮肤的实际文件对上号。

数据来源：osu-skin-skills 的 osu_skin.db（MIT / 知识库许可），
包含 467 条元素、249 条图片属性、104 条 skin.ini 参数默认值。

对外只暴露三件事：
- Catalog.elements(...)   查元素定义（按模式/分类/类型）
- Catalog.ini_params(...) 查 skin.ini 参数的默认值与合法值
- Catalog.scan(root)      扫描一个皮肤目录，标记每个元素的 存在/缺失/@2x/动画
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

DB_NAME = "osu_skin.db"


@dataclass
class Element:
    id: str
    filename: str
    command: Optional[str]
    section: Optional[str]
    type: str                  # image / audio / skin_ini
    category: str
    subcategory: str
    description: str
    notes: str = ""
    client: str = "both"       # both / stable / lazer
    # 图片属性（image_details）
    blend_mode: str = ""
    origin: str = ""
    suggested_size: str = ""
    hd_supported: bool = False
    beatmap_skinnable: bool = False
    # 扫描结果
    path: Optional[str] = None
    has_2x: bool = False
    frames: int = 0

    @property
    def exists(self) -> bool:
        return self.path is not None


@dataclass
class IniParam:
    key: str
    value_type: str
    default: str
    valid_values: str = ""
    game_mode: str = "all"


@dataclass
class ScanResult:
    root: str
    elements: list = field(default_factory=list)
    index: dict = field(default_factory=dict)   # 小写 basename -> 路径

    @property
    def missing(self) -> list:
        return [e for e in self.elements if not e.exists]

    @property
    def present(self) -> list:
        return [e for e in self.elements if e.exists]


class Catalog:
    def __init__(self, db_path: Optional[str] = None):
        here = os.path.dirname(os.path.abspath(__file__))
        self.db_path = db_path or os.path.join(here, DB_NAME)
        self._con = None

    # -- 数据库 ------------------------------------------------------------
    @property
    def con(self) -> sqlite3.Connection:
        if self._con is None:
            db_uri = Path(self.db_path).resolve().as_uri() + "?mode=ro"
            self._con = sqlite3.connect(db_uri, uri=True)
            self._con.row_factory = sqlite3.Row
        return self._con

    def close(self) -> None:
        if self._con is not None:
            self._con.close()
            self._con = None

    # -- 元素 --------------------------------------------------------------
    def elements(self, mode: Optional[str] = None, types: Optional[tuple] = None) -> list:
        sql = ["select e.*, i.blend_mode, i.origin, i.suggested_size, i.hd_supported,",
               "       i.beatmap_skinnable",
               "  from elements e left join image_details i on i.element_id = e.id"]
        where, args = [], []
        if mode:
            where.append("lower(e.category) like ?")
            args.append("%" + mode.lower() + "%")
        if types:
            where.append("e.type in (%s)" % ",".join("?" * len(types)))
            args.extend(types)
        if where:
            sql.append(" where " + " and ".join(where))
        sql.append(" order by e.category, e.subcategory, e.id")
        out = []
        for r in self.con.execute(" ".join(sql), args):
            out.append(Element(
                id=r["id"],
                filename=r["filename"] or "",
                command=r["command"],
                section=r["section"],
                type=r["type"],
                category=r["category"],
                subcategory=r["subcategory"] or "",
                description=r["description"] or "",
                notes=r["notes"] or "",
                client=r["client"] or "both",
                blend_mode=r["blend_mode"] or "",
                origin=r["origin"] or "",
                suggested_size=r["suggested_size"] or "",
                hd_supported=bool(r["hd_supported"]),
                beatmap_skinnable=bool(r["beatmap_skinnable"]),
            ))
        return out

    def element(self, element_id: str) -> Optional[Element]:
        for e in self.elements():
            if e.id == element_id:
                return e
        return None

    def categories(self, mode: Optional[str] = None) -> list:
        sql = "select distinct category from elements"
        args = []
        if mode:
            sql += " where lower(category) like ?"
            args.append("%" + mode.lower() + "%")
        return [r[0] for r in self.con.execute(sql + " order by category", args)]

    # -- skin.ini 参数 ------------------------------------------------------
    def ini_params(self, game_mode: Optional[str] = None) -> list:
        sql = "select * from skin_ini_details"
        args = []
        if game_mode:
            sql += " where game_mode in ('all', ?)"
            args.append(game_mode)
        return [IniParam(key=r["element_id"], value_type=r["value_type"],
                         default=r["default_value"] or "",
                         valid_values=r["valid_values"] or "",
                         game_mode=r["game_mode"] or "all")
                for r in self.con.execute(sql + " order by element_id", args)]

    def default_for(self, key: str) -> Optional[str]:
        for p in self.ini_params():
            if p.key.lower() == key.lower():
                return p.default
        return None

    # -- 扫描皮肤 ----------------------------------------------------------
    def scan(self, root: str, mode: Optional[str] = None) -> ScanResult:
        index = {}
        hd_bases = set()
        skip_dirs = {".git", "__pycache__", "backup", "presets", "7912 skin customizer"}
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in sorted(dirnames) if d.lower() not in skip_dirs]
            for fn in sorted(filenames):
                low = fn.lower()
                if not low.endswith(".png"):
                    continue
                base = low[:-4]
                path = os.path.join(dirpath, fn)
                if base.endswith("@2x"):
                    stem_no2x = base[:-3]
                    hd_bases.add(stem_no2x)
                    index.setdefault(base, path)
                    index.setdefault(stem_no2x, path)
                    stem = stem_no2x.rsplit("-", 1)
                    if len(stem) == 2 and stem[1].isdigit():
                        hd_bases.add(stem[0])
                        index.setdefault(stem[0], path)
                else:
                    index.setdefault(base, path)
                    stem = base.rsplit("-", 1)
                    if len(stem) == 2 and stem[1].isdigit():
                        index.setdefault(stem[0], path)

        elements = self.elements(mode=mode, types=("image",))
        for el in elements:
            base = os.path.splitext(el.filename)[0].lower() if el.filename else el.id.lower()
            path = index.get(base)
            if path:
                el.path = path
                el.has_2x = base in hd_bases
                el.frames = sum(1 for k in index
                                if k.startswith(base + "-") and k[len(base) + 1:].isdigit())
        result = ScanResult(root=root, elements=elements, index=index)
        return result
