"""Shape hints for a note writer, read off the regular face's letters.

`[measures]` holds proportions; a note also names letter shapes: a
single-storey `a`, square dots, an open `c`. These hints draw a few
letters large and read such facts off the pixels, so a writer can state
them for a family and its neighbours without trusting memory. They are
hints for `fontex-db brief`, not record fields: confirm each on the
rendered sheet before writing it down. Each says what the eye sees,
then the reading it rests on in brackets: evidence, not text to copy.

Needs Pillow, like `render`.
"""

from . import render

SIZE = 400        # pixels per em: letters are drawn this large
PAD = 40

_PAPER, _INK, _SEEN = 255, 0, 128

# Areas are told apart by grey levels below `_SEEN`: a letter has a few
_MAX_AREAS = 100

# A bowl's counter this far, in x-heights, from the top of the `a` or
# from the baseline of the `g` leaves room for a second storey
_STOREY_GAP = 0.3


def hints(record: dict) -> dict[str, str]:
    """The hints for one record, as label → short text, in print order."""
    font = render.fonts([record], SIZE)[0]

    def bitmap(char):
        return _Bitmap(font, char)

    out = {}
    x_height = bitmap("x").height
    cap_height = bitmap("H").height
    if not x_height or not cap_height:
        return out

    if x_height > 0.97 * cap_height:
        out["lowercase"] = "none: capitals stand in"
    else:
        out["a"] = _storeys_a(bitmap("a"), x_height)
        out["g"] = _storeys_g(bitmap("g"), x_height)
        out["i dot"] = _dot(bitmap("i"))
        out["c"] = _aperture(bitmap("c"))
        out["ascenders"] = _ascenders(bitmap("l").height / cap_height)

    out["o"] = _roundness(bitmap("o"))
    out["capitals"] = _cap_widths(font.getlength("E") / font.getlength("O"))
    out["figures"] = _figures(font, bitmap, cap_height)

    return {k: v for k, v in out.items() if v}


class _Bitmap:
    """One character drawn black on white, with what its pixels tell."""

    def __init__(self, font, char: str):
        from PIL import Image, ImageDraw

        self._draw = ImageDraw
        side = SIZE * 2 + PAD * 2
        self.image = Image.new("L", (side, side), _PAPER)
        ImageDraw.Draw(self.image).text(
            (PAD, PAD + SIZE), char, fill=_INK, font=font, anchor="ls")

        # The box of full ink: grey edge pixels are left out of it
        self.box = self.image.point(lambda p: 255 * (p == _INK)).getbbox()
        self.baseline = PAD + SIZE

    @property
    def height(self) -> int:
        """Ink height above the baseline, in pixels."""
        return self.baseline - self.box[1] if self.box else 0

    def counters(self) -> list[tuple]:
        """Enclosed counters, largest first: see `_areas`.

        The paper around the letter is filled first, so only enclosed
        paper is left to find.
        """
        image = self.image.point(lambda p: _INK if p < 128 else _PAPER)
        self._draw.floodfill(image, (0, 0), _SEEN)
        return _areas(image, _PAPER, self._draw)

    def strokes(self) -> list[tuple]:
        """Separate ink shapes, largest first: see `_areas`."""
        image = self.image.point(lambda p: _INK if p < 128 else _PAPER)
        return _areas(image, _INK, self._draw)


def _areas(image, value: int, draw) -> list[tuple]:
    """Connected areas of `value` in a bitmap, largest first.

    Each is (pixels, top, bottom, left, right). Uses up the bitmap:
    every area found is painted over.
    """
    found = []
    for mark in range(1, _MAX_AREAS + 1):
        box = image.point(lambda p: 255 * (p == value)).getbbox()
        if not box:
            break

        row = image.crop((box[0], box[1], box[2], box[1] + 1)).tobytes()
        draw.floodfill(image, (box[0] + row.index(value), box[1]), mark)
        area = image.point(lambda p: 255 * (p == mark))
        left, top, right, bottom = area.getbbox()
        found.append((area.histogram()[255], top, bottom, left, right))

    return sorted(found, reverse=True)


