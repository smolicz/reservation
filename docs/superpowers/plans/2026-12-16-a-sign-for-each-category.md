# Plan: a sign for each category (round 64)

**Spec.** `docs/superpowers/specs/2026-12-16-a-sign-for-each-category-design.md`: Rulings
2001–2012, amended by the builder check's 2021–2030 (these win where they differ).

**Your rulings.** Record each decision of your own as Ruling 2050a, 2050b, and so on, in a new
§5 "What was built" after §3, before the sources.

**Work in your worktree only.** Write a test, see it fail, make it pass. Run the touched test
files as you go, and the whole suite once at the end, in the background into a file. Do not edit
files while it runs.

**Do not touch the translations.** Never run makemessages or compilemessages, and never stage
anything in `locale/`. User-facing strings go in `gettext`/`_()` calls, never in f-strings.

**Committing.** Stage only your own files, by explicit path; never `git add -A`, `.` or
`commit -a`. End every commit message with exactly these two lines:

```
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J
```

## Task 1: the field, the drawings and the badge

1. `signups/models.py`: `SIGN_CHOICES` ("" «No sign» first, then the twelve of 2002 with their
   labels), `Category.sign` with verbose name «Sign», and `Category.sign_key` (2022).
2. `signups/migrations/0017_category_sign.py` (2028).
3. `signups/static/signups/signs.svg`: the twelve symbols, drawn by hand on a 24×24 grid, no
   paint attributes, at most 4,000 bytes (2003, 2030). Look at each one in Chromium at 16px,
   24px and 48px and redraw any that does not read as what it is.
4. `signups/templatetags/categories.py`: the ink function (2021) and the badge (2004, 2022,
   2030). `category_dot` returns the badge for a category with a sign, else today's dot.
5. Tests:
   - the contrast table;
   - the choices and their order;
   - an unknown sign shows nothing and the admin saves it as «No sign»;
   - the sprite's ids and cap;
   - the badge's markup with a colour, without a colour, and today's dot unchanged for a
     colour without a sign;
   - `makemigrations --check`.

## Task 2: the pages

1. `_category_row.html` and `_category_labels.html` (2023); `has_signs` in the home and
   session views (2024); the links in `home.html` and `session_detail.html`.
2. `signups/static/signups/signs.css`, at most 1,400 bytes (2025).
3. Tests:
   - pages without a sign are byte for byte the same; the whole-page hashes stay green;
   - the link only with a sign shown;
   - no new queries (the pinned counts stay);
   - the badge on the home row, the cards, the session facts and «More sessions»;
   - the month overview's dots are unchanged.
4. Check in Chromium on your own port:
   - home (list and picture cards) and a session page, at 390 and 1280, light and dark,
     and in forced colours (`forcedColors: 'active'` in the context);
   - the badge sits on the line of its name, with no wrap between them, in the row, on a
     card with three categories, and with «Larger text»;
   - axe finds nothing new;
   - nothing scrolls sideways.

   Record the numbers as your rulings.

## Task 3: the admin and the demo

1. `SignRadios`, `CategoryAdmin` (fields, radio_fields, `get_object`, `sign_column`),
   `CategoryBoxes` with the badge, and `Media` (2026).
2. `signups/demo.py` (2029).
3. Tests:
   - the category form's two radio groups, with the colour group still counting seven dots;
   - the list's columns;
   - the session form's boxes show a badge;
   - the demo's signs;
   - a club's own «Toddlers» keeps its sign.
4. README: one short paragraph under the categories part, saying what a sign is and where it
   shows.
5. `docs/test-tour.md`: one line in the categories step, to pick a sign and see it on the home
   page.

## Task 4: wrap up

1. Rebase onto the main line (`git rebase claude/brave-euler-0s28qv`), fix any conflicts, and run
   the whole suite once.
2. Write §5 "What was built" with your rulings.
3. Commit, and report:
   - the commit hashes;
   - every new user-facing English string, exactly, with its msgctxt if any;
   - the browser numbers;
   - the sizes of signs.svg and signs.css;
   - the suite's result line.
