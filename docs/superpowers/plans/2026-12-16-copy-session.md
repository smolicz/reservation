# Round 19: copy a session — plan

Spec: docs/superpowers/specs/2026-12-16-copy-session-design.md (Rulings
172–177; §8 is binding over earlier sections, including §8.4's date rule
and §8.6's map-link fix).

Global constraints:
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do NOT touch `locale/` (the controller adds
  German; §8.8's remark about the .po is the controller's job). English
  text checks use `HTTP_ACCEPT_LANGUAGE="en"`.
- No "http" text in templates or static files (a test scans them).
- Other rounds run in parallel: round 18 adds `programme/` to
  `SessionAdmin.get_urls`, a "Print programme" paragraph to
  `_coming_up.html` (between the list and the calendar-feed paragraph) and
  an object tool to the session changelist; round 15 works in theming/ and
  signups/share_picture.py. Keep your edits to `get_urls` none, and in
  `_coming_up.html` only inside `cu-links`, so the merges stay clean.
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — copy a session (all rulings)

Files: new `signups/copying.py` (`next_start`), `signups/admin.py`
(`_copy_source`, `get_changeform_initial_data`, `get_form`,
`SessionAdminForm.__init__`/`clean`, `picture_previews`, `get_fieldsets`,
`render_change_form`, `save_model`, `_save_picture_changes`),
`signups/templates/admin/signups/session/change_form.html` (note and
object tool), `signups/templates/admin/signups/_coming_up.html` (row link),
new `tests/test_copy_session.py`, `tests/test_coming_up.py` (the row-link
test, §8.9).

1. `next_start` with its unit tests (past source, last year, future source,
   DST in both directions, a gap time).
2. `_copy_source` and the initial values (every copied field, none of the
   others; permissions; junk and unknown `copy_from`; one query plus the
   picture facts).
3. The note, the picture preview and the fieldsets on the add form; the
   map-link rule on a copy (§8.6).
4. Saving: new public link, no sign-ups, the picture copied in the same
   transaction (bytes equal; focus and description from the form); upload
   wins; remove wins; a source picture deleted meanwhile; a failed save
   keeps the note; "Save and add another" is not a copy.
5. The two "Copy" links and their permission rule.

Report: commits, suite count, new msgids (exact English), deviations with
reasons, and a screenshot of the pre-filled add form with its note and
picture preview (scratch server on a scratch DB with `manage.py demo`;
stop it by PID).
