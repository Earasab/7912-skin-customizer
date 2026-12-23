# -*- coding: utf-8 -*-
"""Read-only skin health check and privacy-redacted JSON report for bug reports."""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import sys
import tempfile

REPORT_SCHEMA = "7912.skin-customizer.diagnostics/1"
_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")
_REF_KEYS = re.compile(
    r"^(NoteImage\d+[HLT]?|KeyImage\d+D?|StageHint|StageLight|StageLeft|StageRight|StageBottom|"
    r"WarningArrow|LightingN|LightingL)$", re.IGNORECASE)


def _issue(code, severity, en, zh, evidence=()):
    return {"code": code, "severity": severity, "message_en": en, "message_zh": zh,
            "evidence": [str(x) for x in evidence]}


def _display_ref(root, raw):
    text = str(raw or "").strip().strip('"')
    norm = text.replace("\\", "/")
    try:
        p = Path(norm)
        if p.is_absolute():
            p = p.resolve()
            root_res = Path(root).resolve()
            if p == root_res or root_res in p.parents:
                return p.relative_to(root_res).as_posix()
            return "<external>/" + p.name
        if re.match(r"^[A-Za-z]:", norm):
            return "<external>/" + norm.replace("\\", "/").rsplit("/", 1)[-1]
    except (OSError, ValueError):
        pass
    return norm


def _resolve_image(root, value):
    text = str(value or "").strip().strip('"')
    norm = text.replace("\\", "/")
    if not norm:
        return None
    if Path(norm).is_absolute() or re.match(r"^[A-Za-z]:", norm):
        target = Path(norm)
    else:
        target = Path(root).joinpath(*norm.split("/"))
    suffix = target.suffix.lower()
    if suffix in _IMAGE_EXTS or suffix == ".png":
        target = target.with_name(target.name[: -len(target.suffix)])
    if target.name.lower().endswith("@2x"):
        target = target.with_name(target.name[:-3])
    found = {}
    for ext in _IMAGE_EXTS:
        for variant, tag in ((target.with_name(target.name + ext), "normal"),
                             (target.with_name(target.name + "@2x" + ext), "hd")):
            if variant.is_file():
                found.setdefault(tag, variant)
    return {"target": target, "normal": found.get("normal"), "hd": found.get("hd")}


def _inspect_image(path):
    try:
        if path.stat().st_size <= 0:
            return {"error": "empty file"}
        with path.open("rb") as f:
            head = f.read(16)
        if path.suffix.lower() == ".png" and not head.startswith(b"\x89PNG\r\n\x1a\n"):
            return {"error": "not a PNG file (bad signature)"}
        from PIL import Image
        with Image.open(path) as im:
            return {"size": list(im.size), "format": im.format}
    except Exception as exc:
        return {"error": "%s: %s" % (type(exc).__name__, exc)}


def _check_references(root, ini, findings, stats):
    refs = {}
    for sec in ini.mania_sections():
        for entry in sec.entries:
            if not entry.is_comment and _REF_KEYS.match(entry.key):
                value = str(entry.value or "").strip().strip('"')
                if value:
                    refs.setdefault((entry.key.lower(), entry.value), [entry.key, value])[0] = entry.key
    stats["referenced_assets"] = len(refs)
    inspected = {}
    pairs = set()
    for (key_low, _raw), (key, raw) in sorted(refs.items()):
        shown = _display_ref(root, raw)
        resolved = _resolve_image(root, raw)
        chosen = resolved and (resolved["hd"] or resolved["normal"])
        if not chosen:
            generated = shown.lower().startswith("custom/")
            notes = key_low.startswith("noteimage")
            severity = "error" if generated or notes else "warning"
            findings.append(_issue("asset.missing", severity,
                                   "%s refers to a missing image: %s" % (key, shown),
                                   "%s 引用的图片不存在：%s" % (key, shown), [key]))
            continue
        for tag in ("normal", "hd"):
            path = resolved.get(tag)
            if not path:
                continue
            if path not in inspected:
                inspected[path] = _inspect_image(path)
            info = inspected[path]
            rel = _display_ref(root, str(path))
            if info.get("error"):
                findings.append(_issue("asset.unreadable", "error",
                                       "%s cannot be read: %s (%s)" % (key, rel, info["error"]),
                                       "%s 无法读取：%s（%s）" % (key, rel, info["error"]), [rel]))
        if resolved.get("hd") and not resolved.get("normal"):
            findings.append(_issue("asset.hd_without_1x", "warning",
                                   "%s has only an @2x file; a 1x fallback is missing: %s" % (key, shown),
                                   "%s 只有 @2x 文件，缺少 1x 回退：%s" % (key, shown), [shown]))
        if resolved.get("hd") and resolved.get("normal") and resolved["hd"] not in pairs:
            pairs.add(resolved["hd"])
            a, b = inspected[resolved["normal"]], inspected[resolved["hd"]]
            if a.get("size") and b.get("size") and b["size"] != [a["size"][0] * 2, a["size"][1] * 2]:
                findings.append(_issue("asset.hd_size_mismatch", "warning",
                                       "%s @2x size %s is not double the 1x size %s" % (key, b["size"], a["size"]),
                                       "%s 的 @2x 尺寸 %s 不是 1x 尺寸 %s 的两倍" % (key, b["size"], a["size"]), [shown]))
    stats["inspected_image_files"] = len(inspected)


