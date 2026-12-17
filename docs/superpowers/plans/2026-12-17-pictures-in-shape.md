# Plan: round 98, pictures in shape

**Spec:** `docs/superpowers/specs/2026-12-17-pictures-in-shape-design.md` (Rulings 5301–5315).
§3's 5321–5339 bind over §2, and the main session's 5340–5359 bind over both.

**Built after rounds 88–97**, on the integ branch once round 97 is merged (5342). Round 96 adds no migration and no look field. §3 settles what this plan left open: the feels leave the shape alone (5323, so any task that changes `FEELS` or feel.js is dropped); `look6/` only for a shape other than «as the corners» (5322); the crop is bounded by pixel area (5324, task 3); no `:has()` join in the sample (5321); caps per 5334, re-measured on the real base (5341); task 1 is one green commit with 5339's test updates (5342).

**Before task 1.** Re-measure every cap, byte count and line number the spec quotes on the
tree with round 97:
- appearance-admin.js (17,569 expected), look-code.js (3,989), feel.js, choices.css,
  preview-shows.js;
- the migration number (0037_date_style expected), the look-code prefix (`look5/`
  expected), and `len(LOOK)` (17 expected).

If a fact changed, record a Ruling 5360a… in §4 and follow the spec's fallback (5308, 5309).

**Files earlier rounds also touch, so expect their changes there:**
- theming/models.py, admin.py, forms.py, theme.py, look_code.py and presets.py (`FEELS`);
- look_sheet.py, sheet.html and change_form.html;
- appearance-admin.js, look-code.js, feel.js, choices.css and preview-shows.js;
- signups/templates/signups/base.html (97's `data-dates`), home.html (87, 91) and
  session_detail.html;
- the README and docs/test-tour.md.

**How each task runs.** Each task is test-first, one commit per task. New tests go in
`tests/test_picture_shape.py` unless named. Chromium tests use round 96's VISIT (Ruling
5106).

The draft's scripts and CSS (`/tmp/claude-0/s/869182837240/scratchpad/r98/pic-shapes.css`,
`choices-pictures.css`, `measure.js`, `checks.js`, `sheetfit.js`) may be read and adapted.
Read them before copying anything.

1. **The field and the codes (5301, 5308, 5309).**
   - `PictureShape` with `pgettext_lazy("picture shape", …)` labels and the help text;
     `picture_shape` 18th in `LOOK`; `StoredLook.picture_shape`.
   - Migration 0038 with four AddFields.
   - `Theme.picture_shape` and `picture_shape_of`.
   - `look6/` in look_code.py and look-code.js, with cap 4,100 in the four pins.
   - Re-pin «seventeen», `len(LOOK)` and the `look5/` strings.
2. **On the pages (5302, 5305).**
   - The `<html>` attribute; `pic-shapes.css` (cap 1,300) linked on home and on a session
     page with a picture.
   - The equivalence tests: every page equals «Wie die Ecken» minus the attribute and the
     link.
   - The existing page hashes pass untouched.
   - The selector test: no link or card is shaped.
3. **Measured in Chromium (5303, 5304, 5306, 5307).**
   - The hit-test grid: ≤ 12 % hidden and 0 % of the inner two thirds, on the 13 frames ×
     3 shapes × 3 corners.
   - Boxes and page height unchanged; no sideways scroll at 320.
   - The focus band pixel-identical at 390 and 1280.
   - The panel's pattern clipped.
   - Forced colours (the slanted spotlight panel whole); print (the hero shaped).
   - Dark, always dark and the «Club colours» tint.
   - The cover unchanged for all four values.
   - Record one frame of the card-to-page flight in §4.
4. **The editor (5308, 5310).**
   - Meta.fields; the fieldset after `date_style`; `_CHOICES`.
   - The eleventh `ChoiceCards` group with its CSS samples and the corners `:has()` join;
     the choices.css cap; measure the editor at 1280 before and after (growth < 120 px).
   - appearance-admin.js `looks` (+20 bytes, cap 17,600).
   - `data-picture_shape` in change_form.html.
   - The MAP entry; POST of every value; the viewer's words; axe in the light and the dark
     admin.
5. **Looks (5308, 5311, 5313).**
   - `_NOT_IN_A_STYLE`, `_DIFFERENCES` and `_EARLIER_ORDER` with the four labels.
   - `FEELS` with seven keys (four different shapes); `feel.js` `NAMES` and its cap; the
     new «Wirkung» help msgid.
   - Round trips through styles, plans, earlier looks and «Compare».
   - «Try» and «Zurück» leave it alone.
6. **The sheet (5312).**
   - The sixth cell «Bilder» with `.shape-picture` in the saved shape and in
     `print-color-adjust: exact`.
   - Six columns in print and from 60rem, three from 40rem.
   - One A4 page in German and English.
7. **Words (5314).**
   - English msgids with Translators comments.
   - `tests/test_german_round98.py` as xfail.
   - The README item «Pictures in shape».
   - One step in the test tour.
8. **§4.** What the builder decided (5360a…), and every test that moved.
