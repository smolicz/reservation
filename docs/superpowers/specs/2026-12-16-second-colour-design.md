# Round 27: a second colour

Status: spec. Rulings 279–290. No questions were asked; every open point is decided
below as a ruling. Built after round 25 (picture cards) is on the working branch, because
both add a field to the look.

## 1. Why

Many club logos have two colours: a blue and an orange, a green and a yellow. Today a club
chooses one colour, and the site builds everything from it. Brand guides for small
organisations work with one main colour plus one or two supporting colours, used
sparingly for highlights. They treat a logo's colours as fixed inputs and build outward
from them, and they check contrast before using a colour
([DreamHost](https://www.dreamhost.com/blog/build-your-color-palette/),
[University of Pittsburgh](https://www.brand.pitt.edu/color-palette-hierarchy),
[WisdmLabs](https://wisdmlabs.com/blog/how-to-choose-brand-colors/),
[University of Glasgow](https://www.gla.ac.uk/myglasgow/staff/brandtoolkit/colour)).

The round lets a club add one optional **second colour**, used in two places that repeat
down every page: the date tile of each session, and the chosen category in the filter row.
Buttons, links, the header band and the pictures stay in the club colour, so the main
action keeps one colour across the site.

## 2. What the organiser sees

Under **Club colour** on the Appearance page, a new field **Second colour (optional)**:

- A colour picker and a text box for `#rrggbb`, as for the club colour. A **None**
  button clears it.
- Below it, a row of suggestions. Up to three come from the logo and cover colours the
  page already finds, if they differ enough from the club colour. Three more are
  computed to go with the club colour. Pressing a swatch fills the field, as for the
  club colour.
- Help: "Optional. Used sparingly: for the date of each session and the chosen
  category. Buttons and links stay in the club colour."
- The preview shows it at once.

## 3. Rulings

- **Ruling 279 — the field.** `Appearance.second_colour`, `CharField(max_length=7,
  blank=True, default="")`. Saved normalised like `accent`; an invalid value is refused
  with the same message as for the club colour. Blank means none: everything looks as
  today, byte for byte in the CSS.
- **Ruling 280 — where it shows.**
  - The date tile on every member page: home list, picture cards, session page, confirm
    and manage pages.
  - The chosen chip in the category row.

  Nowhere else: buttons, links, the header band and its pattern, the capacity bar, the
  status chips, emails, the link card, the share picture, the poster, the programme and
  the home-screen icons keep the club colour. Their date tiles are drawn inside a block
  of the club colour, where a second colour would fight it.
- **Ruling 281 — contrast, the same way as for the club colour.** For the light and the
  dark palette:
  - `second` is the chosen colour, made lighter or darker only as far as needed. It
    needs 3:1 against the page and card backgrounds of that palette, or it gets an edge
    (`second_edge`), exactly as `accent` and `edge` work today.
  - `on_second` is the text on it: whichever of the palette's near-black and near-white
    reaches 4.5:1. If neither does, the colour is nudged until one does (`step_until`).

  The computation reuses the club colour's helpers with the actual backgrounds of the
  palette (plain or tinted). Without a second colour, `second`, `on_second` and
  `second_edge` equal `accent`, `on_accent` and `edge`.
- **Ruling 282 — CSS.** Three new custom properties in both palettes: `--second`,
  `--on-second`, `--second-edge`. `.date-tile` and the chosen chip use them in place of
  `--accent`, `--on-accent` and `--accent-edge`. Without a second colour, they are not
  emitted, and the rules fall back with `var(--second, var(--accent))` and so on, so
  the CSS is unchanged when none is set. If a fallback chain would cost the CSS budget,
  emitting the three properties always (equal to the accent ones) is allowed. Then
  "byte for byte" applies to what the page shows, not to the CSS text.
- **Ruling 283 — the suggestions.** Computed in Python, in OKLCH, from the club
  colour's lightness and chroma:
  - hue + 180° (the complement);
  - hue + 150° and hue + 210° (the split complement);
  - each brought to the club colour's lightness, with chroma clamped into sRGB.

  Logo and cover colours (from the existing in-browser extraction) come first, only
  those at least 30° of hue away from the club colour and with chroma above 0.04 (no
  greys), at most three. The computed ones are rendered by the server into a `data-`
  attribute. The script builds the swatch row the same way as the logo row: buttons
  with `aria-label` "Use %s as the second colour".
- **Ruling 284 — the None button.** A plain button after the text box, "No second
  colour", that empties the field. It is the only way to clear it with the picker
  shown, because a colour input cannot be empty.
- **Ruling 285 — earlier looks.** `EarlierLook.second_colour` (blank default) is
  recorded and restored like the other look fields. The differences line names it
  ("second colour #e07a2e" / "no second colour"). The look's identity (used to decide
  whether a look is new) includes it.
- **Ruling 286 — ready-made styles.** The six styles set no second colour, and choosing
  one clears it. A style is a whole look, and a leftover orange would surprise.
- **Ruling 287 — dark mode.** The dark palette gets its own `second`, computed like its
  `accent` from the same chosen colour. Choosing "always light" needs nothing special.
- **Ruling 288 — the first-steps card.** Its look step does not count the second colour
  (it is optional, and the step is about having a look at all).
- **Ruling 289 — the editor preview.** The preview's CSS is built from the unsaved
  form, including the second colour, like the other look fields. A refused colour shows
  the field error, and the preview keeps the saved one.
- **Ruling 290 — scope.** One field on `Appearance` and on `EarlierLook` (one migration,
  `theming/0010_second_colour`, after round 25's `0009_layout`), the palette fields, the
  CSS properties, the admin field with suggestions and None, and the earlier-look
  support. No change to pictures, emails or icons.

## 4. Tests

- **Model:** normalising, refusing, blank.
- **Palette:** the contrast guarantees for a sample of colours: light, dark, very pale
  (#fff3b0), very dark (#101010), pure yellow, pure blue. Light and dark, plain and
  tinted. `on_second` reaches 4.5:1 on `second`. `second` or `second_edge` reaches 3:1
  against the backgrounds.
- **CSS:**
  - without a second colour, the home and session pages' CSS and HTML are unchanged
    (pin against a snapshot of the custom properties);
  - with one, the date tile and the chosen chip use it, and buttons still use
    `--accent`.
- **Suggestions:** three computed colours for #1f6f5c, each a valid hex, with hues about
  150°, 180° and 210° away, and stable (the same input gives the same output).
- **Admin:** the field, the help, the None button, the data attribute, save and reload,
  preview CSS, earlier look recorded and restored, a ready-made style clearing it.
- **German** for each new text.

## 5. Out of scope

- A second colour in pictures, emails and icons.
- More than two colours, or a free palette editor.
- Using the second colour for the header band or its pattern.
