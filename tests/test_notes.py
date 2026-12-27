"""`notes.problems`: the rules of a note its schema cannot say."""

import tomllib

import pytest

from fontex_db import notes

RECORDS = {
    "lora": {"name": "Lora"},
    "merriweather": {"name": "Merriweather"},
    "eb-garamond": {"name": "EB Garamond"},
}

OUTSIDE = {"garamond": {"name": "Garamond"}}

NOTE = '''\
id = "lora"
summary = "A text serif with calligraphic roots"
look = "Moderate thick-thin contrast; the o leans a little."

[[predecessors]]
name = "Garamond"
id = "garamond"
relation = "inspired-by"
source = "https://example.org/lora"

[[similar]]
id = "merriweather"
name = "Merriweather"
differs = "larger lowercase, heavier and wider"

[[similar]]
id = "eb-garamond"
name = "EB Garamond"
differs = "smaller lowercase, an o that leans more"

[[sources]]
url = "https://example.org/lora"
backs = "designer"

[written]
rendered = ["lora", "merriweather", "eb-garamond"]
'''


def _problems(text: str) -> list[str]:
    return notes.problems(tomllib.loads(text), text, RECORDS, OUTSIDE)


def test_a_sound_note_has_no_problems():
    assert _problems(NOTE) == []


def test_fold_joins_wrapped_lines():
    assert notes.fold("a smaller\n  x-height.\n") == "a smaller x-height."


# ----------------------------------------------------------------------
# Plain words
# ----------------------------------------------------------------------

@pytest.mark.parametrize("text, found", [
    ("x-height 0.39 under caps of 0.63", ["0.39", "0.63"]),
    ("ascenders rising to 1.16 of cap height", ["1.16"]),
    ("the stress tilted 18°", ["°"]),
    ("tilted 18 degrees", ["degrees"]),
    ("about 15% wider than Roboto", ["%"]),
    ("under two-thirds the width (.39)", [".39"]),
    ("caps at 2/3 of the ascender, a 1:2 ratio", ["2/3", "1:2"]),
    ("a 0.6 em advance, 2048 units", ["0.6", "em", "2048 units"]),
    ("Inter 0.55 against Roboto's 0.53", ["0.55", "0.53"]),
    ("Lora 1.12", ["1.12"]),
])
def test_measurements_are_found(text, found):
    assert notes.measurements(text) == found


@pytest.mark.parametrize("text", [
    "Redrawn in 2014 for Android 5.0, in nine weights (100 to 900)",
    "made the default of Ubuntu 24.04 and of version 10.10",
    "A 2014 update, Lato 2.0, added glyphs; v1.1 fixed them",
    "3,094 characters, a width axis from 75 to 125",
])
def test_years_counts_and_versions_pass(text):
    assert notes.measurements(text) == []


def test_measurements_in_prose_are_refused():
    text = NOTE.replace("Moderate thick-thin contrast",
                        "Contrast 0.37")

    assert _problems(text) == [
        "look: measurements in prose (0.37): they are in the record's "
        "`[measures]`; say what the eye sees, in words"]


def test_measurements_in_a_comparison_are_refused():
    text = NOTE.replace("heavier and wider", "heavier (stem 0.108)")

    assert _problems(text) == [
        "similar: Merriweather: measurements in prose (0.108): they are "
        "in the record's `[measures]`; say what the eye sees, in words",
        "similar: Merriweather: 'stem' is a type designer's word: say "
        "how heavy or light the strokes are"]


def test_jargon_is_refused_with_the_plain_alternative():
    text = NOTE.replace("the o leans a little", "open apertures")

    assert _problems(text) == [
        "look: 'apertures' is a type designer's word: say how open "
        "letters like c and e are"]


def test_praise_is_refused():
    text = NOTE.replace("A text serif", "An elegant text serif")

    assert _problems(text) == [
        "summary: 'elegant' is praise, not a feature: name what the eye "
        "sees"]


# ----------------------------------------------------------------------
# Predecessors and similar families
# ----------------------------------------------------------------------

def test_a_similar_family_was_rendered():
    text = NOTE.replace('"lora", "merriweather", "eb-garamond"',
                        '"lora", "merriweather"')

    assert _problems(text) == [
        "similar: eb-garamond was not rendered: add it to a sheet, look, "
        "then to `rendered`"]