def _storeys_a(a: _Bitmap, x_height: int) -> str:
    """A double-storey `a` keeps its bowl below a roof: the counter
    starts well under the top of the letter."""
    counters = a.counters()
    if not counters:
        return ""

    _pixels, top, _bottom, *_ = counters[0]
    roofed = top - a.box[1] > _STOREY_GAP * x_height
    return "double-storey" if roofed else "single-storey"


def _storeys_g(g: _Bitmap, x_height: int) -> str:
    """A single-storey `g` has one bowl that sits on the baseline; a
    double-storey one a bowl that ends above it, over a loop that is
    closed (a second counter) or left open."""
    counters = [c for c in g.counters() if c[0] > SIZE]
    if not counters:
        return ""
    if len(counters) > 1:
        return "double-storey"

    _pixels, _top, bottom, *_ = counters[0]
    raised = g.baseline - bottom > _STOREY_GAP * x_height
    return "double-storey, open loop" if raised else "single-storey"


def _dot(i: _Bitmap) -> str:
    """Round or square, from how much of its box the dot fills."""
    strokes = i.strokes()
    if len(strokes) < 2:
        return ""

    pixels, top, bottom, left, right = min(strokes, key=lambda s: s[1])
    fill = pixels / ((bottom - top) * (right - left))
    if fill > 0.93:
        return "square"

    return "round" if fill < 0.86 else "rounded square"


def _roundness(o: _Bitmap) -> str:
    """How far the `o` is from an ellipse (0.79 of its box) to a box."""
    if not o.box or not o.counters():
        return ""

    left, top, right, bottom = o.box
    ink = o.strokes()[0][0]
    fill = (ink + o.counters()[0][0]) / ((right - left) * (bottom - top))
    shape = "round" if fill < 0.845 else "squarish" if fill < 0.89 else "square"
    ratio = (right - left) / (bottom - top)
    width = ("wider than high" if ratio > 1.04
             else "as wide as high" if ratio >= 0.95
             else "a little narrow" if ratio >= 0.85 else "narrow")

    return (f"{shape}, {width} (fills {fill:.2f} of its box, "
            f"{ratio:.2f} wide per high)")


def _ascenders(ratio: float) -> str:
    """Height of the `l` against the `H`."""
    where = ("well above the capitals" if ratio > 1.09
             else "a little above the capitals" if ratio > 1.03
             else "level with the capitals" if ratio >= 0.97
             else "below the capitals")

    return f"{where} ({ratio:.2f} of cap height)"


def _cap_widths(ratio: float) -> str:
    """Width of the `E` against the `O`: low when capitals keep the
    roman or geometric contrast of widths, near 1 when evened out."""
    widths = ("varied, narrow E beside a round O" if ratio < 0.78
              else "fairly even" if ratio < 0.88 else "evened out")

    return f"{widths} (E/O {ratio:.2f})"


def _aperture(c: _Bitmap) -> str:
    """How open the `c` is, from the gap between its ends as a share of
    its height: 0 is closed."""
    if not c.box:
        return ""

    left, top, right, bottom = c.box
    column = left + round((right - left) * 0.9)
    pixels = c.image.crop((column, top, column + 1, bottom)).tobytes()
    inked = [n for n, p in enumerate(pixels) if p < 128]
    if not inked:
        return ""

    # The longest run of paper between the two terminals
    gap, run = 0, 0
    for p in pixels[inked[0]:inked[-1] + 1]:
        run = run + 1 if p >= 128 else 0
        gap = max(gap, run)

    share = gap / (bottom - top)
    words = ("nearly closed" if share < 0.3 else "fairly closed"
             if share < 0.45 else "open" if share < 0.6 else "wide open")

    return f"{words} (opening {share:.2f} of its height)"


def _figures(font, bitmap, cap_height: int) -> str:
    """Lining or old-style, proportional or tabular, as served by default."""
    three = bitmap("3")
    if not three.box:
        return ""

    below = three.box[3] - three.baseline
    style = "old-style" if below > 0.08 * cap_height else "lining"
    if style == "lining":
        ratio = three.height / cap_height
        size = ("taller than the capitals" if ratio > 1.04
                else "shorter than the capitals" if ratio < 0.96
                else "as tall as the capitals")
        style += f", {size} ({ratio:.2f} of cap height)"

    widths = {round(font.getlength(d)) for d in "0123456789"}
    return f"{style}, {'tabular' if len(widths) == 1 else 'proportional'}"
