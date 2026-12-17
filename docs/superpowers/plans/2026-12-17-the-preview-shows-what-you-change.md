# Plan: round 93, the preview shows what you change

Spec: `docs/superpowers/specs/2026-12-17-the-preview-shows-what-you-change-design.md`
(Rulings 4801–4842; §3 binds over §2). Plan file:
`docs/superpowers/plans/2026-12-17-the-preview-shows-what-you-change.md`.

**Built after round 88.** Rounds 85–88 must have landed first; round 85 has (look-mix.js is
8,321 of 8,350). Before task 1, `git log` the files below for rounds 89–92 and re-measure every
cap named here. Each task is test-first; new tests go in `tests/test_preview_shows.py` unless
named.

**Files this round touches that rounds 85–88 also touch:**

- `theming/templates/admin/theming/appearance/change_form.html`: round 85's header note rule;
  round 86's link to the sheet; round 88's `data-heading_style` on saved styles and earlier
  looks;
- `theming/admin.py`: round 85's `_HEADER_LABELS["second"]` and notes; round 86's
  `get_urls`; round 87's `session_tint`; round 88's `_DIFFERENCES`, `_NOT_IN_A_STYLE` and the
  Letters fieldset;
- `theming/static/theming/look-mix.js` (round 85);
- `README.md` and `docs/test-tour.md` (all four);
- the tests `test_earlier_looks.py`, `test_header_edge.py`, `test_look_mix.py`,
  `test_own_styles.py` and `test_editor_sections.py`.

Not touched by 85–88, but touched here: `signups/static/signups/cover.css`,
`theming/static/theming/pick.css`, `tests/test_cover_style.py`,
`tests/test_point_at_the_preview.py`. `appearance-admin.js` and `pick.js` are not changed.

1. **«Try a new look» under «Vorlagen» (4809).**
   - Delete the `before(box)` line in look-mix.js.
   - First change test_look_mix's `test_the_box_follows_the_ready_made_styles_in_the_left_column`
     (Ruling 1323): in Chromium, the box's top comes right after «Zuletzt verwendet» (or
     after the styles when there is no history) and above «Ihr Verein».
   - Pin the new size under the 8,350 cap.
2. **«Zuletzt verwendet» (4810).**
   - In admin.py, add `_EARLIER_ORDER` and the label rule (saved look only, at most three, then
     «und N weitere»); «Schrift: …» for the text font; the colour visible when it is the only
     difference.
   - Tests first in `test_earlier_looks.py`, one per case:
     - a style's name alone;
     - a preset plus at most three;
     - four differences giving three plus «und 1 weitere Einstellung»;
     - only the colour;
     - only the second colour;
     - the heading font spelled once;
     - a look equal to the saved one is still not shown.
   - Then re-pin each older label assertion that names fields the saved look shares (grep `" · "`
     and the label words in `test_earlier_looks.py`, `test_own_styles.py`,
     `test_heading_font.py`, `test_second_colour.py`, `test_german_round16.py` and the rest).
     Each moved test is named in §4.
3. **The large cover (4811).**
   - `cover.css` from 70 to 55, keeping the size.
   - Move test_cover_style's `test_the_large_picture` pin first.
   - Chromium tests:
     - 1280 × 800 gives 440 px, and the first session card's (or the spotlight's) top is in the
       first screen;
     - 1280 × 720 gives 396 px;
     - 390 × 844 gives 234 px;
     - 1920 × 1080 gives 544 px.
   - README, line 695.
4. **The mark's sheet (4806).**
   - Write the `#pick-shown` rules into `pick.css`: shadows, radius, z-index, the fade only under
     `no-preference`, and the forced-colours outline.
   - Test first: test_point_at_the_preview's sheet tests learn the new rules, and its cap moves
     to 1,200.
5. **preview-shows.js, the parts without a page (4802, 4804).**
   - The file with `MAP`, the address diff and the choice of target, exported with
     `module.exports` as look-mix.js does.
   - Node tests first:
     - every row of 4802's table;
     - `mode` left out;
     - `page` changed → top;
     - three keys → top;
     - two keys → the first in table order;
     - a text key shown unmarked;
     - an unmapped key and the same address → keep the place.
   - The cap test: built size rounded up to the next 100, at most 4,500.
6. **preview-shows.js in the editor (4801, 4803–4807).**
   - The `<script>` after pick.js, for viewers too. Django test of its place and of no
     `postMessage` in the file.
   - Chromium tests first, each also checking that the editor's `scrollY` and the preview
     column's `scrollTop` did not move:
     - focus on «Schaltflächen» → the spotlight's button in view and marked in both page
       frames;
     - the colour picker's focus → the button;
     - a change of «Zweite Farbe» → a date tile;
     - «Grosses Bild» on the session page → the page switch presses «Startseite» once and
       shows the cover;
     - a ready-made style → the top;
     - a change of «Bewegung beim Scrollen» → the same place;
     - «Gespeichertes Erscheinungsbild zeigen» pressed → the same place;
     - a click in a preview → mark only, no scroll;
     - typing the club's name → the header, no mark;
     - two marks in a row → one element;
     - reduced motion emulated → instant scrolls and no animation;
     - the email frame never scrolls.
   - The `focusin` name from a row class is tested with the picker button.
7. **«Übersicht» (4808).**
   - The button in the template, after the page-switch group, `hidden`.
   - `.appearance-overview` joins the compare button's two rules.
   - The overview rules go in the first style block. `WIDE_SHA256` must not move; assert it.
   - The toggle and `sessionStorage` in preview-shows.js.
   - Chromium tests first:
     - pressed, each page frame's drawn box is half its laid-out box, and the layout width is
       over 768 px at 1440;
     - the email preview is unchanged;
     - a click in an overview frame focuses its field;
     - following still scrolls the frame;
     - the state survives a reload of the editor in the same tab;
     - a viewer gets the button;
     - axe on the editor, light and dark admin, pressed and not.
8. **Words.**
   - README: the Try placement (line 457), the previews paragraph (following, the overview),
     «Recently used», the cover's 55 %.
   - test-tour: one step for following and one for the overview.
   - `tests/test_german_round93.py` with the three strings of 4812, xfail («German written by
     the main session»).
   - `makemessages` sees every new string (none in an f-string).
9. **What the builder decided.**
   - §4 with Rulings 4860a….
   - The full suite:
     `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
     Every moved test is named.
