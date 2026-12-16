# Round 29: ready-made styles with two colours and two fonts

Status: spec. Rulings 329–336. No questions were asked; every open point is decided
below as a ruling. Built after round 28 (a font for headings), because its styles use
both round 27's second colour and round 28's heading font.

## 1. Why

Rounds 27 and 28 give a club a second colour and a font for headings. An organiser who
does not know what pairs well needs examples to start from: site builders put pairings
in their ready-made styles for exactly this reason
([Squarespace](https://support.squarespace.com/hc/articles/206545327),
[Elementor](https://www.elementor.com/blog/font-pairing/)). Brand guides for small
organisations pair one main colour with one supporting colour used sparingly
([University of Pittsburgh](https://www.brand.pitt.edu/color-palette-hierarchy)).

Today's six styles have one colour and one font each, and clubs already use them by
name ("Slate" in an earlier look's label). They stay exactly as they are. Three new
styles show what the two new fields can do.

## 2. What the organiser sees

The row of ready-made styles on the Appearance page has nine buttons instead of six.
The three new ones come last:

| Style | Club colour | Second colour | Text | Headings | Corners | Header | Background |
|---|---|---|---|---|---|---|---|
| **Alpine** | `#1f4e8c` deep blue | `#d52b1e` red | Modern | Classic | soft | club colour | plain |
| **Meadow** | `#2e7d32` green | `#f4a300` marigold | Standard | Rounded | round | light | tinted |
| **Harbour** | `#0e6f7c` teal | `#e4572e` coral | Classic | Modern | square | club colour | plain |

Each pairing has a clear contrast: a serif over a sans-serif (Alpine, Harbour in
reverse) or a rounded display face over plain text (Meadow). A style's button shows
both of its colours, the club colour on the left half of the swatch and the second
colour on the right, so the row tells the new styles apart at a glance.

## 3. Rulings

- **Ruling 329 — a style is a whole look (amends 286 and 319).** Every style sets the
  second colour and the heading font: the six old ones to none and `same`, the three
  new ones to their own values. The buttons carry `data-second_colour` and
  `data-heading_font` from the style's data, not from fixed template text.
- **Ruling 330 — the data.** `theming/presets.py` gains `second_colour` (default `""`)
  and `heading_font` (default `"same"`) on every entry; the six old entries keep every
  other value. The three new entries are as in §2, with translatable labels "Alpine",
  "Meadow", "Harbour" (German: "Alpen", "Wiese", "Hafen").
- **Ruling 331 — the colours are checked, not trusted.** A test runs each new style
  through the palette builder in light and dark, plain and tinted, and asserts round
  27's guarantees: the second colour (or its edge) reaches 3:1 against the page and
  the card, and the text on it 4.5:1. A test also asserts that each new style's second
  colour is at least 60° of OKLCH hue away from its club colour, so it reads as a
  second colour and not as a shade.
- **Ruling 332 — names in the earlier looks.** `_preset_named` matches a look to a style
  only if the second colour and the heading font match too. An earlier look equal to
  "Alpine" is labelled "Alpine"; "Alpine" with the red removed is labelled by its
  parts.
- **Ruling 333 — the two-colour swatch.** The swatch of a style with a second colour is
  a circle split vertically: `background: linear-gradient(90deg, club 50%, second 50%)`.
  A style without one keeps its plain swatch. In forced colours the swatch keeps its
  border, as today.
- **Ruling 334 — order and wrapping.** The nine buttons keep one row where they fit and
  wrap otherwise, as the row does today; no scrolling sideways. The new styles come
  after the old six, so an organiser's muscle memory still finds Forest first.
- **Ruling 335 — the first-steps card.** Choosing a new style counts as having chosen a
  look, like choosing an old one.
- **Ruling 336 — scope.** Three style entries, the buttons' attributes, the swatch, the
  name matching and the README's list of styles. No new field, no migration.

## 4. Tests

- Data: nine styles, the old six unchanged in every old key, `second_colour` and
  `heading_font` present everywhere; the new three as in §2.
- Contrast and hue distance (Ruling 331).
- Editor: nine buttons; each carries `data-second_colour` and `data-heading_font` from its
  entry; a two-colour swatch has the split gradient, the others do not.
- Script: choosing a new style sets both new fields (run through the existing node
  harness of the style buttons, or the closest existing script test); choosing an old one
  clears them.
- Earlier looks: a look equal to a new style is named after it; changing its second
  colour or heading font drops the name.
- German: the three labels.

## 5. Out of scope

- Changing the six existing styles.
- Letting organisers save their own styles (earlier looks already keep their last six).
- A "shuffle" or random look button.

## 6. Numbers checked while writing

With the WCAG formula and OKLCH hues (a short script, before the build):

| Style | Hue distance | Second vs white page | Text on the second colour |
|---|---|---|---|
| Alpine | 133° | 5.0:1 | white 5.0:1 |
| Meadow | 71° | 2.1:1 (gets an edge, like Sunshine) | near-black 8.4:1 |
| Harbour | 173° | 3.7:1 | near-black 4.7:1 |

Meadow's first choice, Sunshine's yellow `#f2b705`, was only 59° from the green, so
the warmer marigold `#f4a300` replaced it.

## 7. Builder check (folded in before planning)

A read-only check of the spec against the code after rounds 27 and 28.

1. **Data.** The styles are in `theming/presets.py`; each entry has `key, label,
   accent, background, font, corners, header`. Add `second_colour` (`""`) and
   `heading_font` (`"same"`) to all nine. The new three set no pattern, layout or dark
   mode, like the old six. Header keys are `colour` and `light`, so Alpine and Harbour say
   `"header": "colour"`.
2. **Buttons.** `change_form.html` hard-codes `data-second_colour=""` and
   `data-heading_font="same"` on every style button; both now come from the entry. The
   attribute order stays font, heading font, corners (a test pins it).
3. **Script.** `appearance-admin.js` needs no change: it already applies each
   `data-*` value it finds, and an empty or six-digit second colour. Two comments that
   say styles "clear" the fields become stale; fix them only within the file's size cap.
   There is no node harness for the style buttons (the node tests call `suggestions()`
   only), so §4's script test becomes a test of the rendered attributes.
4. **Swatch.** The swatch is an inline `style="background:…"` on a decorative span;
   the admin has no Content-Security-Policy, so an inline `linear-gradient` fits. The
   six old swatches stay byte-for-byte; keep `flex:none` in the swatch rule (a test pins
   it). Forced colours keep the border; no new CSS.
5. **Name matching.** `_preset_named` today gives up when a look has a second colour or
   a heading font. It now compares both with the entry (the second colour normalised to
   lower case).
6. **First steps.** Every new style changes the club colour, so choosing one already
   counts (Ruling 335 holds with no code). The first-steps test loops over all styles.
7. **Tests to update.** The lists of six in `test_appearance_admin.py`,
   `test_fonts_everywhere.py`, `test_header_style.py` and `test_palette.py`; the
   "no style carries a second colour / heading font" tests in `test_second_colour.py`
   and `test_heading_font.py` are inverted.
8. **README.** The list of styles and the lines saying the styles clear the second
   colour and reset the heading font.
9. **German.** Labels are plain `gettext_lazy` msgids, like "Forest" → "Wald".

### Recomputed numbers (replaces §6)

With the app's own palette builder (`theming/palette.py`), every background and header:

| Style | Hue distance | Second vs page / card, light | Edge, light | Second vs page / card, dark | Text on second |
|---|---|---|---|---|---|
| Alpine | 133° | 4.60 / 5.01 | the colour | 3.61 / 3.22 | white 5.01 |
| Meadow | 71° | 1.91 / 2.08 | `#be7f00`: 3.10 / 3.37 | 8.68 / 7.75 | dark 9.25 |
| Harbour | 173° | 3.38 / 3.68 | the colour | 4.91 / 4.38 | dark 5.23 |

All meet Ruling 331. Alpine in dark mode is the tightest (3.22:1 on the card), so the
test asserts on the edge colour against both the page and the card.

### Ruling from the check

- **Ruling 350 — a style's name says it all.** Once an earlier look is named after a
  style, its label adds only what styles do not set (pattern, layout, dark mode); the
  second colour and the heading font are part of the name. This settles the clash between
  Ruling 332 ("labelled 'Alpine'") and the rule that adds the parts in which the looks
  on offer differ. The two tests that expect "Forest · No second colour" and "Forest ·
  Same font for headings" now expect "Forest".

## 8. After the build

- **Ruling 378 — what follows a style's name.** Ruling 350 is applied as written: after
  a style's name an earlier look's label adds only pattern, layout and dark mode, the
  fields no style sets. Background and corners never follow a name either; a look
  named after a style has that style's background and corners, so naming them again
  added nothing.
- **Ruling 379 — earlier-look swatches** stay a plain club colour; the split swatch is for
  the ready-made styles only (Ruling 333 speaks of styles).
- German: «Alpen», «Wiese», «Hafen» (`tests/test_german_round29.py`, proven to fail
  against the previous translations).
