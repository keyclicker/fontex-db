"""Where the repository's files and the download cache live."""

import os
from pathlib import Path


def _cache_dir() -> Path:
    """`$FONTEX_DB_CACHE`, else `$XDG_CACHE_HOME/fontex-db`."""
    if env := os.environ.get("FONTEX_DB_CACHE"):
        return Path(env).expanduser()

    xdg = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(xdg) / "fontex-db"


# `$FONTEX_DB_ROOT` points the tools at another copy of the data (tests)
ROOT = Path(os.environ.get("FONTEX_DB_ROOT")
            or Path(__file__).resolve().parents[2])
CACHE = _cache_dir()

# Data, committed
FAMILIES = ROOT / "families"
GROUPS = ROOT / "groups"
POPULARITY = ROOT / "popularity" / "google-views.csv"
SOURCES = ROOT / "sources.toml"
DIST = ROOT / "dist"
SCHEMA = ROOT / "schema"

# Hand-kept inputs, committed
OVERRIDES = ROOT / "overrides"

# Downloads and intermediate results, never committed
HTTP_CACHE = CACHE / "http"
GOOGLE_REPO = CACHE / "google-fonts"
MEASURES = CACHE / "measures"
