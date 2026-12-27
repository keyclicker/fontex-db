"""`look`: what a letter's pixels tell, on Pillow's own font."""

import pytest
from PIL import ImageFont

from fontex_db import look


@pytest.fixture(scope="module")
def font():
    return ImageFont.load_default(look.SIZE)


@pytest.mark.parametrize("char, counters", [("o", 1), ("B", 2), ("c", 0)])
def test_counters_are_the_enclosed_areas(font, char, counters):
    assert len(look._Bitmap(font, char).counters()) == counters


def test_strokes_are_the_separate_shapes(font):
    assert len(look._Bitmap(font, "i").strokes()) == 2
    assert len(look._Bitmap(font, "l").strokes()) == 1


def test_height_is_measured_from_the_baseline(font):
    x, p = look._Bitmap(font, "x"), look._Bitmap(font, "p")

    assert 0 < x.height < look.SIZE
    assert x.height == pytest.approx(p.height, rel=0.05)
