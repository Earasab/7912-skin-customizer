# -*- coding: utf-8 -*-
"""L textures use a 128px canvas and preserve the native vertical alpha silhouettes."""
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data import note_studio as ns

PALETTE = ns.BUILTIN_PALETTES["pastel"]


class LnGeometry128Tests(unittest.TestCase):
    def render(self, name, **kwargs):
        return ns.render_ln_body(ns.BUILTIN_SHAPES[name], PALETTE, "1", **kwargs)

    def alpha(self, name, **kwargs):
        return np.asarray(self.render(name, **kwargs).getchannel("A"))

    def test_all_ln_canvases_are_128_wide_and_keep_full_native_height(self):
        self.assertEqual(ns.LN_TEXTURE_W, 128)
        for name in ns.BUILTIN_LN_SHAPES:
            im = self.render(name)
            self.assertEqual(im.width, 128, name)
            self.assertIn(im.height, (1, ns.LN_HEIGHT), name)

    def test_visible_widths_are_percentages_of_128(self):
        expected = {"LN- line": 19, "LN- dash": 19, "LN- square": 122, "LN- gradient": 122,
                    "LN- nail": 102, "LN- percy": 104, "LN- circle": 102}
        for name, width in expected.items():
            alpha = self.alpha(name)
            cols = np.where(alpha.max(axis=0) > 0)[0]
            self.assertEqual(len(cols), width, name)
            self.assertEqual((int(cols[0]), int(cols[-1])), ((128 - width) // 2, (128 + width) // 2 - 1), name)

    def test_each_native_silhouette_keeps_transparent_head_and_density(self):
        # Transparent rows are part of the tile height and must not be shifted away.
        expected_top = {"LN- square": 26, "LN- gradient": 30, "LN- nail": 26, "LN- percy": 100,
                        "LN- circle": 50, "LN- classic": 0, "LN- line": 25, "LN- dash": 22}
        for name, top in expected_top.items():
            alpha = self.alpha(name)
            rows = np.where(alpha.max(axis=1) > 0)[0]
            self.assertEqual(int(rows[0]), top, name)
            if name != "LN- classic":
                self.assertEqual(int(rows[-1]), ns.LN_HEIGHT - 1, name)

    def test_square_and_circle_keep_solid_body_after_native_transparent_inset(self):
        for name, top in (("LN- square", 26), ("LN- circle", 50)):
            alpha = self.alpha(name)
            self.assertEqual(int(alpha[:top].max()), 0, name)
            self.assertEqual(int(alpha[top:].max()), 128, name)
            self.assertEqual(int(alpha[-1].max()), 128, name)
        # Square is a straight solid body once its native inset ends.
        square = self.alpha("LN- square")
        self.assertTrue(np.all(square[26:] == square[1000]), "square body must be uniform")

    def test_gradient_starts_at_transparent_tip_and_reaches_body_peak_at_row_195(self):
        alpha = self.alpha("LN- gradient")
        self.assertEqual(int(alpha[:30].max()), 0)
        self.assertEqual(int(alpha[30].max()), 3, "first faint tip is a few alpha levels, not solid")
        self.assertEqual(int(alpha[195:].max()), 128)
        self.assertEqual(int(alpha[-1].max()), 128)
        peak_rows = alpha.max(axis=1)
        self.assertTrue(np.all(np.diff(peak_rows[30:196].astype(np.int16)) >= 0), "tip fades monotonically into body")

    def test_nail_keeps_native_body_height_and_soft_leading_edge(self):
        alpha = self.alpha("LN- nail")
        self.assertEqual(int(alpha[:26].max()), 0)
        self.assertGreater(int(alpha[26].max()), 100)
        self.assertEqual(int(alpha[27:].max()), 128)
        self.assertEqual(int(alpha[-1].max()), 128)

    def test_line_and_dash_keep_their_native_transparent_leadins(self):
        line = self.alpha("LN- line")
        self.assertEqual(int(line[:25].max()), 0)
        self.assertEqual(int(line[25].max()), 3)
        self.assertEqual(int(line[27].max()), 255)
        self.assertEqual(int(line[-1].max()), 255)

        dash = self.alpha("LN- dash")
        rows = np.where(dash.max(axis=1) > 0)[0]
        starts = [int(rows[0])] + [int(rows[i]) for i in range(1, len(rows)) if rows[i] > rows[i - 1] + 1]
        self.assertEqual(starts[:4], [22, 60, 97, 135])
        self.assertEqual(starts[-2:], [32760, 32797])
        self.assertEqual(len(starts), 875)
        self.assertEqual(int(dash[22].max()), 109)
        self.assertEqual(int(dash[23].max()), 255)
        self.assertEqual(int(dash[38:60].max()), 0)
        self.assertEqual(int(dash[-1].max()), 255)

    def test_percy_zero_throw_is_native_baseline_and_slider_adds_inset_only(self):
        self.assertEqual(ns.PERCY_DEFAULT_THROW, 100)
        native = self.alpha("LN- percy", percy_throw_px=0)
        default = self.alpha("LN- percy")
        self.assertEqual(int(np.where(native.max(axis=1) > 0)[0][0]), 95)
        self.assertEqual(int(np.where(default.max(axis=1) > 0)[0][0]), 100)
        for px, expected_top in ((0, 95), (50, 95), (95, 95), (96, 96), (100, 100), (200, 200)):
            alpha = self.alpha("LN- percy", percy_throw_px=px)
            rows = np.where(alpha.max(axis=1) > 0)[0]
            self.assertEqual(int(rows[0]), expected_top, px)
            self.assertEqual(int(alpha[-1].max()), 128, px)
        # Default is the native silhouette five rows lower; zero throw is not stripped to row zero.
        self.assertEqual(default[100:350].tobytes(), native[95:345].tobytes())
        self.assertEqual(native[0:95].max(), 0)

    def test_percy_uses_the_original_alpha_mask_pixel_for_pixel(self):
        percy = self.alpha("LN- percy")
        legacy = ns.load_mask("ln_percy.png")
        top = int(np.argmax(legacy.max(axis=1) > 0))
        expected = np.clip(np.rint(legacy[top:top + ns.LN_HEIGHT - 100] * (128.0 / 255.0)), 0, 255).astype(np.uint8)
        self.assertEqual(top, 95)
        self.assertEqual(int(percy[:100].max()), 0)
        self.assertEqual(int(percy[100:, :12].max()), 0)
        self.assertEqual(int(percy[100:, 116:].max()), 0)
        self.assertEqual(percy[100:, 12:116].tobytes(), expected.tobytes(), "Percy keeps its original alpha silhouette")
        self.assertEqual(set(np.unique(percy).tolist()), {0, 128})
        cols = np.where(percy.max(axis=0) > 0)[0]
        self.assertEqual((int(cols[0]), len(cols)), (12, 104), "native 104px width stays centred")
        self.assertEqual([int(np.count_nonzero(percy[100 + i])) for i in range(41)], [22,30,36,40,46,50,54,56,60,62,64,68,70,72,74,76,78,80,82,82,84,86,88,88,90,92,92,94,94,96,96,98,98,98,100,100,100,102,102,102,104])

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
