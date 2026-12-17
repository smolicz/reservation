# Plan: round 91, a list that is a list

Spec: `docs/superpowers/specs/2026-12-17-a-list-that-is-a-list-design.md`
(Rulings 4601–4642; §3 binds over §2). Plan file:
`docs/superpowers/plans/2026-12-17-a-list-that-is-a-list.md`. Built on top of round 88,
after rounds 85–88 have landed. Each task test-first, in
`tests/test_a_list_that_is_a_list.py` unless named. Chromium tests at 390 × 844 and the widths
4608 names, German unless named, with Larger text as `html{font-size:112.5%}` as the earlier
rounds do.

1. **The year on a chip (4603).**
   - Tests: 4608's `chip_date` cases; then move test_dates_on_one_card's
     `test_a_chip_in_another_year_adds_the_year` («Thu 7 Jan 2027» and the New Year 00:30
     case lose the year; «Sat 1 Jan 2028» keeps it) and
     `test_the_chips_under_a_card_name_the_year_when_it_is_another` (the 2030-01-03 chip seen
     on 2029-12-17 has no year; add a date a year away that has it).
   - `chip_date` in signups/templatetags/daywords.py: compare with today's local date plus
     one year (29 February → 1 March); docstring names 4603.
2. **The compact row (4601, 4602, 4607).**
   - Tests first: the sheet's declarations and cap 1000; the link's places (home list with
     and without sessions, picture cards, the preview, session pages with and without «More
     sessions»); `before_round_91` in tests/test_card_style.py and its use in every
     byte-for-byte page test (find them with `grep -l before_round_81 tests/`).
   - `signups/static/signups/rows.css` as 4601; home.html's first `{% if %}` of the scripts
     line gains `{% elif sessions %}`; session_detail.html gains its line after the dates.css
     line.
   - The crop preview: `FRAMES` without `strip`; the `.picture-frame-strip` rule out of
     `admin/signups/session/change_form.html`; test_admin_pictures expects two captions.
3. **The home page's series row (4604).**
   - Tests: 3 and 11 further dates; under way; the overview's ids; the link's address and N;
     test_dates_on_one_card's eight-chip and «+N more» tests become the two-chip tests (keep
     their fixtures).
   - `_more_dates.html`: two chips when there are more than three, then the «Alle» chip with
     class `date-chip date-more`, the spans for the third date on, the reused msgid with its
     Translators comment; the comment block at the top says 4604.
4. **«Weitere Termine» in one row (4605).**
   - Tests: dates.css's new rules, cap 2400 (test_dates_on_one_card.py:639, «2000 until round
     91»); Chromium one-row checks at 320–1280, German and English, both text sizes; open
     shows every date and hides the row.
   - dates.css: the «All N dates» block as 4605.
5. **The fixed bar (4606).**
   - Tests: replace `test_the_bars_sheet_stays_as_it_was` by the declarations and cap 1100;
     extend the SCROLLED measure in test_the_session_page.py with the gap above the form
     (≤ 28 px) and the bar's rectangle; the page's end (footer links above the bar); keep
     `formTopAfter == formTop` (nothing moves), re-worded («the hidden bar takes no room»).
   - signup-bar.css as 4606, with its comment naming 4606.
6. **Chromium sweep (4608).** The row heights at 320, 360, 390, 430, 600 and 1280, both text
   sizes, and with round 88's Large and Capitals headings; no image request for a hidden
   thumb; no sideways scrolling on the home page, a category page, the session page and its
   preview. Record the numbers for §4.
7. **Words (4609).** The Translators comment; the German render test; README («Layout of
   the home page», the bar's paragraph); docs/test-tour.md (home at 390, session page). Run
   makemessages and say in §4 which msgids went unused.
8. **Full suite, then §4** with Rulings 4660a…, listing every re-pinned page with its diff.

**Files rounds 85–88 also touch** (rebase on them; do not undo them):
- home.html: round 87's picture filters at the start of the content block and its
  pic-colours.css link before tint.css on the scripts line. This round edits the same line's
  first `{% if %}` only.
- session_detail.html: round 87's filters at the hero and its link at the end of the scripts
  block. This round adds one line after the dates.css line.
- `_session_row.html`: round 87 keeps it byte for byte; so does this round.
- Round 87's pic-colours.css filters `.session-thumb`: hidden thumbs below 32rem need none.
- Round 88's headings.css sizes `.session-text strong` (Large 1.25rem, Capitals uppercase):
  `display:contents` keeps the selector matching; measure with both.
- tests/test_card_style.py and test_dates_on_one_card.py: the helpers rounds 85–88 added;
  `before_round_91` goes last.
- README.md and docs/test-tour.md: every round.

Rounds 89 and 90, drafted alongside, touch session_detail.html and the chips' partials
(`_session_chips.html`, status.css); rows.css styles `.chips` as a whole and needs no change
for them.

**Untouched on purpose:** site.css (SHA pin), cards.css, `_session_row.html`,
`_date_chip.html`, signup-bar.js, dates.py, the look and its codes, appearance-admin.js.
