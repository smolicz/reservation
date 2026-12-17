# Plan: round 86, the look on one sheet

Spec: `docs/superpowers/specs/2026-12-17-the-look-on-one-sheet-design.md`
(Rulings 4101–4149; §3 binds over §2). Built on top of round 85. Each task test-first.

1. **The theme.** `Theme.accent_colour` (set in `theme_from`); `Theme.button_colours(palette)`
   if round 84 has none (4142). Tests: the field for a default and a chosen colour; every
   theme's CSS unchanged (the existing hash pins).
2. **The context.** `theming/look_sheet.py`: `sheet_context(appearance_row)` returns the
   swatches (4123), the dark swatches (4131), the grid (4125, truncated ratios as strings),
   the fonts with `FONT_SOURCES` (4126, 4141), the logo facts (4127), the shapes (4128) and
   the plan note (4122). Pure functions, no request. Tests: the colours equal
   `theme_from(row)` for the looks of 4137; the yellow/grey/black notes; the grid's
   truncation, levels, marks and the «as chosen» row; `FONT_SOURCES` against `FONT_FACES` and
   the OFL files' first lines; sizes against `site.css`.
3. **The page.** `AppearanceAdmin.sheet`, the URL, the object-tools link, `sheet.html`
   (stand-alone, like the poster), the inline copy script (4130). Tests: permissions (4137),
   the link for viewers and editors, POST 405, `?accent=` ignored, a running plan's note,
   downloads (`download=` names, icons 200 `image/png`), the logo tiles and plates, no logo.
4. **In Chromium.** One A4 page in print emulation for three looks plus the worst case of
   4144; `print-color-adjust: exact`; toolbar and Copy buttons hidden in print; Copy
   hidden without a clipboard, and a click writes the HEX; no sideways scroll at 1280 and
   390; screenshots at deviceScaleFactor 2 (light, yellow, always dark, and the print PDF).
5. **Words.** README line and the test-tour step (4146); `tests/test_german_round86.py`
   xfail («German written by the main session», 4148), holding the msgids of 4132 and the
   title «Ihr Erscheinungsbild auf einem Blatt».
6. **What the builder decided.** §4 with Rulings 4150a….
