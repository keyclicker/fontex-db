"""Measure each family's regular face from its real font file.

One file per family: the upright face nearest weight 400, at the
`wght` 400 instance when it is variable. Results are cached by the
file's git blob id, so a rerun measures only files that changed and
downloads nothing it has measured before.
"""

import io
import json
import math
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from fontTools import unicodedata

from . import gfrepo, textproto
from .google import Catalog, Family
from .paths import MEASURES

# Bump when a measurement changes: older cache entries are ignored
VERSION = 5

RAYS = 180            # directions sampled around the 'o'
RAYS_VALID = 0.9      # share of them that must cross a plain ring
STRESS_MAX_CONTRAST = 0.8  # above this, a stress angle is noise
SCRIPT_MIN_CHARS = 10      # a script counts from this many characters

_IGNORED_SCRIPTS = {"Zyyy", "Zinh", "Zzzz"}  # common, inherited, unknown
_COLOR_TABLES = ["COLR", "SVG ", "CBDT", "sbix"]


# ----------------------------------------------------------------------
# Step
# ----------------------------------------------------------------------

def run(catalog: Catalog, only: set[str] | None = None) -> dict:
    """Measure every family (or `only` these). Returns name → measures.

    Besides the regular face, every variable file of a family is read
    for the PostScript names of its named instances (`instances`):
    Google serves those instances as static files.
    """
    chosen, variable = {}, {}
    for family in catalog.families.values():
        if only and family.name not in only:
            continue
        if pick := regular_file(family):
            chosen[family.name] = pick
            variable[family.name] = _variable_files(family)

    oids = {oid for _f, oid in chosen.values()}
    oids |= {oid for files in variable.values() for _f, oid in files}
    todo = sorted(oid for oid in oids if not _cache_path(oid).exists())
    gfrepo.ensure(todo)

    if todo:
        print(f"  measuring {len(todo)} files", file=sys.stderr)
        with ProcessPoolExecutor(os.cpu_count()) as pool:
            jobs = {pool.submit(_measure_blob, oid): oid for oid in todo}
            for job, oid in jobs.items():
                try:
                    job.result()
                except Exception as error:  # noqa: BLE001: report, go on
                    print(f"  {oid}: {error}", file=sys.stderr)

    out = {}
    for name, (filename, oid) in chosen.items():
        if not (measures := _cached(oid)):
            continue

        instances = set(measures["identity"]["instances"])
        for _filename, other in variable[name]:
            instances |= set((_cached(other) or {}).get(
                "identity", {}).get("instances", []))
        measures["identity"]["instances"] = sorted(instances)
        out[name] = measures | {"file": filename}

    return out


def _variable_files(family: Family) -> list[tuple[str, str]]:
    """(filename, blob id) of each variable font file the family serves."""
    files = [textproto.first(f, "filename")
             for f in (family.metadata or {}).get("fonts", [])]
    return sorted({(f, family.files[f]) for f in files
                   if f in family.files and "[" in f})


def _cached(oid: str) -> dict | None:
    path = _cache_path(oid)
    return json.loads(path.read_text()) if path.exists() else None


def regular_file(family: Family) -> tuple[str, str] | None:
    """The (filename, blob id) of a family's upright face nearest 400."""
    if not family.metadata:
        return None

    fonts = [
        f for f in family.metadata.get("fonts", [])
        if textproto.first(f, "filename") in family.files
    ]
    if not fonts:
        return None

    def rank(font):
        italic = textproto.first(font, "style") != "normal"
        return italic, abs(textproto.first(font, "weight", 400) - 400)

    filename = textproto.first(min(fonts, key=rank), "filename")
    return filename, family.files[filename]


def _cache_path(oid: str):
    return MEASURES / f"v{VERSION}" / f"{oid}.json"


def _measure_blob(oid: str) -> None:
    """Worker: measure one blob and write its cache entry."""
    result = measure(gfrepo.read(oid))
    path = _cache_path(oid)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".part")
    temp.write_text(json.dumps(result, sort_keys=True))
    temp.replace(path)


# ----------------------------------------------------------------------
# Measuring one font
# ----------------------------------------------------------------------

def measure(data: bytes) -> dict:
    """Everything fontex-db records from one font file.

    Lengths are shares of the em, rounded to three places.

    Args:
        data: The font file's bytes (TrueType or CFF, not a collection).

    Returns:
        A dict with `identity`, `embedded` and `shape` parts.
    """
    font = TTFont(io.BytesIO(data), lazy=True)
    upm = font["head"].unitsPerEm
    location = _regular_location(font)
    glyphs = font.getGlyphSet(location=location or None)
    cmap = font.getBestCmap() or {}

    return {
        "identity": _identity(font),
        "embedded": _embedded(font),
        "shape": _shape(font, glyphs, cmap, upm) | {
            "upm": upm,
            "location": location,
        },
        "coverage": _coverage(cmap),
        "features": _features(font),
        "axes": _axes(font),
        "color": [t.strip() for t in _COLOR_TABLES if t in font],
    }


