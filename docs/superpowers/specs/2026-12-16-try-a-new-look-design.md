# Round 57: try a new look (design spec)

Date: 2026-12-16. Status: decided without questions (the user asked for none); every
choice is a numbered Ruling.

## 1. Why

The Appearance editor gives an organiser every knob — two colours, a background, two
fonts, corners, cards, a header and its pattern — and ready-made styles to start from. What
it does not give is a quick way to *see* combinations nobody has thought of. Site builders
answer this with a "shuffle" button: Durable's *Shuffle* remixes "the color palette, corner
roundness, and fonts" of the theme in place, leaving "layout and section structure"
untouched; the Coolors palette generator gives a new palette on every press, and a lock on
each colour keeps the ones you like while the rest change. Both are a press-and-look loop,
and both keep what the person already likes.

Round 57 brings that loop to the editor: **Try a new look** mixes the look's fields in the
form, the previews show it at once, three tick boxes keep a section as it is, and **Back**
walks back through what was tried. Nothing is saved until **Save**.

Sources: [Durable: designing your site with styles, colours, fonts and corners](https://help.durable.com/en/articles/15199763-designing-your-site-with-styles-colors-fonts-and-corners),
[Coolors help: how the generator and the lock work](https://coolors-help.zendesk.com/hc/en-us/articles/360010581980).

## 2. Rulings

- **1301 – What it mixes.** Nine fields only: `accent`, `second_colour`, `background`
  (Colours); `font`, `heading_font` (Letters); `corners`, `card_style`, `header`, `pattern`
  (Shapes and header). Never `text_size` (readability is a care choice), `dark_mode` (how
  devices behave), `motion` (some visitors are bothered by motion; the club chose it on
  purpose) or `layout`/`month_overview` (structure, as Durable's shuffle leaves the layout).
  The help sentence says so.
- **1302 – Where.** A box of its own right before the *Colours* section, with an `h2`
  "Try a new look" styled like the section headings, one help sentence, the button row, and
  the three tick boxes. Editors only: a viewer's page (read only) has no box. The box is in
  the page `hidden`; the script shows it, so without the script nothing promises a button
  that does nothing.
- **1303 – The buttons.** "Try a new look" (`button`, the admin's `.button` look) and
  "Back". Both are real `<button type="button">` elements; neither submits the form.
- **1304 – Keep.** A `fieldset` with legend "Keep:" and three tick boxes named after the
  sections they keep: "Colours", "Letters", "Shapes and header" (the section headings'
  own msgids, so the words match the page). Unticked at the start. A kept section's fields
  are never touched, also not by Back (1309 restores only what a press changed).
- **1305 – All kept.** With all three ticked, "Try a new look" gets
  `aria-disabled="true"` (not `disabled`, so the focus stays on it) and a press says
  "Nothing left to mix: untick a box." in the live region.
- **1306 – Colours that go together.** The accent is drawn in OKLCH: hue 0–360,
  lightness 0.45–0.62, chroma 0.10–0.17, chroma lowered in steps of 0.01 at the same
  lightness and hue until all three linear sRGB channels are within 0–1, then written as
  `#rrggbb`. The second colour is none half the time; otherwise its hue is the accent's
  plus one of 30, 150, 180, 210 (analogous, split-complementary and complementary
  partners), lightness 0.60–0.75, chroma 0.12–0.17, brought into gamut the same way. The
  background is plain or tinted, half each. The server's palette builder (`palette.py`)
  already steps every colour until its text passes 4.5:1, so a drawn colour can never make
  a page unreadable; the previews show the stepped result.
- **1307 – Letters that go together.** A pair is drawn from a fixed list of (text,
  heading) pairs: standard/same, standard/classic, standard/modern, standard/rounded,
  rounded/same, modern/same, modern/classic, classic/same, legible/same, legible/classic,
  legible/modern. A pair whose text font is the heading font is written "same" (Ruling 312
  is the server's rule; the script writes what the server would store).
- **1308 – Shapes.** Corners, card style and header each drawn evenly from their choices;
  the pattern is "No pattern" half the time, otherwise dots, waves or confetti evenly.
  Values come from the form's own `<option>`s, so a choice the server adds later is drawn
  too, and one it removes is never written.
- **1309 – Always something new.** A press draws again (at most 20 times) until at least
  one unkept field differs from the form as it is; the drawn values replace only the
  unkept sections' fields.
- **1310 – Back.** Before each press the nine fields' values are pushed on a stack (at
  most 20; the oldest falls off). Back pops one and puts those values back in every field
  that differs, including a hand edit made after that press (the stack holds the whole
  look as it stood before the press; the help sentence's "Nothing is kept until you save"
  covers it). With an empty stack Back has `aria-disabled="true"` and a press does nothing.
  The stack lives in the page only; a reload starts again from the saved look.
- **1311 – Fields fire their events.** Each changed field gets the same event a person's
  change would fire (`change` for a `select`, `input` for a text box), bubbling, as
  `look-code.js` does (round 52). The editor script then moves the colour pickers and the
  suggestions and reloads the previews once (its 300 ms wait), and the look's code and its
  "not saved" note update by themselves.
- **1312 – What is said.** One polite live region in the box (empty first, emptied and
  refilled after 50 ms as `look-code.js` does, so the same words are said again): after a
  press "A new look is in the previews. Save to keep it."; after Back "The look before is
  back."; 1305's sentence.
- **1313 – Words from the page.** Every word is in the template, translated there and
  handed over in `data-` attributes; the script holds no text.
- **1314 – A file of its own.** `theming/static/theming/look-mix.js`, at most 4000
  bytes (a test pins it), loaded `defer` after `appearance-admin.js` and `look-code.js`.
  `appearance-admin.js` is at 15564 of its 15600 bytes and is not touched. The pure part
  (drawing a look from the current values, the kept sections, the options and a
  `random` function) is exported for node tests, as `look-code.js` does.
- **1315 – Nothing new on the server.** No model, form or migration change: Save posts
  the fields as always, and the server checks them as always. The only server change is
  the template's box and its words.

## 3. Words

| English | German |
|---|---|
| Try a new look | Neues Erscheinungsbild ausprobieren |
| Mixes the colours, the letters, the shapes and the header. Text size, dark mode, motion and the home page stay as they are. Nothing is kept until you save. | Mischt Farben, Schrift, Formen und Kopfzeile neu. Textgrösse, dunkler Modus, Bewegung und Startseite bleiben, wie sie sind. Gespeichert wird erst mit «Speichern». |
| Keep: | Behalten: |
| Back | (existing msgid, «Zurück») |
| A new look is in the previews. Save to keep it. | Ein neues Erscheinungsbild ist in der Vorschau. Mit «Speichern» behalten. |
| The look before is back. | Das vorherige Erscheinungsbild ist zurück. |
| Nothing left to mix: untick a box. | Nichts mehr zu mischen: Entfernen Sie ein Häkchen. |

The German for the section names, "Dark mode", "Motion" and "Text size" must match the
editor's own labels; the builder check confirms them.

## 4. Tests

- Node: the drawn look's values are among the options; the accent and second are
  `#rrggbb` and in gamut; kept sections never change; at least one field changes; "same"
  when the heading equals the text font; deterministic with a seeded `random`.
- Page: the box with its words for an editor, none for a viewer; the script after the two
  others; the size cap; German.
- Browser: press, previews reload, the look's code changes, Back restores, keep boxes
  hold, focus stays on an `aria-disabled` button, axe clean at 390 and 1280.

## 5. Builder check (Rulings 1321–1334)

A read-only check of this draft against the code found the following; each is settled
here and overrides §2 and §3 where they differ.

- **1321 – The second colour.** A plain text box (`SecondColourInput`, forms.py) followed
  by the editor script's "none" button; empty means none. The script writes `""` for none
  and `#rrggbb` lower case otherwise, and fires a bubbling `input` on every colour box whose
  value changed, also a change to `""`, so the picker and suggestions follow.
- **1322 – A viewer, or a form without a field.** If any of the nine is not in
  `form.elements`, the script does nothing and the box stays hidden (as
  `appearance-admin.js` and `look-code.js` do).
- **1323 – Placement, for real.** Django renders all sections in one `{{ block.super }}`,
  which a test pins, so the template cannot put the box between them. The box is a
  `<section class="appearance-presets look-mix" aria-labelledby="look-mix-heading" hidden>`
  in the template next to the ready-made styles, with an `h2` in the presets' plain look
  (not the admin's coloured `.module` bar); the script moves it before the fieldset holding
  `.field-accent` and then shows it. Without the script it stays hidden where it is.
- **1324 – Keep is no fieldset.** The editor's tests count one `<fieldset>` per section, so
  "Keep:" is `<div role="group" aria-labelledby="look-mix-keep">` with a `<span
  id="look-mix-keep">`, as "Your styles" does. Its tick boxes have an `id` and no `name`, so
  they are never posted and the field-order test does not see them.
- **1325 – A pattern that does not show.** The server leaves a header pattern out when it
  would hardly show (admin.py, `pattern_colour`); a drawn pattern may then not be seen in
  the previews, and is still saved. Accepted: the same holds for a pattern chosen by hand.
- **1326 – Handlers.** The script uses `addEventListener` only and never sets `form.on*`,
  which `look-code.js` owns. Its tag comes after both existing scripts; a test checks the
  order of all three.
- **1327 – German.** "Back" and "Keep:" are new msgids («Zurück», «Behalten:»). The help
  sentence uses the editor's own words: «Mischt Farben, Schriften, Formen und Kopfzeile neu.
  Schriftgrösse, dunkler Modus, Bewegung beim Scrollen und Startseite bleiben, wie sie sind.
  Gespeichert wird erst mit «Speichern».» The English help says "motion when scrolling"
  and "text size" to match.
- **1328 – Size.** The script carries its own OKLCH conversion (the editor script's is not
  shared); the cap is 5000 bytes, not 4000. A test also pins that it holds no words, as for
  `look-code.js`.
- **1329 – Back and keep agree (replaces 1304's "also not by Back" and 1310's "every
  field").** Each stack entry holds only the fields of the sections that the press was free
  to change, as they stood before it; Back puts those back, whatever is ticked at the time.
  A hand edit to those fields after the press is undone by Back; one to a kept field never.
- **1330 – Pairs from the options.** The letter pairs of 1307 are filtered to those whose
  two values are both in the form's options; if none is left, the fonts are drawn evenly.
- **1331 – Nothing new found.** If 20 draws all match the form, nothing is pushed, nothing
  changes, and the region says "Nothing left to mix: untick a box." only when all are kept;
  otherwise it says nothing (in practice this cannot happen with a free colour section).
- **1332 – Back with nothing to go back to.** Silent: the button already says
  `aria-disabled="true"`, which a screen reader reads with its name.
- **1333 – The disabled state is kept current.** `aria-disabled` is set on load, on every
  tick's `change`, and after every push and pop; each click handler checks it itself, since
  Enter and Space still fire `click` on an `aria-disabled` button.
- **1334 – The live region.** `role="status"`, empty at first, emptied and refilled after
  50 ms (the `say` of `look-code.js`). The focus stays on the pressed button; nothing moves.

## 6. What was built (Rulings 1340a–1340i)

**Files.** `theming/static/theming/look-mix.js` (new, 4977 of its 5000 bytes);
`theming/templates/admin/theming/appearance/change_form.html` (the box, its script tag and
its CSS); `tests/test_look_mix.py` (new); `README.md` (a **Try a new look** item after the
ready-made styles); `docs/test-tour.md` (step 18 of the Appearance part).
`appearance-admin.js` and `look-code.js` (3595 bytes) are unchanged; no model, form,
migration or view changed (Ruling 1315). No test was re-pinned.

**Tests** (`tests/test_look_mix.py`). In node, with a seeded random: the groups; `toHex`
against a Python copy of Ruling 1306's steps (lowered, not clipped: lightness and hue
stay); every value among the options; the colours' format, ranges and the second colour's
four hue steps; none, plain and "No pattern" about half the time; every pair and only the
pairs, filtered by the options, the even fallback and "same"; kept sections never change;
every press changes a free field; a look equal to the form is drawn again; `null`; the
same seed, the same look. On a small stand-in page run in node: the box stays hidden
without any one of the nine; it is moved before Colours and shown; each changed field
gets its own bubbling `change` or `input` and the others none; Back in turn, silent when
empty; a kept section holds through Back and a hand edit to it stays; all kept; at most
twenty. On the page: the box, its words and `data-` words, the buttons, the keep group
without fieldset or names, the empty region, its place after the ready-made styles in the
left column, none for a viewer, the three tags in order, nowhere else, the ticks in German
equal to the German section headings; the size cap, no words in the script, the words it
reads, `addEventListener` only; the CSS rules of task 3. `tests/test_editor_sections.py`
passes unchanged.

**English msgids** (all without context): "Try a new look"; "Mixes the colours, the
letters, the shapes and the header. Text size, dark mode, motion when scrolling and the
home page stay as they are. Nothing is kept until you save." (Ruling 1327's English);
"Back"; "Keep:"; "A new look is in the previews. Save to keep it."; "The look before is
back."; "Nothing left to mix: untick a box.". The ticks use the existing "Colours",
"Letters" and "Shapes and header".

- **1340a – A value the form does not offer is never written.** "same" replaces a heading
  font equal to the text font only when the heading select offers "same"; the pattern is
  "none" half the time only when the select offers "none", otherwise one of the others
  evenly.
- **1340b – The script, like the box, is for editors only.** Its tag is inside
  `{% if has_change_permission %}`: a viewer's page loads nothing it cannot use. The script
  still does nothing when one of the nine fields is missing (Ruling 1322).
- **1340c – The help.** The sentence is the admin's `help` paragraph
  (`id="look-mix-help"`) and describes "Try a new look" through `aria-describedby`, as the
  look code's help describes its box.
- **1340d – The ticks.** Each tick's `value` is its section's key (`colours`, `letters`,
  `shapes`) and it has `autocomplete="off"`: a reload never brings a tick back, just as it
  never brings back the looks for Back (Ruling 1310). The free sections are the unticked
  boxes, read at each press.
- **1340e – Where the box is in the template.** Right after the ready-made styles'
  section, before "See the previews". Several tests cut that section at its first
  `</section>`; they still see only its own buttons. The script finds the Colours section
  from the club colour's own field (its closest `fieldset`).
- **1340f – Each handler checks the state, not the attribute.** "Try a new look" looks at
  the unticked boxes and Back at its list; `aria-disabled` is written from the same state
  on load, on every tick's `change` and after every press (Ruling 1333).
- **1340g – The look of the box.** Both rows are wrapping flex rows. The buttons are 44 px
  tall, like the look code's Copy; each tick and its label is a 44 px tall target. A button
  with `aria-disabled="true"` is at opacity .55 with `cursor:not-allowed`, and the admin's
  darker background on focus and hover is held off for it. The keyboard focus ring is a
  2 px outline in the text colour; it dims with the button and still stands out at 3.2:1
  (light) and 5.5:1 (dark).
- **1340h – The live region reserves one line**, so the fields below do not move when it
  first speaks.
- **1340i – The CSS is in the page's one style block** for editors and viewers alike; it
  styles nothing on a viewer's page, which has no box.

**Browser check** (Playwright, Chromium, own server and database; screenshots in
`/tmp/claude-0/s/869182837240/scratchpad/r57check/`). At 1280 the box is shown right
before Colours. A press by keyboard changes the fields, the colour picker follows, the
light preview's address changes, the look code changes and "Not saved yet." shows, the
region says the sentence and the focus stays on the button. With Colours kept the colours
hold. With all three kept the button is `aria-disabled`, dimmed, still focusable by
keyboard with its ring; Enter and Space say "Nothing left to mix: untick a box." and
change nothing. Back five times brings back the saved values, the saved code and preview,
hides the note, and then Back is `aria-disabled` and silent. Every button and tick is
44 px tall. At 390 the rows wrap and nothing scrolls sideways. axe finds nothing on the
whole page at 1280 and 390 (light), nor in the box in dark mode. Without the script the
box stays hidden. Chromium logs "unload is not allowed" from Django's own jQuery, with or
without this script.

**Not done here.** The German (§3 and Ruling 1327) is the main session's; so is a German
look at the box on a 390 px phone, where «Neues Erscheinungsbild ausprobieren» is the
longest button (it may wrap inside the button, which the CSS allows).

## 7. The German (Ruling 1341)

- **1341 – The German** is §3 as amended by Ruling 1327, with "Back" a new msgid of its
  own («Zurück»), which leaves "Back to the session" and "Back to the start page" their
  own longer German.

## 8. After the code review (Rulings 1342–1346)

The review ran the script against a real editor page in Chromium and 200,000 draws in node:
no drawn value the form would refuse, no section kept that changed, the events reach the
previews and the look code, and the German has no placeholder to break. Five things were
settled.

- **1342 – Enter on a tick.** The ticks sit inside the editor's form, and in Chromium Enter
  on a focused checkbox submits the form through its first button, Save: the look on trial
  was saved, against «nothing is kept until you save». Each tick now stops Enter; Space
  still ticks.
- **1343 – Fields the browser restores.** After the browser's Back to the editor, Chromium
  puts the fields' last values back without an event, so the previews and the look code
  show the saved look while Save would store another. This is not the shuffle's alone: a
  hand edit does the same. It is fixed once for every field in the editor script, after
  round 58 has landed there, not in this script: on `pageshow`, each field unlike the page
  as sent (a select's chosen option, a tick, a text's value; never a file box) fires the
  event a hand would, so the previews, the colour pickers, the dark-mode note and the look
  code follow. Checked in Chromium: after Back the three previews show the restored font
  and «Noch nicht gespeichert.» shows, where before they showed the saved look; a fresh
  load and a reload fire nothing.
- **1344 – The same look written two ways.** Classic text under classic headings and
  classic text with «same» headings look alike; a press that drew one from the other said
  «A new look…» and kept a Back step for nothing. The check for a new look now compares
  the fonts as seen.
- **1345 – Back and Keep.** Ruling 1329 stands: Back undoes a whole press, the sections
  ticked since included. The README now says that a tick holds its part when you press
  again, and that Back undoes each press whole.
- **1346 – Size.** The two guards bring the script to about 5,300 bytes; the cap of Ruling
  1328 becomes 5,400.
- **1347 – The editor script's size.** The handler of 1343 brings `appearance-admin.js` to
  16,604 bytes; its cap (Rulings 915, 1425) becomes 16,700, and its pinned length and hash
  move with it.
