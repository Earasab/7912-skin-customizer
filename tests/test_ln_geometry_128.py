# -*- coding: utf-8 -*-
"""Final L textures use a full 128px canvas; visible widths are percentages of that canvas."""
import unittest
import numpy as np
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data import note_studio as ns


PALETTE = ns.BUILTIN_PALETTES["pastel"]


class LnGeometry128Tests(unittest.TestCase):
    def render(self, name, **kwargs):
        return ns.render_ln_body(ns.BUILTIN_SHAPES[name], PALETTE, "1", **kwargs)

    def test_all_final_canvases_are_128_wide_not_237_or_3_2_scaled(self):
        self.assertEqual(ns.LN_TEXTURE_W, 128)
        for name in ns.BUILTIN_LN_SHAPES:
            im = self.render(name)
            self.assertEqual(im.width, 128, name)
            self.assertIn(im.height, (1, ns.LN_HEIGHT), name)

    def test_default_visible_widths_are_percentages_of_128(self):
        expected = {"LN- line": 19, "LN- dash": 19, "LN- square": 122, "LN- gradient": 122,
                    "LN- nail": 102, "LN- percy": 102, "LN- circle": 102}
        for name, width in expected.items():
            alpha = np.asarray(self.render(name).getchannel("A"))
            cols = np.where(alpha.max(axis=0) > 0)[0]
            if name in ("LN- line", "LN- dash"):
                # Odd width has half-covered antialias columns at both edges: 19px of covered width touches 20 columns.
                self.assertEqual(len(cols), width + 1, name)
                row = alpha[9]
                self.assertAlmostEqual(float(row.sum()) / float(alpha.max()), float(width), delta=0.01)
            else:
                self.assertEqual(len(cols), width, name)
            self.assertEqual((int(cols[0]), int(cols[-1])), ((128 - len(cols)) // 2, (128 + len(cols)) // 2 - 1), name)

    def test_square_is_top_anchored_and_fully_opaque_while_gradient_fades_to_solid(self):
        for name in ("LN- square", "LN- gradient"):
            alpha = np.asarray(self.render(name).getchannel("A"))
            rows = np.where(alpha.max(axis=1) > 0)[0]
            self.assertEqual(int(rows[0]), 0, name)
            self.assertEqual(int(alpha[-1].max()), 128, name)
        gradient = np.asarray(self.render("LN- gradient").getchannel("A"))
        self.assertGreater(int(gradient[0].max()), 0)
        self.assertLess(int(gradient[0].max()), int(gradient[1000].max()))

    def test_circle_and_line_are_true_top_rounded_geometries(self):
        for name, diameter in (("LN- circle", 102), ("LN- line", 19)):
            alpha = np.asarray(self.render(name).getchannel("A")).astype(np.int32)
            peak = float(alpha.max())
            r = diameter / 2.0
            sums = alpha.sum(axis=1) / peak
            self.assertEqual(int(np.where(alpha.max(axis=1) > 0)[0][0]), 0, name)
            self.assertLess(sums[0], r * 0.65, name)
            monotone = sums[:int(r)]
            self.assertTrue(np.all(np.diff(monotone) >= -1.01), name)
            self.assertAlmostEqual(float(sums[int(r)]), float(diameter), delta=0.51, msg=name)
            self.assertAlmostEqual(float(sums[-1]), float(diameter), delta=0.01, msg=name)
            # Cap is circular: at height r/2 above the shoulder, half-width is r*sqrt(3)/2.
            mid = int(round(r / 2.0))
            self.assertAlmostEqual(float(sums[mid]), 2.0 * r * np.sqrt(3.0) / 2.0, delta=1.5, msg=name)

    def test_dash_caps_are_round_and_keep_vertical_rhythm(self):
        alpha = np.asarray(self.render("LN- dash").getchannel("A"))
        rows = np.where(alpha.max(axis=1) > 0)[0]
        starts = [int(rows[0])] + [int(rows[i]) for i in range(1, len(rows)) if rows[i] > rows[i - 1] + 1]
        self.assertEqual(starts[0], 0)
        self.assertTrue(all(37 <= b - a <= 38 for a, b in zip(starts, starts[1:])))
        self.assertEqual(len(starts), 875)
        first = alpha[:19].sum(axis=1) / 255.0
        self.assertLess(first[0], 8.0)
        self.assertAlmostEqual(float(first[9]), 19.0, delta=0.51)
        self.assertAlmostEqual(float(first[0]), float(first[18]), delta=0.1)

    def test_percy_defaults_to_100_rows_and_shift_does_not_change_shape_or_height(self):
        self.assertEqual(ns.PERCY_DEFAULT_THROW, 100)
        default = np.asarray(self.render("LN- percy").getchannel("A"))
        self.assertEqual(int(np.where(default.max(axis=1) > 0)[0][0]), 100)
        for px in (0, 100, 200):
            alpha = np.asarray(self.render("LN- percy", percy_throw_px=px).getchannel("A"))
            rows = np.where(alpha.max(axis=1) > 0)[0]
            self.assertEqual(int(rows[0]), px)
            self.assertEqual(int(alpha[-1].max()), 128)
            if px + 250 < ns.LN_HEIGHT:
                moved = alpha[px:px + 250]
                self.assertEqual(moved.tobytes(), default[100:350].tobytes())

    def test_nail_is_a_smooth_antialiased_pointed_cone(self):
        alpha = np.asarray(self.render("LN- nail").getchannel("A"))
        sums = alpha[:100].sum(axis=1) / float(alpha.max())
        self.assertLess(sums[0], 4.0)
        self.assertTrue(np.all(np.diff(sums[:64]) > 0))
        self.assertAlmostEqual(float(sums[66]), 102.0, delta=0.01)
        self.assertGreater(float(sums[20]), float(sums[5]) * 3.0)
        self.assertGreater(len(np.unique(alpha[:70])), 16, "diagonal must carry antialiased coverage levels")
        self.assertLess(float(np.abs(np.diff(sums[:66])).max()), 1.7)

    def test_percy_is_a_smooth_antialiased_bell(self):
        alpha = np.asarray(self.render("LN- percy").getchannel("A"))
        sums = alpha[:170].sum(axis=1) / float(alpha.max())
        cap = sums[100:144]
        self.assertGreater(cap[0], 0.0, "apex must be antialiased rather than sliced off")
        self.assertLess(cap[0], 8.0, "apex must start near zero width, not as a 22px flat shelf")
        self.assertTrue(np.all(np.diff(cap) >= -0.001))
        self.assertAlmostEqual(float(sums[143]), 102.0, delta=0.01)
        self.assertGreater(len(np.unique(alpha[100:145])), 16, "curved shoulder must carry antialiased coverage levels")
        slope = np.diff(cap[:42])
        self.assertTrue(np.all(slope > 0))
        self.assertLess(float(np.abs(np.diff(slope)).max()), 1.2, "curvature changes smoothly from the rounded tip to the shoulder")
        self.assertGreater(float(cap[12]), float(cap[0]) * 6.0, "tip widens continuously instead of holding a flat top")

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
