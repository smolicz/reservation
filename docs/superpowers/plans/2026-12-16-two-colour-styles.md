# Plan: round 29, ready-made styles with two colours and two fonts

Spec: `docs/superpowers/specs/2026-12-16-two-colour-styles-design.md` (Rulings 329–336
and 350; §7 binds and replaces §6's numbers). Start from the working branch after round
28 (a font for headings) is merged. Tests first. Commit after each task. Full suite at
the end. Do not touch `locale/`.

1. **Data.** `theming/presets.py`: `second_colour` and `heading_font` on all nine
   entries; Alpine, Meadow and Harbour as in spec §2 (header key `colour` or `light`).
   Tests: nine styles in order; the old six unchanged in every old key and carrying
   `""` and `"same"`; the new three exactly as in §2; Ruling 331's contrast (on the
   edge colour, against page and card, light and dark, plain and tinted) and its 60°
   hue distance. Update the lists of six in `test_appearance_admin.py`,
   `test_fonts_everywhere.py`, `test_header_style.py` and `test_palette.py`.
2. **Buttons and swatch.** `change_form.html`: both attributes from the entry; the split
   swatch only when the entry has a second colour, the six old swatches byte-for-byte.
   Tests: each button's attributes; the gradient on the new three only; attribute order;
   invert the "no style carries…" tests in `test_second_colour.py` and
   `test_heading_font.py`.
3. **Names.** `_preset_named` compares both fields; Ruling 350 in the label builder (no
   heading or second-colour part after a style's name). Tests: a look equal to Alpine is
   "Alpine"; Alpine without its red, or with Modern headings, is named by its parts; the
   two Forest tests now expect "Forest".
4. **Script comments.** Correct the two stale comments in `appearance-admin.js` only if
   the file stays under its 15360-byte cap.
5. **README.** The list of styles (nine, with a line on the new three) and the lines on
   what the styles set.
6. **Browser check** (Chromium via `require('playwright')`): the nine buttons at 1280 px
   and 390 px (wrap, no sideways scroll); the split swatches; clicking Alpine sets the
   club colour, the second colour, Modern text and Classic headings, and the preview
   follows; clicking Forest afterwards clears both; forced colours keep the swatch
   borders; axe-core on the Appearance page. Report msgids, results and screenshot paths.
