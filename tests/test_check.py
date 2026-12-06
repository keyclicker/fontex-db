"""`fontex-db check` passes on the data and fails on a broken record."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ["families", "groups", "popularity", "dist", "schema", "overrides",
        "docs"]


def _copy(tmp_path: Path) -> Path:
    for name in DATA:
        if (ROOT / name).exists():
            shutil.copytree(ROOT / name, tmp_path / name)
    return tmp_path


def _check(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "fontex_db", "check"],
        env=os.environ | {"FONTEX_DB_ROOT": str(root)},
        capture_output=True, text=True,
    )


def test_passes_on_the_data(tmp_path):
    result = _check(_copy(tmp_path))

    assert result.returncode == 0, result.stderr


def test_fails_on_a_broken_record(tmp_path):
    root = _copy(tmp_path)
    record = root / "families" / "libre-baskerville.toml"
    text = record.read_text()
    text = text.replace('primary = "transitional"', 'primary = "baroque"')
    text = text.replace('license = "OFL-1.1"', 'license = "GPL"')
    record.write_text(text)

    result = _check(root)

    assert result.returncode == 1
    assert "libre-baskerville.toml: class 'baroque' is not in" \
        in result.stderr
    assert "facts/license" in result.stderr


def test_fails_on_a_stale_index(tmp_path):
    root = _copy(tmp_path)
    (root / "dist" / "index.json").write_text("{}\n")

    result = _check(root)

    assert result.returncode == 1
    assert "dist/index.json: stale" in result.stderr
