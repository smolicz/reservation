# Styles you can see (round 69)

## 1. Why

The editor offers ready-made styles («Wald», «See», «Beere» …), the club's own styles and the
recently used looks as buttons. Each shows a round dot of its colour (two halves for two
colours) and a name. But a style is more than a colour: it sets the letters, the corners,
the cards and the header too, and today an organiser only learns that by clicking. Theme
galleries in site builders show each theme as a small picture of a page for this reason.

This round turns each button's dot into a small picture of the look: a header band, a card
with the look's corners and card style, «Aa» in its heading font, and the colours where the
page would show them. The buttons keep their names and what they do; the picture is
decoration that a screen reader skips, as the dot is today.

## 2. Rulings

- **2501 — where.** The three rows of style buttons in the editor: «Ready-made styles»,
  «Your styles» and «Recently used». The same picture in all three, from one include,
  `theming/templates/admin/theming/appearance/_look_thumb.html`, given a look (the values the
  button's `data-*` attributes already carry).
- **2502 — the picture.** 64 × 44 px, `aria-hidden="true"`, in place of `.appearance-swatch`:
  - the page: the look's page colour (plain, tinted; the glow as its two corner colours at
    the top, faint; paper as plain) from the look's palette (`build_palettes`, light);
  - a band 12 px high across the top: the club colour when the header is «Club colour», else
    the page colour with a 1 px line under it; with a shape (round 61) its lower edge drawn
    with the same tile as a mask, scaled down;
  - a card 40 × 20 px, at the bottom left, in the card colour, with the look's corner radius
    scaled (square 2 px, soft 4 px, round 8 px) and its card style (soft: a small shadow;
    outlined: 1 px line; bold: 2 px line in the text colour and a 2 px offset shadow in the
    club colour);
  - «Aa» in the look's heading font (or its text font when «Same as the text»), 13 px bold, in
    the text colour, on the card;
  - a 10 × 4 px bar in the club colour under «Aa» (the button), and a 4 px dot in the second
    colour beside it when there is one.
  Colours come from the look's light palette, so the picture shows the readable shades the
  site would use, never raw input.
- **2503 — fonts.** The admin page gets the fonts' `@font-face` rules (latin subset,
  `font-display: swap`) only on the Appearance editor, from the same self-hosted files the
  members' pages use, so «Aa» shows each font. Nothing is downloaded until a picture uses it.
- **2504 — built on the server.** The include writes the colours as custom properties in a
  `style` attribute (`--thumb-bg`, `--thumb-band`, `--thumb-card`, `--thumb-text`,
  `--thumb-accent`, `--thumb-second`, `--thumb-radius`), each a `#rrggbb` from the palette, and
  classes for the font, the header, the card style and the edge. A look whose value is not
  known (an earlier look from an older version) falls back to the default for that field.
- **2505 — the CSS.** A new `theming/static/theming/look-thumb.css` (cap in 2527), loaded only
  on the editor.
  Forced colours: the picture keeps its outlines (borders in `CanvasText`), no backgrounds.
- **2506 — the button.** Its layout stays: picture, then the name (and for an earlier look,
  its date). Its height may grow to fit the picture; the rows still wrap. The focus ring, the
  pressed look and the click behaviour do not change. The buttons' `data-*` attributes do not
  change (the scripts read them).
- **2507 — the cost.** The palettes for at most nine ready-made styles, six own styles and
  six earlier looks, computed once per page load; no query added (a test counts them).
- **2508 — what stays.** Members' pages: byte for byte. The editor's previews, look code,
  shuffle and every script: unchanged. The visually hidden colour words on earlier looks stay.

## 2b. Builder check (Rulings 2521–2530, folded in; they win over §2 where they differ)

- **2521 — what each picture is of.** Own styles and earlier looks carry all fourteen look
  fields; a ready-made style carries seven (colour, second colour, background, letters,
  heading letters, corners, header), and a click keeps the form's other seven. Its picture is
  of the style's own seven with the defaults for the rest (soft cards, a straight edge): a
  picture of the style, not of the result after a click. No `data-*` is added to any button
  (tests forbid it on the ready-made ones). The picture's data is built in Python beside
  `saved_styles_for_row` / `earlier_looks_for_row` in `theming/admin.py`, as a `thumb` key
  on each row, and as a new list for the ready-made styles (built per request: their labels
  are lazy), from one helper, `look_thumb(values) -> dict`.
