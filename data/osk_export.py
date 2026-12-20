# -*- coding: utf-8 -*-
"""Export one preset as a standalone osu! skin archive, without touching App state.

The archive is built from a disposable copy of the skin. Existing apply helpers run
against that copy; only publishable textures/audio/video/fonts and skin.ini ship.
"""
from __future__ import annotations

import codecs
from dataclasses import dataclass
import json
import locale
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tempfile
import zipfile
from collections.abc import Mapping
from typing import Any

BRAND_NAME = "7912 v1.5"
_SKIN_SEPARATOR = " · "
_SUFFIXES = frozenset({
    ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".svg",
    ".ogg", ".mp3", ".wav", ".flac", ".opus", ".m4a", ".aac",
    ".mp4", ".webm", ".avi", ".mov", ".mkv", ".ttf", ".otf", ".woff", ".woff2",
})
_WORKING_SUFFIXES = _SUFFIXES | {".json"}
_UNPUBLISHED_DIRS = frozenset({
    ".git", ".hg", ".svn", ".idea", ".vscode", ".venv", "venv", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "backup", "backups", "previews",
})
_PROGRAM_DIRS = frozenset({"7912 skin customizer", "skin customizer", "presets", "data", "tests", "render"})
_INVALID_FILENAME = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f-\x9f]')
_NAME_LINE = re.compile(r"^([ \t]*Name[ \t]*:[ \t]*)(.*)$", re.IGNORECASE)


class OskExportError(RuntimeError):
    """The preset could not be exported safely; an existing target is untouched."""


@dataclass(frozen=True, slots=True)
class ExportResult:
    path: str
    preset_id: str
    preset_name: str
    skin_name: str
    file_count: int
    byte_count: int
    missing_resources: tuple[str, ...]
    warnings: tuple[str, ...]


def _runtime():
    import skin_customizer as sc
    return sc


def _add_once(items: list[str], message: str) -> None:
    if message not in items:
        items.append(message)


def _display_text(value: Any, fallback: str = "") -> str:
    text = re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", str(value if value is not None else ""))
    return re.sub(r"\s+", " ", text).strip() or fallback


def _clip_component(text: str, limit: int = 180) -> str:
    out, units = [], 0
    for ch in text:
        width = len(ch.encode("utf-16-le", "surrogatepass")) // 2
        if units + width > limit:
            break
        out.append(ch)
        units += width
    return "".join(out).rstrip(" .")


def suggest_export_filename(preset_name: str) -> str:
    """Return a Windows-safe, recognizable default filename for a preset name."""
    name = _INVALID_FILENAME.sub("_", _display_text(preset_name, "Preset"))
    name = re.sub(r"[ .]+$", "", name).strip() or "Preset"
    return _clip_component(f"{BRAND_NAME}{_SKIN_SEPARATOR}{name}") + ".osk"


def _unique_export_filename(preset_name: str, used: set[str]) -> str:
    original = suggest_export_filename(preset_name)[:-4]
    candidate, number = original + ".osk", 1
    while candidate.casefold() in used:
        number += 1
        tail = f" ({number})"
        candidate = _clip_component(original, 180 - len(tail)) + tail + ".osk"
    used.add(candidate.casefold())
    return candidate


def _is_link(path: Path) -> bool:
    return path.is_symlink() or bool(getattr(os.path, "isjunction", lambda _p: False)(path))


def _same_or_inside(path: Path, directory: Path) -> bool:
    child = os.path.normcase(os.path.realpath(os.fspath(path)))
    root = os.path.normcase(os.path.realpath(os.fspath(directory)))
    try:
        return os.path.commonpath((child, root)) == root
    except ValueError:
        return False


def _absolute(value: str | os.PathLike[str]) -> Path:
    return Path(os.path.abspath(os.path.expanduser(os.fspath(value))))


def _require_skin_root(skin_root: str | os.PathLike[str]) -> Path:
    root = _absolute(skin_root)
    if not root.is_dir() or not (root / "skin.ini").is_file():
        raise OskExportError(f"not a skin root with skin.ini: {root}")
    return root


