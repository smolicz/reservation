# Round 77: a logo for every background, one edge on a laptop

Two things the tour saw on the families' home page that a club would notice on its first
day: a dark logo disappears on a dark page, and on a laptop the welcome card ends at a
different right edge from everything under it.

## 1. A dark logo stays readable on a dark page (Ruling 3201)

The demo's logo (red disc, dark blue «FV Sonnenberg» on a transparent background) is
readable in the header only where the header gives it a light plate (the club-colour
header). On the dark welcome card («Always dark», or a device in dark mode) and on the dark
band under a light header, the blue words vanish (tour shots 17-glow-dark-zoom.png,
25-alwaysdark-home-laptop.png).

- The builder check finds how the header decides on its plate today (logo colours from
  round 3? a fixed rule per header style?) and what the app knows about a logo: its main
  colours (round 3 swatches), whether it has transparency, how dark it is.
- Rule: wherever a logo with transparency is drawn on a dark surface (dark welcome card,
  dark header band, dark email? no, emails are light only), and the logo itself is mostly
  dark (its main colours' contrast with that surface below 3:1), it sits on the same light
  plate the club-colour header uses. A light logo (white words) on a dark surface gets no
  plate. Decided once on the server from the logo's colours, stored or cached with the
  logo, exposed on the Theme as `logo_needs_plate_on_dark` (name to be set by the check).
- Light pages: unchanged.
- The editor's previews show the same (the dark preview).

## 2. One right edge on a laptop (Ruling 3202)

At 1280 in the cards layout the welcome card is 42rem wide while the spotlight, the month
box and the card grid are 72rem (tour shot 43-home-1280-half.png): the welcome card ends
about 350px short of everything under it. In the list layout the builder check measures
the same.

- The welcome card takes the full width of the column the sections under it use, in both
  layouts; its text keeps a reading measure (about 65 characters a line) inside it, so a
  long welcome does not run 1100px wide. With a logo, the logo stays at the start.
- The beside layout (round 58, Rulings 1427–1445, and round 73's 2070) is a grid of its own
  and already spans the column (3228).
- On a phone nothing changes.

## 3. Picture cards and empty columns (Ruling 3203, declined)

A month with two sessions fills two of the three card columns at 1280, leaving the third
empty. The grid keeps its columns, so cards line up from month to month and a card never
stretches to half the page; the empty column is the grid's rhythm, not a gap.


## 4. The builder check (Rulings 3221–3228)

- **3221 — knowing a dark logo.** The server knows nothing of a logo's colours today (the
  round 3 swatches are drawn in the browser). New `logo_needs_plate_on_dark(data) -> bool`
  in `theming/logo.py`, using the upright, shrunk RGBA image that `theming/icons.py`
  already opens (`_open_logo`, moved or re-exported so logo.py can use it):
  not drawable → False; fewer than about 2% of pixels transparent (alpha < 128) → False
  (it carries its own background; a JPEG always does); else, among the ink pixels
  (alpha ≥ 128), the share whose contrast with the dark card colour (`palette` DARK_CARD)
  is below 3:1; True when that share reaches a threshold calibrated on the demo logo (red
  disc, dark blue words: must come out True) and on a white-on-transparent logo (must come
  out False). A few milliseconds at save time.
- **3222 — stored once.** `Appearance.logo_dark_plate = BooleanField(null=True,
  editable=False)`, migration `theming/0030_logo_dark_plate` with a RunPython step that
  computes it for a logo already saved (null = not known = no plate). Set beside
  `logo_type` when a logo is saved, reset when it is removed. Not in LOOK. A logo chosen
  but not saved shows in the previews (Ruling 3022) without a plate until it is saved:
  accepted, and said in one line of the README's notes on the editor.
- **3223 — on the Theme:** `logo_plate` (a logo and `logo_dark_plate`).
- **3224 — the plate, only where it is dark.** In the theme's generated CSS, only when
  `logo_plate`: inside the dark `@media (prefers-color-scheme: dark)` part of `Theme.css`
  and in `css_for_mode("dark", …)` (so «Always dark» and the editor's dark preview get it),
  `.brand img,.welcome>img{background:#fff;padding:4px;border-radius:min(var(--radius),8px)}`
  (the coloured header's own plate, site.css:88). Never in the light CSS: the programme
  and the poster stay as they are. The child combinator keeps the beside cover's picture
  out. Themes without the flag emit their CSS byte for byte as today (Rulings 1524, 2325).
- **3225 — the help text.** The dark mode help's «(with the light header, your logo then
  sits on a dark band and must read on dark)» is no longer true for a dark logo. It ends
  «… or “Always dark” if the club's look is dark. A dark logo gets a white plate on dark
  pages.» (new msgid; German by the main session). Ruling 545 is amended: with the light
  header, «Always dark» shows a dark logo on its plate.
- **3226 — one edge.** The list layout already spans the column; only cards.css limits the
  welcome card (34rem, then two columns' width from 55rem, Ruling 327). After the 55rem
  block cards.css gains `.welcome,.subscribe{max-width:none}` (the pinned rules stay
  untouched; the later rule wins), so the welcome card and the calendar card end at the
  grid's right edge. Ruling 327 is replaced for both.
- **3227 — a reading measure.** `.welcome>p,.welcome-words{max-width:65ch}` in cards.css
  (≈ 50 bytes; cards.css 3108/3500). The list layout with a wide spotlight (main 64rem)
  keeps an unlimited measure: known, deferred (welcome.css is round 74's).
- **3228 — the beside layout** already spans the column from 48rem (cover.css). Unchanged.

## 5. What was built (Rulings 3250a–3250l)

**Files.** `theming/logo.py` (the logo's opening, moved from icons.py, and
`logo_needs_plate_on_dark`), `theming/icons.py` (imports `open_logo`), `theming/models.py`
(`logo_dark_plate`; the dark mode's help), `theming/migrations/0030_logo_dark_plate.py`,
`theming/forms.py` (set and cleared beside `logo_type`), `theming/theme.py`
(`Theme.logo_plate`, `PLATE_CSS`), `theming/admin.py` (the previews carry the flag),
`signups/static/signups/cards.css` (3278 of 3500 bytes), `README.md` (the dark mode's notes).
Tests: `tests/test_logo_plate.py` (new, 90), `tests/test_picture_cards.py` (two new),
`tests/test_always_dark.py`, `tests/test_dark_mode_editor.py`,
`tests/test_german_round40.py` and `tests/test_german_round10.py` (a comment) (the help). site.css, every script and the locale are
unchanged. One new msgid, the dark mode's help (3250h).

- **3250a — the threshold is half of the ink.** `PLATE_SHARE = 0.5`: the plate when at least
  half of the ink (alpha ≥ 128) reads below 3:1 on `DARK_CARD` (#1b2225), the spec's «mostly
  dark». Measured: the tour's file of the demo logo (400 × 160) is 68 % transparent and loses
  79.4 % of its ink (the red #c41e3a reads at 2.76:1, the blue #143c78 at 1.50:1; the white
  cross is the rest): plate. The tests' drawing of it: 76.0 %, plate. White words on
  transparent: 0 %, none; white words beside a light disc: 0 %, none. Pinned at the edges:
  199 of 10 000 pixels transparent is a background of its own, 200 is judged; alpha 127 is
  transparent, 128 ink; 2 500 of 5 000 ink pixels lost gives the plate, 2 499 none; grey
  #6a6a6a (2.98:1) is lost, #6b6b6b (3.03:1) kept; a little dark ink on a large transparent
  picture is all lost ink: plate. Because the demo's red counts as lost, a red logo alone gets
  the plate too. **Known** (pinned in a test): pixels do not say which ink is words. White
  words beside a larger red disc lose 56 % and get the plate, which then hides the words
  (white on white); black words beside a larger yellow disc lose 20 % and get none. No
  threshold separates these from logos like the demo (a demo with a smaller disc loses
  57.7 %, white words with a green #1f6f5c disc 56–62 %). A later round could count only the
  ink that meets the transparency (the white cross inside the disc does not), or let the
  organiser choose. Time: 1–2 ms for the demo and the tests' logos; random noise with alpha,
  512 × 512 (more than a 300 KB upload holds), 150 ms; once, at save.
- **3250b — every shape is judged.** `open_logo(data, size, *, any_shape=False)`: the icons'
  limit of 3:1 (a sliver at 60 px gets the letter) is theirs, not the plate's, so a wide dark
  wordmark, common in headers, gets its plate (an 8:1 one is tested). The plate opens the logo
  as for a 64 px icon: at most about 256 px a side, by Pillow's `reduce`, which premultiplies
  alpha. Palette PNGs with a transparent entry, grey with alpha and WebP are read; GIF is not a
  logo format (no plate); a picture with no ink at all gets none.
- **3250c — the opening moved.** `open_logo` and its constants (`MAX_LOGO_PIXELS`,
  `MAX_LOGO_ASPECT`, `SHRINK_TO`, `LOGO_FORMATS`, `LOGO_ERRORS`, `ORIENTATIONS`) live in
  logo.py, which imports only `io`, Pillow and `theming.palette` (a test reads its imports),
  so the migration can import it; icons.py imports `open_logo` and draws as before.
- **3250d — stored once.** `AppearanceForm.save`: a new logo sets `logo_dark_plate` from its
  bytes beside `logo_type` (a chosen file still wins over «Remove logo» and brings its own);
  «Remove logo» sets it to None. Migration 0030: `AddField`, `RunPython` (each row with a logo,
  by a queryset `update`, so `updated_at`, the version and every URL with it stay; reverse:
  nothing, the column goes with the field), and the `AlterField` of the dark mode's help
  (3250h), so `makemigrations --check` finds nothing. The tour's database (the demo logo)
  migrates to True; the round 15 check database (no logo) keeps null.
- **3250e — the previews.** `preview_appearance` copies the saved flag, so the editor's dark
  preview (and «Always dark»'s two) show the plate; the email preview, light, does not. When
  round 75's `logo=new` (Ruling 3022) is merged, `preview_appearance` must also set
  `logo_dark_plate=None` for `logo=new`, so a chosen logo previews without the plate as 3222
  says; `logo=none` clears `logo_type` and with it the plate.
- **3250f — where the rule sits.** In `Theme.css` right after the dark `:root{…}` block,
  inside its media block; in `css_for_mode("dark", …)` right after the `:root{…}` block, before
  the text size, the glow, the grain and the fonts, for every `only` and `text`. In
  `css_for_mode("light", …)` never: the programme, the poster and the emails are byte for byte
  the same with and without the flag (tested on the rendered pages). A theme without the flag,
  or without a logo, writes every CSS byte for byte as one without a logo (tested on five looks
  in every dark mode), which the earlier rounds' pins still hold. On paper the dark rules are
  not undone (as with the coloured header's own plate): printed from a dark device, or in
  «Always dark», the logo has a white box on white paper.
- **3250g — measured in Chromium** (computed styles, demo logo): «Always dark» and a device in
  dark mode with the light header: the header's logo and the welcome card's on white, 4 px,
  radius 8 px; the beside cover's picture transparent. The coloured header: in dark the same
  (the header's plate as before, the welcome card's new); in light the header's plate as
  before and none on the welcome card; «Always light» on a dark device: as light. The white
  logo in «Always dark»: no plate. The editor: the light frame none, the dark frame's header
  logo on white. axe (WCAG 2.2 AA) on the home page with the demo logo, a device in dark mode with the
  coloured header at 1280 and «Always dark» with the light header at 1280 and 390: no
  violations (colour contrast over the paper grain is left for review, as before).
- **3250h — the help.** New msgid «Phones and computers set to dark mode get a dark version
  of the pages. Choose “Always light” if your logo or cover picture does not suit a dark page,
  or “Always dark” if the club's look is dark. A dark logo gets a white plate on dark pages.»,
  with the note «Translators: help for the dark mode choice; the quoted words are its choices'
  names. The plate is a small white box behind a dark logo, so it stays readable on a dark
  page.» `test_always_dark.HELP` is the new text and `HELP_0020` the one 0020 shipped;
  `test_german_round40.HELP` expects a proposed German (marked NEEDS GERMAN) and fails until
  the catalogue has the new msgid.
- **3250i — one edge, measured.** cards.css, after the 55rem block: a one-line comment,
  `.welcome, .subscribe { max-width: none; }` and `.welcome > p, .welcome-words { max-width:
  65ch; }`, in the file's spelling (the pinned rules of 327 unchanged). Cards, band cover, at
  1280: the welcome card ended at 805 px, now at 1152 like the spotlight, the month box, the
  grid and the calendar card (which ended at 805 too); at 1440: 885 → 1232, all at 1232. At
  390: every box 16–374, as before. Beside at 1280: the welcome card at 1152 before and after
  (3228); its calendar card 805 → 1152. List at 1280: all at 912 before and after. The logo
  stays at the start (22 px into the card, before and after).
- **3250j — the measure, in characters.** 65ch is 697 px in the standard font; the longest line
  of a long welcome text holds 84 characters, because `ch` is the width of «0», wider than the
  average letter. 3227's 65ch is built as written; «about 65 characters» would be about 52ch.
- **3250k — the README** says, in the dark mode's notes, that a dark logo with a transparent
  background gets the plate on dark pages, a light one not, and that a newly chosen logo shows
  in the previews without it until it is saved; light pages are unchanged.
- **3250l — the suite.** `2 failed, 9035 passed in 888.83s (0:14:48)`. The two wait for the
  help's German: `test_german_round40.py::test_the_choice_and_its_help_in_german` (the whole
  German help, a proposal) and `test_german_round10.py::test_the_choices_and_help_in_german`
  (its first sentence, unchanged in German); both are marked NEEDS GERMAN.

## 6. Code review (Rulings 3260a–3260g)

- **3260a — the outline decides.** Counting the logo's area is wrong both ways for words
  beside an emblem: white words beside a larger red disc got the plate, which hid them;
  black words beside a yellow disc, slate words beside an orange disc and a navy-ringed
  badge got none, and vanished. The plate now depends on the logo's outline: the ink
  (alpha ≥ 128) within 2 px of a transparent pixel at the probe size. A logo gets the plate
  when it shows the page through (as before) and at least half of its outline reads below
  3:1 on the dark card. At 3:1 no colour can fail on both #1b2225 and white, so the plate
  never hides more of the outline than it rescues. The review's table (spec §6 of its
  report, kept in the test) is the expectation: demo, navy words, black words + yellow disc,
  the badge, slate words + orange disc get the plate; white words, white words + red or
  green disc, an outline-less shield and opaque logos do not. The pin of what the share of
  ink cannot tell turns into a pin of what the outline tells.
- **3260b — no new migration.** 0030 uses the live rule and nothing has been deployed
  between rounds 77 and this fix, so a fresh database gets the outline's decision.
- **3260c — screens only.** The plate rule sits in `@media screen{…}` inside the dark parts,
  so a printout from a dark device keeps the logo's size; themes without the flag are byte
  for byte as before.
- **3260d — German.** «Ein dunkles Logo steht auf dunklen Seiten auf einer kleinen weissen
  Fläche.» («Hintergrund» is the name of the Background setting in the same section.)
- **3260e — 52ch.** The welcome text's measure is 52ch (65ch gave 81–94 characters a line;
  52ch gives about 60–75 in every font of the editor).
- **3260f — tests that can fail.** The large-logo test asserts the probe's size; the
  migration test migrates from 0029 to 0030 with the migration executor.
- **3260g — the dead rules stay.** cards.css's 34rem and 55rem rules are pinned by Ruling
  327's tests; no change.
- **3260h — the picture's border is not the page.** The outline is the ink with a transparent
  pixel of the logo's own in the 5 × 5 square around it at the probe size (`PLATE_OUTLINE = 2`,
  `MaxFilter(5)` on the transparency, `ImageChops.darker` with the ink); ink that runs into the
  picture's border is not outline there. A tightly cropped logo's border is the same ink as its
  outline elsewhere (the letters' tops, a disc's four points). Pinned on a 100 × 100 picture,
  transparent above, ink below: its outline is the two rows under the transparency, 200 pixels;
  100 of them dark gives the plate, 98 none; one white row over dark ink, half lost, the plate;
  two white rows, none, however dark the 48 rows under them.
- **3260i — the table, as tested.** `test_what_the_outline_tells` (13 rows) replaces 3250a's
  known limit; slate is #475569 (2.13:1 on the dark card), orange #f97316 (5.75:1), the badge
  and the shields as drawn in the review's scripts. One row more than the review's list: the
  full-colour shield with an 8 px black outline gets the plate (its black edge vanishes on a
  dark page; on the plate the crest looks as drawn). Measured, outline lost / ink lost, the
  ink's share's decision → the outline's: the demo as the tests draw it 100 / 76.0 %, plate →
  plate (the tour's file 100 / 79.4 %, plate → plate); navy words 100 / 100, plate → plate;
  white words 0 / 0, none → none; white words + larger red disc 27.7 / 56.1, plate → none;
  white words + green #1f6f5c disc 27.7 / 56.1, plate → none; black words + larger yellow disc
  72.3 / 20.0, none → plate; the navy-ringed badge with white letters 100 / 49.7, none → plate;
  slate words + orange disc 72.3 / 20.0, none → plate; the shield without outline 0 / 2.3,
  none → none; the shield with a black outline 100 / 17.8, none → plate; opaque PNG and JPEG,
  no transparency, none → none; red words 100 / 100, plate → plate. The other pins of 3250a
  stand (2 % transparent, alpha 127/128, #6a6a6a lost and #6b6b6b kept, a little dark ink on a
  large transparent picture: plate).
- **3260j — time.** Best of five: 4.4–5.0 ms for the table's logos, 0.5–1.1 ms for the opaque
  ones (they stop at the gate); a 4000 × 4000 PNG and WebP 201 and 275 ms, nearly all of it the
  opening (the ink's share: 187 and 262 ms); the review's 511 px gradient 3.7 ms (78 ms: the
  outline has far fewer colours than the ink); random noise with alpha, 511 × 511 (1 MB, more
  than an upload holds), 652 ms (706 ms). Once, at save.
- **3260k — the tests that can fail.** The large-logo test spies on `open_logo`: the probe of a
  4000 × 1600 logo is 267 × 107 (reduced by 15), at most 511 a side; with the reduce taken out
  it fails (4000 × 1600). The direct call of `fill_logo_dark_plate` (four cases) becomes one run
  of the migration executor from 0029 to 0030 (`transaction=True`) over six rows saved by the
  0029 model: the demo (plate), black words + yellow disc (plate; the ink's share said none),
  white words (none), white words + red disc (none; the ink's share said the plate), a broken
  PNG (none) and no logo (null), every `updated_at` unchanged; then back to the leaf.
  `test_the_migration_needs_a_row_no_more` keeps its direct call.
- **3260l — screens only, measured.** `PLATE_CSS` is the same rule inside `@media screen{…}`,
  nested in the dark `@media` block of `Theme.css` and after the `:root{…}` block of
  `css_for_mode("dark", …)`, where it was; a theme without the flag writes no `@media screen`
  (tested). The tests keep the rule as `PLATE_RULE` and the wrapped one as `PLATE`; the new
  `test_the_printed_page_does_not_pad_the_logo` takes every `@media screen` block out of every
  CSS of the five looks in each dark mode and finds no `.brand img`, no `.welcome>img` and no
  padding, and the members' pages' CSS on paper the same with and without the flag. Chromium
  (the page CSS of «Follow the device» and «Always dark», a device in dark and in light mode,
  screen and print): 4 px on white on every dark screen, 0 px and transparent on every print.
  The coloured header's own plate in site.css still applies on paper (print makes the header
  white, so only its 4 px padding shows); site.css is unchanged.
- **3260m — the README** says the outline decides: «a logo with a transparent background whose
  outline is mostly dark (dark words, say) gets … the plate on dark screens …; a logo with a
  light outline does not, nor does a printout».
- **3260n — 52ch.** cards.css stays 3278 of 3500 bytes; the measure's test is pinned to 52ch
  and says why (`ch` is the width of «0»).
- **3260o — the suite.** `1 failed, 9100 passed in 1004.72s (0:16:44)`. The one is
  `test_editor_sections.py::test_the_tick_box_labels_take_the_row`: the editor template's
  pinned hash (`WIDE_SHA256`), which fails the same on the commit this fix starts from (its
  template hashes to 3775c214…); this fix touches neither the template nor the test.
  `test_german_round40.py` passes.
