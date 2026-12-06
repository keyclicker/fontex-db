"""fontex-db's own classification, read from Google, the file and measures.

Three tiers, each its own part of a record:

- `class`: the formal Vox-ATypI class. Derived only where the sources
  agree; otherwise left open with the candidates.
- `traits`: how the face is built or drawn.
- `mood`: Google's feelings and seasons, kept as Google's opinion.

And `purpose`: intent (text, display, symbols), writing system, uses.
The vocabulary and every source mapping live in
`schema/vocabulary.toml`; the rules are explained in
docs/classification.md.
"""

import re
import tomllib
from dataclasses import dataclass
from functools import cache

from .paths import SCHEMA

# A Google tag counts as a claim from this score (0-100)
GOOGLE_MIN_SCORE = 50

# A second class is kept when its score reaches this share of the first
SECONDARY_SHARE = 0.5

# Latin letters a family needs before a Latin class applies to it
LATIN_MIN_CHARS = 52

_DISPLAY_WORDS = {"Display", "Poster", "Headline", "Titling"}
_TEXT_WORDS = {"Text", "Book", "Caption", "Micro"}


@dataclass(frozen=True)
class Vocabulary:
    """The vocabulary file, indexed."""

    classes: dict[str, dict]
    subs: dict[str, dict]
    traits: dict[str, dict]
    moods: dict[str, str]  # id → kind (feeling, season)
    google: dict[str, dict]
    family_class: dict[str, dict]
    panose: dict[str, dict]
    raw: dict


@cache
def vocabulary() -> Vocabulary:
    """Read `schema/vocabulary.toml` once."""
    raw = tomllib.loads((SCHEMA / "vocabulary.toml").read_text())
    return Vocabulary(
        classes={c["id"]: c for c in raw["class"]},
        subs={s["id"]: s for s in raw["sub"]},
        traits={t["id"]: t for t in raw["trait"]},
        moods={i: m["kind"] for m in raw["mood"] for i in m["ids"]},
        google=raw["google"],
        family_class=raw["embedded"]["family_class"],
        panose=raw["embedded"]["panose"],
        raw=raw,
    )


# ----------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------

def classify(name: str, google: dict, tags: dict, measures: dict | None,
             ) -> dict:
    """All of fontex-db's classification parts for one family.

    Args:
        name: The family name.
        google: Google's catalogue entry (`fonts.google.com` metadata).
        tags: Google's tag scores for the family, tag → score
            (`Family.regular_tags`).
        measures: The measuring step's result, or None without a file.

    Returns:
        `{"class": …, "traits": …, "mood": …, "purpose": …}`.
    """
    claims = _google_claims(tags)
    purpose = _purpose(name, google, claims, measures)

    return {
        "class": _class(claims, purpose, measures),
        "traits": _traits(claims, measures),
        "purpose": purpose,
        "mood": _mood(claims),
    }


def _google_claims(tags: dict) -> list[dict]:
    """Google's tags that map onto the vocabulary, strongest first."""
    claims = []
    for tag, score in tags.items():
        if (target := vocabulary().google.get(tag)) is not None:
            claims.append({"tag": tag, "score": score} | target)

    return sorted(claims, key=lambda c: (-c["score"], c["tag"]))


# ----------------------------------------------------------------------
# Tier 1: class
# ----------------------------------------------------------------------

