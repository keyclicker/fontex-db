"""Outside records: `outside/<id>.toml`, typefaces outside the catalogue
that family trees pass through (Helvetica, Futura, San Francisco…).

Hand-kept and model-written like notes, but no prose: who made it,
when, its licence and its own predecessors, each from a listed source.
`problems` holds the rules `schema/outside.schema.json` cannot say.
"""

import tomllib

from . import lineage, notes
from .paths import OUTSIDE


def load() -> dict[str, dict]:
    """Every outside record, by id."""
    return {path.stem: tomllib.loads(path.read_text())
            for path in sorted(OUTSIDE.glob("*.toml"))}


def problems(record: dict, text: str, families: dict[str, dict],
             outside: dict[str, dict]) -> list[str]:
    """What is wrong with one outside record beyond its schema.

    Args:
        record: The record as parsed.
        text: The file as written, for the layout rule.
        families: Every family record, by id.
        outside: Every outside record, by id.

    Returns:
        Messages, empty when the record is sound.
    """
    out = []
    record_id, name = record.get("id"), record.get("name")

    # One id and one name per typeface, across both kinds of record
    if record_id in families:
        out.append(f"id {record_id!r} is a family's: a family in the "
                   "catalogue needs no outside record")
    family_names = {r["name"]: i for i, r in families.items()}
    if name in family_names:
        out.append(f"name {name!r} is the family "
                   f"{family_names[name]!r}'s")

    urls = [s.get("url") for s in record.get("sources", [])]
    for url in sorted({u for u in urls if urls.count(u) > 1}):
        out.append(f"source {url} is listed twice")

    names = {i: r["name"] for i, r in (families | outside).items()}
    predecessors = record.get("predecessors", [])
    out += lineage.entries("predecessors", record_id, predecessors, names)
    out += lineage.sourced("predecessors", predecessors, set(urls))
    out += notes.long_lines(text)

    return out
