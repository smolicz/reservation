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

## 8. Builder check (read-only) and what it settles

Each point below binds over the sections above where they differ.

1. **CSS budget.** `site.css` is at 17974 of 18000 (`test_friendly_edges_css.py`,
   `test_member_pictures.py`). The round raises both caps by the least step of 500 that
   fits, with a comment. The fallback form `var(--second, var(--accent))` is used. The
   "always emit" alternative in Ruling 282 is struck: it would force the hand-written
   500 page to declare the properties (`test_error_pages.py:174`).
2. **Emission follows the theme, never the palette.**
   - When `Theme.second_colour` is set, both the light block (`:root`) and the dark
     block (`@media (prefers-color-scheme: dark)`) declare all three properties.
   - When it is blank, neither block declares any of them, so each falls back to its
     own `--accent`.
   - "Always light" uses the same rule through `css_for_mode`.
   - Tests: with a second colour, both blocks contain all three. Without one, the CSS
     is byte-identical to today.
3. **Cards.** Round 25's `cards.css` draws an extra ring on the card's date tile. It
   uses `var(--second-edge, var(--accent-edge))`. There is a test with cards and a
   second colour.
4. **Preview.** The editor preview hides the category row (`preview_mode`), so it
   shows the second colour on the date tiles only. That is enough, and the row is not
   added to the preview.
5. **Comparisons.**
   - `_look_changed`, `history._clean` and `Appearance.save` treat the second colour
     separately: compare normalised, with blank equal to blank.
   - `Appearance.save` skips a blank value and refuses an invalid one with
     `{"second_colour": _invalid_colour()}`.
   - `theme_from` ignores an invalid stored value, as for the accent.
6. **Earlier looks.**
   - The label is built in `earlier_looks_for_row` as a special case:
     `pgettext_lazy("earlier look", "second colour %(colour)s")` or
     `pgettext_lazy("earlier look", "no second colour")`. It comes right after the
     colour part, in the field order.
   - `_preset_named` requires an empty second colour.
   - `test_earlier_looks.py::test_every_button_names_each_field_that_differs_in_order`
     and its `BASE` gain the field.
7. **Ruling 288, revised.** `second_colour` sits in `LOOK` right after `accent` (field
   order in the admin and `AppearanceForm.Meta.fields`), but the look-step loop in
   `signups/templatetags/organiser.py` skips it. The step still completes as today
   through an earlier look or a saved appearance in the admin log, which is acceptable.
   `test_pattern_band.py:93` (the pinned `LOOK`) is updated.
8. **Script.**
   - The second colour stays out of the `looks` array, whose pinned strings stay as
     they are.
   - A separate `second` handling adds it to the preview parameters, keeps picker and
     text box in sync, adds the None button and builds the suggestion row.
   - Ready-made style buttons carry `data-second_colour=""` (clearing it). Earlier-look
     buttons carry their own value.
   - The three script caps (12288, in `test_theming.py`, `test_dark_mode_editor.py`
     and `test_earlier_looks.py`) rise together by the least step of 1024 that fits.
9. **Suggestions in the browser, from the live colour (replaces the server-side part
   of Ruling 283).**
   - The script converts sRGB to OKLab to OKLCH and back (Ottosson's matrices) and
     computes the three suggestions from the club colour currently in the field, so they
     follow every change.
   - Gamut: lower the chroma at fixed lightness and hue until the colour is in sRGB.
   - A grey club colour (chroma < 0.04) uses chroma 0.12 for the suggestions, so they
     are never greys.
   - Logo and cover colours come first, at most three. A colour qualifies when its
     chroma is ≥ 0.04 and its circular hue distance from the club colour is ≥ 30°.
   - A computed colour within 20° of hue of a shown logo or cover colour is skipped.
   - The pure functions sit behind the same export guard as round 26
     (`if (typeof module === "object") module.exports = …`). A pytest checks them
     through `node` (skipped when there is no node), replacing the Python suggestion
     test:
     - #1f6f5c gives hues about 150°, 180° and 210° away;
     - the output is valid hex and stable;
     - a grey gives coloured suggestions;
     - a logo colour near the club colour is not offered.
   - The swatch label "Use %s as the second colour" reaches the script in its own
     `data-` attribute, and the help and the None button are server-rendered.
10. **Contrast, made precise (replaces Rulings 281 and 287).** For each palette:
    - **Text on it.** `on_second` is whichever of the palette's text white and ink has
      the higher contrast on the chosen colour.
    - **The colour itself.** If that is below 4.5:1, `second` is nudged away from the
      text colour (towards black for white text, towards white for ink) with
      `step_until`, against `[on_second]`, until it reaches 4.5:1. Otherwise `second`
      is the chosen colour.
    - **The edge.** `second_edge` follows exactly the rule `edge` follows for the
      accent today, applied to `second` with the palette's own backgrounds.
    - **Dark mode.** The same rules, with the dark palette's backgrounds and text. It
      has no extra lightening.
    - **Code shape.**
      - `Palette` gains `second`, `on_second` and `second_edge` with defaults at the end
        (frozen dataclass, positional callers unchanged).
      - `build_palettes(accent, tinted=False, coloured_header=False, second=None)`
        derives the backgrounds from the club colour only.
      - The "made a little darker" message stays about the club colour.
11. **Preview.** `preview_appearance` gets its own branch:
    - key present and blank means none;
    - a valid value is normalised;
    - an invalid value keeps the saved one.
12. **Migration.** `theming/0010_second_colour` adds the field to `Appearance` and
    `EarlierLook` (`default=""`). It is generated after round 25's `0009_layout` is on
    the branch.
13. **German.** New msgids go into a German test file on the working branch
    (`tests/test_german_round27.py`). The builder lists them.

## 9. Final review and what it settles

The final review (palette sweep of 8 club colours × 15 second colours in every
background, header and mode; axe on 48 combinations; keyboard; German) found the
member-facing part correct. Its findings are settled here.

- **Ruling 345 — real suggestions for any club colour (amends 283).** The computed
  suggestions keep the club colour's lightness only between 0.45 and 0.8 and take its
  chroma, but at least 0.1; for a grey, black or white club colour (chroma under 0.04)
  they use fixed hues 50°, 150° and 250° (orange, green, blue) instead of turns from a
  meaningless hue. Duplicates and the club colour itself are dropped. Before this, a
  black club got black, black and black, and a navy club three near-blacks.
- **Ruling 346 — capitals in the earlier-look label.** "Second colour #E07A2E" and "No
  second colour", like the other parts ("Tinted background"). German "Zweite Farbe …" and
  "Keine zweite Farbe".
- **Ruling 347 — German wording.** The app already says "Optional." for optional fields:
  "Zweite Farbe (optional)", and the help "Optional. Wird sparsam eingesetzt: für das
  Datum jedes Anlasses und die gewählte Kategorie. Schaltflächen und Links bleiben in der
  Vereinsfarbe."
- **Ruling 348 — the CSS budget comment** says what happened: round 27 used the room under
  the existing 19000 bytes; it did not raise the cap.
- **Ruling 349 — accepted as designed.** A very dark second colour in dark mode reads as a
  dark tile with its edge ring, because §8.10 does not lighten it; the chosen chip is
  told apart by its check mark and weight. On a long list with a light header the
  second colour is seen more than the club colour; for two places that is acceptable.
  The builder's other nine decisions stand.
