# Round 58 plan: a cover that fits

Spec: `docs/superpowers/specs/2026-12-16-a-cover-that-fits-design.md` (Rulings 1401–1412,
builder check 1421–1438; where they differ, §5 wins). Implementer rulings: 1440a, 1440b, …
for any choice the spec leaves open; record each in the spec's §6 "What was built".

Ground rules: test first, RED before GREEN, for every task. Never run makemessages or
compilemessages and never stage `locale/`; the main session does the German. Stage only
your own files by explicit path. Commit messages end with exactly the two attribution
lines given in your brief. `signups/static/signups/site.css` must not change (a test pins
its hash and it is at 20190 of 20200 bytes).

## Task 1 — the field, the form and the theme

Files: `theming/models.py`, `theming/migrations/0023_cover_style.py`, `theming/forms.py`,
`theming/admin.py` (fieldsets), `theming/theme.py`, `tests/test_cover_style.py` (new),
`tests/test_editor_sections.py` (re-pin, Ruling 1422).

- `Appearance.CoverStyle` with `band` "Band across the page", `tall` "Large picture",
  `beside` "Beside the welcome text"; the field `cover_style` (default `band`) with the
  verbose name "How the picture sits" and the help of 1435; migration 0023.
- The form field and its saving exactly like `cover_focus` (1421); shown right after
  `cover_focus` for editors (1422).
- `Cover.style` with a default, set in `theme_from`; the effective style of 1430.
- Tests: the field and its default; the form saves it with and without an upload, and an
  absent value keeps the stored one; the editor shows it after the focus, a viewer not;
  not in `LOOK`; the look code, `look_of`, a saved style and a planned look leave it as is
  (1434); the effective style for each case of 1430.

## Task 2 — the home page and cover.css

Files: `signups/templates/signups/home.html`, `signups/static/signups/cover.css` (new),
`tests/test_cover_style.py`.

- Band: exactly today's markup (1403, 1429). Tall: `<div class="cover cover-tall">` (1426).
  Beside: no cover block; the picture inside the welcome section (1427, 1428), `sizes` per
  1432 (measure the real widths in task 4 and adjust the value and its test).
- `cover.css` per 1426, 1427, 1431, linked last, only for an effective tall or beside;
  every rule inside `@media screen`; ≤ 1500 bytes pinned.
- Tests: the three markups (the `<img>` keeps `srcset`, `width`, `height`, `alt=""`,
  `fetchpriority="high"`, `decoding="async"`, `object-position` in each); the link only
  when needed and last; band byte-identical to before (compare against the page rendered
  with `cover_style="band"` and with the field's default, and keep the existing cover
  tests green unchanged); the cap; beside with no card is band.

## Task 3 — the editor's preview

Files: `theming/admin.py` (preview params and first-preview dict),
`theming/static/theming/appearance-admin.js`, every test that pins its cap, length or hash
(1425), `tests/test_cover_style.py`.

- The three server changes and the three script additions of 1424, guarded for a viewer.
- Re-pin per 1425, each naming the ruling.
- Tests: the preview honours a valid `cover_style` param and ignores an invalid one; the
  first preview carries the saved style; the script's new lines are there; the cap 15800.

## Task 4 — the browser check, README and tour

- Your own server on port 8580 with your own database and a cover uploaded (use a real
  JPEG you generate with Pillow, landscape 1600×900, and one portrait 900×1200).
- For each style × {390×844, 768×1024, 1280×900} × {light, dark} × {list, picture cards}:
  screenshot; no sideways scroll; axe with no new violations; the welcome card's text
  contrast unchanged; for tall at 390 the first session heading is in view, and at a
  844×390 landscape phone the picture is at most 70% of the height; for beside the picture
  is beside the text from 48rem and above it below; print emulation hides the picture.
- The editor: change the select and see the home preview frame reload with the style.
- Measure the beside picture's real rendered widths and set `sizes` to match (1432).
- Screenshots in `/tmp/claude-0/s/869182837240/scratchpad/r58check/`, never in the repo.
- README: one short paragraph in the Appearance part. Tour: one step.
- §6 of the spec: what was built, files, tests, rulings 1440a….
