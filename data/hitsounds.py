"""hitsound 音频替换：目录、校验、可回滚替换/还原与小型试听。

出厂原件只归档到 Custom/orig/hitsounds/<原文件名>；tweaks.json["hitsounds"]
只记录归档清单 originals 与工具当前写入的 current。还原不读取 backup/latest。
"""
from __future__ import annotations

import hashlib
import os
import re
import sys
import tempfile

from . import tweaks as _tw

PRESETS = ("normal", "soft", "drum")
HITSOUND_TYPES = ("hitnormal", "hitwhistle", "hitfinish", "hitclap")
STANDARD_BASES = tuple("%s-%s" % (preset, kind) for preset in PRESETS for kind in HITSOUND_TYPES)
AUDIO_EXTS = (".wav", ".ogg", ".mp3")
MAX_AUDIO_BYTES = 50 * 1024 * 1024
TWEAK_KEY = "hitsounds"
ORIG_PARTS = tuple(_tw.ORIG_DIR.split("/")) + ("hitsounds",)

_BASE_RE = re.compile(r"^(normal|soft|drum)-hit[a-z0-9]+(?:@2x)?$")
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
_preview_state = {"backend": None}
_PREVIEW_RATE = 44100
_PREVIEW_CHANNELS = 2
_PREVIEW_FRAME_BYTES = 2 * _PREVIEW_CHANNELS  # signed 16-bit stereo


def _coerce_path(value):
    try:
        path = os.fspath(value)
    except TypeError as exc:
        raise ValueError("路径无效") from exc
    if isinstance(path, bytes):
        path = os.fsdecode(path)
    if not isinstance(path, str) or not path:
        raise ValueError("路径无效")
    return path


def _normalize_base(base):
    if not isinstance(base, str):
        return None
    key = base.strip().lower()
    return key if _BASE_RE.fullmatch(key) else None


def _group(base):
    return base.split("-", 1)[0]


def _archive_dir(root):
    return os.path.join(root, *ORIG_PARTS)


def _parse_audio_name(name, base=None):
    """Return (小写基名, 小写扩展名) for one plain managed filename, else None."""
    if not isinstance(name, str) or not name or name in (".", ".."):
        return None
    if os.path.basename(name) != name or "/" in name or "\\" in name or "\x00" in name:
        return None
    stem, ext = os.path.splitext(name)
    ext = ext.lower()
    key = stem.lower()
    if ext not in AUDIO_EXTS or not _BASE_RE.fullmatch(key):
        return None
    if base is not None and key != base:
        return None
    return key, ext


def _audio_names(directory):
    out = {}
    try:
        with os.scandir(directory) as entries:
            for entry in entries:
                try:
                    is_file = entry.is_file()
                except OSError:
                    continue
                if not is_file:
                    continue
                parsed = _parse_audio_name(entry.name)
                if parsed is not None:
                    out.setdefault(parsed[0], []).append(entry.name)
    except OSError:
        return {}
    for names in out.values():
        names.sort(key=lambda n: (n.lower(), n))
    return out


def _known_base(root, base):
    if base in STANDARD_BASES:
        return True
    return base in _audio_names(root) or base in _audio_names(_archive_dir(root))


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _digest_file(path):
    digest = hashlib.sha256()
    size = 0
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 16), b""):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def _classify(header):
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WAVE":
        return "wav"
    if len(header) >= 4 and header[:4] == b"OggS":
        return "ogg"
    if len(header) >= 3 and header[:3] == b"ID3":
        return "mp3"
    if len(header) >= 4 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0:
        return "mp3"
    return None


