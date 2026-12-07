# Writing a note

A note tells a designer or developer, in a side panel, what a family
is, where it comes from, what it looks like and when to pick it. One
note per family, `notes/<id>.toml`. The test of a note: no sentence of
it would survive being moved to another family.

Fields and their limits: [schema.md](schema.md#note). This page is how
to fill them. You write one family at a time; everything you need
comes from the commands below and a few web pages.

## The rule: plain words, no numbers

Write what a reader will see, not what you measured. The numbers are
in the record's `[measures]`, where an app can show them; in prose
they are noise. Use them, and the rendered sheet, to decide what is
true, then write the conclusion:

| Not this | This |
| --- | --- |
| x-height 0.39 under caps of 0.63 | tiny lowercase under tall capitals |
| contrast 0.20, stem 0.065 | hairline-thin strokes |
| contrast 0.37 with the stress tilted 5° | moderate contrast; the o leans a little, as from a pen |
| c aperture 0.25 | a c that nearly closes |
| E/O 0.70 | capitals of varied widths, a narrow E beside a round O |
| average width 0.57, about 15% wider than Roboto | noticeably wider than Roboto |
| o 0.88 wide per high | a straight-sided o |
| Contrast 0.69 against 0.82 | its strokes thin more where curves meet |

- **No measurements in prose.** No decimals, ratios, degrees,
  percentages or em fractions. `check` refuses them. Whole numbers a
  reader uses are fine: years, weights (`300 to 700`), the number of
  weights, axis ranges, character counts.
- **Plain words over specialist terms.** Serif, sans, italic, bold,
  monospace, x-height now and then: every reader knows them. Stem,
  stress, aperture, counter, terminal, monoline: say what they look
  like instead. `check` refuses the commonest.
- **Concrete and comparative.** Name letters (a single-storey a, the
  Q's tail) and compare with families the reader knows: "larger
  lowercase than EB Garamond, sturdier strokes". Relative, not numeric.
- **Still true.** A plain word must be as true as the number was. If
  the brief says two families measure the same, do not call one wider.
  Vaguer is not safer: "a slightly different look" is useless.
- **Short.** A sentence does not grow when it loses its number. No
  marketing voice, no padding.

## Steps

1. **Read the brief.**

   ```sh
   uv run fontex-db brief <id>
   ```

   It prints the record's facts, the families to compare with (group
   members, measured look-alikes, the most viewed of its class), how
   each differs from this family in words, shape hints for each, what
   other notes already say of this family, and Google's description
   with its URL. The numbers in it are evidence: weigh them, never
   copy them.

2. **Look at the letters.** Render the family with the neighbours the
   brief lists, and with the families you think a reader would
   confuse it with, then open the images and look.

   ```sh
   uv run fontex-db render <id> <neighbour>… --out ~/tmp/notes/<id>.png
   uv run fontex-db render <id> <neighbour>… --out ~/tmp/notes/<id>-zoom.png \
     --text "RQGMagetyfl 17&?" --size 100
   ```

   Six or seven families fit on a sheet. Write down what differs. The
   brief's look-alikes are found by numbers and can be absurd (a
   stencil next to a fat-face serif): keep only those that look alike.
   A shape hint is a hint: state it only after you saw it on the
   sheet. If the two disagree, zoom in on that letter (`--text "g"
   --size 300`) before you believe either.

3. **Find the origin facts and the predecessors.** Read Google's
   description (in the brief), then the upstream README, the
   designer's or foundry's own page, and an encyclopedia article if
   there is one. Fetch each page once, at a human pace, and send
   nothing about this project with the request.

4. **Write** `notes/<id>.toml`. Copy the layout of an existing note.

5. **Check.**

   ```sh
   uv run fontex-db dist && uv run fontex-db check
   ```

## The fields

Plain text, no markup. Letters are named bare: a single-storey a, the
capital I.

- **`summary`**: what it is and the one or two things that set it
  apart. A phrase for a list row, no full stop.
- **`origin`**: who, when, for what, after what. Only facts a source in
  `[[sources]]` states, or the record itself (designers, the date
  Google added it, weights, axes, character counts). Thin sources make
  a short origin: two honest sentences beat four padded ones.
- **`look`**: what the eye sees: proportions in words, then the
  letters that tell it apart, then what is in the font (figures, small
  caps, axes).
