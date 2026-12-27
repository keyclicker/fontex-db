# fontex-db

An open database of font families: facts with their sources, a formal
classification, identifiers to recognise a family wherever its files
come from, popularity a person can read, groups of look-alikes, and
short notes that tell a family from its neighbours.
It is the data behind [Fontex](https://github.com/keyclicker/fontex)
and is usable on its own.

Today it covers every family Google Fonts serves: 1,961 records.

## A record

`families/libre-baskerville.toml`, shortened:

```toml
id = "libre-baskerville"
name = "Libre Baskerville"

[class]                      # tier 1: Vox-ATypI, decided from sources
status = "derived"
primary = "transitional"
confidence = "high"
evidence = [
  { source = "google-tag", says = "transitional", detail = "/Serif/Transitional", score = 100 },
  { source = "measured", says = "transitional", detail = "contrast 0.44, stress 0°", verdict = "supports" },
]

[purpose]
intent = "text"
writing = "Latn"

[facts]
designers = ["Impallari Type"]
license = "OFL-1.1"
added = "2012-11-30"
weights = [400, 500, 600, 700]
italic = true
upstream = "https://github.com/impallari/Libre-Baskerville"

[measures]                   # from the font file, shares of the em
file = "LibreBaskerville[wght].ttf"
x_height = 0.53
cap_height = 0.77
avg_width = 0.587
contrast = 0.44
chars = 789

[ids]
google = "Libre Baskerville"
postscript = ["LibreBaskerville-Bold", "LibreBaskerville-Italic", …]

[[ids.source]]
from = "google"
vendor = "pyrs"
version = "2.005"

[mood]                       # tier 3: Google's opinion, subjective
source = "google-tags"
feeling = { competent = 84, vintage = 84, business = 75, … }

[google]                     # everything Google says, unedited
about = "https://fonts.google.com/specimen/Libre+Baskerville/about"
category = "Serif"
tags = { "/Serif/Transitional" = 100, … }
```

Every field, its source and the rules: [docs/schema.md](docs/schema.md).
How classes are decided, and how sure they are:
[docs/classification.md](docs/classification.md).

## A note

`notes/cormorant-garamond.toml`, shortened. Notes are written by a
model, labelled so, and exist for the 50 most viewed families so far.
They are plain words for someone choosing a font; the numbers stay in
the record:

```toml
summary = """
Christian Thalmann's display Garamond: tiny lowercase, hairline-thin
strokes, long tails"""

look = """
Tiny lowercase under tall capitals and long ascenders, drawn in
hairline-thin strokes: delicate at large sizes, fragile at small ones.
…"""

[[predecessors]]
name = "Garamond"
id = "garamond"
relation = "inspired-by"
source = "https://github.com/google/fonts/blob/…/DESCRIPTION.en_us.html"

[[similar]]
name = "EB Garamond"
id = "eb-garamond"
differs = "the text Garamond: larger lowercase, sturdier strokes"

[written]
by = "model"
model = "Fable 5.2"
```

How typefaces relate, in three types. No source, no link:

| | Means | Example |
| --- | --- | --- |
| `based-on` | the same design carried on: a fork, a companion cut, a later version | Roboto Mono ← Roboto |
| `inspired-by` | a new design that takes after another | Jost ← Futura |
| similar | a peer a reader could pick instead, never a parent: in `[[similar]]`, not in the tree | Montserrat ~ Gotham |

Fields: [docs/schema.md](docs/schema.md#note). How one is written:
[docs/notes.md](docs/notes.md).

## Layout

```text
families/<id>.toml          one record per family (generated)
notes/<id>.toml             a note on the family (written, labelled)
outside/<id>.toml           a typeface outside the catalogue that family
                            trees pass through (written, labelled)
groups/<id>.toml            look-alike groups (generated)
popularity/google-views.csv Google's 30-day views, one file to refresh
sources.toml                pins of every source: commit, dates
dist/index.json             every family, for lists, search and filters
dist/match.json             PostScript and family names → record ids
dist/notes.json             every note's summary, predecessors, similar;
                            every outside typeface
schema/                     JSON Schemas and the classification vocabulary
overrides/                  hand-kept groups and reviewed classes
docs/                       the schema, the classification method, the
                            note writer's guide
tools/fontex_db/            the tools (Python)
```

## Using it from an app

Read the files from jsDelivr, pinned to a release tag. It answers with
`access-control-allow-origin: *` and caches a tag for a year; a branch
is cached for 12 hours, `raw.githubusercontent.com` for 5 minutes
(fine while developing, not for an app).

```js
const BASE = "https://cdn.jsdelivr.net/gh/keyclicker/fontex-db@<tag>";

const index = await (await fetch(`${BASE}/dist/index.json`)).json();
// index.facets: the filter vocabulary in display order: class and
//   sub-style, traits, intent, writing system, uses, then mood
//   (subjective: show it last, collapsed). Each term has its count.
// index.groups: group id → { name, kind, leader }
// index.families: [{ id, name, designers, class, traits, intent,
//   writing, mood, group, views_30d, … }]

const record = await (await fetch(`${BASE}/families/${id}.toml`)).text();

// Notes: list rows from notes.json, the full note when a family opens
const { notes, outside } =
  await (await fetch(`${BASE}/dist/notes.json`)).json();
// notes[id]: { summary, written, revisions?, predecessors: [{ name,
//   id, relation }], similar: [{ name, id? }] }: chips to show and,
//   with an id, link. written and each revision are labels:
//   { by: "model", model, date } or { by: "person", person, date }:
//   "written by <model>, <date>".
// outside[id]: { name, designers, foundry?, year?, circa?, licence,
//   predecessors, written }: typefaces outside the catalogue
// A tree: follow predecessor ids through notes[id] and outside[id]:
//   Inter ← San Francisco ← Helvetica ← Akzidenz-Grotesk. relation is
//   "based-on" (the same design carried on) or "inspired-by" (a new
//   design that takes after it). similar is never part of the tree.
if (id in notes)
  note = await (await fetch(`${BASE}/notes/${id}.toml`)).text();
// note.summary, .origin, .look, .use, .avoid: plain text, a line
//   break is a space (HTML folds it). note.predecessors adds `source`.
//   note.similar adds `differs`, or `source` for an outside typeface
//   nobody could render. note.sources: [{ url, backs }].
//   note.written: the label, "written by <model>, <date>", and its
//   revisions.
```

Records and notes are TOML; any TOML parser reads them. `dist/` is
small: `index.json` 88 KB and `match.json` 74 KB gzipped. Notes are
kept out of the index so it stays that size: `notes.json` is 6 KB
gzipped for 50 notes and 33 outside typefaces, and would be near
160 KB for every family.

**Recognising an installed font** with `dist/match.json` (load it only
when local fonts are listed):

1. Look up the face's PostScript name in `postscript`.
2. Else look up its family name (name ID 16, else 1), normalised: case
   folded, only letters and digits (`Noto Sans Symbols2` →
   `notosanssymbols2`), in `family`; then again with style words
   removed.
3. Several candidates: compare the file's vendor and manufacturer with
   `sources[id]`. Still several: show them all, never pick one.
4. No match: show what the file says, labelled as such.

## Refreshing

The tools need [uv](https://docs.astral.sh/uv/).

```sh
uv run fontex-db all      # every step, then check
uv run fontex-db --help   # the steps: fetch, measure, records,
                          # popularity, groups, dist, check
                          # for note writers: brief, render
```

Downloads go to `$FONTEX_DB_CACHE`, else `~/.cache/fontex-db`, never to
the repository. A rerun asks a source again only when its cached copy
is old (a day for Google's catalogue and repository, six days for view
counts); `fontex-db fetch --force` asks anyway. Google's repository is a
shallow clone without file contents: only the blobs a step reads are
downloaded, in batches, and a font is measured once per version. A
first run downloads about 700 MB and takes about a minute; a warm rerun
makes no requests.

## Sources

- [`google/fonts`](https://github.com/google/fonts): `METADATA.pb`,
  `tags/all/*.csv`, the font files (measured, never stored).
- `fonts.google.com/metadata/fonts` and `/metadata/stats`: Google's
  catalogue and view counts (undocumented endpoints: at most daily and
  weekly).
- `api.fontsource.org/v1/fonts`: Fontsource ids.

Descriptions and articles are linked, never copied.

## Licence

| What | Licence | File |
| --- | --- | --- |
| Data: records, groups, popularity, `dist/`, docs, notes | CC0-1.0 | [`LICENSE`](LICENSE) |
| Tools: `tools/`, `tests/` | MIT | [`LICENSE-tools`](LICENSE-tools) |

CC0 waives this project's rights and no one else's. Google's own data
(the `[google]` and `[mood]` tables of a record, the view counts) is
reproduced from the sources above as it was published; Google states
no licence for it.

No font files and no third-party prose are stored here.
