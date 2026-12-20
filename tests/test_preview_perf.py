# -*- coding: utf-8 -*-
"""Preview-only cache/render regressions (synthetic state and disposable directories)."""
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from data import note_studio as ns


class PreviewPerf(unittest.TestCase):
    def setUp(self):
        ns.clear_preview_cache()
        self.tmp = tempfile.mkdtemp(prefix="dev9-preview-perf-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        st = ns._empty_state()
        self.tap = ns.shape_by_name(st, "Tap- bold", "tap")
        self.ln = ns.shape_by_name(st, "LN- circle", "ln")
        self.palette = copy.deepcopy(ns.palette_by_id(st, "pastel"))

    def render(self, name, palette):
        out = os.path.join(self.tmp, name)
        ov = ns.preview_overrides(self.tmp, out, tap_shape=self.tap, ln_shape=self.ln,
                                  tap_palette=palette, ln_palette=palette,
                                  ln_body_clip=("top", ns.LN_PREVIEW_SLICE_ROWS))
        return ov, out

    def test_ln_head_skips_obsolete_tap_head_and_unique_outputs(self):
        real_tap, real_head, real_body = ns.render_tap_image, ns.render_ln_head, ns.render_ln_body
        with mock.patch.object(ns, "render_tap_image", side_effect=real_tap) as pt, \
                mock.patch.object(ns, "render_ln_head", side_effect=real_head) as ph, \
                mock.patch.object(ns, "render_ln_body", side_effect=real_body) as pb:
            ov, out = self.render("cold", self.palette)
        self.assertEqual((pt.call_count, ph.call_count, pb.call_count), (3, 3, 3))
        self.assertEqual(len(ov), 9)
        self.assertEqual(len(list(Path(out).glob("*.png"))), 9)
        for typ in ns.TAP_TYPES:
            base = ns.NOTE_BASE[typ]
            self.assertEqual(Image.open(ov[base]).tobytes(), real_tap(self.tap, self.palette, typ, "tap").tobytes())
            self.assertEqual(Image.open(ov[base + "H"]).tobytes(), real_head(self.ln, self.palette, typ).tobytes())
            self.assertEqual(Image.open(ov[base + "L"]).tobytes(), real_body(
                self.ln, self.palette, typ, max_rows=ns.LN_PREVIEW_SLICE_ROWS, slice_from="top").tobytes())

    def test_changed_tap_slot_only_rerenders_that_type(self):
        self.render("a", self.palette)
        palette = copy.deepcopy(self.palette)
        palette["colors"]["2"] = "#112233cc"
        real_tap, real_head, real_body = ns.render_tap_image, ns.render_ln_head, ns.render_ln_body
        with mock.patch.object(ns, "render_tap_image", side_effect=real_tap) as pt, \
                mock.patch.object(ns, "render_ln_head", side_effect=real_head) as ph, \
                mock.patch.object(ns, "render_ln_body", side_effect=real_body) as pb:
            _ov, out = self.render("b", palette)
        self.assertEqual((pt.call_count, ph.call_count, pb.call_count), (1, 0, 0))
        self.assertEqual(len(list(Path(out).glob("*.png"))), 9)

    def test_changed_ln_body_slot_only_rerenders_that_body(self):
        self.render("a", self.palette)
        palette = copy.deepcopy(self.palette)
        palette["colors"]["2L"] = "#112233cc"
        real_tap, real_head, real_body = ns.render_tap_image, ns.render_ln_head, ns.render_ln_body
        with mock.patch.object(ns, "render_tap_image", side_effect=real_tap) as pt, \
                mock.patch.object(ns, "render_ln_head", side_effect=real_head) as ph, \
                mock.patch.object(ns, "render_ln_body", side_effect=real_body) as pb:
            ov2, out2 = self.render("b", palette)
        self.assertEqual((pt.call_count, ph.call_count, pb.call_count), (0, 0, 1))
        self.assertEqual(Image.open(ov2["mania-note2L"]).tobytes(), ns.render_ln_body(self.ln, palette, "2", max_rows=8192).tobytes())
        self.assertEqual(Image.open(ov2["mania-note1L"]).tobytes(), ns.render_ln_body(self.ln, self.palette, "1", max_rows=8192).tobytes())

    def test_override_cache_lru_evicts_directories(self):
        from collections import OrderedDict
        from data import note_studio_ui as ui
        tab = object.__new__(ui.NotesTab)
        tab._preview_cache = OrderedDict()
        tab._designer_preview_cache = OrderedDict()
        tab._preview_cache_dirs = {}
        tab._designer_cache_dirs = {}
        tab._preview_dir = os.path.join(self.tmp, "previews")
        os.makedirs(tab._preview_dir)
        tab._preview_serial = 0
        tab._pending_cache_drops = []
        cache, dirs = tab._preview_cache, tab._preview_cache_dirs

        def build(sub):
            os.makedirs(sub)
            path = os.path.join(sub, "x.png")
            Path(path).write_bytes(b"x")
            return {"x": path}
        limit = ui.PREVIEW_CACHE_LIMIT
        for i in range(limit + 3):
            tab._cached_overrides(cache, dirs, "t", "k%d" % i, build)
        self.assertEqual(len(cache), limit)
        self.assertEqual(len(dirs), limit)
        self.assertEqual(len(tab._pending_cache_drops), 3)
        self.assertEqual(len(list(Path(tab._preview_dir).iterdir())), limit)
        self.assertTrue(all(not os.path.exists(p) for p in tab._pending_cache_drops))
        first_live = next(iter(cache))
        hit = tab._cached_overrides(cache, dirs, "t", first_live, lambda _sub: self.fail("cache miss"))
        self.assertEqual(hit["x"], os.path.join(dirs[first_live], "x.png"))
        self.assertEqual(next(reversed(cache)), first_live)

    def test_png_cache_is_bounded(self):
        self.assertLessEqual(ns._PREVIEW_PNG_CACHE_LIMIT, 8 * 1024 * 1024)
        ns._PREVIEW_PNG_CACHE_BYTES = ns._PREVIEW_PNG_CACHE_LIMIT
        ns._preview_png(("new",), lambda: Image.new("RGBA", (4, 4), "red"))
        self.assertLessEqual(ns._PREVIEW_PNG_CACHE_BYTES, ns._PREVIEW_PNG_CACHE_LIMIT)
        ns.clear_preview_cache()
        self.assertEqual(ns._PREVIEW_PNG_CACHE_BYTES, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