- **`use`**: the jobs it suits, then what it offers for them: weights,
  italics, scripts.
- **`avoid`**: where it is weak, with the reason: a missing script, no
  italics, a thin regular, a wide set.
- **`predecessors`**: its family tree. See below.
- **`similar`**: the families a reader could pick instead. See below.
  The only place a note compares: `look` describes this family alone.

`[written]` is the label. `record` is the pin the brief prints;
`rendered` lists every family on the sheets you looked at, and you may
list as similar only those. `checked` is `unchecked` unless you opened
every source again after writing and each still backs its facts: then
`sources-checked`. When you revise someone else's note, leave their
label and add yourself under `[[written.revisions]]`, with what you
`changed` and the families you `rendered`.

Wrap lines at 72 characters. A line break inside a field is a space, so
never break a line at a hyphen.

## Predecessors

The family tree: the typefaces this family comes from, and the ones a
source calls it close to, most direct first. A reader wants to know
"this is the free Futura" or "this started on Roboto". An empty list,
`predecessors = []`, is a valid answer. Never pad it.

Each entry has a `name`, the `id` of its record, a `kind` (what is
known) and a `relation` (the link, in that kind's words). Three kinds,
never blurred:

| `kind` | When | `relation` |
| --- | --- | --- |
| `documented` | The maker or a reliable source says it comes from that face | `revival-of`, `successor-of`, `derived-from`, `started-from`, `substitute-for`, `replaces`, `modelled-on`, `influenced-by` |
| `stated` | The designer or a reliable source says it is similar to it, or made or taken as a stand-in for it; nothing about descent | `similar-to`, `alternative-to` |
| `resemblance` | Nobody says so; the letters plainly follow a widely known model. Your judgement, used sparingly | `resembles` |

Pick the relation that says what the link is:

| `relation` | Means | Example |
| --- | --- | --- |
| `revival-of` | redraws that historical face | FF DIN ← DIN 1451 |
| `successor-of` | a later version by the same makers | Bebas Neue ← Bebas |
| `derived-from` | built from its outlines: a fork, a companion cut | Noto Sans ← Open Sans |
| `started-from` | began on its metrics or glyphs, then was redrawn its own way | Inter ← Roboto |
| `substitute-for` | drawn to its widths to stand in for it | Arimo ← Arial |
| `replaces` | took over its job as a brand or system face | Roboto ← Droid Sans |
| `modelled-on` | openly drawn after it | Helvetica ← Akzidenz-Grotesk |
| `influenced-by` | takes cues from it | San Francisco ← Helvetica |
| `similar-to` | a source calls the two similar | Inter ~ San Francisco |
| `alternative-to` | made or taken as a stand-in, without its widths | Montserrat ~ Gotham |
| `resembles` | the letters follow it, by your reading alone | Saira ~ Eurostile |

- **`documented` and `stated` cite their page**: `source` is its URL,
  listed in `[[sources]]` too. When a source names many faces in
  passing ("similar to Roboto, San Francisco, Akkurat, Asap…"), keep
  those a second source confirms: San Francisco, not Akkurat.
- **A resemblance has no source** and says so: it carries your label
  instead (`by = "model"`, `model`, `date`). Being in the same genre
  is not enough: Inter is a neo-grotesque like Helvetica, but it does
  not follow Helvetica's R, G, a or t. When unsure, leave it out.
- **Every entry has a record.** A family in the catalogue has one; any
  other typeface gets an outside record first (below).
- A designer's comparison of purpose ("as Helvetica was for print") is
  not a link; a genre ("1920s German sans-serifs") or a source of
  lettering (road signs, a wordmark) is not a typeface. Put those in
  `origin`, which may tell the lineage in a sentence but never against
  the list.

### Outside typefaces

Most famous models are not in the catalogue: Helvetica, Futura, San
Francisco. Each gets `outside/<id>.toml`, a reference point a tree
passes through: who made it, when, its licence and its own
predecessors, by the same rules. No prose, no measurements. Fields:
[schema.md](schema.md#outside-typeface).

Follow a tree up as far as the sources go, and stop where they stop.
Inter's, three records deep:

```toml
# notes/inter.toml
[[predecessors]]
name = "San Francisco"
id = "san-francisco"
relation = "similar-to"
kind = "stated"
source = "https://github.com/rsms/inter/blob/v1.0/README.md"

# outside/san-francisco.toml: Apple, 2014, proprietary
[[predecessors]]
name = "Helvetica"
id = "helvetica"
relation = "influenced-by"
kind = "documented"
source = "https://en.wikipedia.org/wiki/San_Francisco_(sans-serif_typeface)"

# outside/helvetica.toml: Miedinger and Hoffmann, Haas, 1957
[[predecessors]]
name = "Akzidenz-Grotesk"
id = "akzidenz-grotesk"
relation = "modelled-on"
kind = "documented"
source = "https://en.wikipedia.org/wiki/Helvetica"

# outside/akzidenz-grotesk.toml: Berthold, 1898. Sources hedge on
# what came before: predecessors = []
```

An app reads it as Inter ~ San Francisco ← Helvetica ←
Akzidenz-Grotesk: a stated link, then two documented ones.

## Similar

The three to five families a reader could pick instead, closest first.
Fewer only when nothing else in the catalogue is close: two is honest,
four padded is not.

```toml
[[similar]]
name = "Roboto"
id = "roboto"
differs = "smaller lowercase, narrower, a more closed c"
```

- **Choose by eye** on the sheet and by what people confuse or swap,
  not by the brief's look-alike list. Prefer families in this database
  (an app links them); a famous commercial look-alike goes by its
  outside record's `id`, and only if you could compare it.
- **`differs` describes the listed family as seen from this one**:
  what changes when a reader switches to it. Plain words, no numbers,
  no full stop, one short phrase.
- **Both directions agree.** When the other family has a note, list
  this one there too if it is among that note's closest, and make the
  two phrases mirror each other ("wider" here, "narrower" there). The
  brief shows what other notes already say.
- **A predecessor is not repeated** as similar, unless a reader could
  pick it today instead (Roboto for Roboto Condensed: yes; Roboto for
  Roboto Mono: no).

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

- **Quote a measurement.** Say what it means.
- **Copy or paraphrase** Google's description, Wikipedia, a foundry
  page or the font's `name` table.
- **Guess**: a date, a designer, a predecessor, an influence or a
  letter shape you did not source or see.
- **Praise**: elegant, versatile, timeless, beautiful, perfect. `check`
  rejects the common ones; the rest are no better. Name the feature.
- **Write from memory.** What you remember of a famous face is often
  an older version of it.
- **Contradict another note.** Agree, or correct both notes in the
  same change.
- **Touch a record.** If the class looks wrong, say so in the pull
  request; a class review is a separate entry in
  `overrides/classes.toml`.

## Three notes that work

Read them in full in `notes/`; the parts quoted here carry the lesson.

**`cormorant-garamond`, `look`: proportions in words.**

> Tiny lowercase under tall capitals and long ascenders, drawn in
> hairline-thin strokes: delicate at large sizes, fragile at small
> ones. The letters are narrow. The Q's tail sweeps under the next
> letter, the R has a long leg and the 1 is drawn like a small capital
> I.

Why it works: the reader sees the face before opening it, and every
claim was checked against the measures and the sheet. Its `similar`
then says what EB Garamond changes: "larger lowercase, sturdier
strokes".

**`noto-sans`, `similar`: a near-twin, said plainly.**

> Open Sans: near-identical; a double-storey g, a plain I, fewer
> characters

Why it works: it admits the two are almost the same and names the two
glyphs that tell them apart. `notes/open-sans.toml` says the same from
the other side, and its predecessors list Open Sans and Droid Sans,
from the page that documents it.

**`share-tech`, `origin`: little to go on.** One source, one sentence
of it.

> Drawn by Ralph Oliver du Carrois of Carrois Apostrophe as a variant
> of his Share family; a monospaced Share Tech Mono goes with it.

Why it works: the origin stops where the source stops, and Share is
both its predecessor (`derived-from`) and a family a reader could pick
instead. The note earns its place in `look` (rounded-rectangle bowls
on narrow letters) and in `avoid` (one style, basic Latin only).

## Before you open the pull request

- `uv run fontex-db check` passes.
- Read the note once more next to the sheet: every shape claim shows,
  and no claim is vaguer than the truth.
- Open each source once more: every fact in `origin` and every
  documented or stated link is on its page.
- Move each sentence, in your head, to the family's nearest neighbour.
  If it still holds there, it says too little: sharpen it or cut it.
