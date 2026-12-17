# Plan: a look from your logo (round 83)

Spec: docs/superpowers/specs/2026-12-17-a-look-from-your-logo-design.md (Rulings 3801–3804).
Builder check prototype (read it, do not copy blindly):
/tmp/claude-0/s/869182837240/scratchpad/bc83/proto.js. Test-first throughout. Own rulings for
decisions made while building: 3850a, 3850b, …, at the spec's end.

## Task 1 — toLch and the draw (3802)

- look-mix.js: `toLch(hex)` → [L, C, h] reusing the matrices of `toHex` (lines 8–20).
- `draw(current, free, options, random, logo = [])`: as in the spec; with `logo` empty the
  random sequence must be identical to today (the seeded tests must not change).
- Tests (tests/test_look_mix.py, Node style, DRIVER extended): toLch round trip against toHex
  (hue within 1°); with a logo the accent is always a logo colour; the second is "", another
  logo colour, or a colour whose hue is the accent's + 30/150/180/210 (±3°); with one logo
  colour and only Colours free, `draw` never returns nothing over 1200 seeds; tick off → the
  same looks as before for the existing seeds.

## Task 2 — the tick (3801, 3804)

- Template theming/templates/admin/theming/appearance/change_form.html, between the Keep row's
  `</div>` (~line 160) and `<p class="look-mix-said"…>`:
  `<div class="look-mix-row look-mix-logo" hidden><label for="look-mix-logo"><input type="checkbox" id="look-mix-logo" autocomplete="off">{% translate "Colours from the logo" %}</label></div>`
  (no name, no checked: tests at test_look_mix.py:311–319).
- CSS in the first style block (~lines 77–85): extend the Keep labels' and inputs' 44px rules
  to `.look-mix-logo`; `.look-mix-logo[hidden]{display:none}`;
  `.look-mix-logo:has(input[aria-disabled=true]){opacity:.55}`. Keep `rule()` (test line ~570)
  happy: one template rule per selector.
- look-mix.js: the tick out of `ticks` (`free()` maps unchecked ticks to group names; the
  logo tick would break `GROUPS[group]`); Enter guard for it too; `lend()` reads the logo row
  (label = `document.querySelector("script[data-swatches-label]").dataset.swatchesLabel`),
  parses `button.style.backgroundColor`, keeps chroma ≥ .04, returns hex list; `show()` on a
  MutationObserver (childList, subtree, attributes, attributeFilter ["hidden"]) on the club
  colour field's parent and once at start; `sync()` sets `aria-disabled` from the Colours
  keep tick; a press passes `from.checked && !coloursKept ? lend() : []`.
- Cap: tests/test_look_mix.py:377 5500 → 7800. Check other pins of look-mix.js
  (tests/test_header_edge.py:739, test_welcome_headline.py, test_compare_saved_look.py).
- Tests (Node, fake DOM: 4 inputs, `closest`, the accent field's parent with children, the
  script data attribute, a MutationObserver stub): lend picks the logo row, not the cover row,
  and drops near-greys; the tick hidden with no row, shown and ticked when a row with colour
  appears, re-ticked after hidden→shown, the person's untick kept while shown; aria-disabled
  follows the Colours keep tick; the tick is not in free(); Enter on it is prevented; Back
  restores the colour fields; template markup and CSS rules; the German string is in the .po
  (the main session writes the German: list the msgid, do not run makemessages).

## Task 3 — a browser check

- One Playwright test with the real editor (admin login once, a saved two-colour PNG logo made
  with Pillow): the tick shows and is ticked; ten presses give club colours only from the logo;
  ticking «Remove logo» hides the tick; unticking brings it back ticked.

## Finish

Run tests/test_look_mix.py, tests/test_editor_sections.py, tests/test_header_edge.py,
tests/test_welcome_headline.py, tests/test_compare_saved_look.py and every touched file; then
the full suite once.