def _load_preset(preset: Mapping[str, Any] | str | os.PathLike[str]) -> tuple[dict[str, Any], Path]:
    if isinstance(preset, Mapping):
        meta = dict(preset)
    else:
        pdir = _absolute(preset)
        file = pdir / "preset.json"
        if not pdir.is_dir() or not file.is_file():
            raise OskExportError(f"preset folder or preset.json not found: {pdir}")
        try:
            meta = json.loads(file.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise OskExportError(f"invalid preset.json in {pdir}: {exc}") from exc
        if not isinstance(meta, dict):
            raise OskExportError(f"preset.json must contain an object: {file}")
        meta["dir"] = str(pdir)
    raw_dir = meta.get("dir")
    if not raw_dir:
        raise OskExportError("preset metadata is missing its preset folder ('dir')")
    pdir = _absolute(raw_dir)
    if not pdir.is_dir():
        raise OskExportError(f"preset folder not found: {pdir}")
    meta["dir"] = str(pdir)
    return meta, pdir


def _reject_protected(destination: Path, protected: tuple[Path, ...]) -> None:
    for source in protected:
        if _same_or_inside(destination, source):
            raise OskExportError(f"output must be outside source directory: {source}")


def _validate_output(output_path: str | os.PathLike[str], protected: tuple[Path, ...]) -> Path:
    if not isinstance(output_path, (str, os.PathLike)):
        raise OskExportError("output path must be a filesystem path")
    destination = _absolute(output_path)
    if destination.suffix.casefold() != ".osk":
        raise OskExportError("output filename must end with .osk")
    if _is_link(destination):
        raise OskExportError("output must not be a symbolic link or junction")
    _reject_protected(destination, protected)
    if destination.exists() and not destination.is_file():
        raise OskExportError(f"output target is not a regular file: {destination}")
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise OskExportError(f"cannot create output directory: {exc}") from exc
    _reject_protected(destination, protected)
    return destination


def _dir_excluded(name: str, top_level: bool) -> bool:
    lower = name.casefold()
    return lower in _UNPUBLISHED_DIRS or (top_level and lower in _PROGRAM_DIRS)


def _is_publishable(rel: PurePosixPath) -> bool:
    parts = rel.parts
    if parts == ("skin.ini",):
        return True
    if not parts or rel.suffix.casefold() not in _SUFFIXES:
        return False
    lower = tuple(part.casefold() for part in parts)
    if lower[0] in _PROGRAM_DIRS or any(part in _UNPUBLISHED_DIRS for part in lower[:-1]):
        return False
    return lower[:2] != ("custom", "orig")


def _is_stage_input(rel: PurePosixPath) -> bool:
    if _is_publishable(rel) or rel.parts == ("tweaks.json",):
        return True
    # Generated texture recipes/manifests are working data only; never archived.
    return (bool(rel.parts) and rel.parts[0].casefold() == "custom"
            and rel.suffix.casefold() in _WORKING_SUFFIXES)


def _regular_file(path: Path) -> bool:
    try:
        return stat.S_ISREG(path.lstat().st_mode)
    except OSError as exc:
        raise OskExportError(f"cannot inspect source file {path}: {exc}") from exc


def _copy_staging(source: Path, staging: Path, warnings: list[str]) -> None:
    for dirpath, dirnames, filenames in os.walk(source, topdown=True, followlinks=False):
        current = Path(dirpath)
        keep_dirs = []
        for name in sorted(dirnames):
            full = current / name
            rel = full.relative_to(source).as_posix()
            if _dir_excluded(name, current == source):
                continue
            if _is_link(full):
                _add_once(warnings, f"Skipped linked directory: {rel}")
                continue
            keep_dirs.append(name)
        dirnames[:] = keep_dirs
        for name in sorted(filenames):
            full = current / name
            rel = PurePosixPath(*full.relative_to(source).parts)
            if _is_link(full):
                _add_once(warnings, f"Skipped symbolic link: {rel.as_posix()}")
                continue
            if not _regular_file(full) or not _is_stage_input(rel):
                continue
            target = staging.joinpath(*rel.parts)
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(full, target)
            except OSError as exc:
                raise OskExportError(f"cannot stage {rel.as_posix()}: {exc}") from exc


def _require_ok(label: str, info: Any) -> Any:
    if isinstance(info, Mapping) and info.get("ok") is False:
        raise OskExportError(f"{label} failed: {info.get('error') or 'unknown error'}")
    return info


def _apply_notes(staging: Path, sc: Any, ns: Any, notes: Any, legacy_fallback: bool,
                 model: Any, missing: list[str], warnings: list[str]) -> None:
    if not isinstance(notes, Mapping):
        raise OskExportError("invalid preset notes metadata")
    studio = notes.get("studio")
    if isinstance(studio, Mapping) and (studio.get("tap") or studio.get("ln")):
        info = ns.apply_schemes(str(staging), studio.get("tap"), studio.get("ln"), dry_run=False)
        _require_ok("Note Studio", info)
        return
    draft = notes.get("studio_draft")
    if (isinstance(draft, Mapping) and draft.get("tap_shape") and draft.get("ln_shape")):
        generated = ns.generate_schemes(str(staging), draft.get("tap_shape"), draft.get("ln_shape"),
                                        draft.get("palette"), tap=True, ln=True)
        info = ns.apply_schemes(str(staging), generated["tap"]["id"], generated["ln"]["id"])
        _require_ok("Note Studio draft", info)
        return

    palette, tap_name, ln_name = notes.get("palette"), notes.get("tap"), notes.get("ln")
    has_notes = ((staging / "Assets" / "Notes").is_dir() or (staging / "Notes").is_dir())
    if (staging / "skin.ini").is_file() and has_notes and palette:
        effective_tap, effective_ln = tap_name, ln_name
        current = sc.current_notes_selection(str(staging))
        if not effective_tap and effective_ln:
            ln_scheme = model.scheme_by_name(palette, effective_ln)
            effective_tap = effective_ln if (ln_scheme and ln_scheme.provides_tap) else (
                current[1] if current else None)
        if not effective_ln and effective_tap:
            tap_scheme = model.scheme_by_name(palette, effective_tap)
            effective_ln = effective_tap if (tap_scheme and tap_scheme.provides_ln) else (
                current[2] if current else None)
        if effective_tap and effective_ln:
            ln_scheme = model.scheme_by_name(palette, effective_ln)
            head_mode = "ln" if (ln_scheme and ln_scheme.has_head) else "tap"
            for chosen in dict.fromkeys((effective_tap, effective_ln)):
                if model.scheme_by_name(palette, chosen) is None:
                    _add_once(missing, f"notes/{palette}/{chosen}")
                    _add_once(warnings, f"notes {palette}/{chosen} (not found in source)")
            info = sc.rewrite_notes(str(staging), palette, effective_tap, effective_ln,
                                    head_mode=head_mode, keep_custom=True)
            _require_ok("Notes", info)
        else:
            _add_once(missing, f"notes/{palette}/{tap_name or ''}/{ln_name or ''}")
            _add_once(warnings, f"notes {palette}/{tap_name}/{ln_name} (incomplete)")
    elif legacy_fallback:
        for name in (tap_name, ln_name):
            if not name:
                continue
            scheme = model.scheme_by_name(palette, name)
            if scheme is None:
                _add_once(missing, f"notes/{palette}/{name}")
                _add_once(warnings, f"notes {palette}/{name} (not found in source)")
            else:
                _require_ok("Notes", sc.apply_scheme(str(staging), scheme))
    else:
        _add_once(missing, f"notes/{palette or ''}/{tap_name or ''}/{ln_name or ''}")
        _add_once(warnings, f"notes {palette}/{tap_name}/{ln_name} (source notes missing)")


def _apply_preset_to_staging(staging: Path, meta: Mapping[str, Any], preset_dir: Path,
                             stable_config: Any) -> tuple[list[str], list[str]]:
    sc = _runtime()
    from data import note_studio as ns
    missing: list[str] = []
    warnings: list[str] = []
    tweaks_dir = preset_dir / "tweaks"
    tweaks_file = tweaks_dir / "tweaks.json"
    include_textures = meta.get("texture_tweaks") is not False
    if tweaks_dir.is_dir():
        if include_textures and meta.get("texture_tweaks") is True and not tweaks_file.is_file():
            _add_once(missing, "tweaks/tweaks.json")
            _add_once(warnings, "texture tweaks snapshot missing")
        info = sc.apply_preset_tweaks(str(staging), str(preset_dir), include_textures=include_textures)
        _require_ok("Tweaks", info)
    elif meta.get("texture_tweaks") is True:
        _add_once(missing, "tweaks")
        _add_once(warnings, "texture tweaks snapshot missing")

    notes, columnwidth = meta.get("notes"), meta.get("columnwidth")
    preset_ini = preset_dir / sc.PRESET_INI
    has_snapshot = preset_ini.is_file()
    model_root = staging if sc._has_categories(str(staging)) else staging / "Assets"
    model = sc.SkinModel(str(model_root))
    if (notes or columnwidth) and has_snapshot:
        info = sc.apply_ini_snapshot(str(staging), {"name": f"preset:{meta.get('name', '')}",
                                                   "file": str(preset_ini)})
        _require_ok("skin.ini snapshot", info)
        if notes:
            _apply_notes(staging, sc, ns, notes, False, model, missing, warnings)
    elif notes:
        if columnwidth:
            _add_once(missing, "columnwidth/skin.ini")
            _add_once(warnings, "column width (snapshot missing)")
        _apply_notes(staging, sc, ns, notes, True, model, missing, warnings)
    elif columnwidth:
        _add_once(missing, "columnwidth/skin.ini")
        _add_once(warnings, "column width (snapshot missing)")

    baseline_restored = bool(notes or (columnwidth and has_snapshot))
    has_custom_note = False
    if tweaks_file.is_file():
        try:
            data = json.loads(tweaks_file.read_text(encoding="utf-8"))
            has_custom_note = bool(((data.get("note_custom") or {}).get("applied") or {}))
        except (OSError, ValueError, AttributeError):
            has_custom_note = False
    if baseline_restored or has_custom_note:
        info = sc.apply_preset_note_custom(str(staging), str(preset_dir), baseline_restored)
        _require_ok("Custom Notes", info)
    if isinstance(notes, Mapping) and not notes.get("studio") and not notes.get("studio_draft"):
        _require_ok("Note Studio state", sc.clear_note_studio_applied(str(staging)))

    score = meta.get("score_percent")
    if score:
        variant = next((item for item in model.score_percent if item["name"] == score), None)
        if variant is None:
            _add_once(missing, f"score-percent/{score}")
            _add_once(warnings, f"score-percent {score} (not found in source)")
        else:
            info = sc.apply_score_percent(str(staging), variant, dry_run=False,
                                          keys=sc._norm_score_percent_keys(meta.get("score_percent_keys"), 4),
                                          stable_config=stable_config)
            _require_ok("Score Percent", info)

    selection = meta.get("selection_mod")
    if selection:
        variant = next((item for item in model.selection_mods if item["name"] == selection), None)
        if variant is None:
            _add_once(missing, f"selection-mod/{selection}")
            _add_once(warnings, f"selection-mod {selection} (not found in source)")
        else:
            _require_ok("Selection Mod", sc.apply_selection_mod(str(staging), variant))

    ring_info = _require_ok("Judgment line", sc.refresh_ring_after_change(str(staging)))
    if isinstance(ring_info, Mapping):
        if ring_info.get("auto_line"):
            error = ring_info.get("auto_line_error") or ring_info.get("error") or ""
            if "circle" in error:
                _add_once(warnings, "judgment line: ring mode needs circle notes — switched to line mode")
            else:
                _add_once(warnings, "judgment line: ring textures could not be regenerated — switched to line mode (%s)" % error)
        stage_info = ring_info.get("stage_light")
        if isinstance(stage_info, Mapping) and stage_info.get("error"):
            _add_once(warnings, f"stage light: {stage_info['error']}")

    has_stage_snapshot = False
    if tweaks_file.is_file():
        try:
            has_stage_snapshot = bool(json.loads(tweaks_file.read_text(encoding="utf-8")).get("stage_light"))
        except (OSError, ValueError, AttributeError):
            has_stage_snapshot = False
    if has_stage_snapshot:
        info = _require_ok("Stage light", sc.sync_stage_light_after_change(str(staging)))
        if isinstance(info, Mapping) and info.get("error"):
            _add_once(warnings, f"stage light: {info['error']}")
    return missing, warnings


def _decode_ini(raw: bytes) -> tuple[str, str, bytes]:
    for bom, encoding in ((codecs.BOM_UTF32_LE, "utf-32-le"), (codecs.BOM_UTF32_BE, "utf-32-be"),
                          (codecs.BOM_UTF8, "utf-8"), (codecs.BOM_UTF16_LE, "utf-16-le"),
                          (codecs.BOM_UTF16_BE, "utf-16-be")):
        if raw.startswith(bom):
            return raw[len(bom):].decode(encoding), encoding, bom
    try:
        return raw.decode("utf-8"), "utf-8", b""
    except UnicodeDecodeError:
        pass
    candidates = [locale.getpreferredencoding(False), "gb18030", "cp1252"]
    tried = set()
    for encoding in candidates:
        key = encoding.casefold().replace("-", "_")
        if not encoding or key in tried or key in {"utf_8", "utf8", "ascii"}:
            continue
        tried.add(key)
        try:
            return raw.decode(encoding), encoding, b""
        except (UnicodeDecodeError, LookupError):
            continue
    raise OskExportError("skin.ini has an unsupported text encoding")


def _split_ending(line: str) -> tuple[str, str]:
    for ending in ("\r\n", "\n", "\r"):
        if line.endswith(ending):
            return line[:-len(ending)], ending
    return line, ""


def _set_general_name(raw: bytes, name: str) -> bytes:
    text, encoding, bom = _decode_ini(raw)
    lines = text.splitlines(keepends=True)
    default = "\r\n" if "\r\n" in text else ("\r" if "\r" in text and "\n" not in text else "\n")
    in_general, header_index, replaced = False, None, False
    for index, line in enumerate(lines):
        body, ending = _split_ending(line)
        stripped = body.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_general:
                break
            in_general = stripped[1:-1].strip().casefold() == "general"
            if in_general:
                header_index = index
            continue
        if in_general:
            match = _NAME_LINE.match(body)
            if match:
                lines[index] = match.group(1) + name + ending
                replaced = True
    if not replaced:
        if header_index is not None:
            _, ending = _split_ending(lines[header_index])
            if not ending:
                lines[header_index] += default
                ending = default
            lines.insert(header_index + 1, "Name: " + name + ending)
        else:
            lines.insert(0, f"[General]{default}Name: {name}{default}{default}")
    updated = "".join(lines)
    try:
        return bom + updated.encode(encoding)
    except UnicodeEncodeError as exc:
        raise OskExportError(f"skin.ini encoding {encoding} cannot represent the exported skin name") from exc


def _collect_archive(staging: Path) -> list[tuple[str, Path]]:
    entries = []
    for dirpath, dirnames, filenames in os.walk(staging, topdown=True, followlinks=False):
        current = Path(dirpath)
        dirnames[:] = sorted(name for name in dirnames
                             if not _dir_excluded(name, current == staging)
                             and not _is_link(current / name))
        for name in sorted(filenames):
            full = current / name
            rel = PurePosixPath(*full.relative_to(staging).parts)
            if _is_link(full) or not _is_publishable(rel):
                continue
            if not _regular_file(full):
                raise OskExportError(f"generated output is not a regular file: {rel.as_posix()}")
            entries.append((rel.as_posix(), full))
    entries.sort(key=lambda item: (item[0] != "skin.ini", item[0].casefold(), item[0]))
    if not entries or entries[0][0] != "skin.ini":
        raise OskExportError("staging skin.ini is missing")
    for archive_name, _ in entries:
        _validate_archive_name(archive_name)
    return entries


def _validate_archive_name(name: str) -> None:
    parts = name.split("/")
    if (not name or name.startswith("/") or "\\" in name or ":" in name
            or any(part in ("", ".", "..") for part in parts)
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in name)
            or PurePosixPath(name).is_absolute()):
        raise OskExportError(f"unsafe archive entry name: {name!r}")


