# fontex-db

Open database of font families, the data behind Fontex. Overview:
`README.md`. Fields and rules: `docs/schema.md`. Classification:
`docs/classification.md`. Writing a note and its family tree:
`docs/notes.md`.

## Rules

- Facts and original writing only. Never copy third-party prose
  (Google's descriptions, Wikipedia, font `name` table descriptions,
  licence texts): link it.
- Every fact carries its source: per field in `docs/schema.md`, pinned
  in `sources.toml`; in a note, a URL in its `[[sources]]`.
- No font files in the repository, ever. Caches and downloads live
  outside it (`$FONTEX_DB_CACHE`).
- Record ids are stable: never rename or reuse one.
- An ambiguous match or classification stays open with its candidates:
  never guess to fill a field.
- Whatever a model wrote or decided names the model and the date; a
  person's contribution names the person. One label everywhere (a
  note's `[written]` and `[[written.revisions]]`, a class review, an
  outside record's `[written]`, a `resemblance` predecessor):
  `by = "model"` with `model = "<name>"`, or `by = "person"` with
  `person = "<GitHub handle>"`, then `date`. Never enter a model's
  work as a person's.
- Data is CC0-1.0 (`LICENSE`), tools are MIT (`LICENSE-tools`).

## Workflow

- `master` takes reviewed pull requests only. Conventional Commits,
  imperative titles, 72 characters per line.
- Records, groups, popularity, `sources.toml` and `dist/` are
  generated: change the tools or `overrides/`, then rebuild. Never edit
  them by hand. `notes/` and `outside/` are hand-kept.
- Rebuild: `uv run fontex-db all` (or one step: `fetch`, `measure`,
  `records`, `popularity`, `groups`, `dist`). Be polite to sources:
  keep the cache warm, never loop `fetch --force`.
- A class settled by a review goes in `overrides/classes.toml`, with
  its label (`by`, `model` or `person`, `date`); a group the rules
  miss goes in `overrides/groups.toml`.
- A new classification term goes in `schema/vocabulary.toml` with a
  definition and examples the data backs; then `fontex-db dist`
  rewrites the tables in `docs/schema.md`.
- A change to how a font is measured bumps `measure.VERSION`.
- Before a PR: `uv run fontex-db check` and `uv run pytest` pass.

## Notes

`notes/<id>.toml` is prose, hand-kept: no tool rewrites it. Follow
`docs/notes.md`; in short:

- Plain words for a designer choosing a font: what the eye sees, no
  measurements (they are in `[measures]`), no type-design jargon.
  `check` refuses decimals, degrees, percentages and the common jargon.
- Start from `uv run fontex-db brief <id>`, then render the family
  beside the neighbours it lists and the ones a reader would confuse
  it with (`fontex-db render`), and look.
- Shape claims come from the sheet and the measures, never from memory.
  List as `similar` only families you rendered, closest first.
- Origin facts come from pages you read, each listed in
  `[[sources]]`. A fact without a source is left out.
- Predecessors are the family tree, in three kinds never blurred:
  `documented` (a source says it comes from that face), `stated` (a
  source calls it similar or a stand-in: `similar-to`,
  `alternative-to`) and `resemblance` (your reading of the letters,
  `resembles`, sparingly, no source). The first two cite their page.
  No predecessor known: `predecessors = []`.
- Every predecessor has a record: a family, or an outside typeface in
  `outside/<id>.toml` (who made it, when, licence, its own
  predecessors, all sourced). Write that first, and follow the tree up
  as far as the sources go.
- Where two notes compare the same pair, they agree: the brief shows
  what is already said.
- One family, one note, one writer's label; a later pass adds a
  `[[written.revisions]]` entry. After writing: `uv run fontex-db
  dist`, then `check`.
