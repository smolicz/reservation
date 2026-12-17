# Plan: round 94, choices you can see, and a feel in one click

Spec: `docs/superpowers/specs/2026-12-17-choices-you-can-see-design.md`
(Rulings 4901–4942; §3 binds over §2). Plan file:
`docs/superpowers/plans/2026-12-17-choices-you-can-see.md`.

**Built after round 93**, and so after rounds 85–88. Before task 1, `git log` the files below
for rounds 89–93 and re-measure every cap named here. Each task is test-first; new tests go in
`tests/test_choice_cards.py` unless named.

**What it builds on from round 93:**

- `preview-shows.js` follows the radio cards with no change. It takes names from `focusin`
  and from the previews' addresses, never from `.options`. A focused card shows its part, and
  a set's press (five fields) shows the top of the page.
- Round 93's deleted `before(box)` line (47 bytes) pays for `look-mix.js`'s radio fix under
  its 8,350 cap.
- Round 93's «Zuletzt verwendet» labels (`_EARLIER_ORDER`, at most three) gain «Wirkung: …».
- «Übersicht» shows a set's whole effect, edge and buttons together.
- The «Vorlagen» section now holds styles, the new «Wirkung» row, own styles, history, and
  then «Try a new look» right below: the whole-look tools together.

**Files this round touches that rounds 85–88 also touch:**

- `theming/forms.py`: round 87's `session_tint`; round 88's `heading_style` in `Meta.fields`;
- `theming/admin.py`: round 85 (labels, notes), round 86 (`get_urls`), round 87, round 88
  (fieldsets, `_DIFFERENCES`);
- `theming/thumbs.py`: round 85's `header_of` band;
- `theming/templates/admin/theming/appearance/change_form.html`: all four;
- `appearance-admin.js`: rounds 87 and 88 (17,575 of 17,600);
- `look-mix.js`: round 85;
- `look-code.js`: round 88 (`look4/`, about 3,879 of 3,900);
- `README.md` and `docs/test-tour.md`.

`theming/presets.py` gains `FEELS`. No round of 85–88 changes it.

1. **The scripts read radio groups first (4906)**, so no later commit breaks the editor.
   - The node harnesses of `appearance-admin.js`, `look-mix.js` and `look-code.js` get a
     radio-group stand-in. Each existing test runs with a select and with a group, and fails
     first.
   - Then the three changes of 4906.
   - Re-pin `appearance-admin.js`'s SHA and length, `test_earlier_looks.py`'s `.options`
     strings, and `look-code.js`'s cap (3,950). `look-mix.js`'s size goes under 8,350.
   - Chromium, still with selects: every editor test passes unchanged.
2. **The widget and the bound field (4902–4904).**
   - `ChoiceCards`, its two templates, and the `BoundField` subclass.
   - Then switch the nine fields in `AppearanceForm`.
   - Django tests first:
     - markup per field: fieldset, legend, ids, `for`, `tabindex="-1"`, `aria-describedby`
       only with help, and the pattern's notes inside the help;
     - POST round trips of every value;
     - a viewer's readonly words;
     - `pick.js`'s three ids find a fieldset.
   - Then re-pin the «select» tests of 4914 and `test_editor_sections.py`'s fieldset counts and
     field order (counts of `<fieldset class="module`; names read once).
3. **The samples (4905).**
   - `choice_colours(look)` in `thumbs.py`, with Python tests: the same palette as
     `look_thumb`, a tinted fill from `button_tint`, the band and pattern tone per header,
     and a left-out pattern drawn plain.
   - The `--lc-…` properties in the editor's inline style. They go outside the SHA-pinned
     `@container` block; assert `WIDE_SHA256` holds.
   - `choices.css` (cap 5,000, its `@font-face` names in `look-thumb.css`), linked for
     editors after `look-thumb.css`.
   - Chromium tests:
     - every card at least 44 × 44 at 1280 and 390;
     - the legend in the label column from 768 px;
     - keyboard: Tab to the checked card, arrows choose, the preview follows;
     - the focus outline measured;
     - the accessibility tree via CDP: a group named by its legend and described by its help,
       radios named by their words;
     - forced colours;
     - axe on the editor, light and dark admin;
     - screenshots of the nine groups for §4.
4. **«Wirkung» (4907–4911, 4913).**
   - `FEELS` in `presets.py`.
   - The row in the «Vorlagen» section, with `look_thumb({**saved, **set})` per button.
   - `feel.js` (cap: built size rounded up, at most 1,500), linked for editors after
     `look-mix.js`.
   - Tests first:
     - **Django:** the four sets, five keys each, values in the choices, bold buttons only
       with bold cards; the row and the script only for editors;
     - **node:** which set is pressed; «Wie vorher» keeps the latest own combination; nothing
       written when nothing differs;
     - **Chromium:**
       - «Verspielt» sets the five, is pressed, and both previews show the top (round 93);
       - «Wie vorher» appears, restores, stays and is pressed;
       - a ready-made style then leaves no set pressed when the corners differ;
       - «Try a new look» with «Formen und Kopfzeile» kept keeps the set;
       - Back in the browser keeps the pressed state right.
5. **The rest sees ordinary fields (4912).**
   - The label part «Wirkung: …» in round 93's earlier-look labels: when the five equal a set
     and one differs from the saved look.
   - Tests: look codes, saved styles, plans and «Compare» unchanged for a look set by a feel;
     `test_look_mix`'s frozen digest unchanged.
6. **Words.**
   - README: the cards under «Shapes and header» and the other sections, and «Feel» with its
     four sets and «As before».
   - test-tour: one step for the cards by keyboard and one for a set and «Wie vorher».
   - `tests/test_german_round94.py` with every string of 4914, xfail («German written by the
     main session»).
   - `makemessages` sees each string (no f-strings).
7. **What the builder decided.**
   - §4 with Rulings 4960a….
   - The full suite:
     `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`.
     Every moved test is named.
