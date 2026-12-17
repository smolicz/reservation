# Compare with the saved look (round 68)

## 1. Why

The Appearance editor's previews follow every change at once. That is how an organiser tries
things: a new colour, another font, «Try a new look» a few times. Then comes the real
question: is this better than what we have? Today the only way to see the club's saved look
again is to undo every change, or open the real home page in another tab and flick between
tabs.

Editors for forms and pages answer this with a switch beside the preview: Jotform's preview
flips between the draft and the live form, Optimizely and Contentstack compare a draft with
the published version, Google Sites shows them side by side before publishing. This round
gives the club's editor that switch: one press and the previews show the saved look, a second
press and they show the changes again. Nothing is saved or lost by pressing it.

## 2. Rulings

- **2401 — the switch.** In the previews' heading row, after the page switch («Show: Home
  page | Session page»), one toggle button, «Show the saved look», with `aria-pressed`. It
  looks like the page switch's buttons (same rule, the pressed look included), and it is not
  part of the page switch's group: it is its own control with its own full name.
- **2402 — when it shows.** In the template with `hidden`, and only for someone who may
  change the appearance (the form's look fields are there). `compare.js` unhides it the first
  time a preview shows something other than what the page loaded with, that is, once there
  is a change to compare. It then stays, even if the changes are undone by hand.
- **2403 — what it does.** Pressed: `compare.js` remembers each preview frame's current
  address and loads each frame (the two page previews and the email preview) with only what
  makes it that preview: its own base address, its `mode`, and for the page previews the page
  the switch shows (`page=home` or `session`). Without the look's parameters the preview
  view shows the saved appearance (`preview_appearance` starts from the saved row): the saved
  colours, letters, shapes, header, cover and texts. Pressed again: each frame goes back to
  the remembered address, so the changes show again exactly as before.
- **2404 — anything else ends the comparison.** Whatever else reloads a preview (typing in
  a field, a ready-made style, a saved style, an earlier look, «Try a new look», «Back», a
  pasted look code, the page switch, a cover or logo chosen) ends it: the button goes back to
  `aria-pressed="false"` and the frames keep what that other change loaded. `compare.js`
  learns this without knowing the other scripts: a `MutationObserver` on the frames' `src`
  attributes sees a change it did not make itself.
- **2405 — said in words.** While pressed, a line under the heading row: «The previews show
  the saved look. Press again to see your changes.» Not a live region: the button's pressed
  state is what a screen reader announces, and the line is for the eyes. The line is in the
  template with `hidden`, so the words are translated there; `compare.js` holds no words.
- **2406 — nothing is posted, nothing changes in the form.** The button is `type="button"`
  outside the form's fields; the form's values, the «Not saved yet.» note and the look code
  are untouched by pressing it.
- **2407 — the script.** `theming/static/theming/compare.js`, at most 1500 bytes, loaded
  with `defer` after `appearance-admin.js` only where the button is rendered. It finds the
  button and the frames by id and attribute, does nothing (no error) if they are missing,
  and changes nothing else on the page. `appearance-admin.js`, `look-mix.js` and
  `look-code.js` do not change (their pinned sizes and hashes stay).
- **2408 — keyboard and focus.** Space and Enter press it (a real button); the focus stays on
  it; the 2px focus ring of the page switch's buttons. With «point at the preview» (round 65)
  a click on a part of the preview still goes to its field, pressed or not.
- **2409 — the words.** «Show the saved look» and «The previews show the saved look. Press
  again to see your changes.», plain `{% translate %}` with translator comments. German by
  the main session: «Gespeichertes Erscheinungsbild zeigen» and «Die Vorschau zeigt das
  gespeicherte Erscheinungsbild. Nochmals drücken, um Ihre Änderungen zu sehen.»
- **2410 — what stays.** The members' pages: byte for byte. The editor for someone who may
  only view: unchanged (no button, no script). The previews' first load: unchanged.

## 2b. Builder check (Rulings 2421–2426, folded in; they win over §2 where they differ)

- **2421 — telling its own writes from others'.** Every path that reloads a preview assigns
  `frame.src` (the look-mix and look-code scripts only dispatch events that lead there); no
  `srcdoc`, no `location.reload`. The observer fires even when the same value is set again, so
  `compare.js` keeps a `Map` of frame → the address it set, written *before* it sets `src`,
  and a mutation whose value equals that entry is its own; anything else is someone else's
  (no boolean flag: the callback runs later, as a microtask). One observer with
  `attributeFilter: ["src"]` on the previews' row. The email preview (`data-fit-height`) gets
  only `mode`, never `page`.
- **2422 — «a change to compare».** The baseline is each frame's `src` when `compare.js`
  starts. The button unhides on the first foreign write whose value differs from the
  baseline. After a failed save the first load already holds the typed values, and a
  restored form after Back (Ruling 1343) or a restored «Remove the cover» tick reloads the
  previews at once: the button then shows at once, which is right (the form does differ from
  the saved look).
- **2423 — what «saved» shows, and one known limit.** The preview without the look's
  parameters is the saved row (`preview_appearance`), not a planned look in force; an ended
  notice still shows there as in every editor preview (Ruling 507). Known limit, accepted: a
  cover picture chosen but not saved is put into every preview frame by
  `appearance-admin.js` on each load (it is pinned and does not change), so while pressed the
  page previews show the new cover on the saved look. The README and the test tour say so.
- **2424 — placement and the tests that see it.** The tag
  `<script src="{% static 'theming/compare.js' %}" defer></script>` in `extrahead` after the
  other editor scripts (after `pick.js`), only with `has_change_permission`; it must not
  contain the text `appearance-admin.js`. The button goes after the page switch's `div`, not
  inside it, and no new element may carry the class `appearance-page-switch`
  (`test_preview_home.py:206-215` counts that div's two buttons); the line goes before the
  dark-mode note (`test_dark_mode_editor.py:69-76` checks switch < note < row). The button
  gets the switch buttons' look by adding its class to those rules, and every new element
  that is shown with `display` gets a `[hidden]{display:none}` rule. Pinned and unchanged:
  `appearance-admin.js` (its pinned size and SHA, as round 62 left them), `look-mix.js`, `look-code.js`.
- **2425 — round 65: no conflict.** `pick.js` only listens for messages from the page
  previews' windows and never sets `src`; its half in the frame runs on every load, the saved
  look's included. A click on a part while pressed goes to its field and leaves the button
  pressed.
- **2426 — small things.** Unpressing restores the remembered addresses, not a rebuilt one.
  Pressing just after typing, while `appearance-admin.js`'s short delay is pending, lets that
  delayed reload land and unpress the button (2404): correct, and noted. The page is read
  from the switch's pressed button (`#appearance-page-switch button[aria-pressed="true"]`).
  Addresses are built with `new URL(frame.dataset.previewUrl, location.href)`. A test that the
  script holds no words, after `test_look_code.py`'s pattern; a test for a viewer (no button,
  no line, no script); a test that the preview view with only `mode` and `page` renders the
  saved accent, not a changed one.

## 3. Out of scope

- Both looks side by side (four preview frames would not fit beside the form).
- Comparing with an earlier look or a saved style (their buttons already put them in the
  previews).

## 4. Tests (outline)

- the template: the button with `type="button"`, `aria-pressed="false"`, `hidden`, its words;
  the line with `hidden`; neither for a view-only user; `compare.js` with `defer` after
  `appearance-admin.js`, only with the button.
- the script (static): size; no words; a `MutationObserver` on `src`; `aria-pressed`; never
  submits; the URL it builds keeps only `mode` and `page`.
- the preview view: with only `mode` and `page` it renders the saved look (a saved accent
  differs from a changed one; pinned already? if not, a test).
- browser (implementer and main session): change the colour, press: the three previews show
  the saved colour and the line shows; press again: the changed colour, the line gone; press,
  then type in the club name: the button is unpressed and the previews show the new name;
  press, then the page switch: unpressed, the session page with the changes; press, then
  «Try a new look»: unpressed; keyboard only; axe on the editor; German.

## 5. German (Ruling 2460)

Written by the main session after the merge, test first (`tests/test_german_round68.py`, seen
failing before the catalogue changed). The editor already calls the look «Erscheinungsbild» and
the previews «die Vorschau» (singular, as in «Vorschau ansehen» and «Ein neues
Erscheinungsbild ist in der Vorschau»):

- «Show the saved look» → «Gespeichertes Erscheinungsbild zeigen»
- «The previews show the saved look. Press again to see your changes.» → «Die Vorschau zeigt
  das gespeicherte Erscheinungsbild. Drücken Sie nochmals, um Ihre Änderungen zu sehen.»

The catalogue has 856 translated messages, none untranslated or fuzzy.

Round 65 ruled the hint goes straight under the preview heading (`test_point_at_the_preview.py`):
the new button and line do not come between them.

## 6. What was built (Rulings 2450a–2450g)

These amend §2 and §2b; where they differ, they win. The browser check (on a copy of the demo
database, in Chromium) found what 2450d and 2450e answer: the stand-in page in node could not
show it.

- **2450a — shown at once after a failed save, or with the remove tick (2422 as built).**
  `compare.js` unhides the button when it starts if the page has `.errornote` or
  `#id_remove_cover:checked`. After a failed save the first load already holds the typed values,
  so no load would tell it. `appearance-admin.js` reloads the previews for a restored tick while
  it starts, and the deferred scripts run in order, so that load comes before the observer. A
  restored form after Back reloads after both scripts have started: the observer sees it.
- **2450b — one row for the page switch and the button.** For an editor,
  `<div class="appearance-preview-tools">` holds the switch's `div` and then the button
  (`display:flex`, wrapping, `column-gap:1.5rem`, the items centred). The switch keeps its own
  rules and its bottom margin; the button gets the same margin. The wrapper is never hidden
  itself, so it needs no `[hidden]` rule. The `{% if %}` tags sit so that a viewer's editor
  renders byte for byte as before.
- **2450c — the line looks like the plan notice.** `.appearance-compare-said` has a 3px start
  border in `--primary`, `--darkened-bg` behind it and text at .8125rem in `--body-fg`, so it reads
  as a state of the previews, not as help. It sits between the row and the dark-mode note.
- **2450d — «a change to compare» is what the first preview shows (amends 2422).**
  `appearance-admin.js` loads the previews once more after every page load. Its `pageshow`
  handler (Ruling 1343) sees the colour pickers it made itself, whose value differs from their
  empty default, and fires `input` on them. That load carries the same look in its own order
  of parameters, so a byte compare showed the button on every load. Now the button shows when
  the first frame's query, sorted, with `\r\n` read as `\n`, differs from the one it started
  with. A saved welcome text keeps the `\r\n` a browser posts, and a text box gives `\n`. The first
  frame is enough: `appearance-admin.js` writes all three at once, and the first frame's `mode`
  is the same in both its addresses.
- **2450e — a load of the remembered address is an echo, not a change (amends 2404, 2421,
  2426).** A click on the button takes the focus from a text box just typed in. Its `change`
  event makes `appearance-admin.js` load the same changes again 300 ms later, so the first press
  after typing always ended at once (2426 allowed for a load already pending, not one the press
  itself starts). While pressed, a frame loaded with exactly the address remembered at the press
  gets the saved look back, and the button stays pressed. Anything new still ends the
  comparison, a load pending from typing included (2426 holds for it). So does the echo once the
  comparison has ended. A ready-made style or the page switch that brings nothing new keeps the
  comparison.
- **2450f — the saved address as text, the frames' src resolved (amends 2421, 2426).** The
  saved address is `frame.dataset.previewUrl + "?mode=" + mode`, plus `"&page=" + page` but for
  the email (`"fitHeight" in frame.dataset`). Both values are words of the page (`light`, `dark`,
  `home`, `session`), and the 1500-byte cap left no room for `new URL` and two `set` calls. The
  script reads `frame.src`, the resolved address, for what it remembers and compares. It notes
  its own write right after setting `src`, which is still before the observer's microtask. The
  pressed state is the line's: `said.hidden` is false while pressed, and `aria-pressed`
  follows it. `compare.js` is 1497 bytes.
- **2450g — how it is tested.** Besides the template and the file read as text, the script runs
  in node on a stand-in editor (as round 65 did for `pick.js`). Frames record their `src` writes
  and a stand-in `MutationObserver` delivers them a microtask later. The cases: no change before
  the first one, press and unpress, the page from the switch, every kind of other load, the echo,
  undone by hand, a failed save and the tick, missing parts, the focus. Mutants of each rule
  (no own-write map, a byte compare, no `\r` fold, no echo rule, the echo even when unpressed,
  the email given a page, a rebuilt address on unpress) each fail a test.

### Found in the browser check, outside this round

`appearance-admin.js` (pinned, unchanged here) puts the club colour into an empty **Second
colour** box on every load. The `input` it fires on the second picker (see 2450d) copies the
picker's value, which shows the club colour while there is no second colour, into the box.
Opening the editor and pressing **Save** with no change then stores the club colour as the second
colour (seen on the scratch copy). For such a club the button also shows straight after the page
loads. That is right by 2450d, since the box then really differs from the saved look.

## 7. The review (Rulings 2461–2466)

These amend §2, §2b and §6; where they differ, they win. Checked in Chromium (Playwright) on a
copy of the demo database, each case run with the script before this section (served in its
place) and after. «History» is the editor's `history.length`; it starts at 5 once **Font** has
changed (2 after opening, 3 entries for the three previews' new addresses).

- **2461 — the browser's Back.** *Wrong:* every press wrote each frame's `src`, so each press
  added 3 history entries (5 → 8 → 11 → 14 over three presses). Back then stepped one frame
  back without changing `src`: the button stayed pressed while the dark preview showed the
  unsaved font. *Changed:* `compare.js` loads the saved look and the changes with
  `frame.contentWindow.location.replace()`, so `src` keeps what the form shows and no entry is
  added. Pressing again replaces with `frame.src`. The `Map`s are gone. An observer batch whose
  records all bring no new look (`attributeOldValue`, both sides through `look()`) gets the
  saved look again; a new look still ends it. While pressed, a frame's `load` that shows a look
  that is neither the saved one nor its `src`'s ends the comparison. *Checked:* three presses
  add 0, 0, 0 entries (history stays 5); `page.goBack()` then leaves the button unpressed and
  all three previews on the changed font, history 5. Before, it stayed pressed with an unsaved
  preview. Playwright's `goBack()` times out here (it waits for the top page, and only a frame
  moves); the check catches that and reads the page 1.5 s later. Pressing 305–600 ms after a
  new font, while that font's loads are still running, leaves the button pressed and all three
  previews saved, 10 times out of 10 (two runs). Before, it was also pressed, but each round
  (font, press, press) added 8 or 9 entries; now each adds only the font's own 3, or fewer
  when the press cuts its loads short. Typing a club colour and then pressing (the
  2450e echo) stays pressed: +0 entries, before +3. A ready-made style the form already has
  keeps the comparison (+0); a new style ends it.
- **2462 — switching pages alone showed the button.** *Wrong:* `look()` compared the whole
  query, `page` included. *Changed:* `page` is left out of the look. *Checked:* opening the
  editor, then «Session page», then «Home page»: the button stays hidden. Before, it showed at
  «Session page». Test: `test_switching_pages_alone_never_shows_the_button`.
- **2463 — the dark-mode note while comparing.** *Wrong:* the note follows the form's dark
  mode, while the previews show the saved look's. *Changed:* in the editor's style,
  `.appearance-compare-said:not([hidden])+.appearance-dark-note{display:none}`. The order holds
  in the rendered page: the line's next element sibling is the note's `div` (a test reads the
  rendered page, and `.appearance-compare-said + .appearance-dark-note` matches in Chromium).
  *Checked:* with dark mode set to «off», the note's `div` is `display: block`, then `none` while
  pressed, then `block` again. Axe on the editor with the button pressed: no violations.
- **2464 — an echo after a failed save.** *Wrong:* the remembered address and `src` were
  compared byte for byte. After a failed save the first addresses come from the server in
  their own order, so a reload that brought nothing new ended the comparison. *Changed:* the
  echo test reads both sides with `look()`, the one helper the button uses. *Checked:* a
  failed save (a bad contact address), a press, then a letter typed and taken back in **Club
  name** within 300 ms. After: pressed, three saved previews, +0 entries. Before: unpressed, the
  changes shown, +3.
- **2465 — the README.** It said a style or the page switch always ends the comparison. Now
  it says a change that brings nothing new keeps it, the page switch keeps it on the other
  page, and Back ends it.
- **2466 — the size cap.** 1,800 bytes (1,500 before). `compare.js` is 1,793 bytes. The saved
  address is built where it is loaded, and the page is read as a default parameter.

### Decided while building (Rulings 2470a–2470e)

- **2470a — the page switch while pressed keeps the comparison.** It follows from 2462 and
  2464: with `page` out of the one helper, the switch brings no new look. The frames get the
  saved look of the page now chosen, read from the switch, and pressing again shows that page
  with the changes. This amends 2404's list. *Checked:* «Session page» while pressed: still
  pressed, the two page previews on `?mode=…&page=session`, +0 entries. Before, it ended (+3).
- **2470b — a load of the frame's own `src` while pressed gets the saved look again.** 2461
  allows that address so that a late load of the changes does not end a fresh press. Left
  alone, though, a Forward onto a frame's own entry would show the changes under a pressed
  button. *Checked:* font twice, Back, press, Forward: pressed, all three saved, +0.
- **2470c — when a load ends the comparison, every frame goes back to its `src`.** That
  includes the frame Back moved, so the previews match the form and the unpressed button. Its
  entry then holds its `src`, and the history keeps its length.
- **2470d — `mode` is left out of the look too.** The server gives the email's first address
  no `mode`, and `appearance-admin.js` always adds one. With `mode` kept, the echo after a
  failed save still ended the comparison through the email frame. With `mode` and `page` both
  left out, the saved address has no look at all. So «the saved address» in the load test is
  any address with no look in it, which is what the preview view shows as the saved look
  (2403).
- **2470e — an echo is judged by the whole batch.** `appearance-admin.js` writes the three
  frames in one task, so they reach the observer together. Only if none brings a new look do
  they get the saved look again. Otherwise the comparison ends, and no frame is left on the
  saved look under an unpressed button.

### Tests changed, and why

- `test_an_editor_gets_the_button_and_the_line_hidden_with_their_words`: the class
  `appearance-compare-said` is now named 4 times, not 3 (the 2463 rule).
- `test_the_script_is_small`: 1,800 bytes (2466).
- `test_the_script_watches_the_frames_src_and_never_submits`: it asked for a `Map` of the
  script's own writes (2421). 2461 removes those writes, so it now asks for no `Map`, no write
  of `src`, `contentWindow.location.replace(` and `attributeOldValue: true`.
- The stand-in editor in node: frames have a window whose address is what they show, and a
  shared session history as Chromium keeps it. It counts the same in Chromium: +3 for a new
  look, +0 for the same address or `location.replace()`. A load comes a task after the
  navigation, and a newer navigation cancels one not yet loaded. `sources()` now gives what
  each frame shows rather than its `src`, since a press no longer changes `src`. `written()`
  gives `src`, and `flush()` waits six rounds so that loads land. Before `compare.js` changed,
  every existing scenario passed on the new stand-in unchanged. One docstring
  (`test_its_own_writes_are_not_taken_for_anothers`) now says the script's own loads are seen
  as load events, not writes.
- New: the stand-in's history counts; a press loads in place and adds no entry; Back while
  pressed; Forward onto the frame's own `src`; the changes' load landing after a press; pages
  alone; the page switch while pressed; the echo after a failed save; the note rule and the
  sibling order. Mutants each fail a test: no `src` rule on load, no echo rule, `page` or `mode`
  in the look, no load handler, no `\r` fold, a byte compare, and the moved frame left alone.

### Found in the check, outside this round

When a press cuts a preview's loads short, Chromium sometimes reports «Transition was skipped.
Navigation aborted». That is the members' page's cross-document view transition
(`site.css`, `@view-transition`) being cut off in the frame. It happened as often with the
script before this section (3 of 10 presses) as after (2 of 10), and nothing shows on screen.