def _check_json_file(root, rel, findings, require_dict=True):
    path = root / rel
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if require_dict and not isinstance(data, dict):
            findings.append(_issue("json.not_object", "warning", "%s is not a JSON object" % rel,
                                   "%s 不是 JSON 对象" % rel, [rel]))
        return data
    except Exception as exc:
        findings.append(_issue("json.unreadable", "error", "%s cannot be parsed: %s" % (rel, exc),
                               "%s 无法解析：%s" % (rel, exc), [rel]))
        return None


def check_skin(root, snapshots=None, program_dir=None):
    """Inspect the current skin without writing. Returns JSON-serializable health data."""
    root = Path(root)
    findings = []
    stats = {}
    checks = ["skin_root", "skin_ini", "referenced_assets", "hitsounds", "json_state", "snapshots", "runtime"]
    try:
        if not root.is_dir():
            findings.append(_issue("root.missing", "error", "Skin root does not exist.", "皮肤根目录不存在。", ["<SKIN>"]))
            return _health_result(findings, checks, stats)
        ini_path = root / "skin.ini"
        ini = None
        if not ini_path.is_file():
            findings.append(_issue("ini.missing", "error", "skin.ini is missing.", "缺少 skin.ini。", ["skin.ini"]))
        else:
            try:
                from data.ini_model import SkinIni
                raw = ini_path.read_text(encoding="utf-8-sig", errors="replace")
                if not raw.strip():
                    findings.append(_issue("ini.empty", "error", "skin.ini is empty.", "skin.ini 是空文件。", ["skin.ini"]))
                elif "\ufffd" in raw:
                    findings.append(_issue("ini.encoding", "warning", "skin.ini contains undecodable replacement characters.",
                                           "skin.ini 含无法按 UTF-8 解码的替换字符。", ["skin.ini"]))
                ini = SkinIni.load(str(ini_path))
                if not ini.mania_sections():
                    findings.append(_issue("ini.no_mania", "warning", "skin.ini has no [Mania] section.",
                                           "skin.ini 中没有 [Mania] 段。", ["skin.ini"]))
                else:
                    stats["mania_sections"] = len(ini.mania_sections())
            except Exception as exc:
                findings.append(_issue("ini.unreadable", "error", "skin.ini cannot be parsed: %s" % exc,
                                       "skin.ini 解析失败：%s" % exc, ["skin.ini"]))
        if ini is not None and ini.mania_sections():
            try:
                _check_references(root, ini, findings, stats)
            except Exception as exc:
                findings.append(_issue("check.references_failed", "error", "Asset check failed: %s" % exc,
                                       "素材引用检查失败：%s" % exc))
        try:
            from data import hitsounds
            entries = hitsounds.list_hitsounds(str(root))
            present, replaced, bad = [], 0, []
            for entry in entries:
                files = entry.get("files") or []
                if files:
                    present.append(entry["key"])
                if entry.get("replaced"):
                    replaced += 1
                for f in files:
                    if f.get("valid") is False:
                        bad.append(f.get("name") or entry["key"])
            stats.update({"hitsounds_present": len(present), "hitsounds_replaced": replaced})
            for name in bad:
                findings.append(_issue("hitsound.invalid", "warning", "Hitsound has an invalid audio header: %s" % name,
                                       "hitsound 的音频文件头无效：%s" % name, ["<SKIN>/" + name]))
        except Exception as exc:
            findings.append(_issue("check.hitsounds_failed", "error", "Hitsound check failed: %s" % exc,
                                   "hitsound 检查失败：%s" % exc))
        tweaks = _check_json_file(root, "tweaks.json", findings)
        stats["tweaks_present"] = tweaks is not None or (root / "tweaks.json").is_file()
        if program_dir:
            _check_json_file(Path(program_dir), "state.json", findings)
        if snapshots is not None:
            try:
                latest = snapshots.load()
                entries = snapshots.history_entries()
                stats["snapshot_latest"] = bool(latest)
                stats["history_entries"] = len(entries)
                if latest:
                    missing = snapshots.missing_copies(latest)
                    corrupt = snapshots.corrupt_copies(latest)
                    stats["latest_files"] = len(latest.get("files") or {})
                    if missing or corrupt:
                        findings.append(_issue("snapshot.latest_damaged", "error",
                                               "Latest snapshot is damaged (missing: %d, checksum mismatch: %d)." %
                                               (len(missing), len(corrupt)),
                                               "最近一次快照损坏（缺失 %d，校验不符 %d）。" % (len(missing), len(corrupt)),
                                               (missing + corrupt)[:12]))
                if hasattr(snapshots, "history_dir") and os.path.isdir(snapshots.history_dir):
                    numeric = [n for n in os.listdir(snapshots.history_dir) if n.isdigit()]
                    if len(numeric) > len(entries):
                        findings.append(_issue("snapshot.history_unreadable", "warning",
                                               "Some history snapshot manifests cannot be read.",
                                               "部分历史快照清单无法读取。", sorted(numeric)[:12]))
            except Exception as exc:
                findings.append(_issue("check.snapshots_failed", "error", "Snapshot check failed: %s" % exc,
                                       "快照检查失败：%s" % exc))
        if getattr(sys, "frozen", False) and program_dir:
            _check_runtime_freshness(Path(program_dir), findings, stats)
        else:
            stats["runtime_mode"] = "source"
    except Exception as exc:
        findings.append(_issue("check.internal", "error", "Health check stopped unexpectedly: %s" % exc,
                               "体检意外中止：%s" % exc))
    return _health_result(findings, checks, stats)


