# Plan: round 92, colours that stay alive

Spec: `docs/superpowers/specs/2026-12-17-colours-that-stay-alive-design.md`
(Rulings 4701–4742; §3 binds over §2). Plan file:
`docs/superpowers/plans/2026-12-17-colours-that-stay-alive.md`. Built on top of round 88,
after rounds 85–88 have landed (and after round 91 if it lands first: the two share no file
but tests/test_button_style.py's and test_the_session_page.py's bar tests). Each task
test-first, in `tests/test_colours_that_stay_alive.py` unless named. The prototype
`/tmp/claude-0/s/869182837240/scratchpad/r92/proto.py` (with `sweep.py` and `final_table.py`
beside it) is a working version of 4701–4703 as patches over palette.py; port it, do not
import it.

1. **The dark link (4701).**
   - Tests first: `lift_until` on its own (a colour that reads is returned as is; navy, plum,
     burgundy give 4701's hex; a grey stays grey; the result reads against every background);
     4705's dark-link sweep; the light hash `LIGHT_BEFORE` still passes.
   - palette.py: `lift_until`, a private `_reach(colour, towards, backgrounds, minimum)` that
     picks it for WHITE and `step_until` for BLACK, used for the link in `_dark`,
     `_with_glow` and `_with_paper`. Docstrings name 4701.
   - Re-pin, each with the sweep or the table that proves it: `DARK_REST_BEFORE`, test_paper,
     test_soft_glow's table, test_card_style's `DARK_BOLD` and dark pattern, test_always_dark,
     test_second_colour. Check test_pattern_colour's `mix(dark.link, dark.header, .18)` still
     holds (the prototype says yes: #233735).
2. **The light band (4702).**
   - Tests first: the constants; the four colours' bands and words; amber's new pin; the
     1,486-palette header sweep (words, floor, pattern); a yellow second colour's band on a
     green club (round 85's `test_a_second_colours_band_is_deepened_as_the_club_colours` keeps
     its loop with amber's new pin); `theme_color_dark` is the band.
   - palette.py: `dark_header`, LIGHT_BAND_HUES, LIGHT_BAND_FROM, LIGHT_BAND_LIGHTNESS; `_dark`
     and `_second_header` call it. test_dark_band's sweep and hue tests as 4705 says.
3. **The tint (4703).**
   - Tests first: the table of 4705 (TABLE's dark pairs); the share rule on light pages kept;
     the OKLCH rule (hue within 2° of the accent's where its chroma allows, chroma half the
     accent's or the gamut's limit, lightness steps of .01, hover .04 further); the 672-case
     sweep; the dense sweep of round 84 (Ruling 3950c) rerun and its counts written in §4.
   - palette.py: `button_tint` with BUTTON_TINT_CHROMA, BUTTON_TINT_STEP and
     BUTTON_HOVER_LIGHTNESS; the docstring says 4703. Thumbnails follow through
     `button_tint` (theming/thumbs.py): re-pin `test_on_paper_the_pictures_tint_is_the_pages`.
4. **The bar filled (4704).**
   - Tests first: in Chromium at 390, for each of the four styles, light and dark, the bar's
     computed background is `--accent`, its colour `--on-accent`, its focus ring
     `--on-accent`, its shadow signup-bar.css's; forced colours: ButtonText on ButtonFace with a
     2px line; the main buttons' specificity (0,3,2) unchanged; cap 2100.
   - buttons.css as 4704; test_button_style's `test_the_phone_bar_stays_a_bar`,
     `test_forced_colours_give_the_bar_the_colours_filled_gives_it` and the bar specificity
     assertions become the filled-bar tests; its count of the bar's shadow in signup-bar.css
     stays 1.
5. **Chromium check.** Dark pages at 390 and 1280 for navy, burgundy, yellow and orange, with
   the coloured header and with a yellow second colour's band: the link's, header's and
   tint's computed colours equal the palette's; the header's words and pattern read; the
   bar filled with each style. Screenshots for §4.
6. **Words (4706).** No new strings. README: the dark-mode and button-style paragraphs;
   docs/test-tour.md: a dark-mode step with a navy and a yellow club, and the bar with
   Outlined buttons.
7. **Full suite, then §4** with Rulings 4760a…, listing every re-pinned value and the test
   that proves it.

**Files rounds 85–88 also touch** (rebase on them; do not undo them):
- theming/palette.py: round 85's `_second_header` (this round changes its dark branch only)
  and round 87's `oklab_mix` beside `mix` (left alone).
- theming/theme.py: round 85's `header_of`, round 87's picture filters (they read
  `theme.dark.accent`, so dark pictures take the livelier accent: re-pin any dark hex round 87
  pinned), round 88's heading style. This round does not edit theme.py.
- Round 86's look sheet shows the dark header and accent: its pinned dark values move with
  4701–4702.
- buttons.css: round 88 links headings.css after it and leaves it alone.
- tests/test_button_style.py, test_dark_band.py, test_second_colour.py (round 85), and the
  helpers rounds 85–88 added: extend, do not replace.

**Untouched on purpose:** light palettes, site.css (SHA pin), signup-bar.css, theme.py, the
look, its codes and migrations, appearance-admin.js, look_check.py, emails.
