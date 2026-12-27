# Classification

fontex-db classifies every family in three tiers, each its own part of
the record, in order of importance:

1. **`class`**: the formal classification, on Vox-ATypI.
2. **`traits`**: how the face is built or drawn: objective, checkable
   by eye.
3. **`mood`**: Google's feelings and seasons: subjective, shown last.

Properties that are not classes (intent, writing system, uses) live in
`purpose`. Google's own tags stay untouched in `[google]`; the tiers are
fontex-db's reading of them. Terms and mappings:
`schema/vocabulary.toml`, tabled in [schema.md](schema.md#vocabulary).

## Why Vox-ATypI, and what it means that it was withdrawn

Vox-ATypI (Maximilien Vox, 1954, adopted by ATypI in 1962) is the
system type people still use: humanist, garalde, transitional, didone,
slab, the four lineals, glyphic, script, graphic, blackletter. ATypI
itself withdrew it in 2021. For fontex-db that means: no body maintains
the terms, so
`schema/vocabulary.toml` is the authority, with its own definitions,
and the extensions below are fontex-db's, not ATypI's.

Extensions for an open, modern catalogue:

- **Sub-styles** keep Google's finer terms under their class: `scotch`
  (under transitional, see below), `fat-face` (didone), `clarendon`,
  `geometric-slab`, `humanist-slab`, `typewriter` (slab), and `formal`,
  `informal`, `handwritten`, `upright` (script).
- **Properties are not classes**: monospacing and rounded terminals are
  traits; display or text is `purpose.intent`; icon and symbol fonts are
  `intent = "symbols"` and get no class.
- **Writing systems.** Vox-ATypI classifies Latin letters. A family
  without Latin (fewer than 52 Latin characters) is `not-applicable`. A
  family made for another writing system but with Latin letters is
  classed by those, marked `scope = "latin-companion"`, and never above
  `medium` confidence: Google's whole-family tags may describe either
  script. Classes for Arabic (naskh, kufi…), Devanagari or CJK (mincho,
  gothic) are future work; Google's per-script tags are kept in
  `google.tags_by_script` for it.

## How a class is decided

Sources, each recorded in `class.evidence`:

| Source | What it says | Weight |
| --- | --- | --- |
| **Google's scored tags** (`/Serif/…`, `/Sans/…`, `/Slab/…`, `/Script/…`, `/Theme/Blackletter`) | A class, 0–100 | The main source. A claim from 50 |
| **`OS/2` `sFamilyClass`** | A class or a branch | Agrees or disagrees |
| **PANOSE** (family kind and serif style) | A branch (serif, lineal) or script | Agrees or disagrees |
| **Measured** contrast and stress of the `o` | Inside a class's signature (supports), outside it (contradicts), or neither | Backs or rules out |

Rules, in order:

1. Symbols (Google's Symbols tag or classification, embedded symbol
   class, or no letters measured): `not-applicable`. No Latin:
   `not-applicable`.
2. No Google class tag from 50: `open`, `no-evidence`, or
   `weak-evidence` when weaker tags or the file name candidates.
3. Two classes tie for Google's top score: `open`, `google-tie`. Three
   or more from 50: `open`, `google-spread`.
4. The measurement contradicts Google's class: `open`,
   `measurement-disagrees`.
5. The file's own classification says another class or branch: `open`,
   `embedded-disagrees`.
6. Otherwise `derived`: the class Google scores highest. A second class
   from half its score, not contradicted, becomes `secondary`. The
   strongest sub-style tag (unique) becomes `sub`; a monospaced slab is
   `typewriter` whatever Google says.
7. Confidence `high` when a second source backs the class itself (a
   class-level measured signature or the embedded class), `medium` when
   nothing contradicts Google but nothing else tells the class from its
   siblings. Measurements tell serif classes apart, but only the branch
   of a lineal: a low contrast fits every sans.

An open family keeps its `candidates` for a reviewing pass, which
settles it in `overrides/classes.toml`.

### Reviews

A review replaces the derived class and keeps the sources' evidence in
the record. It states who looked:

| `by` | `confidence` | Named by |
| --- | --- | --- |
| `person` | `reviewed` | `person`: a GitHub handle |
| `model` | `model-reviewed` | `model`: the model's name |

A model's review is a second look, not a person's verdict: it rendered
the family beside its neighbours, read the shape hints of
`fontex-db brief` (aperture of the `c`, roundness of the `o`, cap
widths, storeys of `a` and `g`) and the sources its `note` and
`sources` name. Its `note` gives the features and numbers, so a person
can check it; a person who does changes `by` and the name. A model
settles a class only where the letters or a sourced fact decide it, and
otherwise leaves the record as it is.

### Measured signatures

From the regular face's `o`: `contrast` (thin over thick) and `stress`
(thin axis from vertical, positive leaning left). Ranges were set from
the Google families Google itself tags with each class (10th, 50th and
90th percentiles, 2026-12-06):

| Google tag | Contrast | Stress (°) |
| --- | --- | --- |
| Humanist Venetian (n 32) | 0.32 / 0.44 / 0.56 | 1 / 15 / 27 |
| Old Style Garalde (n 54) | 0.21 / 0.40 / 0.55 | -1 / 7 / 19 |
| Transitional (n 138) | 0.31 / 0.44 / 0.53 | 0 / 1 / 10 |
| Didone (n 18) | 0.12 / 0.19 / 0.37 | 0 / 0 / 1 |
| Scotch (n 12) | 0.26 / 0.53 / 0.60 | -5 / 1 / 9 |
| Clarendon slab (n 16) | 0.42 / 0.65 / 0.79 | |
| Lineals (n 85–387) | 0.54–0.68 / 0.80–0.85 / 0.90–0.93 | |

The diagonal stress of the old styles and the vertical stress and high
contrast of the didones show clearly; that is what lets measurements
confirm the serif classes. Scotch sits inside the transitional range,
not the didone one, so `scotch` is a sub-style of transitional.

### How far the file's own classification can be trusted

Measured on the 1,955 Google families with files:

| Field | Filled (of 1,955) | Against Google's class |
| --- | --- | --- |
| `OS/2` `sFamilyClass` | 57 (3%) | names a class in 34: the same 18, a sibling 9, another branch 7. Names a branch in 10: agrees 9 |
| PANOSE kind and serif style | 370 (19%), 120 of them one template value | branch agrees 261 of 284 (92%); script 18 of 21 |

The disagreements checked by hand are mostly the file's error:
UnifrakturMaguntia and Germania One, blackletters, declare a plain
sans; Cousine and Spline Sans Mono, sans, declare a serif. Following the
rule, they stay open for review rather than being overruled.

## Results (2026-12-06, 1,961 families)

| Status | Families |
| --- | --- |
| derived, high | 151 |
| derived, medium | 1,150 |
| derived, model-reviewed | 33 |
| open | 592 |
| not applicable | 35 |

Open: 360 no Google class tag, 143 weak tags only, 39 the file
disagrees, 27 Google tie, 23 the measurement disagrees. Not applicable:
26 symbols, 9 without Latin. 589 families are classed (or left open)
as Latin companions.

Derived classes: script 372, humanist-sans 362, transitional 122,
geometric 106, neo-grotesque 84, grotesque 80, slab 54, didone 48,
garalde 46, humanist 30, glyphic 17, blackletter 13. No family is
derived `graphic`: no source names it.

The model review of the 50 most viewed families (2026-12-06) settled
33: it confirmed Google's tag for 25 and changed or settled 8 (Arimo
and Prompt from open; Ubuntu, Nunito and Nunito Sans to humanist-sans;
JetBrains Mono to neo-grotesque; Work Sans to grotesque; a second class
for Mulish). It left 11 as they were: Merriweather, Saira, Smooch Sans
and Black Ops One open, and Google's tag unconfirmed for Raleway,
Manrope, Bebas Neue, Barlow, Space Grotesk, Bricolage Grotesque and
Share Tech. The six already `high` were not touched.

