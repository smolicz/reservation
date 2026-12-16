# Plan: round 46, at the door

Spec: `docs/superpowers/specs/2026-12-16-at-the-door-design.md`, Rulings 671–684 (§3) and
685–700 (§5). Where they differ, §5 wins. Write the test first in every task, and make
one commit per task.

Round 45 (tell families with care) lands first and takes signups migration 0014. German
is not part of this plan. German is the compiled default language, so every test that
asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the field and its guards

- `Signup.arrived_at` (Ruling 671) and migration 0015, which depends on 0014
  (Ruling 685).
- `_fields_but_reminded()` leaves out `arrived_at` (Ruling 686).
- `SignupAdmin.fields` and `readonly_fields` (Ruling 687).
- `services.cancel_session` clears it (Ruling 688).
- Tests:
  - a stale inline save after a tick keeps the tick;
  - a stale sign-up admin save keeps it too;
  - calling off clears it;
  - the sign-up admin shows the field read-only.

## Task 2 — the view

- `attendance_view` takes GET, HEAD and POST, with the per-method permission and input
  rules of Ruling 691.
- Tick and untick with one atomic update (Rulings 674, 692).
- Without `X-Requested-With: fetch`, redirect to `#signup-<pk>`. With it, answer JSON
  `{"arrived", "families", "people", "line"}`, where `line` is the live line rendered
  server-side from the three msgids of Ruling 696.
- The no-show step (Rulings 678, 694, 695): before the start it is 400, on a cancelled
  session 403. It reports the count of rows changed, or the "Nichts geändert" info.
- Tests: every case in Ruling 683 that does not need a browser, and every rule in
  Rulings 691, 692 and 694.

## Task 3 — the page

- In the template:
  - the `can-tick` table, with each row carrying `id="signup-<pk>"`;
  - the row forms, with hidden inputs plus the button (Rulings 673, 690, 697): «Da»,
    the check icon filled or outlined, `aria-pressed`, and the `aria-label`;
  - the live line, with `role="status"`, `aria-live="polite"` and `data-error`;
  - the no-show form under the table, with its disabled "everyone is here" state;
  - the cancelled line (Ruling 672);
  - the breadcrumb and the title (Ruling 700).
- CSS:
  - the 44 px button, the cell padding and the vertical alignment (Ruling 698);
  - the screen and print rules of Ruling 699: the forms and the live line hidden in
    print, and the ✓ in the square.
- `signups/static/signups/attendance.js` (Rulings 676, 690), at or under 1800 bytes,
  loaded only on this page.
- In «Demnächst», the label «Anwesenheit erfassen» for today's or running sessions
  (Ruling 693).
- Tests:
  - the markup for each permission;
  - the print CSS strings: the existing pins hold, and the new ones are added;
  - the CSS declaration pins;
  - the script's cap and where it loads;
  - the «Demnächst» label around Zurich midnight.

## Task 4 — README, tour, browser check

- README: one or two sentences where the attendance list is described.
- Tour: in the organiser section, add a step: open today's session's attendance on a
  phone, tick two families, untick one, reload and see the ticks kept.
- Browser check (Chromium, your own port and sqlite file; stop your server by PID):
  - at 390×844 and 1280×900, light and dark admin theme;
  - make a session that started an hour ago with five confirmed families;
  - tick with and without JavaScript (JavaScript disabled in a second context);
  - measure each toggle at 44 × 44 or more, and check nothing scrolls sideways;
  - check the live line updates;
  - run the no-show step and see the message;
  - print emulation shows squares and ✓, and no buttons;
  - axe-core on the page as a ticking user and as a view-only user;
  - keep the screenshots in the scratchpad.
- Run the full suite. Report the commits, the suite count, the script size and any
  deviation, recorded in the spec as a lettered ruling (700a, …).
