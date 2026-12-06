"""`fontex-db check` passes on the data and fails on a broken record."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ["families", "groups", "notes", "popularity", "dist", "schema",
        "overrides", "docs"]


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


def test_fails_on_a_broken_note(tmp_path):
    root = _copy(tmp_path)
    note = root / "notes" / "lora.toml"
    text = note.read_text()
    text = text.replace('by = "model"', 'by = "person"')
    text = text.replace('id = "merriweather"', 'id = "baskervville"')
    text = text.replace("Moderate thick-thin contrast",
                        "Contrast 0.37, stress tilted 5°")
    note.write_text(text)

    result = _check(root)

    assert result.returncode == 1
    assert "notes/lora.toml: written/by: 'model' was expected" \
        in result.stderr

    # The cross-checks run once the schema passes
    note.write_text(text.replace('by = "person"', 'by = "model"'))
    result = _check(root)

    assert "notes/lora.toml: similar: 'baskervville' is named " \
        "'Baskervville', not 'Merriweather'" in result.stderr
    assert "similar: baskervville was not rendered" in result.stderr
    assert "look: measurements in prose (0.37, °)" in result.stderr
    assert "look: 'stress' is a type designer's word" in result.stderr


def test_fails_on_a_note_without_a_record(tmp_path):
    root = _copy(tmp_path)
    text = (root / "notes" / "lora.toml").read_text()
    (root / "notes" / "lorax.toml").write_text(
        text.replace('id = "lora"', 'id = "lorax"'))

    result = _check(root)

    assert result.returncode == 1
    assert "notes/lorax.toml: id 'lorax' has no record" in result.stderr


def test_fails_on_stale_summaries(tmp_path):
    root = _copy(tmp_path)
    note = root / "notes" / "lora.toml"
    note.write_text(note.read_text().replace(
        "Cyreal's text serif", "Cyreal's reading serif"))

    result = _check(root)

    assert result.returncode == 1
    assert "dist/notes.json: stale" in result.stderr


def test_fails_on_a_model_review_passed_off_as_a_persons(tmp_path):
    root = _copy(tmp_path)
    record = root / "families" / "ubuntu.toml"
    record.write_text(record.read_text().replace(
        'confidence = "model-reviewed"', 'confidence = "reviewed"'))

    result = _check(root)

    assert result.returncode == 1
    assert "ubuntu.toml: confidence 'reviewed' does not match who " \
        "reviewed the class" in result.stderr
