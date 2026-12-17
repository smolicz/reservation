# Plan: tips for your page (round 78)

Spec: `docs/superpowers/specs/2026-12-17-tips-for-your-page-design.md` (Rulings 3301–3309,
builder check 3321–3333). Test first in every task; commit with only your files staged by
path.

Rules: site.css is pinned (never touched); appearance-admin.js is not touched; the editor's
container block in change_form.html is pinned (the new CSS goes before it); never run
makemessages/compilemessages, never stage locale/; list new msgids with the English text.
German tests expect the German in the spec's 3333 and in your list; mark them
`xfail(strict=False, reason="German written by the main session")`. No gettext inside
f-strings. Migration: the next number after `0030_logo_dark_plate`. Sub-rulings: 3350a, …

## Task 1 — the measures

`theming/palette.py` `colour_distance` (OKLab; tests: 0 for equal, symmetric, the numbers
in 3329 within 0.002). `theming/logo.py` `logo_size(data)` (header only; EXIF 5–8 swap;
garbage → None) and its use in the upload's validation.

## Task 2 — the stored logo height (3327)

`Appearance.logo_height`, migration with RunPython backfill (test the function directly on
a PNG, a rotated JPEG, no logo), set on save beside `logo_type` and `logo_dark_plate`,
reset on remove. Every path that sets a logo sets the height (grep for `logo_type =`).

## Task 3 — look_check (3302–3308, 3323–3331)

`theming/look_check.py` with `Tip` and `look_check(appearance, now)`. Tests per tip:
each trigger and each non-trigger listed in the builder check (spec §4), the order, the
query counts (none with the list layout, one with cards), plural forms, the ended-notice
msgid reused.

## Task 4 — the box (3321, 3322, 3324)

Template, CSS, context in `render_change_form` from a fresh deferred row. Tests: present
with tips and absent without; its place (inside `.appearance-fields`, after the plan
notice, before `#appearance-presets`); every link's fragment names an element id on the
page; the sessions link only with the permission; a viewer gets no box; after a failed save
the tips speak of the saved row; no blob columns selected with a logo and a cover stored;
the CSS sits before the container line. Chromium at 1440, 1024 with the menu open, 390,
light and dark admin: screenshots; a click on each link lands on its field; axe clean.

## Task 5 — the whole round

docs/test-tour.md: one step in the Appearance part («Tips for your page»: with the demo,
which tips show, and that removing the cause removes the tip). README: one line. Full suite
(`DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
Spec's last section (3350a…), commit, report with the msgids.
