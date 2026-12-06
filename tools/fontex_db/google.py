"""Google Fonts as a source: download it (`fetch`) and read it (`load`).

Sources, all cached outside the repository:

- `google/fonts` (git): every family's `METADATA.pb` and the tag files
  under `tags/all/`, at one commit.
- `fonts.google.com/metadata/fonts`: the catalogue the site serves.
  It decides which families exist.
- `fonts.google.com/metadata/stats`: view counts.
- `api.fontsource.org/v1/fonts`: Fontsource's ids, for `ids.fontsource`.
"""

import csv
import io
import json
import sys
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

from . import gfrepo, net, textproto

API_URL = "https://fonts.google.com/metadata/fonts"
STATS_URL = "https://fonts.google.com/metadata/stats"
FONTSOURCE_URL = "https://api.fontsource.org/v1/fonts"

DAY = 24 * 3600

# How long a download is trusted before it is asked for again
MAX_AGE = {
    "repo": DAY,
    "google-fonts.json": DAY,
    "google-stats.json": 6 * DAY,  # the endpoint is undocumented: weekly
    "fontsource-fonts.json": 6 * DAY,
}

# Tag locations that stand for the regular style, weakest first
REGULAR_LOCATIONS = ["wdth,wght@100,400", "wght@400"]

TAG_FILES = ["tags/all/families.csv", "tags/all/families-scripts.csv",
             "tags/all/quant.csv"]


@dataclass
class Family:
    """One family Google serves, with everything known about it."""

    name: str
    api: dict
    metadata: textproto.Message | None = None
    dir: str | None = None
    files: dict[str, str] = field(default_factory=dict)  # name → blob id
    # Google's tag files, each as key ('' = the whole family) → name → score
    tags: dict[str, dict[str, float]] = field(default_factory=dict)
    tags_by_script: dict[str, dict[str, float]] = field(default_factory=dict)
    quant: dict[str, dict[str, float]] = field(default_factory=dict)
    stats: dict | None = None
    fontsource: str | None = None

    def regular_tags(self) -> dict[str, float]:
        """Tags for the family as a whole, else for its regular style.

        Google scores some tags per axis location only; the regular
        (`wght` 400) location fills in what the whole-family list lacks.
        """
        tags = {}
        for location in REGULAR_LOCATIONS:
            tags |= self.tags.get(location, {})

        return tags | self.tags.get("", {})


@dataclass
class Catalog:
    """Google's catalogue at one moment."""

    commit: str
    families: dict[str, Family]
    fetched: dict[str, str]  # source → UTC date of its download


# ----------------------------------------------------------------------
# Fetch
# ----------------------------------------------------------------------

def fetch(force: bool = False) -> None:
    """Bring every Google source in the cache up to date."""
    gfrepo.sync(MAX_AGE["repo"], force)

    tree = gfrepo.tree()
    wanted = [oid for path, oid in tree.items()
              if path.endswith("/METADATA.pb") and path.count("/") == 2
              or path in TAG_FILES]
    gfrepo.ensure(wanted)

    net.fetch(API_URL, "google-fonts.json",
              MAX_AGE["google-fonts.json"], force)
    net.fetch(STATS_URL, "google-stats.json",
              MAX_AGE["google-stats.json"], force)
    net.fetch(FONTSOURCE_URL, "fontsource-fonts.json",
              MAX_AGE["fontsource-fonts.json"], force)


# ----------------------------------------------------------------------
# Load
# ----------------------------------------------------------------------

def load() -> Catalog:
    """Read the cached sources into one catalogue. No network."""
    api = _json_body(_cached("google-fonts.json"))["familyMetadataList"]
    stats = {s["family"]: s for s in _json_body(_cached("google-stats.json"))}
    fontsource = {
        f["family"]: f["id"]
        for f in json.loads(_cached("fontsource-fonts.json"))
        if f.get("type") == "google"
    }

    families = {
        f["family"]: Family(
            name=f["family"], api=f, stats=stats.get(f["family"]),
            fontsource=fontsource.get(f["family"]),
        )
        for f in api
    }

    tree = gfrepo.tree()
    _attach_metadata(families, tree)
    _attach_tags(families, tree)

    fetched = {
        name: _date(net.fetched_at(name))
        for name in ("google-fonts.json", "google-stats.json",
                     "fontsource-fonts.json")
    }
    return Catalog(gfrepo.commit(), families, fetched)


def _attach_metadata(families: dict[str, Family], tree: dict) -> None:
    """Join each family to its `METADATA.pb` and its directory's files."""
    paths = [p for p in tree
             if p.endswith("/METADATA.pb") and p.count("/") == 2]
    blobs = gfrepo.read_many([tree[p] for p in paths])

    by_dir: dict[str, dict[str, str]] = {}
    for path, oid in tree.items():
        parts = path.split("/", 2)  # licence / family / file
        if len(parts) == 3:
            by_dir.setdefault(f"{parts[0]}/{parts[1]}", {})[parts[2]] = oid

    for path in sorted(paths):
        message = textproto.parse(blobs[tree[path]].decode("utf-8"))
        name = textproto.first(message, "name")
        family = families.get(name)
        if family is None:
            continue
        if family.metadata is not None:
            print(f"warning: {name} has two METADATA.pb, kept "
                  f"{family.dir}", file=sys.stderr)
            continue

        family.metadata = message
        family.dir = path.rsplit("/", 1)[0]
        family.files = by_dir[family.dir]


def _attach_tags(families: dict[str, Family], tree: dict) -> None:
    """Google's tag files, each row as family → key → tag → score.

    `families.csv` and `quant.csv` are keyed by axis location,
    `families-scripts.csv` by writing system (its rows without one
    repeat `families.csv` and are skipped).
    """
    for path, attribute, key_column in (
        ("tags/all/families.csv", "tags", 1),
        ("tags/all/families-scripts.csv", "tags_by_script", 4),
        ("tags/all/quant.csv", "quant", 1),
    ):
        text = gfrepo.read(tree[path]).decode("utf-8")
        for row in csv.reader(io.StringIO(text)):
            if len(row) <= key_column or row[0] not in families:
                continue
            if attribute == "tags_by_script" and not row[key_column]:
                continue

            table = getattr(families[row[0]], attribute)
            table.setdefault(row[key_column], {})[row[2]] = float(row[3])


def _cached(name: str) -> bytes:
    """A cached download; stop with a hint when `fetch` has not run."""
    from .paths import HTTP_CACHE

    path = HTTP_CACHE / name
    if not path.exists():
        sys.exit(f"{path} is missing: run `fontex-db fetch` first")

    return path.read_bytes()


def _json_body(data: bytes):
    """Google's JSON, after its `)]}'` guard line."""
    text = data.decode("utf-8")
    return json.loads(text[text.index("\n"):] if text.startswith(")]}'")
                      else text)


def _date(timestamp: float | None) -> str:
    """A UTC date, `YYYY-MM-DD`."""
    moment = timestamp or time.time()
    return datetime.fromtimestamp(moment, UTC).date().isoformat()
