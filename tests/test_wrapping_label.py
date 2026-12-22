# -*- coding: utf-8 -*-
from types import SimpleNamespace
import unittest
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data.wrapping_label import WrappingLabel


class _LabelStub:
    def __init__(self, pad=0):
        self.pad = pad
        self.configured = []
        self._wrap_width = 0

    def cget(self, key):
        return str(self.pad)

    def configure(self, **kwargs):
        self.configured.append(kwargs)


class WrappingLabelTests(unittest.TestCase):
    def fit(self, owner, width):
        WrappingLabel._fit_width(owner, SimpleNamespace(width=width))

    def test_wraplength_follows_allocated_width_not_a_fixed_pixel_budget(self):
        label = _LabelStub()
        self.fit(label, 1024)
        self.assertEqual(label.configured[-1]["wraplength"], 1020)
        self.fit(label, 380)
        self.assertEqual(label.configured[-1]["wraplength"], 376)

    def test_internal_label_padding_is_deducted_from_text_width(self):
        label = _LabelStub(pad=12)
        self.fit(label, 424)
        self.assertEqual(label.configured[-1]["wraplength"], 396)

    def test_tiny_width_keeps_a_readable_minimum(self):
        label = _LabelStub(pad=12)
        self.fit(label, 60)
        self.assertEqual(label.configured[-1]["wraplength"], 120)

    def test_repeated_same_width_does_not_reconfigure(self):
        label = _LabelStub()
        self.fit(label, 500)
        self.fit(label, 500)
        self.assertEqual(len(label.configured), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
