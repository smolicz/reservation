# Plan: the organiser's pages, tidy (round 76)

Spec: `docs/superpowers/specs/2026-12-17-the-organisers-pages-tidy-design.md` (Rulings
3101–3110, builder check 3121–3131). Test first in every task; commit with only your files
staged by path.

Rules: site.css is pinned (never touched); admin-glance.css is not touched; new shared
admin CSS goes in base_site.html's style before HELP_RULE (the pinned
`endswith(HELP_RULE + TOOLS_RULE)` stays true); never run makemessages/compilemessages,
never stage locale/; list new and dropped msgids. Sub-rulings: 3150a, 3150b, …

## Task 1 — the tools row, sentence case, the header logo (3121, 3130, 3131)

base_site.html. Tests: the new rules are in the style, before HELP_RULE; the tail is
unchanged; the logo tag reads `height="40"` (test_appearance_admin.py:285 follows).
Chromium at 1280 and 390 on a session with a long title (the tour's «Wintertreff im Wald
mit Punsch, Geschichten am Feuer und Laternenspaziergang»): the tools' boxes do not
intersect the h1/h2 boxes; the save button reads «Save»; the header with the demo logo
light and dark. Screenshots.

## Task 2 — one attendance link (3122)

Delete the object tool; update the two order tests; the card's links unchanged (their
tests stay green). Tour step 5.2.

## Task 3 — the sign-up table fits (3123)

CSS in change_form.html. Chromium: a session with five sign-ups, at 1280 and 1440 with the
menu open, with and without a question (answer column): `#signups-group` has no sideways
scroll; the number boxes show two digits; at 390 unchanged. Pin the CSS. Screenshots.

## Task 4 — the list's order and «No category» (3124, 3125)

get_ordering, CategoryFilter. Tests: coming soonest-first then past latest-first (a session
under way among the coming); `?o=` sorting by each column as before; the query count for 2
and 8 sessions equal; the filter's last choice reads «No category» (and, with
`HTTP_ACCEPT_LANGUAGE` de, «Ohne Kategorie» — expect the main session's German, list it);
the filter's query strings unchanged.

## Task 5 — the attendance page (3126–3129, 3126b)

Breadcrumbs (attendance, note, cancel), headings, the Total row's borders on screen and
in print, the Print button's 44px. Update the pinned tests named in the spec. Chromium:
the Total row's top border spans the table's width (compare the tfoot cells' borders with
the table's box); the Print button's height ≥ 44; printed (emulateMedia print) the sheet
reads «Attendance list» then the session. Screenshots.

## Task 6 — the whole round

docs/test-tour.md (5.2 and anything naming «Print attendance list» or the list's order),
README if it names them. Full suite (`DEBUG=1 /home/user/reservation/.venv/bin/python -m
pytest tests/ -q -p no:cacheprovider`). axe on the session change page and the attendance
page. Spec's last section (3150a…), commit, report.
