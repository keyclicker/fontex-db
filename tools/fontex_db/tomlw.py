"""A small, deterministic TOML writer for the records.

Keys keep the order they were given in. A table whose contents fit on
one line becomes an inline table; arrays wrap at `WIDTH`, so a record
reads (and diffs) well. Integral floats are written as integers.
"""

import json
import re

WIDTH = 76

_BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+$")


def dumps(data: dict, header: str = "") -> str:
    """Write a TOML document.

    Args:
        data: Values of str, int, float, bool, list or dict. None and
            empty lists or tables are left out.
        header: Comment lines to put on top, without `#`.

    Returns:
        The document, ending in a newline.
    """
    lines = [f"# {line}".rstrip() for line in header.splitlines()]
    if lines:
        lines.append("")

    _table(data, [], lines)
    while lines and lines[-1] == "":
        lines.pop()

    return "\n".join(lines) + "\n"


def _table(data: dict, path: list[str], lines: list[str]) -> None:
    """Write a table's plain keys, then its sub-tables."""
    data = {k: v for k, v in data.items() if not _empty(v)}
    tables = {k: v for k, v in data.items()
              if isinstance(v, dict) and not _fits_inline(k, v)
              or _is_table_array(v)}

    if path and (len(tables) < len(data) or not data):
        lines.append(f"[{'.'.join(map(_key, path))}]")

    for key, value in data.items():
        if key not in tables:
            lines.extend(_assignment(key, value))
    if len(tables) < len(data):
        lines.append("")

    for key, value in tables.items():
        if isinstance(value, list):
            for item in value:
                if any(isinstance(v, dict) and not _fits_inline(k, v)
                       for k, v in item.items()):
                    raise ValueError(f"{key}: nested tables in a table array")

                lines.append(f"[[{'.'.join(map(_key, path + [key]))}]]")
                _table(item, [], lines)
        else:
            _table(value, path + [key], lines)


def _is_table_array(value) -> bool:
    """A list of tables too wide to read inline, one per line."""
    return isinstance(value, list) and any(
        isinstance(v, dict) and len(_inline(v)) > 2 * WIDTH for v in value
    )


def _fits_inline(key: str, value: dict) -> bool:
    """Whether a table is small enough to write on its key's line."""
    if any(isinstance(v, (dict, list)) and v for v in value.values()):
        return False

    return len(_key(key)) + 3 + len(_inline(value)) <= WIDTH


def _assignment(key: str, value) -> list[str]:
    """`key = value`, wrapped over lines when the value is a long array."""
    one_line = f"{_key(key)} = {_value(value)}"
    if not isinstance(value, list) or len(one_line) <= WIDTH:
        return [one_line]

    items = [_value(v) for v in value]
    if any(isinstance(v, dict) for v in value):
        return [f"{_key(key)} = ["] + [f"  {i}," for i in items] + ["]"]

    out, line = [f"{_key(key)} = ["], "  "
    for item in items:
        if len(line) + len(item) + 2 > WIDTH and line.strip():
            out.append(line.rstrip())
            line = "  "
        line += item + ", "
    out.append(line.rstrip())
    return out + ["]"]


def _value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ", ".join(_value(v) for v in value) + "]"
    if isinstance(value, dict):
        return _inline(value)

    raise TypeError(f"cannot write {type(value).__name__} to TOML")


def _inline(value: dict) -> str:
    pairs = [f"{_key(k)} = {_value(v)}" for k, v in value.items()
             if not _empty(v)]
    return "{ " + ", ".join(pairs) + " }" if pairs else "{}"


def _empty(value) -> bool:
    return value is None or value == [] or value == {}


def _key(key: str) -> str:
    return key if _BARE_KEY.match(key) else json.dumps(key, ensure_ascii=False)