def _class(claims: list[dict], purpose: dict, measures: dict | None,
           ) -> dict:
    """The class part: derived, open, or not applicable."""
    if purpose["intent"] == "symbols":
        return {"status": "not-applicable", "reason": "symbols"}

    latin = (measures or {}).get("coverage", {}).get("scripts", {})
    if measures and latin.get("Latn", 0) < LATIN_MIN_CHARS:
        return {"status": "not-applicable", "reason": "no-latin"}

    evidence = []
    shape = (measures or {}).get("shape", {})

    # Google: one score per class, the best of the tags mapped to it
    google: dict[str, dict] = {}
    for claim in claims:
        if "class" in claim and claim["class"] not in google:
            google[claim["class"]] = claim
    for cls, claim in google.items():
        evidence.append({
            "source": "google-tag", "says": cls,
            "detail": claim["tag"], "score": claim["score"],
        })

    strong = [c for c, claim in google.items()
              if claim["score"] >= GOOGLE_MIN_SCORE]

    # The file's own classification
    embedded = _embedded_claims(measures)
    evidence += embedded

    # Measurements: each candidate's signature, checked
    candidates = list(dict.fromkeys(
        strong + list(google) + [e["says"] for e in embedded
                                 if e["says"] in vocabulary().classes]
    ))
    verdicts = {c: _measured_verdict(c, shape) for c in candidates}
    if shape.get("contrast") is not None:
        for cls, verdict in verdicts.items():
            if verdict != "neutral":
                evidence.append({
                    "source": "measured", "says": cls,
                    "detail": _shape_detail(shape), "verdict": verdict,
                })

    # Vox-ATypI classifies Latin letters. A family made for another
    # writing system is classed by its Latin companion, and says so
    companion = purpose.get("writing", "Latn") != "Latn"
    scope = {"scope": "latin-companion"} if companion else {}

    def result(status: str, **fields) -> dict:
        return {"status": status} | fields | scope | {"evidence": evidence}

    # Decide
    if not strong:
        reason = "weak-evidence" if candidates else "no-evidence"
        return result("open", reason=reason, candidates=candidates)

    distinct_top = [c for c in strong
                    if google[c]["score"] == google[strong[0]]["score"]]
    if len(distinct_top) > 1:
        return result("open", reason="google-tie", candidates=strong)
    if len(strong) > 2:
        return result("open", reason="google-spread", candidates=strong)

    primary = strong[0]
    if verdicts[primary] == "contradicts":
        return result("open", reason="measurement-disagrees",
                      candidates=strong)

    disagreeing = [e for e in embedded if not _agrees(e, primary)]
    if disagreeing:
        said = [e["says"] for e in disagreeing
                if e["says"] in vocabulary().classes]
        return result("open", reason="embedded-disagrees",
                      candidates=list(dict.fromkeys(strong + said)))

    out = {"primary": primary}
    if len(strong) == 2:
        second = strong[1]
        share = google[second]["score"] / google[primary]["score"]
        if share >= SECONDARY_SHARE and verdicts[second] != "contradicts":
            out["secondary"] = second

    if primary == "slab" and shape.get("monospaced"):
        out["sub"] = "typewriter"  # measured, finer than Google's tags
    elif sub := _sub(claims, primary):
        out["sub"] = sub

    # High needs a second source that tells this class from its
    # siblings: a class-level measured signature or embedded class
    signature = vocabulary().classes[primary].get("measured", {})
    supported = (
        verdicts[primary] == "supports"
        and signature.get("level") != "branch"
        or any(e["says"] == primary for e in embedded)
    )
    out["confidence"] = "high" if supported and not companion else "medium"
    return result("derived", **out)


def _sub(claims: list[dict], cls: str) -> str | None:
    """The sub-style Google names most strongly for `cls`, if unique."""
    subs = [c for c in claims
            if c.get("class") == cls and "sub" in c
            and c["score"] >= GOOGLE_MIN_SCORE]
    if not subs:
        return None
    if len(subs) > 1 and subs[0]["score"] == subs[1]["score"]:
        return None  # a tie: no guessing

    return subs[0]["sub"]


def _embedded_claims(measures: dict | None) -> list[dict]:
    """What the file's `OS/2` family class and PANOSE say of its class."""
    return [
        {"source": t["source"], "says": t.get("class") or t["branch"],
         "detail": t["detail"]}
        for t in _embedded_targets(measures)
        if "class" in t or "branch" in t
    ]


def _embedded_targets(measures: dict | None) -> list[dict]:
    """The vocabulary entries the file's `OS/2` and PANOSE map onto."""
    if not measures:
        return []

    embedded = measures.get("embedded", {})
    out = []

    cls, sub = embedded.get("family_class", [0, 0])
    mapping = vocabulary().family_class
    if target := mapping.get(f"{cls}.{sub}") or mapping.get(f"{cls}"):
        out.append(target | {"source": "os2-family-class",
                             "detail": f"{cls}.{sub}"})

    panose = embedded.get("panose", [0] * 10)
    mapping = vocabulary().panose
    if target := mapping.get(f"{panose[0]}.{panose[1]}") \
            or mapping.get(f"{panose[0]}"):
        out.append(target | {"source": "panose",
                             "detail": "-".join(map(str, panose))})

    return out


