# Plan: round 27, a second colour

Spec: `docs/superpowers/specs/2026-12-16-second-colour-design.md` (Rulings 279–290; §8
binds). Start from the working branch after round 25 (picture cards) is merged. Tests
first. Commit after each task. Full suite at the end. Do not touch `locale/`.

1. **Model and palette.**
   - The field on `Appearance` and `EarlierLook`, and migration `0010_second_colour`.
   - Normalise and refuse in `save`.
   - `Palette` fields and `build_palettes(..., second=None)` with the §8.10 rules.
   - Tests on the contrast guarantees for the sample colours (light and dark, plain
     and tinted).
2. **Theme and CSS.**
   - `Theme.second_colour`, and `theme_from` ignoring invalid values.
   - Emit the three properties in both blocks only when set (§8.2).
   - In `site.css`, the date tile and the chosen chip use the fallbacks. Same in
     `cards.css`.
   - Raise the caps.
   - Tests: byte-identical CSS without a second colour, both blocks with one, and the
     cards ring.
3. **Admin.**
   - Field order after `accent`, with help.
   - The None button; the preview branch; the comparisons (§8.5).
   - Earlier-look label and restore. `_preset_named`.
   - Ready-made styles clear it.
   - The first-steps loop skips it.
   - Update the pinned tests named in §8.
4. **Script.**
   - The `second` handling, the OKLCH functions with the export guard, the suggestion
     row from the live colour plus the logo and cover colours, and the None button.
   - A node-run pytest of the pure functions.
   - Raise the script caps.
5. **Browser check** (by hand, Chromium via `require('playwright')`):
   - choose a second colour, see the preview's date tiles change, save;
   - home (list and cards) and session page at 390 px and 1280 px, light and dark;
   - axe;
   - the suggestion row follows a change of the club colour;
   - None clears it;
   - an earlier look restores it;
   - a ready-made style clears it.

   Report msgids, results and screenshot paths.
