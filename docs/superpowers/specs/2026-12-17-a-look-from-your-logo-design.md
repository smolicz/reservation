# Round 83: a look from your logo

«Try a new look» (round 57) draws colours from the whole colour wheel. A club that has a
logo mostly wants its own colours: the editor already reads the logo's main colours (the
swatch row under the club colour, round 3; live for a chosen file since round 75), but the
shuffle ignored them. Website builders start from the brand (a «brand kit», «colours from
your logo»). This round lets the shuffle start from the logo, so a club gets new letters,
shapes and backgrounds in its own colours. The builder check (findings 3821–3825) built a
working prototype; its choices are folded in below.

## 1. The choice (Ruling 3801)

- In the «Try a new look» box, a row after the «Keep:» ticks (not inside that group: it is
  not a «keep») with one tick «Colours from the logo» («Farben aus dem Logo»). Like the Keep
  ticks it has no `name` and is never posted; `autocomplete="off"`; Enter on it does not send
  the form (Ruling 1342).
- The row is shown only while the logo's swatch row has at least one colour with OKLCH chroma
  ≥ 0.04 (the swatch builder already drops most greys; this catches the pale and dark
  near-neutrals it lets through). A black, white, grey or transparent-only logo has no colour
  to lend, so no tick.
- It is ticked each time it goes from hidden to shown (a club with a coloured logo almost
  always wants it); while it stays shown, the person's choice stays.
- While «Colours» is kept, the tick is `aria-disabled="true"` and dimmed, and the press
  ignores it (the colours stay as they are). It never counts for Ruling 1305 («Nothing left
  to mix» is still only for all three kept).

## 2. How the colours are drawn (Ruling 3802)

- The club colour is one of the logo's colours, each with the same chance.
- The second colour is none half the time, as today; otherwise another of the logo's colours
  if it has one, else a partner by Ruling 1306 (lightness .60–.75, chroma .12–.17) whose hue is
  the club colour's OKLCH hue plus 30, 150, 180 or 210.
- The logo's colours are used as they are, not moved into Ruling 1306's lightness band: a
  yellow logo stays yellow (moved, it turns brown). The server's palette already steps link
  colours until they pass 4.5:1 and picks the text colour on buttons and the header; the
  previews show the stepped result, and saving such a look shows the existing note that the
  colour was made a little darker for links.
- The swatches are the picture's main colours (averages of its pixels), not the colours the
  logo was drawn with; that is what the swatch row already offers.
- The background is drawn as today. With the tick off, or no logo colours, the draw is
  exactly as before (the same random sequence).
- Ruling 1309 holds: with one logo colour and only Colours free, a press changes the second
  colour or the background.

## 3. Back and the rest (Ruling 3803)

- Back works as today: the stack holds the unkept fields' values, not the tick. A logo
  removed after a press does not stop Back from restoring the colour that press replaced.
- The tick is not a setting, not part of the look code, and not in the compare view.
- A press right after a file is chosen, before its colours are read, uses the row on screen.

## 4. How the script finds the logo's colours (Ruling 3804)

