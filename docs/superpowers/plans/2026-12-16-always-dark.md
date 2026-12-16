# Plan: round 40, always dark

Spec: `docs/superpowers/specs/2026-12-16-always-dark-design.md` (Rulings 528–537 and
538–545; §6 wins over §3 where they differ). Test first in every task; one commit per
task. Built on top of round 38 (its migration and its `site.css` cap of 19800).

German is not part of this plan. German is the compiled default language, so every test
that asserts English text sends `HTTP_ACCEPT_LANGUAGE="en"`.

## Task 1 — the choice and `Theme.mode`

- `Appearance.DarkMode.ON` and the new help text (Rulings 528, 545); migration
  (Ruling 544); update the help-text pin in `tests/test_dark_mode_editor.py`.
- `Theme.mode` replaces `Theme.dark_mode` (Rulings 529, 538); unknown values read as
  `"auto"`.
- Tests: `Theme.mode` for "auto", "off", "on" and an unknown value.

## Task 2 — the members' pages

- `theming/context.py`: always dark gets `css_for_mode("dark", only=True, text=True)`.
- `base.html`: `data-mode="dark"`, one theme-color meta with the dark header colour,
  `<meta name="color-scheme" content="only dark">`; preview mode still wins (Rulings
  530, 531, 539).
- The manifest's colours (Ruling 541).
- Tests for each, and that always light and follow the device render byte-for-byte as
  before (compare against the current output in the test).

## Task 3 — print is always light (every mode)

- The theme CSS of every mode ends with a `@media print` light palette; `site.css`'s two
  dark blocks become screen-only (Ruling 540). Re-measure `site.css` against the cap.
- Tests: the print block is present in all three modes' CSS; `site.css` structure.
- Browser check: `page.emulateMedia({ media: 'print', colorScheme: 'dark' })` on the
  session page in follow-the-device and always-dark modes: body text colour is dark on a
  light background (compute contrast from `getComputedStyle`).

## Task 4 — the editor

- The preview headings «Light mode (not shown)» / «Dark mode (not shown)» from the
  saved value (Ruling 542).
- The earlier-look label «Always dark» with the «earlier look» context (Ruling 543).
- Tests for both; `tests/test_first_steps.py` gains `{"dark_mode": "on"}` where it lists
  look changes.

## Task 5 — browser check

- Playwright (preinstalled): home, session page and sent page with always dark at 390
  and 1280, with the device light and dark: identical dark rendering, form controls dark
  (`color-scheme`), no sideways scroll; axe-core 0 violations
  (`/tmp/claude-0/s/869182837240/scratchpad/axe/node_modules/axe-core/axe.min.js`);
  the editor's preview headings after saving each mode.
- README: «Always dark» in the Appearance section's dark-mode sentence.

Finally run the full suite: `DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
