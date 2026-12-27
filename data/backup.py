# -*- coding: utf-8 -*-
"""统一单槽快照（Plan A）：上一次操作前的“可写皮肤状态”整份快照。

设计
====
* 作用域（“可写皮肤状态”）：
    - 皮肤根目录下的**所有顶层文件**（skin.ini、tweaks.json、combo/hit/score-percent/
      selection-mod 等图……）；
    - 可写目录 ``Custom/**``（派生贴图：notes 染色、Combo/Hit 的 orig 出厂快照、
      动态生成的 JudgementLine 圆环贴图等）；
    - 上一开发版位置 ``Assets/Custom/**``（仅兼容旧快照，启动迁移后不存在）；
    - 程序目录的 ``state.json``（单独作为 state 副本存入快照）。
  不含：只读素材（Assets/Notes、score-percent、selection-mod、Assets/JudgementLine 等）、
  预设目录、settings.json、程序本体。
* 目录布局（``<程序目录>/backup/latest``）::

      latest/manifest.json     元数据：tag / label / time / root / files{rel:{size,sha256}} / state
      latest/files/<rel>       操作前的文件副本（保持相对路径）
      latest/state.json        操作前的 state.json 副本（若存在）

* 流程：``capture()`` 先写 ``backup/.pending``（不覆盖旧 latest）→ 执行操作 →
  ``commit()`` 比较 pending 与当前状态：没有变化就丢弃 pending（旧 latest 保留）；
  有变化就把 pending 提升为 latest。
* ``restore()`` 按 manifest 精确还原：写回快照里的全部文件、把快照之后新增的作用域文件
  移到 ``backup/restored-extras/<时间戳>/`` 隔离保留、恢复 state.json。因此“日志里写什么要
  还原，恢复就真的还原什么”，同时不会直接删掉用户后来放进皮肤目录的文件。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import time

LATEST = "latest"
PENDING = ".pending"
HISTORY = "history"
HISTORY_LIMIT = 30
MANIFEST = "manifest.json"
FILES_DIR = "files"
STATE_COPY = "state.json"

# 皮肤根下会被本程序写入/删除的目录（相对路径，posix 风格）。
# 第一个 Custom/ 是当前可写区（空目录保留）；第二个 Assets/Custom/ 是上一开发版位置（仅旧快照兼容）。
RUNTIME_SUBDIRS = ("Custom", "Assets/Custom")


def same_root(a, b):
    if not a or not b:
        return False
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _copy_with_hash(src, dst):
    """Copy bytes once, hashing the same stream as they are written."""
    h = hashlib.sha256()
    size = 0
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        for chunk in iter(lambda: fi.read(1 << 16), b""):
            fo.write(chunk)
            h.update(chunk)
            size += len(chunk)
    shutil.copystat(src, dst)
    return {"size": size, "sha256": h.hexdigest()}


def iter_scope(root):
    """返回作用域内所有文件的相对路径（posix），排序稳定。"""
    out = []
    if not os.path.isdir(root):
        return out
    for ent in sorted(os.scandir(root), key=lambda e: e.name):
        try:
            if ent.is_file():
                out.append(ent.name)
        except OSError:
            pass
    for sub in RUNTIME_SUBDIRS:
        base = os.path.join(root, *sub.split("/"))
        if not os.path.isdir(base):
            continue
        for dp, dn, fns in os.walk(base):
            dn.sort()
            for fn in sorted(fns):
                p = os.path.join(dp, fn)
                if os.path.isfile(p):
                    out.append(os.path.relpath(p, root).replace(os.sep, "/"))
    return sorted(set(out))


def _scan(root):
    """{rel: {"size": bytes, "sha256": hex}}，结构需与 manifest["files"] 一致才能直接比较。"""
    out = {}
    for rel in iter_scope(root):
        p = os.path.join(root, *rel.split("/"))
        try:
            out[rel] = {"size": os.path.getsize(p), "sha256": _sha256(p)}
        except OSError:
            pass
    return out


def _read_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _corrupt_copies(src_dir, manifest):
    """Copies that exist but no longer match the size/SHA-256 recorded at capture."""
    bad = []
    fdir = os.path.join(src_dir, FILES_DIR)
    for rel, meta in sorted((manifest.get("files") or {}).items()):
        p = os.path.join(fdir, *rel.split("/"))
        if not os.path.isfile(p):
            continue
        try:
            if os.path.getsize(p) != meta.get("size") or _sha256(p) != meta.get("sha256"):
                bad.append(rel)
        except OSError:
            bad.append(rel)
    sm = manifest.get("state") or {}
    if sm.get("exists"):
        p = os.path.join(src_dir, STATE_COPY)
        if os.path.isfile(p):
            try:
                if os.path.getsize(p) != sm.get("size") or _sha256(p) != sm.get("sha256"):
                    bad.append(STATE_COPY)
            except OSError:
                bad.append(STATE_COPY)
    return sorted(bad)


def _fmt_size(n):
    try:
        return "{:,} B".format(int(n))
    except Exception:
        return str(n)


def _fmt_val(v):
    try:
        return json.dumps(v, ensure_ascii=False)
    except Exception:
        return repr(v)


def _copy_replace(src, dst):
    """同目录临时文件 + os.replace：替换 dst 本身（不会写穿符号链接目标）、避免半写。"""
    parent = os.path.dirname(dst)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = dst + ".restore-tmp"
    try:
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)
    finally:
        if os.path.isfile(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


class SnapshotStore:
    """单槽快照存储（backup/latest + backup/.pending）。线程/并发不在考虑内（单实例桌面程序）。"""

    def __init__(self, backup_base, state_path=None):
        self.backup_base = backup_base
        self.latest_dir = os.path.join(backup_base, LATEST)
        self.pending_dir = os.path.join(backup_base, PENDING)
        self.history_dir = os.path.join(backup_base, HISTORY)
        self.history_limit = HISTORY_LIMIT
        self.state_path = state_path

    # ---- 路径 -------------------------------------------------------------- #
    @property
    def files_dir(self):
        """latest 里的文件副本目录（自定义 restore 的 fallback 也读这里）。"""
        return os.path.join(self.latest_dir, FILES_DIR)

    # ---- 生命周期 ---------------------------------------------------------- #
    def clear(self):
        """清掉 latest 与未提交的 pending（切换皮肤根目录时调用）。"""
        for d in (self.latest_dir, self.pending_dir, self.history_dir):
            if os.path.isdir(d):
                shutil.rmtree(d, ignore_errors=True)

    def abort(self):
        """放弃未提交的 pending（旧 latest 不受影响）。"""
        if os.path.isdir(self.pending_dir):
            shutil.rmtree(self.pending_dir, ignore_errors=True)

    def load(self):
        """读取 latest manifest（没有则 None）。"""
        m = _read_json(os.path.join(self.latest_dir, MANIFEST))
        return m if isinstance(m, dict) and isinstance(m.get("files"), dict) else None

    def missing_copies(self, manifest=None, source_dir=None):
        """manifest 列出、但快照 files 里缺失的副本（备份损坏/被手删时）。"""
        m = manifest or self.load()
        if not m:
            return []
        fdir = os.path.join(source_dir or self.latest_dir, FILES_DIR)
        missing = [rel for rel in (m.get("files") or {})
                   if not os.path.isfile(os.path.join(fdir, *rel.split("/")))]
        if (m.get("state") or {}).get("exists") and not os.path.isfile(os.path.join(self.latest_dir, STATE_COPY)):
            missing.append("state.json")
        return sorted(missing)

    def corrupt_copies(self, manifest=None, source_dir=None):
        """Existing copies whose bytes do not match the manifest checksums."""
        m = manifest or self.load()
        return _corrupt_copies(source_dir or self.latest_dir, m) if m else []

    def _archive_latest(self, manifest):
        """Keep an immutable history entry for latest, sharing file data by hardlink."""
        os.makedirs(self.history_dir, exist_ok=True)
        nums = [int(n) for n in os.listdir(self.history_dir) if n.isdigit()]
        entry_id = "%06d" % ((max(nums) + 1) if nums else 1)
        tmp = os.path.join(self.history_dir, ".tmp-" + entry_id)
        final = os.path.join(self.history_dir, entry_id)
        if os.path.isdir(tmp):
            shutil.rmtree(tmp, ignore_errors=True)
        for dp, _dn, fns in os.walk(self.latest_dir):
            rel_dir = os.path.relpath(dp, self.latest_dir)
            dst_dir = tmp if rel_dir == "." else os.path.join(tmp, rel_dir)
            os.makedirs(dst_dir, exist_ok=True)
            for fn in fns:
                src = os.path.join(dp, fn)
                dst = os.path.join(dst_dir, fn)
                try:
                    os.link(src, dst)
                except OSError:
                    shutil.copy2(src, dst)
        os.replace(tmp, final)
        entries = sorted(n for n in os.listdir(self.history_dir) if n.isdigit())
        while len(entries) > self.history_limit:
            shutil.rmtree(os.path.join(self.history_dir, entries.pop(0)), ignore_errors=True)
        return entry_id

    def history_entries(self):
        """Newest-first list of {id, manifest}; corrupted entries are skipped."""
        if not os.path.isdir(self.history_dir):
            return []
        out = []
        for name in sorted((n for n in os.listdir(self.history_dir) if n.isdigit()), reverse=True):
            d = os.path.join(self.history_dir, name)
            m = _read_json(os.path.join(d, MANIFEST))
            if isinstance(m, dict) and isinstance(m.get("files"), dict):
                out.append({"id": name, "manifest": m})
        return out

    def history_entry(self, entry_id):
        entry_id = str(entry_id or "")
        if not entry_id.isdigit():
            return None
        d = os.path.join(self.history_dir, entry_id)
        m = _read_json(os.path.join(d, MANIFEST))
        if not isinstance(m, dict) or not isinstance(m.get("files"), dict):
            return None
        return {"id": entry_id, "dir": d, "manifest": m}

    def restore_history(self, root, entry_id, state_path=None):
        entry = self.history_entry(entry_id)
        if entry is None:
            raise ValueError("history snapshot not found: %s" % entry_id)
        return self._restore_from(root, entry["dir"], entry["manifest"], state_path)

    def capture(self, root, tag, label, state_path=None, extra=None):
        """把当前状态整份存进 pending（不触碰旧 latest）。返回刚写入的 manifest。"""
        state_path = state_path or self.state_path
        if os.path.isdir(self.pending_dir):
            shutil.rmtree(self.pending_dir)
        files_root = os.path.join(self.pending_dir, FILES_DIR)
        os.makedirs(files_root)
        files = {}
        for rel in iter_scope(root):
            src = os.path.join(root, *rel.split("/"))
            dst = os.path.join(files_root, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            files[rel] = _copy_with_hash(src, dst)
        state_meta = {"exists": False, "size": 0, "sha256": None}
        if state_path and os.path.isfile(state_path):
            meta = _copy_with_hash(state_path, os.path.join(self.pending_dir, STATE_COPY))
            state_meta = {"exists": True, **meta}
        manifest = {
            "version": 1,
            "tag": tag,
            "label": label or tag,
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "root": os.path.abspath(root),
            "state_path": os.path.abspath(state_path) if state_path else None,
            "state": state_meta,
            "files": files,
            "total_bytes": sum(v["size"] for v in files.values()),
        }
        if extra:
            manifest.update(extra)
        with open(os.path.join(self.pending_dir, MANIFEST), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        return manifest

    def state_changed_since(self, manifest):
        """当前 state 文件是否与 manifest 记录的不同。"""
        sp = self.state_path or manifest.get("state_path")
        meta = manifest.get("state") or {}
        if not sp:
            return False
        exists = os.path.isfile(sp)
        if exists != bool(meta.get("exists")):
            return True
        if not exists:
            return False
        return _sha256(sp) != meta.get("sha256")

    def commit(self, root):
        """操作完成后调用：比较 pending 与当前；无变化则丢弃 pending 返回 None；
        有变化则把 pending 换为 latest，返回 manifest。"""
        mp = os.path.join(self.pending_dir, MANIFEST)
        manifest = _read_json(mp)
        if not isinstance(manifest, dict):
            return None
        before = manifest.get("files", {})
        cur = _scan(root)
        if before == cur and not self.state_changed_since(manifest):
            shutil.rmtree(self.pending_dir, ignore_errors=True)
            return None
        if os.path.isdir(self.latest_dir):
            shutil.rmtree(self.latest_dir)
        os.replace(self.pending_dir, self.latest_dir)
        self._archive_latest(manifest)
        return manifest

    # ---- 差异 / 恢复 ------------------------------------------------------- #
    def diff(self, root):
        """比较 latest 快照与当前磁盘：返回日志/门控需要的数据。没有 latest 返回 None。"""
        m = self.load()
        if not m:
            return None
        cur = _scan(root)
        before = m.get("files", {})
        overwritten, deleted, created = [], [], []
        unchanged = 0
        for rel, meta in before.items():
            c = cur.get(rel)
            if c is None:
                deleted.append({"path": rel, "before": meta.get("size", 0)})
            elif c.get("sha256") != meta.get("sha256") or c.get("size") != meta.get("size"):
                overwritten.append({"path": rel, "before": meta.get("size", 0), "after": c.get("size", 0)})
            else:
                unchanged += 1
        for rel, c in cur.items():
            if rel not in before:
                created.append({"path": rel, "after": c.get("size", 0)})
        # state.json：从快照副本 / 当前 state 文件解析，列出变化的键。
        # 注意首次操作时程序目录里还没有 state.json（快照里不存在、操作后才有）。
        state = {"changed": False, "changes": [], "available": False, "created": False}
        sp = self.state_path or m.get("state_path")
        sb = _read_json(os.path.join(self.latest_dir, STATE_COPY))
        snap_has_state = bool((m.get("state") or {}).get("exists")) and sb is not None
        cur_has_state = bool(sp) and os.path.isfile(sp)
        if sp and snap_has_state:
            sa = _read_json(sp, {})
            if not isinstance(sa, dict):
                sa = {}
            keys = sorted(set(sb) | set(sa))
            changes = [{"key": k, "before": sb.get(k), "after": sa.get(k)}
                       for k in keys if sb.get(k) != sa.get(k)]
            state = {"changed": bool(changes), "changes": changes, "available": True}
        elif sp and cur_has_state and not snap_has_state:
            sa = _read_json(sp, {})
            if not isinstance(sa, dict):
                sa = {}
            changes = [{"key": k, "before": None, "after": v} for k, v in sorted(sa.items())]
            state = {"changed": True, "changes": changes, "available": True, "created": True}
        return {
            "overwritten": sorted(overwritten, key=lambda x: x["path"]),
            "deleted": sorted(deleted, key=lambda x: x["path"]),
            "created": sorted(created, key=lambda x: x["path"]),
            "unchanged": unchanged,
            "state": state,
            "empty": not (overwritten or deleted or created or state["changed"]),
        }

    def restore(self, root, state_path=None):
        """按 latest manifest 精确还原到快照状态。返回统计；无快照返回 None。"""
        return self._restore_from(root, self.latest_dir, self.load(), state_path)

    def restore_pending(self, root, state_path=None):
        """把未提交的 pending 捕获写回（大应用/预设批次失败时整批回滚用）。

        不碰旧 latest；调用方应在回滚成功后 abort() 丢弃 pending。
        """
        m = _read_json(os.path.join(self.pending_dir, MANIFEST))
        if not isinstance(m, dict) or not isinstance(m.get("files"), dict):
            return None
        return self._restore_from(root, self.pending_dir, m, state_path)

    def _new_quarantine_dir(self):
        """Create a fresh folder for files that a restore removes from the skin."""
        base = os.path.join(self.backup_base, "restored-extras")
        os.makedirs(base, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        candidate = os.path.join(base, stamp)
        n = 2
        while True:
            try:
                os.makedirs(candidate)
                return candidate
            except FileExistsError:
                candidate = os.path.join(base, "%s-%d" % (stamp, n))
                n += 1

    def _restore_from(self, root, src_dir, m, state_path=None):
        if not m:
            return None
        if not same_root(m.get("root", ""), root):
            raise ValueError("backup belongs to another skin root: %s" % m.get("root", ""))
        before = m.get("files", {})
        fdir = os.path.join(src_dir, FILES_DIR)
        missing = [rel for rel in before
                   if not os.path.isfile(os.path.join(fdir, *rel.split("/")))]
        if (m.get("state") or {}).get("exists") and not os.path.isfile(os.path.join(src_dir, STATE_COPY)):
            missing.append(STATE_COPY)
        corrupt = _corrupt_copies(src_dir, m)
        if missing or corrupt:
            problems = (["missing: " + rel for rel in sorted(missing)]
                        + ["checksum mismatch: " + rel for rel in corrupt])
            raise ValueError("snapshot failed integrity check (%s)" % "; ".join(problems))
        cur = _scan(root)
        written = 0
        for rel, meta in before.items():
            c = cur.get(rel)
            # 只写回被覆盖 / 被删除的文件；未变化的文件保持原样（不改 mtime，也更快）
            if c is not None and c.get("sha256") == meta.get("sha256") and c.get("size") == meta.get("size"):
                continue
            src = os.path.join(fdir, *rel.split("/"))
            dst = os.path.join(root, *rel.split("/"))
            _copy_replace(src, dst)
            written += 1
        removed = 0
        quarantined = []
        quarantine_dir = None
        for rel in cur:
            if rel not in before:
                p = os.path.join(root, *rel.split("/"))
                if not os.path.isfile(p):
                    continue
                if quarantine_dir is None:
                    quarantine_dir = self._new_quarantine_dir()
                dst = os.path.join(quarantine_dir, *rel.split("/"))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.move(p, dst)
                removed += 1
                quarantined.append(rel)
        # 清掉作用域目录里因删除文件留下的空子目录；Custom 这个“家”目录本身保留，
        # 旧位置 Assets/Custom/ 若已空则整个移除。
        for sub in RUNTIME_SUBDIRS:
            base = os.path.join(root, *sub.split("/"))
            if not os.path.isdir(base):
                continue
            for dp, _dn, _fns in os.walk(base, topdown=False):
                if os.path.normcase(os.path.abspath(dp)) == os.path.normcase(os.path.abspath(base)):
                    continue
                try:
                    if not os.listdir(dp):
                        os.rmdir(dp)
                except OSError:
                    pass
            if sub != RUNTIME_SUBDIRS[0]:
                try:
                    if not os.listdir(base):
                        os.rmdir(base)
                except OSError:
                    pass
        # state.json（只在确实有差异时写回/删除）
        state_action = None
        sp = state_path or self.state_path or m.get("state_path")
        meta = m.get("state") or {}
        if sp:
            scopy = os.path.join(src_dir, STATE_COPY)
            if meta.get("exists"):
                if (os.path.isfile(scopy)
                        and (not os.path.isfile(sp) or _sha256(sp) != meta.get("sha256"))):
                    _copy_replace(scopy, sp)
                    state_action = "written"
            elif os.path.isfile(sp):
                os.remove(sp)
                state_action = "removed"
        return {"written": written, "removed": removed,
                "quarantined": quarantined, "quarantine_dir": quarantine_dir,
                "state_restored": state_action is not None, "state_action": state_action,
                "missing": missing}


# --------------------------------------------------------------------------- #
def format_log(manifest, diff, t, backup_dir="", root_ok=True, current_root="", lang=None, missing=None):
    lines = []

    def add(kind, text=""):
        lines.append((kind, text))

    files = manifest.get("files", {})
    total = manifest.get("total_bytes", sum(v.get("size", 0) for v in files.values()))
    add("title", "7912 Skin Customizer · " + t("last operation / backup log"))
    add("sep", "=" * 78)
    add("meta", "%-14s %s" % (t("Time") + ":", manifest.get("time", "")))
    labels = manifest.get("labels") or {}
    op_label = (labels.get(lang) if lang else None) or manifest.get("label") or manifest.get("tag", "")
    add("meta", "%-14s %s" % (t("Last operation") + ":", op_label))
    add("meta", "%-14s %s" % (t("Skin root") + ":", manifest.get("root", "")))
    if backup_dir:
        add("meta", "%-14s %s" % (t("Backup store") + ":", backup_dir))
    add("meta", "%-14s %s" % (t("Snapshot") + ":", t("%d file(s) / %.2f MB — top-level files + Custom/** + state.json")
                                % (len(files), total / 1048576.0)))
    add("dim", "               " + t("Scope: top-level files of the skin root + Custom/** + state.json. "
                                     "Read-only Assets, presets and the program folder are not included."))
    add("dim", "               " + t("The snapshot was taken right before the operation above; restoring = undoing that operation."))
    add("sep", "-" * 78)

    if not root_ok:
        add("warn", "[WARN] " + t("This backup belongs to another skin folder; it cannot be restored into the current output root."))
        add("warn", "       %s: %s" % (t("backup root"), manifest.get("root", "")))
        add("warn", "       %s: %s" % (t("current output"), current_root))
        add("sep", "-" * 78)
    missing = list(missing or [])
    if missing:
        add("warn", "[WARN] " + t("Some snapshot copies are missing (backup/latest/files is incomplete): %s\nRestore is disabled.") % ", ".join(missing[:6]))
        add("sep", "-" * 78)

    ow, dl, cr = diff.get("overwritten", []), diff.get("deleted", []), diff.get("created", [])
    st = diff.get("state") or {"changed": False, "changes": [], "available": False}

    add("section", t("WHAT THIS BACKUP RESTORES (snapshot vs. current skin)"))
    add("sep", "-" * 78)
    add("section", t("overwritten — written back from this backup (%d)") % len(ow))
    if ow:
        for it in ow:
            add("overwrite", "  [M] %-48s %s → %s" % (it["path"], _fmt_size(it["before"]), _fmt_size(it["after"])))
    else:
        add("dim", "      " + t("(none)"))
    add("section", t("deleted — written back from this backup (%d)") % len(dl))
    if dl:
        for it in dl:
            add("delete", "  [D] %-48s %s → (absent)" % (it["path"], _fmt_size(it["before"])))
    else:
        add("dim", "      " + t("(none)"))
    add("section", t("new files — moved to quarantine on restore (%d)") % len(cr))
    if cr:
        for it in cr:
            add("create", "  [+] %-48s (absent) → %s" % (it["path"], _fmt_size(it["after"])))
    else:
        add("dim", "      " + t("(none)"))
    add("dim", "  " + t("unchanged files: %d (not listed)") % diff.get("unchanged", 0))
    if st.get("available"):
        if st.get("changed"):
            if st.get("created"):
                add("section", t("state.json — created by this operation (removed on restore):"))
            else:
                add("section", t("state.json — also restored with this backup:"))
            for ch in st.get("changes", []):
                add("state", "  [~] %-22s %s → %s" % (ch["key"], _fmt_val(ch["before"]), _fmt_val(ch["after"])))
        else:
            add("dim", "  " + t("state.json: no change"))
    add("sep", "-" * 78)

    if missing:
        add("warn", "[SUMMARY] " + t("Restore is disabled: some snapshot copies are missing."))
    elif not root_ok:
        add("warn", "[SUMMARY] " + t("Restore is disabled: the backup belongs to another skin root."))
    elif diff.get("empty"):
        add("ok", "[SUMMARY] " + t("Current state already matches this snapshot — nothing to restore."))
    else:
        if st.get("changed"):
            state_note = (t(" and removes the newly created state.json") if st.get("created")
                          else t(" and state.json"))
        else:
            state_note = ""
        add("ok", "[SUMMARY] " + t("Restore writes back %d file(s), moves %d newly created file(s) to quarantine%s → skin returns to the state before this operation.")
            % (len(ow) + len(dl), len(cr), state_note))
        add("dim", "          " + t("Restoring is itself recorded as the next operation, so clicking Restore again will undo the restore."))
    return lines


def format_empty_log(t, lang=None):
    """还没有任何快照时，「操作日志」页显示的说明（调试日志风格）。"""
    lines = [
        ("title", "7912 Skin Customizer · " + t("last operation / backup log")),
        ("sep", "=" * 78),
        ("meta", "[INFO] " + t("No backup yet — apply something first (a note style, preset, judgement line mode, tint, texture tweaks…). "
                                "The state before that operation will be saved here.")),
        ("dim", "       " + t("Snapshots are recorded automatically before every operation that can change the skin.")),
        ("dim", "       " + t("Scope: top-level files of the skin root + Custom/** + state.json. "
                                "Read-only Assets, presets and the program folder are not included.")),
    ]
    return lines
