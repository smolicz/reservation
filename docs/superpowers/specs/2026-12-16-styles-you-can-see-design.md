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

## 6. What was built (Rulings 2550a–2550m)

- **2550a — the data.** `theming/thumbs.py`'s `look_thumb(values)` returns `vars` (the `style`
  attribute), `classes` and `second` (whether to draw the dot). The glow's two properties are
  written only with the glow background, `--thumb-second` only with a second colour; the rest
  always, in 2530's order. It reuses `edge_of`, `second_colour_of`, `normalise_heading` and
  `FONT_STACKS`, so an unknown value falls back exactly as on the pages, and it runs no query.
- **2550b — one font class.** «Aa» is the only lettering drawn, so the picture carries one
  class, for the heading letters as resolved (2523), and none for the text font (the plan listed
  both). Standard, the system font, has none.
- **2550c — the class names** all start with `thumb-` (the admin has classes of its own such as
  `wide`): `thumb-rounded|classic|modern|legible`, `thumb-light`, `thumb-curve|slant|wave`,
  `thumb-outline|bold`, `thumb-glow`. Only the light header has a class (its top line); the
  club-colour band, soft cards, a straight edge and a plain or tinted page are the picture's own.
- **2550d — the band** is 12 px with or without an edge: with one, its lowest 4 px are the tile
  under a 9 px solid top (edge.css's `100% − edge + 1px`), so the card never moves. The light
  band is the palette's white with the 2 px line in `--thumb-line` (2522) and a faint 1 px line
  under it, 8 % black like the site's `--line`, so it shows on the near-white page.
- **2550e — the card's lines are drawn inside it**: outlined `inset 0 0 0 1px` of the text
  colour at 30 % (as on the pages), bold `inset 0 0 0 2px` of the text colour and a 2 px offset
  shadow in `--thumb-line`. A border shrinks the box «Aa», the bar and the dot are placed in; in
  the browser check the bold card's bar met «Aa». The bold card moves «Aa» down and the bar and
  dot down by 1 px for its line.
- **2550f — «Aa» is the stylesheet's** (`::before` content), 13 px bold: the markup holds no
  words, so nothing to translate, find-in-page never matches it and the buttons' text and names
  are as before. The four faces' ink boxes in a 13 px line were measured (system 1.5–12.5 px,
  Nunito 0.5–11.5, Literata 2–13, Figtree 1–12, Atkinson 2–12); Literata is lifted 1 px to keep
  clear of the bar.
- **2550g — the faces** have no `unicode-range` and no `font-style`: only «Aa» is drawn, which
  the latin file holds. Each family keeps a short fallback (`"Literata",Georgia,serif`). Only
  the four latin files load, each when a picture first uses it (checked in the browser).
- **2550h — the glow**: two radial gradients, 70 % × 100 % of the picture, from the top corners
  to transparent over the page colour; as faint as the palette's mixes make it.
- **2550i — forced colours**: the card, the bar and the dot get `outline: 1px solid CanvasText;
  outline-offset: -1px`, lines inside their boxes that move nothing (a border moved «Aa» onto
  the bar). The system drops box-shadows there, so a bold card's line is 1 px; the band loses
  its mask and gets a 1 px line; the light header keeps its top line.
- **2550j — the include** ends without a newline (as `_date_chip.html` does), so a ready-made
  button still reads `…</span>Forest` and the name follows the picture directly.
- **2550k — the rows** carry `thumb` instead of `swatch`, which no template reads any more; an
  earlier look's own `swatch` still decides its hidden colour words and its name. A stored colour
  that is not one now draws the default colour's picture where the dot was empty (2522); its
  hidden colour words stay left out. The dot's `.appearance-swatch` rule left the template; the
  `.appearance-preset{…}` rule is pinned byte for byte.
- **2550l — the queries.** With no style the editor has one query less than with one: the tick
  boxes that remove styles, shown only when there is one, read them again (round 34 pins that
  second read). So the test compares one own style and one earlier look with six of each (the
  same), six of each with the pictures stubbed out (the same), and none with one (one less);
  another counts nine, six and six pictures drawn per page.
