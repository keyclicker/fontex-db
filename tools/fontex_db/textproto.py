"""A reader for protobuf text format, enough for Google's `METADATA.pb`.

It knows no schema: every field becomes a list of values (a field may
repeat), and a message becomes a dict of such lists.
"""

import re

_TOKEN = re.compile(
    r"""
    \s+ | \#[^\n]*                              # space and comments
    | (?P<str>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')
    | (?P<punct>[{}:<>;,\[\]])
    | (?P<word>[^\s{}:<>;,\[\]"']+)
    """,
    re.VERBOSE,
)

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "'": "'", "\\": "\\"}

Message = dict[str, list]


def parse(text: str) -> Message:
    """Parse a text-format message.

    Args:
        text: The file's contents.

    Returns:
        Field name → list of values. Values are `str`, `int`, `float`,
        `bool` or nested messages.

    Raises:
        ValueError: The text is not valid text format.
    """
    tokens = _tokens(text)
    message, at = _message(tokens, 0, closing=None)
    return message


def first(message: Message, field: str, default=None):
    """The first value of a field, or `default` when it is absent."""
    values = message.get(field)
    return values[0] if values else default


def _tokens(text: str) -> list[tuple[str, str]]:
    """Split the text into (kind, value) tokens."""
    out = []
    for match in _TOKEN.finditer(text):
        kind = match.lastgroup
        if kind:
            out.append((kind, match.group(kind)))

    return out


def _message(tokens, at: int, closing: str | None) -> tuple[Message, int]:
    """Read fields until `closing` (or the end). Returns message, index."""
    message: Message = {}
    while at < len(tokens):
        kind, value = tokens[at]
        if kind == "punct" and value == closing:
            return message, at + 1
        if kind == "punct" and value in ";,":
            at += 1
            continue
        if kind != "word":
            raise ValueError(f"expected a field name, got {value!r}")

        name, at = value, at + 1
        if tokens[at] == ("punct", ":"):
            at += 1

        kind, value = tokens[at]
        if kind == "punct" and value in "{<":
            nested, at = _message(tokens, at + 1, "}" if value == "{" else ">")
            message.setdefault(name, []).append(nested)
        else:
            value, at = _scalar(tokens[at]), at + 1

            # Adjacent string literals join into one: "a" "b" == "ab"
            while at < len(tokens) and tokens[at][0] == "str" \
                    and isinstance(value, str):
                value, at = value + _scalar(tokens[at]), at + 1

            message.setdefault(name, []).append(value)

    if closing:
        raise ValueError(f"missing {closing!r}")

    return message, at


def _scalar(token: tuple[str, str]):
    """Convert a string, number, bool or enum token to a Python value."""
    kind, value = token
    if kind == "str":
        return re.sub(
            r"\\(.)", lambda m: _ESCAPES.get(m.group(1), m.group(1)),
            value[1:-1],
        )
    if value in ("true", "false"):
        return value == "true"

    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value
