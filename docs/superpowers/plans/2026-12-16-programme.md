# Round 18: the programme — plan

Spec: docs/superpowers/specs/2026-12-16-programme-design.md (Rulings
163–170; §8 is binding over earlier sections).

Global constraints:
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do not touch `locale/` (the controller adds
  German). English text checks use `HTTP_ACCEPT_LANGUAGE="en"` with
  `settings.LANGUAGE_CODE = "en"`; the language rule is tested with
  `LANGUAGE_CODE = "de"` under an English browser (German month names come
  from Django's own catalogue, so they need no work here).
- No "http" text in templates or static files (a test scans them).
- Another round runs in parallel in theming/ (fonts, icons, views, urls,
  the appearance admin) and signups/share_picture.py. Do not touch those,
  nor poster.html.
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — the programme (all rulings)

Files: new `signups/programme.py`, `signups/poster.py` (only the
`may_see_sessions` split, §8.1), `signups/admin.py` (`get_urls`), new
`signups/templates/admin/signups/programme.html`,
`signups/templates/admin/signups/_coming_up.html` (the link),
`theming/templates/admin/index.html` (one style rule only),
`signups/templates/admin/signups/session/change_list.html` (object tool),
new `tests/test_programme.py`.

1. Permissions, URL, 405, the language override and `Content-Language`
   (§8.1).
2. The period and the queryset: month arithmetic at year ends, the bounds
   (23:30 on the last day in, 00:30 the next day out, running now in,
   ended earlier today out, cancelled out), one query for 30 sessions,
   grouping (§8.2).
3. The template: structure and headings (Ruling 170), the date block, the
   meta line (fee only when set; another day's end with its weekday),
   example mark, empty period, foot with QR (the SVG encodes exactly
   `SITE_URL + "/"`; the printed address has no scheme), escaping,
   `<title>`, toolbar with `aria-current` (§8.3).
4. Density constants and classes; break rules; the wide-screen preview
   (§8.4). Measure in Chrome (Playwright, `page.pdf` with print media, A4):
   the promise in §8.4 — one page for up to 14 one-line rows across three
   months (compact) and for 8 roomy rows with two-line titles; more rows
   flow onto a second page without a split row or a stranded month heading.
   Tune the start values until that holds; record the measured numbers in
   your report.
5. Entry points (§8.5) and their tests; run test_penalties.py and the
   "Coming up" tests.

Report: commits, suite count, new msgids (exact English, with plural
forms), deviations with reasons, the measured row counts per density, and
screenshots of the programme on screen and as a PDF page image (scratch
server on a scratch DB filled with `manage.py demo` plus generated
sessions; stop it by PID).
