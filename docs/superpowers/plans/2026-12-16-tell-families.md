# Plan: round 45, tell families with care

Spec: `docs/superpowers/specs/2026-12-16-tell-families-design.md`, Rulings 658–670 (§3)
and 701–716 (§6). Where they differ, §6 wins. Write the test first in every task, and
make one commit per task.

Round 43 is in HEAD. It moved the cancelled notice under the h1 and reworked the manage
page. German is not part of this plan. German is the compiled default language, so every
test that asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the model and the services

- `Session.cancel_reason`, `editable=False`, with migration 0014 (Rulings 661, 705).
- `Session.has_taken_place(now=None)` (Ruling 702).
- `services.attending(session)`, used by `_notify_attending` (Ruling 658).
- `cancel_session(session, now=None, *, reason="")`: one guarded update, then the emails
  (Ruling 703). It returns the failed count, as today.
- In the cancelled email (text and HTML), the reason paragraph (Rulings 662, 704). The
  output without a reason must be byte for byte today's; the existing hash tests must
  pass unchanged.
- Tests:
  - `attending` matches the sends;
  - the guarded update sends once under two calls;
  - the reason is stored, and is escaped in HTML;
  - the hash tests stay green;
  - `makemigrations --check`.

## Task 2 — the cancel page and the list action

- The view `<pk>/cancel/` with its own small form (Rulings 659, 701, 702, 705, 714, 716).
- The template, modelled on `remove_examples.html`, in its one-session and
  several-session forms. The buttons are 44 px; the submit is disabled on submit.
- The red top-tools button (Rulings 660, 709), shown only under its conditions.
- `cancel_sessions` gets `permissions=["change"]` and the intermediate page posting back
  exactly as Ruling 713 says.
- Reports after (Rulings 663, 714).
- The reason read-only in the admin when cancelled.
- Update `tests/test_admin.py`'s cancel-action test to confirm with `post=yes`. Remove
  the unused message msgid from the code.
- Tests: everything in §5 for the page and the action, the permission hole (Ruling
  701), GET and HEAD never cancelling, 404, and an already taken-place session.

## Task 3 — the families' page and the manage page

- The cancelled notice becomes a `<div>` with the sentence and the reason (Ruling 706).
- A shared include `signups/_cancel_reason.html`, used by `session_detail.html` and
  `manage.html`.
- No site.css change: round 44 needs every free byte there. Use existing classes and
  elements (for example the notice's own paragraph spacing).
- Tests: the reason shows escaped on both pages, under the notice, and without a reason
  the notice reads as today apart from the `<div>` wrapper. Re-pin any test that pinned
  the old `<p class="notice notice-bad">` markup, changing only the literal.

## Task 4 — the change note

- `just_a_correction` on `SessionAdminForm` (Rulings 665, 666, 711).
- The note block in `submit_buttons_bottom`, inside a permanent `role="status"` wrapper,
  with the saved values as data attributes, shown server-side when a bound form changed
  them (Rulings 708–710).
- `signups/static/signups/admin-change-note.js` (Ruling 707), at most 1500 bytes, loaded
  by `<script defer>` only on the change page with the block.
- `save_related` stores the outcome; `response_change` adds the messages after Django's
  (Rulings 667, 712).
- Tests:
  - ticked: no email, the late marks kept, and moving up still runs;
  - unticked: today's emails, then the report;
  - the box is ignored without a relevant change;
  - the box is not in the history's changed fields;
  - the block is only present with families and a session not called off;
  - its count, names and data attributes are right;
  - the script's cap and where it loads;
  - message order.

## Task 5 — README, tour, browser check

- README: a sentence each for calling off and for the change note.
- Tour: in the organiser section, add a step to call a session off with a reason, and
  to see the email in the console and the reason on the families' page. Add a step to
  change a place, see the note, tick «Nur eine Korrektur», and save.
- Browser check (Chromium, your own port and sqlite file; stop your server by PID):
  - at 390×844 and 1440×900, light and dark admin themes;
  - the cancel page from the button and from the list action;
  - the reason on the families' session page and the manage page;
  - the change note appearing after typing, after the calendar's «Heute», after the
    clock's «Jetzt», and after a failed save;
  - the messages' order;
  - axe-core on the cancel page and the change page.
- Run the full suite. Report the commits, the suite count, the script size, the site.css
  size, and any deviation, recorded in the spec as a lettered ruling (716a, …). List the
  new English msgids.
