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
