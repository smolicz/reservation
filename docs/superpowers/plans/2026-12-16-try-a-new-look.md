# Round 57 plan: try a new look

Spec: `docs/superpowers/specs/2026-12-16-try-a-new-look-design.md` (Rulings 1301–1315,
builder check 1321–1334; where they differ, §5 wins). Implementer rulings: 1340a, 1340b, …
for any choice the spec leaves open; record each in the spec's §6 "What was built".

Ground rules: test first, RED before GREEN, for every task. Do not touch
`theming/static/theming/appearance-admin.js` (a test pins its hash and its 15600-byte cap).
Never run makemessages or compilemessages and never stage `locale/`; the main session does
the German. Stage only your own files by explicit path (never `git add -A`, `.` or
`commit -a`). Commit messages end with exactly the two attribution lines given in your
brief.

## Task 1 — the drawing (pure, node-tested)

Files: `theming/static/theming/look-mix.js` (new), `tests/test_look_mix.py` (new).

- The file starts `"use strict";` and wraps everything in an IIFE like `look-code.js`.
  Its pure part is exported under node (`if (typeof module === "object") return
  (module.exports = {...})`) before any DOM access.
- `GROUPS = {colours: ["accent", "second_colour", "background"], letters: ["font",
  "heading_font"], shapes: ["corners", "card_style", "header", "pattern"]}`.
- `toHex(L, C, h)`: OKLCH to `#rrggbb`, lowering C by 0.01 (never below 0) until every
  linear channel is within −1e-4…1+1e-4 (Ruling 1306, 1328). Its own copy of the maths.
- `draw(current, free, options, random)`: `current` maps the nine names to the form's
  values; `free` is the list of group keys the press may change; `options` maps each
  select's name to its option values; `random` returns 0 ≤ x < 1. Returns a new object of
  the nine values where only the free groups' fields are drawn, per Rulings 1306–1308,
  1330; "same" when the drawn heading equals the drawn text font (1307); second colour
  `""` or `#rrggbb` (1321). Draw again, at most 20 times, until a free field differs from
  `current` (1309); if none ever does, return `null` (1331).
- Node tests (run `node` with a small driver through `subprocess`, as
  `tests/test_look_code.py` and `tests/test_at_the_door.py` do; skip if node is absent the
  same way they do): values among the options; colours match `^#[0-9a-f]{6}$`; accents
  stay in gamut over many seeds; kept groups never change; at least one free field
  changes; "same"; pairs filtered by options and the even fallback; a seeded `random`
  gives the same look twice; `null` when the options leave nothing new.

## Task 2 — the box on the page

Files: `theming/templates/admin/theming/appearance/change_form.html`,
`theming/static/theming/look-mix.js`, `tests/test_look_mix.py`.

- The box (Rulings 1302, 1303, 1323, 1324, 1334), editors only (the template already
  knows when the form is editable: use the same condition as the ready-made styles or the
  look-code row; check `theming/admin.py` for the context it passes):
  `<section class="appearance-presets look-mix" aria-labelledby="look-mix-heading" hidden
  data-...>` with `<h2 id="look-mix-heading">Try a new look</h2>`, the help `<p>` (§5's
  1327 English: "Mixes the colours, the letters, the shapes and the header. Text size,
  dark mode, motion when scrolling and the home page stay as they are. Nothing is kept
  until you save."), a row with the two `<button type="button" class="button">`s, the
  `role="group"` keep row with three `<input type="checkbox" id=...>` + `<label for>`
  using the section msgids `Colours`, `Letters`, `Shapes and header`, and a
  `<p role="status" class="look-mix-said"></p>`. The words the script says go in
  `data-` attributes on the section: `data-mixed`, `data-back`, `data-none`.
- The script's tag goes after `look-code.js`'s, `defer` (1326).
- The page part (after the export): find the form via the box; bail out if any of the nine
  names is missing from `form.elements` (1322); move the box before
  `form.querySelector(".field-accent").closest("fieldset")` and unhide it; read options
  from each select; on "Try a new look": if `aria-disabled="true"` return after saying
  `data-none` when all three are ticked (1305, 1333); else `draw`; on `null` say nothing
  new (1331); else push `{field: value}` of the free groups' fields as they stood
  (at most 20, drop the oldest), write each differing field and fire `change` on a select
  and `input` on a text box, bubbling (1311, 1321); say `data-mixed`. On "Back": if
  disabled return; pop and write those fields back the same way; say `data-back` (1329).
  Keep `aria-disabled` current on load, on each tick's `change`, after each push and pop
  (1333). `addEventListener` only (1326). Say with the empty-then-50-ms pattern (1334).
- Page tests: the box, its h2, its words and its `data-` words for an editor; no box for a
  viewer; the box is no `<fieldset>` and its ticks have no `name`; the three tags in order;
  `look-mix.js` ≤ 5000 bytes; the script holds no words (copy `look-code.js`'s test);
  `tests/test_editor_sections.py` still passes unchanged.

## Task 3 — the look of the box, the browser check, README and tour

Files: `change_form.html` (CSS in its existing `<style>` block), `README.md`, the test
tour (find it: grep for "tour" in `docs/`), the spec's §6.

- CSS: the button row and the keep row wrap at 390 px; the keep row's ticks and labels
  are at least 24 px tall targets (WCAG 2.2 target size); `aria-disabled="true"` buttons
  look dimmed (`opacity:.55;cursor:not-allowed`) but keep their focus ring.
- Browser check with Playwright on your own server at port 8570 (start it with your
  worktree's DB; stop only your own process by PID): log in as an admin (at most 10 logins
  per 15 minutes), open the Appearance page at 1280 and 390 wide, check the box sits right
  before "Colours"; press "Try a new look" and see at least one of the nine fields change
  and the home preview iframe's `src` change; the look code changes and its "not saved"
  note shows; tick all three and see the button `aria-disabled` with the focus still on
  it; press Back until it is disabled and see the fields back at their saved values and
  the "not saved" note hidden; run axe on the page (axe at
  `/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`) with no
  new violations; no sideways scroll at 390. Save screenshots in your worktree's ignored
  scratch area or `/tmp/claude-0/s/869182837240/scratchpad/r57check/`, never in the repo.
- README: one short paragraph under the Appearance part. Tour: one step.
- §6 of the spec: what was built, files, tests, implementer rulings 1340a….
