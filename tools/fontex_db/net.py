"""Polite, cached HTTP downloads.

Every response is kept in the cache with its validators. A cached copy
younger than `max_age` is used without a request; an older one is
revalidated with `If-None-Match` / `If-Modified-Since` where the server
sent validators. Requests to one host are spaced by `MIN_INTERVAL`, and
`429` / `5xx` answers are retried after `Retry-After` or a backoff.
"""

import json
import sys
import time
import urllib.error
import urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

from .paths import HTTP_CACHE

USER_AGENT = "fontex-db-tools/0.1"
MIN_INTERVAL = 1.0
RETRIES = 4

_last_request: dict[str, float] = {}

# Requests made by this process, for the summary line of each step
requests_made = 0


def fetch(url: str, name: str, max_age: float, force: bool = False) -> bytes:
    """Return the body of `url`, from the cache when it is fresh enough.

    Args:
        url: What to download.
        name: The cache file's name under `HTTP_CACHE`.
        max_age: Seconds a cached copy is used without asking the server.
        force: Revalidate even a fresh copy.

    Returns:
        The response body.

    Raises:
        urllib.error.HTTPError: The server kept refusing after retries.
    """
    path = HTTP_CACHE / name
    meta_path = path.with_name(path.name + ".meta.json")
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}

    if path.exists() and not force:
        if time.time() - meta.get("fetched", 0) < max_age:
            return path.read_bytes()

    headers = {"User-Agent": USER_AGENT}
    if path.exists() and meta.get("etag"):
        headers["If-None-Match"] = meta["etag"]
    if path.exists() and meta.get("last_modified"):
        headers["If-Modified-Since"] = meta["last_modified"]

    status, body, response_headers = _request(url, headers)
    if status == 304:
        body = path.read_bytes()
    else:
        _write(path, body)

    meta = {
        "url": url,
        "fetched": time.time(),
        "etag": response_headers.get("ETag"),
        "last_modified": response_headers.get("Last-Modified"),
    }
    _write(meta_path, json.dumps(meta, indent=1).encode())
    return body


def fetched_at(name: str) -> float | None:
    """When the cached copy `name` was last fetched or revalidated."""
    meta_path = HTTP_CACHE / (name + ".meta.json")
    if not meta_path.exists():
        return None

    return json.loads(meta_path.read_text())["fetched"]


def _request(url: str, headers: dict) -> tuple[int, bytes, dict]:
    """One GET with spacing and retries. Returns status, body, headers."""
    global requests_made
    host = urlsplit(url).netloc

    for attempt in range(RETRIES + 1):
        wait = _last_request.get(host, 0) + MIN_INTERVAL - time.time()
        if wait > 0:
            time.sleep(wait)

        _last_request[host] = time.time()
        requests_made += 1
        print(f"  GET {url}", file=sys.stderr)

        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.status, response.read(), dict(response.headers)

        except urllib.error.HTTPError as error:
            if error.code == 304:
                return 304, b"", dict(error.headers)
            if error.code != 429 and error.code < 500 or attempt == RETRIES:
                raise

            time.sleep(_retry_after(error.headers) or 2 ** (attempt + 1))

    raise AssertionError("unreachable")


def _retry_after(headers) -> float | None:
    """Seconds asked for by a `Retry-After` header, if any."""
    value = headers.get("Retry-After")
    if not value:
        return None
    if value.isdigit():
        return float(value)

    return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())


def _write(path: Path, data: bytes) -> None:
    """Write a file atomically, so a broken run leaves no half file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".part")
    temp.write_bytes(data)
    temp.replace(path)
