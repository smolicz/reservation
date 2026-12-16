# Plan: round 37, a session in the spotlight

Spec: `docs/superpowers/specs/2026-12-16-spotlight-design.md` (Rulings 454–480; §6
wins over §3 where they differ). Test first in every task; one commit per task.

German is not part of this plan (done afterwards from the extracted msgids). Because
the German catalogue is compiled and German is the default language, every test that
asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the field, the admin, the copy

- `Session.spotlight` (Ruling 454) and migration `signups/migrations/0013_session_spotlight.py`
  (after `0012_category_colour`).
- `signups/admin.py`: the field after the categories box and **New category** (Ruling
  467); `list_filter = ["categories", "spotlight"]`.
- Tests: default off; help text; the form's field order; the changelist filter works;
  the copy add form (`?copy_from=`) has the tick off even when the source has it on.

## Task 2 — choosing the session

- `upcoming_sessions` gains `pic_large_h=F("picture__height")` (Ruling 475).
- New `signups/spotlight.py` with `pick_spotlight(rows, now)` (Rulings 455, 457, 468,
  469).
- `home` calls it after `home_filter`; `theming/admin.py` `home_preview_context` calls it
  on its three rows (Ruling 470). Context keys `spotlight` and `sessions`.
- Unit tests for `pick_spotlight`: none ticked; earliest ticked wins; started, ended or
  cancelled never; first-in-list drops from `rest`, later stays; several ticked take
  turns. View tests for the category filter both ways (Ruling 456).

## Task 3 — the templates

- Move the chips from `home.html` into `signups/_session_chips.html` (Ruling 472); the
  list's HTML stays the same (existing tests must pass unchanged).
- New `signups/_spotlight.html` (Rulings 458, 459, 460, 471, 473, 476, 479) included in
  `home.html` after the category row; guard the two «no sessions» notices (Ruling 469).
- Tests: section, heading and order (h1 → category row → spotlight → months); link name
  and description ids; button span text and `aria-hidden`; full session wording; the
  description truncated at 160 characters; exactly one `pic-<id>` and one `date-<id>`
  per page in both Ruling 457 cases; no `fetchpriority` clash with a cover (Ruling 475);
  an emptied month has no heading; the only session in the spotlight shows no «no
  sessions» notice; the editor's home preview shows the spotlight.

## Task 4 — the style sheet

- New `signups/static/signups/spotlight.css` (Rulings 463, 474, 477, 478, 480), linked
  in `home.html`'s `scripts` block when `spotlight` is set; `cards.css` stays linked
  only for the cards layout.
- Tests: linked only with a spotlight; `site.css` size unchanged (19396 bytes); cap 3000
  bytes; no `http://` or `https://` in it.
- Browser check (Playwright, Chromium is installed): home page at 320, 390, 768 and
  1280px × list and cards layout × standard and larger text × light and dark, with a
  long title (80 characters) and a long place, with and without a picture, with and
  without a pattern: no sideways scroll, the title not clipped, the 50/50 split only in
  cards layout at ≥55rem, button not full width, axe-core 0 violations on the home
  page (axe at `/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`).
  Forced colours (`forcedColors: 'active'`) once: the button and panel stay visible.
  Click the spotlight card and check the session page opens.

## Task 5 — the examples

- `signups/demo.py`: «Lantern crafting» gets `spotlight=True` (Ruling 466).
- Tests: the example lantern is ticked; the example home page shows the spotlight with
  it and also lists it; update `test_home_chip_only_on_examples` to four «Example»
  chips (Ruling 472) and any other example-page test that the spotlight changes, each
  with a one-line reason in the commit.

Finally run the full suite: `DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
