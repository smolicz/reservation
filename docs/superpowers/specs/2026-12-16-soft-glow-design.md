# Round 59: a soft glow (design spec)

Date: 2026-12-16. Status: decided without questions; every choice is a numbered Ruling.

## 1. Why

The page background today is plain (a warm off-white, or near-black in dark mode) or
tinted (6 % of the club colour, 8 % in dark mode). Soft colour gradients behind content
are one of the looks of 2025–26 (the "aurora" or "mesh" background), and they let a club's
two colours colour the page without a single extra word or picture. They are also a known
accessibility trap: text that passes on one part of a gradient fails on another. The
guidance in the trend write-ups is to check text against the *worst-case* part of the
background, in light and dark mode independently, and to keep core content on solid
areas.

This app already keeps every text colour at 4.5:1 by construction (`palette.py`), and every
session, form and notice sits on a solid card. Round 59 adds a third background, **Soft
glow**: two large, faint radial glows from the top corners of the page — the club colour on
one side, the second colour (or the club colour again) on the other — strong only where
the palette proves every text colour still passes against the strongest point.

Sources: [DesignRush: web design trends 2026](https://www.designrush.com/trends/web-design-trends),
[Webflow: web design trends 2026](https://webflow.com/blog/web-design-trends-2026),
[Hostinger: web design trends 2026](https://www.hostinger.com/uk/tutorials/web-design-trends/).

## 2. Rulings

- **1501 – A third background.** `Appearance.Background` gains `GLOW = "glow"`, label
  "Soft glow". The field, its section (Colours), its place in `LOOK` and the look code's
  format stay: a look code with `glow` is simply one more value (an older site that cannot
  read it says so, as for any unknown value). Migration: the choices change only.
- **1502 – What it is.** The page (`body`) background becomes two radial gradients over
  the plain background colour: one at the top inline-start corner in the *glow-a* colour,
  one at the top inline-end corner in the *glow-b* colour, each an ellipse about
  `70vw × 45rem`, fading to transparent at 70 %. The cards, the header and the notice band
  are unchanged and opaque, so no session, form or notice text ever sits on the glow.
- **1503 – Its colours.** glow-a is the club colour mixed into the plain background, glow-b
  the second colour (or, without one, the club colour) mixed the same way. The mix starts
  at 16 % in light mode and 20 % in dark mode and steps down 1 % at a time until the page's
  own text colours — `text`, `muted` and `link` — keep 4.5:1 against both glow colours and
  the accent-coloured edge keeps 3:1; below 6 % there is no glow and the palette is plain's
  (the pattern's rule of round 23, `PATTERN_PERCENTS`, turned on the page). The palette's
  link is then stepped against the glows too, as it is against `bg` and `card` today.
- **1504 – Text on the page itself.** The headings and words that sit straight on the page
  background ("Upcoming sessions", the month headings, the category row, the footer) are
  exactly those 1503 checks: `text`, `muted`, `link`. A test walks every ready-made style ×
  light/dark × glow and asserts the ratios against both glows.
- **1505 – In the CSS.** The palette carries `glow_a` and `glow_b` (empty for plain and
  tinted, and when 1503 finds none). `theme.py` declares `--glow-a`/`--glow-b` with the
  palette's colours and adds one `body` rule only when the look's background is glow, inside
  the page CSS it already writes (not `site.css`, which is full and hash-pinned). Both
  palettes (light and dark) carry their own glows, so "follow the device" switches them
  with the scheme like every other colour.
- **1506 – Comfort settings.** Under `prefers-contrast: more` and `forced-colors: active`
  the body falls back to the plain background colour. No motion: the glow never moves.
- **1507 – Emails and print.** Emails keep the plain background (mail clients render
  gradients unevenly). Print draws no backgrounds, as today.
- **1508 – The organiser area.** `/admin/` keeps its own look (`own_theme`), unaffected.
- **1509 – The editor.** "Soft glow" appears in the Background select automatically; the
  previews show it. Round 57's mixer draws from the select's options, so it can draw it too.
- **1510 – The tinted background stays as it is.** Plain and tinted palettes are
  byte-identical to today; every existing palette test and page hash stays.

## 3. Words

| English | German |
|---|---|
| Soft glow | Sanftes Leuchten |

## 4. Tests

The choice and migration; palettes for glow with the 1503 loop (strength steps, floor,
ratios), unchanged plain and tinted palettes; the CSS only for glow, in the page CSS, with
both schemes and the comfort fallbacks; emails plain; the look code reads and writes glow;
the German; a browser check of the home page in glow at 390 and 1280, light and dark,
with a few ready-made styles, axe, and the computed contrast of the page's own text against
the rendered pixels at the glow's strongest point.

## 5. Builder check (Rulings 1521–1536)

A read-only check of this draft against the code, with experiments on every ready-made
colour, found the following; each is settled here and overrides §2 where they differ.

- **1521 – What sits on the page.** Directly on `body`: the headings (`text`), the hints,
  month headings and category labels (`muted`), plain links, the calendar link and "way on"
  links (`link`), the category chips' text (`text`) and outlines (`border`, 3:1), the chips'
  hover outline and the focus ring (`link`, 3:1). The header, notice band, footer, cards,
  date tiles, the active chip, the cover and the spotlight are opaque. (The footer is not on
  the page background: §1 was wrong.)
- **1522 – The loop checks only the fixed text colours (replaces 1503's list).** Including
  the *unstepped* link in the strength loop leaves most ready-made styles with no glow at all
  (their link sits at about 4.5:1 on the plain background already). So: the strength steps
  down from 16 % (light) and 14 % (dark) by 1 % until `text` and `muted` keep 4.5:1 against
  both glow colours; below 6 % there is no glow. Measured: text and muted pass at 14–16 %
  light and at 14 % dark for every ready-made colour and for black, white, yellow and green.
- **1523 – Then the stepped colours are stepped against the glows too.** With a glow,
  `link` (4.5:1), `border`, `edge` and `second_edge` (3:1) are stepped with `step_until`
  against `[bg, card, glow_a, glow_b]` instead of `[bg, card]` — the same rule they follow
  today, with two more backgrounds. The header and its pattern keep the colours they have
  without a glow (the header is opaque and sits above it); `adjusted` keeps today's meaning.
- **1524 – Structure, so plain and tinted are byte-identical.** `Palette` gains `glow_a: str
  = ""` and `glow_b: str = ""` after `second_edge`. `build_palettes(..., glow=False)` and a
  new `_with_glow(palette, accent, second, base, towards)` applied last, only for glow;
  `_light` and `_dark` are not touched. A test pins, for every ready-made style and black and
  white, that `build_palettes` without glow equals its value before this round, and the
  existing CSS and page hashes for plain and tinted looks stay green (they pin those bytes).
- **1525 – The variables.** `_colours()` declares `--glow-a` and `--glow-b` only when the
  palette has a glow, so every emitter (`:root`, the dark media block, `css_for_mode`, print)
  carries them and plain/tinted bytes are unchanged. A scheme whose loop found no glow
  declares `transparent` for both, so the body rule still works.
- **1526 – The rule beats site.css.** The theme's inline `<style>` comes *before* site.css,
  whose `body { background: var(--bg) }` would win a same-specificity rule. The rule is
  `html body { background: radial-gradient(min(70vw, 60rem) 45rem at 0 0, var(--glow-a),
  transparent 70%) no-repeat, radial-gradient(min(70vw, 60rem) 45rem at 100% 0,
  var(--glow-b), transparent 70%) no-repeat, var(--bg) }` — left and right, which suits
  both languages; sizes are radii. On `body`, so it scrolls with the page and the canvas
  beyond (overscroll) stays plain.
- **1527 – Comfort and paper.** `@media (prefers-contrast: more), (forced-colors: active),
  print { html body { background: var(--bg) } }`.
- **1528 – Where the rule is written.** In the page CSS *and* in `css_for_mode(text=True)`,
  which the editor's previews use (else 1509's promise fails); never in the poster's or the
  programme's CSS, which are print documents. The look-preview cookie path (round 54) uses
  the page CSS, so a previewed glow shows.
- **1529 – Never in emails, the manifest, the link card or the share picture.** They read
  `palette.bg`, which stays the plain colour; a test pins that none of them reads `glow_a`
  or `glow_b`.
- **1530 – Earlier looks' labels.** `_DIFFERENCES["background"]` in `theming/admin.py` has
  labels for plain and tinted only; it gains `glow` with msgctxt "earlier look", English
  "Background with a soft glow", German «Hintergrund mit sanftem Leuchten».
- **1531 – The migration** is the next free number after round 58's `0023` (an `AlterField`
  on the choices only; three tests run `makemigrations --check`).
- **1532 – Dark cards.** In dark mode the glow can be lighter than a card; cards always
  carry their 1 px line (`--card-line`/`--line`), so they stay outlined. The browser check
  looks at it.
- **1533 – The strongest visible point.** The corner is under the opaque header, so the
  visible glow is a little weaker than the proof assumes (conservative). The browser check
  measures contrast at the strongest *visible* point, just below the header.
- **1534 – No glow preset.** No ready-made style uses it; round 57's mixer may draw it.
- **1535 – German.** "Soft glow" «Sanftes Leuchten» (adjective and noun, like «Leicht
  getönt»); the earlier-look label of 1530.
- **1536 – Order of rounds.** This round is built after round 58 has landed, for the
  migration chain.

## 6. What was built (Rulings 1540a–1540g)

- **Where it is:**
  - `theming/palette.py`: `Palette.glow_a`/`glow_b` after `second_edge`;
    `GLOW_LIGHT_PERCENTS`, `GLOW_DARK_PERCENTS`; `_shades` (replaced by `_box` in Ruling
    1542) and `_with_glow` (cached);
    `build_palettes(..., glow=False)`, the glow applied last. `_light`, `_dark` and
    `_with_second` are untouched.
  - `theming/models.py`: `Appearance.Background.GLOW` "Soft glow" (migration `theming`
    0024, `AlterField` on the choices only).
  - `theming/theme.py`: `GLOW_CSS` (the rule of 1526 and the fallback of 1527);
    `_colours(palette, second, glow)`; `Theme.glow` and `Theme.admin_palettes` after
    `month_overview`; the rule in `css` (so in the page CSS) and in
    `css_for_mode(text=True)`; `theme_from` builds the glow palettes.
  - `theming/admin.py`: `_DIFFERENCES["background"]["glow"]`, «Background with a soft
    glow» (msgctxt "earlier look").
  - `signups/static/signups/site.css`, the editor's scripts and the templates are
    unchanged: the select and round 57's mixer take the new option from the model.
  - README (the Background, Font and Corners item) and `docs/test-tour.md` (step 5 of the
    look, after the second colour).
- **Tests:** `tests/test_soft_glow.py`, 36 test functions (1362 cases): the pin of 1524
  (52 literal palette pairs taken before the change), the strength loop, the ratios over
  every shade, the shades themselves, the measured strengths, the floor, the choice and
  migration, the CSS in each mode and emitter, the pages, the previews, a look previewed on
  a phone, the poster and the programme, the organiser area, emails and the manifest, the
  look code and an earlier look's label. Re-pinned by Ruling 1524: the palette's last
  fields in `test_second_colour.py`. Re-pinned by Rulings 1509 and 1534: the mixer's
  background in `test_look_mix.py` (a third each of plain, tinted and glow, drawn evenly
  from the select's options as before; the test's name says so now). The CSS and page
  hashes for plain and tinted looks (`test_card_style.py`, `test_motion.py`,
  `test_cover_style.py`'s site.css) are untouched and green.
- **The browser check** (Chromium, a check server with the demo, the sample cover
  removed so that the page shows below the header): Forest, Sunshine, Alpine (with
  picture cards and the dots pattern) and black, each with Soft glow; always light seen on
  a dark device, always dark on a light one, follow the device on both; 390 × 844 and
  1280 × 900: 32 home pages.
  - In all 32: axe (WCAG 2.0/2.1 A and AA, 2.2 AA, best practice) finds no violation (it
    leaves 7 to 8 contrast checks over the gradient incomplete, which the pixels below
    answer); nothing scrolls sideways; the headings, month headings, chips and chip
    outlines use `--text`, `--muted` and `--border`; under `prefers-contrast: more`,
    `forced-colors: active` and print emulation the body has no background image.
  - The pixels: each page was shot again with every element hidden, leaving the body's
    background alone, and every pixel's colour compared. Just below the header (the
    strongest visible glow, 1533) at the left and right edges, and over everything below
    the header: text at least 12.10:1, muted 4.70:1, link 4.70:1, chip outlines 3.12:1.
    Over the whole page, including the full-strength corner under the header: text
    11.58:1, muted 4.53:1 (black, light), link 4.56:1 (Forest, light), outlines 3.00003:1
    (black, light, exactly at its glow `#dedcd8`).
  - Dark mode: the cards keep their 1 px line over the glow (1532).
  - The editor: with Forest plain, choosing «Soft glow» in the select reloads both home
    previews with the glow (`--glow-a` `#d4e0d8` light, `#142322` dark).

- **Ruling 1540a — glow-b is the second colour as chosen.** The palette nudges a second
  colour that neither white nor ink reads on (`_with_second`) for the date tiles' text; the
  glow carries no text, so glow-b mixes the club's own second colour (normalised), not the
  nudged one. Both glows share one strength, the first that `text` and `muted` keep 4.5:1
  against on both.
- **Ruling 1540b — `adjusted` with a glow.** "Today's meaning" (1523) is read as the
  meaning, not the value: the club colour was changed for the buttons or the links. With a
  glow it is worked out again with the glow's link, so the editor's note "Your colour was
  made a little darker for links" also shows when only the glow made the link darker.
- **Ruling 1540c — every colour has a glow; black's is 10 %.** 1522's measurement holds
  except for black in light mode: the muted text keeps 4.5:1 only from 10 % down (Forest,
  Lake, Sunshine, Coral, Meadow, Harbour, white, yellow and green 16 %; Berry 15 %; Slate
  and Alpine 14 %; dark mode 14 % for all). Black is the darkest mix a light glow can be,
  and white the lightest a dark one can be, so with today's fixed text colours no colour
  falls to the 6 % floor; a test shows the floor with a fainter muted colour.
- **Ruling 1540d — `_with_glow`'s signature.** It takes the strengths to try as a sixth
  argument (`GLOW_LIGHT_PERCENTS = range(16, 5, -1)`, `GLOW_DARK_PERCENTS = range(14, 5,
  -1)`, beside `PATTERN_PERCENTS`), and `build_palettes` passes each palette's own `bg` as
  the base, which for a glow look is the plain page colour.
- **Ruling 1540e — the organiser area keeps the plain look's colours.** The glow steps the
  families' link for some colours (Forest's light link `#1f6f5c` becomes `#1e6d5a`), and
  `admin_css` builds the organiser area's header, buttons and links from the palette's link.
  So that `/admin/` is unaffected (1508), `Theme` carries `admin_palettes`, the palettes
  without the glow, for a glow look only (else `None`), and `admin_css` uses them. Emails,
  the link card, the share picture and the icons keep reading the palette as the pages have
  it: they read only its plain `bg` as a background (1529), and their links and edges are
  the families' own.
- **Ruling 1540f — every colour the glow draws, not only its strongest.** 1523 steps the
  colours against `glow_a` and `glow_b`, and 1533 takes a weaker glow to be safer. For a
  pale, very bright colour it is not: when the green channel rises from the page towards the
  glow while red falls, a shade in between is darker than both ends (sRGB's gamma). With
  1523 as written, `#ccffff`'s light link has 4.5:1 on the page and the glow and 4.49:1 on
  the shade `#f5f5f0`; `#ddffcc`'s and `#eeff77`'s edges fall to 2.997:1. So the strength
  loop and the stepping use every exact mix between each glow and the page (`_shades`: the
  mixes `round(t × glow + (1 − t) × page)` at and between the points where a channel's
  rounding changes) in place of the two glows. *Corrected by Ruling 1542:* this took a
  browser to draw exactly those mixes, and it does not. Chromium dithers gradients, moving
  pixels by 1 per channel around the exact mix, so a drawn pixel can be darker than every
  exact mix, and a colour stepped against the mixes can fall just short on it (`#ddffcc`'s
  link, 4.487:1). The list was every exact mix, not every colour drawn; 1542 steps against
  the corners of the glow's box instead. This changes no ready-made colour, none of the colours
  pinned before the round, and 3 of the 4096 colours of a 17-step grid (those three). The
  text and the muted text never dip on an exact mix. `_with_glow` is cached (`lru_cache`,
  64 entries), since a page builds its theme per request: about 4.4 ms for a glow look
  uncached, 0.24 ms cached, as for plain.
- **Ruling 1540g — when the variables are declared.** 1525 says both "only when the palette
  has a glow" and "a scheme whose loop found no glow declares `transparent`". Read together:
  `_colours(palette, second, glow)` declares `--glow-a` and `--glow-b` whenever the look's
  background is glow (`Theme.glow`), with `transparent` for a scheme without one, so the
  dark block always replaces the light block's glows. Every emitter carries them, the
  poster's and the programme's `css_for_mode` too (1525); only the rule is left out there
  (1528).

## German (Ruling 1541)

- **Ruling 1541 — the words in German.** The choice reads «Sanftes Leuchten» beside
  «Schlicht» and «Leicht getönt»: a noun phrase like the others' adjectives would read
  stiffly («Sanft leuchtend»), and «Leuchten» says what the page does without naming a
  technique. An earlier look's label says «Hintergrund mit sanftem Leuchten», beside
  «Hintergrund leicht getönt». `tests/test_german_round59.py` pins both, and the model's
  label, and was red before the catalogue had them.

## Code review (Ruling 1542)

- **The finding.** Ruling 1540f took a browser to draw exactly `round(t × glow + (1 − t) ×
  page)` per channel, so `_shades` listed every colour a gradient draws and the link, the
  lines and the edges were stepped until they reached 4.5:1 or 3:1 on all of them. Chromium
  dithers gradients: pixels sit 1 above or below the exact mix in a channel, while staying in
  the box between the glow and the page. For pale, bright colours whose channels move in
  opposite directions, some pixels are darker than every exact mix, and a stepped colour falls
  just short there: `#ddffcc`'s light link `#66755e` has 4.487:1 on the pixel `#f5f5ed` just
  below the header of the home page (light, cover removed, at 390 and 1280 wide), and
  `#aaff66`'s link `#527a31` 4.497:1 on `#edf6dd`. On bare gradients the review found the
  edges of `#aaffaa`, `#bbff00`–`#bbff55` and `#eeff66`, the links of `#eeff77`, `#eeff88`,
  `#99ffaa` and `#66ffee`, and `#ff0022`'s muted text (under the header only). Across a
  17-step grid of 4096 colours it counted 101 that fall short somewhere, 13 of them in the
  visible area. No ready-made style was affected.
- **Ruling 1542 — the glow's box, not only its line.** The strength loop and the stepping
  judge against the two corners of each glow's box: per channel the minimum, and the
  maximum, of the glow and the page. Every pixel a browser draws, dithered or not, lies in the
  box, and luminance rises with each channel, so the corners are the box's darkest and
  lightest colours. A colour that keeps its ratio against both keeps it for any dithering
  that stays in the box. Only colours whose channels move in opposite directions are
  stepped further.
- **The fix.** `theming/palette.py`: `_box(glow, base)` gives the two corners; `_with_glow`
  judges `text` and `muted` against the corners of both glows' boxes in the strength loop.
  It steps `link` (4.5:1) and `border`, `edge` and `second_edge` (3:1) against the card and
  those corners. Nothing else changes: the header, its pattern, the buttons, the page, the
  cards and the plain and tinted palettes are untouched, and `_with_glow` stays cached.
- **Ruling 1542a — the corners alone; `_shades` goes.** Every exact mix lies in its box, so
  the shades add nothing once the corners are checked. A colour whose luminance lies between
  the corners' would need the box to span at least 3 × 3 = 9:1 between them to keep even
  3:1 against both, and no glow's box spans more than 1.502:1 (the 17-step grid, light and
  dark). So a colour that passes both corners is darker or lighter than the whole box, and
  passes every colour in it. Checked: stepping against the shades and the corners together
  gives the same palettes as the corners alone for all 4096 colours of the grid. The page
  and the glows lie in their boxes too, so the backgrounds are the card and the corners.
  Nothing else in the code used `_shades`; the tests make the exact mixes themselves where
  they need them.
- **Ruling 1542b — a box for each glow, not one for both.** "Each glow and the page colour"
  is read as two boxes, glow-a's and glow-b's. One box spanning both glows and the page
  would take, for a two-colour look, corners that no pixel has (one glow's red with the
  other's green). It would change Alpine (light glows `#d9dee2`/`#f2d9d3` to
  `#dde1e4`/`#f3ddd7`, dark link `#6b8ab3` to `#708eb5`) and Harbour's light glows. The two
  glows do not meet: each fades out at 70 % of a radius of at most 70vw, so it reaches at
  most 49 % of the viewport's width from its own side. The exception is a classic
  (non-overlay) scrollbar in a window narrower than about 50 scrollbar widths (750 px for
  15 px). There a strip in the middle shows both glows, together under 6 % opaque, a few
  steps per channel from the page colour at most. The boxes do not cover that strip, and it
  is left as it is: phones have overlay scrollbars, and the browser checks here have none.
- **Ruling 1542c — what "unchanged" covers; pure green's edge moves.** The plain and tinted
  palettes pinned before round 59 (1524's pin, and the pins of the palette tests) are
  untouched, since the box only changes glow palettes. With a glow, all nine ready-made
  styles keep every colour, with and without the coloured header, and so do black, white and
  yellow. The one pinned colour that 1542 changes is pure green `#00ff00`: its light `edge`
  and `second_edge` go from `#009e00` to `#009900`. `#009e00` has 2.98:1 on the box's dark
  corner `#cff5ca` (the glow's red and blue with the page's green). In practice no pixel is
  that dark, but 1542 rules on the corner, so it moves. The glow palettes of these 13
  colours were pinned before the change (`GLOW_BEFORE`, 26 pairs), with this one difference
  listed beside them.
- **What changed on the grid.** 179 of the 4096 colours of the 17-step grid (171 light
  palettes, 8 dark): light edges (and second edges) 99, links 57, borders 31. In 15 light
  palettes the glow is one step weaker, because `muted` falls short on a corner at the old
  strength; `#ff0022` goes from 14 % to 13 %, and its edge and border become slightly
  lighter with it. 8 dark links change, and one of those palettes (`#ee00ee`) now counts as
  adjusted. Under the review's own dither model (each exact mix, 1 up or down per channel,
  kept in the box), the review's script finds 113 shortfalls in 108 grid colours on the code
  before this ruling (the review counted 101 colours), and none after.
- **Time.** `build_palettes` with a glow, measured again before and after the change on one
  machine (the best of 7 runs of 200 calls; 1540f gave 4.4 ms uncached and 0.24 ms cached).
  Uncached went from 3.0 to 0.40 ms (Forest), 7.0 to 0.54 ms (Alpine), 8.0 to 0.67 ms
  (black) and 3.4 to 0.89 ms (`#ddffcc`). Cached stays at 0.16, 0.21, 0.23 and 0.35 ms, the
  same as each colour's plain palettes. The cache is kept: a page builds its theme per
  request.
- **Tests** (`tests/test_soft_glow.py`, now 40 functions, 1420 cases). `readable` and the
  stepping test use the boxes' corners. The two tests that pinned the exact mixes now say
  what is true: every exact mix, and every pixel 1 up or down per channel from one that stays
  in the box, lies between the corners' luminances; and a pixel can be darker than both
  ends and than every exact mix (`#ccffff`'s shade `#f5f5f0`, and `#ddffcc`'s `#f5f5ed`
  with the old link's 4.487:1). New tests:
  - each colour the review found reaches 4.5:1 (text, muted, link) and 3:1 (border, edges)
    against both corners of each glow's box, light and dark, and on the pixels the review
    named;
  - every colour of the 17-step grid does the same, and lies outside its box's range of
    luminance;
  - the glow pin of 1542c.

  Before the change, 70 of these cases failed, all in the glow's palette tests. After it, the
  module and the palette tests pass (2177 cases).
- **The browser check** (Chromium; a check server on its own port and database, the demo
  with the sample cover removed; follow the device, light and dark; 390 × 844 and 1280 ×
  900; the body's background shot alone with every element hidden).
  - The home page for `#ddffcc`, `#aaff66` and `#eeff88`: 12 pages, the header ending at
    81 px.
  - axe finds no violation on any of them. No pixel lies outside its glow's box; on each
    page 7 to 44 of the 20 to 104 colours drawn are no exact mix (dithered).
  - On the same pixels, before and after, light:
    - `#ddffcc`'s link goes from `#66755e`, 4.4874:1 on `#f5f5ed` (y 82), to `#61705a`,
      4.8234:1;
    - `#aaff66`'s link goes from `#527a31`, 4.4967:1 on `#edf6dd`, to `#4e752f`, 4.8158:1;
    - `#eeff88`'s link goes from `#6d753f`, 4.4845:1 on `#f6f5e7` (y 84), to `#69703c`,
      4.8031:1.
  - Below the header, the lowest of all 12 pages: text 11.03:1, muted 5.56:1, link 4.80:1,
    border 3.31:1, edges 3.04:1. Over the whole page, the full-strength corner included:
    10.29, 5.51, 4.79, 3.29 and 3.03.
  - Bare gradients (the glow rule alone on an empty page, the whole viewport) for all 15
    colours above, light and dark, at both widths: 60 shots.
    - Before, with round 59's colours, 28 of the light shots fell short: links
      4.473–4.499:1, edges 2.982–2.996:1. `#ff0022`'s glow is weaker now, so its two light
      shots were taken again with the old 14 % glow `#f8d3d3`. There its muted had
      4.4896:1 on `#f7d3d3`, in the corner under the header only (4.6505:1 from y 82).
    - After, none falls short. Lowest light: muted 4.5546:1, link 4.6644:1, border
      3.0193:1, edges 3.0217:1. Lowest dark: muted 5.51:1, link 4.71:1, border 3.45:1.
