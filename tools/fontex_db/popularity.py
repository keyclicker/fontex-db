"""`popularity/google-views.csv`: Google's 30-day view counts.

Kept apart from the records, so a refresh changes one file.
"""

import csv
import io

from . import records
from .google import Catalog
from .paths import POPULARITY

COLUMNS = ["id", "views_30d", "as_of"]


def run(catalog: Catalog) -> bool:
    """Write the file from the cached stats. Returns whether it changed."""
    ids = records.existing_ids()
    as_of = catalog.fetched["google-stats.json"]

    rows = sorted(
        (ids[name], family.stats["viewsByDateRange"]["30day"]["views"])
        for name, family in catalog.families.items()
        if family.stats and name in ids
    )

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows((record_id, views, as_of) for record_id, views in rows)

    POPULARITY.parent.mkdir(exist_ok=True)
    if POPULARITY.exists() and POPULARITY.read_text() == out.getvalue():
        return False

    POPULARITY.write_text(out.getvalue())
    return True


def load() -> dict[str, tuple[int, str]]:
    """Record id → (30-day views, date measured)."""
    if not POPULARITY.exists():
        return {}

    with POPULARITY.open() as file:
        return {
            row["id"]: (int(row["views_30d"]), row["as_of"])
            for row in csv.DictReader(file)
        }
