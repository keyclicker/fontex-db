"""A reviewed class says who reviewed it."""

import pytest

from fontex_db import records

DERIVED = {
    "status": "derived", "primary": "neo-grotesque", "confidence": "medium",
    "scope": "latin-companion",
    "evidence": [{"source": "google-tag", "says": "neo-grotesque",
                  "detail": "/Sans/Neo Grotesque", "score": 100}],
}


def _review(**fields) -> dict:
    return {"primary": "humanist-sans", "date": "2026-12-06",
            "note": "Open\napertures."} | fields


def test_a_models_review_is_labelled_as_a_models():
    cls = records._reviewed_class(
        _review(by="model", model="Fable 5.2"), DERIVED)

    assert cls["confidence"] == "model-reviewed"
    assert cls["reviewed"]["by"] == "model"
    assert cls["reviewed"]["model"] == "Fable 5.2"
    assert cls["reviewed"]["note"] == "Open apertures."


def test_a_persons_review_is_reviewed():
    cls = records._reviewed_class(
        _review(by="person", person="a-handle"), DERIVED)

    assert cls["confidence"] == "reviewed"
    assert cls["reviewed"]["person"] == "a-handle"


def test_a_review_keeps_the_evidence_and_the_scope():
    cls = records._reviewed_class(
        _review(by="model", model="Fable 5.2"), DERIVED)

    assert cls["primary"] == "humanist-sans"
    assert cls["evidence"] == DERIVED["evidence"]
    assert cls["scope"] == "latin-companion"


def test_a_review_must_say_who_reviewed():
    with pytest.raises(SystemExit, match="by None"):
        records._reviewed_class(_review(), DERIVED)


def test_a_review_names_who_reviewed():
    with pytest.raises(SystemExit, match="needs `model`"):
        records._reviewed_class(_review(by="model"), DERIVED)
