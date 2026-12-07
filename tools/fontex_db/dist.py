"""`dist/`: the small generated files an app loads.

- `index.json`: every family with what a list, a search and a filter
  panel need (a reviewed class with who reviewed it and when), and the
  filter vocabulary in display order: class and sub-style, then
  traits, purpose, and mood last.
- `match.json`: PostScript and family names → record ids, with the
  vendor and manufacturer of each candidate's sources.
- `notes.json`: per note, by record id, what a list row shows: the
  one-line summary, who wrote it (`written`, `revisions`), the
  predecessors and the similar families (names, ids to link, the
  predecessor's relation and kind, and a resemblance's label). Then
  every outside typeface, by id: who made it, when, its licence, its
  own predecessors and who wrote the record, so a family tree is drawn
  from this file alone. It is
  a file of its own so the index stays small: an app loads it when it
  shows notes, and `notes/<id>.toml` when a family is opened.

All are built from the committed records, groups, popularity and notes,
so `fontex-db check` can tell when they are stale.
"""

import json
import unicodedata
from collections import Counter

from . import groups as groups_step
from . import notes, outside, popularity
from .classify import vocabulary
from .paths import DIST

FORMAT = 1

# A label: who wrote or decided something, the same everywhere
LABEL = ("by", "model", "person", "date")


def build() -> dict[str, str]:
    """File name → contents, from the repository's data."""
    records = groups_step.load_records()
    groups = groups_step.load()
    views = popularity.load()

    return {
        "index.json": _index(records, groups, views),
        "match.json": _match(records),
        "notes.json": _notes(notes.load(), outside.load()),
    }


def run() -> int:
    """Rewrite `dist/`. Returns how many files changed."""
    DIST.mkdir(exist_ok=True)
    changed = 0
    for name, text in build().items():
        path = DIST / name
        if not path.exists() or path.read_text() != text:
            path.write_text(text)
            changed += 1

    return changed


def normalize(name: str) -> str:
    """A family name as `match.json` keys it: letters and digits only,
    case-folded (`Noto Sans Symbols2` and `Noto Sans Symbols 2` meet)."""
    folded = unicodedata.normalize("NFKD", name).casefold()
    return "".join(c for c in folded if c.isalnum())


# ----------------------------------------------------------------------
# index.json
# ----------------------------------------------------------------------

def _index(records: dict, groups: dict, views: dict) -> str:
    membership = groups_step.membership(groups)
    families = [_index_entry(r, membership, views) for r in records.values()]

    group_list = {}
    for group_id, group in groups.items():
        leader = max(group["members"],
                     key=lambda m: (views.get(m, (0, ""))[0], m))
        group_list[group_id] = {
            "name": group["name"], "kind": group["kind"], "leader": leader,
        }

    as_of = sorted({date for _views, date in views.values()})
    head = {
        "format": FORMAT,
        "views_as_of": as_of[-1] if as_of else None,
        "facets": _facets(families),
        "groups": group_list,
    }
    return _json_lines(head, "families", families)


def _index_entry(record: dict, membership: dict, views: dict) -> dict:
    """One family's line in the index: only what lists and filters use."""
    cls = record.get("class", {})
    facts = record["facts"]
    purpose = record["purpose"]
    entry = {
        "id": record["id"],
        "name": record["name"],
        "designers": facts["designers"],
        "class": {k: cls[k] for k in
                  ("status", "primary", "secondary", "sub", "confidence",
                   "scope", "reason", "candidates") if k in cls}
        | ({"reviewed": _pick(cls["reviewed"], LABEL)}
           if "reviewed" in cls else {}),
        "traits": sorted(record.get("traits", {})),
        "intent": purpose["intent"],
        "writing": purpose.get("writing"),
        "uses": purpose.get("uses", []),
        "mood": sorted(
            mood for kind, moods in record.get("mood", {}).items()
            if isinstance(moods, dict) for mood in moods
        ),
        "group": membership.get(record["id"]),
        "views_30d": views.get(record["id"], (None, None))[0],
        "google_category": record["google"]["category"],
        "added": facts["added"],
        "weights": [min(facts["weights"]), max(facts["weights"])]
        if facts.get("weights") else None,
        "italic": facts.get("italic", False),
        "variable": bool(facts.get("axes")),
    }
    return {k: v for k, v in entry.items() if v not in (None, [], {})}


