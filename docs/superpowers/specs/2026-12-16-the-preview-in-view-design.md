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

## 7. What was built (Rulings 2650a–2650j)

**Files.** `theming/templates/admin/theming/appearance/change_form.html` (first `<style>` block:
`#appearance_form{container:appearance / inline-size}` and the `@container appearance
(min-width: 54rem){…}` block in place of `@media (min-width: 1400px){…}`, the grid of 2629, the
rules of 2624, one rule for the frames (2650c); `padding:10px 15px` in `.look-mix .button` and
`.look-code-row .button`); `signups/templates/admin/signups/attendance.html` (the padding in
`.attendance-no-shows .button`); `docs/test-tour.md` (§2's opening paragraph). Tests:
`tests/test_editor_sections.py` (the wide-layout tests rewritten, four new),
`tests/test_look_mix.py` (one, for both buttons), `tests/test_at_the_door.py` (one). site.css,
appearance-admin.js, every script, the members' pages, the README and the locale are unchanged.
No new or changed translatable string.

- **2650a — the container is the form.** The rendered editor's `<form>` is
  `id="appearance_form"` (Django's `{{ opts.model_name }}_form`) and holds `.appearance-editor`,
  so 2621 applies as written; the browser reports `container-type: inline-size` and
  `container-name: appearance` on it. The section is numbered 7 because §6 is the sources.
- **2650b — the overflow rules.** 2624's four rules, each on its own line after the accent's
  9em rule, then the textarea's as a fifth line (not folded into the second rule); the cover
  frames' rule and the textarea's are spelled as 2650j says, the other three as 2624 wrote
  them. Measured at 448 px of fields (a 1,258 px window with the menu open, form 864) before
  them: the logo's file input 465 > 448, the second colour's row 452 > 448 (its picker 4 px
  past), the cover's previews 502 > 448 and the cover's file input 465 > 448; after them none.
  The plan's select, with a 40-character style name, is 307 px wide and now shrinks to the
  258 px it has. Chromium already shrinks the welcome text's box (258 px), so its rule is the
  insurance 2624 asked for (the links' box, the column's other textarea, gets it too). The wide
  cover frame is 258 px plus its 1 px border: the border sits 2 px into the row's 10 px padding,
  nothing is clipped and nothing scrolls.
- **2650c — the frames fit the preview column.** Beside the fields the previews' section is a
  scroll box (2603), and each frame (`inline-size:100%` plus a 1 px border) was 2 px wider than
  it, so the section scrolled sideways by 2 px and showed a horizontal scrollbar under the
  previews wherever scrollbars take room (seen at 1,280 and 1,440; with the old style block put
  back, the section at 1,440 was 494 px of content in 492, so from 1,400 px it was so before).
  One line in the container block, `.appearance-preview iframe{box-sizing:border-box}`, ends it;
  below 54rem the frames are as they were (there the section does not scroll and the page has
  no sideways scroll). Measured after: the section's scrollWidth equals its clientWidth at 1,280,
  1,440 and 1,920.
- **2650d — the labels stay beside their fields (2605 decided).** At the narrowest fields column
  (448 px) the field beside a 160 px label has 258 px. Looked at the whole column at that width
  with a logo, a cover and two styles: every field, help text, the style buttons, the colour
  suggestions, the look code row and the textareas fit; what is too wide wraps inside the column
  (the look code's «Copy» goes under the code at 1,280 and less with the menu open; the fifth
  second colour suggestion takes a second line at 448 px). «Paste a code» puts its box under its
  label below about 590 px of fields, by the earlier
  `.field-apply_code .flex-container{flex-wrap:wrap}` (so it did at 1,440 before this round,
  with 507 px). No label-above rule is needed.
- **2650e — the tests.** `test_editor_sections.py`: `CONTAINER`, `WIDE` (the container header)
  and `GRID` (2629); `test_the_form_is_the_container_of_the_wide_layout` (no
  `@media (min-width: 1400px)`, one container declaration, on the form, directly before the block,
  one `@container`); `test_the_editors_own_style_block_holds_the_container_and_its_block` (the
  rendered page, with a cover so both style blocks are there: the rules are in the editor's first
  block, the form is `appearance_form`); `test_from_54rem_of_form_a_grid_with_the_previews_sticky`
  (each rule of the block on its own line, the block closed by `\n}`, the grid, the sticky rule,
  the hidden link and Ruling 550's rules; outside the block nothing is sticky or a grid);
  `test_nothing_overflows_the_narrower_fields_column` (2624's rules and the textarea's, in order,
  right after the accent's rule, only in the block, and neither «cover-frame» nor
  «field-welcome_text» in it, 2650j); `test_the_frames_fit_the_preview_column`
  (2650c). `test_look_mix.py`: `test_the_buttons_have_room_at_their_sides` for `.look-mix .button`
  and `.look-code-row .button`, through `rule()`, which still finds exactly one rule each.
  `test_at_the_door.py`: `test_the_no_show_button_has_room_at_its_sides` (the rendered page's own
  style block). Each new test was seen to fail before its change.
- **2650f — the test tour, not the README.** `docs/test-tour.md` now says the previews stay beside
  the form wherever there is room, on most laptops too, and that folding the admin menu away («)
  gives more room. The README's editor paragraph says «on a wide screen» and names no width, so
  it stays as it is (Task 4).
- **2650g — the browser check** (own server, Chromium 158 through Playwright 1.63, device scale 1,
  scrollbars shown: 15 px; a logo, a cover and two own styles). The window's height was 800
  (1,024: 768; 1,366: 768; 1,440: 900; 1,536: 864; 1,920: 1,080).

  | Window | Menu | Form | Fields / preview | Preview x | Scrolled to the colours | «See the previews» |
  |---|---|---|---|---|---|---|
  | 1,024 | open | 670 | one column | below | previews below | shown |
  | 1,024 | folded | 946 | 508 / 406 | 583 | sticky, top 16 | hidden |
  | 1,280 | open | 886 | 470 / 384 | 841 | sticky, top 16 | hidden |
  | 1,280 | folded | 1,162 | 628 / 502 | 723 | sticky, top 16 | hidden |
  | 1,366 | open | 972 | 522 / 418 | 893 | sticky, top 16 | hidden |
  | 1,440 | open | 1,046 | 563 / 451 | 934 | sticky, top 16 | hidden |
  | 1,536 | open | 1,142 | 617 / 493 | 988 | sticky, top 16 | hidden |
  | 1,920 | open | 1,526 | 830 / 664 | 1,201 | sticky, top 16 | hidden |

  Before this round the same page had the previews below up to 1,366 and equal columns from 1,440
  (507 / 507, 555 / 555, 747 / 747). At every window no `.form-row` has scrollWidth > clientWidth,
  nothing in the fields column reaches past its right edge, and the page does not scroll sideways;
  so too without logo, cover or styles, and with a 40-character style name. With a 17 px scrollbar
  (emulated) the form is 884 at 1,280 (two columns, 468 / 384) and the switch falls between a
  1,258 px window (form 862: one column, link shown) and 1,260 (form 864: 448 / 384), as 2623
  reckoned. The notice's date pop-up opens beside its calendar link at «Show until», above the
  previews, in the same place as before the change (1,280: box at 724, 322; link at 707, 392). axe
  4.14 on the editor at 1,280, menu open and folded: no violations before the change and none
  after. The four buttons: computed padding 10px 15px (was 2px 3px), 44 px high as before;
  «Try a new look» 96 → 120 px wide, «Back» 36 → 60, «Copy» 38 → 62, the attendance page's
  button 375 → 399. Screenshots at 1,280 and 1,440 scrolled to the colours (and 1,280 folded, and
  the whole fields column at 448 px) were looked at: the previews sit beside the colours, nothing
  is cut off, no scrollbar under the previews.
- **2650h — seen, not changed: the email preview at the narrowest column.** The email's own table
  needs about 373 px; in the 384 px preview column (1,280 with the menu open, and windows down to
  1,260) its frame shows 352–367 px, so the email scrolls sideways inside its frame. From 1,366 (or
  with the menu folded) it fits. The frames' content is unchanged by this round (2606).
- **2650i — the full suite** in the worktree (`DEBUG=1 … pytest tests/ -q -p no:cacheprovider`):
  «8594 passed in 837.44s». A run before 2650j had «6 failed, 8588 passed», the six in
  test_cover_admin and test_home_screen.
- **2650j — two of 2624's selectors respelled.** The container block is in every editor page,
  with or without a cover. As 2624 wrote them, `.appearance-fields .cover-frame,…` put
  «cover-frame» on a page without a cover, which test_cover_admin forbids (no trace of the cover's
  frames without a cover), and `.appearance-fields .field-welcome_text textarea` put the welcome
  text's row class in the page before the row, so test_home_screen, which finds the rows' order
  by their classes, read the style block instead. Now
  `.appearance-fields .field-cover_previews figure,.appearance-fields .field-cover_previews figure>div{max-inline-size:100%}`
  (the same figures and frames: the cover's previews are `figure > div.cover-frame` in that row)
  and `.appearance-fields textarea{min-inline-size:0}` (the welcome text's box and the links').
  Found by the full suite (six failures in those two files); the other tests were left as they
  were. Measured again after the change: the wide frame 260 px and the phone frame 178 px in the
  258 px beside the label, both textareas 258 px, nothing clipped at any window of 2650g; axe at
  1,280 again without violations.
