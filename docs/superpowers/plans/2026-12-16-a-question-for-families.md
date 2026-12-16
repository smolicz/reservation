# Round 60 plan: a question for families

Spec: `docs/superpowers/specs/2026-12-16-a-question-for-families-design.md` (Rulings 1601–1615,
the builder check 1621–1635 binds where it differs). Rulings the builder makes are 1650a, 1650b, ….

Each task: write the tests first and see them fail, then the code, then the task's tests and
the files they touch green; commit with the task's rulings in the message. The full suite at
the end (about ten minutes).

## Task 1 – The fields, the admin and the purge

- `Session.question` (CharField 200, blank, default "") with the label and help of 1602;
  `Signup.answer` (TextField, max_length 500, blank, default "") with the verbose name
  «Answer». Migration `signups/0016`.
- `Session.answers_expired(now=None)`: true from `ends_at + 24 h` (1627).
- Admin: `question` last in Places and fee (1621); `"question"` in `COPIED_FIELDS`, and the
  copy and repeat tests' expected values with it (1602; test_copy_session `COPIED`,
  `source_session` gains a question; test_session_at_a_glance `PLACES`).
- `SignupInline` and `SignupAdmin`: `answer` as a two-row textarea, left out by `get_fields`
  when the session's answers expired (1627). `search_fields` unchanged.
- `purge_old_signups`: clear, then delete; «Cleared N answers.» then «Deleted N sign-ups.»
  (1628). Its tests.

## Task 2 – The sign-up form

- `SignupForm(..., session=None)` (1622), the CRLF-to-LF, stripped answer field (1625),
  `summary()` with `answer` after the children, the help id and error id.
- The view passes the session in both constructions; `services.request_signup(...,
  answer="")` saves it on create and on the pending re-send (1624).
- `session_detail.html`: the box under the numbers inside `{% if %}`; nothing changes
  without a question (1623: the page hashes stay green).
- `signups/static/signups/answer.css`, linked only when the box shows, before the motion
  sheet (1630). site.css untouched.
- Tests: label is the question and escaped; help line wired; too long gives an error in the
  summary; 500 with CRLF line breaks passes; spaces only is no answer; without a question a
  posted answer is ignored; the pending re-send updates it; a confirmed one is not touched;
  address.js does not list it; no email body or subject holds it (send one of each email
  with a distinctive answer and look); the history (LogEntry) does not hold it.

## Task 3 – The manage page and the door

- `ManageForm(NumbersForm)` with the answer when the session asks; an answer-only change
  writes only `answer`, no move up and no email (1626); the read-only answer when the page
  cannot be changed; none for a cancelled sign-up; none once expired.
- The attendance list: the question once above the table, each answer in the name cell
  (`<div class="answer">`, escaped, `linebreaksbr`), «Answers» when the question is gone,
  nothing once expired (1629). Confirm a long answer wraps at 390 px without pushing the Here
  button off the screen.

## Task 4 – Words, demo, README, the browser

- The privacy sentence after the deletion paragraph (1609).
- The demo: the question on «Parent-and-child gym», answers from Anna Meier and Sara Keller
  (1631); test_demo's counts stay.
- README: a short paragraph where sessions are described (the question, who sees the
  answers, when they go), the purge paragraph (1628), and a step in the test tour.
- The browser: the session page with and without a question at 390 and 1280, light and dark;
  sign up with an answer; the manage page; the attendance list at 390 and printed (print
  emulation); axe on each; no sideways scroll. Screenshots in the scratchpad.
- Spec §4 «What was built» with the rulings 1650a….
- The full suite.

No `.po` entries, no makemessages, no compilemessages; nothing under `locale/` is staged.
