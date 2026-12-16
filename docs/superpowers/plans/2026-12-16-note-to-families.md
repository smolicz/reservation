# Round 22: a note to the families — plan

Spec: docs/superpowers/specs/2026-12-16-note-to-families-design.md (Rulings
198–205; §8 is binding over earlier sections, and its §4 table replaces the
first one).

Global constraints:
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do NOT touch `locale/` (the controller adds
  German). English text checks use `HTTP_ACCEPT_LANGUAGE="en"`; email checks
  set `settings.LANGUAGE_CODE` explicitly.
- No "http" text in templates or static files (a test scans them).
- Rounds 18, 19, 20 and 21 run in parallel in signups/admin.py, views.py,
  urls.py and admin templates. Follow §8.19 exactly: all logic in
  `signups/notes.py`; in admin.py only the URL entry and one context line;
  in change_form.html only one include line.
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — model, message and service (§8.1, §8.2, §8.8, §8.9, §8.12–§8.15)

Files: `signups/models.py` (SessionNote), new migration, `signups/messages.py`,
`signups/templates/signups/email/note_*`, `signups/services.py` (`send_note`),
`signups/notes.py` (`note_allowed`, `note_recipients`), `tests/test_note.py`,
`tests/test_email_html.py`.

## Task 2 — the page, the preview and the record (§8.5, §8.6, §8.7, §8.10, §8.11, §8.16–§8.18, §8.21)

Files: `signups/notes.py` (view, `notes_context`), `signups/admin.py` (two
lines), `signups/templates/admin/signups/session/note.html`, `_notes.html`,
`change_form.html` (one line), `tests/test_note.py`.

Look at the page in a browser (Playwright; `require('playwright')` works,
`chromium.launch()` needs no options) at 1280 px and 375 px, light and dark
admin, and run axe (`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`)
on the form, the preview and the session page with notes. Fix what it finds.

## Report

Commits, tests, the axe results, screenshot paths, every new msgid with its
context and plural, the migration name, the full-suite result.
