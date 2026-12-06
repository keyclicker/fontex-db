"""`notes.problems`: the rules of a note its schema cannot say."""

import tomllib

from fontex_db import notes

RECORDS = {
    "lora": {"name": "Lora"},
    "merriweather": {"name": "Merriweather"},
    "eb-garamond": {"name": "EB Garamond"},
}

NOTE = '''\
id = "lora"
summary = "A text serif with a slightly tilted stress"
versus = """
Merriweather is heavier and wider. EB Garamond has a smaller
x-height."""
compares = ["merriweather", "eb-garamond"]
look = "Contrast 0.37 with the stress tilted 5°."

[[sources]]
url = "https://example.org/lora"
backs = "designer"

[written]
rendered = ["lora", "merriweather", "eb-garamond"]
'''


def _problems(text: str) -> list[str]:
    return notes.problems(tomllib.loads(text), text, RECORDS)


def test_a_sound_note_has_no_problems():
    assert _problems(NOTE) == []


def test_fold_joins_wrapped_lines():
    assert notes.fold("a smaller\n  x-height.\n") == "a smaller x-height."


def test_a_compared_family_is_named_and_rendered():
    text = NOTE.replace("EB Garamond has", "The Garamond has") \
               .replace('"lora", "merriweather", "eb-garamond"',
                        '"lora", "merriweather"')

    assert _problems(text) == [
        "compares eb-garamond, but `versus` does not name EB Garamond",
        "compares eb-garamond without having rendered it",
    ]


def test_ids_have_records():
    text = NOTE.replace('"merriweather", "eb-garamond"]\nlook',
                        '"merriweather", "eb-garamond", "lorax"]\nlook')

    assert "'lorax' has no record" in _problems(text)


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


def test_praise_is_refused():
    text = NOTE.replace("A text serif", "An elegant text serif")

    assert _problems(text) == [
        "summary: 'elegant' is praise, not a feature: name what the eye "
        "sees"]


def test_layout_one_paragraph_no_hyphen_breaks_no_long_lines():
    text = NOTE.replace("heavier and wider. EB Garamond has a smaller\n",
                        "heavier.\n\nEB Garamond has a single-\nstorey "
                        + "a" * 80 + "\n")

    assert _problems(text) == [
        "versus: one paragraph, no blank lines",
        "versus: a line ends in a hyphen, which folds to 'single- "
        "storey': break lines at spaces only",
        "line 7 is longer than 80 characters",
    ]
