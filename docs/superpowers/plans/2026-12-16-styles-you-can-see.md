# Plan: styles you can see (round 69)

Spec: `docs/superpowers/specs/2026-12-16-styles-you-can-see-design.md` (Rulings 2501–2508,
builder check 2521–2530; where they differ, 2521–2530 win). Implementer's own rulings
2550a….

Test first; commit per task, staging files by explicit path.

## Task 1 — the picture's data (2502, 2504, 2521, 2522, 2525, 2530)

- `theming/thumbs.py`: `look_thumb(values: dict) -> dict` with `vars` (the custom
  properties as one `style` string, each a `#rrggbb` or a px number from a table) and
  `classes` (a space-joined string from whitelists: text font, heading font, header
  colour/light, edge shape or none, card style, glow). Inputs are a look's values as the row
  dicts hold them (or a preset's seven, with the defaults for the rest).
- Tests (`tests/test_look_thumb.py`): the default look; a club header with a curve; a light
  header with a curve (straight); outline and bold cards; round and square corners; a second
  colour and none; tinted; glow (and a glow that does not pass: the page colour); «Always
  dark» (the dark palette); paper or any unknown background → plain; an invalid accent →
  the default accent's palette; unknown font, heading «same», unknown corners, unknown card
  style, unknown edge → their fallbacks; `font="<u>"` never reaches the output; no query.

## Task 2 — the include and the rows (2501, 2506, 2508, 2521, 2524, 2529)

- `theming/templates/admin/theming/appearance/_look_thumb.html`: the picture, `aria-hidden`,
  in place of each `.appearance-swatch` in the three rows; before the label.
- `theming/admin.py`: a `thumb` key on each row of `saved_styles_for_row` and
  `earlier_looks_for_row`; `context["preset_rows"]` (or similar) pairing each preset with its
  thumb, built per request. The buttons' `data-*` attributes and labels: unchanged.
- Rewrite the tests that pin the dot (spec 2524 lists them) to pin the picture instead;
  keep every count and absence test in the ready-made section green (no `data-`, no
  `logo_alone`, no `class="appearance-preset"` in the include's output).
- A new test: the editor's query count is the same with none and with six own styles and
  six earlier looks.

## Task 3 — look-thumb.css (2503, 2505, 2523, 2526, 2527, 2528)

- `theming/static/theming/look-thumb.css` ≤ 3,600 bytes: the four latin `@font-face` rules
  (relative `fonts/…` paths, weight ranges, swap); the picture (64 × 44, border in
  `var(--body-quiet-color)`), page, glow, band (+ top line for the light header), the edge
  masks inside `@supports` like `signups/static/signups/edge.css`, card (radius, soft
  shadow, outline, bold line and offset shadow), «Aa», bar, dot; forced colours.
- Linked in `change_form.html`'s `extrastyle` only. Tests: cap; linked once on the editor;
  on no other admin page and no member page; no `http`; the font paths and edge paths it
  names exist on disk.

## Task 4 — README and the test tour

A short README paragraph and a sentence in the test tour's ready-made-styles step.

## Task 5 — browser check (implementer, own server on port 8660)

The editor with nine ready-made styles, six own styles (varied: bold, outline, round, glow,
wave, always dark) and a few earlier looks: screenshots of the three rows at 1280 and 390,
in the light and dark admin themes, at deviceScaleFactor 2 for one sheet; forced colours
(`forcedColors: 'active'`); axe on the editor; Tab to a style button, the focus ring
unchanged; a click still applies the look. Stop the server by its PID.

## Task 6 — full suite in the worktree, then report

`DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
