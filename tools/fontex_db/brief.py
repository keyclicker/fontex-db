"""`fontex-db brief`: what a note writer needs for one family.

Prints, for one record: its facts and measures, the families to compare
it with (its group, its measured look-alikes and the most viewed of its
class), how each differs in words, shape hints for each (`look`), what
notes already written say of it, where Google's description is, and the
`render` command for the sheet to look at. Numbers are printed as
evidence to weigh: a note says what they mean, never the numbers. Reads
the repository and the cache; writes nothing.
"""

import html
import re
import sys
import tomllib

from . import gfrepo, groups, look, notes, popularity
from .paths import SOURCES

# How many families of each kind the brief lists
GROUP_MAX = 6
ALIKE_MAX = 4
RIVALS_MAX = 4

# Look-alikes are searched among this many of the most viewed families:
# a comparison helps when the reader knows the other face
ALIKE_POOL = 300

_MEASURES = ("x_height", "cap_height", "avg_width", "stem", "contrast",
             "stress")

# A measure → words for a neighbour that has more of it, then less.
# `contrast` is thinnest over thickest stroke: more of it is more even.
_WORDS = {
    "x_height": ("larger lowercase", "smaller lowercase"),
    "cap_height": ("taller capitals", "shorter capitals"),
    "avg_width": ("wider", "narrower"),
    "stem": ("heavier", "lighter"),
    "contrast": ("more even strokes", "stronger thick-thin contrast"),
}

# Past this many group tolerances a difference is large
_MUCH = 2

# Degrees of `stress` apart before the lean of the o reads differently
_STRESS_APART = 8
_DESCRIPTIONS = ("DESCRIPTION.en_us.html", "article/ARTICLE.en_us.html")


def run(record_id: str) -> None:
    """Print the brief for `record_id`."""
    records = groups.load_records()
    if record_id not in records:
        sys.exit(f"{record_id}: no record")

    record = records[record_id]
    views = {i: v for i, (v, _date) in popularity.load().items()}
    ranked = sorted(records, key=lambda i: -views.get(i, 0))
    neighbours = _neighbours(record, records, ranked)

    _facts(record, ranked)
    _compare(record, neighbours, records)
    _said(record_id, records)
    _description(record)

    ids = [record_id] + [i for _kind, i in neighbours]
    pin = tomllib.loads(SOURCES.read_text())["google-fonts-repo"]["commit"]
    print("\n## Look at them\n")
    print(f"uv run fontex-db render {' '.join(ids)} --out <sheet.png>")
    print(f'\nLabel: record = "google/fonts@{pin[:7]}", rendered = the '
          "ids you put on the sheet")


def _neighbours(record: dict, records: dict, ranked: list[str]) -> list:
    """(kind, id) of the families to compare with, nearest kind first."""
    out: list[tuple[str, str]] = []

    def add(kind, ids, limit):
        taken = {record["id"]} | {i for _k, i in out}
        fresh = [i for i in ids if i not in taken and "measures" in records[i]]
        out.extend((kind, i) for i in fresh[:limit])

    membership = groups.membership(groups.load())
    group = membership.get(record["id"])
    add(f"group {group}",
        [i for i in ranked if group and membership.get(i) == group],
        GROUP_MAX)

    measured = [i for i in ranked[:ALIKE_POOL] if _distance(
        record, records[i]) is not None]
    add("look-alike",
        sorted(measured, key=lambda i: _distance(record, records[i])),
        ALIKE_MAX)

    add("rival", [i for i in ranked if _same_kind(record, records[i])],
        RIVALS_MAX)

    return out


def _distance(a: dict, b: dict) -> float | None:
    """How far apart two regular faces measure, in group tolerances."""
    ma, mb = a.get("measures", {}), b.get("measures", {})
    if any(k not in ma or k not in mb for k in groups.TOLERANCE):
        return None

    return max(abs(ma[k] - mb[k]) / groups.TOLERANCE[k]
               for k in groups.TOLERANCE)


def _same_kind(a: dict, b: dict) -> bool:
    """Same class and spacing: what a reader would pick between."""
    primary = a["class"].get("primary")
    mono = "monospaced" in a.get("traits", {})

    return primary is not None \
        and b["class"].get("primary") == primary \
        and ("monospaced" in b.get("traits", {})) == mono


def _facts(record: dict, ranked: list[str]) -> None:
    cls, facts = record["class"], record["facts"]
    measures, purpose = record.get("measures", {}), record["purpose"]

    print(f"# {record['name']} ({record['id']})\n")
    print(f"views rank: {ranked.index(record['id']) + 1} of {len(ranked)}")
    print("class:", _class(cls))
    for evidence in cls.get("evidence", []):
        print(f"  {evidence['source']}: {evidence['says']} "
              f"({evidence.get('score', evidence.get('verdict', ''))}, "
              f"{evidence['detail']})")

    print("traits:", ", ".join(record.get("traits", {})) or "none")
    print(f"intent: {purpose['intent']}, writing: {purpose.get('writing')}")
    print("designers:", ", ".join(facts["designers"]))
    print(f"added to Google Fonts: {facts['added']}, "
          f"licence: {facts.get('license')}")

    weights = facts.get("weights", [])
    axes = ", ".join(f"{a['tag']} {a['min']}–{a['max']}"
                     for a in facts.get("axes", []))
    print(f"weights: {min(weights)}–{max(weights)} ({len(weights)}), "
          f"italic: {'yes' if facts.get('italic') else 'no'}, "
          f"axes: {axes or 'none'}")
    for key in ("upstream", "website"):
        if key in facts:
            print(f"{key}: {facts[key]}")

    print(f"characters: {measures.get('chars')}, "
          f"by script: {measures.get('scripts')}")
    print("features:", " ".join(measures.get("features", [])))


