# The preview in view on a laptop (round 70)

## 1. Why

The Appearance editor shows its previews beside the fields and keeps them in view while the
organiser scrolls (Ruling 445). That only happens from a **window** 1,400 px wide. The
common laptops (1,280 and 1,366 CSS px; most 13–14 inch screens) stay below it, so there
the previews come after every field, about 2,500 px below the club colour. An organiser
who changes a colour must scroll down to see it and back up to try another. Folding the
admin's menu away (the « button) does not help either: at 1,280 px without the menu, the
editor is 1,177 px wide, wider than at 1,440 px with the menu, and the previews are still
below, because the rule asks about the window, not the room the editor has.

Theme editors put the settings and a live preview side by side (YOOtheme's customizer,
Zoho Commerce's editor, the WordPress Customizer, Shopify's theme editor) and stack them
only on narrow screens. This round makes the editor do so wherever the room allows.

A smaller find from the same look at the editor: three buttons in it («Try a new look»,
«Back», «Copy») and the attendance page's «Mark everyone without “Here” as did not turn up (…)» have
almost no padding at their sides (3 px), because Django's admin gives every `.button` inside
a form `padding: 2px 3px` (`base.css`, «form defaults»). The text touches the button's edges. The session
page's share buttons and the year page's buttons were given their padding back in earlier
rounds; these four were missed.

## 2. Rulings

- **2601 — by the editor's room, not the window's.** The change form becomes a size
  container for its inline axis (`container: appearance / inline-size` on the editor's
  `<form>`, or the nearest element that holds `.appearance-editor` and whose width does not
  come from its content), and the two-column rules move from `@media (min-width: 1400px)`
  to `@container appearance (min-width: 54rem)`. 54rem (864 px) of form leaves room for a
  classic 17 px scrollbar at a 1,280 px window with the menu open.
- **2602 — two widths of preview.** *Replaced by 2629 (builder check).* The draft had a
  fixed 24rem preview column below 75rem of form and today's equal columns above; one smooth
  rule does both jobs (see 2629).
- **2603 — sticky as today.** The preview section keeps `position: sticky; top: 1rem;
  max-block-size: calc(100vh - 2rem); overflow: auto`, in both widths.
- **2604 — the rules that went with the wide layout follow it.** «See the previews»
  (Ruling 446) hides, and the colour rows' narrow box and stacked suggestions (Ruling 550)
  apply, under the same container condition. Nothing else in the editor moves.
- **2605 — the fields still fit.** In the narrower fields column (about 450–700 px), no
  field, help text, row of style buttons, colour suggestions, the look code row or the
  textarea for the welcome text overflows its column or makes the page scroll sideways. If
  Django's aligned labels (160 px) leave too little room below some width, the fields
  column puts labels above their fields below that width (as Django does on phones); the
  builder check decides whether that is needed.
- **2606 — what stays.** Below 54rem of form, the layout is today's narrow one (previews
  below, the link to them shown). The previews' frames, their content and every script are
  unchanged; the pinned scripts stay byte for byte. The members' pages: byte for byte.
- **2607 — buttons that breathe.** `.look-mix .button` and `.look-code-row .button` in the
  editor, and the attendance page's mark-absent button, get Django's own button padding back
  (`padding: 10px 15px`), in each page's own style block; the 44 px minimum height stays.
  No other admin page changes.

## 2b. Builder check (Rulings 2621–2629, folded in; they win over §2 where they differ)

- **2621 — the container is the form**: `#appearance_form{container:appearance / inline-size}`,
  one rule in the editor's first `<style>` block, in the same hunk as the container blocks.
  The form is a plain block in `#content-main` (`float:left; width:100%`), so its width never
  comes from its content; measured, nothing collapses. Every styled part of the editor is
  inside the form.
- **2622 — sticky survives.** Measured in Chromium: with the container on the form the
  previews stay at `top:16px` after scrolling. Django's calendar and clock pop-ups are
  appended to `body`, so containment does not move them; the round-65 box lives in the
  frames. The browser check still opens the notice's date pop-up.
- **2623 — widths.** Form = window − scrollbar − 379 with the menu open (− 103 folded): with a
  17 px scrollbar 884 at 1,280, 970 at 1,366, 1,044 at 1,440, 1,140 at 1,536, 1,524 at 1,920.
  54rem (864 px) leaves 20 px at 1,280. A tablet at 1,024 with the menu folded (946) gets
  two columns too, with no overflow measured.
