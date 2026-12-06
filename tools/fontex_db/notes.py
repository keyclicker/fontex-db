"""Notes: `notes/<id>.toml`, model-written prose kept beside the records.

A note is hand-kept: no tool rewrites it, so a rebuild of the records
cannot lose it. Its text fields are wrapped for reading and diffing; a
line break inside one is a space (`fold`). `problems` holds the rules
`schema/note.schema.json` cannot say; `fontex-db check` runs both.
"""

import re
import tomllib

from .paths import NOTES

# The prose fields, in reading order
FIELDS = ("summary", "origin", "look", "versus", "use", "avoid")

# Longest line of a note file; a line holding a URL may run over
WIDTH = 80

# Praise that says nothing of a shape or a fact: a note names the
# feature instead
PRAISE = ("beautiful", "charming", "delightful", "elegant", "exquisite",
          "gorgeous", "iconic", "perfect", "sleek", "stunning", "timeless",
          "versatile")

_PRAISE = re.compile(rf"\b({'|'.join(PRAISE)})", re.IGNORECASE)


def fold(text: str) -> str:
    """A field's text as an app shows it: one line, single spaces."""
    return " ".join(text.split())


def folded(note: dict) -> dict:
    """A note as an app reads it: its prose fields folded."""
    return note | {k: fold(note[k]) for k in FIELDS
                   if isinstance(note.get(k), str)}


def load() -> dict[str, dict]:
    """Every note, by id, prose fields folded."""
    return {path.stem: folded(tomllib.loads(path.read_text()))
            for path in sorted(NOTES.glob("*.toml"))}


def problems(note: dict, text: str, records: dict[str, dict]) -> list[str]:
    """What is wrong with one note beyond its schema.

    Args:
        note: The note as parsed, its prose still wrapped.
        text: The file as written, for the layout rules.
        records: Every family record, by id.

    Returns:
        Messages, empty when the note is sound.
    """
    out = []
    note_id = note.get("id")
    if note_id not in records:
        out.append(f"id {note_id!r} has no record")

    compares = note.get("compares", [])
    rendered = note.get("written", {}).get("rendered", [])
    for other in dict.fromkeys(compares + rendered):
        if other not in records:
            out.append(f"{other!r} has no record")

    versus = fold(note.get("versus", ""))
    for other in compares:
        if other == note_id:
            out.append("compares itself")
        elif other in records and records[other]["name"] not in versus:
            out.append(f"compares {other}, but `versus` does not name "
                       f"{records[other]['name']}")
        if other not in rendered:
            out.append(f"compares {other} without having rendered it")

    if rendered and note_id not in rendered:
        out.append("`written.rendered` leaves out the family itself")

    urls = [s.get("url") for s in note.get("sources", [])]
    for url in sorted({u for u in urls if urls.count(u) > 1}):
        out.append(f"source {url} is listed twice")

    for field in FIELDS:
        value = note.get(field, "")
        if praise := _PRAISE.search(value):
            out.append(f"{field}: {praise.group(1)!r} is praise, not a "
                       "feature: name what the eye sees")
        if re.search(r"\n[ \t]*\n", value):
            out.append(f"{field}: one paragraph, no blank lines")
        if re.search(r"\w-\n", value):
            out.append(f"{field}: a line ends in a hyphen, which folds to "
                       "'single- storey': break lines at spaces only")

    for number, line in enumerate(text.splitlines(), start=1):
        if len(line) > WIDTH and "https://" not in line:
            out.append(f"line {number} is longer than {WIDTH} characters")

    return out