- **2522 — colours.** `build_palettes(accent, tinted=, coloured_header=, second=, glow=)` with
  only those keywords (no paper or later keyword: paper is drawn as plain). An accent that is
  not a colour falls back to `DEFAULT_ACCENT`, as `theme_from` does; the second colour goes
  through `second_colour_of`, and «has a second» is decided from it, not from the palette.
  The palette is the light one, or the dark one when the look is «Always dark». From it:
  `bg` (page), `card`, `text`, `accent` (the button colour, readable shade), `second`,
  `header` (the band: the club colour's shade for a coloured header, white for a light one),
  `glow_a` / `glow_b` (empty when no glow passes: then the page colour), and `edge` for the
  light header's 2 px top line (as the site's `accent-edge` line). Spec 2502's «page colour
  with a 1 px line» is replaced by this.
- **2523 — fonts.** Four font files, not five («standard» is the system font): rounded
  (Nunito), classic (Literata), modern (Figtree), legible (Atkinson Hyperlegible Next), latin
  subset only, `font-display: swap`, their weight range, in the picture's own stylesheet with
  paths relative to it. `font_faces_css` and its pinned output do not change. The heading
  letters are `heading_font` unless it is «same» or unknown, then `font`; an unknown font is
  the standard stack.
- **2524 — tests that pin the dot.** About twenty tests pin `.appearance-swatch` and its
  markup (`test_two_colour_styles`, `test_own_styles`, `test_earlier_looks`,
  `test_german_round29`). They are rewritten for the picture, never patched around. What the
  include writes contains no `data-`, no `logo_alone` and not the string
  `class="appearance-preset"` (tests count those in the ready-made section). The rules
  `.appearance-preset{…}` and `.appearance-preset-label{…}` stay exactly as they are.
- **2525 — the edge only with the club-colour header**, as `edge_of()` decides for the pages:
  a light header or an unknown shape draws a straight band.
- **2526 — the edge's mask** reuses `theming/static/theming/edges/{curve,slant,wave}.svg`
  from the stylesheet with relative paths, as `signups/static/signups/edge.css` does: two
  layers (a solid top and the tile), a 4 px edge on the 12 px band, the wave tile at its 4:1
  ratio, inside the same `@supports` as edge.css; in forced colours no mask and a 1 px line.
- **2527 — the stylesheet.** `theming/static/theming/look-thumb.css`, at most 3,600 bytes with
  the four `@font-face` rules, linked in the change form's `extrastyle` only (no other admin
  page). A test pins its cap and that only the editor links it.
- **2528 — forced colours and the dark admin.** In forced colours: no gradient
  (`background-image: none`), no mask, the card and the picture keep their borders, the bar
  and dot show as outlines. The picture has a 1 px border in `var(--body-quiet-color)`, so a
  white card on a light admin and a light page on a dark admin both keep their edge.
  Screenshots in both admin themes.
- **2529 — the hidden colour words** of earlier looks stay where they are, inside the label;
  the picture comes before the label, as the dot did.
- **2530 — safe values.** Every custom property in the `style` attribute is a `#rrggbb` from
  the palette or a number from a table; every class comes from a whitelist (`outline`, not
  «outlined»; corners square/soft/round → 2/4/8 px, unknown → soft). No stored string is
  echoed into a class or a style. The custom properties: `--thumb-bg`, `--thumb-glow-a`,
  `--thumb-glow-b`, `--thumb-band`, `--thumb-line`, `--thumb-card`, `--thumb-text`,
  `--thumb-accent`, `--thumb-second`, `--thumb-radius`. Only someone who may change the
  appearance sees «Your styles» and «Recently used»; a viewer sees the ready-made row only.
- A new test counts the editor's queries with no own styles or earlier looks and with six of
  each: the same number (2507).

## 3. Out of scope

- Hover previews of a style in the page previews (a click already does that, and Back exists).
- Pictures for the seasonal looks' plan list.

## 4. Tests (outline)

- the include renders the custom properties from the palette for a few looks (default; club
  header with curve; outlined; bold; round corners; second colour; tinted; glow); unknown
  values fall back; `aria-hidden`.
- the editor renders one picture per button in each row; the swatch is gone; queries
  unchanged.
- the CSS: within its cap; forced colours rule.
- browser: screenshots of the three rows at 1280 and 390 (the editor at phone width), light
  and dark admin; axe on the editor; keyboard focus on a style button.

## 5. German

Nothing new to translate: the picture holds no words.
