"""Family trees: the links between families and the typefaces they come
from.

A link is a `[[predecessors]]` entry, in a note (`notes/<id>.toml`) or
in an outside record (`outside/<id>.toml`, a typeface outside the
catalogue). Every link names a record by `id`, a family or an outside
typeface, so a tree reads up from either:

    Inter ← San Francisco ← Helvetica ← Akzidenz-Grotesk

A link's `relation` is `based-on` (the same design carried on) or
`inspired-by` (a new design that takes after another), and a page says
so: no source, no link. A peer a reader could pick instead is in a
note's `[[similar]]`, never in the tree. The rules shared by notes and
outside records are here (`entries`, `sourced`), and those of the whole
graph (`peers`, `cycles`, `orphans`).
"""


def entries(key: str, owner: str, items: list[dict],
            names: dict[str, str]) -> list[str]:
    """An entry's `id` is a record of that `name`; a `name` that is a
    record's comes with its `id`, so an app can follow it.

    Args:
        key: The list the entries come from (`predecessors`, `similar`).
        owner: The id of the note or record that lists them.
        items: The entries.
        names: Record id → name, families and outside typefaces alike.

    Returns:
        Messages, empty when every entry is sound.
    """
    out = []
    by_name = {name: record_id for record_id, name in names.items()}

    for entry in items:
        name, entry_id = entry.get("name"), entry.get("id")
        if entry_id is None:
            if name in by_name:
                out.append(f"{key}: {name} is a record: give its id "
                           f"{by_name[name]!r}")
        elif entry_id not in names:
            out.append(f"{key}: {entry_id!r} has no record: write "
                       f"outside/{entry_id}.toml first")
        elif names[entry_id] != name:
            out.append(f"{key}: {entry_id!r} is named "
                       f"{names[entry_id]!r}, not {name!r}")
        if entry_id == owner:
            out.append(f"{key}: the record itself")

    listed = [e.get("name") for e in items]
    for name in sorted({n for n in listed if listed.count(n) > 1}):
        out.append(f"{key}: {name} is listed twice")

    return out


def sourced(key: str, items: list[dict], urls: set[str]) -> list[str]:
    """An entry's source is a page the same file lists."""
    return [f"{key}: {e.get('name')}'s source {e['source']} is not in "
            "`[[sources]]`: list the page there with what it backs"
            for e in items
            if e.get("source") and e["source"] not in urls]


def peers(links: dict[str, list[str]],
          similar: dict[str, list[str]]) -> list[tuple[str, str]]:
    """A similar family is a peer: neither a parent nor a child.

    Args:
        links: Record id → the ids of its predecessors.
        similar: Note id → the ids it lists as similar.

    Returns:
        (note id, message) for each entry that belongs to the tree.
    """
    out = []
    for note_id, ids in similar.items():
        for other in ids:
            if other in links.get(note_id, []):
                out.append((note_id, f"similar: {other!r} is its "
                                     "predecessor: a peer, not a parent"))
            if note_id in links.get(other, []):
                out.append((note_id, f"similar: {other!r} names it as a "
                                     "predecessor: a peer, not a child"))

    return out


def cycles(links: dict[str, list[str]]) -> list[list[str]]:
    """Every loop in the graph, once each, from its smallest id.

    Args:
        links: Record id → the ids of its predecessors.

    Returns:
        Each loop as ids, the first repeated at the end: `a ← b ← a`.
    """
    found = set()
    done: set[str] = set()

    def walk(node: str, path: list[str]) -> None:
        if node in path:
            loop = path[path.index(node):]
            start = loop.index(min(loop))
            found.add(tuple(loop[start:] + loop[:start]))
            return
        if node in done:
            return
        for parent in links.get(node, []):
            walk(parent, path + [node])
        done.add(node)

    for node in sorted(links):
        walk(node, [])

    return [list(loop) + [loop[0]] for loop in sorted(found)]


def orphans(outside: set[str], named: set[str]) -> list[str]:
    """Outside records that no note or record names: a reference point
    nobody refers to."""
    return sorted(outside - named)
