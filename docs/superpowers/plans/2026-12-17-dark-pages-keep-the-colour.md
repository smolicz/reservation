# Plan: dark pages that keep the club's colour (round 82)

Spec: docs/superpowers/specs/2026-12-17-dark-pages-keep-the-colour-design.md (Rulings 3701–3703).
The builder check prototyped all three in /tmp/claude-0/s/869182837240/scratchpad/bc82/copy
(read it: theming/palette.py, theming/theme.py, signups/static/signups/tint.css there, and
bc82/calc.py, calc2.py). Test-first. Own rulings while building: 3750a, 3750b, … at the
spec's end.

## Task 1 — the dark header (3701, 3701a, 3701b)

- theming/palette.py: `import math`; `_oklch(hex)`, `_srgb(L, C, h)` (None outside the gamut),
  `_oklch_colour(L, C, h)` (bisect chroma down into the gamut); `dark_band(accent, bg)`:
  L = min(club L, 0.45), then lowered further by bisection on real hex contrast until
  `contrast(DARK_TEXT, band) >= TEXT_MIN`; grey (C < .02) → C 0; then
  `step_until(band, WHITE, [bg, DARK_CARD], 1.5)` and assert/keep ≥ 1.2 from bg.
  In `_dark` (lines ~172–176) the coloured header becomes `dark_band(accent, bg)`; on_header
  stays `step_until(DARK_TEXT, WHITE, [header])`.
- New tests (tests/test_dark_band.py): exact pins for #b5452b, #f4a300, #1f6f4a, #2a5bd7,
  #7b46b8, #c2185b, #6b6b6b, #000000, #ffffff, #0b7a75 (compute, check by eye that hue holds,
  then pin); over the header-style colour sweep: hue within 3° of the club's where club C ≥
  .02 and new C ≥ .02; L ≤ min(club L, .45) + .005; on_header contrast ≥ 4.5; ≥ 1.2:1 from
  bg; ≥ 1.5:1 from DARK_CARD; grey → C < .01; `_oklch`/`_srgb` round trip within one level.
  The light palettes for the sweep are unchanged (compare against `build_palettes` at the
  base commit computed in the test from a pinned table, or reuse existing light pins).
- Re-pin: tests/test_soft_glow.py BEFORE tables (only coloured-header dark palettes change:
  header, on_header, pattern), tests/test_card_style.py CSS_BEFORE berry and alpine,
  tests/test_motion.py (same), tests/test_paper.py six hashes. Re-pin by regenerating and
  diffing: every changed value must be a dark header/on_header/pattern; nothing light.

## Task 2 — the notice band (3702)

- theming/theme.py: `NOTICE_DARK_CSS = ":root .notice-band{background:var(--card)}"`, a
  `_notice` property (the rule when `self.notice`, else ""), appended in the dark media block
  of `css` after `{self._plate}` and in `css_for_mode` for mode "dark" after the plate.
- tests/test_look_on_a_phone.py:294: the expected Appearance gets the notice `own()` saves.
- New tests: the rule is in `css` and `css_for_mode("dark")` exactly when there is a notice,
  never in `css_for_mode("light")`; a Playwright check on a dark page with a notice and the
  wave edge: the band's computed background equals `--card`, in plain, tinted, glow and paper;
  header vs band ≥ 2.5:1 for rust and blue.

## Task 3 — the duo tint (3703, 3703a, 3703b)

- signups/static/signups/tint.css: in both dark rules (data-mode="dark" and the dark media
  query's `:root:not([data-mode="light"])`) the wrapper gets the off-white ground and
  `filter:brightness(.7)`; a new `::after` rule each with the deep layer. Choose the deep share
  (30–45%) by measuring (Playwright, 1280, dark, the check database copy with a duo cover:
  mean relative luminance of the cover's box ≤ 0.25); write the measured value in your ruling.
- tests/test_cover_tint.py: the cap 1000 → 1400; rewrite
  `test_the_duotone_is_dimmed_whole_in_dark_mode` (~592) for the new declarations; new: the
  exact ground and deep colours in both dark rules; light rules unchanged; the measured
  luminance check in the browser.

## Finish

Screenshots (deviceScaleFactor 2) of the home page dark at 1280 and 390 with rust, amber and
blue headers, a notice and a wave edge, and a duo cover: before/after pairs, into
/tmp/claude-0/s/869182837240/scratchpad/r82/. Run every touched test file plus
tests/test_header_style.py, tests/test_pattern_colour.py, tests/test_always_dark.py,
tests/test_second_colour.py, tests/test_look_thumb.py, tests/test_header_edge.py; then the full
suite once.