def test_a_revision_may_render_more():
    text = NOTE.replace('"lora", "merriweather", "eb-garamond"',
                        '"lora", "merriweather"') + '''
[[written.revisions]]
rendered = ["lora", "eb-garamond"]
'''

    assert _problems(text) == []


def test_an_id_has_a_record_of_that_name():
    text = NOTE.replace('id = "eb-garamond"', 'id = "eb-garamond-x"') \
               .replace('name = "Merriweather"', 'name = "Merriwether"')

    assert _problems(text) == [
        "similar: 'merriweather' is named 'Merriweather', not "
        "'Merriwether'",
        "similar: 'eb-garamond-x' has no record: write "
        "outside/eb-garamond-x.toml first",
        "similar: eb-garamond-x was not rendered: add it to a sheet, look, "
        "then to `rendered`",
    ]


def test_a_record_named_without_its_id_is_refused():
    text = NOTE + '''
[[similar]]
name = "Garamond"
differs = "the historical model, smaller and more delicate"
'''

    assert _problems(text) == [
        "similar: Garamond is a record: give its id 'garamond'"]


def test_a_predecessor_points_at_an_outside_record_by_name():
    text = NOTE.replace('id = "garamond"', 'id = "garamond-x"')

    assert _problems(text) == [
        "predecessors: 'garamond-x' has no record: write "
        "outside/garamond-x.toml first"]


def test_an_outside_typeface_needs_no_render():
    text = NOTE + '''
[[similar]]
name = "Garamond"
id = "garamond"
differs = "the historical model, smaller and more delicate"
'''

    assert _problems(text) == []


def test_a_predecessor_cites_a_listed_source():
    text = NOTE.replace('source = "https://example.org/lora"',
                        'source = "https://example.org/other"')

    assert _problems(text) == [
        "predecessors: Garamond's source https://example.org/other is not "
        "in `[[sources]]`: list the page there with what it backs"]


def test_an_outside_typeface_may_be_similar_by_a_source():
    text = NOTE + '''
[[similar]]
name = "Garamond"
id = "garamond"
source = "https://example.org/lora"
'''

    assert _problems(text) == []
    assert _problems(text.replace(
        'id = "garamond"\nsource = "https://example.org/lora"',
        'id = "garamond"\nsource = "https://example.org/other"')) == [
        "similar: Garamond's source https://example.org/other is not in "
        "`[[sources]]`: list the page there with what it backs"]


def test_a_similar_family_needs_its_difference():
    text = NOTE.replace('differs = "larger lowercase, heavier and wider"',
                        'source = "https://example.org/lora"')

    assert _problems(text) == [
        "similar: Merriweather has no `differs`: only an outside typeface "
        "may give a `source` instead"]


def test_an_entry_is_listed_once_and_not_the_family_itself():
    text = NOTE.replace('id = "eb-garamond"\nname = "EB Garamond"',
                        'id = "lora"\nname = "Lora"') \
               .replace('rendered = ["lora", "merriweather", "eb-garamond"]',
                        'rendered = ["lora", "merriweather"]')
    text += '''
[[similar]]
id = "merriweather"
name = "Merriweather"
differs = "heavier and wider again"
'''

    assert _problems(text) == [
        "similar: the record itself",
        "similar: Merriweather is listed twice",
    ]


# ----------------------------------------------------------------------
# Label and layout
# ----------------------------------------------------------------------

def test_the_family_itself_is_rendered():
    text = NOTE.replace('rendered = ["lora", ', 'rendered = [')

    assert _problems(text) == [
        "`written.rendered` leaves out the family itself"]


def test_a_source_is_listed_once():
    text = NOTE.replace("[written]", '[[sources]]\n'
                        'url = "https://example.org/lora"\n'
                        'backs = "date"\n\n[written]')

    assert _problems(text) == [
        "source https://example.org/lora is listed twice"]


def test_layout_one_paragraph_no_hyphen_breaks_no_long_lines():
    text = NOTE.replace(
        'look = "Moderate thick-thin contrast; the o leans a little."',
        'look = """\nModerate contrast.\n\nA single-\nstorey '
        + "a" * 80 + '"""')

    assert _problems(text) == [
        "look: one paragraph, no blank lines",
        "look: a line ends in a hyphen, which folds to 'single- storey': "
        "break lines at spaces only",
        "line 7 is longer than 80 characters",
    ]