def _health_result(findings, checks, stats):
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"status": "error" if errors else ("warning" if warnings else "ok"),
            "summary": {"checks": len(checks), "errors": errors, "warnings": warnings},
            "findings": findings, "stats": stats}


def _check_runtime_freshness(program_dir, findings, stats):
    exe = Path(sys.executable)
    try:
        exe_time = exe.stat().st_mtime
        sources = [program_dir / "skin_customizer.py"]
        for sub in ("data", "render"):
            d = program_dir / sub
            if d.is_dir():
                sources += list(d.glob("*.py"))
        newest = max((p.stat().st_mtime, p.name) for p in sources if p.is_file()) if any(p.is_file() for p in sources) else None
        stats["runtime_mode"] = "frozen"
        if newest and exe_time + 2 < newest[0]:
            findings.append(_issue("runtime.stale_exe", "warning",
                                   "Executable is older than source file %s; source-only fixes are not active in the EXE." % newest[1],
                                   "可执行文件比源码 %s 旧；只改了源码的修复尚未进入 EXE。" % newest[1], ["<PROGRAM>/" + exe.name]))
    except OSError:
        pass


class _Redactor:
    def __init__(self, app, sc):
        self.pairs = []
        roots = []
        program = getattr(sc, "_program_dir", lambda: None)()
        if program:
            roots.append((program, "<PROGRAM>"))
        roots.append((app.output_root, "<SKIN>"))
        roots.append((tempfile.gettempdir(), "<TEMP>"))
        home = os.path.expanduser("~")
        if home and home not in ("~", "/"):
            roots.append((home, "<HOME>"))
        for value, token in sorted(roots, key=lambda pair: len(str(pair[0])), reverse=True):
            if not value:
                continue
            raw = str(value).rstrip("\\/")
            for form in {raw, raw.replace("\\", "/"), raw.replace("/", "\\")}:
                if len(form) > 3:
                    self.pairs.append((form, token))

    def text(self, value):
        out = str(value if value is not None else "")
        for raw, token in self.pairs:
            out = re.sub(re.escape(raw), lambda _m, t=token: t, out, flags=re.IGNORECASE)
        out = re.sub(r"(?i)\b[A-Z]:[\\/][^\s\"'<>|]+", "<HOST_PATH>", out)
        out = re.sub(r"\\\\[^\s\"'<>|]+", "<HOST_PATH>", out)
        return out