def _facets(families: list[dict]) -> list[dict]:
    """The filter vocabulary, in the order a filter panel shows it."""
    vocab = vocabulary()
    count = Counter()
    for family in families:
        cls = family["class"]
        for key in ("primary", "secondary"):
            if key in cls:
                count["class", cls[key]] += 1
        if "sub" in cls:
            count["sub", cls["sub"]] += 1
        count["status", cls["status"]] += 1
        for trait in family.get("traits", []):
            count["trait", trait] += 1
        count["intent", family["intent"]] += 1
        if "writing" in family:
            count["writing", family["writing"]] += 1
        for use in family.get("uses", []):
            count["use", use] += 1
        for mood in family.get("mood", []):
            count["mood", mood] += 1

    def term(kind, entry, *keys):
        return {"id": entry["id"]} \
            | {k: entry[k] for k in keys if k in entry} \
            | {"count": count[kind, entry["id"]]}

    classes = [
        term("class", c, "name", "branch", "definition") | {
            "subs": [term("sub", s, "name", "definition")
                     for s in vocab.subs.values() if s["class"] == c["id"]],
        }
        for c in vocab.classes.values()
    ]
    moods = [
        {"kind": m["kind"],
         "terms": [{"id": i, "count": count["mood", i]} for i in m["ids"]]}
        for m in vocab.raw["mood"]
    ]
    writings = sorted(
        ({"id": w, "count": n} for (kind, w), n in count.items()
         if kind == "writing"),
        key=lambda t: (-t["count"], t["id"]),
    )

    return [
        {"key": "class", "tier": 1, "label": "Class",
         "statuses": {s: count["status", s]
                      for s in ("derived", "open", "not-applicable")},
         "terms": classes},
        {"key": "traits", "tier": 2, "label": "Traits",
         "terms": [term("trait", t, "name", "definition")
                   for t in vocab.traits.values()]},
        {"key": "intent", "label": "Intent",
         "terms": [term("intent", t, "definition")
                   for t in vocab.raw["intent"]]},
        {"key": "writing", "label": "Writing system", "terms": writings},
        {"key": "uses", "label": "Uses",
         "terms": [term("use", t, "definition") for t in vocab.raw["use"]]},
        {"key": "mood", "tier": 3, "label": "Mood", "subjective": True,
         "source": "Google Fonts tags", "groups": moods},
    ]


# ----------------------------------------------------------------------
# match.json
# ----------------------------------------------------------------------

def _match(records: dict) -> str:
    postscript: dict[str, list[str]] = {}
    family: dict[str, list[str]] = {}
    sources: dict[str, list[dict]] = {}

    for record_id, record in records.items():
        ids = record["ids"]
        for name in ids.get("postscript", []):
            postscript.setdefault(name, []).append(record_id)

        names = {record["name"], ids.get("google")}
        names |= {s.get("family") for s in ids.get("source", [])}
        for name in sorted({normalize(n) for n in names if n}):
            family.setdefault(name, []).append(record_id)

        sources[record_id] = [
            {k: s[k] for k in ("from", "vendor", "manufacturer") if k in s}
            for s in ids.get("source", [])
        ]

    data = {
        "format": FORMAT,
        "postscript": dict(sorted(postscript.items())),
        "family": dict(sorted(family.items())),
        "sources": sources,
    }
    return json.dumps(data, ensure_ascii=False, sort_keys=False,
                      separators=(",", ":")) + "\n"


# ----------------------------------------------------------------------
# notes.json
# ----------------------------------------------------------------------

def _notes(notes: dict[str, dict], others: dict[str, dict]) -> str:
    """Record id → summary, predecessors and similar, one note per line;
    then outside id → who, when, licence and predecessors, one per line.
    """
    def links(entries):
        return [_pick(p, ("name", "id", "relation", "kind") + LABEL)
                for p in entries]

    def note_row(note):
        written = note["written"]
        revisions = [_pick(r, LABEL) for r in written.get("revisions", [])]
        return {
            "summary": note["summary"],
            "written": _pick(written, LABEL),
            **({"revisions": revisions} if revisions else {}),
            "predecessors": links(note["predecessors"]),
            "similar": [_pick(s, ("name", "id")) for s in note["similar"]],
        }

    def outside_row(record):
        return _pick(record, ("name", "designers", "foundry", "year",
                              "circa", "licence")) \
            | {"predecessors": links(record["predecessors"]),
               "written": _pick(record["written"], LABEL)}

    def lines(rows):
        return ",\n".join(
            json.dumps(row_id, ensure_ascii=False) + ":"
            + json.dumps(row, ensure_ascii=False, separators=(",", ":"))
            for row_id, row in rows)

    head = json.dumps({"format": FORMAT}, separators=(",", ":"))
    body = lines((i, note_row(n)) for i, n in notes.items())
    tail = lines((i, outside_row(r)) for i, r in others.items())

    return (head[:-1] + ',"notes":{\n' + body + '\n},"outside":{\n'
            + tail + "\n}}\n")


def _pick(entry: dict, keys: tuple) -> dict:
    """`entry`'s `keys` that it has, in that order."""
    return {k: entry[k] for k in keys if k in entry}


def _json_lines(head: dict, key: str, items: list[dict]) -> str:
    """JSON with one array item per line, so a diff shows per family."""
    body = json.dumps(head, ensure_ascii=False, separators=(",", ":"))
    lines = [json.dumps(i, ensure_ascii=False, separators=(",", ":"))
             for i in items]
    return (body[:-1] + f',"{key}":[\n' + ",\n".join(lines) + "\n]}\n")
