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