- look-mix.js reads the DOM at press time; no new request and no change to
  appearance-admin.js. The logo's row is the `.appearance-logo-colours` child of the club
  colour's field whose label text equals the editor script's `data-swatches-label` (the cover's
  row and the second colour's suggestions use other labels). The colours are the buttons'
  backgrounds (`rgb(…)`, the same in every language).
- A `MutationObserver` on the club colour's field shows and hides the tick as the row is
  built, replaced or removed (saved logo, chosen file, «Remove logo»).
- look-mix.js gets the inverse of its OKLCH helper (hex → L, C, h) for the chroma test and
  the partner's hue. look-mix.js may grow to 7800 bytes.

## 5. What the builder decided (Rulings 3850a–3850m)

**Files.** `theming/static/theming/look-mix.js` (7742 of its 7800 bytes);
`theming/templates/admin/theming/appearance/change_form.html` (the row, its translator
comment and four CSS lines in the first style block; the container block is untouched);
`tests/test_look_mix.py`; `tests/test_header_edge.py` (the cap); `tests/test_german_round83.py`
(new, `xfail` until the German is written); `README.md` and `docs/test-tour.md` (step 19).
`appearance-admin.js` and `signups/static/signups/site.css` are unchanged. The one new msgid is
«Colours from the logo».

- **3850a – The same random sequence, pinned.** The logo's colour is drawn first
  (`pick(logo)`), and only when there is one; with none, no random number is used, so the draw
  is the old one. A test pins the SHA-256 of the 1200 seeded looks (all three sections free, and
  the colours alone) as the script drew them before this round, with the options frozen in the
  test so that a choice added to the model later does not move the pin.
- **3850b – «Another of the logo's colours»** is any colour of the list other than the club
  colour just drawn, each with the same chance. The partner's hue is `toLch(club colour)[2]`
  plus the step, as Ruling 1306 does for a drawn hue.
- **3850c – The press passes the logo whenever the tick is ticked;** `draw` uses it only while
  «Colours» is free, so kept colours take nothing and the other sections' draws are the same
  with or without a logo (tested).
- **3850d – The observer watches the club colour's row for children only**
  (`fields.accent.parentNode`, `{ childList: true }`), not the subtree or a `hidden` attribute
  as the plan had it: since Ruling 3052d the editor script removes and rebuilds the swatch row
  and never hides it, and it fills a row before putting it in, so adding, replacing and
  removing are each one change of that row's children.
- **3850e – The logo's row by its whole text.** Of the `.appearance-logo-colours` rows under the
  club colour, the one whose `textContent` equals `data-swatches-label`: its swatches have no
  text, so the row's text is its label, and the test holds if the label is ever wrapped in an
  element. The cover's row ("From your cover picture:") under the same box is never read. The
  colours are the swatches' `style.backgroundColor` (`rgb(r, g, b)`) written as `#rrggbb`, kept
  when `toLch` gives chroma 0.04 or more.
- **3850f – How the script tells the tick from the Keep ticks.** It is the `input` inside
  `.look-mix-logo`; the Keep ticks are the box's other inputs, so `free()` never sees it and
  Ruling 1305 counts the three sections only. (A selector with `#` or a space would break the
  test that the script holds no words.)
- **3850g – A dimmed tick does not tick.** While «Colours» is kept, a click or Space on «Colours
  from the logo» is prevented, so the browser puts the tick back and fires no `change`:
  `aria-disabled` says it is unavailable, and like the buttons (Ruling 1340f) the handler checks
  the state (`free()` without «colours»), not the attribute. Unticking «Colours» makes it live
  again with the choice it had.
- **3850h – The dimmed look** is one rule on the label,
  `.look-mix-logo:has(input[aria-disabled=true]) label{opacity:.55;cursor:not-allowed}`: the
  label is the whole 44 px target and carries `cursor:pointer` from the Keep rule, so the
  cursor has to change there. The Keep ticks' label and input rules take the logo's row by a
  selector list (`.look-mix-keep label,.look-mix-logo label`, `.look-mix-keep input,.look-mix-logo
  input`), and `.look-mix-logo[hidden]{display:none}` is needed because the row is a flex row.
- **3850i – A hidden tick keeps its state.** When the logo goes, the row hides and the tick is
  left as it is; a press then lends nothing because there is no row. When colours come back
  after none, it is ticked (Ruling 3801), whatever it was.
- **3850j – The first look.** The tick is checked by the script, never by the page (no
  `checked`, `autocomplete="off"`), once at the start and then from the observer, so a reload
  starts from the rule, as the Keep ticks do (Ruling 1340d).
- **3850k – Tests re-pinned.** The cap 5500 → 7800 in `tests/test_look_mix.py` and
  `tests/test_header_edge.py`; the 44 px test reads the Keep rule under its new selector list;
  the German section-heading test reads the ticks that have a `value` (the Keep ticks), since
  the logo's tick is a fourth label in the box. The node stand-in page grows the tick and its
  row, the club colour's row with swatch rows (a step replaces them and tells the observer, or
  stays quiet to stand for a row read before the observer ran), the editor script's tag and a
  `MutationObserver`; every earlier page test passes on it unchanged.
- **3850l – The browser test** lives in `tests/test_look_mix.py` and uses
  `in_chromium`, `needs_chromium` and `two_colour_png` of `tests/test_previews_follow_the_form.py`
  (node's Playwright; skipped where node cannot `require("playwright")`, so run with
  `NODE_PATH=$(npm root -g)`). With a saved red and blue logo: the tick shows ticked and 44 px
  tall; ten presses with the letters and shapes kept give club colours only from the logo and
  a second colour that is none or the other; Enter on the tick sends nothing; with «Colours»
  kept the tick is `aria-disabled`, at opacity .55, and Space leaves it ticked; unticked by
  hand, then «Remove logo» hides it and unticking «Remove logo» brings it back ticked.
