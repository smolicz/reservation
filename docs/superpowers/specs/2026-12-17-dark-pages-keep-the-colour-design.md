# Round 82: dark pages that keep the club's colour

The critique of round 79 found that dark mode is where looks break: the club colour in the
header turns muddy (rust became #43251e brown, amber an olive-brown), the edge shape runs
into a grey-brown notice band and disappears, and the «Club colours» duo-tint cover is the
brightest, greyest block of the dark page. The builder check (findings 3721–3730) measured
today's colours, prototyped all three changes in a copy and confirmed that light pages stay
pixel-identical.

## 1. The dark header keeps its colour (Ruling 3701)

Today (theming/palette.py `_dark`) the coloured header in dark mode is 30% of the club
colour in the page colour, lifted until it is 1.2:1 from the page: chroma falls to about
0.04–0.08 and lightness to about 0.3, so every colour turns brown-grey.

- The dark header is worked out in OKLCH: the club colour's hue; its chroma as the sRGB gamut
  allows at the new lightness; lightness the lowest of three: the club colour's own, 0.45, and
  the highest at which the header's text (#e7ecea) reads at 4.5:1.
- **The 0.45 cap (3701a).** Without it most dark headers equal the light ones (L about .5), the
  brightest, most saturated block of a dark page. Dark themes calm large coloured areas; 0.45
  keeps the colour plainly the club's (rust stays rust, blue stays blue) while sitting a step
  below the light header.
- A grey club colour (chroma < 0.02) stays grey: no hue is invented.
- **Floor (3701b).** The header stays at least 1.2:1 from the page (as Ruling 2 of the header
  style required) and now also at least 1.5:1 from the card colour, because the notice band
  under it becomes the card colour (3702); a black club colour gives a mid-dark grey.
- The header's text keeps today's rule (it already passes; by construction at least 4.5:1).
- Nothing else follows: dark links, buttons, chips and the second colour have their own
  colours; the email, share picture, link card and icons use the light palette. The meta
  theme colour (always dark) and the look thumbnail read the palette and follow by
  themselves. Light palettes do not change at all.
- The OKLCH conversion (Ottosson's OKLab, the standard sRGB transfer) lives in palette.py,
  which already holds contrast, mix and stepping.

## 2. The notice band does not swallow the edge (Ruling 3702)

- On dark pages the notice band is the card colour (`:root .notice-band{background:var(--card)}`,
  which beats site.css's `.notice-band`), so the header and its edge shape (curve, slant,
  wave) stand 2.6–3:1 from it instead of 1.0–1.7:1. Without an edge the band was as muddy, so
  the rule does not depend on the edge.
- The rule is in the theme's dark CSS only when the club has a notice: a look without a notice
  is byte-for-byte as before. A notice that ends at midnight leaves the rule behind until the
  next save; it styles nothing then.
- site.css and edge.css do not change. Light pages do not change.

## 3. The duo tint on dark pages (Ruling 3703)

Today the «Club colours» cover keeps its pale ground (25% colour in white) on dark pages and
is only dimmed to .85: mean luminance 0.375, the brightest block of the page.

- On dark pages the duo's ground is an off-white with a hint of the club colour
  (`color-mix(in oklab, var(--accent) 10%, #cfccc6)`), its deep layer the club colour in black,
  and the whole cover is dimmed to .7.
- **The deep layer (3703a)** is the club colour at 30–45% in black: the builder picks the highest
  share that keeps the cover's mean luminance at most 0.25 on the check database at 1280 (30%
  gave 0.176), so the club colour shows in the darks as much as the brightness allows.
- **Dimmer than the other pictures (3703b).** The duo is dimmed to .7, not .85 like photos: its
  ground is light by design, and at .85 the off-white would have to be a grey. The aim is the
  reading of the page, not the number: the cover is no brighter than the page's other
  pictures and at most about 0.25 mean luminance.
- tint.css may grow to 1400 bytes. Light pages, «always light» and forced colours are as
  before.

## 4. What the builder decided (Rulings 3750a–3750g)

The ten colours of the builder check, dark header on the plain page (the tinted page gives the
same header for all ten); text is the header's text (#e7ecea for all), card #1b2225, page #121719:

| Club colour | Dark header before | After | OKLCH (L C h) | Text | To the card | To the page |
|---|---|---|---|---|---|---|
| #b5452b rust | #43251e | #97280b | .450 .151 34.5 | 6.70 | 2.02 | 2.26 |
| #f4a300 amber | #564112 | #754b00 | .450 .096 72.6 | 6.36 | 2.12 | 2.38 |
| #1f6f4a green | #163128 | #106541 | .450 .097 159.1 | 5.94 | 2.27 | 2.55 |
| #2a5bd7 blue | #192b52 | #1846c1 | .451 .198 264.1 | 6.55 | 2.06 | 2.31 |
| #7b46b8 violet | #322549 | #6932a3 | .450 .174 302.1 | 6.80 | 1.99 | 2.22 |
| #c2185b raspberry | #47172d | #9f0046 | .451 .181 6.0 | 6.86 | 1.97 | 2.20 |
| #6b6b6b grey | #2d3032 | #555555 | .450 0 – | 6.24 | 2.16 | 2.42 |
| #000000 black | #25282a | #3e3e3e | .364 0 – | 8.96 | 1.51 | 1.69 |
| #ffffff white | #595d5e | #555555 | .450 0 – | 6.24 | 2.16 | 2.42 |
| #0b7a75 teal | #103535 | #00635f | .451 .078 189.9 | 5.96 | 2.27 | 2.54 |

Each hue is within 1.1° of the club colour's; amber, raspberry and teal lose chroma only where
the gamut ends at L .45.

- **3750a – The floor lifts in OKLCH, not towards white.** The plan's
  `step_until(band, WHITE, [bg, DARK_CARD], 1.5)` mixes a dark club colour with white per
  channel, the greying this round removes: over test_header_style's 743 colours, plain and
  tinted, 46 headers turned more than 3° (navy #000020 became grey-violet #3d3d56, 20°, chroma
  .076 → .043). `dark_band` instead raises the lightness, by bisection, to the lowest at which
  the band is 1.5:1 from the cards and the page, in the club colour's hue and chroma: no header
  of the sweep turns more than 2.3°, so the plan's «within 3°» holds on the sweep. It does not
  hold for every colour: just above the grey threshold, at a chroma of about .02, one level of
  rounding turns the hue further, up to 4.5° on the review's 52,722 colours and 5.3° on a 3-step
  grid (#09151b and #e1edf9, chroma .021), where the hue cannot be seen (a difference of about
  .002 in OKLab); a chroma of .03 to .04 turns at most 3.4°, from .04 at most 2.7°
  (Ruling 3752g). Navy #0b2545 gives #243f61 (white: #2d445f), maroon #4a0e0e #682b27 (#633030),
  dark green #013220 #184632 (#1a4636); black a mid-dark grey, #3e3e3e. The floor is the plan's
  1.5:1 from both, which holds the spec's 1.2:1 from the page; 57 of the sweep's colours are
  lifted (Ruling 3752g; the 743 are 738 colours, the five extremes being on the grid too). Below
  the cards' luminance nothing reaches 1.5:1, so the search starts at the band and only goes up.
- **3750b – How it is written and tested.** `_oklch` gives the hue in degrees; `_srgb` returns
  None outside the gamut (a tolerance of .0005 in linear light); `_oklch_colour` bisects the
  chroma down. `dark_band` is cached like the glow and paper palettes (the pages build their
  theme per request). tests/test_dark_band.py pins the ten colours (header, text, pattern, plain
  and tinted) and over the sweep checks: the hue within 3° where the club colour has chroma (at
  most 2.3°; on the 4096-colour 17-step grid two greyish browns, #332222 and #443333, chroma .025,
  turn 3.2° and 3.8° by one level of rounding), the chroma the club colour's unless the gamut
  ends, the lightness at most the club colour's and .45 + .005 or, when lifted, a hundredth lower
  falls short of the floor, the text the page's own at 4.5:1 or more, greys grey, the OKLCH round
  trip within one level. The light palettes, and the dark ones without the header, its text and
  its pattern, are pinned by hash as at the base commit (3008 palettes).
- **3750c – The header stands about 2:1 from the notice band, not 2.6–3:1.** The prototype's
  2.6–3:1 was measured without the 0.45 cap (3701a), whose darker header stands 1.97–2.27:1 from
  the cards for nine of the ten colours, 1.79:1 for the slate ready-made colour (its own colour at L
  .405) and 1.51:1 for black (the floor). Measured in Chromium with the wave edge on the check
  database copy: rust 2.02:1 and blue 2.06:1 from the band in plain, tinted, glow and paper,
  1.00–1.07:1 before; the band's computed background is --card (#1b2225) in all eight. The tests
  ask 2.0:1 for rust and blue.
- **3750d – The rule goes at midnight with the notice.** The notice is decided per call (Ruling
  506) and the rule follows `theme.notice`, so after the notice's last day neither the band nor
  the rule is on the page; nothing waits for the next save. The editor's previews show the notice
  whatever its date (Ruling 507), and the dark preview has the rule with it.
- **3750e – The browser checks are measurements, not suite tests.** The suite has no browser
  (Playwright here is Node's, outside the project); the band's computed colour, the cover's
  luminance and the forced-colour filters were measured with scratch scripts on the check
  database copy and are written here. The suite pins the CSS: where the rule sits, that it is
  there exactly with a notice and only in dark CSS, that site.css's `.notice-band` (0,1,0) is the
  only other rule colouring the band, and tint.css's declarations.
- **3750f – Forced colours keep .85.** The dark rules dim with `brightness(var(--dim, .7))`, and
  the forced-colours block sets `.cover-duo { --dim: .85; }`: there the picture is shown as taken
  and the wrapper's dimming stands for site.css's (Rulings 1850f, 1861), so a dark page in forced
  colours dims it as before. In Chromium, of the twelve cases (auto, always dark, always light ×
  light and dark device × forced colours or not) only the three dark ones without forced colours
  compute differently. tint.css is 1386 of 1400 bytes.
- **3750g – The deep layer is 45 %.** Mean relative luminance of the cover's box, dark, 1280 px,
  the check database copy (rust #b4462b, paper, beside, duo): 30 % 0.178 (the builder check had
  0.176), 35 % 0.182, 40 % 0.189, 45 % 0.196 (50 %, outside the range, 0.201); before 0.376.
  45 % is the highest share of the range, well within 0.25. The page's other pictures on the same
  page: the spotlight's 0.075, the session thumbnails 0.426, 0.083 and 0.427 (mean 0.253), so the
  cover is no brighter than they are; it reads as a dimmed picture, no longer the page's brightest
  block. Light pages are pixel-identical (rust, amber and blue at 1280).

## The code review (Rulings 3752a–3752h)

A read-only code review of 5959004..r82-wt found no bug in the colour maths, the notice
rule or tint.css: over 52,722 colours the floor, the text contrast and the pattern held.
Its findings, ruled:

- **3752a — the card-coloured notice band only under a coloured header (medium).** With the
  light header (the default style) the dark header is the card colour, so the band became
  the header's own colour and read as a second row of it. The rule of 3702 applies only
  when the header is in the club colour; with the light header the dark band keeps its
  tint of the club colour, as before this round. Tests for both headers.
- **3752b — the dark duo ground keeps the second colour (low–medium).** The light ground
  is `var(--second, var(--accent))`; the dark one dropped the second colour, so a two-colour
  duotone turned into one colour on dark pages. The dark ground uses the same fallback.
  tint.css's cap rises to 1450 if the bytes need it (trim first).
- **3752c — the cover's brightness with light club colours (low, recorded).** Mean
  luminance of the cover box on a dark page: rust .196, navy .196, amber .215, yellow .247,
  white .254 — all at or under the «about .25» aim of 3703a. Accepted.
- **3752d — a near-black club colour with a trace of hue keeps that hue (low, accepted).**
  `#000008` gives a slate-blue header and `#101820` a blue-grey one, as 3750a intends for
  navy-like colours; a pure or neutral black stays neutral `#3e3e3e`.
- **3752e — the dark header's bisection on text contrast is tested.** The branch never runs
  at L .45 (the lowest text contrast in the gamut there is 5.82:1); a test runs it with a
  patched lightness so the safety net is known to work.
- **3752f — tests say what they check.** The «never for print» notice test names what it
  checks (not inside the print block; always-dark applies in print, where site.css hides the
  band); the «win» test of tint.css is renamed to what it asserts; the notice test does not
  pin site.css's size (its SHA is pinned elsewhere).
- **3752g — the hue claim.** The spec's «within 3°» holds on the 743-colour sweep; for
  colours with chroma about .02 it reaches 4.5°, where the hue cannot be seen. The ruling
  3750a's text says so, and its count reads 57 lifted colours.
- **3752h — kept as is.** The always-dark rules also apply in print, where the notice band
  is hidden anyway (pre-existing). The notice band's pick label in the dark preview stays
  «Club colour» (it is true of the light page, where the band is tinted).

What the fixes decided (Rulings 3752i–3752n):

- **3752i — tint.css stays within 1400 bytes.** The second colour adds 30 bytes; the opening
  comment now reads «(rounds 62, 82)» instead of «(round 62); on dark pages (round 82)», the
  dark selectors saying where those rules apply. tint.css is 1395 of 1400 bytes (3750f's 1386
  was before 3752b); the cap stays at 1400.
- **3752j — the rule asks `Theme.header == "colour"`.** That is the test the page's template
  and `theme_from`'s palette make, so a stored header that is neither value is drawn as the
  light header and gets no rule. Round 85 (a header in the second colour) makes `Theme.header`
  the effective value and adds "second", a coloured band from `dark_band` too, whose 4034
  counts on the rule: its builder widens the test to `!= "light"` and adds "second" to
  test_notice_band_dark's test_the_rule_follows_the_header.
- **3752k — the pins.** test_look_on_a_phone is as at 5959004 again: round 82 changed its
  expected page CSS only for the rule under the light header (SEEN is the default look in
  another colour and font), and the old line now also checks that the saved notice adds
  nothing to a light-header page. No hash changes: round 82's re-pins in test_soft_glow,
  test_card_style and test_paper are the club-colour header's dark `--header` and `--pattern`,
  without a notice; the page hashes taken with a notice (test_card_style, test_motion,
  test_family_answer_form) blank the `<style>`. test_notice_band_dark's `LOOKS["default"]` is
  now `"colour"` (the default look with the club-colour header), and five light-header looks
  (plain, tinted with a stored edge and a pattern, glow with a second colour and two fonts,
  paper with the larger text and bold cards, the dark logo's plate) check, in the three modes,
  that every CSS the theme writes is byte for byte the one without a notice.
- **3752l — the browser checks of 3752a and 3752b are suite tests.** Since Rulings 3052a and
  3152d the suite runs Node's Playwright where it is installed and skips otherwise
  (`needs_chromium`), unlike 3750e's measurements. test_notice_band_dark runs
  test_organisers_pages_tidy's visits with each visit's colour scheme (a dark device for «auto»,
  a light one for «always dark»); test_cover_tint borrows them. Each compares the computed
  colour with the same browser's drawing of the expected mix from the page's own variables, so
  no colour maths is repeated in Python.
- **3752m — the safety net's test.** 3752e's test patches the cap to .8, where the bisection
  on the text runs for light club colours (amber, sky, yellow, pink, aquamarine, sand and
  white, plain and tinted); another checks that at .45 the text stands at least 5.8:1 from
  every band the gamut allows, so the branch stays unreachable there. With the branch removed
  the fourteen patched cases fail.
- **3752n — the hue figure.** 3752g's 4.5° is the review's 52,722 colours; a 3-step grid
  (636,056 colours) finds 5.3° at a chroma of .021, and 3750a gives both. No test pins the
  low-chroma figure: the sweep's test keeps the plan's 3°, which holds there.
