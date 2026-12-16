# Plan: round 50, plain words

Spec: `docs/superpowers/specs/2026-12-16-plain-words-design.md`, Rulings 797–807 (§2)
and 820–830 (§4). Where they differ, §4 wins. Write the test first in every task, and
make one commit per task.

**In this round the implementer writes the German** (Ruling 823), taken from the spec's
tables. Extract and compile with these commands:

    DEBUG=1 .venv/bin/python manage.py makemessages -l de --ignore ".venv/*" --ignore "tests/*" --ignore ".superpowers/*" --ignore "staticfiles/*" --no-location --no-obsolete
    msgcat --width=79 locale/de/LC_MESSAGES/django.po -o locale/de/LC_MESSAGES/django.po
    DEBUG=1 .venv/bin/python manage.py compilemessages -l de --ignore .venv

Every run must leave **no** fuzzy and no untranslated entries (`msgattrib --only-fuzzy`,
`msgattrib --untranslated`). `makemessages` marks a changed msgid fuzzy; clear the flag
once its German is right. German is the compiled default language, so every test that
asserts English sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — Django's words (Rulings 797, 798, 823, 824)

- `signups/django_words.py`: a docstring saying it is read only by `makemessages`, then
  one `gettext_noop(...)` per msgid of Ruling 798's and 824's tables.
- Their German in the `.po`, as ruled. Compile.
- Tests:
  - each msgid is present in Django's admin `.mo`;
  - its German under «de» is ours;
  - German pages show none of the replaced words (Ruling 805, with 827's traps and
    830's additions).

## Task 2 — no «ß» (Rulings 799, 802, 825)

- Generate the `gettext_noop` lines for every msgid whose German in Django's `conf`,
  admin (`django`, `djangojs`) or auth `.mo` has «ß». Use `gettext.GNUTranslations`, so
  each msgid is exact. Add them to `signups/django_words.py` under their own comment.
- Their German is Django's with «ß» → «ss».
- Tests:
  - the sweep over those catalogues, through `translation.gettext` under «de»;
  - our `.po` has no «ß».

## Task 3 — the app name and the numbers (Rulings 800, 801, 820, 826, 828)

- `SignupsConfig.verbose_name = _("Programme")`.
- The lazy message on `NumbersForm`'s two fields, with the new msgid «Bitte eine Zahl
  von 0 bis %(max)s eingeben.».
- Re-pin the literals in `test_year.py`, `test_failed_signup.py` and
  `test_programme.py` (the comment).
- Tests:
  - the sidebar, the index's app list and the Year breadcrumb, in English and German;
  - −1, 21 and «x» for each field on the sign-up form (the summary and the field) and on
    the manage page, in German and English;
  - a valid post still works.

## Task 4 — sizes (Rulings 803, 804, 821, 822, 827)

- Append the help-text rule and the phone-only top-tools rules to `base_site.html`'s
  minified style.
- Tests: the exact appended strings; the existing pinned substrings still there.

## Task 5 — README, tour, browser check (Rulings 806, 829)

- README: one sentence on Swiss German throughout.
- Tour: one step checking «Speichern» on all three save buttons and «Verlauf».
- Browser check (Chromium, your own port and sqlite file; stop your server by PID):
  - the change page, the sessions list and the index at 390 and 1440, German, light and
    dark;
  - computed help size 13 px;
  - top tools ≥ 44 px at 390 and unchanged at 1440;
  - the add link's icon clear of its text;
  - a view-only user's change page;
  - axe.
- Run the full suite. Report the commits, the suite count, the msgids added, and any
  deviation as a lettered ruling (830a, …) in a new "Built" section of the spec.
