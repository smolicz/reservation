# Plan: round 38, a notice from the club

Spec: `docs/superpowers/specs/2026-12-16-club-notice-design.md` (Rulings 481–494 and
506–515; §6 wins over §3 where they differ). Test first in every task; one commit per
task. Built on top of rounds 36 (editor in sections) and 37 (spotlight).

German is not part of this plan. German is the compiled default language, so every test
that asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the fields and the shown/hidden rule

- `Appearance.notice_text` and `notice_until` (Ruling 481), migration
  `theming/migrations/0016_notice.py` (or the next free number).
- `AppearanceForm`: both fields; `clean_notice_text` folds whitespace and enforces 160
  (Rulings 482, 491).
- `Theme.notice` in `theming/theme.py` `theme_from()` (Rulings 483, 506).
- Tests: defaults, help texts, folding, 161 rejected, the date edges (yesterday, today,
  tomorrow, none; freeze the local date in Europe/Zurich near midnight), not in `LOOK`,
  saving a style or restoring an earlier look leaves the notice, Add/Remove examples
  leave it (Ruling 515).

## Task 2 — the band on the members' pages

- `signups/templates/signups/base.html`: the band after `</header>` (Rulings 484, 485,
  508), `inert` in preview mode, `aria-label` translated, the info icon.
- `site.css`: the band's rules (Rulings 486, 509, 510, 511) inside the existing column,
  forced-colours and print rules. Raise the 19400 cap to 19800 in every test that pins
  it (grep `19400` in tests/; Ruling 514); re-measure.
- Tests: shown on home, session, sent, confirm result, manage, privacy, 404, csrf
  failure; not on 500, admin pages, emails, feeds, programme; escaped text; no
  `aria-live` or `role="alert"`; the contrast test (Rulings 510, 512).

## Task 3 — the editor

- The **Notice** fieldset (Ruling 490; after **Your club** in round 36's sections).
- The admin date widget (Ruling 513); the ended line computed in `AppearanceAdmin` from
  a fresh read.
- Live preview: `appearance-admin.js` sends `notice_text` and reloads on input;
  `preview_appearance` reads it and sets `notice_until = None`; the 8000-character
  fallback drops it too (Ruling 507). Update the script pin in
  `tests/test_own_styles.py` (length and SHA-256), with Ruling 507 in the commit.
- Tests: the fieldset and its place; `vDateField` and the calendar script on the page;
  the ended line in English; the preview URL carries the text; the preview shows a
  notice whose date has passed.

## Task 4 — browser check and docs

- Playwright (preinstalled; `require('playwright')`, `chromium.launch()`): a
  160-character notice (and one with an 80-character unbroken word) on home and session
  page at 320, 390 and 1280px, standard and larger text, light and dark, light header
  and club-colour header: no sideways scroll, text aligned with the header's club name,
  band visible; axe-core 0 violations
  (`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`);
  forced colours once; typing in the editor's Notice field updates the home preview.
- README: one sentence on the notice under the Appearance section.

Finally run the full suite: `DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
