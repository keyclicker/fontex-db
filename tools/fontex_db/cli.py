"""The `fontex-db` command: one sub-command per step, `all` for every one.

Steps, in order, and what each reads:

    fetch       network → cache      Google's repo, catalogue, stats
    measure     cache → cache        the regular font file of each family
    records     cache → families/    one TOML record per family
    popularity  cache → popularity/  Google's 30-day views
    groups      families/ → groups/
    dist        repository → dist/   index.json, match.json, and the
                                     vocabulary tables of docs/schema.md
    check       repository           validates everything; exit 1 on error
"""

import argparse
import sys
import time

from . import (check, dist, docs, google, groups, measure, net, popularity,
               records)
from .paths import CACHE


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="fontex-db", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    steps = parser.add_subparsers(dest="step", required=True)

    fetch = steps.add_parser("fetch", help="update the download cache")
    fetch.add_argument("--force", action="store_true",
                       help="ask every source again, however fresh")
    for name in ("measure", "records", "popularity", "groups", "dist",
                 "check"):
        steps.add_parser(name, help=f"run the {name} step")
    run_all = steps.add_parser("all", help="every step, then check")
    run_all.add_argument("--force", action="store_true",
                         help="ask every source again, however fresh")

    args = parser.parse_args(argv)
    print(f"cache: {CACHE}", file=sys.stderr)
    started = time.time()

    if args.step == "all":
        for step in ("fetch", "measure", "records", "popularity", "groups",
                     "dist", "check"):
            _run(step, args)
    else:
        _run(args.step, args)

    print(f"done in {time.time() - started:.0f} s, "
          f"{net.requests_made} network requests", file=sys.stderr)


def _run(step: str, args) -> None:
    """One step, with a line saying what it did."""
    print(f"{step}:", file=sys.stderr)

    if step == "fetch":
        google.fetch(force=getattr(args, "force", False))
    elif step == "measure":
        done = measure.run(google.load())
        print(f"  {len(done)} families measured", file=sys.stderr)
    elif step == "records":
        print(f"  {records.run(google.load())} records changed",
              file=sys.stderr)
    elif step == "popularity":
        changed = popularity.run(google.load())
        print(f"  {'changed' if changed else 'unchanged'}", file=sys.stderr)
    elif step == "groups":
        print(f"  {groups.run()} group files changed", file=sys.stderr)
    elif step == "dist":
        changed = dist.run() + docs.run()
        print(f"  {changed} files changed", file=sys.stderr)
    elif step == "check":
        problems = check.run()
        for problem in problems:
            print(problem, file=sys.stderr)
        if problems:
            sys.exit(f"check failed: {len(problems)} problem(s)")
        print("  all files valid", file=sys.stderr)
