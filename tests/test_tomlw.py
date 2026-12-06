"""The TOML writer: what it writes must read back the same."""

import tomllib

from fontex_db import tomlw

DATA = {
    "id": "x",
    "class": {
        "status": "derived",
        "evidence": [{"source": "google-tag", "score": 100}],
    },
    "measures": {
        "location": {"wght": 400.0},
        "features": [f"f{i:03d}" for i in range(40)],
        "contrast": 0.44,
    },
    "ids": {"source": [{"from": "google", "copyright": "c" * 200}]},
    "google": {"tags_at": {"wght@400": {"/Expressive/Calm": 60.0}}},
    "empty": [],
    "none": None,
}


def test_round_trip():
    text = tomlw.dumps(DATA, "header")
    back = tomllib.loads(text)

    expected = {k: v for k, v in DATA.items() if k not in ("empty", "none")}
    assert back == expected


def test_long_arrays_wrap_and_wide_tables_get_their_own_header():
    text = tomlw.dumps(DATA)

    assert all(len(line) <= tomlw.WIDTH for line in text.splitlines()
               if line.startswith("  \"f"))
    assert "[[ids.source]]" in text
