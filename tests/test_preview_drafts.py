# -*- coding: utf-8 -*-
"""In-memory draft templates for the shared Pillow preview dock."""
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from PIL import Image
import skin_customizer as sc


class PreviewDraftTemplates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="preview-drafts-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_middle_placement_is_a_transparent_in_memory_bar_for_selected_keys(self):
        variant = {"name": "middle", "file": str(self.root / "not-needed.png")}
        for keys in (4, 7):
            im = sc.score_percent_draft_image(str(self.root), variant, keys=keys)
            metrics = sc.score_percent_middle_metrics(str(self.root), keys=keys)
            self.assertEqual(im.mode, "RGBA")
            self.assertEqual(im.size, (metrics["width"], 50))
            self.assertEqual(im.getchannel("A").getextrema(), (0, 0))
            self.assertFalse((self.root / "score-percent.png").exists(), "preview must not write the skin")
            self.assertFalse((self.root / "score-percent@2x.png").exists())

    def test_default_placement_reads_source_art_into_memory_without_copying(self):
        src = self.root / "source.png"
        Image.new("RGBA", (48, 50), (255, 255, 255, 200)).save(src)
        im = sc.score_percent_draft_image(str(self.root), {"name": "default", "file": str(src)})
        self.assertEqual((im.mode, im.size), ("RGBA", (48, 50)))
        self.assertEqual(im.getpixel((0, 0)), (255, 255, 255, 200))
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["source.png"])
        self.assertIsNone(sc.score_percent_draft_image(str(self.root), {"name": "default", "file": str(self.root / "missing.png")}))
        self.assertIsNone(sc.score_percent_draft_image(str(self.root), None))

    def test_disk_rescan_retains_photos_while_shared_canvas_owner_redraws(self):
        preview = sc.SkinPreview.__new__(sc.SkinPreview)
        preview._img_cache = {"decoded": object()}
        preview._hold_body_cache = {"body": object()}
        preview._digit_path_cache = {"digit": "path"}
        photo = {"live": object()}
        preview._photo_cache = photo
        preview.clear_img_cache()
        self.assertIs(preview._photo_cache, photo)
        self.assertEqual(len(preview._photo_cache), 1)
        self.assertEqual(preview._img_cache, {})
        self.assertEqual(preview._hold_body_cache, {})
        self.assertEqual(preview._digit_path_cache, {})

    def test_hidden_ini_resize_never_clears_photos_owned_by_another_draft(self):
        from types import SimpleNamespace
        photo = {"photo": object()}
        hold = {"body": object()}
        preview = SimpleNamespace(_photo_cache=photo, _hold_body_cache=hold)
        rendered = []
        tab = SimpleNamespace(_resize_timer=object(), preview=preview,
                              render_only=lambda: rendered.append(True))
        app = SimpleNamespace(_shared_preview_mode="notes")
        tab.app = app
        for mode in ("notes", "preset", "tweaks"):
            app._shared_preview_mode = mode
            sc.SkinEditorTab._resize_redraw(tab)
            self.assertEqual(len(photo), 1, mode)
            self.assertEqual(len(hold), 1, mode)
            self.assertEqual(rendered, [], mode)
            self.assertIsNone(tab._resize_timer)
            tab._resize_timer = object()
        for mode in ("actual", "ini"):
            app._shared_preview_mode = mode
            sc.SkinEditorTab._resize_redraw(tab)
            self.assertEqual((photo, hold), ({}, {}), mode)
            self.assertEqual(rendered, [True], mode)
            rendered.clear()
            photo["photo"] = object()
            hold["body"] = object()
            tab._resize_timer = object()

    def test_renderer_accepts_in_memory_percent_override(self):
        from render.mania_skin_preview import SkinPreview
        preview = SkinPreview(None, None, str(self.root))
        self.assertEqual(preview.asset_overrides, {})
        img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        preview.asset_overrides = {"score-percent": img}
        self.assertIs(preview.asset_overrides["score-percent"], img)


if __name__ == "__main__":
    unittest.main()
