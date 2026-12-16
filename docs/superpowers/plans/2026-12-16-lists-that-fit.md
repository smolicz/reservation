# Plan: round 48, lists that fit

Spec: `docs/superpowers/specs/2026-12-16-lists-that-fit-design.md`, Rulings 743–754 (§2)
and 766–781 (§4). Where they differ, §4 wins. Write the test first in every task, and
make one commit per task.

Round 46 (attendance at the door, `Signup.arrived_at`) has landed first. German is not
part of this plan. German is the compiled default language, so every test that asserts
English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the shared numbers and the day label

- `signups/organiser.py`: `with_numbers(queryset)` and `fill_percent(session)`
  (Ruling 744).
- `coming_up` (in `signups/templatetags/organiser.py`) uses both, and keeps its slice
  after the annotation and its one query (Ruling 775).
- `signups/daywords.py`: a public `day_label(session, now)`. The `day_word` template
  tag's label lookup uses it (Ruling 773).
- Tests:
  - the annotations on a fixture with every status;
  - the percent's edge cases (no limit, over 100 %, 0);
  - `coming_up`'s numbers and query count unchanged;
  - `day_label` for now, today, tomorrow, later, and a cancelled or ended session.

## Task 2 — the sessions list

- `SessionAdmin`:
  - `list_display`, `list_display_links` and the three column methods (Rulings 745,
    750, 766, 772, 773);
  - `get_queryset` annotated only on the list's URL (Ruling 774).
- `headcount_display` stays for the change form.
- Tests (Rulings 752, 774):
  - each cell for an open session with a maximum, an unlimited one, a full one with
    waiting and pending sign-ups, a cancelled one, an example and a spotlight;
  - escaping;
  - sorting by each column;
  - the query count at 2 and 8 sessions;
  - a session in two categories under a category filter;
  - the date hierarchy's drill-down;
  - the round 45 cancel action from the list;
  - the default order.

## Task 3 — the sign-ups list

- `SignupAdmin`:
  - `list_display`, `list_display_links`, `list_select_related` and the four column
    methods (Rulings 746, 750, 766, 772, 777);
  - `status_rank` annotated on the list only (Ruling 776).
- The filters stay.
- Tests:
  - each status and each flag, round 46's «da» included;
  - no email address;
  - escaping;
  - sorting, status order included;
  - the query count at 2 and 8 sign-ups over 2 sessions;
  - the actions (no-show and clear) still work.

## Task 4 — the sheet

- `signups/static/signups/admin-glance.css`, at or under 2800 bytes (Rulings 749,
  767–771). It holds:
  - the fill bar, moved from the index;
  - `.gl-sub`, `.gl-badge` and `.gl-dot` with its four status classes and theme
    variables;
  - the forced-colours rule;
  - the phone rules at `max-width: 767px`.
- Linked after `{{ block.super }}` in:
  - the sessions list's `change_list.html`;
  - a new `signups/templates/admin/signups/signup/change_list.html`;
  - the index.
- The index's inline `.cu-bar` rules go.
- `tests/test_first_steps.py` reads the sheet, literals only (Ruling 779).
- Tests:
  - the cap;
  - the three links and their order after Django's sheets;
  - the dot colours' contrast against `ADMIN_LIGHT_BACKGROUNDS` and
    `ADMIN_DARK_BACKGROUNDS` (≥ 3:1);
  - the phone rules' media query and selectors;
  - the hidden non-sortable heading;
  - the view-only row rule;
  - the forced-colours rule.

## Task 5 — README, tour, browser check

- README: one sentence where the organiser area is described.
- Tour: in the organiser section, a step that opens the sign-ups list on a phone and
  reads the status of each family without scrolling sideways.
- Browser check (Chromium, your own port and sqlite file; stop your server by PID):
  - both lists at 390, 768, 1024 and 1440, light and dark (Rulings 753, 780);
  - no sideways scrolling;
  - every column visible at 1440 with the sidebar open;
  - at 390, select all, run an action, and sort by each sortable heading;
  - a selected row still shows its dot;
  - axe at 390 and 1440, light and dark, compared with the lists before this round;
  - screenshots in the scratchpad.
- Run the full suite. Report the commits, the suite count, the sheet's size and any
  deviation, recorded in the spec as a lettered ruling (781a, …).
