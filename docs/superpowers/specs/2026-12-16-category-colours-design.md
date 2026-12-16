# Round 35: a colour for each category

Status: spec. Rulings 408–419. No questions were asked; every open point is decided
below as a ruling. Built after round 34, because round 34 and this round both touch the
editor's and the members' styles, and `site.css` is near its cap.

## 1. Why

Round 24 gave sessions categories («Toddlers», «Whole family») and a filter row. In a
long programme the names are small grey text: a family scanning for «their» sessions
reads every line. Event calendars let organisers colour-code categories for this reason
(The Events Calendar's category colours, Corsizio's colour-coded categories). Colour may
supplement the name but must never replace it (WCAG 1.4.1 Use of Color; Trumba's
calendar guidance says the same for categories).

## 2. What changes

- On the category's page in the organiser area, a choice **Colour**: no colour (the
  default) or one of seven, shown as round swatches with their names.
- On the members' pages, a small round dot in that colour before the category's name:
  in the filter row, in the category line of each session (list and picture cards), and
  on the session page.
- In the organiser area, the same dot before the name in the category list and in the
  session's category boxes, so the organiser sees what members will see.

## 3. Rulings

- **Ruling 408 — the palette.** Seven colours from the Okabe–Ito palette, which stays
  distinct for the common colour-vision deficiencies and in grey: orange `#E69F00`, sky
  blue `#56B4E9`, green `#009E73`, yellow `#F0E442`, blue `#0072B2`, red `#D55E00`
  (vermilion), purple `#CC79A7`. Black is left out (it reads as text). No free colour
  picker: seven named colours keep the dots distinct from each other, and the club's
  own colour stays the accent.
- **Ruling 409 — the field.** `Category.colour`, `CharField(max_length=10, blank=True,
  default="")` with the seven keys `orange, sky, green, yellow, blue, red, purple` as
  choices and "" as «No colour». A stored key this version does not know shows no dot.
  Migration after round 34's.
- **Ruling 410 — the dot.** `<span class="dot" aria-hidden="true" style="background:#…">`
  before the name, the colour from a fixed server-side table (never from the stored
  value itself). `0.625em` round, `margin-inline-end: .3em`, and a 1px ring in
  `currentColor` (`box-shadow`) so yellow stays visible on white, blue on dark, and any
  dot on a selected chip filled in the accent colour. The name is always there as text;
  the dot adds nothing for screen readers.
- **Ruling 411 — where.** The filter chips (`_category_row.html`), the category labels
  (`_category_labels.html`, which serves list rows, picture cards and the session page),
  the session admin's category boxes, the category admin's list (a column **Colour**
  with the dot and the colour's name) and its change form (radio buttons with swatches).
  Not in emails, the calendar feed, the poster or the printable programme (round 18's
  programme is printed, often in black and white).
- **Ruling 412 — the middle dot.** The «·» between labels stays: it separates names for
  people who cannot tell the colours apart, and the coloured dot sits *after* it, before
  the next name.
- **Ruling 413 — forced colours.** In Windows' high-contrast mode the dot keeps its ring
  (`box-shadow` is dropped there, so the rule adds `forced-color-adjust: none` to the dot
  only if the browser check shows it vanishes; the name carries the meaning either way).
- **Ruling 414 — the examples.** The example categories get colours (Toddlers orange,
  School children sky blue, Whole family green), so the feature shows on first start.
  Existing example categories in a club's database are not changed by the migration.
- **Ruling 415 — not part of the look.** A category's colour belongs to the category, not
  to the club's look: not in `LOOK`, not in styles, not in earlier looks.
- **Ruling 416 — the admin radio buttons.** Django's `RadioSelect`; each label gets a
  swatch through `label:has(input[value="orange"])::before` rules in the organiser area's
  own CSS, so no widget template is needed. «No colour» has no swatch.
- **Ruling 417 — size budget.** The dot's rule goes in `site.css`. If round 31, 32 and 34
  have used the room under the 19000-byte cap, raise it by at most 300 bytes in every
  test that pins it, with the reason in the commit message.
- **Ruling 418 — German.** «Farbe», «Keine Farbe», «Orange», «Hellblau», «Grün», «Gelb»,
  «Blau», «Rot», «Violett».
- **Ruling 419 — scope.** The field, the dots in the places of Ruling 411, the admin
  choice, the example colours, README and German. No colour in the calendar feed (RFC
  7986's `COLOR` takes only CSS colour names), no per-category header colour, no
  legend (the names are the legend).

## 4. Tests

- Model: the field, its choices in order, the default, the migration's place.
- Members' pages: a coloured category gives one dot per place (chip, list row, card,
  session page) with the table's colour and `aria-hidden`; no colour gives byte-for-byte
  the old markup; an unknown stored key gives no dot; the name is still text after the
  dot; the «·» separators are unchanged.
- Admin: the change form's radio buttons; the list column; the session's boxes show the
  dot; the CSS rules for the swatches exist.
- Examples: the three example categories have their colours; «Remove examples» still
  removes them.
- The `site.css` cap.
- German.

## 5. Out of scope

- Free colours, colours per session, a legend, colours in the feed or on paper.
