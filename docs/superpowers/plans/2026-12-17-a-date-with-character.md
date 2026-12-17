# Plan: round 97, a date with character

Spec: `docs/superpowers/specs/2026-12-17-a-date-with-character-design.md` (Rulings 5201–5214;
§3's 5221–5239 bind over §2; the main session's 5240–5259 bind over both). It is built after
rounds 88–96 and round 94's review fixes (4961a–f). §3 decided what this plan left open:
the migration is `0037_date_style` (5221); a filled date still writes `look4/` and the other
three styles write `look5/` (5222); the feels leave the date alone (5231, so task 7 below is
dropped); task 1 is one green commit (5242); caps per 5241. Where this plan and §3 differ, §3
wins. Before task 1:
- re-measure every cap and line number the spec quotes. If a fact changed, record a Ruling
  5260a… in §4.

Each task is test-first, with one commit per task. New tests go in `tests/test_date_style.py`
unless the task names another file.

Files that earlier rounds also touch (expect their changes there):
- round 94: models.py, forms.py, admin.py, change_form.html, appearance-admin.js, look-code.js,
  presets.py (`FEELS`), feel.js, choices.css, thumbs.py (`choice_colours`);
- round 93: preview-shows.js;
- round 95: base.html, poster.html, sheet.html, look_sheet.py;
- round 96: whatever its spec names;
- every round: README.md, docs/test-tour.md.

1. **The field (5201, 5206).**
   - `Appearance.DateStyle` and `date_style`, the 17th and last name in `LOOK`; `StoredLook`
     with default "filled"; `Meta.fields`; the Shapes fieldset after `buttons`; `_CHOICES`.
   - The migration `0037_date_style` (5221) with four AddFields.
   - `Theme.date_style` and `date_style_of`.
   - The `looks` list in appearance-admin.js (+13 bytes), `data-date_style` in
     change_form.html, `_NOT_IN_A_STYLE`, and `_DIFFERENCES` with its four labels.
   - In the same commit, every test that moves for a new look field (5214, «Existing»), except
     the look codes.
2. **Look codes (5207).** `look5/` in look_code.py and look-code.js (+49 bytes; cap 4,000 in
   four pins), `OLD_PREFIXES`, the message, the README example, and every `look4/` in the
   tests. A node test that look1/ to look4/ give filled.
3. **The pages (5202, 5203, 5205).**
   - `signups/static/signups/date-tiles.css`, copied from the spec (cap 2,800, no colour
     literal), and base.html's attribute and link.
   - Tests: the existing page hashes pass untouched; for each non-filled style, a page equals
     the filled page once the attribute and the link are removed exactly once (home list and
     cards, session, confirm, manage, both previews); the cap and the no-literal check.
4. **In Chromium (5212).**
   - The matrix of 5212, plus a called-off session page and each header, pattern, edge and
     card value at least once. A true 320 px with scrollbars hidden (Ruling 4371a).
   - Checks: no sideways scroll; glyphs inside the circle; no title broken inside a word;
     computed contrast ≥ 4.5; the card title ≥ 12 px under the tile.
   - Text spacing (1.4.12); forced colours keep the lines; print screenshots.
5. **The poster (5204).**
   - The attribute and the second `<style>` only when not filled.
   - Tests: equivalence with filled; one A4 page for each style, in German and English, for an
     open and a called-off session.
   - A test that the share picture and link card bytes do not depend on `date_style`.
6. **The editor (5208).**
   - The tenth `ChoiceCards` group and its samples in choices.css, with the new cap.
   - `choice_colours` gets `--lc-date…` through the shared palette helper; `look_thumb`'s output
     stays the same.
   - preview-shows.js MAP; the preview URL takes `date_style`.
   - Tests: the markup, POST of each value, the viewer's text, colour equality with the theme
     CSS, axe on the editor.
   - Measure the editor's height at 1280 px before and after (must grow under about 100 px).
7. **Dropped by 5231 — «Wirkung» (5209).** `FEELS` gets six keys with four different dates; feel.js `NAMES` and
   `data-date_style`; «Wie vorher» and «Wirkung: X» over six fields; the new help msgid.
   Round 94's tests change to match.
8. **What leaves it alone (5210).**
   - A test that «Try a new look» and «Zurück» leave `date_style` as it was, and that the
     1,200-draw digest and `CURRENT` do not change.
   - A test that ready-made styles do not set it.
   - Thumbnails are not touched.
9. **The look sheet (5211).**
   - The fifth Shapes cell with the tile and its name; five columns in print and at ≥ 60rem.
   - Test: the widest German look stays on one A4 page in every style.
10. **Words (5213).**
    - English msgids with Translators comments, and `tests/test_german_round97.py` (xfail)
      holding 5213's German.
    - The README item «Dates» after «Your own font for headings», and the docs/test-tour.md
      step.
11. **§4.** What the builder decided (Rulings 5260a…), with the sizes as built: date-tiles.css,
    choices.css, feel.js, look-code.js and appearance-admin.js.
