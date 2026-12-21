# -*- coding: utf-8 -*-
"""The Stable dock must delegate to the real vendored OSU-Toolbox renderer, with attribution intact."""
import hashlib
import json
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from render.stable_toolbox_preview import StableToolboxBackend
VENDOR = os.path.join(HERE, "vendor")
REAL_SKIN = os.path.dirname(HERE)


class StableToolboxBackendTests(unittest.TestCase):
    def test_vendored_sources_match_recorded_mit_snapshot(self):
        manifest = json.load(open(os.path.join(VENDOR, "OSU-Toolbox-v0.3.3.files.json"), encoding="utf-8"))
        self.assertEqual(manifest["tag"], "v0.3.3")
        self.assertEqual(manifest["commit"], "616a86536c24c836506eda04c906af671276513e")
        self.assertGreaterEqual(len(manifest["files"]), 18)
        for rel, digest in manifest["files"].items():
            with self.subTest(rel=rel):
                with open(os.path.join(VENDOR, rel), "rb") as handle:
                    self.assertEqual(hashlib.sha256(handle.read()).hexdigest(), digest)
        license_text = open(os.path.join(VENDOR, "LICENSE-OSU-Toolbox.txt"), encoding="utf-8").read()
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 Difficile", license_text)

    def test_real_skin_frame_is_produced_by_upstream_renderer(self):
        from osu_toolbox.video.ffmpeg import render_frame_state
        backend = StableToolboxBackend()
        frame = backend.render(REAL_SKIN, 4, 16 / 9, 0.0)
        renderer = backend._renderer
        self.assertEqual(type(renderer).__module__, "osu_toolbox.render.renderer")
        self.assertEqual(type(renderer).__name__, "ManiaRenderer")
        self.assertEqual(frame.shape, (360, 640, 3))
        self.assertEqual(str(frame.dtype), "uint8")
        self.assertGreater(int(frame.max()) - int(frame.min()), 180)
        self.assertGreater(len(np.unique(frame.reshape(-1, 3), axis=0)), 40)
        self.assertEqual(backend.renderer_builds, 1)
        self.assertGreater(backend.last_render_ms, 0.0)
        # The adapter adds only the built-in inspection timeline. Pixel composition is exactly upstream's production draw order.
        state = backend._demo_state(renderer, 4, 0.0)
        expected = render_frame_state(renderer, backend._config, state)
        self.assertTrue(np.array_equal(frame, expected))

    def test_demo_timeline_animates_and_reuses_one_renderer(self):
        backend = StableToolboxBackend()
        first = backend.render(REAL_SKIN, 4, 16 / 9, 0.0)
        moving = backend.render(REAL_SKIN, 4, 16 / 9, 650.0)
        self.assertEqual(backend.renderer_builds, 1)
        self.assertGreater(int(np.any(first != moving, axis=2).sum()), 500)

    def test_key_count_aspect_and_explicit_invalidation_rebuild(self):
        backend = StableToolboxBackend()
        wide = backend.render(REAL_SKIN, 4, 16 / 9, 100.0)
        self.assertEqual(wide.shape, (360, 640, 3))
        odd = backend.render(REAL_SKIN, 7, 5 / 3, 100.0)
        self.assertEqual(odd.shape, (384, 640, 3))
        self.assertEqual(backend._renderer.key_count, 7)
        self.assertEqual(backend.renderer_builds, 2)
        backend.invalidate()
        again = backend.render(REAL_SKIN, 7, 5 / 3, 100.0)
        self.assertEqual(backend.renderer_builds, 3)
        self.assertTrue(np.array_equal(odd, again))

    def test_unsaved_ini_and_image_drafts_are_real_upstream_renders_without_writing_skin(self):
        import tempfile
        from PIL import Image
        backend = StableToolboxBackend()
        first = backend.render(REAL_SKIN, 4, 16 / 9, 0.0)
        original_ini = open(os.path.join(REAL_SKIN, "skin.ini"), "rb").read()
        with tempfile.TemporaryDirectory(prefix="stable-draft-source-") as src:
            png = os.path.join(src, "draft-note1.png")
            Image.new("RGBA", (237, 214), (255, 40, 220, 255)).save(png)
            draft = {"images": {"mania-note1": png, "mania-noteS": png}, "ini": {"HitPosition": "430", "LightPosition": "430"}}
            second = backend.render(REAL_SKIN, 4, 16 / 9, 0.0, draft=draft)
            self.assertEqual(backend.renderer_builds, 2)
            self.assertNotEqual(os.path.normcase(backend.last_effective_root), os.path.normcase(os.path.abspath(REAL_SKIN)))
            self.assertTrue(backend.last_effective_root.startswith(tempfile.gettempdir()))
            projected = open(os.path.join(backend.last_effective_root, "skin.ini"), encoding="utf-8").read()
            self.assertIn("HitPosition: 430", projected)
            actual = backend._config.note[0].replace("\\", "/") + ".png"
            with open(os.path.join(backend.last_effective_root, actual), "rb") as f: saved = f.read()
            with open(png, "rb") as f: self.assertEqual(saved, f.read())
            self.assertNotEqual(int(np.any(first != second, axis=2).sum()), 0)
            self.assertEqual(open(os.path.join(REAL_SKIN, "skin.ini"), "rb").read(), original_ini)
            same = backend.render(REAL_SKIN, 4, 16 / 9, 50.0, draft=draft)
            self.assertEqual(backend.renderer_builds, 2)
            self.assertGreater(len(np.unique(same.reshape(-1, 3), axis=0)), 40)
        temp_path = backend.last_effective_root
        backend.close()
        self.assertFalse(os.path.exists(temp_path))

    def test_bad_skin_raises_instead_of_falling_back_to_pillow(self):
        backend = StableToolboxBackend()
        with self.assertRaises(Exception) as caught:
            backend.render(os.path.join(HERE, "no-such-skin-root"), 4, 16 / 9, 0.0)
        self.assertIn("skin directory", str(caught.exception).lower())
        self.assertIsNone(backend._renderer)


if __name__ == "__main__":
    unittest.main()
