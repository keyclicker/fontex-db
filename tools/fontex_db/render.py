"""`fontex-db render`: families side by side, for a note writer's eyes.

Draws the same lines of text in each family's measured file (the
regular face, at the instance `[measures]` names) on one sheet, on a
shared baseline, so differences in shape show. The font files come
from the cache; the sheet goes wherever `--out` says, never into the
repository.

Needs Pillow, which the `dev` dependency group installs.
"""

import io
import sys
import tomllib
from pathlib import Path

from fontTools.ttLib import TTFont

from . import gfrepo
from .paths import FAMILIES

# Words with the letters that tell faces apart, then those letters alone
TEXT = ["Hamburgefonstiv Rag Quiz", "aegt fjyrk CGQRMW 0123456789 &?! il1I"]
SIZE = 56

WIDTH = 1500
MARGIN = 16
LABEL_HEIGHT = 30

_INK, _PAPER, _LABEL, _RULE = "black", "white", (170, 40, 40), (215, 215, 215)


def run(ids: list[str], out: Path, text: list[str] | None = None,
        size: int = SIZE) -> None:
    """Write the sheet for `ids`, in the order given, to `out` (PNG)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        sys.exit("render needs Pillow: run it through `uv run`, which "
                 "installs the dev group")

    lines = text or TEXT
    records = [_record(record_id) for record_id in ids]
    fonts_ = fonts(records, size)

    line_height = round(size * 1.45)
    row_height = LABEL_HEIGHT + line_height * len(lines) + MARGIN
    image = Image.new("RGB", (WIDTH, row_height * len(records)), _PAPER)
    draw = ImageDraw.Draw(image)
    label_font = ImageFont.load_default(17)

    for row, (record, font) in enumerate(zip(records, fonts_)):
        top = row * row_height
        draw.text((MARGIN, top + 6), _label(record), fill=_LABEL,
                  font=label_font)

        for n, line in enumerate(lines):
            baseline = top + LABEL_HEIGHT + line_height * n + size
            draw.text((MARGIN, baseline), line, fill=_INK, font=font,
                      anchor="ls")

        rule = top + row_height - 1
        draw.line((0, rule, WIDTH, rule), fill=_RULE)

    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    print(f"  {out}: {len(records)} families", file=sys.stderr)


def _record(record_id: str) -> dict:
    path = FAMILIES / f"{record_id}.toml"
    if not path.exists():
        sys.exit(f"{record_id}: no record")

    record = tomllib.loads(path.read_text())
    if "file" not in record.get("measures", {}):
        sys.exit(f"{record_id}: no measured font file to draw")

    return record


def fonts(records: list[dict], size: int) -> list:
    """Each record's measured file as a Pillow font at `size` pixels,
    set to its measured instance."""
    from PIL import ImageFont

    tree = gfrepo.tree()
    oids = [tree[f"{r['google']['dir']}/{r['measures']['file']}"]
            for r in records]
    gfrepo.ensure(oids)
    blobs = gfrepo.read_many(oids)

    out = []
    for record, oid in zip(records, oids):
        data = blobs[oid]
        font = ImageFont.truetype(io.BytesIO(data), size)

        if location := record["measures"].get("location"):
            axes = TTFont(io.BytesIO(data), lazy=True)["fvar"].axes
            font.set_variation_by_axes(
                [location.get(a.axisTag, a.defaultValue) for a in axes])

        out.append(font)

    return out


def _label(record: dict) -> str:
    """Name, class and the measures a writer quotes."""
    cls, measures = record["class"], record["measures"]
    named = [cls[k] for k in ("primary", "secondary", "sub") if k in cls]
    numbers = [f"{short} {measures[key]}" for short, key in
               (("x", "x_height"), ("cap", "cap_height"),
                ("width", "avg_width"), ("stem", "stem"),
                ("contrast", "contrast"), ("stress", "stress"))
               if key in measures]

    return (f"{record['name']} ({record['id']})  |  "
            f"{' / '.join(named) or cls['status']}  |  "
            + "  ".join(numbers))
