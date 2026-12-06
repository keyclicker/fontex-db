"""Notes: `notes/<id>.toml`, model-written prose kept beside the records.

A note is hand-kept: no tool rewrites it, so a rebuild of the records
cannot lose it. Its text fields are wrapped for reading and diffing; a
line break inside one is a space (`fold`). `problems` holds the rules
`schema/note.schema.json` cannot say; `fontex-db check` runs both.

Prose is plain words for a designer choosing a font: the numbers live
in the record's `[measures]`, so a note that quotes them (`measurements`)
or speaks in type-design jargon (`JARGON`) is refused.
"""

import re
import tomllib

from .paths import NOTES

# The prose fields, in reading order
FIELDS = ("summary", "origin", "look", "use", "avoid")

# Longest line of a note file; a line holding a URL may run over
WIDTH = 80

# Praise that says nothing of a shape or a fact: a note names the
# feature instead
PRAISE = ("beautiful", "charming", "delightful", "elegant", "exquisite",
          "gorgeous", "iconic", "perfect", "sleek", "stunning", "timeless",
          "versatile")

# Specialist words a reader may not know → what to say instead
JARGON = {
    "aperture": "say how open letters like c and e are",
    "stem": "say how heavy or light the strokes are",
    "stress": "say where the strokes thin, or that the o leans",
    "counter": "say how open or tight the insides of letters are",
    "monoline": "say the strokes keep one thickness",
}

_PRAISE = re.compile(rf"\b({'|'.join(PRAISE)})", re.IGNORECASE)
_JARGON = re.compile(rf"\b({'|'.join(JARGON)})s?\b", re.IGNORECASE)


# ----------------------------------------------------------------------
# Measurements
# ----------------------------------------------------------------------

# A number with a fraction: 0.39, .5, 1.16, and versions like 24.04
_DECIMAL = re.compile(r"(?<![\w.])\d*\.\d+")

# What may stand before a version: `version 2.0`, `v1.1`, or a name
# (`Android 5.0`, `Ubuntu 24.04`) when the number is no share of an em
_VERSION_WORD = re.compile(r"\b(?:version|v)\s?$", re.IGNORECASE)
_NAME = re.compile(r"\b[A-Z][\w-]*\s$")

# Units and signs no reader needs in prose
_UNITS = re.compile(
    r"°|\bdegrees?\b|%|\bper ?cent\b|\b\d+/\d+\b|\b\d+:\d+\b"
    r"|\bems?\b|\bupm\b|\b\d+\s*units\b",
    re.IGNORECASE)


def measurements(text: str) -> list[str]:
    """The measurements quoted in a piece of prose, in reading order.

    Refused: decimals (0.39, 1.16), degrees, percentages, fractions and
    ratios (2/3, 1:2), ems and font units. Whole numbers pass: years,
    weights, character counts. A decimal passes as a version when it
    follows `version`, `v`, or a capitalised name with a whole part of
    2 or more (`Android 5.0`, `Ubuntu 24.04`): every measure is below 2.

    Args:
        text: Folded prose.

    Returns:
        Each measurement as written, empty when there is none.
    """
    found = []
    for match in _DECIMAL.finditer(text):
        before = text[:match.start()]
        whole = match.group().split(".")[0]
        named = _NAME.search(before) and whole and int(whole) >= 2
        if not (_VERSION_WORD.search(before) or named):
            found.append((match.start(), match.group()))

    found += [(m.start(), m.group()) for m in _UNITS.finditer(text)]

    return [value for _start, value in sorted(found)]


# ----------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------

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


def rendered(note: dict) -> list[str]:
    """Every family the note's writers rendered, first writer first."""
    written = note.get("written", {})
    ids = list(written.get("rendered", []))
    for revision in written.get("revisions", []):
        ids += revision.get("rendered", [])

    return list(dict.fromkeys(ids))


# ----------------------------------------------------------------------
# Rules
# ----------------------------------------------------------------------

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

    seen = rendered(note)
    for other in seen:
        if other not in records:
            out.append(f"{other!r} has no record")
    if seen and note_id not in seen:
        out.append("`written.rendered` leaves out the family itself")

    urls = [s.get("url") for s in note.get("sources", [])]
    for url in sorted({u for u in urls if urls.count(u) > 1}):
        out.append(f"source {url} is listed twice")

    out += _names("predecessors", note, records)
    out += _names("similar", note, records)
    out += _predecessors(note, set(urls))
    out += _similar(note, seen)
    out += _prose(note)

    for number, line in enumerate(text.splitlines(), start=1):
        if len(line) > WIDTH and "https://" not in line:
            out.append(f"line {number} is longer than {WIDTH} characters")

    return out


def _names(key: str, note: dict, records: dict) -> list[str]:
    """An entry's `id` is a record of that `name`; a `name` that is a
    record's comes with its `id`, so an app can link it."""
    out = []
    by_name = {r["name"]: i for i, r in records.items()}
    entries = note.get(key, [])

    for entry in entries:
        name, entry_id = entry.get("name"), entry.get("id")
        if entry_id is None:
            if name in by_name:
                out.append(f"{key}: {name} is a record: give its id "
                           f"{by_name[name]!r}")
        elif entry_id not in records:
            out.append(f"{key}: {entry_id!r} has no record; leave `id` "
                       "out for a family not in the database")
        elif records[entry_id]["name"] != name:
            out.append(f"{key}: {entry_id!r} is named "
                       f"{records[entry_id]['name']!r}, not {name!r}")
        if entry_id == note.get("id"):
            out.append(f"{key}: the note's own family")

    names = [e.get("name") for e in entries]
    for name in sorted({n for n in names if names.count(n) > 1}):
        out.append(f"{key}: {name} is listed twice")

    return out


def _predecessors(note: dict, urls: set[str]) -> list[str]:
    """A predecessor's source is a page the note lists."""
    return [f"predecessors: {p['name']}'s source {p['source']} is not in "
            "`[[sources]]`: list the page there with what it backs"
            for p in note.get("predecessors", [])
            if p.get("source") and p["source"] not in urls]


def _similar(note: dict, seen: list[str]) -> list[str]:
    """No comparison without a look."""
    return [f"similar: {e['id']} was not rendered: add it to a sheet, "
            "look, then to `rendered`"
            for e in note.get("similar", [])
            if e.get("id") and e["id"] not in seen]


def _prose(note: dict) -> list[str]:
    """Plain words without numbers or praise; a field is one paragraph,
    its lines broken at spaces."""
    out = []
    texts = [(field, note.get(field, "")) for field in FIELDS]
    texts += [(f"similar: {e.get('name')}", e.get("differs", ""))
              for e in note.get("similar", [])]

    for where, value in texts:
        if praise := _PRAISE.search(value):
            out.append(f"{where}: {praise.group(1)!r} is praise, not a "
                       "feature: name what the eye sees")
        if words := measurements(fold(value)):
            out.append(f"{where}: measurements in prose "
                       f"({', '.join(words)}): they are in the record's "
                       "`[measures]`; say what the eye sees, in words")
        for match in _JARGON.finditer(value):
            out.append(f"{where}: {match.group()!r} is a type designer's "
                       f"word: {JARGON[match.group(1).lower()]}")

    for field, value in texts[:len(FIELDS)]:
        if re.search(r"\n[ \t]*\n", value):
            out.append(f"{field}: one paragraph, no blank lines")
        if re.search(r"\w-\n", value):
            out.append(f"{field}: a line ends in a hyphen, which folds to "
                       "'single- storey': break lines at spaces only")

    return out
