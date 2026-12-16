# Round 16: earlier looks — plan

Spec: docs/superpowers/specs/2026-12-16-earlier-looks-design.md (Rulings
137–144; §8 is binding over earlier sections).

Global constraints:
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`) and
  `DEBUG=1 .venv/bin/python manage.py makemigrations --check --dry-run`.
- New text is translatable; do not touch `locale/` (the controller adds
  German). English text checks use `HTTP_ACCEPT_LANGUAGE="en"` or
  `translation.override("en")`.
- No "http" text in templates or static files (a test scans them).
- Another round runs in parallel and adds a read-only field to
  `AppearanceAdmin` (`readonly_fields`, `get_fieldsets`, one display
  method). Keep this round's admin changes to `save_model`,
  `render_change_form` and new helpers.
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — earlier looks (all rulings)

Files: `theming/models.py`, new `theming/migrations/0006_earlierlook.py`,
new `theming/history.py`, `theming/admin.py` (as above),
`theming/templates/admin/theming/appearance/change_form.html`,
`theming/static/theming/appearance-admin.js`, the two script-budget tests
and the tests pinning the preset handler, new `tests/test_earlier_looks.py`.

1. Model + migration + `record_earlier_look` with unit tests (record,
   dedupe-to-top, drop entries equal to the new look, cap six, accent
   normalisation).
2. `save_model` hook: records on a look change only; "#ABC" vs "#aabbcc"
   records nothing; content-only saves and code saves record nothing.
3. Context + template row (labels, date in and outside the current year,
   raw-key fallback, current look excluded, hidden for view-only users).
4. Script: the generalised handler (§8.2), budget caps raised.

Report: commits, suite count, new msgids (exact English, with contexts),
deviations with reasons.
