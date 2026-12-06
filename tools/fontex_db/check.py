"""`fontex-db check`: validate every file of the database.

Checks, all from the repository alone (no cache, no network):

- every record, group and note against its JSON Schema;
- ids match file names and are unique, Google names are unique;
- every vocabulary term is in `schema/vocabulary.toml`, and a sub-style
  belongs to its class;
- group members exist and belong to one group only;
- popularity rows name existing records, once each;
- a note belongs to a record, is plain words without measurements or
  jargon, lists predecessors and similar families that exist under
  their names, rendered what it compares, cites its documented
  predecessors, repeats no source, and keeps to the layout
  (`notes.problems`);
- a reviewed class says who reviewed it: a person or a model;
- `dist/` and the vocabulary tables of docs/schema.md are what
  `fontex-db dist` would write now.
"""

import csv
import json
import tomllib
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from . import dist, docs, notes
from . import records as records_step
from .classify import vocabulary
from .paths import FAMILIES, GROUPS, NOTES, POPULARITY, ROOT, SCHEMA


class Problems:
    """Collects problems, each with the file it is in."""

    def __init__(self):
        self.items: list[str] = []

    def add(self, path: Path, message: str) -> None:
        self.items.append(f"{path.relative_to(ROOT)}: {message}")


def run() -> list[str]:
    """Every problem found, as `file: message` lines. Empty is a pass."""
    problems = Problems()
    validators = _validators()

    records = _load(FAMILIES, validators["family"], problems)
    groups = _load(GROUPS, validators["group"], problems)

    _check_records(records, problems)
    _check_groups(groups, records, problems)
    _check_popularity(records, problems)
    _check_notes(validators["note"], records, problems)
    if not problems.items:
        _check_dist(problems)

    return problems.items


def _validators() -> dict[str, Draft202012Validator]:
    """A validator per schema, resolving references between them."""
    schemas = {
        name: json.loads((SCHEMA / f"{name}.schema.json").read_text())
        for name in ("family", "group", "note")
    }
    registry = Registry().with_resources(
        (s["$id"], Resource.from_contents(s)) for s in schemas.values()
    )
    return {
        name: Draft202012Validator(schema, registry=registry)
        for name, schema in schemas.items()
    }


def _load(directory: Path, validator, problems) -> dict[str, tuple]:
    """Parse and validate every TOML file. Returns id → (path, data)."""
    out = {}
    for path in sorted(directory.glob("*.toml")):
        try:
            data = tomllib.loads(path.read_text())
        except tomllib.TOMLDecodeError as error:
            problems.add(path, f"not valid TOML: {error}")
            continue

        for error in validator.iter_errors(data):
            where = "/".join(map(str, error.absolute_path)) or "(top)"
            problems.add(path, f"{where}: {error.message}")

        if data.get("id") != path.stem:
            problems.add(path, f"id {data.get('id')!r} is not the file name")
        out[path.stem] = (path, data)

    return out


def _check_notes(validator, records: dict, problems: Problems) -> None:
    """Every note: its schema on the folded text, then `notes.problems`."""
    by_id = {record_id: record for record_id, (_p, record) in records.items()}

    for path in sorted(NOTES.glob("*.toml")):
        text = path.read_text()
        try:
            note = tomllib.loads(text)
        except tomllib.TOMLDecodeError as error:
            problems.add(path, f"not valid TOML: {error}")
            continue

        if note.get("id") != path.stem:
            problems.add(path, f"id {note.get('id')!r} is not the file name")

        errors = list(validator.iter_errors(notes.folded(note)))
        for error in errors:
            where = "/".join(map(str, error.absolute_path)) or "(top)"
            problems.add(path, f"{where}: {error.message}")

        # The other rules read fields the schema has just refused
        if not errors:
            for message in notes.problems(note, text, by_id):
                problems.add(path, message)


