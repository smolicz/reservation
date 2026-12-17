# Plan: a status that speaks for itself (round 80)

Spec: `docs/superpowers/specs/2026-12-17-a-status-that-speaks-design.md` (Rulings 3501–3504,
builder check 3521–3526). Test first in every task; commit with only your files staged by
path.

Rules: site.css is pinned (never touched) and the theme's CSS (`all_css` hashes) unchanged;
status.css cap 2300; never run makemessages/compilemessages, never stage locale/ (no new
msgids expected; list any). Another round (81) changes other parts of the same templates in parallel:
keep your edits to session_detail.html to the «More sessions» loop. Sub-rulings 3550a, …

## Task 1 — status.css and its colours (3521, 3524)

The sheet, linked in base.html after site.css. Tests: size; no club-colour variable; the
three token blocks equal in the two dark ones; text ≥ 4.5 on its fill and edges ≥ 3.0 on
every background `build_palettes` gives for the builder check's set (8 club colours × tint ×
plain/glow/paper × second colours, glow corners, paper speck) — compute in the test.

## Task 2 — the chips' markup (3521, 3526)

_session_chips.html (few: chip-few + alert icon; free: chip-free + users; full: chip-wait +
clock), _date_chip.html (date-state chip-few / chip-free / chip-wait), the manage page's
waiting status. Update the pinned tests the check lists.

## Task 3 — the day words (3522)

The override rule; tests (the site.css rule text unchanged; the override present and wins
by specificity).

## Task 4 — «More sessions» (3523)

`more_rows` in the view (no new query: `django_assert_num_queries` unchanged), the loop with
`chips="all"`, the row's comment and Ruling 518's note. Tests: free/few/full/example/today in
these rows; `context["more_sessions"]` unchanged.

## Task 5 — the whole round

Chromium at 390 and 1280: the amber club colour (#f4a300), green (#2e7d32), red (#d52b1e),
dark, glow, paper, outline and bold cards, forced colours, print; «Today» never looks like a
button; few-left, waiting list and free are three different things. axe on home, a session
page and the manage page. docs/test-tour.md and README where they describe the chips. Full
suite. Spec's last section (3550a…), commit, report.
