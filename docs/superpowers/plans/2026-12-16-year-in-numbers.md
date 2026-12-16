# Round 21: the year in numbers — plan

Spec: docs/superpowers/specs/2026-12-16-year-in-numbers-design.md (Rulings
184–190; §8 is binding over earlier sections).

Global constraints:
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do NOT touch `locale/` (the controller adds
  German). English text checks use `HTTP_ACCEPT_LANGUAGE="en"`.
- No "http" text in templates or static files (a test scans them).
- Round 18 (the programme) is already merged: reuse its
  `may_see_sessions` and put the year link beside its "Print programme"
  paragraph as §8.9 says. Round 19 (copy a session) runs in parallel in
  signups/admin.py (the session form and change form) and `_coming_up.html`
  (`cu-links` only): keep your edits to `get_urls`, the entry-point lines
  and new files.
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — the year in numbers (all rulings)

Files: new `signups/year.py`, `signups/admin.py` (`get_urls`), new
`signups/templates/admin/signups/year.html`,
`signups/templates/admin/signups/_coming_up.html` (the link),
`theming/templates/admin/index.html` (one style line),
`signups/templates/admin/signups/session/change_list.html` (object tool),
new `tests/test_year.py`.

1. URL, permissions, 405, the year rule with its January default (§8.1,
   §8.2).
2. `year_data(year)`: the four queries, the definitions, the families key,
   the months, best five, places taken; the constant query count (§8.3).
3. The page: figures, chart with integer widths and hidden sentences,
   legend, best attended, small print, footnote, year form, print and CSV
   buttons (§8.4, §8.5).
4. Chart colours from the club palette, light and dark, with the 3:1 tests
   for the seven accents (§8.6); the print CSS (§8.7).
5. The CSV (§8.8) and the entry points (§8.9).

Report: commits, suite count, new msgids (exact English, plural forms),
deviations with reasons, and screenshots of the page in the admin's light
and dark themes and of the print preview (PDF page image) on a scratch DB
with sessions spread over a year (stop the server by PID).
