# Plan: round 44, within reach

Spec: `docs/superpowers/specs/2026-12-16-within-reach-design.md`. It covers Rulings
627–638 (§2) and 717–732 (§4); where they differ, §4 wins. Write the test first in every
task, and make one commit per task.

Round 43 is in HEAD. Round 42 (motion) is being built elsewhere; do not anticipate it.
German: only the one spotlight entry of Ruling 731. Everything else reuses existing
msgids. German is the compiled default language, so every test that asserts English
text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — room in site.css, and the small CSS fixes

- Trim site.css comments to make room (Ruling 717). First grep `tests/` for any comment
  text you would remove.
- Add `.chip` hyphens (Ruling 720), the separator (Ruling 719) and the way-on target
  (Ruling 718).
- Re-pin the separator tests, changing only the literals.
- Tests:
  - site.css stays at or under its 20200 cap;
  - each new declaration is pinned;
  - no category separator starts a line (`::after`, not `::before`).

## Task 2 — times that never split, and the fee in lists

- Add the `time_range` filter (Ruling 729), and use it in the row, the session facts and
  the spotlight's date line, with the new msgid.
- Update the `.po` for that one entry and recompile the `.mo` (Ruling 731).
- Add the fee line in rows and the spotlight (Rulings 631, 728).
- Re-pin the literals of Ruling 730.
- Tests:
  - the filter (joiners present; Zurich time; after midnight);
  - where the filter is used, and that the title, share line, emails, ICS and programme
    stay plain;
  - the fee line: present only with a fee, between place and categories, with the
    hidden label;
  - the German spotlight line;
  - query counts unchanged.

## Task 3 — the sign-up bar

- In `session_detail.html`, the `.before-signup` wrapper (Ruling 721).
- Compute `show_signup_bar` in the view.
- The bar link (Rulings 722, 723).
- Add `signup-bar.css` (cap 900) with Rulings 722–725 and its print rule, linked only
  with the flag.
- Tests:
  - the wrapper in every state;
  - the bar and the sheet only when open or full and not in a preview;
  - the label in each case (unlimited, places left, full);
  - the link target;
  - the sheet's declarations and cap;
  - the sheet's order after site.css;
  - print hides the bar.

## Task 4 — README, tour, browser check

- README: one sentence about the bar.
- Tour: a step in the families' section: on a phone, open a session, scroll, and see the
  bar until the form.
- Browser check (Chromium, your own port and sqlite file; stop your server by PID). Do
  every item in Ruling 638 as refined by §4, at 320, 390, 767 and 768 px, light and dark:
  - Tab focus never hides under the bar;
  - after a failed sign-up the bar is off screen;
  - print emulation shows no bar;
  - forced colours show the bar's edge;
  - the fee line and the separators in German.
- Run axe-core on each page. Keep the screenshots in the scratchpad.
- Run the full suite. Report the commits, the suite count, the site.css size (and bytes
  freed), the size of signup-bar.css and any deviation, recorded in the spec as a
  lettered ruling (732a, …).
