# A paper feel (round 67)

## 1. Why

The page background has three choices: plain, tinted, and the soft glow (round 59). Design
writing for 2026 keeps returning to one idea: flat screens feel cold, and a little texture
(paper grain, a fine noise) makes a page feel made by people. It is a natural fit for a family
club whose programme used to be a sheet on the notice board. Bubble, Fireart and Picsart all
describe it the same way: a subtle grain over the background, built from light CSS or a tiny
asset, not heavy imagery.

This round adds a fourth background, **Paper**: the plain page colour with a fine grain over
it. Cards, the header, the notice and the footer keep their own solid colours, so the grain
sits only in the gaps between them, the way paper shows between things pinned on it.

## 2. Rulings

- **2301 — the choice.** `Appearance.Background.PAPER = "paper"`, label «Paper» with a
  translator comment («a choice of page background: the plain page colour with a fine grain,
  like paper»). It comes after «Soft glow». Migration `theming/0027_background_paper` (after
  round 62's 0026), choices only.
- **2302 — the grain.** Two static SVG tiles, `theming/static/theming/textures/paper.svg`
  (dark specks, for light pages) and `paper-dark.svg` (light specks, for dark pages), each at
  most 1200 bytes: an `feTurbulence` (`fractalNoise`, `stitchTiles="stitch"`) turned by an
  `feColorMatrix` into black (or white) with an alpha that varies from 0 up to a maximum
  `α`, on a 200 × 200 tile. Two files, not one with a media query inside: an SVG used as a
  background follows the device's scheme, not the page's, and «Always dark» and «Always
  light» must get the right one.
- **2303 — how strong (tried in a scratch page at 1× and 2×).** A plain alpha of up to 0.07
  is invisible at 2×; a stretched one reads as paper. The tile's matrix keeps only the
  brighter half of the noise and stretches it: alpha row `s 0 0 0 o`, so alpha is
  `s × R + o`, clamped to 0 below about R = 0.45. Light: `baseFrequency="0.85"`,
  `numOctaves="3"`, `s = 0.3`, `o = -0.135`; dark: the same with `s = 0.26`,
  `o = -0.117`. The most a pixel can be darkened (or lightened) is `s + o`: 0.165 light,
  0.143 dark. Measured on #f6f6f3: the average pixel is about 2.5 % darker, the darkest
  about 13 %. These two numbers live once, as `PAPER_ALPHA = (0.165, 0.143)` in
  `theming/palette.py`, and a test reads `s` and `o` from each SVG and checks that `s + o`
  equals them, so the contrast check (2305) and the picture cannot drift apart. The
  implementer may make the grain finer or calmer after looking at it on the real page, with a
  ruling and the numbers changed in both places.
- **2304 — the CSS.** Like the glow (`GLOW_CSS` in `theming/theme.py`): a `PAPER_CSS`
  string, only on members' pages, `html body{background:var(--grain) 0 0/200px 200px,
  var(--bg)}`, then the plain page where more contrast is asked for, in forced colours and in
  print (the same `@media` rule as the glow). `--grain` is set with the colours: `url(…/paper.svg)`
  in the light palette's block and `url(…/paper-dark.svg)` in the dark one's, so «Follow the
  device», «Always light» and «Always dark» each get the right tile. The URLs come from
  `static()`. Plain, tinted and glow pages stay byte for byte the same.
- **2305 — contrast.** The grain darkens a light page by at most `α` (and lightens a dark one
  by at most `α`). The palette treats paper as plain, and then checks the colours drawn on
  the page background (the text, the muted text, the link, and the 3:1 edges the plain page
  checks) against both the page colour and its extreme under the grain, `mix(bg, black, α)`
  or `mix(bg, white, α)`, stepping a colour by the rule it already follows if it falls short.
  A test sweeps the same grid of club colours as round 59's, light and dark, with and without
  a second colour, and asserts the minimums against both. The implementer reports how many
  grid colours change against plain.
- **2306 — where it shows.** Members' pages only. The organiser area, emails, the printable
  programme, the share picture and the poster stay as for plain (the admin uses the palettes
  without the grain, as it does for the glow).
- **2307 — everywhere a background is chosen.** The look code reads and writes `paper`; the
  shuffle (round 57) may pick it; earlier looks name it (`pgettext_lazy("earlier look",
  "Paper background")` with a translator comment) in `_DIFFERENCES`; the «point at the preview»
  background part (round 65) leads to the same field. Ready-made styles and seasonal looks do
  not change.
- **2308 — the editor.** The preview shows the grain as the page will. No help text change.
- **2309 — no motion, no blend.** The tile scrolls with the page (`background-attachment` as
  today), no `mix-blend-mode`, no `filter` on page elements, no fixed overlay: nothing that
  makes scrolling heavier on an old phone.

## 2b. Builder check (Rulings 2321–2326, folded in; they win over §2 where they differ)

- **2321 — the variable only with paper.** `_colours` gets a `paper: bool` beside `glow`
  and writes `--grain:url(…)` only when it is true, so plain, tinted and glow CSS stay byte
  for byte (`test_second_colour.py:232` pins the default). The URL comes from
  `static("theming/textures/paper.svg")` (or `paper-dark.svg`), as `font_url` already does for
  the fonts. The `Theme` field is `grain: bool`, not «paper»: the glow's comments and tests
  already use «paper» to mean print.
- **2322 — contrast, settled.** Only the link and the edges are stepped today; the text, the
  muted text and the border are constants, and the glow passes by lowering its own strength,
  which paper cannot do. Measured at α 0.165 on the default colour: light muted 3.89:1, light
  link 3.78:1, light border 2.32:1 against the darkest pixel. Ruling: the grain stays as
  tried, the check stays strict (the darkest pixel, as the glow checks its box's corners), and
  `_with_paper(palette, …)`, applied last in `build_palettes` like `_with_glow`, steps the
  link, the muted text, the text, the border and both edges with `step_until(colour, towards,
  [card, bg, extreme], minimum)`: TEXT_MIN for text, muted and link, UI_MIN for the border and
  the edges. `extreme = mix(BLACK, bg, α)` (light) or `mix(WHITE, bg, α)` (dark): `mix(a, b,
  amount)` takes `amount` of `a`. So every paper page has a slightly darker muted text and
  border than plain (light muted about #4d595f, border about #6a7478); the ruling's
  «how many grid colours change» is «all of them» for those two, and the report gives the
  link's count. The organiser area keeps the unstepped palettes: `admin_palettes` is built
  `if glow or paper`.
- **2323 — where the value must be known.** The model and migration 0027 (choices only, in
  the style of 0024, depending on round 62's 0026); `_DIFFERENCES` gets «Paper background»
  with a translator comment. The look code takes its choices from the model and writes names,
  and both scripts read the form's options: no JS file changes.
- **2324 — tests that move.** `test_soft_glow.py:681/683` (values and labels, now four);
  `test_look_mix.py:173` (the set of backgrounds, and each one's share now about a quarter:
  bounds 0.18–0.32). Stay as they are: `test_second_colour.py:232/272`, the glow and plain
  pins in `test_soft_glow.py`, `GLOW_CSS == GLOW_RULE + COMFORT_RULE`. The sweep copies
  round 59's grid and its `short_of_the_box` helper.
- **2325 — the rule.** `PAPER_CSS = "html body{background:var(--grain) 0 0/200px 200px,var(--bg)}"
  + COMFORT_RULE`, through a `_paper` property beside `_glow`, in `css`, `page_css` and
  `css_for_mode` only with `text=True` (the programme and the poster have none).
- **2326 — small things.** The SVG matrix numbers are written with a leading zero
  (`0.3 0 0 0 -0.135`) so a plain regex reads them; the tiles go in
  `theming/static/theming/textures/`. The implementer writes no German assertions:
  the main session adds «Papier» and «Papierhintergrund» with their tests.

## 3. Out of scope

- Grain on cards or the header band.
- A choice of grain strength.
- Other textures (linen, cardboard).

## 4. Tests (outline)

- the model choice, label and translator comment; the migration.
- the two SVGs: within 1200 bytes each, an `feTurbulence` with `stitchTiles="stitch"`, black
  or white specks, the maximum alpha as ruled.
- the theme: `PAPER_CSS` only with paper; `--grain` in both palettes' blocks with the right
  file; plain, tinted and glow pages unchanged (hash before and after); the admin has no grain.
- the palette sweep (2305).
- look code round trip with paper; shuffle can pick it; earlier look words.
- browser (main session): 390 px light and dark, «Always dark», German; axe clean; a
  screenshot at device scale 2 to judge the grain.

## 5. German

Ruling 2360: the background's fourth choice «Paper» → «Papier», and an earlier look's label
«Paper background» (context «earlier look») → «Papierhintergrund», as «Hintergrund mit
sanftem Leuchten» before it. Proven red first in `tests/test_german_round67.py` (the select,
the model's word and an earlier look's label read English on a German page before the
catalogue had them).

## 6. What was built (Rulings 2350a–2350l)

**Files.** `theming/models.py` (`Appearance.Background.PAPER`); `theming/migrations/0027_background_paper.py`
(new, choices only, after `0026_cover_tint`); `theming/admin.py` (`_DIFFERENCES`);
`theming/static/theming/textures/paper.svg` (350 bytes) and `paper-dark.svg` (351 bytes), new;
`theming/palette.py` (`PAPER_ALPHA`, `_with_paper`, `build_palettes(…, paper=False)`);
`theming/theme.py` (`COMFORT_RULE`, `PAPER_CSS`, `grain_url`, `_colours(…, paper=False)`,
`Theme.grain`, `Theme._paper`, `theme_from`); `tests/test_paper.py` (new, 328 tests);
`tests/test_soft_glow.py` and `tests/test_look_mix.py` re-pinned (Ruling 2324). site.css,
appearance-admin.js, look-mix.js, look-code.js, `look_code.py`, the forms, the templates, the
emails, the pictures and the locale are unchanged. Two new English msgids: «Paper» and, in the
context «earlier look», «Paper background», each with a note for translators.

**Tests** (`tests/test_paper.py`). The choice, its label, note and place; the migration; the
editor's select and saving it; «Paper background» and its note; an earlier look's label; the look
code round trip. The tiles: exactly two, at most 1,200 bytes, only `svg`, `filter`,
`feTurbulence`, `feColorMatrix` and `rect`, no style, link, script, entity or opacity; stitched
fractal noise at 0.85 with three octaves over the whole tile; black or white specks; `s + o`
read from each file equals `PAPER_ALPHA`, the threshold `-o/s` is 0.45, and the tried numbers;
WhiteNoise serves them as `image/svg+xml`. The palettes: every 8-bit alpha up to the most lies
between the page and the extreme; the sweep of round 59's colours (its 216-colour grid, the
ready-made styles, black, white, yellow, green and 24 pairs with a second colour) and of the
17-step grid of 4,096, light and dark, with round 59's `short_of_the_box` turned into
`short_of_the_grain`; the rule each colour follows; the rest of the palette kept, with and
without the coloured header; `adjusted`; the default colour and Alpine pinned; the counts below;
plain, tinted and glow palettes as before. The CSS: plain, tinted and glow CSS of
test_card_style's five looks pinned by hash before the round; `PAPER_CSS`; `Theme.grain`;
`theme_from`'s palettes and the organiser's; `--grain` only with paper; «Follow the device»,
«Always light» and «Always dark»; the previews' CSS and the print documents'; the members' pages,
the editor's previews and a previewed look on a phone; the poster and the programme; the
organiser area pinned by hash and equal to plain's; emails; no picture, email or manifest code
names the grain; site.css knows nothing of it.

- **2350a — the tile follows the page's own colour.** `grain_url(palette)` gives `paper-dark.svg`
  when white stands out more from the palette's page than black does, else `paper.svg`. Paper's
  pages are the plain ones, so it is the light tile in the light palette's block and on paper
  (print), the dark tile in the dark palette's, whatever the device says.
- **2350b — where the variable is declared.** `--grain` comes with `_colours(…, paper=True)` in
  `css`, `page_css` (its print block too, as the glow's variables are; the comfort rule keeps
  print plain) and `css_for_mode(text=True)`. Without `text` (the programme and the poster) it is
  `self.grain and text`, so their pages name neither the rule nor a tile, unlike the glow's
  variables, which are declared there today and stay so.
- **2350c — one comfort rule.** `COMFORT_RULE` is a constant in `theming/theme.py`; `GLOW_CSS` is
  its rule plus `COMFORT_RULE` (byte for byte as before) and `PAPER_CSS` is
  `html body{background:var(--grain) 0 0/200px 200px,var(--bg)}` plus `COMFORT_RULE`.
- **2350d — what is stepped from where.** As `_with_glow`: the link from the club colour, the
  edge from the button colour (the dark palette's link), the second edge from the second colour,
  the text, the muted text and the border from their constants, all against
  `[card, bg, mix(towards, bg, α)]`. A colour that already reads keeps its exact value. The
  buttons, the header and its pattern keep theirs (opaque, above the grain), so in dark the
  button can differ from the link (the default: button #599486, link #7daba0). `adjusted` keeps
  its meaning with paper's link, so the editor's «made a little darker for links» note shows for
  the default colour on paper (light link #1f6f5c → #1b6251). `_with_paper` is cached like
  `_with_glow` and applied after it; `theme_from` never asks for both.
- **2350e — the extreme bounds every pixel.** `mix` rounds per channel; a test walks every 8-bit
  alpha up to `α` and finds each pixel between the page and the extreme.
- **2350f — how many change (Ruling 2305).** Over round 59's grid of 216 club colours, against
  plain: light muted text 216 (#56636a → #4d595f), light border 216 (#7b878c → #6a7478), light
  link 176, light edge and second edge 143 each; dark link 129; the text, and in dark the muted
  text, the border and the edges, in none (the dark muted keeps 5.31:1 and the border 3.33:1 on
  the lightest speck, #34383a). Pinned in `test_how_many_grid_colours_change`.
- **2350g — the grain as tried (Ruling 2303).** Looked at on the real page at 390 px and device
  scale 2, at 1:1, light and dark: a fine, even grain that reads as paper, neither dirt nor
  invisible, and no seam where tiles meet. Measured on the page alone: light 2.3 % darker on
  average, the strongest pixel 14.2 % (35 of 255); dark 2.0 % lighter on average, the strongest
  12.6 %; 64 % of pixels touched. `s`, `o` and `PAPER_ALPHA` are unchanged.
- **2350h — emails, pictures, the poster and the programme.** «As for plain» is read as «no
  grain»: none of them draws it or names a tile. They read the theme's palettes as they do with
  the glow, so a paper club's emails use paper's (slightly darker) muted text and link; only the
  organiser area uses the unstepped palettes (`admin_palettes`, built `if glow or paper`).
- **2350i — one more re-pin.** test_soft_glow's editor test lists the select's options as well as
  the values and labels Ruling 2324 names, so it was re-pinned with them (four options).
- **2350j — round 65.** «Point at the preview» is not on this branch yet (only its spec); its
  background part names the field, not a value, so paper needs nothing there.
- **2350k — the browser check** (own server, a copy of the demo database, paper, 390 × 844,
  device scale 2): home and session pages light and dark in English and German, and «Always dark»
  on a light device, show the right tile (`paper.svg` light, `paper-dark.svg` dark), 200px,
  scrolling; axe finds no violations on any of the twelve; no sideways scroll. Forced colours
  and `prefers-contrast: more` show the plain page; print (from dark and from «Always dark»)
  shows the light page without grain. axe cannot judge contrast over a background picture; the
  palette sweep does that.
- **2350l — this section's number.** §4 and §5 were taken, so what was built is §6.

**Full suite** in the worktree: `8494 passed in 596.25s (0:09:56)`.

## 7. The review (Rulings 2361–2365)

- **2361 — the red button on the grain.** «Deregister» and «Leave the waiting list» are
  outlined buttons whose text is site.css's fixed `--bad` (#a3322b), drawn on the page itself,
  not on a card. The palette sweep checks only palette colours: against the grain's strongest
  pixel the red reads 4.33:1 (6.32:1 on the plain page). Chromium never draws the extreme
  (its darkest pixel gives 4.52:1), but the round's own check is strict. `PAPER_CSS` now gives
  the button the plain page under it, `html body .danger{background:var(--bg)}`, (0,1,2)
  against site.css's (0,1,0), so its hover still wins; in forced colours and «more contrast»
  the page is plain anyway. Measured on the manage page: the button's background is
  rgb(247, 245, 240), the page's colour, and it reads as an ordinary outlined button. A test
  reads the red from site.css and checks both numbers. `--ok` is only ever drawn on its own
  tinted background (checked by the reviewer); nothing else of site.css's fixed colours sits
  on the page as text.
- **2362 — 2350j was wrong.** Round 65 («point at the preview») is in this tree. The two work
  together: in the paper preview the hover box reads «Hintergrund», its outline takes paper's
  link colour (#1b6251) and a click focuses `#id_background` (the reviewer's browser check).