def _regular_location(font: TTFont) -> dict[str, float]:
    """The design location of the regular instance of a variable font."""
    if "fvar" not in font:
        return {}

    location = {}
    for axis in font["fvar"].axes:
        want = {"wght": 400, "wdth": 100}.get(axis.axisTag)
        if want is not None and axis.minValue <= want <= axis.maxValue:
            location[axis.axisTag] = float(want)
        else:
            location[axis.axisTag] = float(axis.defaultValue)

    return location


def _identity(font: TTFont) -> dict:
    """What tells this family and release apart from others."""
    name = font["name"]

    def text(*ids):
        for name_id in ids:
            if (value := name.getDebugName(name_id)) is not None:
                return value.strip()
        return None

    version = text(5) or ""
    number = re.search(r"\d+\.\d+", version)
    # Named instances' PostScript names, where the file stores them.
    # Names an instancer would derive are not facts: left out
    instances = []
    if "fvar" in font:
        for instance in font["fvar"].instances:
            ps_id = getattr(instance, "postscriptNameID", 0xFFFF)
            if ps_id not in (0xFFFF, 0) and (ps := text(ps_id)):
                instances.append(ps)

    vendor = font["OS/2"].achVendID if "OS/2" in font else ""
    return {
        "family": text(16, 1),
        "postscript": text(6),
        "instances": sorted(set(instances)),
        "version": number.group(0) if number
        else f"{font['head'].fontRevision:.3f}",
        "vendor": vendor.strip("\0 ").strip(),
        "manufacturer": text(8),
    }


def _embedded(font: TTFont) -> dict:
    """The classification the designer stored in the file, raw."""
    os2 = font["OS/2"] if "OS/2" in font else None
    if os2 is None:
        return {}

    panose = os2.panose
    return {
        "family_class": [os2.sFamilyClass >> 8, os2.sFamilyClass & 0xFF],
        "panose": [
            panose.bFamilyType, panose.bSerifStyle, panose.bWeight,
            panose.bProportion, panose.bContrast, panose.bStrokeVariation,
            panose.bArmStyle, panose.bLetterForm, panose.bMidline,
            panose.bXHeight,
        ],
        "weight_class": os2.usWeightClass,
        "width_class": os2.usWidthClass,
        "fixed_pitch": bool(font["post"].isFixedPitch),
    }


def _shape(font: TTFont, glyphs, cmap: dict, upm: int) -> dict:
    """Vertical metrics and proportions of the regular instance."""
    hhea = font["hhea"]
    shape = {
        "ascender": _em(hhea.ascent, upm),
        "descender": _em(hhea.descent, upm),
        "italic_angle": round(font["post"].italicAngle, 1),
    }

    def glyph(char):
        name = cmap.get(ord(char))
        return glyphs[name] if name in glyphs else None

    if (x := glyph("x")) and (bounds := _bounds(x, glyphs)):
        shape["x_height"] = _em(bounds[3], upm)
    if (h := glyph("H")) and (bounds := _bounds(h, glyphs)):
        shape["cap_height"] = _em(bounds[3], upm)
        if (stem := _h_stem(h, glyphs, bounds)) is not None:
            shape["stem"] = _em(stem, upm)

    lower = [glyph(chr(c)) for c in range(ord("a"), ord("z") + 1)]
    if all(lower):
        shape["avg_width"] = _em(sum(g.width for g in lower) / 26, upm)

    if (o := glyph("o")) and (ring := _o_ring(o, glyphs)):
        contrast, stress = ring
        shape["contrast"] = round(contrast, 2)
        if contrast <= STRESS_MAX_CONTRAST:
            shape["stress"] = stress

    advances = {glyph(chr(c)).width for c in range(0x21, 0x7F)
                if glyph(chr(c))}
    if len(advances) > 0:
        shape["monospaced"] = len(advances) == 1

    return shape


def _coverage(cmap: dict) -> dict:
    """Character count and characters per script (ISO 15924)."""
    scripts: dict[str, int] = {}
    for code in cmap:
        script = unicodedata.script(chr(code))
        if script not in _IGNORED_SCRIPTS:
            scripts[script] = scripts.get(script, 0) + 1

    return {
        "chars": len(cmap),
        "scripts": {
            s: n for s, n in sorted(scripts.items())
            if n >= SCRIPT_MIN_CHARS
        },
    }


