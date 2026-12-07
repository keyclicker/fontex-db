# Schema

What a record holds, where each fact comes from, and the rules.
Machine-readable forms: `schema/family.schema.json`,
`schema/group.schema.json`, `schema/note.schema.json` and
`schema/outside.schema.json` (JSON Schema 2020-12, also understood by
TOML editors through the `#:schema` line),
and `schema/vocabulary.toml` for every classification term.
`fontex-db check` enforces all of them.

## Rules

- **One record per family**, `families/<id>.toml`. A family is a design
  from one foundry; its releases and its files are matchers, not
  records.
- **Ids are stable.** An id is the slug of the family's name when its
  record is first written (`Libre Baskerville` → `libre-baskerville`)
  and never changes or gets reused, even when the family is renamed.
  The tools find an existing record by its `ids.google` name.
- **Facts carry their source.** Each field below names its source.
  The exact versions (the `google/fonts` commit, download dates) are
  pinned once in `sources.toml`, so a refresh changes one line there
  instead of every record.
- **Facts and original writing only.** Never stored: description or
  article text (linked through `google.about`), licence texts, the
  `name` table's description and sample text, any font bytes or glyph
  data. Copyright notices are stored: they are short, and they tell
  foundries apart.
- **Never guess.** An ambiguous match or classification is stored as
  open, with its candidates. See [classification.md](classification.md).
- **Generated, not hand-edited.** Records, groups, popularity and
  `dist/` are written by the tools; hand-kept decisions live in
  `overrides/`.
- **Who wrote it says so.** Whatever a model wrote or decided names
  the model and the date; a person's contribution names the person.
  One label, everywhere: a note's `[written]` and each of its
  `[[written.revisions]]`, a class review, an outside record's
  `[written]`, a `resemblance` predecessor. `by = "model"` with
  `model = "<name>"`, or `by = "person"` with `person = "<GitHub
  handle>"`, then `date` (`family.schema.json#/$defs/label`). `check`
  refuses a label without its name or with the other kind's, and
  `dist/` carries it wherever it carries the text.
