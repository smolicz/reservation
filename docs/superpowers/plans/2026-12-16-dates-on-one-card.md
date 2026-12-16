# Plan: dates on one card (round 63)

**Spec:** `docs/superpowers/specs/2026-12-16-dates-on-one-card-design.md`, Rulings 1901–1934.

**Your rulings.** Record your own decisions as Ruling 1950a, 1950b, … in a new §4 «What was
built» at the end of the spec.

**How to work.**
- Work in your worktree only.
- Test first: write the test, see it fail, then make it pass.
- Run the touched test files as you go.
- Run the whole suite once at the end, in the background into a file:
  `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
  It takes about 10 minutes. Do not edit files while it runs.

**What not to touch.**
- Never run makemessages or compilemessages, and never stage `locale/`.
- No user-facing strings in f-strings.

**Committing.** Stage only your own files, by explicit path. Never use `git add -A`, `.` or
`commit -a`. End every commit message with exactly:

```
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J
```

## Task 1: the kinds, in Python

1. Write a new module, `signups/dates.py`.
   - `kind_key(session)` builds the key of Ruling 1901.
   - `gather(rows, least=3)` takes the `(session, places_left)` rows in order. It returns the
     rows that keep a card. On each card's session it sets `more_dates`, a list of the
     further rows, when the kind has `least` or more dates in total. A card that keeps no
     further dates gets no attribute.
2. In `home()`, call it on `shown["sessions"]` after `pick_spotlight`. The month overview
   stays computed before, as today.
3. On the session page, `other_dates`, together with the `more_sessions` change of Ruling 1905:
   - fetch `upcoming_sessions` once;
   - add an optional `rows`/`leave_out` argument to `more_sessions` without changing its
     current parameters;
   - make «More sessions» leave out the page's kind and keep the first of any other kind.
4. Tests:
   - the key: case, trimming, local times across the change to summer time, categories,
     fee;
   - the threshold of three;
   - the order;
   - with the spotlight first and not first;
   - with a category filter;
   - no extra queries (`django_assert_num_queries` around the home page with and without
     kinds);
   - «More sessions» leaving out the page's kind and collapsing other kinds;
   - the session page's query count unchanged.

## Task 2: the templates and the sheet

1. In home.html, after the row's include, inside the same `<li>`, add
   `{% if session.more_dates %}{% include "signups/_more_dates.html" %}{% endif %}`. Keep
   the `<li>` line byte for byte.
2. Write `_more_dates.html`. It renders the label, the list of chips (at most eight on the
   card), the «+N more» chip, and ids only `{% if overview %}`. Use it on the session page
   too, with twelve and the «All dates on the home page» link.
3. Add the date chip format: a template filter or tag in `daywords.py`, using
   `pgettext("date chip", "D j M")`.
4. Write `signups/static/signups/dates.css` (Ruling 1907), at most 1,800 bytes. Link it from
   home.html's and session_detail.html's scripts blocks only when chips show. Put an
   `any_more_dates` flag in the context so the template does not have to loop.
5. Tests:
   - pages without kinds stay byte for byte as before; compare against the old template
     lines, as test_more_sessions does;
   - chips, the state words, plurals, the accessible name, and the ids with and without the
     overview;
   - the cap and «+N more»;
   - dates.css: its cap, print, forced colours, and no `session-list` class on chips;
   - the session page's «Other dates» placement, and the section-order test updated.
6. Run the suite and fix tests that now group their default sessions (Ruling 1913). Note each
   one in your rulings.

## Task 3: the browser

On your own port 8616, with your own scratch database:
1. Run `manage.py demo`, then use **Repeat** or the shell to make a weekly run of twelve
   dates.
2. Check at 390 and 1280, in the list and with picture cards, in light and dark, and with
   Rise:
   - the page length before and after;
   - no sideways scroll;
   - every chip at least 44 × 44;
   - axe finds nothing (`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`);
   - with the month overview on, a tap on a grouped day lands on its chip, outlined and in
     view;
   - the session page's «Other dates» chips are not hidden under the sticky bar when
     tabbed to;
   - print shows no chips.
3. Take screenshots and look at them. Record the numbers as rulings.

## Task 4: wrap up

1. README: add a short paragraph in the part about the home page.
2. Test tour (`docs/test-tour.md`): add one step under **Repeat** saying what to expect on
   the home page.
3. Run the whole suite once, write §4, and commit.
4. Report:
   - the hashes;
   - every new English string exactly, with its context;
   - dates.css's size;
   - the browser numbers.