def _commit(temp_path: str, destination: Path) -> None:
    os.replace(temp_path, destination)


def _write_archive_atomic(entries: list[tuple[str, Path]], destination: Path) -> int:
    fd, temp_name = tempfile.mkstemp(prefix=".osk-export-", suffix=".tmp", dir=str(destination.parent))
    os.close(fd)
    try:
        with zipfile.ZipFile(temp_name, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for archive_name, file_path in entries:
                _validate_archive_name(archive_name)
                archive.write(file_path, arcname=archive_name)
        with zipfile.ZipFile(temp_name, "r") as archive:
            broken = archive.testzip()
            if broken is not None:
                raise OskExportError(f"archive integrity check failed: {broken}")
        with open(temp_name, "r+b") as stream:
            os.fsync(stream.fileno())
        size = os.path.getsize(temp_name)
        _commit(temp_name, destination)
        return size
    except BaseException:
        try:
            if os.path.exists(temp_name):
                os.remove(temp_name)
        except OSError:
            pass
        raise


def export_preset(skin_root: str | os.PathLike[str], preset: Mapping[str, Any] | str | os.PathLike[str],
                  output_path: str | os.PathLike[str], *, stable_config: Any = None) -> ExportResult:
    """Apply one preset to a disposable skin copy and atomically write its standalone .osk."""
    try:
        source = _require_skin_root(skin_root)
        meta, preset_dir = _load_preset(preset)
        destination = _validate_output(output_path, (source, preset_dir))
    except OskExportError:
        raise
    except (OSError, TypeError) as exc:
        raise OskExportError(str(exc)) from exc

    preset_id = _display_text(meta.get("id"), preset_dir.name)
    preset_name = _display_text(meta.get("name"), preset_id or "Preset")
    skin_name = f"{BRAND_NAME}{_SKIN_SEPARATOR}{preset_name}"
    try:
        with tempfile.TemporaryDirectory(prefix="7912-osk-export-") as td:
            staging = Path(td) / "skin"
            staging.mkdir()
            warnings: list[str] = []
            _copy_staging(source, staging, warnings)
            ini_path = staging / "skin.ini"
            if not ini_path.is_file():
                raise OskExportError("skin root has no regular skin.ini")
            missing, apply_warnings = _apply_preset_to_staging(staging, meta, preset_dir, stable_config)
            for warning in apply_warnings:
                _add_once(warnings, warning)
            try:
                ini_path.write_bytes(_set_general_name(ini_path.read_bytes(), skin_name))
            except OSError as exc:
                raise OskExportError(f"cannot set exported skin name: {exc}") from exc
            entries = _collect_archive(staging)
            size = _write_archive_atomic(entries, destination)
    except OskExportError:
        raise
    except Exception as exc:
        raise OskExportError(f"could not export preset {preset_name!r}: {exc}") from exc
    return ExportResult(path=str(destination), preset_id=str(preset_id), preset_name=preset_name,
                        skin_name=skin_name, file_count=len(entries), byte_count=size,
                        missing_resources=tuple(missing), warnings=tuple(warnings))


def export_all_presets(skin_root: str | os.PathLike[str], presets_dir: str | os.PathLike[str],
                       output_dir: str | os.PathLike[str], *, stable_config: Any = None) -> list[ExportResult]:
    """Export every preset returned by the app's loader into output_dir, one .osk each."""
    try:
        source = _require_skin_root(skin_root)
        presets_root = _absolute(presets_dir)
        if not presets_root.is_dir():
            raise OskExportError(f"presets folder not found: {presets_root}")
        destination_dir = _absolute(output_dir)
        if _is_link(destination_dir) or (destination_dir.exists() and not destination_dir.is_dir()):
            raise OskExportError(f"output folder is not a regular directory: {destination_dir}")
        _reject_protected(destination_dir, (source, presets_root))
        destination_dir.mkdir(parents=True, exist_ok=True)
        _reject_protected(destination_dir, (source, presets_root))
        presets = _runtime().load_presets(str(presets_root))
    except OskExportError:
        raise
    except (OSError, TypeError) as exc:
        raise OskExportError(str(exc)) from exc
    results, used = [], set()
    for meta in presets:
        name = _display_text(meta.get("name"), _display_text(meta.get("id"), "Preset"))
        output = destination_dir / _unique_export_filename(name, used)
        results.append(export_preset(source, meta, output, stable_config=stable_config))
    return results