- **2624 — four overflows in the narrowest fields column (448 px)**, clipped silently by
  `.form-row{overflow:hidden}` today too at some widths: the file inputs, the second colour's
  box (it has no `vTextField` class, so Ruling 550's 9em never reached it), the cover's two
  frames (an old overflow, made more visible) and the plan's select. Inside the container
  block, after the pinned accent rule, each on its own line:
  `.appearance-fields .field-second_colour input[type=text]{inline-size:9em}`,
  `.appearance-fields input[type=file],.appearance-fields select{min-inline-size:0}`,
  `.appearance-fields .field-cover_previews div.readonly{min-inline-size:0}`,
  `.appearance-fields .cover-frame,.appearance-fields .cover-previews figure{max-inline-size:100%}`;
  and `min-inline-size:0` on the welcome text's textarea as insurance for other browsers.
  Verified: nothing clipped at 448, 470, 556, 587, 726 and 747 px of fields, with and
  without a logo, a cover and styles.
- **2625 — one block to move.** Only `@media (min-width: 1400px)` assumed the wide layout;
  all of it moves into the container block. `.look-code-note`'s 170 px indent and its
  767 px rule follow the label column, not the grid: unchanged. No script reads the
  window's width. `docs/test-tour.md`'s «about 1400 pixels» is reworded.
- **2626 — tests.** Only `tests/test_editor_sections.py` pins the block: its constants become
  the container header and the new grid; the sticky rule, the hidden link and the colour-row
  rules stay verbatim (the accent's 9em rule on its own line, each block closed by `\n}`);
  «outside the block nothing is sticky or a grid» strips the container block. `rule()` in
  `test_look_mix.py` wants exactly one `.look-mix .button{…}` rule: the padding goes inside
  it. Keep every new rule in the first `<style>` block (`test_appearance_admin.py` reads it).
- **2627 — the four buttons.** The squeeze is `form .button` (0,1,1) in `base.css`. Add
  `padding:10px 15px` inside the existing `.look-mix .button{…}`, `.look-code-row .button{…}`
  and `attendance.html`'s `.attendance-no-shows .button{…}` (each (0,2,0)), as the session
  page's `.durations .button` does. A test checks each rule's body by pattern.
- **2628 — beside rounds 68 and 69.** Round 68 adds compare.js after pick.js, its class to the
  page switch's rules and `[hidden]` rules; round 69 a stylesheet link in `extrastyle`. Keep
  this round's edits to the lines named here; the main session merges.
- **2629 — one preview column rule (replaces 2602).** From 54rem of form:
  `grid-template-columns: minmax(0, 1fr) minmax(24rem, .8fr)`, one rule. The preview is a
  phone's width at the narrowest (384 px at 1,280) and grows with the room (about 450 at
  1,440, 490 at 1,536, 660 at 1,920), the fields keep the larger share. This is a change at
  1,400 px and more, where the two columns were equal: intended.

## 3. Out of scope

- A preview that floats over the fields on phones (the link to the previews stays).
- Resizing the two columns by dragging.

## 4. Tests (outline)

- The template: no `@media (min-width: 1400px)` left; the container declaration once, on
  `#appearance_form`; the `@container appearance (min-width: 54rem)` block with the grid
  (2629), the sticky section, the hidden link, the colour rows' rules and the four overflow
  rules (2624). Outside the block nothing is sticky or a grid.
- The buttons' padding rules present; attendance's too.
- Browser: at 1,280 (menu open and folded), 1,366, 1,440, 1,536, 1,920 and 1,024 px: the
  preview column's x and width, sticky after scrolling to the colours, the link hidden or
  shown, no sideways scroll of the page or the fields column; a date field's calendar
  pop-up opens at its field; axe on the editor; the four buttons' padding measured.

## 5. German

Nothing new to translate.

## 6. Sources

- YOOtheme Pro's customizer: a sidebar of settings and a real-time preview side by side.
- Zoho Commerce's theme editor: the live preview in the middle, the settings panel beside
  it.
- Shopify's theme editor: settings beside the preview; stacked on narrow screens.
- MDN, CSS container queries and `@container`.