def _features(font: TTFont) -> list[str]:
    """OpenType layout feature tags, GSUB and GPOS together."""
    tags = set()
    for table in ("GSUB", "GPOS"):
        if table in font and font[table].table.FeatureList:
            tags |= {r.FeatureTag
                     for r in font[table].table.FeatureList.FeatureRecord}

    return sorted(tags)


def _axes(font: TTFont) -> list[dict]:
    """Variation axes with their ranges, from `fvar`."""
    if "fvar" not in font:
        return []

    return [
        {"tag": a.axisTag, "min": a.minValue, "default": a.defaultValue,
         "max": a.maxValue}
        for a in font["fvar"].axes
    ]


# ----------------------------------------------------------------------
# Outline geometry
# ----------------------------------------------------------------------

class _FlattenPen(BasePen):
    """Records contours as polygons, curves cut into short lines."""

    STEPS = 16

    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.contours: list[list[tuple[float, float]]] = []

    def _moveTo(self, point):
        self.contours.append([point])

    def _lineTo(self, point):
        self.contours[-1].append(point)

    def _curveToOne(self, p1, p2, p3):
        p0 = self._getCurrentPoint()
        for i in range(1, self.STEPS + 1):
            t = i / self.STEPS
            u = 1 - t
            self.contours[-1].append((
                u**3 * p0[0] + 3 * u**2 * t * p1[0]
                + 3 * u * t**2 * p2[0] + t**3 * p3[0],
                u**3 * p0[1] + 3 * u**2 * t * p1[1]
                + 3 * u * t**2 * p2[1] + t**3 * p3[1],
            ))

    def _qCurveToOne(self, p1, p2):
        p0 = self._getCurrentPoint()
        for i in range(1, self.STEPS + 1):
            t = i / self.STEPS
            u = 1 - t
            self.contours[-1].append((
                u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1],
            ))

    def _closePath(self):
        pass


def _bounds(glyph, glyphs):
    pen = BoundsPen(glyphs)
    glyph.draw(pen)
    return pen.bounds


def _edges(glyph, glyphs):
    """The glyph's outline as a list of line segments."""
    pen = _FlattenPen(glyphs)
    glyph.draw(pen)
    edges = []
    for contour in pen.contours:
        for a, b in zip(contour, contour[1:] + contour[:1]):
            if a != b:
                edges.append((a, b))
    return edges


def _ray_hits(edges, origin, direction) -> list[float]:
    """Distances along a ray from `origin` where it crosses the outline."""
    ox, oy = origin
    dx, dy = direction
    hits = []
    for (ax, ay), (bx, by) in edges:
        ex, ey = bx - ax, by - ay
        denom = dx * ey - dy * ex
        if abs(denom) < 1e-12:
            continue

        t = ((ax - ox) * ey - (ay - oy) * ex) / denom
        s = ((ax - ox) * dy - (ay - oy) * dx) / denom
        if t > 1e-9 and 0 <= s < 1:
            hits.append(t)

    return sorted(hits)


def _h_stem(glyph, glyphs, bounds) -> float | None:
    """Width of the H's left stem, a quarter of the way up."""
    y = bounds[3] * 0.25
    hits = _ray_hits(_edges(glyph, glyphs), (bounds[0] - 1, y), (1, 0))
    return hits[1] - hits[0] if len(hits) >= 4 else None


def _o_ring(glyph, glyphs) -> tuple[float, int] | None:
    """Contrast and stress of the 'o', from its ring's radial thickness.

    Rays from the centre of the o's box cross the counter, then the
    outer contour; the distance between is the stroke there. Contrast
    is the thinnest over the thickest pair of opposite strokes. Stress
    is the angle of the thin axis from vertical, in degrees, positive
    when its top leans left (the broad-nib, old-style direction).
    """
    bounds = _bounds(glyph, glyphs)
    if not bounds:
        return None

    edges = _edges(glyph, glyphs)
    centre = ((bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2)
    thickness: list[float | None] = []
    for i in range(RAYS * 2):
        angle = math.pi * i / RAYS
        hits = _ray_hits(edges, centre, (math.cos(angle), math.sin(angle)))
        # Not a plain ring here: an overlap, a decoration or no counter
        thickness.append(hits[1] - hits[0] if len(hits) == 2 else None)

    pairs = [
        (a + b) if a is not None and b is not None else None
        for a, b in zip(thickness[:RAYS], thickness[RAYS:])
    ]
    valid = [p for p in pairs if p is not None]
    if len(valid) < RAYS_VALID * RAYS:
        return None

    thin, thick = min(valid), max(valid)
    if thick <= 0:
        return None

    thin_angle = 180 * pairs.index(thin) / RAYS
    stress = round(thin_angle - 90)
    return thin / thick, stress


def _em(value: float, upm: int) -> float:
    return round(value / upm, 3)
