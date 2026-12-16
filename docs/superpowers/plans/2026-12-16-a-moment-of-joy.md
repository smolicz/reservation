# Plan: a moment of joy (round 72)

Spec: `docs/superpowers/specs/2026-12-16-a-moment-of-joy-design.md` (Rulings 2801–2809, builder
check 2821–2831; where they differ, 2821–2831 win). Implementer's own rulings 2850a….
Test first (see each new test fail), commit per task, staging files by explicit path.

## Task 1 — the setting (2806, 2822, 2827, 2829, 2831)
`Appearance.celebrate` (default on, label, help, comment: a page setting, not the look), migration
`theming/0028_celebrate` (2831), the form's `Meta.fields`, the «Shapes and header» section,
`Theme.celebrate`. Tests: default on, the field's place in model, form and section, not in LOOK
and not in the styles' or plans' fields, the editor saves it on and off.

## Task 2 — the flag (2802, 2821)
`confirm()` passes `celebrate`. Tests (freeze or move the clock as the suite already does):
CONFIRMED → True; ALREADY_CONFIRMED 9 minutes after `confirmed_at` → True, 11 minutes → False;
waiting, full, closed → False; the setting off → False.

## Task 3 — the page and joy.css (2801, 2803–2805, 2807, 2823–2826)
The one-line template changes, `{% load static %}`, the motion block's link. `joy.css` (≤ 2,000
bytes) as 2824–2826 say. Tests: without the flag the page is byte for byte what the template
gave before (render both); with it, one `span.joy[aria-hidden=true]` with ten `<i>` inside the
hero and the link once; the CSS rules of 2826 by parsing (the test_motion helpers).

## Task 4 — README and the test tour (2808)
English only; do not touch `locale/`.

## Task 5 — browser check (own server, port 8674)
Confirm a fresh sign-up through its link (the outbox or the token from the database). At 390 and
1,280, light and dark: screenshots at 0, 200, 500 and 1,100 ms (pause the animations with the
Web Animations API or take timed shots); the pieces' boxes stay within 6rem of the circle's
centre; after 1,000 ms nothing visible overlaps the heading or the buttons; reduced motion
(`reducedMotion: 'reduce'`): a pixel compare with the same page with the setting off; CLS 0
(PerformanceObserver layout-shift); axe (only new findings). Reload after 11 minutes (set the
row's `confirmed_at` back) shows no pieces. Look at the frames yourself and judge: if it is too
busy or too faint, change sizes or timing and record a ruling.

## Task 6 — full suite in the worktree; report
