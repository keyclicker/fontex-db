# Writing a note

A note tells a designer or developer, in a side panel, what a family
is, where it comes from, how it differs from its neighbours and when to
pick it. One note per family, `notes/<id>.toml`. The test of a note: no
sentence of it would survive being moved to another family.

Fields and their limits: [schema.md](schema.md#note). This page is how
to fill them. You write one family at a time; everything you need
comes from the three commands below and a few web pages.

## Steps

1. **Read the brief.**

   ```sh
   uv run fontex-db brief <id>
   ```

   It prints the record's facts, the families to compare with (group
   members, measured look-alikes, the most viewed of its class), shape
   hints for each, what other notes already say of this family, and
   Google's description with its URL.

2. **Look at the letters.** Render the family with the neighbours the
   brief lists, then open the two images and look.

   ```sh
   uv run fontex-db render <id> <neighbour>… --out ~/tmp/notes/<id>.png
   uv run fontex-db render <id> <neighbour>… --out ~/tmp/notes/<id>-zoom.png \
     --text "RQGMagetyfl 17&?" --size 100
   ```

   Six or seven families fit on a sheet. Write down what differs:
   which letters, which numbers. A shape hint is a hint: state it only
   after you saw it on the sheet. If the two disagree, zoom in on that
   letter (`--text "g" --size 300`) before you believe either.

3. **Find the origin facts.** Read Google's description (in the brief),
   then the upstream README, the designer's or foundry's own page, and
   an encyclopedia article if there is one. Fetch each page once, at a
   human pace, and send nothing about this project with the request.

4. **Write** `notes/<id>.toml`. Copy the layout of an existing note.

5. **Check.**

   ```sh
   uv run fontex-db dist && uv run fontex-db check
   ```

## Reading the numbers

Lengths are shares of the em, from the regular face.

| In the brief | Means | Say it as |
| --- | --- | --- |
| `x_height`, `cap_height` | height of `x` and `H` | "x-height 0.53" |
| `avg_width` | mean advance of a–z | "average width 0.50" |
| `stem` | thickness of the `H` stem | "stem 0.094" |
| `contrast` | thinnest over thickest stroke of the `o`: 1 is monoline, 0.2 is hairlines | "contrast 0.37" |
| `stress` | tilt of the `o`'s thin axis, degrees | "stress tilted 5°" |
| `c aperture` | opening of the `c` over its height: 0.3 closed, 0.6 open | "c aperture 0.58" |
| `o … wide per high` | width of the `o` over its height: 1 is a circle's | "o 0.92 wide per high" |
| `o fills …` | how much of its box the `o` covers: 0.79 an ellipse, 0.9 and up a rounded rectangle | "the o fills 0.91 of its box" |
| `E/O width` | cap widths: 0.7 roman or geometric, 0.9 evened out | "E/O 0.83" |
| `ascender/cap` | height of `l` over `H` | "ascenders above the caps (1.11)" |

Two decimals in prose; three when the third matters (0.745).

## The fields

Plain text, no markup. Letters are named bare: a single-storey a, the
capital I.

- **`summary`**: what it is and the one or two things that set it
  apart. A phrase for a list row, no full stop.
- **`origin`**: who, when, for what, after what. Only facts a source in
  `[[sources]]` states, or the record itself (designers, the date
  Google added it, weights, axes, character counts). Thin sources make
  a short origin: two honest sentences beat four padded ones.
- **`look`**: shapes and proportions, with the letters and numbers
  named. Then what is in the font: figures, small caps, axes.
- **`versus`**: one sentence per neighbour, each saying what differs
  and by how much. Cover the group's members first (when the group is
  huge, the ones a reader would confuse), then the rivals. List every
  family you name in `compares`.
- **`use`**: the jobs it suits, then what it offers for them: weights,
  italics, scripts.
- **`avoid`**: where it is weak, with the reason and the number: a
  missing script, no italics, a thin regular, a wide set.

`[written]` is the label. `record` is the pin the brief prints;
`rendered` lists every family on the sheets you looked at, and you may
compare only with those. `checked` is `unchecked` unless you opened
every source again after writing and each still backs its facts: then
`sources-checked`.

Wrap lines at 72 characters. A line break inside a field is a space, so
never break a line at a hyphen.

## Sources

- Every `[[sources]]` entry is a page you read, with `backs`: the facts
  it supports. No source, no fact: leave it out.
- Cite Google's description by the URL the brief prints (a permalink
  into `google/fonts`), an upstream README by its repository page.
- Facts go in; sentences stay out. Do not copy or rework a source's
  prose, its order of points or its adjectives. Close the page, then
  write from your notes.
- A maker's claim is theirs: "its designer calls it transitional".

## Never

- **Copy or paraphrase** Google's description, Wikipedia, a foundry
  page or the font's `name` table.
- **Guess**: a date, a designer, an influence or a letter shape you did
  not source or see.
- **Praise**: elegant, versatile, timeless, beautiful, perfect. `check`
  rejects the common ones; the rest are no better. Name the feature.
- **Write from memory.** What you remember of a famous face is often
  an older version of it.
- **Contradict another note.** The brief shows what notes say of this
  family. Agree, or correct both notes in the same change.
- **Touch a record.** If the class looks wrong, say so in the pull
  request; a class review is a separate entry in
  `overrides/classes.toml`.

## Three notes that work

Read them in full in `notes/`; the parts quoted here carry the lesson.

**`cormorant-garamond`: a family beside its siblings.** The two
families measure the same, so the note goes down to glyphs.

> Cormorant has the same measurements and differs in ten basic glyphs
> (a, e, g, A, B, C, G, K, R, 1), most plainly the 1, drawn here like a
> small capital I. Cormorant Infant has single-storey a and g. EB
> Garamond is the text Garamond: larger x-height (0.41), heavier (stem
> 0.080), less contrast (0.33).

Why it works: a reader choosing between the Garamonds learns which one
to take, and each claim can be checked on a sheet.

**`noto-sans`: a near-twin of a famous face.**

> Open Sans's heights exactly (x-height 0.54, caps 0.71) and nearly its
> width (0.53). […] Its own details: a single-storey g and serifs on
> the capital I.

Why it works: it says plainly that the family is almost another one,
names the two glyphs that tell them apart, and its `avoid` draws the
consequence. `notes/open-sans.toml` says the same from the other side.

**`share-tech`: little to go on.** One source, one sentence of it.

> Drawn by Ralph Oliver du Carrois of Carrois Apostrophe as a variant
> of his Share family; a monospaced Share Tech Mono goes with it.

Why it works: the origin stops where the source stops. The note earns
its place in `look` (rounded-rectangle bowls, the o fills 0.90 of its
box) and in `avoid` (one style, 255 characters, no Latin Extended).

## Before you open the pull request

- `uv run fontex-db check` passes.
- Read the note once more next to the sheet: every shape claim shows.
- Open each source once more: every fact in `origin` is on its page.
- Move each sentence, in your head, to the family's nearest neighbour.
  If it still holds there, it says too little: sharpen it or cut it.
