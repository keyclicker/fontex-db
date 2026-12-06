# fontlore

Open database of font metadata. Overview: `README.md`.

## Rules

- Facts and original writing only. Never copy third-party prose
  (Google's descriptions, Wikipedia, font `name` table descriptions,
  licence texts): link it.
- Every fact carries its source. A model-written note says so, with
  its model, date and inputs.
- No font files in the repository, ever. Caches and downloads live
  outside it.
- Record ids are stable: never rename or reuse one.
- An ambiguous match or classification stays ambiguous: record the
  candidates, never guess.
- Data is CC0-1.0 (`LICENSE`), tools are MIT (`LICENSE-tools`).

## Workflow

- `master` takes reviewed pull requests only.
- Conventional Commits, imperative titles, 72 characters per line.