def _agrees(claim: dict, cls: str) -> bool:
    """Whether an embedded claim (a class or a branch) fits `cls`."""
    said = claim["says"]
    if said in vocabulary().classes:
        return said == cls

    return vocabulary().classes[cls]["branch"] == said


def _measured_verdict(cls: str, shape: dict) -> str:
    """'supports', 'contradicts' or 'neutral' for a class's signature."""
    signature = vocabulary().classes[cls].get("measured")
    if not signature or shape.get("contrast") is None:
        return "neutral"

    def inside(ranges: dict) -> bool:
        return all(
            shape.get(key) is not None and low <= shape[key] <= high
            for key, (low, high) in ranges.items()
        )

    if any(inside(r) for r in signature.get("contradicts", [])):
        return "contradicts"
    if inside(signature.get("supports", {"never": [1, 0]})):
        return "supports"

    return "neutral"


def _shape_detail(shape: dict) -> str:
    """Measurements behind a verdict, for a reader."""
    detail = f"contrast {shape['contrast']}"
    if "stress" in shape:
        detail += f", stress {shape['stress']}°"
    return detail


# ----------------------------------------------------------------------
# Tier 2: traits
# ----------------------------------------------------------------------

def _traits(claims: list[dict], measures: dict | None) -> dict:
    """Traits: Google's tags from the minimum score, and measurements.

    Monospacing is measured whenever the file is there, and the
    measurement wins over Google's tag.
    """
    traits = {}
    for claim in claims:
        if "trait" in claim and claim["score"] >= GOOGLE_MIN_SCORE:
            traits.setdefault(claim["trait"], {
                "source": "google-tag", "score": claim["score"],
            })

    monospaced = (measures or {}).get("shape", {}).get("monospaced")
    if monospaced is True:
        traits["monospaced"] = {"source": "measured"}
    elif monospaced is False:
        traits.pop("monospaced", None)

    return dict(sorted(traits.items()))


# ----------------------------------------------------------------------
# Tier 3: mood
# ----------------------------------------------------------------------

def _mood(claims: list[dict]) -> dict:
    """Google's feelings and seasons from the minimum score."""
    mood: dict[str, dict] = {}
    for claim in claims:
        if "mood" in claim and claim["score"] >= GOOGLE_MIN_SCORE:
            kind = vocabulary().moods[claim["mood"]]
            mood.setdefault(kind, {})[claim["mood"]] = claim["score"]

    return mood


# ----------------------------------------------------------------------
# Purpose
# ----------------------------------------------------------------------

def _purpose(name: str, google: dict, claims: list[dict],
             measures: dict | None) -> dict:
    """Intent, primary writing system and uses."""
    purpose = _intent(name, google, claims, measures)

    if script := google.get("primaryScript"):
        purpose |= {"writing": script, "writing_source": "google"}
    elif measures:
        scripts = measures["coverage"]["scripts"]
        if scripts:
            top = max(sorted(scripts), key=scripts.get)
            purpose |= {"writing": top, "writing_source": "measured"}

    uses = sorted({c["use"] for c in claims
                   if "use" in c and c["score"] >= GOOGLE_MIN_SCORE})
    if uses:
        purpose["uses"] = uses

    return purpose


def _intent(name: str, google: dict, claims: list[dict],
            measures: dict | None) -> dict:
    """Text, display or symbols, with the rule that decided it."""
    words = set(re.split(r"\s+", name))
    kinds = {c.lower() for c in google.get("classifications") or []}

    symbol_tag = any(c.get("intent") == "symbols"
                     and c["score"] >= GOOGLE_MIN_SCORE for c in claims)
    if symbol_tag or "symbols" in kinds:
        return {"intent": "symbols", "intent_source": "google"}

    if any(c.get("intent") == "symbols" for c in _embedded_targets(measures)):
        return {"intent": "symbols", "intent_source": "embedded"}

    letters = (measures or {}).get("coverage", {}).get("scripts")
    if measures and not letters:
        return {"intent": "symbols", "intent_source": "measured"}

    if words & _DISPLAY_WORDS:
        return {"intent": "display", "intent_source": "name"}
    if words & _TEXT_WORDS:
        return {"intent": "text", "intent_source": "name"}
    if google["category"] in ("Display", "Handwriting") \
            or kinds & {"display", "handwriting"}:
        return {"intent": "display", "intent_source": "google"}

    return {"intent": "text", "intent_source": "google"}