- **Prose lives apart.** A [note](#note) is a file of its own in
  `notes/`, which no tool rewrites: a rebuild of the records cannot
  lose it, and a record never carries prose.
- **Outside typefaces are references.** A typeface a family tree
  passes through but the catalogue lacks (Helvetica, San Francisco)
  has an [outside record](#outside-typeface) in `outside/`, kept by
  hand like a note: who made it, when, its licence, its predecessors.

## Record

Sections in reading order. A field is left out when it has no value.

### Top

| Field | Meaning | Source |
| --- | --- | --- |
| `id` | Stable record id, the file name | fontex-db |
| `name` | Family name | Google catalogue `family` |

### `[class]`: tier 1, the formal classification

fontex-db's Vox-ATypI class of the family's Latin letters. How it is
decided: [classification.md](classification.md).

| Field | Meaning |
| --- | --- |
| `status` | `derived`: the sources agree. `open`: they disagree or say too little. `not-applicable`: Vox-ATypI does not apply (symbols, no Latin) |
| `primary` | The class (derived only) |
| `secondary` | A second class where the face honestly sits between two |
| `sub` | A finer sub-style under `primary` |
| `confidence` | `high`: a second source backs the class itself. `medium`: Google's tag alone, nothing against it. `reviewed`: settled by a person in `overrides/classes.toml`. `model-reviewed`: settled there by a model, which looked at the letters and says so |
| `reviewed` | The decision's label (`by`, then `model` or `person`, `date`) with its `note` and `sources` |
| `reason` | Why it is open or not applicable |
| `candidates` | Classes an open family might have, for a reviewing pass |
| `scope` | `latin-companion`: the family is made for another writing system; the class describes its Latin letters |
| `evidence` | Every claim weighed: `{ source, says, detail, score or verdict }`. Sources: `google-tag`, `os2-family-class`, `panose`, `measured` |

### `[traits]`: tier 2, how it is built or drawn

A table of trait id → `{ source, score }`. `source` is `google-tag`
(Google's tag, `score` from 50) or `measured` (monospacing, measured
from the file, which wins over Google's tag).

### `[purpose]`: properties that are not classes

| Field | Meaning | Source |
| --- | --- | --- |
| `intent` | `text`, `display` or `symbols` | `intent_source`: `name` (Display, Text… in the name), `google` (category, classifications, the Symbols tag), `embedded` (PANOSE or `OS/2` say symbols), `measured` (no letters) |
| `writing` | Primary writing system, ISO 15924 (`Latn`, `Deva`) | `writing_source`: `google` (`primaryScript`), else `measured` (most characters) |
| `uses` | `easy-reading`, `learn-to-write` | Google's `/Purpose/…` tags |

### `[facts]`

| Field | Meaning | Source |
| --- | --- | --- |
| `designers` | Designers as Google lists them | Google catalogue |
| `license` | SPDX id: `OFL-1.1`, `Apache-2.0`, `UFL-1.0` | `METADATA.pb` `license` |
| `added`, `modified` | Dates Google added and last changed it | Google catalogue `dateAdded`, `lastModified` |
| `weights`, `italic` | Weights served, whether italics are | Google catalogue `fonts` keys |
| `axes` | Variation axes `{ tag, min, max, default }` | Google catalogue `axes` |
| `subsets` | Google's subsets, without `menu` | Google catalogue |
| `color` | Colour formats (`COLRv1`, `OT-SVG`…) | Google catalogue `colorCapabilities` |
| `upstream`, `upstream_commit` | The source repository and the commit Google built from | `METADATA.pb` `source` |
| `website` | Foundry or project site | `METADATA.pb` `minisite_url` |

### `[measures]`: from the font file

Measured by `fontex-db measure` with fontTools from one file: the
upright face nearest weight 400, at the `wght` 400 (`wdth` 100)
instance when it is variable. Lengths are shares of the em, three
places.

| Field | Meaning |
| --- | --- |
| `file`, `location` | The file in the family's `google/fonts` directory, and the instance measured |
| `upm` | Units per em |
| `x_height`, `cap_height` | Top of the drawn `x` and `H` (not the declared `OS/2` values) |
| `ascender`, `descender` | `hhea` ascender and descender |
| `avg_width` | Mean advance of `a`–`z` |
| `stem` | Width of the `H`'s left stem, a quarter up |
| `contrast` | Thinnest over thickest stroke of the `o` ring, from 180 rays out of its centre: 1 is monoline |
| `stress` | Angle of the `o`'s thin axis from vertical, degrees; positive leans left (old-style). Only when `contrast` ≤ 0.8 |
| `italic_angle` | `post` italic angle |
| `monospaced` | Every printable ASCII character has one advance |
| `chars` | Characters mapped |
| `scripts` | Characters per writing system (ISO 15924), from 10 |
| `features` | OpenType feature tags, `GSUB` and `GPOS` |

### `[ids]`: matching a family from elsewhere

| Field | Meaning | Source |
| --- | --- | --- |
| `google` | Google's family name | Google catalogue |
| `fontsource` | Fontsource's id | `api.fontsource.org/v1/fonts` |
| `postscript` | PostScript names of every served face, and of named instances where a variable file stores them (derived names are left out) | `METADATA.pb` `post_script_name`, `fvar` instances |
| `[[source]]` | Per source: `from`, the file's `family` (name ID 16, else 1), `vendor` (`OS/2` `achVendID`), `manufacturer` (name ID 8), `version` (name ID 5), `copyright`; email addresses removed from both | the measured file; `copyright` from `METADATA.pb` |

### `[mood]`: tier 3, Google's opinion

`source = "google-tags"`, then `feeling` and `season` tables of term
→ score (from 50). Subjective: an app shows it last, collapsed.

### `[google]`: everything Google says, as Google says it

Kept complete and unedited, as source facts; the tiers above are
fontex-db's reading of them.

| Field | Source |
| --- | --- |
| `specimen`, `about` | Links; `about` only when Google has a description or article (linked, never copied) |
| `dir` | The family's directory in `google/fonts` |
| `category`, `stroke`, `classifications`, `display_name`, `primary_script`, `primary_language`, `is_noto`, `is_brand_font` | Google catalogue |
| `languages` | `METADATA.pb` |
| `shape` | Google's coarse per-style scales (thickness, slant, width, line height), filled styles only |
| `tags` | `tags/all/families.csv`, whole-family rows: tag → score |
| `tags_at` | The same file's rows per axis location (`wght@400`) |
| `tags_by_script` | `tags/all/families-scripts.csv`, rows per writing system |
| `quant` | `tags/all/quant.csv`: Google's measured stroke widths and optical-size range per location |

## Group

`groups/<id>.toml`: families a writer should cover together. A family
belongs to one group at most.

| Field | Meaning |
| --- | --- |
| `id`, `name` | Stable id and a name |
| `kind` | `lineage` (a historical model in the name), `superfamily` (one design family), `similar` (measured look-alikes) |
| `rule` | The rule or hand-kept reason that formed it |
| `members` | Record ids |

Rules, first match wins: `overrides/groups.toml` groups, lineage
patterns, the same first word with a shared designer, then measured
similarity (same derived class, intent and traits; proportions within a
tolerance). The leader is not stored: it follows popularity, in
`dist/index.json`.

## Note

`notes/<id>.toml`: prose on one family, written by a model and
labelled so. Written by hand (see [notes.md](notes.md)), never by a
tool. TOML like the records: an app reads both with one parser, the
fields are named and checked, and wrapped text diffs line by line.

```toml
id = "noto-sans"

summary = """
The Latin, Greek and Cyrillic core of Google's Noto project: Open
Sans's proportions with far wider coverage"""

origin = """…"""
look = """…"""
use = """…"""
avoid = """…"""

[[predecessors]]
name = "Open Sans"
id = "open-sans"
relation = "derived-from"
kind = "documented"
source = "https://en.wikipedia.org/wiki/Noto_fonts"

[[similar]]
name = "Open Sans"
id = "open-sans"
differs = "near-identical; a double-storey g, a plain I, fewer characters"

[[sources]]
url = "https://en.wikipedia.org/wiki/Noto_fonts"
backs = "the Noto project, Matteson, basis in Droid Sans and Open Sans"

[written]
by = "model"
model = "Fable 5.2"
date = "2026-12-06"
record = "google/fonts@4662aa0"
rendered = ["noto-sans", "open-sans", "roboto", "lato", "noto-sans-jp"]
checked = "sources-checked"

[[written.revisions]]
by = "model"
model = "Opus 5.5"
date = "2026-12-06"
changed = "plain words, no measurements; predecessors and similar as lists"
```

| Field | Meaning | Length |
| --- | --- | --- |
| `id` | The record's id, the file name | |
| `summary` | One line for a list row: what it is and what sets it apart. No full stop | 40–140 |
| `origin` | Who made it, when, for what, after what. Sourced facts only | 40–360 |
| `look` | What the eye sees, in plain words: named letters, proportions, what is in the font | 60–360 |
| `use` | What to pick it for | 20–200 |
| `avoid` | Where it is weak, with the reason | 20–200 |
| `[[predecessors]]` | Its family tree, most direct first; `predecessors = []` when none is known. `name`, `id` (a family or an outside record), `relation`, `kind`, and `source` unless a resemblance | up to 5 |
| `[[similar]]` | Families a reader could pick instead, closest first: `name`, `id` when it has a record (a family or an outside record), `differs` | 1–5 |
| `[[sources]]` | `url` (https) and `backs`, the facts that page supports. At least one | |
| `[written]` | Always present: the first writer's label (`by`, `model` or `person`, `date`), `record` (the `google/fonts` commit of `sources.toml` the writer read), `rendered` (ids of the families it looked at side by side) and `checked` | |
| `[[written.revisions]]` | Later passes: a label each, what it `changed`, and the families it `rendered` | |

A predecessor's `kind` says what is known of the link, its `relation`
names it in that kind's words (`lineage.KINDS`):

- `documented`: a maker or a reliable source, at `source`, says it
  comes from that face. `revival-of` (redraws that historical face),
  `successor-of` (a later version by the same makers), `derived-from`
  (built from its outlines: a fork, a companion cut), `started-from`
  (began on its metrics or glyphs, then was redrawn its own way),
  `substitute-for` (drawn to its widths to stand in for it), `replaces`
  (took over its job as a brand or system face), `modelled-on` (openly
  drawn after it), `influenced-by` (takes cues from it).
- `stated`: the designer or a reliable source, at `source`, says it is
  similar to that face or a stand-in for it, and no more. `similar-to`,
  `alternative-to`.
- `resemblance`: the writing model's reading of the letters alone, for
  a widely known model; no `source`, but its own label (`by`, `model`,
  `date`): whoever judged it. `resembles`.

A similar family's `differs` says, in a short phrase without a full
stop, how that family differs from this one: what a reader sees when
switching to it.

`checked` is `unchecked` (as written), `sources-checked` (every source
was opened again and backs its facts) or `human-reviewed` (a person
read the note against the font).

Rules, enforced by `fontex-db check`:

- Prose is plain words: no measurements (decimals, degrees,
  percentages, fractions, ratios, ems or font units; whole numbers and
  versions such as `Android 5.0` pass), no type designers' jargon
  (`notes.JARGON`: aperture, stem, stress, counter, monoline) and no
  praise words (`notes.PRAISE`). The same holds for `differs`. The
  numbers are in the record's `[measures]`.
- The prose fields are plain text, one paragraph each. A line break
  inside one is a space: lengths count the folded text, and an app
  folds it the same way (HTML does so by itself).
- Lines are at most 80 characters, lines with a URL excepted; no line
  ends in a hyphen.
- `id` and `rendered` name family records; every `id` in
  `predecessors` and `similar` names a family or an outside record,
  and an entry's `name` is its record's; a `name` that is a record's
  comes with its `id`. A similar family in the catalogue was rendered
  by one of the note's writers: no comparison without a look.
- A predecessor's `relation` belongs to its `kind`; a documented or
  stated one cites one of the note's `[[sources]]`, a resemblance
  cites none; a source is listed once; no entry is listed twice or is
  the family itself.
- Following predecessors from note to record never comes back to where
  it started.

Original writing only: a note paraphrases no source and quotes nothing
but names and titles.

## Outside typeface

`outside/<id>.toml`: a typeface outside the catalogue that a family
tree passes through (Helvetica, Futura, San Francisco), so a tree reads
up past it: Inter ~ San Francisco ← Helvetica ← Akzidenz-Grotesk. A
reference point, not a catalogue entry: no measurements, no prose,
nothing about files. Written by a model and labelled so, from the
sources it lists.

```toml
id = "san-francisco"
name = "San Francisco"

designers = []
foundry = "Apple"
year = 2014
licence = "proprietary"

[[predecessors]]
name = "Helvetica"
id = "helvetica"
relation = "influenced-by"
kind = "documented"
source = "https://en.wikipedia.org/wiki/San_Francisco_(sans-serif_typeface)"

[[sources]]
url = "https://en.wikipedia.org/wiki/San_Francisco_(sans-serif_typeface)"
backs = "Apple, 2014; inspired by Helvetica and FF DIN; …"

[written]
by = "model"
model = "Opus 5.5"
date = "2026-12-06"
checked = "sources-checked"
```

| Field | Meaning |
| --- | --- |
| `id` | Stable, never reused, the file name; never a family's id |
| `name` | The name it is known by; never a family's name |
| `designers` | The people the sources credit; empty when they name only a company |
| `foundry` | The foundry or company that made or first issued it. It or `designers` names a maker |
| `year`, `circa` | First release as the source gives it, the first year of a range; `circa = true` when the source says "around". Left out when no source dates it |
| `licence` | `commercial` (sold under licence by its owner), `proprietary` (kept for its owner's own products), `free` (an open licence or freeware), `historical` (old type whose maker no longer sells it: what is used is others' revivals) |
| `[[predecessors]]` | As in a note, same kinds and relations |
| `[[sources]]` | `url` and `backs`: who, when, licence and each link come from these |
| `[written]` | The label (`by`, `model` or `person`, `date`) and `checked` |

Rules, enforced by `fontex-db check`: the predecessor rules of a note;
no family's id or name; lines of at most 80 characters; and every
outside record is named by a note or another outside record: one
nobody names is deleted, not kept.

## Popularity

`popularity/google-views.csv`: `id,views_30d,as_of`. Google's 30-day
views, from an undocumented endpoint: refresh at most weekly.

## Vocabulary

Generated from `schema/vocabulary.toml`; edit that file, then run
`fontex-db dist`.

<!-- vocabulary:start (generated by `fontex-db dist`) -->

#### Classes (tier 1)

| Id | Vox-ATypI | Definition | Examples |
| --- | --- | --- | --- |
| `humanist` | Humanist (Humane) | Venetian roman of the 15th century: sloped bar on the e, low contrast, strong diagonal stress, heavy bracketed serifs. | Centaur, Adobe Jenson, Cloister Old Style |
| `garalde` | Garalde | Old style after Garamond and Aldus: more contrast than humanist, diagonal stress, level bar on the e, bracketed serifs. | Garamond, Bembo, Sabon |
| `transitional` | Transitional (Réale) | 18th-century roman between old style and didone: vertical or slightly inclined stress, sharper contrast, flatter bracketed serifs. | Baskerville, Fournier, Georgia |
| `didone` | Didone | Late 18th and 19th-century modern face: abrupt high contrast, vertical stress, thin flat serifs with little or no bracket. | Bodoni, Didot, Walbaum |
| `slab` | Mechanistic (Mécane) | Heavy rectangular serifs about as thick as the stems, with low contrast; bracketed in the Clarendon kind. | Rockwell, Clarendon, Courier |
| `grotesque` | Lineal: Grotesque | 19th and early 20th-century sans serif: some contrast, often a double-storey g, slightly squared curves, irregular widths. | Franklin Gothic, News Gothic, Akzidenz-Grotesk |
| `neo-grotesque` | Lineal: Neo-grotesque | Mid-20th-century rationalised sans serif: even colour, uniform widths, closed apertures, horizontal terminals. | Helvetica, Univers, Arial |
| `geometric` | Lineal: Geometric | Sans serif built on circle, square and triangle: monoline, round o, often a single-storey a. | Futura, Avenir, Century Gothic |
| `humanist-sans` | Lineal: Humanist | Sans serif on the proportions of the roman, with traces of the pen: modulated strokes, open apertures, often a double-storey g. | Gill Sans, Frutiger, Myriad |
| `glyphic` | Glyphic (Incise) | Carved or incised rather than written: flared or wedge-shaped terminals, often led by the capitals. | Trajan, Albertus, Optima |
| `script` | Script | Imitates written letters, usually joined; sub-styles say how formal the hand is. | Snell Roundhand, Zapfino, Brush Script |
| `graphic` | Graphic (Manuaire) | Drawn rather than written, outside the text traditions above: lettering shapes made for headlines and signs. | Banco, Choc, Cooper Black |
| `blackletter` | Blackletter (Fraktur) | Gothic letters of the broad-nib tradition: textura, rotunda, schwabacher and fraktur, with broken curves. | Fette Fraktur, Old English Text, Wilhelm Klingspor Gotisch |

#### Sub-styles

| Id | Under | Definition | Examples |
| --- | --- | --- | --- |
| `scotch` | `transitional` | Scottish roman of the early 19th century, between transitional and didone: moderate contrast, vertical stress, ball terminals. Kept under transitional, where the measured contrast of the faces Google tags so sits. | Scotch Roman, Miller, Scotch Modern |
| `fat-face` | `didone` | A didone made as heavy as it goes, for posters: hairlines kept, stems swollen. | Thorowgood, Poster Bodoni, Abril Fatface |
| `clarendon` | `slab` | Slab with bracketed serifs, ball terminals and visible contrast. | Clarendon, Egyptienne, Ionic No. 5 |
| `geometric-slab` | `slab` | Slab on a geometric sans skeleton, unbracketed and monoline. | Rockwell, Memphis, Arvo |
| `humanist-slab` | `slab` | Slab on a humanist skeleton: open apertures, some modulation. | Museo Slab, Tisa, Zilla Slab |
| `typewriter` | `slab` | A monospaced slab after typewriter type. fontex-db sets it from the measured monospacing, over Google's slab sub-style. | Courier, Courier Prime, Cutive Mono |
| `formal` | `script` | A trained, regular hand after copperplate or roundhand models. | Snell Roundhand, Kuenstler Script, Great Vibes |
| `informal` | `script` | A loose, casual hand: brush or pen lettering without a copybook model. | Mistral, Brush Script, Pacifico |
| `handwritten` | `script` | Looks like a person's everyday handwriting, often unjoined. | Merienda, Short Stack, Playwrite IE |
| `upright` | `script` | A written hand set upright rather than slanted. | Sofia, Borel, Dr Sugiyama |

#### Traits (tier 2)

| Id | Definition | Examples |
| --- | --- | --- |
| `monospaced` | Every printable ASCII character has the same advance width. | Roboto Mono, JetBrains Mono, Inconsolata |
| `rounded` | Stroke ends and corners are rounded off. | Nunito, Varela Round, M PLUS Rounded 1c |
| `superellipse` | Curves drawn as squarish ovals between circle and rectangle. | Kanit, Saira, Share Tech |
| `stencil` | Strokes are interrupted by bridges, as if cut from a stencil. | Black Ops One, Stardos Stencil, Allerta Stencil |
| `inline` | A line runs inside the strokes. | Monoton, Bungee Inline, Train One |
| `shaded` | Letters cast a drawn shadow or carry hatching for depth. | Rampart One, Vast Shadow, Honk |
| `pixel` | Built on a coarse grid of square cells, like screen bitmaps. | Press Start 2P, VT323, Silkscreen |
| `distressed` | Rough, worn or printed-badly edges and textures. | Special Elite, Creepster, Rubik Distressed |
| `brush` | Strokes keep the texture and swell of a brush or marker. | Permanent Marker, Kalam, Protest Revolution |
| `wood-type` | After 19th-century wooden poster letters: condensed, heavy, often ornamented. | Rye, Gravitas One, Sancreek |
| `tuscan` | Serifs or stems split and curled into ornamental forks. | Rye, Sancreek, Smokum |
| `art-deco` | Period style of the 1920s and 1930s: geometric contrast, high or low waists, ornament by line. | Limelight, Monoton, Pompiere |
| `art-nouveau` | Period style around 1900: organic, whiplash curves. | Aladin, Amarante, Aubrey |
| `medieval` | Evokes manuscripts or uncials without being blackletter. | MedievalSharp, Metamorphous, Uncial Antiqua |
| `techno` | Engineered, squared or segmented shapes evoking machines and screens. | Orbitron, Space Grotesk, Chakra Petch |
| `blobby` | Soft, inflated or melted shapes. | Chewy, DynaPuff, Sour Gummy |
| `barcode` | Draws machine-readable barcodes, not letters. | Libre Barcode 39, Libre Barcode 128, Libre Barcode EAN13 Text |
| `redaction` | Draws blocks or scribbles that stand in for text. | Redacted, Redacted Script, Flow Circular |

#### Mood (tier 3, Google's opinion)

- feeling: `active`, `artistic`, `awkward`, `business`, `calm`, `childlike`, `competent`, `cute`, `excited`, `fancy`, `futuristic`, `happy`, `innovative`, `loud`, `playful`, `rugged`, `sincere`, `sophisticated`, `stiff`, `vintage`, `wacky`
- season: `christmas`, `diwali`, `halloween`, `hanukkah`, `holi`, `kwanzaa`, `lunar-new-year`, `valentines-day`

#### Intent and uses

| Field | Id | Definition |
| --- | --- | --- |
| `intent` | `text` | Made to set running text: Google files it as serif, sans or mono, or its name says Text, Book or Caption. |
| `intent` | `display` | Made for large sizes: Google files it as display or handwriting, or its name says Display, Poster, Headline or Titling. |
| `intent` | `symbols` | Draws icons or symbols rather than letters: class does not apply. |
| `uses` | `easy-reading` | Google lists it for reading ease (dyslexia, low vision). |
| `uses` | `learn-to-write` | A school handwriting model, for teaching letter shapes. |

#### Google's tags, mapped

| Google tag | Becomes |
| --- | --- |
| `/Serif/Humanist Venetian` | class `humanist` |
| `/Serif/Old Style Garalde` | class `garalde` |
| `/Serif/Transitional` | class `transitional` |
| `/Serif/Modern` | class `didone` |
| `/Serif/Didone` | class `didone` |
| `/Serif/Scotch` | class `transitional`, sub `scotch` |
| `/Serif/Fat Face` | class `didone`, sub `fat-face` |
| `/Slab/Clarendon` | class `slab`, sub `clarendon` |
| `/Slab/Geometric` | class `slab`, sub `geometric-slab` |
| `/Slab/Humanist` | class `slab`, sub `humanist-slab` |
| `/Sans/Grotesque` | class `grotesque` |
| `/Sans/Neo Grotesque` | class `neo-grotesque` |
| `/Sans/Geometric` | class `geometric` |
| `/Sans/Humanist` | class `humanist-sans` |
| `/Sans/Glyphic` | class `glyphic` |
| `/Script/Formal` | class `script`, sub `formal` |
| `/Script/Informal` | class `script`, sub `informal` |
| `/Script/Handwritten` | class `script`, sub `handwritten` |
| `/Script/Upright Script` | class `script`, sub `upright` |
| `/Theme/Blackletter` | class `blackletter` |
| `/Sans/Rounded` | trait `rounded` |
| `/Sans/Superellipse` | trait `superellipse` |
| `/Monospace/Monospace` | trait `monospaced` |
| `/Theme/Stencil` | trait `stencil` |
| `/Theme/Inline` | trait `inline` |
| `/Theme/Shaded` | trait `shaded` |
| `/Theme/Pixel` | trait `pixel` |
| `/Theme/Distressed` | trait `distressed` |
| `/Theme/Brush` | trait `brush` |
| `/Theme/Woodtype` | trait `wood-type` |
| `/Theme/Tuscan` | trait `tuscan` |
| `/Theme/Art Deco` | trait `art-deco` |
| `/Theme/Art Nouveau` | trait `art-nouveau` |
| `/Theme/Medieval` | trait `medieval` |
| `/Theme/Techno` | trait `techno` |
| `/Theme/Blobby` | trait `blobby` |
| `/Special use/Barcode` | trait `barcode` |
| `/Special use/Redaction` | trait `redaction` |
| `/Special use/Symbols` | intent `symbols` |
| `/Purpose/Easy Reading` | use `easy-reading` |
| `/Purpose/Learn To Write` | use `learn-to-write` |
| `/Theme/Wacky` | mood `wacky` |
| `/Expressive/Active` | mood `active` |
| `/Expressive/Artistic` | mood `artistic` |
| `/Expressive/Awkward` | mood `awkward` |
| `/Expressive/Business` | mood `business` |
| `/Expressive/Calm` | mood `calm` |
| `/Expressive/Childlike` | mood `childlike` |
| `/Expressive/Competent` | mood `competent` |
| `/Expressive/Cute` | mood `cute` |
| `/Expressive/Excited` | mood `excited` |
| `/Expressive/Fancy` | mood `fancy` |
| `/Expressive/Futuristic` | mood `futuristic` |
| `/Expressive/Happy` | mood `happy` |
| `/Expressive/Innovative` | mood `innovative` |
| `/Expressive/Loud` | mood `loud` |
| `/Expressive/Playful` | mood `playful` |
| `/Expressive/Rugged` | mood `rugged` |
| `/Expressive/Sincere` | mood `sincere` |
| `/Expressive/Sophisticated` | mood `sophisticated` |
| `/Expressive/Stiff` | mood `stiff` |
| `/Expressive/Vintage` | mood `vintage` |
| `/Seasonal/Christmas` | mood `christmas` |
| `/Seasonal/Diwali` | mood `diwali` |
| `/Seasonal/Halloween` | mood `halloween` |
| `/Seasonal/Hanukkah` | mood `hanukkah` |
| `/Seasonal/Holi` | mood `holi` |
| `/Seasonal/Kwanzaa` | mood `kwanzaa` |
| `/Seasonal/Lunar New Year` | mood `lunar-new-year` |
| `/Seasonal/Valentine's Day` | mood `valentines-day` |

<!-- vocabulary:end -->
