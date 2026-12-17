# Plan: the session page, the way families read it (round 79)

Spec: `docs/superpowers/specs/2026-12-17-the-session-page-design.md` (Rulings 3401–3404,
builder check 3421–3425). Test first in every task; commit with only your files staged by
path.

Rules: site.css is pinned (never touched); signup-bar.css stays byte for byte; new files
have caps (session-columns.css 900, signup-bar.js 450); dates.css cap 2000; never run
makemessages/compilemessages, never stage locale/ (this round should need no new msgids;
list any). Round 80 (status chips, «More sessions» with room) is already in this tree. Two
other rounds run in parallel: 81 (small things: the session row, a stylesheet after status.css
in base.html) and 84 (a style for the buttons: a buttons.css linked after the edge sheet,
with rules for the phone sign-up bar's button). Keep your edits to session_detail.html to the
moved block and the links, and to base.html to the `--col` attributes. Sub-rulings
3450a, …

## Task 1 — two columns (3421)

session-columns.css, its link (open and full only, also in the editor's preview). Tests:
the sheet (size, rules inside `@media screen and (min-width:60rem)`, sticky, max-block-size,
overflow), the link per state and its place after site.css. Chromium: 959 vs 960 px, 1280
and 1440, light and dark, paper and glow, bold cards, larger text at 960, a failed sign-up
(the card with its error summary in view), the full state's waiting-list card, a long form
taller than the window (scrolls inside). Screenshots; axe.

## Task 2 — the bar (3422)

signup-bar.js and its link. Tests: size, `defer`, only with the bar, absent in the preview
and the other states. Chromium at 390: scroll down — the bar shows while the form is below,
hides as the form comes in, shows again when the form leaves; never above the form; no jump;
the failed-POST landing. Screenshots.

## Task 3 — four dates after the description (3423)

PAGE_DATES = 4, the block moved, the container rule. Update the tests the builder check
names (thresholds from `dates.PAGE_DATES`). Chromium at 320, 390 (German and English) and
1280: one row; «All N dates» opens the rest in place. Screenshots.

## Task 4 — one header width (3424)

base.html: `style="--col:64rem"` on header, notice band and footer. Update the tag pins.
Chromium at 1280: home (list and cards), a session page (one and two columns), manage,
confirm, sent, privacy, my sign-ups, 404: the club name's x is the same on all; pattern,
edges, logo alone, coloured header unchanged; nothing scrolls sideways at 320.

## Task 5 — the whole round

docs/test-tour.md (the session-page steps: two columns on a computer, the bar, the four
dates), README if it describes them. Full suite. Spec's last section (3450a…), commit, report.
