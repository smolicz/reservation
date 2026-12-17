# Plan: round 85, a header in the second colour

Spec: `docs/superpowers/specs/2026-12-17-a-header-in-the-second-colour-design.md`
(Rulings 4001–4039; §3 binds over §2). Built on top of round 84. Each task test-first.

1. **The value.** `Appearance.Header.SECOND` («Second colour»), the edge's new help,
   migration `0033_header_second` (next free number). `header_of` in theme.py; `Theme.header`
   effective; `edge_of`; base.html `!= 'light'`. Tests: the effective rule; stored value kept.
2. **The palette.** `build_palettes(..., second_header=False)`; `_second_header()` light;
   `dark_band` for the dark band; glow and paper keep it. Tests: the seven colours of 4030 in
   light and dark (text ≥ 4.5, dark band ≥ 1.5:1 from cards and page), `second_header=True`
   with no second colour equals the club-colour header, round 82's hashes unmoved.
3. **The browser bar and manifest.** `theme_color_light`; `views.py:127`. Tests.
4. **The editor.** The select's option, `_HEADER_LABELS`, `_DIFFERENCES` label, the note of
   4038 (markup and the one inline rule), the pattern note's second-colour variant, the
   thumbnails. Tests: the note's markup and rule; POST of "second" with no second colour
   keeps "second" stored and shows the club colour.
5. **The shuffle.** `look-mix.js` (4025), cap +100; a three-option suite; the frozen
   digest unchanged.
6. **The look-check tip (4031).** Tests for white, #fff3b0 (tip) and gold, light green
   (none).
7. **In Chromium.** Gold and navy second headers with wave edge, notice and a duo cover,
   light and dark, 390 and 1280; the editor's note appearing and going as the second colour
   is cleared and chosen; screenshots at deviceScaleFactor 2.
8. **Words.** README, the test tour step; `tests/test_german_round85.py` xfail («German
   written by the main session»).
9. **What the builder decided.** §4 with Rulings 4050a….
