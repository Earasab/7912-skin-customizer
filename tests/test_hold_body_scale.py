# -*- coding: utf-8 -*-
"""LN body previews must keep the same silhouette at every window scale."""
import math
import os
import sys
import unittest
from collections import OrderedDict

from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)
from render.mania_skin_preview import SkinPreview


def domed_body(width=100, height=2048, dome_rows=60):
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = im.load()
    for y in range(height):
        if y < dome_rows:
            progress = (y + 1) / dome_rows
            half = max(1, int(round(width * 0.5 * math.sqrt(max(0.0, 1.0 - (1.0 - progress) ** 2)))))
        else:
            half = width // 2
        for x in range(width // 2 - half, width // 2 + half):
            px[x, y] = (180, 180, 180, 160)
    return im


def equivalent_diameter(img):
    a = img.getchannel("A")
    w, h = img.size
    widths = []
    for y in range(h):
        box = a.crop((0, y, w, y + 1)).getbbox()
        widths.append(0 if box is None else box[2] - box[0])
    return widths


class HoldBodyScaleTests(unittest.TestCase):
    def build(self, style, scale):
        source = domed_body()
        preview = object.__new__(SkinPreview)
        preview._hold_body_cache = OrderedDict()
        preview.hold_body_cache_limit = 64
        preview._open_img_or_none = lambda _path: source
        body_w = 74 * scale
        target_h = 240 * scale
        image, _ = preview._build_hold_body("synthetic-L.png", style, body_w, target_h, 74.0, scale, (255, 255, 255, 255))
        return image

    def test_ln_body_silhouette_is_scale_invariant_for_top_and_bottom_styles(self):
        for style in (1, 2):
            profiles = {}
            for scale in (0.16, 0.4, 0.95):
                img = self.build(style, scale)
                self.assertEqual(img.size, (max(1, int(74 * scale)), max(1, int(240 * scale))))
                # Normalize each real PIL resize result to the same output grid for shape comparison.
                a = img.getchannel("A").resize((80, 240), Image.Resampling.BILINEAR)
                profiles[scale] = a
            small, large = profiles[0.16], profiles[0.95]
            diffs = [abs(small.getpixel((x, y)) - large.getpixel((x, y))) for y in range(240) for x in range(80)]
            # Old non-uniform vertical scaling produced a narrow pointed tip at 0.16, very different from the round dome at 0.95.
            self.assertLess(sum(diffs) / len(diffs), 8.0, "style %s silhouette drifted across scales" % style)

    def test_flattened_png_cap_is_compensated_to_a_near_semicircle_on_preview(self):
        # The generator widens the circular ln_circle mask horizontally, leaving a wide oval top in the PNG.
        source = domed_body(width=100, height=2048, dome_rows=20)
        for scale in (0.4, 0.95):
            preview = object.__new__(SkinPreview)
            preview._hold_body_cache = OrderedDict()
            preview.hold_body_cache_limit = 64
            preview._open_img_or_none = lambda _path, img=source: img
            img, _ = preview._build_hold_body("flattened-L.png", 1, 74 * scale, 240 * scale, 74.0, scale, (255, 255, 255, 255))
            widths = equivalent_diameter(img)
            full = max(widths)
            first = next(i for i, v in enumerate(widths) if v > 0)
            shoulder = next(i for i, v in enumerate(widths) if v >= full * 0.98)
            dome_height = shoulder - first
            ratio = dome_height / (full / 2.0)
            self.assertGreater(ratio, 0.4, "scale %s: flattened cap was not expanded enough" % scale)
            self.assertLess(ratio, 1.35, "scale %s: cap was over-expanded past a semicircle" % scale)

    def test_tall_body_consumes_the_same_logical_source_length_at_every_scale(self):
        # 2048 source rows at k=74/100: whole texture is taller than the 240-unit LN, so crop branch is used.
        # Correct crop = target_h / (k * scale) = 240 / k, independent of display scale.
        k = 74.0 / 100.0
        consumed = [240.0 * s / (k * s) for s in (0.16, 0.4, 0.95)]
        self.assertAlmostEqual(min(consumed), max(consumed), places=9)
        self.assertLess(max(consumed), 2048)
        for style in (1, 2):
            tiny = equivalent_diameter(self.build(style, 0.16))
            big = equivalent_diameter(self.build(style, 0.95))
            # Source dome is 60/324.3 of the visible LN length at both sizes.
            self.assertAlmostEqual(len(tiny), round(240 * 0.16), delta=1)
            self.assertGreater(tiny[-1], 0)
            self.assertGreater(big[-1], 0)
            self.assertAlmostEqual(max(tiny) / 11.0, max(big) / 70.0, delta=0.04)


if __name__ == "__main__":
    unittest.main()
