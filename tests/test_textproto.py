"""The METADATA.pb reader."""

from fontex_db import textproto

SAMPLE = '''
name: "Libre Baskerville"  # a comment
fonts {
  style: "normal"
  weight: 400
}
fonts { style: "italic" weight: 400 }
axes { tag: "wght" min_value: 400.0 max_value: 700.0 }
description: "two "
  "lines"
is_noto: false
'''


def test_fields_repeat_and_nest():
    message = textproto.parse(SAMPLE)

    assert textproto.first(message, "name") == "Libre Baskerville"
    assert [textproto.first(f, "style") for f in message["fonts"]] \
        == ["normal", "italic"]
    assert textproto.first(message["axes"][0], "max_value") == 700.0
    assert textproto.first(message, "is_noto") is False


def test_adjacent_strings_join():
    message = textproto.parse(SAMPLE)

    assert textproto.first(message, "description") == "two lines"


def test_missing_field_gives_default():
    assert textproto.first({}, "license", "OFL") == "OFL"
