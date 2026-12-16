# Plan: point at the preview (round 65)

**Spec.** `docs/superpowers/specs/2026-12-16-point-at-the-preview-design.md`: Rulings 2101–2110,
amended by the builder check's 2121–2136 (these win where they differ).

**Your rulings.** Record each decision of your own as Ruling 2150a, 2150b, and so on, in a new
§5 "What was built" after §3, before the sources.

**Work in your worktree only.** Write a test, see it fail, make it pass. Run the touched test
files as you go, and the whole suite once at the end, in the background into a file. Do not edit
files while it runs.

**Do not touch the translations.** Never run makemessages or compilemessages, and never stage
anything in `locale/`. User-facing strings go in `{% translate %}` or `gettext`, never in the
script.

**Committing.** Stage only your own files, by explicit path. Never use `git add -A`, `.` or
`commit -a`. End every commit message with exactly these two lines:

```
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J
```

## Task 1: the marks

1. Add the `data-pick` and `data-pick-label` attributes of 2123, each inside `{% if preview_mode %}`,
   in `base.html`, `home.html` and `session_detail.html`.
2. Tests:
   - each key and its label appears in the preview pages, per page and per layout (list and
     cards; each cover style);
   - real pages carry none;
   - the real-page hash tests stay green;
   - re-pin the two preview pages in `test_motion.py`;
   - loosen the header test in `test_appearance_admin.py`.

## Task 2: the script and its sheet

1. Write `theming/static/theming/pick.js`, at most 2,200 bytes:
   - In the preview: the box, the pointer, and the message (2121, 2122, 2125, 2131).
   - In the editor: the listener, the scroll and focus, the highlight, and the hint (2125,
     2126, 2128).

   Write it as one IIFE, with no words a user reads.
2. Write `theming/static/theming/pick.css`, at most 900 bytes (2122).
3. Add the links (2127), the hint and the `.appearance-picked` rule to the change form.
4. Tests:
   - the caps;
   - no external URLs;
   - the order of the scripts;
   - the map's ids match the editor's real fields: all nine for an editor, none for a
     view-only user.

   Use the fake-DOM approach other script tests in `tests/` use (look for how `look-mix.js` is
   tested with node), so the script's logic is tested:
   - smallest area wins;
   - no message outside a frame;
   - a message from another origin or another window is ignored;
   - an unknown key is ignored;
   - focus and highlight go to the right row.

## Task 3: the browser

Check in Chromium on your own port:
- Log in once. Open the Appearance editor at 1440×900 and at 1280×900, where the previews sit
  under the form.
- Point at each part of the home preview, light and dark, list and cards, each cover style.
  Then the session-page preview. Screenshot the box and its tag on a few parts, at
  deviceScaleFactor 2, into `/tmp/claude-0/s/869182837240/scratchpad/r65/`.
- Click each part. Check the field is focused, in view and highlighted.
- Repeat with reduced motion, and with forced colours.
- Log in as a view-only staff user, if the tests make one (look for how
  `test_appearance_admin.py` does it), or create one with view permission only. Check there is
  no outline and no hint.

Record the numbers and anything surprising as rulings.

## Task 4: wrap up

1. README: one sentence in the Appearance part.
2. `docs/test-tour.md`: one line in the Appearance step: «click the header in the preview».
3. Rebase onto the main line (`git rebase claude/brave-euler-0s28qv`), fix conflicts, and run the
   whole suite once.
4. Write §5. Commit, and report:
   - the hashes;
   - every new user-facing English string, exactly;
   - the browser numbers;
   - the sizes of pick.js and pick.css;
   - the suite's result line.
