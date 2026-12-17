# Plan: the small things (round 81)

Spec: docs/superpowers/specs/2026-12-17-the-small-things-design.md (Rulings 3601–3608).
Every task is test-first: write the failing test, see it fail, make it pass, commit.
Own rulings for decisions made while building: 3650a, 3650b, …, written at the spec's end.

## Task 1 — cards in a tidy row (3601)

- signups/static/signups/cards.css:7 `.session-cards > li{display:grid}` gains
  `align-content:start`; add
  `@media screen{@supports (grid-template-rows:subgrid){.session-cards{row-gap:0;margin-bottom:-1.25rem}.session-cards>li{grid-row:span 2;grid-template-rows:subgrid;margin-bottom:1.25rem}}}`.
- dates.css: remove `.session-cards > li{grid-template-rows:1fr auto}` (~line 32).
- Tests: tests/test_dates_on_one_card.py:604 (the `1fr auto` pin → not in dates.css; new rules
  in cards.css); tests/test_picture_cards.py:428 cap 3500 → 3700; check :440–:470 declaration
  lists. New: subgrid block inside `@media screen` and `@supports`; a browser test at 1280
  (three cards, one a series with chips): the three cards' heights are equal and no card is
  taller than its own content plus 100px; chips below the series card.

## Task 2 — the month overview on a phone (3602)

- month.css: mask fade in the narrow-row rule; `--fl`/`--fr` set by
  `.month-box:has(.month-nav:not([hidden]) button:last-child:not([aria-disabled])) .months{--fr:2rem}`
  and the `first-child`/`--fl` twin; `.month-box{display:grid}` with arrows and months in
  `grid-area:1/1`, arrows `align-self:start;justify-self:end;z-index:1`, `.hint{grid-row:2}`;
  caption padding while the arrows show; today `box-shadow:inset 0 3px 0 var(--accent-edge)`.
  Use `black` in the gradient (no #hex in month.css). month.js header comment notes the hook.
- Tests: tests/test_month_overview.py :704 cap 2400 → 3200; :887–:891 `.month-box` dict adds
  display; :927–:945 narrow-row dict adds mask-image; :737 today's box-shadow; the var-name
  whitelist adds --fl, --fr. New browser test at 390 (German): the next month's first column
  is in the faded zone, the fade's right end is off when «Next» is aria-disabled; the arrows'
  top equals the caption's top (±2px); today's cell has no 4-sided ring.

## Task 3 — the email's facts, and lines that break well (3603 + 3605)

- New signups/templatetags/typography.py: filter `nobreak` (regexes on the raw text, then
  `conditional_escape`, result marked safe): `" (?=[–—-] )"` → NBSP and
  `"(?<=[^\W\d_]) (?=\d{1,3}\b)"` → NBSP.
- Apply it to titles/places in: _session_row.html:14,:16; _spotlight.html:10,:11;
  session_detail.html:15 (h1); _session_facts.html:8; confirm_result.html:13,:26;
  manage.html:11; signup_sent.html:8; email/_facts.html:3,:8; email/my_signups_body.html:7,:12.
  Not `<title>`, ics, txt emails, data-title.
- email/_facts.html and email/my_signups_body.html: each fact two `<tr>`s (label row
  `padding:6px 0 0;font-size:14px` muted; value row `padding:0 0 6px;font-size:16px`); drop
  `white-space:nowrap` and the label's padding-right. Counts via
  `{% include "signups/_people.html" %}` in HTML; the plain-text bodies (confirm_body.txt,
  moved_up_body.txt, reminder_body.txt) use the same words (check _people.html renders cleanly
  in a txt template; if not, a txt twin).
- New signups/static/signups/lines.css (cap 300): `h1,h2,h3,.session-text strong,.spotlight-title,.title{-webkit-hyphens:manual;hyphens:manual;text-wrap:balance}`,
  linked in base.html right after site.css. Not on the 500 page.
- Tests to update: tests/test_more_sessions.py:320 (`Hall 2` with NBSP);
  tests/test_email_preview.py:60; goldens in tests/test_email_html.py:70,127,145,314,338,366
  and tests/test_waiting_list.py:321 (plain-text counts); head-order tests that index links.
  New: filter unit tests (en dash, em dash, typed hyphen, «Saal 2», «Fest 2026» untouched,
  escaping of `<`, `&`, quotes); card, h1 and email show the NBSP; `<title>` and ics do not;
  no `<style` and no `white-space:nowrap` in the facts; label row before value row; lines.css
  linked once on home, detail and 404, not on 500.

## Task 4 — errors go when fixed (3604)

- New signups/static/signups/errors.js (cap 1000): one delegated `input` listener on
  document; for `[aria-invalid="true"]` remove the attribute, remove `#<id>_error`, drop the
  token from aria-describedby (remove the attribute if empty); for `[data-stepper]` inputs
  remove `#people-error` and its describedby token on both numbers. Link `defer` next to
  steppers.js in session_detail.html:9, manage.html:5 and my_signups.html:5.
- The email field's invalid message: `error_messages={"invalid": _("Enter a valid email
  address.")}` on the forms' email fields (msgid as Django's own; the German goes in our
  catalogue as «Bitte geben Sie eine gültige E-Mail-Adresse ein.» — the main session writes
  the German; do not run makemessages).
- Tests in the Node style of tests/test_failed_signup.py (stand-in DOM), a «loads where the
  form is» test for the three pages, the size cap; a browser test on a failed German sign-up:
  typing in the name clears only the name's error.

## Task 5 — the 500 page (3606)

- signups/templates/500.html:9: `--link:#1f6f5c` → `--link:#1b2327`. Test: the value equals
  the block's own `--text`.

## Task 6 — icons from a wide logo (3607)

- theming/logo.py:12 `MAX_LOGO_ASPECT = 2` (comment); theming/icons.py:37 `ICONS_REVISION`
  1 → 2. tests/test_home_screen.py:865 parametrisation: (600,200) False, (400,200) True,
  (410,200) False, and the tall twins; tests/test_logo_plate.py:155 docstring wording.

## Task 7 — a plain welcome beside the picture (3608)

- cover.css, inside the existing `@media screen and (min-width:48rem)` block:
  `.welcome-beside>p~.cover{min-height:calc((100cqi + 1.25rem)*.28)}`.
- tests/test_cover_style.py:495 cap 1600 → 1700; an assert next to :536; a render test that a
  plain welcome's `<p>` is a direct child of `.welcome-beside` and a headline welcome's is not;
  a browser test at 1280: the plain card is at least 60px lower than before (or its picture's
  ratio is 16:9 ±2%).

## Finish

Run every touched test file plus tests/test_design.py, tests/test_failed_signup.py,
tests/test_email_html.py, tests/test_month_overview.py, tests/test_picture_cards.py,
tests/test_cover_style.py, tests/test_home_screen.py; then the full suite once at the end.
Write own rulings (3650a…) at the spec's end. List every new msgid in the report.
