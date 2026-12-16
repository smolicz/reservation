# Round 17: first steps — plan

Spec: docs/superpowers/specs/2026-12-16-first-steps-design.md (Rulings
145–151; §8 is binding over earlier sections).

Global constraints:
- Tests first: write the test, see it fail for the right reason, then the
  code. Full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do not touch `locale/` (the controller adds
  German). English text checks use `HTTP_ACCEPT_LANGUAGE="en"`.
- No "http" text in templates or static files (a test scans them).
- Another round runs in parallel in theming/ (views, urls, icons, the
  appearance admin's readonly field) and signups/templates/signups/base.html.
  Do not touch those.
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — first steps and remove examples (all rulings)

Files: `signups/templatetags/organiser.py`, new
`signups/templates/admin/signups/_first_steps.html`,
`theming/templates/admin/index.html` (include + styles only),
`signups/admin.py` (`get_urls` and two new views), new
`signups/templates/admin/signups/session/remove_examples.html`,
`signups/templates/admin/signups/session/change_form.html` (the hint),
`signups/demo.py` (`cover` keyword), new `tests/test_first_steps.py`,
`tests/test_demo.py` (the hint test).

1. `remove_all_examples(cover=...)` with tests (CLI unchanged).
2. The remove view and its page (counts, titles, email warning, cover
   sentence, messages, permissions, GET without examples).
3. The tag, the card, the hide view (POST only), the query budget.
4. The change-form hint.

Report: commits, suite count, new msgids (exact English, with plural
forms), deviations with reasons, and a screenshot of the start page card
and of the confirmation page if you can run a quick Playwright check
(scratch server, scratch DB, `manage.py demo` to fill it; stop it by PID).
