# Plan: round 43, sign up with care

Spec: `docs/superpowers/specs/2026-12-16-sign-up-with-care-design.md` (Rulings 597–612
and 613–626; where they differ, §5 wins). In every task, write the test first. Make one
commit per task.

German is not part of this plan. German is the compiled default language, so every test
that asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`. Do not edit `locale/`.

## Task 1 — a failed sign-up lands at the form

- Session page:
  - `id="signup"` on the section, `action="#signup"` on the form;
  - the error summary (Rulings 598, 613, 614, 615);
  - the people error under the steppers, with its id and `aria-describedby`.
- Code:
  - the required messages on SignupForm (601, 615);
  - «Error: » in the title (599);
  - the one-line focus in `steppers.js` (613);
  - the typo hint on load in `address.js` (616).
- CSS: `.notice h3` (620).
- Tests: markup, title, ordering, messages, the script lines (node tests where the
  suite has a harness), the CSS checks (620).

## Task 2 — deregistering asks once

- View logic (617, 619), `services.has_waiting`, the question card with its sentences
  (604, 617, 618).
- The title «Deregister?», `#deregister`, the focus mark.
- Tests: every status, with people waiting and nobody waiting, moves-up on and off,
  the late warning, after the start, confirm=1 deregisters, «Keep my sign-up» links
  back; update the three existing cancel POSTs (624).

## Task 3 — feedback, titles, order, links, copy

- `?saved=1` and `.notice-ok` (606, 620, 623).
- Manage numbers `#numbers` and its error title (622).
- Titles on the sent, confirm, manage and cancelled pages (607, 621).
- The sent page names its session (608).
- Notices under the `h1` for cancelled, over and closed (609, 621).
- The manage and confirm cards link their session (610).
- The confirm page's buttons (611); split test_calendar (624).
- The rule's new text (612, 625).
- Tests for each.

## Task 4 — README, tour, browser check

- README: a sentence on errors and on the deregister question. Tour, section 4: a step
  for a failed sign-up (empty name), and the deregister question.
- Browser check (Chromium, own port and sqlite file; stop the server by PID), at 320,
  390 and 1280px, light and dark:
  - A failed sign-up: the summary is in view and focused
    (`document.activeElement`), and each link moves focus to its field.
  - The typo hint is back after the reload.
  - The deregister question is in view and focused; both of its answers work.
  - «Saved» shows.
  - Titles are correct.
  - The cancelled page shows the notice first.
  - axe-core on each new state.
- Run the full suite. Report the commits, the suite count, the site.css size, any
  lettered rulings (626a, …) and the new English msgids.