- **2550m — the tests that pinned the dot** pin the picture: in `test_two_colour_styles`
  the old six buttons byte for byte with the picture, the two-colour styles' dot and
  `--thumb-second`, and the picture's rule; in `test_own_styles` the whole look's picture, the
  second colour's dot, the colours as the pages read them and the default colour's picture for
  a stored value that is not a colour; in `test_earlier_looks` the picture and its `flex:none`;
  in `test_german_round29` each name after its picture.

## 7. The review (Rulings 2561–2567)

- **2561 — performance.** Wrong: a view-only organiser's editor drew 21 pictures and showed 9,
  and every request drew the nine ready-made pictures again. Changed: `render_change_form`
  builds «Your styles» and «Recently used» only with change permission, the only case in which
  the template shows them (`{% if … and has_change_permission %}`); the nine ready-made
  pictures come from `thumbs.preset_thumbs()`, drawn once per process (2570a, 2570b). The
  styles' dicts are still made per request, so their names stay lazy. Checked: new tests count
  every drawing (`counting()`, which patches `look_thumb` in `theming.admin` and in
  `theming.thumbs`, as the review's probe did): a viewer's editor draws none of the twelve it
  does not show; two more requests draw no ready-made picture again; from a cleared cache, two
  requests draw each ready-made picture once; English, German, English show the same pictures
  under «Forest» and «Wald». The review's probe now prints «drawn 0 shown 9».
- **2562 — dark looks.** Wrong: the light band's underline (`rgb(0 0 0/.08)`) and the soft
  card's shadow were black on the «Always dark» pictures, where `site.css` uses
  `--line: rgb(255 255 255 / .07)` and `--shadow: none` (lines 25–26 and 38–39). Changed:
  `look_thumb()` adds `thumb-dark` when it draws the dark palette; under it the band's line is
  `rgb(255 255 255/.07)` and the soft card has no shadow (2570c). Checked: tests that the class
  comes with «Always dark» only (not «follow the device», «light», nor a stored `on;`), with
  either header, and that the two rules match site.css's values and come before the outlined
  and bold cards' rules. In Chromium the two dark recent looks with a light header compute
  `rgba(255, 255, 255, 0.07) 0px 1px` under the band; the soft one's card has `none`, the
  outlined one keeps its inset line; the dark bold «Dark» keeps its lines and offset shadow;
  every light picture computes as before.
- **2563 — forced colours.** Wrong: Chrome's backplate behind «Aa» covered the card's top
  outline. Changed: in the forced-colours block, `.thumb-card::before{forced-color-adjust:none;
  color:CanvasText}` (the `::before` is what draws «Aa»). Checked: a test pins the rule; in
  Chromium with `forcedColors: 'active'` at 6×, the middle row of the card's top outline over
  «Aa» had 88–107 light device pixels on each of the 20 pictures with the rule undone and 0
  with it, apart from the round corners' curve (3–12 pixels on the five round-cornered cards).
- **2564 — the bold card is cramped.** Wrong: its 2 px lines, the 13 px «Aa» and the 4 px bar
  made 21 px in a 20 px card: «Aa» reached into the top line (by 0.5 px with the system font,
  0.17 px with Nunito) and the bar touched the bottom line. Changed: the bold card is 22 px
  tall, grown upwards, with «Aa» at 2 px; its bar and dot rule is gone (2570d). Checked: a test
  of the rules' arithmetic (top ≥ the line, bar foot above the line, 2 + 13 + 4 + 3 ≤ 22) and
  that the soft card's 20 px, 5 px foot and «Aa» at 0 are unchanged; at deviceScaleFactor 6,
  with the five faces on soft, outlined, bold and flat (2570e) cards, «Aa» in red and the bar
  green: bold now has 0.5–2.33 px between its top line and «Aa» (Literata 1.83) and 1 px
  between the bar and its bottom line, and its «Aa», bar and dot are on the same device pixels
  as the soft card's; soft, flat and outlined are pixel for pixel as before. The outlined card's
  own top line is reported in 2570f.
- **2565 — `color-mix()` without a fallback.** Accepted as is: every browser Django 5.2's admin
  supports has it.
- **2566 — the test comment.** Wrong: `test_each_own_style_and_earlier_look_shows_its_own_picture`
  said «twelve different ones» and asserted six, rightly. Changed: the comment says six, and why
  (the earlier looks differ from the own styles only in text size, which the picture does not
  show).
- **2567 — the cap.** Needed once 2568 gave the outlined card its fix: the sheet is 3,652
  bytes, so the cap and its test rise to 3,800 (2570g).

Sub-rulings:

- **2570a — once per process, on first use.** `preset_thumbs()` is a `functools.cache` without
  arguments, filled by the first editor page, not at import: drawing builds an `Appearance`
  (for `edge_of`), and a module-level drawing would do so whenever `theming.thumbs` is imported,
  and tests could not empty it (`cache_clear()`). One object serves every request, so each
  picture is a read-only `MappingProxyType`; templates and `==` read it as a dict.
- **2570b — a viewer gets neither row, not just neither row's pictures.** The rows' words and the
  earlier looks' query are as unseen as the pictures. The form still reads the styles once for
  its own fields, so a viewer's editor has one query less (the earlier looks) and an
  organiser's the same. `earlier_looks_for_row` and `saved_styles_for_row` are unchanged.
- **2570c — `thumb-dark` only for «Always dark»**, the only mode that draws the dark palette
  (2522). The dark line is `.thumb-dark.thumb-light .thumb-band`, as the light line is the
  light header's only. `.thumb-dark .thumb-card{box-shadow:none}` stands before the outlined
  and bold rules, which draw their lines with box-shadow at the same specificity and so win:
  in the dark an outlined card keeps its line and a bold card its offset shadow, as theme.py's
  `--card-shadow` gives them on the pages.
- **2570d — the bold card grows upwards, by its line.** Height 22 px with the foot still at
  5 px, «Aa» at 2 px, and the bar and dot at every card's 3 px. So «Aa», the bar and the dot
  are at the same place in the picture on every card, and only bold's frame is 2 px taller.
  Inside it: 2 px line, «Aa»'s 13 px line, the 4 px bar, 1 px air, 2 px line. This replaces
  2550e's last sentence (bold moved «Aa», the bar and the dot by 1 px).
- **2570e — «flat» cards** are read as the soft card on a dark picture, which since 2562 has no
  shadow; measured with the others.
- **2570f — the outlined card, measured.** «Aa» reached 0.5 px (the system font, Inter on the
  checking machine) and 0.33 px (Nunito) into its 1 px top line; Literata (0.83 px clear),
  Figtree and Atkinson cleared it; its bar had 2 px above the bottom line. 2564 said to move
  nothing on the other card styles, so it was left for a ruling: 2568 (2570j).
- **2570g — the cap is 3,800 bytes** (2567): 3,590 after 2562–2564, 3,652 with 2568's two
  declarations.
- **2570h — tests changed, and why.** `CLASSES` gains `thumb-dark` (a new class, 2562).
  `test_each_picture_is_drawn_once_per_page` counted 21 drawings through `theming.admin` only;
  the ready-made ones are now drawn in `theming.thumbs` and once per process, so it counts both
  from a cleared cache: 21 on the first page, 12 on the next (2550l's «nine, six and six per
  page» becomes this). `test_the_card_styles` pinned the bold card's old rules (no height,
  «Aa» at 1 px, the bar and dot at 2 px) and the outlined card's old rule (no height); it pins
  the new ones. `test_the_sheet_is_within_its_cap` checks 3,800 (2567). No other test changed.
- **2570i — no new words.** No msgid added or changed; locale/ untouched.
- **2570j — Ruling 2568: the outlined card gets bold's fix**, by its 1 px line: 21 px tall,
  grown upwards, «Aa» at 1 px; pinned in `test_the_card_styles` and in
  `test_a_lined_card_has_room_inside_its_lines` (bold's room test, now for both). At 6×, «Aa»
  clears the top line by 0.5 px (system font), 0.67 (Nunito), 1.83 (Literata, Figtree) and
  2.33 (Atkinson), the bar has 2 px above the bottom line, «Aa», the bar and the dot are on the
  soft card's device pixels, only the card's top 1 px changed, and soft, flat and bold are pixel
  for pixel as before; axe clean in light and dark admin, forced colours unchanged.
