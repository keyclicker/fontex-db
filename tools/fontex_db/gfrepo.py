"""The `google/fonts` repository, as a shallow blobless clone.

The clone holds the trees of one commit and no file contents. Blobs are
fetched by object id, in batches, only when a step reads them, and
stay in the clone afterwards: a rerun reads them from disk.
"""

import os
import subprocess
import sys
import time

from . import net
from .paths import GOOGLE_REPO

URL = "https://github.com/google/fonts.git"
BRANCH = "main"
BATCH = 400

_STAMP = GOOGLE_REPO / ".git" / "fontex-db-synced"


def git(*args: str, input: bytes | None = None, lazy: bool = False) -> bytes:
    """Run git in the clone. `lazy` lets git fetch missing objects."""
    env = None if lazy else os.environ | {"GIT_NO_LAZY_FETCH": "1"}
    result = subprocess.run(
        ["git", "-C", str(GOOGLE_REPO), *args],
        input=input, capture_output=True, env=env,
    )
    if result.returncode:
        sys.exit(f"git {' '.join(args)}: {result.stderr.decode().strip()}")

    return result.stdout


def sync(max_age: float, force: bool = False) -> str:
    """Clone or update to the branch's tip. Returns the commit id.

    An update is one `git fetch` of the tip's trees, made only when the
    last one is older than `max_age` seconds (or `force`).
    """
    if not (GOOGLE_REPO / ".git").exists():
        GOOGLE_REPO.parent.mkdir(parents=True, exist_ok=True)
        print(f"  git clone {URL}", file=sys.stderr)
        net.requests_made += 1
        subprocess.run(
            ["git", "clone", "-q", "--filter=blob:none", "--depth=1",
             "--no-checkout", "--branch", BRANCH, URL, str(GOOGLE_REPO)],
            check=True,
        )
        _STAMP.touch()

    elif force or _age() > max_age:
        print(f"  git fetch {URL}", file=sys.stderr)
        net.requests_made += 1
        git("fetch", "-q", "--depth=1", "--filter=blob:none", "origin",
            f"+{BRANCH}:refs/remotes/origin/{BRANCH}", lazy=True)
        git("update-ref", "HEAD", f"refs/remotes/origin/{BRANCH}")
        _STAMP.touch()

    return commit()


def _age() -> float:
    """Seconds since the last clone or fetch; infinite when unknown."""
    if not _STAMP.exists():
        return float("inf")

    return time.time() - _STAMP.stat().st_mtime


def commit() -> str:
    """The commit the clone is at."""
    return git("rev-parse", "HEAD").decode().strip()


def tree() -> dict[str, str]:
    """Every file path at the commit, with its blob id."""
    out = {}
    for line in git("ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if not line:
            continue

        info, path = line.decode().split("\t", 1)
        _mode, kind, oid = info.split()
        if kind == "blob":
            out[path] = oid

    return out


def ensure(oids: list[str]) -> None:
    """Download the blobs among `oids` that are not in the clone yet."""
    missing = _missing(list(dict.fromkeys(oids)))
    for start in range(0, len(missing), BATCH):
        batch = missing[start:start + BATCH]
        print(f"  git fetch {len(batch)} blobs", file=sys.stderr)
        net.requests_made += 1
        git("-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q",
            "--no-tags", "--no-write-fetch-head", "--filter=blob:none",
            "origin", *batch, lazy=True)


def read(oid: str) -> bytes:
    """A blob's bytes. It must be in the clone already (`ensure`)."""
    return git("cat-file", "blob", oid)


def read_many(oids: list[str]) -> dict[str, bytes]:
    """Several blobs' bytes through one `git cat-file --batch`."""
    unique = list(dict.fromkeys(oids))
    out = git("cat-file", "--batch", input="\n".join(unique).encode() + b"\n")

    blobs, at = {}, 0
    for oid in unique:
        header_end = out.index(b"\n", at)
        _oid, _kind, size = out[at:header_end].decode().split()
        start = header_end + 1
        blobs[oid] = out[start:start + int(size)]
        at = start + int(size) + 1

    return blobs


def _missing(oids: list[str]) -> list[str]:
    """The ids among `oids` whose blobs are not in the clone."""
    if not oids:
        return []

    out = git("cat-file", "--batch-check", input="\n".join(oids).encode())
    return [
        line.split()[0] for line in out.decode().splitlines()
        if line.endswith(" missing")
    ]