- **2363 — emails, poster, programme and share picture** read `theme.light`/`theme.dark`, so
  on paper they take paper's slightly darker muted text, border, link and edges. Ruling
  2350h's reading stands: «as for plain» means no grain; the colours are darker and still pass,
  and they match the page the family sees. Accepted.
- **2364 — a test that could not fail.** The grain's «every pixel between the page and the
  extreme» test checks only that mixing is monotonic. Its docstring now says so, and the
  measurement it stands for is recorded: Chromium's darkest pixel #d3d1cd and lightest
  #303436 against the limits #cecdc8 and #34383a, at device scales 1 to 3.
- **2365 — the editor wrote a second colour on every load (before this round).** The
  `pageshow` handler of Ruling 1343 looped over every element of the form, including the two
  colour pickers the script adds itself. They have no name and no value in the page as sent,
  so on every load they counted as «moved» and got an `input` event; the second picker shows
  the club colour while there is none, and its handler copied that colour into
  `second_colour`. For a club without a second colour the look code changed by itself,
  «Not saved yet.» showed, and any save stored a second colour nobody chose (and an earlier
  look labelled «Second colour #…»). Reproduced in the browser: the field read #b4462b after a
  plain load. The loop now skips elements without a name first; the field stays empty, and a
  Back after changing the font still brings the changed font and its preview back.
  `appearance-admin.js` is 16,796 bytes; its size cap moves from 16,800 to 17,000 in every test
  that holds one, and its new size and SHA are pinned where the old ones were.
