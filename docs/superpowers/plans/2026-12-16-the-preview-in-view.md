# Plan: the preview in view on a laptop (round 70)

Spec: `docs/superpowers/specs/2026-12-16-the-preview-in-view-design.md` (Rulings 2601–2607,
builder check 2621–2629; where they differ, 2621–2629 win; 2629 replaces 2602).
Implementer's own rulings 2650a….

Test first; commit per task, staging files by explicit path.

## Task 1 — the container and the two columns (2601, 2603, 2604, 2606, 2621, 2625, 2626, 2629)

- `theming/templates/admin/theming/appearance/change_form.html`, first `<style>` block: replace
  `@media (min-width: 1400px){…}` by `#appearance_form{container:appearance / inline-size}`
  and `@container appearance (min-width: 54rem){…}` holding the grid
  (`.appearance-editor{display:grid;grid-template-columns:minmax(0, 1fr) minmax(24rem, .8fr);gap:2rem;align-items:start}`),
  the sticky rule, `.appearance-jump{display:none}` and Ruling 550's three rules verbatim,
  each rule on its own line, the block closed by `\n}`.
- Rewrite `tests/test_editor_sections.py`'s wide-layout tests (2626).

## Task 2 — nothing overflows the fields column (2605, 2624)

- The four rules of 2624 inside the container block, each on its own line, plus
  `min-inline-size:0` for the welcome text's textarea. Tests: each rule present in the block.

## Task 3 — buttons that breathe (2607, 2627)

- `padding:10px 15px` inside `.look-mix .button{…}` and `.look-code-row .button{…}` in the
  editor and `.attendance-no-shows .button{…}` in `signups/templates/admin/signups/attendance.html`.
  Tests: each rule's body has the padding (by pattern), and `test_look_mix.py`'s `rule()`
  still finds exactly one rule.

## Task 4 — README and the test tour

Reword «about 1400 pixels» in `docs/test-tour.md` and the README's editor paragraph if it
names the width: the previews sit beside the fields «wherever there is room, on most
laptops too; fold the admin menu away («) for more room».

## Task 5 — browser check (own server on port 8668)

At windows of 1,024 (menu open and folded), 1,280 (open and folded), 1,366, 1,440, 1,536 and
1,920: the form's width, whether two columns, the preview column's x and width, sticky after
scrolling to the colours, «See the previews» hidden or shown, no clipped field (compare each
`.form-row`'s scrollWidth with its clientWidth) and no sideways scroll; with a logo, a cover
and two own styles. The notice's date pop-up opens at its field. axe on the editor at 1,280.
The four buttons' padding measured (15 px sides). Screenshots of the editor at 1,280 and
1,440 scrolled to the colours. Stop the server by its PID.

## Task 6 — full suite in the worktree, then report

`DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