def _versions():
    out = {}
    for name, mod in (("customizer", "skin_customizer"), ("pillow", "PIL"), ("numpy", "numpy")):
        try:
            out[name] = getattr(__import__(mod), "__version__", None)
        except Exception:
            out[name] = None
    return out


def build_report(app, health=None, sc=None):
    """Return a self-contained JSON-safe snapshot for troubleshooting; never writes files."""
    if sc is None:
        import skin_customizer as sc
    program_dir = sc._program_dir()
    red = _Redactor(app, sc)
    if health is None:
        health = check_skin(app.output_root, getattr(app, "snapshots", None), program_dir)

    def clean(value):
        if isinstance(value, str):
            return red.text(value)
        if isinstance(value, list):
            return [clean(v) for v in value]
        if isinstance(value, dict):
            return {str(k): clean(v) for k, v in value.items()}
        return value

    runtime = {"frozen": bool(getattr(sys, "frozen", False)),
               "entry": "<PROGRAM>/" + os.path.basename(sys.executable if getattr(sys, "frozen", False) else sc.__file__),
               "python": platform.python_version(), "platform": platform.system(), "release": platform.release(),
               "machine": platform.machine(), "versions": _versions()}
    try:
        tk = getattr(app, "tk", None)
        runtime["tcl_tk"] = str(tk.call("info", "patchlevel")) if tk is not None else None
    except Exception:
        pass
    try:
        entry = Path(sys.executable if getattr(sys, "frozen", False) else sc.__file__)
        st = entry.stat()
        runtime["entry_size"] = st.st_size
        runtime["entry_mtime"] = datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(timespec="seconds")
        runtime["entry_sha256"] = hashlib.sha256(entry.read_bytes()).hexdigest()
    except Exception as exc:
        runtime["entry_hash_error"] = str(exc)
    ui = {"language": sc.get_lang()}
    try:
        ui.update({"window_width": app.winfo_width(), "window_height": app.winfo_height(),
                   "screen_width": app.winfo_screenwidth(), "screen_height": app.winfo_screenheight()})
        ui["tk_scaling"] = str(app.tk.call("tk", "scaling"))
        nb = getattr(app, "notebook", None)
        if nb is not None:
            ui["active_tab"] = nb.tab(nb.select(), "text") if nb.select() else None
        ui["geometry"] = red.text(app.geometry())
    except Exception:
        pass
    errors = []
    for err in list(getattr(app, "_runtime_errors", [])):
        item = dict(err)
        tb = item.get("traceback")
        if tb and len(tb) > 12000:
            item["traceback"] = tb[:3000] + "\n…\n" + tb[-9000:]
        errors.append(item)
    operations = {"latest": None, "history": []}
    snaps = getattr(app, "snapshots", None)
    if snaps is not None:
        try:
            latest = snaps.load()
            if latest:
                operations["latest"] = {"tag": latest.get("tag"), "label": latest.get("label"),
                                        "time": latest.get("time"), "file_count": len(latest.get("files") or {}),
                                        "total_bytes": latest.get("total_bytes")}
            for ent in snaps.history_entries():
                m = ent["manifest"]
                operations["history"].append({"id": ent["id"], "time": m.get("time"), "tag": m.get("tag"),
                                              "label": m.get("label"), "file_count": len(m.get("files") or {}),
                                              "total_bytes": m.get("total_bytes")})
        except Exception as exc:
            operations["error"] = "%s: %s" % (type(exc).__name__, exc)
    report = {"schema": REPORT_SCHEMA, "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
              "application": "7912 Skin Customizer", "runtime": runtime, "ui": ui, "health": health,
              "runtime_errors": errors, "operations": operations}
    return clean(report)


def write_report(app, path, health=None, sc=None):
    """Build and atomically write a UTF-8 JSON report; returns {path, bytes, report}."""
    report = build_report(app, health=health, sc=sc)
    payload = (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    destination = os.path.abspath(os.fspath(path))
    parent = os.path.dirname(destination)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = destination + ".tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(payload)
        os.replace(tmp, destination)
    finally:
        if os.path.isfile(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    return {"path": destination, "bytes": len(payload), "report": report}
