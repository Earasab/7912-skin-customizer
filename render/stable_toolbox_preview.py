# -*- coding: utf-8 -*-
"""Stable preview adapter for the vendored OSU-Toolbox v0.3.3 renderer (MIT, see vendor/NOTICE-OSU-Toolbox.txt)."""
import os
import shutil
import sys
import tempfile
import time

_PAINTER = None
_VENDOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor")
BACKEND_NAME = "OSU-Toolbox v0.3.3 · Stable legacy"
FRAME_WIDTH = 640


def _painter():
    global _PAINTER
    if _PAINTER is None:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
            sys.path.insert(0, _VENDOR)
        from osu_toolbox import configure_runtime
        from osu_toolbox.render.renderer import ManiaRenderer
        from osu_toolbox.skin.ini import load_skin_config
        from osu_toolbox.video.ffmpeg import render_frame_state
        _PAINTER = (configure_runtime, load_skin_config, ManiaRenderer, render_frame_state)
    return _PAINTER


class StableToolboxBackend:
    """Owns one real OSU-Toolbox ManiaRenderer at a time; never falls back to Pillow."""

    def __init__(self):
        self._signature = None
        self._renderer = None
        self._config = None
        self._draft_root = None
        self.last_effective_root = None
        self.renderer_builds = 0
        self.last_render_ms = None

    def invalidate(self):
        self._signature = None

    def close(self):
        self._signature = None
        self._renderer = None
        self._config = None
        if self._draft_root and os.path.isdir(self._draft_root):
            shutil.rmtree(self._draft_root, ignore_errors=True)
        self._draft_root = None

    @staticmethod
    def _draft_signature(draft):
        if not draft:
            return None
        images = tuple(sorted((str(k), os.path.abspath(p), os.stat(p).st_mtime_ns, os.stat(p).st_size)
                              for k, p in (draft.get("images") or {}).items()))
        ini = tuple(sorted((str(k), str(v)) for k, v in (draft.get("ini") or {}).items()))
        return images, ini

    def _materialize(self, root, keys, draft):
        """Project a read-only real skin plus unsaved image/ini edits into a private temp root."""
        if self._draft_root and os.path.isdir(self._draft_root):
            shutil.rmtree(self._draft_root, ignore_errors=True)
        self._draft_root = tempfile.mkdtemp(prefix="7912-stable-draft-")
        ignore = shutil.ignore_patterns("7912 Skin Customizer", "__pycache__", ".git")
        shutil.copytree(root, self._draft_root, dirs_exist_ok=True, ignore=ignore)
        _, load_skin_config, _, _ = _painter()
        config = load_skin_config(self._draft_root, keys)
        images = draft.get("images") or {}
        mapped = set()
        for attr in ("note", "note_head", "note_body", "note_tail"):
            for ref in getattr(config, attr, ()) or ():
                base = os.path.basename(ref.replace("\\", "/"))
                if base in images:
                    target = os.path.join(self._draft_root, *ref.replace("\\", "/").split("/")) + ".png"
                    if os.path.isfile(target):
                        shutil.copyfile(images[base], target)
                        mapped.add(base)
        # Candidate caches can contain images for column types the current Stable K-layout never references (e.g. S art at 4K).
        ini_values = draft.get("ini") or {}
        if ini_values:
            from data.ini_model import SkinIni
            ini = SkinIni.load(os.path.join(root, "skin.ini"))
            for section in ini.mania_sections():
                for key, value in ini_values.items():
                    section.set(key, str(value))
            ini.save(os.path.join(self._draft_root, "skin.ini"))
        return self._draft_root

    def _load(self, root, keys, width, height, draft=None, draft_sig=None):
        root = os.path.abspath(root)
        try:
            stamp = os.stat(os.path.join(root, "skin.ini")).st_mtime_ns
        except OSError:
            stamp = None
        signature = (os.path.normcase(root), keys, width, height, stamp, draft_sig)
        if signature == self._signature and self._renderer is not None:
            return self._renderer, self._config
        configure_runtime, load_skin_config, ManiaRenderer, _ = _painter()
        configure_runtime(
            width=width, height=height, compatibility_mode="stable-replay",
            show_health_bar=True, show_barlines=True, show_song_progress="pie",
            show_hit_error=True, show_warning_arrow=True, show_hold_tail=True,
            receptor_pressed=False,
        )
        effective = self._materialize(root, keys, draft) if draft else root
        config = load_skin_config(effective, keys)
        renderer = ManiaRenderer(width, height, keys, config)
        self._signature = signature
        self._renderer = renderer
        self._config = config
        self.last_effective_root = effective
        self.renderer_builds += 1
        return renderer, config

    def render(self, root, keys, aspect, elapsed_ms, draft=None):
        width = FRAME_WIDTH
        height = max(2, int(round(width / float(aspect) / 2.0)) * 2)
        draft_sig = self._draft_signature(draft)
        renderer, config = self._load(root, int(keys), width, height, draft, draft_sig)
        _, _, _, render_frame_state = _painter()
        state = self._demo_state(renderer, int(keys), float(elapsed_ms))
        started = time.perf_counter()
        frame = render_frame_state(renderer, config, state)
        self.last_render_ms = (time.perf_counter() - started) * 1000.0
        return frame

    @staticmethod
    def _demo_state(renderer, keys, elapsed_ms):
        """A built-in falling-note sample for skin inspection, not a beatmap or replay."""
        cycle = 2600.0
        top, judge = float(renderer.y_top), float(renderer.y_judge)
        travel = judge - top
        notes = []
        pressed = []
        lights = [None] * keys
        for col in range(keys):
            phase = ((elapsed_ms + cycle * col / float(keys)) % cycle) / cycle
            y = top + travel * phase
            is_hold = col % 3 == 0
            age = (elapsed_ms + col * 137.0) % 1000.0
            note = {"col": col, "y": y, "is_hold": is_hold, "animation_age_ms": age}
            if is_hold:
                note.update({
                    "tail_y": y - travel * 0.28, "is_holding": False,
                    "head_animation_age_ms": age, "tail_animation_age_ms": age,
                    "hold_animation_age_ms": age,
                })
            notes.append(note)
            if phase >= 0.94:
                pressed.append(col)
                lights[col] = (1.0, 1.0, age)
        barlines = [top + travel * fraction for fraction in (0.18, 0.42, 0.67, 0.91)]
        score_progress = (elapsed_ms % cycle) / cycle
        return {
            "time_ms": elapsed_ms, "notes": notes, "barlines": barlines,
            "pressed_cols": tuple(pressed), "key_light_states": lights,
            "combo_burst_event_index": 0, "score": "123,456", "combo": 87,
            "acc": 98.76, "progress": score_progress, "health": 1.0,
            "is_demo": True,
        }
