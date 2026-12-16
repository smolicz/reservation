# Round 24: categories and a filter row — plan

Spec: docs/superpowers/specs/2026-12-16-topics-design.md (Rulings 221–228;
§8 is binding over earlier sections, and "topic" there reads "category").

Global constraints:
- Start from the working branch after round 22 is merged (its migration
  `0008_sessionnote` must exist; ours is `0009_category`).
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do NOT touch `locale/` (the controller adds
  German). English text checks use `HTTP_ACCEPT_LANGUAGE="en"` or
  `translation.override("en")`.
- Keep to the places §8.15 names: rounds 20, 21 and 23 run in parallel.
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — model, admin, copy and demo (§8.1, §8.7–§8.10)

Files: `signups/models.py`, new `signups/migrations/0009_category.py`,
`signups/admin.py`, `signups/demo.py`, new `tests/test_categories.py`,
new `tests/test_categories_admin.py`, `tests/test_copy_session.py`,
`tests/test_demo.py`.

Commit when green.

## Task 2 — home page, labels and styles (§8.2–§8.6, §8.11, §8.12)

Files: new `signups/categories.py`, `signups/views.py` (`upcoming_sessions`
and `home` only), `signups/templates/signups/home.html`, new
`signups/templates/signups/_category_row.html` and `_category_labels.html`,
`signups/templates/signups/session_detail.html` (one include),
`signups/static/signups/site.css` (one block), new
`tests/test_categories_home.py`, `tests/test_preview_home.py`.

Design with care: the row should read as quiet navigation above the list,
not as buttons competing with the cards. Chips: the club's corners, a calm
outline, the chosen one filled in the accent colour with the check. Labels
on cards: smaller and quieter than the status chips.

Then look at it in Chrome (Playwright; `require('playwright')` works,
`chromium.launch()` needs no options): the demo home page (run
`manage.py demo` on a scratch database) with and without a chosen category,
an empty category, light and dark, 375 px and 1280 px, with each header
style. Run axe
(`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`)
on those pages. Fix what looks wrong.

## Report

Commits, tests, screenshot paths, axe results, every new msgid with
context, the migration name, the full-suite result.