## Known weak spots

- **Google's tags are sometimes wrong, and a lone tag is derived.**
  Seen by eye: Cinzel is tagged old-style garalde, but it is inscribed
  Roman capitals (glyphic). Dancing Script is tagged formal, but it is
  an informal script. Fruktur is tagged an upright script, but it is a
  blackletter-like display face. These are `medium` confidence: the
  reviewing pass should start there.
- **`clarendon` in Google's data covers typewriter faces.** The
  measured `typewriter` sub-style catches the monospaced ones (Courier
  Prime, Cutive Mono); Special Elite is not monospaced and stays
  `clarendon`.
- **`graphic` has no source.** Vox's graphic (drawn display lettering)
  is where many display families belong, but nothing in the data names
  it, so they stay open.
- **Lineals cannot reach `high`** without an embedded class: nothing
  measured yet tells a geometric from a neo-grotesque. Candidates: the
  roundness of the `o`, single- or double-storey `a` and `g`, aperture.
  `fontex-db brief` already reads these off the letters as hints
  (`look.py`); the model review leaned on them, and of the 38 lineals
  it found at `medium` it changed the class of 6. They are not record
  fields yet.
- **Squared and capitals-only sans have no clear class.** Saira and
  Smooch Sans (rounded-rectangle bowls) sit between the lineal classes;
  Bebas Neue has no lowercase to decide grotesque from neo-grotesque.
  A review can settle a class but cannot yet record "looked, still
  unclear".
