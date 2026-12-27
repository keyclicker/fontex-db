"""`brief.in_words`: measures as a reader would compare them."""

from fontex_db import brief

ROBOTO = {"x_height": 0.528, "cap_height": 0.711, "avg_width": 0.499,
          "stem": 0.094, "contrast": 0.82}


def test_differences_become_words_largest_first():
    wide = ROBOTO | {"x_height": 0.558, "avg_width": 0.589}

    assert brief.in_words(ROBOTO, wide) == ["much wider",
                                            "a little larger lowercase"]


def test_differences_within_tolerance_are_left_out():
    assert brief.in_words(ROBOTO, ROBOTO | {"stem": 0.1}) == []


def test_contrast_reads_as_how_even_the_strokes_are():
    arimo = ROBOTO | {"contrast": 0.69}

    assert brief.in_words(ROBOTO, arimo) == [
        "a little stronger thick-thin contrast"]


def test_a_leaning_o_is_named():
    lora = ROBOTO | {"stress": 5}
    garamond = ROBOTO | {"stress": 16}

    assert brief.in_words(lora, garamond) == ["its o leans more"]