- **3850m – Measured in Chromium** (own server, a copy of the check database, a blue and gold
  badge logo): the row is 44 px tall at 390 and 1280, nothing scrolls sideways at 390, no page
  error; six presses gave gold and blue club colours (the gold, at OKLCH lightness 0.81, written
  as it is), second colours none or the other, and all four backgrounds. Screenshots: `/tmp/claude-0/s/869182837240/scratchpad/r83/`.

## The code review (Rulings 3852a–3852e)

A read-only code review of 5953cd3..r83-wt found the seeded sequence unchanged without a
logo, `toLch` right, the row found in German and English, and the server keeping every
drawn colour readable. Its findings, ruled:

- **3852a — twin swatches count once (medium).** The logo's swatch row can show two
  near-twins of one colour (JPEG noise across a lightness band), and the draw then made
  one the club colour and the other the second colour, which the look check calls «close
  to the club colour, so it hardly shows». `lend()` keeps a colour only if it is at least
  0.03 apart in OKLab (the look check's `CLOSE_COLOURS`) from every colour kept before it.
  A one-colour badge then lends one colour and gets Ruling 3802's partner. Tests with
  twin swatches; look-mix.js's cap rises by the bytes this needs (named in the test).
- **3852b — the Chromium test can fail.** «Enter on the tick sends nothing» records the
  page's POST requests and expects none, instead of reading the URL (a saved form comes
  back to the same address).
- **3852c — a pale cream is not a club colour.** A badge's cream fill is often its
  commonest colour. `lend()` also skips very light, nearly grey colours (OKLCH L above
  .9 with chroma under .08); they stay in the swatch row for the organiser to click.
- **3852d — words.** The comment at `lend()` says the row is matched by its whole text.
- **3852e — kept as is.** Without `:has()` (Firefox before 121) the dimmed tick looks
  undimmed while `aria-disabled` and the swallowed click hold; the tick row's appearing
  after the saved logo decodes moves the editor's fields by 52px once (as the swatch row
  already does).

Decided while fixing them (Rulings 3852f–3852k):

- **3852f — what a twin is held against.** `lend()` first drops the greys (chroma under 0.04)
  and the pale creams, then holds each remaining swatch against the colours it has already
  lent, in the row's order. A dropped grey or cream holds nothing back, so a near-grey just
  beside a brown does not take the brown's place (`#443026` before `#462d1e` lends the brown).
  Of two twins the first is lent: the editor orders the swatches by their share of the
  picture, so that is the commoner one.
- **3852g — a cream-only logo shows no tick.** The tick follows `lend()` (Ruling 3801: no
  colour to lend, no tick), so a logo whose only colour is a pale cream now leaves it hidden.
  The tests' `PALE` list held the cream as lendable on purpose (chroma 0.049, just above
  0.04); it now holds the dark brown alone, and the cream (`CREAM`, lightness 0.913) is
  expected to leave the tick hidden beside the greys, and shown once the brown joins them.
- **3852h — the edges.** «Above .9» and «under .08» are strict: the script asks for chroma
  0.08 and up above lightness 0.9, 0.04 and up otherwise (`C >= (L > 0.9 ? 0.08 : 0.04)`).
  «At least 0.03 apart» is `CLOSE_COLOURS` read the other way: the square of the OKLab
  distance, from the two OKLCH triples by the law of cosines, against 0.03². The swatches are
  compared as written (`#rrggbb`), the values a saved look would carry to the look check.
  Tested on both sides: 0.029 and 0.031 apart, chroma 0.078 and 0.084 above lightness 0.9,
  and a beige of chroma 0.055 at 0.897.
- **3852i — `draw` is unchanged.** The twins are dropped where the colours are read, so
  `draw` takes the list as given; the seeded 1200-look digests are the same.
- **3852j — the cap.** look-mix.js is 8047 bytes (the twin and cream tests in one filter,
  and the comment); the cap rises from 7800 to 8050 in `tests/test_look_mix.py` and
  `tests/test_header_edge.py`, each naming Rulings 3852a and 3852c. `appearance-admin.js` is
  unchanged. README and the test tour stay as they are: «when the logo has colours» still
  says it.
- **3852k — the Chromium check can fail.** It records POSTs only from the focus on the tick
  to 300 ms after Enter. In a scratch run outside the suite (a pytest plugin serving
  look-mix.js through `page.route` with the Enter handler taken out) the test failed with one
  POST to the change page; the URL check it replaces passed behind the same route, the page
  having been sent and come back to the same address.