def _check_records(records: dict, problems: Problems) -> None:
    vocab = vocabulary()
    moods = set(vocab.moods)
    intents = {i["id"] for i in vocab.raw["intent"]}
    uses = {u["id"] for u in vocab.raw["use"]}
    google_names: dict[str, str] = {}

    for record_id, (path, record) in records.items():
        if google := record.get("ids", {}).get("google"):
            if google in google_names:
                problems.add(path, f"Google name {google!r} is also "
                                   f"{google_names[google]}")
            google_names[google] = record_id

        cls = record.get("class", {})
        # A reviewed confidence and its reviewer come as a pair
        stated = cls.get("confidence")
        expected = records_step.REVIEWED.get(
            cls.get("reviewed", {}).get("reviewer"))
        if stated != expected and (
                expected or stated in records_step.REVIEWED.values()):
            problems.add(path, f"confidence {stated!r} does not match "
                               "who reviewed the class")

        named = [cls[k] for k in ("primary", "secondary") if k in cls]
        named += cls.get("candidates", [])
        named += [e["says"] for e in cls.get("evidence", [])
                  if e["says"] in vocab.classes]
        for term in named:
            if term not in vocab.classes:
                problems.add(path, f"class {term!r} is not in the vocabulary")

        branches = {c["branch"] for c in vocab.classes.values()}
        for evidence in cls.get("evidence", []):
            if evidence["says"] not in vocab.classes \
                    and evidence["says"] not in branches:
                problems.add(path, f"evidence says {evidence['says']!r}, "
                                   "neither a class nor a branch")

        if sub := cls.get("sub"):
            if sub not in vocab.subs:
                problems.add(path, f"sub-style {sub!r} is not in the "
                                   "vocabulary")
            elif vocab.subs[sub]["class"] != cls.get("primary"):
                problems.add(path, f"sub-style {sub!r} belongs to "
                                   f"{vocab.subs[sub]['class']}, not "
                                   f"{cls.get('primary')}")

        for trait in record.get("traits", {}):
            if trait not in vocab.traits:
                problems.add(path, f"trait {trait!r} is not in the "
                                   "vocabulary")

        for kind, scores in record.get("mood", {}).items():
            if isinstance(scores, dict):
                for mood in scores:
                    if mood not in moods or vocab.moods[mood] != kind:
                        problems.add(path, f"mood {kind}.{mood} is not in "
                                           "the vocabulary")

        purpose = record.get("purpose", {})
        if purpose.get("intent") not in intents:
            problems.add(path, f"intent {purpose.get('intent')!r} is not "
                               "in the vocabulary")
        for use in purpose.get("uses", []):
            if use not in uses:
                problems.add(path, f"use {use!r} is not in the vocabulary")


def _check_groups(groups: dict, records: dict, problems: Problems) -> None:
    seen: dict[str, str] = {}
    for group_id, (path, group) in groups.items():
        for member in group.get("members", []):
            if member not in records:
                problems.add(path, f"member {member!r} has no record")
            if member in seen:
                problems.add(path, f"{member} is also in {seen[member]}")
            seen[member] = group_id


def _check_popularity(records: dict, problems: Problems) -> None:
    if not POPULARITY.exists():
        problems.add(POPULARITY, "missing")
        return

    seen = set()
    with POPULARITY.open() as file:
        for line, row in enumerate(csv.DictReader(file), start=2):
            if row["id"] not in records:
                problems.add(POPULARITY, f"line {line}: {row['id']!r} has "
                                         "no record")
            if row["id"] in seen:
                problems.add(POPULARITY, f"line {line}: {row['id']} twice")
            if not row["views_30d"].isdigit():
                problems.add(POPULARITY, f"line {line}: views "
                                         f"{row['views_30d']!r}")
            seen.add(row["id"])


def _check_dist(problems: Problems) -> None:
    from .paths import DIST

    for name, text in dist.build().items():
        path = DIST / name
        if not path.exists() or path.read_text() != text:
            problems.add(path, "stale: run `fontex-db dist`")

    if docs.DOC.read_text() != docs.render():
        problems.add(docs.DOC, "vocabulary tables stale: run `fontex-db dist`")
