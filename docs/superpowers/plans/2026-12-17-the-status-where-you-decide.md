# Plan: round 90, the status where you decide

Spec: `docs/superpowers/specs/2026-12-17-the-status-where-you-decide-design.md`
(Rulings 4501–4542; §3 binds over §2). Plan file:
`docs/superpowers/plans/2026-12-17-the-status-where-you-decide.md`. Built on top of round 89,
which must have landed: rounds 85–89 come first. Each task test-first, in
`tests/test_status_where_you_decide.py` unless named.

**What it builds on from round 89 (4509):**
- the full explanation inside `#signup` (4408);
- the sent page's «Warteliste» chip (4402);
- the manage page's «Warteliste · noch nicht bestätigt» chip, calendar condition and confirm
  form (4405, 4406);
- the waiting confirm page's buttons (4409) and test_moment_of_joy's `before_round_89`.

Rebase on round 89's session_detail.html, manage.html, confirm_result.html and
signup_sent.html. Do not undo any of it.

1. **The chip partial and the session page (4501).**
   - Move the availability chain into `_room_chip.html` and include it from
     `_session_chips.html`. First test: home list, home cards and spotlight HTML byte for byte
     (`PAGES_BEFORE` holds with no helper).
   - Then session_detail.html: the `room-chip` paragraph after the facts (open with a
     maximum, and full), and the card's hint turned into the chip (open only).
   - Add `before_round_90` to test_card_style.py and test_dates_on_one_card.py, each
     replacement found exactly once.
   - Tests: each state, the preview, no chip without a maximum or when closed, over or called
     off. The status.css rule.
2. **The bar (4502).**
   - `_capacity.html`'s `is-few` and `is-full`, and the three status.css rules.
   - Tests:
     - the class per state (room has no class, so the bytes are unchanged);
     - the rules in status.css;
     - a contrast test that computes 4502's table from the palette code (16 colours × options,
       light and dark), not from fixed numbers.
3. **The grey tile (4503).**
   - `_session_facts.html`'s `is-off` and the status.css rule.
   - Tests:
     - called off and over get it; open, started-but-not-ended and closed do not;
     - the manage and confirm pages follow;
     - the measured minimums (muted ≥ 4.5, border ≥ 3.0).
   - test_session_over moves.
4. **Icons (4504).**
   - The three SVG files.
   - The replacements of 4504 (`_room_chip.html`, manage.html at the pending and waiting chips
     and the joined notice, confirm_result.html's hero, session_detail.html's over notice,
     signup_sent.html's and manage.html's chips from round 89).
   - Tests:
     - the files' shape;
     - the family rule: every `chip-wait` and `status-waiting` holds `list-numbered.svg`, every
       `status-pending` holds `hourglass.svg`;
     - the allow-list of `clock.svg` includes.
   - test_status_chips, test_more_sessions and test_moment_of_joy (`before_round_90`) move.
     Extend round 89's manage-template test with the icon swap.
5. **The organisers (4505–4506).**
   - `room()` in organiser.py.
   - The coming-up chip and bar class, `session_column`, `places_column` and `_glance` (badges
     with a kind).
   - The tokens and rules in admin-glance.css, `--gl-list` violet, the change list's add link
     first, and the add-link rule.
   - Cap 3400 → 4700 (test_lists_that_fit.py:768). Lines 795 and 802 and `DOT_COLOURS` move.
   - Tests:
     - `room()` at the edges;
     - the badges per state;
     - `INDEX_BEFORE` holds;
     - the tokens equal to status.css and site.css;
     - the add link's position and rule.
   - In Chromium, at 390 and 1280 px, light and dark: the add link's computed background and
     colour are the main button's, and its contrast is ≥ 4.5.
6. **Words and docs (4511).**
   - `tests/test_german_round90.py`: the organiser chips in German.
   - The README lines; the test-tour step (the sessions list's chips and add button, the
     session page's chip and bar, a past session's grey tile).
7. **Full suite, then §4** with Rulings 4560a….

**Files rounds 85–88 also touch:**
- session_detail.html: round 87's picture filters.
- test_card_style.py and test_dates_on_one_card.py: round 87's helpers (chain after them).
- signups/admin.py and theming/admin.py: round 86's look-sheet route and preview. The preview
  context stays as it is; it gains the chip by template only.
- base.html and lines.css: round 88. This round touches neither.
- README.md and docs/test-tour.md.

**Untouched on purpose:** site.css (SHA pin), cards.css, dates.css, buttons.css,
signup-bar.css, lines.css, session-columns.css, appearance-admin.js, the look and its codes,
`_session_row.html`, `_spotlight.html`, the poster, Django's «Zuletzt bearbeitet» (4507).