def _check_bytes(data, ext=None):
    size = len(data)
    info = {"ok": False, "format": None, "size": size, "error": None}
    if size == 0:
        info["error"] = "音频文件为空"
        return info
    info["format"] = _classify(data[:32])
    if size > MAX_AUDIO_BYTES:
        info["error"] = "音频文件超过大小上限（%d MB）" % (MAX_AUDIO_BYTES // (1024 * 1024))
        return info
    if ext is not None and ext not in AUDIO_EXTS:
        info["error"] = "仅支持 .wav/.ogg/.mp3 音频文件"
        return info
    fmt = info["format"]
    if fmt is None:
        info["error"] = "无法识别音频格式（需要 WAV/OGG/MP3 魔数）"
    elif ext is not None and ext != "." + fmt:
        info["error"] = "扩展名 %s 与实际音频格式 %s 不符" % (ext, fmt)
    else:
        info["ok"] = True
    return info


def validate_import(path):
    """只读校验本地导入文件；不写盘、不联网。"""
    info = {"ok": False, "format": None, "size": 0, "error": None}
    try:
        path = _coerce_path(path)
    except ValueError as exc:
        info["error"] = str(exc)
        return info
    if not os.path.isfile(path):
        info["error"] = "导入文件不存在或不是普通文件"
        return info
    ext = os.path.splitext(path)[1].lower()
    if ext not in AUDIO_EXTS:
        info["error"] = "仅支持 .wav/.ogg/.mp3 音频文件"
        return info
    try:
        size = os.stat(path).st_size
        info["size"] = size
        if size <= 0:
            info["error"] = "音频文件为空"
            return info
        if size > MAX_AUDIO_BYTES:
            info["error"] = "音频文件超过大小上限（%d MB）" % (MAX_AUDIO_BYTES // (1024 * 1024))
            return info
        with open(path, "rb") as stream:
            header = stream.read(12)
    except OSError as exc:
        info["error"] = "无法读取导入文件：%s" % exc
        return info
    fmt = _classify(header)
    info["format"] = fmt
    if fmt is None:
        info["error"] = "无法识别音频格式（需要 WAV/OGG/MP3 魔数）"
    elif ext != "." + fmt:
        info["error"] = "扩展名 %s 与实际音频格式 %s 不符" % (ext, fmt)
    else:
        info["ok"] = True
    return info


def _read_source(source):
    result = {"data": None, "format": None, "size": 0, "ok": False, "error": None}
    if isinstance(source, (bytes, bytearray)):
        data = bytes(source)
        checked = _check_bytes(data)
    elif isinstance(source, (str, os.PathLike)):
        try:
            path = _coerce_path(source)
        except ValueError as exc:
            result["error"] = str(exc)
            return result
        checked = validate_import(path)
        if not checked["ok"]:
            result.update(checked)
            return result
        try:
            with open(path, "rb") as stream:
                data = stream.read(MAX_AUDIO_BYTES + 1)
        except OSError as exc:
            result["error"] = "无法读取导入文件：%s" % exc
            return result
        checked = _check_bytes(data, "." + checked["format"])
    else:
        result["error"] = "导入源必须是本地文件路径或音频 bytes"
        return result
    result.update(checked)
    if checked["ok"]:
        result["data"] = data
    return result


def _is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _record_parts(base, record):
    """校验并复制一条元数据；任何越界文件名都视为损坏记录。"""
    if not isinstance(record, dict):
        raise ValueError("hitsounds 元数据记录不是对象")
    originals = record.get("originals")
    current = record.get("current")
    if not isinstance(originals, list) or not isinstance(current, dict):
        raise ValueError("hitsounds 元数据缺少 originals/current")
    clean_originals = []
    seen = set()
    for item in originals:
        if not isinstance(item, dict):
            raise ValueError("originals 条目不是对象")
        name = item.get("name")
        if _parse_audio_name(name, base) is None or name.lower() in seen:
            raise ValueError("originals 文件名不在基名/扩展名白名单内")
        if not _is_count(item.get("size")) or not _SHA_RE.fullmatch(str(item.get("sha256", ""))):
            raise ValueError("originals 大小或 sha256 无效")
        seen.add(name.lower())
        clean_originals.append({"name": name, "size": item["size"], "sha256": item["sha256"]})
    name = current.get("name")
    fmt = current.get("format")
    parsed = _parse_audio_name(name, base)
    if parsed is None or fmt not in ("wav", "ogg", "mp3") or parsed[1] != "." + fmt:
        raise ValueError("current 文件名或格式无效")
    if name != base + "." + fmt:
        raise ValueError("current 不是规范的基名.格式文件名")
    if not _is_count(current.get("size")) or current["size"] <= 0:
        raise ValueError("current 大小无效")
    if not _SHA_RE.fullmatch(str(current.get("sha256", ""))):
        raise ValueError("current sha256 无效")
    clean_current = {"name": name, "format": fmt, "size": current["size"], "sha256": current["sha256"]}
    return clean_originals, clean_current


def _load_state(root):
    tweaks = _tw.load_tweaks(root)
    if not isinstance(tweaks, dict):
        raise ValueError("tweaks.json 顶层不是对象")
    section = tweaks.get(TWEAK_KEY)
    if section is None:
        section = {}
    if not isinstance(section, dict):
        raise ValueError("tweaks.json 的 hitsounds 不是对象")
    return tweaks, section


def _sniff_format(path):
    try:
        with open(path, "rb") as stream:
            return _classify(stream.read(12))
    except OSError:
        return None


def list_hitsounds(root, preset=None):
    """列出标准 12 个键及实际存在的同模式扩展音频；只读。"""
    try:
        root = _coerce_path(root)
    except ValueError:
        return []
    if preset is not None and preset not in PRESETS:
        return []
    audio = _audio_names(root)
    try:
        _tweaks, section = _load_state(root)
    except Exception:
        section = {}
    extras = {key for key in audio if key not in STANDARD_BASES}
    extras.update(key for key in section if isinstance(key, str) and _BASE_RE.fullmatch(key))
    bases = list(STANDARD_BASES) + sorted(extras - set(STANDARD_BASES))
    priority = {"wav": 0, "ogg": 1, "mp3": 2}
    out = []
    for base in bases:
        group = _group(base)
        if preset is not None and group != preset:
            continue
        files = []
        for name in audio.get(base, []):
            path = os.path.join(root, name)
            try:
                size = os.path.getsize(path)
            except OSError:
                size = 0
            fmt = _sniff_format(path)
            files.append({"name": name, "size": size, "format": fmt,
                          "valid": fmt == os.path.splitext(name)[1].lower().lstrip(".")})
        files.sort(key=lambda f: (priority.get(f["format"], 9), f["name"].lower(), f["name"]))
        primary = files[0] if files else None
        replaced = False
        try:
            record = section.get(base)
            if record is not None:
                _originals, current = _record_parts(base, record)
                path = os.path.join(root, current["name"])
                if os.path.isfile(path):
                    size, digest = _digest_file(path)
                    replaced = size == current["size"] and digest == current["sha256"]
        except (OSError, ValueError):
            replaced = False
        out.append({
            "key": base, "base": base, "group": group,
            "extra": base not in STANDARD_BASES,
            "files": files, "filename": primary["name"] if primary else None,
            "format": primary["format"] if primary else None,
            "size": primary["size"] if primary else 0,
            "missing": not files, "replaced": replaced,
        })
    return out


def _reserve_temp(directory, prefix):
    fd, path = tempfile.mkstemp(prefix=prefix, dir=directory)
    os.close(fd)
    return path


def _stage_bytes(directory, data, prefix):
    fd, path = tempfile.mkstemp(prefix=prefix, dir=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        _discard(path)
        raise
    return path


def _publish_temp(temp_path, destination):
    os.replace(temp_path, destination)


def _discard(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        return None
    except OSError as exc:
        return str(exc)
    return None


def _ensure_dirs(path):
    missing = []
    current = os.path.abspath(path)
    while not os.path.isdir(current):
        if os.path.lexists(current):
            raise NotADirectoryError(current)
        missing.append(current)
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    created = []
    try:
        for directory in reversed(missing):
            os.mkdir(directory)
            created.append(directory)
    except Exception:
        for directory in reversed(created):
            try:
                os.rmdir(directory)
            except OSError:
                pass
        raise
    return created


def _replace_info(base=None):
    return {"ok": False, "key": base, "written": [], "deleted": [], "saved_originals": [],
            "format": None, "size": 0, "changed": False, "error": None}


def replace_hitsound(root, base, source):
    """用本地 bytes/路径的音频替换一个白名单基名；不转码、不联网。"""
    info = _replace_info(base if isinstance(base, str) else None)
    try:
        root = _coerce_path(root)
    except ValueError as exc:
        info["error"] = str(exc)
        return info
    if not os.path.isdir(root):
        info["error"] = "皮肤根目录不存在"
        return info
    key = _normalize_base(base)
    if key is None:
        info["error"] = "无效的音效基名（只允许 normal/soft/drum 的 hit* 白名单基名）"
        return info
    info["key"] = key
    if not _known_base(root, key):
        info["error"] = "该非标准基名不在当前皮肤或原件归档中"
        return info
    imported = _read_source(source)
    info["format"], info["size"] = imported["format"], imported["size"]
    if not imported["ok"]:
        info["error"] = imported["error"]
        return info
    data = imported["data"]
    fmt = imported["format"]
    try:
        tweaks, section = _load_state(root)
    except Exception as exc:
        info["error"] = "读取 tweaks 元数据失败：%s" % exc
        return info

    archive_is_new = False
    original_payloads = []
    existing = section.get(key)
    if existing is not None:
        try:
            originals, _current = _record_parts(key, existing)
        except ValueError as exc:
            info["error"] = "已有 hitsound 记录损坏：%s" % exc
            return info
    else:
        archived = _audio_names(_archive_dir(root)).get(key, [])
        if archived:
            originals = []
            for name in archived:
                try:
                    size, digest = _digest_file(os.path.join(_archive_dir(root), name))
                except OSError as exc:
                    info["error"] = "读取已归档原件失败：%s" % exc
                    return info
                originals.append({"name": name, "size": size, "sha256": digest})
        else:
            originals = []
            for name in _audio_names(root).get(key, []):
                try:
                    with open(os.path.join(root, name), "rb") as stream:
                        payload = stream.read()
                except OSError as exc:
                    info["error"] = "读取原音频失败：%s" % exc
                    return info
                original_payloads.append((name, payload))
                originals.append({"name": name, "size": len(payload), "sha256": _sha256(payload)})
            archive_is_new = True
    new_name = "%s.%s" % (key, fmt)
    record = {
        "originals": originals,
        "current": {"name": new_name, "format": fmt, "size": len(data), "sha256": _sha256(data)},
    }

    staged = None
    created_dirs = []
    created_archives = []
    moved = []
    placed = None
    try:
        staged = _stage_bytes(root, data, ".hitsounds-new-")
        if archive_is_new and original_payloads:
            created_dirs = _ensure_dirs(_archive_dir(root))
            for name, payload in original_payloads:
                destination = os.path.join(_archive_dir(root), name)
                with open(destination, "xb") as stream:
                    created_archives.append(destination)
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
        for name in _audio_names(root).get(key, []):
            original = os.path.join(root, name)
            backup = _reserve_temp(root, ".hitsounds-old-")
            try:
                os.replace(original, backup)
            except Exception:
                _discard(backup)
                raise
            moved.append((backup, original, name))
        destination = os.path.join(root, new_name)
        _publish_temp(staged, destination)
        staged = None
        placed = destination
        tweaks[TWEAK_KEY] = section
        section[key] = record
        _tw.save_tweaks(root, tweaks)
    except Exception as exc:
        rollback_errors = []
        if placed is not None:
            error = _discard(placed)
            if error:
                rollback_errors.append("新文件未能移除：" + error)
        for backup, original, name in reversed(moved):
            try:
                if os.path.lexists(original):
                    raise OSError("回滚目标已被占用")
                os.replace(backup, original)
            except Exception as rollback_exc:
                rollback_errors.append("%s：%s" % (name, rollback_exc))
        if staged is not None:
            error = _discard(staged)
            if error:
                rollback_errors.append("临时文件未能移除：" + error)
        if not rollback_errors:
            for path in reversed(created_archives):
                _discard(path)
            for directory in reversed(created_dirs):
                try:
                    os.rmdir(directory)
                except OSError:
                    pass
            info["error"] = "替换失败，已回滚：%s" % exc
        else:
            info["error"] = "替换失败且回滚不完整：%s；%s" % (exc, "；".join(rollback_errors))
        return info

    warnings = []
    for backup, _original, _name in moved:
        error = _discard(backup)
        if error:
            warnings.append(error)
    info.update({"ok": True, "changed": True, "written": [new_name],
                 "deleted": [item[2] for item in moved],
                 "saved_originals": [name for name, _payload in original_payloads] if archive_is_new else []})
    if warnings:
        info["warning"] = "旧文件临时备份清理失败：" + "；".join(warnings)
    return info


def _plan_restore(root, base, record):
    originals, current = _record_parts(base, record)
    archive = _archive_dir(root)
    packed = []
    for item in originals:
        path = os.path.join(archive, item["name"])
        try:
            if not os.path.isfile(path):
                raise OSError("文件不存在")
            with open(path, "rb") as stream:
                payload = stream.read()
        except OSError as exc:
            raise ValueError("出厂原件快照缺失或不可读：%s（%s）；不会使用 backup/latest" % (item["name"], exc)) from exc
        if len(payload) != item["size"] or _sha256(payload) != item["sha256"]:
            raise ValueError("出厂原件快照损坏：%s；不会使用 backup/latest" % item["name"])
        packed.append((item["name"], payload))

    current_path = os.path.join(root, current["name"])
    remove_current = False
    if os.path.lexists(current_path):
        if not os.path.isfile(current_path):
            raise ValueError("当前 hitsound 不是普通文件，未还原：%s" % current["name"])
        try:
            size, digest = _digest_file(current_path)
        except OSError as exc:
            raise ValueError("无法读取当前 hitsound：%s" % exc) from exc
        if size != current["size"] or digest != current["sha256"]:
            raise ValueError("当前 hitsound 已被外部修改，未还原：%s" % current["name"])
        remove_current = True
    current_norm = os.path.normcase(os.path.abspath(current_path))
    writes = []
    for name, payload in packed:
        destination = os.path.join(root, name)
        if remove_current and os.path.normcase(os.path.abspath(destination)) == current_norm:
            writes.append((name, payload))
            continue
        if os.path.lexists(destination):
            if os.path.isfile(destination):
                try:
                    size, digest = _digest_file(destination)
                except OSError:
                    size, digest = -1, ""
                if size == len(payload) and digest == _sha256(payload):
                    continue
            raise ValueError("还原目标已存在且不是工具当前原件，未覆盖：%s" % name)
        writes.append((name, payload))
    return {"base": base, "current_name": current["name"], "remove_current": remove_current, "writes": writes}


def _restore_bases(root, bases, key):
    info = {"ok": False, "key": key, "restored": [], "written": [], "deleted": [],
            "changed": False, "error": None}
    try:
        tweaks, section = _load_state(root)
    except Exception as exc:
        info["error"] = "读取 tweaks 元数据失败：%s" % exc
        return info
    plans = []
    for base in bases:
        if base not in section:
            continue
        try:
            plans.append(_plan_restore(root, base, section[base]))
        except ValueError as exc:
            info["error"] = str(exc)
            return info
    if not plans:
        info["ok"] = True
        return info

    staged = []
    moved = []
    placed = []
    try:
        for plan in plans:
            for name, payload in plan["writes"]:
                staged.append({"tmp": _stage_bytes(root, payload, ".hitsounds-new-"), "name": name})
        for plan in plans:
            if not plan["remove_current"]:
                continue
            original = os.path.join(root, plan["current_name"])
            backup = _reserve_temp(root, ".hitsounds-old-")
            try:
                os.replace(original, backup)
            except Exception:
                _discard(backup)
                raise
            moved.append((backup, original, plan["current_name"]))
        for item in staged:
            destination = os.path.join(root, item["name"])
            _publish_temp(item["tmp"], destination)
            item["tmp"] = None
            placed.append(destination)
        for plan in plans:
            section.pop(plan["base"], None)
        if not section:
            tweaks.pop(TWEAK_KEY, None)
        _tw.save_tweaks(root, tweaks)
    except Exception as exc:
        rollback_errors = []
        for path in reversed(placed):
            error = _discard(path)
            if error:
                rollback_errors.append("新原件未能移除：" + error)
        for backup, original, name in reversed(moved):
            try:
                if os.path.lexists(original):
                    raise OSError("回滚目标已被占用")
                os.replace(backup, original)
            except Exception as rollback_exc:
                rollback_errors.append("%s：%s" % (name, rollback_exc))
        for item in staged:
            if item["tmp"] is not None:
                error = _discard(item["tmp"])
                if error:
                    rollback_errors.append("临时文件未能移除：" + error)
        if rollback_errors:
            info["error"] = "还原失败且回滚不完整：%s；%s" % (exc, "；".join(rollback_errors))
        else:
            info["error"] = "还原失败，已回滚：%s" % exc
        return info

    warnings = []
    for backup, _original, _name in moved:
        error = _discard(backup)
        if error:
            warnings.append(error)
    info.update({
        "ok": True, "changed": True,
        "restored": [plan["base"] for plan in plans],
        "written": [name for plan in plans for name, _payload in plan["writes"]],
        "deleted": [plan["current_name"] for plan in plans if plan["remove_current"]],
    })
    if warnings:
        info["warning"] = "旧文件临时备份清理失败：" + "；".join(warnings)
    return info


def restore_hitsound(root, base):
    """按出厂原件归档还原单个基名；最初缺失的基名只移除工具写入的文件。"""
    info = {"ok": False, "key": base if isinstance(base, str) else None, "restored": [],
            "written": [], "deleted": [], "changed": False, "error": None}
    try:
        root = _coerce_path(root)
    except ValueError as exc:
        info["error"] = str(exc)
        return info
    if not os.path.isdir(root):
        info["error"] = "皮肤根目录不存在"
        return info
    key = _normalize_base(base)
    if key is None or not _known_base(root, key):
        info["error"] = "无效或不在当前皮肤/归档中的音效基名"
        return info
    info["key"] = key
    return _restore_bases(root, [key], key)


def restore_all_hitsounds(root):
    """一次事务还原 tweaks 中记录的全部合法 hitsound 基名。"""
    info = {"ok": False, "key": None, "restored": [], "written": [], "deleted": [],
            "changed": False, "error": None}
    try:
        root = _coerce_path(root)
    except ValueError as exc:
        info["error"] = str(exc)
        return info
    if not os.path.isdir(root):
        info["error"] = "皮肤根目录不存在"
        return info
    try:
        _tweaks, section = _load_state(root)
    except Exception as exc:
        info["error"] = "读取 tweaks 元数据失败：%s" % exc
        return info
    known = set(_audio_names(root)) | set(_audio_names(_archive_dir(root)))
    bases = [key for key in sorted(section)
             if isinstance(key, str) and _normalize_base(key) == key
             and (key in STANDARD_BASES or key in known)]
    return _restore_bases(root, bases, None)


def _on_windows():
    return sys.platform.startswith("win")


def _load_miniaudio():
    """Load the vendored decoder in source mode; PyInstaller bundles the same top-level module."""
    vendor = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor")
    if os.path.isdir(vendor) and vendor not in sys.path:
        sys.path.insert(0, vendor)
    import miniaudio
    return miniaudio


def _pcm_chunks(pcm, frame_bytes=_PREVIEW_FRAME_BYTES):
    """Feed decoded little-endian PCM to PlaybackDevice one requested frame block at a time."""
    data = pcm if isinstance(pcm, (bytes, bytearray)) else pcm.tobytes()
    required = yield b""
    offset = 0
    while offset < len(data):
        frames = required or 1024
        chunk = data[offset:offset + frames * frame_bytes]
        offset += len(chunk)
        required = yield chunk


def preview_audio(path):
    """Windows async audition: WAV uses winsound; OGG/MP3 use the bundled miniaudio decoder."""
    result = {"ok": False, "available": False, "backend": None, "format": None, "error": None}
    checked = validate_import(path)
    result["format"] = checked["format"]
    if not checked["ok"]:
        result["error"] = checked["error"]
        return result
    fmt = checked["format"]
    if not _on_windows():
        result["error"] = "试听仅支持 Windows（WAV 用 winsound，OGG/MP3 用内置解码器）"
        return result
    if _preview_state.get("backend"):
        stopped = stop_preview()
        if not stopped["ok"]:
            result["error"] = "无法停止上一段试听：%s" % stopped["error"]
            return result
    path = os.path.abspath(_coerce_path(path))
    if fmt == "wav":
        result["backend"] = "winsound"
        try:
            import winsound
        except Exception as exc:
            result["error"] = "winsound 不可用：%s" % exc
            return result
        result["available"] = True
        try:
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception as exc:
            result["error"] = "winsound 播放失败：%s" % exc
            return result
        _preview_state["backend"] = "winsound"
        result["ok"] = True
        return result

    result["backend"] = "miniaudio"
    try:
        mm = _load_miniaudio()
    except Exception as exc:
        result["error"] = "内置音频解码器不可用：%s" % exc
        return result
    result["available"] = True
    try:
        decoded = mm.decode_file(path, output_format=mm.SampleFormat.SIGNED16,
                                 nchannels=_PREVIEW_CHANNELS, sample_rate=_PREVIEW_RATE)
        raw = decoded.samples.tobytes()
        if not raw:
            result["error"] = "内置解码器没有得到音频数据"
            return result
    except Exception as exc:
        result["error"] = "内置解码器无法解码 %s：%s" % (fmt.upper(), exc)
        return result
    device = None
    stream = None
    try:
        device = mm.PlaybackDevice(mm.SampleFormat.SIGNED16, nchannels=_PREVIEW_CHANNELS,
                                   sample_rate=_PREVIEW_RATE, app_name="7912 Skin Customizer")
        if str(getattr(device, "backend", "")).lower() == "null":
            raise RuntimeError("没有可用的音频输出设备")
        stream = _pcm_chunks(raw)
        next(stream)
        device.start(stream)
    except Exception as exc:
        try:
            if device is not None:
                device.close()
        except Exception:
            pass
        try:
            if stream is not None:
                stream.close()
        except Exception:
            pass
        result["error"] = "无法播放试听音频：%s" % exc
        return result
    _preview_state.update(backend="miniaudio", device=device, stream=stream)
    result["ok"] = True
    return result


def stop_preview():
    """停止本工具启动的试听；没有活动试听时幂等返回 stopped=False。"""
    result = {"ok": True, "stopped": False, "error": None}
    backend = _preview_state.get("backend")
    if not backend:
        return result
    if backend == "winsound":
        try:
            import winsound
            winsound.PlaySound(None, 0)
        except Exception as exc:
            result.update({"ok": False, "error": "winsound 停止失败：%s" % exc})
            return result
    elif backend == "miniaudio":
        device = _preview_state.pop("device", None)
        stream = _preview_state.pop("stream", None)
        try:
            if device is not None:
                device.close()
            if stream is not None:
                stream.close()
        except Exception as exc:
            result.update({"ok": False, "error": "停止内置试听失败：%s" % exc})
            _preview_state["backend"] = None
            return result
    _preview_state["backend"] = None
    result["stopped"] = True
    return result