def _class(cls: dict) -> str:
    named = [cls[k] for k in ("primary", "secondary", "sub") if k in cls]
    detail = cls.get("confidence") or cls.get("reason", "")
    if "candidates" in cls:
        detail += f", candidates {', '.join(cls['candidates'])}"

    return f"{' / '.join(named) or cls['status']} ({detail})"


def _compare(record: dict, neighbours: list, records: dict) -> None:
    """The family and its neighbours: measures, in words, shape hints."""
    rows = [("this", record["id"])] + neighbours

    print("\n## Measures\n")
    print("Evidence to weigh, never to quote: compare the rows, then "
          "write what a reader sees.\n")
    print("| family | why | class | "
          + " | ".join(k.replace("_", " ") for k in _MEASURES) + " |")
    print("| --- | --- | --- |" + " --- |" * len(_MEASURES))
    for kind, other_id in rows:
        other = records[other_id]
        values = [str(other["measures"].get(k, "")) for k in _MEASURES]
        print(f"| {other_id} | {kind} | {_class(other['class'])} | "
              + " | ".join(values) + " |")

    print(f"\n## Against {record['name']}, in words (confirm on the "
          "sheet)\n")
    for _kind, other_id in neighbours:
        words = in_words(record["measures"], records[other_id]["measures"])
        print(f"- {other_id}: {', '.join(words) or 'same proportions'}")

    print("\n## Shape hints (read off the pixels: confirm on the sheet)\n")
    for _kind, other_id in rows:
        hints = look.hints(records[other_id])
        print(f"- {other_id}: "
              + "; ".join(f"{k} {v}" for k, v in hints.items()))


def in_words(this: dict, other: dict) -> list[str]:
    """How `other`'s measures differ from `this`'s, as a reader would
    say it: "a little narrower", "much heavier". Differences within the
    group tolerance are left out.

    Args:
        this: The `[measures]` of the family the note is on.
        other: The `[measures]` of a neighbour.

    Returns:
        Phrases, largest differences first; empty when they match.
    """
    found = []
    for key, (more, less) in _WORDS.items():
        if key not in this or key not in other:
            continue

        apart = (other[key] - this[key]) / groups.TOLERANCE[key]
        if abs(apart) > 1:
            degree = "much" if abs(apart) > _MUCH else "a little"
            found.append((abs(apart),
                          f"{degree} {more if apart > 0 else less}"))

    if "stress" in this and "stress" in other:
        apart = abs(other["stress"]) - abs(this["stress"])
        if abs(apart) >= _STRESS_APART:
            lean = "leans more" if apart > 0 else "stands more upright"
            found.append((abs(apart) / _STRESS_APART, f"its o {lean}"))

    return [phrase for _size, phrase in sorted(found, reverse=True)]


def _said(record_id: str, records: dict) -> None:
    """What notes already written say of this family: agree with them,
    or fix them in the same change. List the family back as similar
    when it is among this one's closest."""
    name = records[record_id]["name"]
    said = []
    for other_id, note in notes.load().items():
        for entry in note.get("similar", []):
            if entry.get("id") == record_id:
                said.append(f"- {other_id} lists it as similar: "
                            f"{entry['differs']}")
        for entry in note.get("predecessors", []):
            if entry.get("id") == record_id:
                said.append(f"- {other_id} names it a predecessor: "
                            f"{entry['relation']} ({entry['kind']})")

    print(f"\n## What other notes say of {name}\n")
    print("\n".join(said) or "Nothing yet.")


def _description(record: dict) -> None:
    """Google's description: a source of facts, never of sentences."""
    tree = gfrepo.tree()
    commit = gfrepo.commit()
    paths = [f"{record['google']['dir']}/{name}" for name in _DESCRIPTIONS]
    paths = [p for p in paths if p in tree]

    print("\n## Google's description (facts only: never copy or "
          "paraphrase)\n")
    gfrepo.ensure([tree[p] for p in paths])
    for path in paths:
        print(f"source: https://github.com/google/fonts/blob/{commit}/{path}")
        print(_plain(gfrepo.read(tree[path]).decode("utf-8", "replace")))
        print()
    if not paths:
        print("None in google/fonts.")


def _plain(markup: str) -> str:
    """HTML as plain text, link targets kept in brackets."""
    text = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', r"\2 [\1]",
                  markup, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)

    return " ".join(html.unescape(text).split())
