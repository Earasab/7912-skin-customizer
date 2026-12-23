# -*- coding: utf-8 -*-
"""Rebuilt 128px LN geometry, per-shape baselines, and native-alpha Percy scaling."""
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data import note_studio as ns

PALETTE = ns.BUILTIN_PALETTES["pastel"]


class LnGeometry128Tests(unittest.TestCase):
    def render(self, name, width=None, **kwargs):
        shape = ns.BUILTIN_SHAPES[name]
        if width is not None:
            shape = dict(shape, width=float(width))
        return ns.render_ln_body(shape, PALETTE, "1", **kwargs)

    def alpha(self, name, width=None, **kwargs):
        return np.asarray(self.render(name, width, **kwargs).getchannel("A"))

    def test_all_ln_canvases_are_128_wide_and_keep_full_native_height(self):
        self.assertEqual(ns.LN_TEXTURE_W, 128)
        for name in ns.BUILTIN_LN_SHAPES:
            im = self.render(name)
            self.assertEqual(im.width, 128, name)
            self.assertIn(im.height, (1, ns.LN_HEIGHT), name)

    def test_rebuilt_baselines_keep_each_shape_at_the_barline(self):
        expected = {"LN- square": 28, "LN- gradient": 32, "LN- nail": 28, "LN- percy": 128,
                    "LN- circle": 52, "LN- classic": 0, "LN- line": 27, "LN- dash": 24}
        for name, top in expected.items():
            rows = np.where(self.alpha(name).max(axis=1) > 0)[0]
            self.assertEqual(int(rows[0]), top, name)
            if name != "LN- classic":
                self.assertEqual(int(rows[-1]), ns.LN_HEIGHT - 1, name)

    def test_square_is_rebuilt_as_plain_body_from_row28_while_gradient_uses_native_fade(self):
        square = self.alpha("LN- square")
        self.assertEqual(int(square[:28].max()), 0)
        self.assertEqual(set(np.unique(square[28:, 3:125]).tolist()), {128})
        gradient = self.alpha("LN- gradient")
        self.assertEqual(int(gradient[:32].max()), 0)
        self.assertEqual(int(gradient[32].max()), 3, "gradient starts with its faint native tip")
        self.assertEqual(int(gradient[197:].max()), 128)
        peak_rows = gradient.max(axis=1)
        self.assertTrue(np.all(np.diff(peak_rows[32:198].astype(np.int16)) >= 0))

    def test_circle_and_line_are_rebuilt_round_caps_at_their_baselines(self):
        for name, top, diameter in (("LN- circle", 52, 102), ("LN- line", 27, 19)):
            alpha = self.alpha(name).astype(np.int32)
            peak = float(alpha.max())
            r = diameter / 2.0
            sums = alpha.sum(axis=1) / peak
            self.assertEqual(int(np.where(alpha.max(axis=1) > 0)[0][0]), top, name)
            self.assertEqual(int(sums[:top].max()), 0, name)
            monotone = sums[top:top + int(r)]
            self.assertTrue(np.all(np.diff(monotone) >= -1.01), name)
            self.assertAlmostEqual(float(sums[top + int(r)]), float(diameter), delta=0.51, msg=name)
            self.assertAlmostEqual(float(sums[-1]), float(diameter), delta=0.01, msg=name)
            mid = top + int(round(r / 2.0))
            self.assertAlmostEqual(float(sums[mid]), 2.0 * r * np.sqrt(3.0) / 2.0, delta=1.5, msg=name)

    def test_visible_tail_endpoint_never_drifts_with_width(self):
        # The tail must stay at the same top row for every width percentage: width changes radius/diameter only.
        expected = {"LN- circle": 52, "LN- line": 27, "LN- dash": 24, "LN- percy": 28}
        sampled = (1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 29, 40, 50, 60, 75, 80, 90, 95, 97, 100)
        for name, top in expected.items():
            widths = range(1, 101) if name in ("LN- circle", "LN- line") else sampled
            for pct in widths:
                alpha = self.alpha(name, pct, percy_throw_px=0) if name == "LN- percy" else self.alpha(name, pct)
                peaks = alpha.max(axis=1)
                peak = int(peaks.max())
                self.assertGreater(peak, 0, (name, pct))
                self.assertEqual(int(np.where(peaks > 0)[0][0]), top, (name, pct))
                self.assertGreaterEqual(int(peaks[top]), peak * 0.85 - 0.5,
                                        "%s at %d%% has a fading tip that looks shorter" % (name, pct))
                if name != "LN- dash":
                    self.assertEqual(int(peaks[-1]), peak, (name, pct, "solid body reaches the canvas end"))

    def test_rebuilt_circle_and_line_caps_shrink_proportionally_at_narrow_widths(self):
        for name, top in (("LN- circle", 52), ("LN- line", 27)):
            for pct, diameter in ((3, 4), (6, 8), (29, 37), (97, 124)):
                alpha = self.alpha(name, pct).astype(np.int32)
                peak = float(alpha.max())
                r = diameter / 2.0
                sums = alpha.sum(axis=1) / peak
                rows = np.where(alpha.max(axis=1) > 0)[0]
                self.assertEqual(int(rows[0]), top, (name, pct))
                mid = top + int(round(r / 2.0))
                self.assertAlmostEqual(float(sums[mid]), 2.0 * r * np.sqrt(3.0) / 2.0, delta=1.5, msg=(name, pct))
                self.assertAlmostEqual(float(sums[top + int(np.ceil(r)) + 1]), float(diameter), delta=0.51, msg=(name, pct))
                self.assertAlmostEqual(float(sums[-1]), float(diameter), delta=0.01, msg=(name, pct))

    def test_default_visible_widths_follow_128px_canvas(self):
        expected = {"LN- line": 19, "LN- dash": 19, "LN- square": 122, "LN- gradient": 122,
                    "LN- nail": 102, "LN- percy": 104, "LN- circle": 102}
        for name, width in expected.items():
            alpha = self.alpha(name)
            cols = np.where(alpha.max(axis=0) > 0)[0]
            if name in ("LN- line", "LN- dash"):
                # Odd diameter has half-covered antialias columns at both outer edges.
                self.assertEqual(len(cols), width + 1, name)
                row = alpha[{"LN- line": 27, "LN- dash": 24}[name] + 9]
                self.assertAlmostEqual(float(row.sum()) / float(alpha.max()), float(width), delta=0.01)
            else:
                self.assertEqual(len(cols), width, name)
            self.assertEqual((int(cols[0]), int(cols[-1])), ((128 - len(cols)) // 2, (128 + len(cols)) // 2 - 1), name)

    def test_dash_caps_are_round_and_keep_vertical_rhythm(self):
        alpha = self.alpha("LN- dash")
        rows = np.where(alpha.max(axis=1) > 0)[0]
        starts = [int(rows[0])] + [int(rows[i]) for i in range(1, len(rows)) if rows[i] > rows[i - 1] + 1]
        self.assertEqual(starts[0], 24)
        self.assertTrue(all(37 <= b - a <= 38 for a, b in zip(starts, starts[1:])))
        self.assertEqual(len(starts), 875)
        self.assertEqual(starts[-1], 32799)
        first = alpha[24:24 + 19].sum(axis=1) / 255.0
        self.assertLess(first[0], 8.0)
        self.assertAlmostEqual(float(first[9]), 19.0, delta=0.51)
        self.assertAlmostEqual(float(first[0]), float(first[18]), delta=0.1)

    def test_narrow_rebuilt_dashes_stay_round_instead_of_becoming_tall_points(self):
        alpha = self.alpha("LN- dash", 6)
        cols = np.where(alpha.max(axis=0) > 0)[0]
        self.assertEqual(len(cols), 8)
        first = alpha[24:24 + 8].sum(axis=1) / float(alpha.max())
        self.assertLess(first[0], 4.0)
        self.assertAlmostEqual(float(first[4]), 8.0, delta=0.51)
        self.assertEqual(int(alpha[32:61].max()), 0)
        self.assertGreater(int(alpha[61:69].max()), 0)

    def test_nail_is_rebuilt_smooth_pointed_cone_from_row28(self):
        alpha = self.alpha("LN- nail")
        sums = alpha[:128].sum(axis=1) / float(alpha.max())
        self.assertEqual(int(alpha[:28].max()), 0)
        self.assertLess(sums[28], 4.0)
        self.assertTrue(np.all(np.diff(sums[28:92]) > 0))
        self.assertAlmostEqual(float(sums[94]), 102.0, delta=0.01)
        self.assertGreater(float(sums[48]), float(sums[33]) * 3.0)
        self.assertGreater(len(np.unique(alpha[28:98])), 16, "diagonal must carry antialiased coverage levels")
        self.assertLess(float(np.abs(np.diff(sums[28:94])).max()), 1.7)

    def test_percy_zero_is_native_alpha_baseline_and_throw_is_purely_additive(self):
        self.assertEqual(ns.PERCY_DEFAULT_THROW, 100)
        baseline = self.alpha("LN- percy", percy_throw_px=0)
        default = self.alpha("LN- percy")
        self.assertEqual(int(np.where(baseline.max(axis=1) > 0)[0][0]), 28)
        self.assertEqual(int(np.where(default.max(axis=1) > 0)[0][0]), 128)
        for px in (0, 1, 50, 95, 96, 100, 200):
            alpha = self.alpha("LN- percy", percy_throw_px=px)
            rows = np.where(alpha.max(axis=1) > 0)[0]
            self.assertEqual(int(rows[0]), 28 + px, px)
            self.assertEqual(int(alpha[-1].max()), 128, px)
        self.assertEqual(default[128:378].tobytes(), baseline[28:278].tobytes())
        self.assertEqual(baseline[:28].max(), 0)

    def test_percy_scales_original_alpha_silhouette_proportionally_with_width(self):
        for pct, width, cap_rows in ((6, 8, 3), (29, 37, 15), (97, 124, 48)):
            alpha = self.alpha("LN- percy", pct, percy_throw_px=0)
            cols = np.where(alpha.max(axis=0) > 0)[0]
            rows = np.where(alpha.max(axis=1) > 0)[0]
            self.assertEqual(len(cols), width, pct)
            self.assertEqual(int(rows[0]), 28, pct)
            coverage = alpha.sum(axis=1) / float(alpha.max())
            shoulder = next(y for y in range(28, len(coverage))
                            if coverage[y] >= width - 0.05 and np.all(coverage[y:y + 3] >= width - 0.1))
            self.assertEqual(shoulder - 28, cap_rows, pct)
            self.assertEqual(int(alpha[-1].max()), 128, pct)

    def test_percy_default_uses_original_alpha_silhouette_shifted_by_throw(self):
        percy = self.alpha("LN- percy")
        legacy = ns.load_mask("ln_percy.png")
        top = int(np.argmax(legacy.max(axis=1) > 0))
        available = ns.LN_HEIGHT - 28 - 100
        expected = np.clip(np.rint(legacy[top:top + available] * (128.0 / 255.0)), 0, 255).astype(np.uint8)
        self.assertEqual(top, 95)
        self.assertEqual(int(percy[:128].max()), 0)
        self.assertEqual(int(percy[128:, :12].max()), 0)
        self.assertEqual(int(percy[128:, 116:].max()), 0)
        self.assertEqual(percy[128:, 12:116].tobytes(), expected.tobytes(), "Percy keeps its original silhouette")
        self.assertEqual(set(np.unique(percy).tolist()), {0, 128})
        cols = np.where(percy.max(axis=0) > 0)[0]
        self.assertEqual((int(cols[0]), len(cols)), (12, 104), "native 104px width stays centred")
        self.assertEqual([int(np.count_nonzero(percy[128 + i])) for i in range(41)], [22,30,36,40,46,50,54,56,60,62,64,68,70,72,74,76,78,80,82,82,84,86,88,88,90,92,92,94,94,96,96,98,98,98,100,100,100,102,102,102,104])

    def test_percy_schematic_touches_baseline_at_zero_and_moves_down_with_throw(self):
        baseline = np.asarray(ns.percy_tail_preview(PALETTE, 0).getchannel("A"))
        self.assertGreater(int(baseline[0].max()), 64, "zero throw dome must start at the baseline image row")
        self.assertEqual(int(np.where(baseline.max(axis=1) > 0)[0][0]), 0)
        previous = 0
        for px in (50, 95, 100, 150, 200):
            alpha = np.asarray(ns.percy_tail_preview(PALETTE, px).getchannel("A"))
            first = int(np.where(alpha.max(axis=1) > 0)[0][0])
            expected = px * 86.0 / ns.PERCY_PREVIEW_ROWS
            self.assertLess(abs(first - expected), 3.0, (px, first, expected))
            self.assertGreaterEqual(first, previous, px)
            previous = first

    def test_classic_head_is_identical_to_its_body(self):
        shape = ns.BUILTIN_SHAPES["LN- classic"]
        body = ns.render_ln_body(shape, PALETTE, "1")
        head = ns.render_ln_head(shape, PALETTE, "1")
        self.assertEqual(head.size, body.size)
        self.assertEqual(head.size, (128, 1))
        self.assertEqual(head.tobytes(), body.tobytes())

    def test_gradient_head_trims_both_sides_with_transparent_margins(self):
        shape = ns.BUILTIN_SHAPES["LN- gradient"]
        body = ns.render_ln_body(shape, PALETTE, "1")
        head = ns.render_ln_head(shape, PALETTE, "1")
        ha = np.asarray(head.getchannel("A"))
        ba = np.asarray(body.getchannel("A"))
        hc = np.where(ha.max(axis=0) > 0)[0]
        bc = np.where(ba.max(axis=0) > 0)[0]
        self.assertEqual(head.size, (237, 141))
        self.assertEqual(len(hc), 226)
        self.assertGreaterEqual(int(hc[0]), 5)
        self.assertGreaterEqual(int(head.width - 1 - hc[-1]), 5)
        self.assertEqual(int(ha[:, :hc[0]].max()), 0)
        self.assertEqual(int(ha[:, hc[-1] + 1:].max()), 0)
        self.assertGreater(len(hc) / head.width, len(bc) / body.width, "gradient H stays slightly wider than L by coverage")


if __name__ == "__main__":
    unittest.main(verbosity=2)
