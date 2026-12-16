# Plan: an edge for the header (round 61)

**Spec.** `docs/superpowers/specs/2026-12-16-an-edge-for-the-header-design.md`, Rulings 1701–1745.

**Your rulings.** Record each decision of your own as Ruling 1750a, 1750b, and so on, in a new
§4 "What was built" at the end of the spec.

**Work in your worktree only.** Write a test, see it fail, make it pass. Then run the touched
test files, and finally the whole suite once:

```
DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider
```

It takes about 10 minutes. Run it in the background into a file, and do not edit files while it
runs.

**Do not touch the translations.** Never run makemessages or compilemessages, and never stage
anything in `locale/`. Put user-facing strings in `gettext`/`_()` calls, not in f-strings. The
main session writes the German.

**Committing.** Stage only your own files, by explicit path. Never use `git add -A`, `.` or
`commit -a`. End every commit message with exactly these two lines:

```
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J
```

## Task 1: the field, the theme and the stored looks

1. In `theming/models.py`:
   - Add `Appearance.Edge` (STRAIGHT "straight", CURVE "curve", SLANT "slant", WAVE "wave"),
     with the labels "Straight", "Curve", "Slant", "Wave".
   - Add the field `edge` after `pattern`, with verbose name "Edge of the header", default
     straight, and help "Seen with the header in the club colour.".
   - Append "edge" to `LOOK`, as its 14th entry.
   - Add `StoredLook.edge = CharField(max_length=10, default="straight")`, with no choices.
2. Write one theming migration that adds the field to Appearance, EarlierLook, SavedStyle and
   PlannedLook. Number it after the latest one on the branch.
3. In `theming/forms.py`, add "edge" to `Meta.fields` right after "dark_mode". Fix every test
   whose look dicts or field slices break (Ruling 1723).
4. In `theming/theme.py`:
   - Add `Theme.edge = "straight"`.
   - In `theme_from`, set the effective edge (Ruling 1702).
   - Update the comments that say "thirteen".
5. Tests:
   - Light header gives straight.
   - Colour gives the stored value.
   - An unknown value gives straight.
   - Saved styles, earlier looks and planned looks keep the stored edge; old rows read as
     straight.

## Task 2: the page

1. In `base.html`, after `{% block scripts %}{% endblock %}` and before `{% block motion %}`,
   add a link to `signups/edge.css`. Add it only when `theme.edge` is set and not straight.
2. On the header, add ` edge-{{ theme.edge }}` under the same condition.
3. Write `signups/static/signups/edge.css` (Rulings 1704–1707, 1729). Keep it at most 1,600
   bytes, with every rule inside `@media screen` and the mask `@supports` guard, and a
   `forced-colors: active` block that takes the mask off (Ruling 1746). Shape tiles go in `theming/static/theming/edges/` as `curve.svg`,
   `slant.svg` and `wave.svg`. Use small hand-written SVGs, opaque (black) where the band
   shows.
4. Tests:
   - Every page with the straight edge is byte for byte the same, before and after. Compare
     against the old base.html lines, as `test_cover_style` does for home.html.
   - The link and the class appear only for a coloured header with a shape.
   - edge.css: its cap, its guards, and no `left`/`right` words beyond `right` in tile
     positioning if you need it. Ruling 1730 allows physical sides.
   - The SVG files exist and are small.
   - The previews contain the link (Ruling 1712).
   - The 500 page and the printable pages do not.
5. Check it in Chromium yourself on your own port 8610:
   - 390 and 1280 wide, light and dark;
   - each shape with a notice, with a cover band, with the large cover, and with neither;
   - keyboard focus on the brand with the wave.

   Measure that nothing scrolls sideways, and that the band's text sits where it did with the
   straight edge (same y for `.brand`). Record the numbers as your rulings.

## Task 3: the look code, the editor and «Try a new look»

1. `look_code.py` and `look-code.js`: write `look2/` with 14 values, read `look1/` (13
   values, straight edge), and refuse anything else (Rulings 1708, 1726). Update the tests
   that pin codes.
2. `theming/admin.py`:
   - `_CHOICES` gets edge.
   - `_DIFFERENCES` gets edge labels: «Straight edge», «Curved edge», «Slanted edge», «Wavy
     edge», with `pgettext_lazy("earlier look", …)`.
   - Update `_NOT_IN_A_STYLE` and its docstrings.
   - In the «Shapes and header» fieldset, put "edge" after "pattern".
3. `change_form.html`: add `data-edge` to the saved-style and earlier-look buttons.
4. `appearance-admin.js`: add "edge" to `looks`. It must stay within its cap (16,700). Update
   the pinned hash and length tests.
5. `look-mix.js`: follow Ruling 1710, with a cap of 5,500. Update the cap test and add tests
   with the fake DOM:
   - The draw gives a light header a straight edge.
   - The draw can give a coloured header any shape.
   - Back undoes the edge.
6. README: under the Appearance section's header/pattern part, add one short paragraph on
   **Edge of the header**.

## Task 4: wrap up

1. Run the whole suite once.
2. Write §4 "What was built" in the spec with your rulings.
3. Commit. Report:
   - commit hashes;
   - every new user-facing English string, exactly, for the German;
   - the browser numbers;
   - edge.css's size, and the JS sizes.
