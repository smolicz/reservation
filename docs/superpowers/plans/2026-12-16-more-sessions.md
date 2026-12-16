# Plan: round 39, more sessions on the session page

Spec: `docs/superpowers/specs/2026-12-16-more-sessions-design.md` (Rulings 495–505 and
516–523; §6 wins over §3 where they differ). Test first in every task; one commit per
task. Built on top of rounds 37 (spotlight: `_session_chips.html`) and 38 (notice:
`site.css` cap 19800).

German is not part of this plan. German is the compiled default language, so every test
that asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — one shared row

- Move the home list's `<li>` contents into `signups/_session_row.html` (Ruling 516),
  with `cards`, `chips`, `picture` and `eager` passed explicitly.
- Test: the home page's HTML is byte-identical before and after for a fixed set of
  sessions in both layouts, with and without pictures, categories and chips (render
  before the change, store the expected HTML in the test, or compare against a copy of
  the old template kept only inside the test).

## Task 2 — choosing the sessions

- `more_sessions(session, now, limit=3)` (Ruling 519); `session_detail` loads the
  page's categories once (Ruling 520) and passes `more_sessions` in the context after
  the POST handling.
- Tests: three at most; never the own session; never cancelled, started or ended;
  same-category first then by date; no categories → by date; none → empty; query
  ceiling of 8 on the session page.

## Task 3 — the section

- `session_detail.html`: the section at the end of `content` on every state (Rulings
  497–499, 504, 517, 518, 521), replacing the cancelled/over «See upcoming sessions»
  paragraph when it shows. `.more-sessions` joins the print hide list (Ruling 522).
- Tests: markup and classes; heading order; link to home; example chip only; no
  thumbnail; unique `view-transition-name`s; the replacement on cancelled/over pages and
  the old paragraph when there are no others; not in the editor's preview; update the
  tests Ruling 523 names, each with its reason in the commit.

## Task 4 — browser check

- Playwright (preinstalled): a session page with three more sessions (one example, one
  with categories and colours, one long title) at 320, 390 and 1280px, standard and
  larger text, light and dark: rows look like the home list, no sideways scroll; click a
  row and the other session's page opens; axe-core 0 violations
  (`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`).

Finally run the full suite: `DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
