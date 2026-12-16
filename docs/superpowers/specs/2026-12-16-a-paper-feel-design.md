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

To be written by the main session after the code lands (Ruling 2360): «Papier»,
«Papierhintergrund».
