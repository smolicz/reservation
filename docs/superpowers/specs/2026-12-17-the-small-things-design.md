# Round 81: the small things the critique saw

The design critique of round 79 found a handful of small flaws, each visible to every family
in some look. This round fixes them together; none changes a feature. The builder check
(findings 3621–3629) measured each flaw and chose between the draft's alternatives; its
choices are the rulings below.

## 1. Picture cards keep a tidy row (Ruling 3601)

At 1280 a series card with its «Other dates» chips set the height of its row: the card is
row 1 (`1fr`) of its list item and the chips row 2, so every card in the row stretched to
card plus chips, ending in 125–216px of empty card.

- Each list item spans two rows of the list's grid with `grid-template-rows: subgrid`: the
  cards of a row are as tall as the tallest card (at most about 90px of space inside the
  shortest), and a series card's chips hang below its card, on the page, not inside a card.
- Chips inside the card are not possible: the card is a link and the chips are links.
- The list's row gap becomes 0 and each item carries the 1.25rem below it (a negative margin
  on the list cancels the last one), so a card without chips gets one gap, not two.
- All of it in `@media screen` and `@supports (grid-template-rows: subgrid)`; without subgrid
  the items get `align-content:start` and each card ends at its own bottom. Print is
  unchanged.
- dates.css loses its `.session-cards > li{grid-template-rows:1fr auto}` (it loaded after
  cards.css and would undo the subgrid). cards.css may grow to 3700 bytes.

## 2. The month overview on a phone (Ruling 3602)

- **Fade.** In the narrow row (the `@container month (width < 35rem)` rule for
  `.months:has(> :nth-child(2))`) the next month fades out over 2rem at the edge instead of
  being cut mid-letter: a `mask-image` gradient whose ends are `--fl`/`--fr`. The right end
  fades only while «Next» is not `aria-disabled`, the left only once «Previous» is not; with
  no script (the arrows `hidden`) nothing fades. At 320 there is no peek, so nothing changes
  there. month.js's header comment says its `aria-disabled` is also a styling hook.
- **Arrows on the month's row.** The arrows sit at the end of the caption row (`.month-box`
  becomes a one-cell grid holding the arrows over the months); the caption gets `padding-block
  .75rem` and `padding-inline-end 6.5rem` while the arrows show, so a long caption wraps
  before them. About 26px less height, and the arrows belong to the month they move.
- **Today.** Today's day is marked by a bar along the top of its cell
  (`box-shadow: inset 0 3px 0 var(--accent-edge)`), no longer by a ring like the keyboard's
  focus ring. In forced colours it keeps its own rule.
- month.css may grow to 3200 bytes.

## 3. The email on a phone (Ruling 3603)

- Each fact in the confirmation's card (and the «My sign-ups» email's rows) is two table
  rows: the label above (14px, muted), the value below (16px). At every width: a mail may
  not carry a style sheet (no `<style>`), so there is no media query, and the stacked layout
  is the safe one in every mail client.
- The counts read as on the site («2 Erwachsene · 1 Kind», from `signups/_people.html`), in
  the HTML part and in the plain-text part alike, so both say the same.

## 4. An error goes when it is fixed (Ruling 3604)

- A new small script, errors.js, on the session page (open or full), the manage page and «My
  sign-ups»: when a field with an error is changed (any `input` event, the steppers' buttons
  included), its message goes, its `aria-invalid` goes, and the message's id leaves its
  `aria-describedby`. The people numbers' shared message goes when either number changes.
  The error summary at the top stays until the next submit.
- An email address that is not valid gets a Sie sentence in German, like every other
  message: «Bitte geben Sie eine gültige E-Mail-Adresse ein.» (Django's own catalogue says
  «Bitte gültige E-Mail-Adresse eingeben.»).

## 5. Lines that break well (Ruling 3605)

- A template filter `nobreak` puts a no-break space before a dash between words («Sommerlager
  – Anmeldung», also a typed « - ») and between a word and a short number after it («Saal 2»,
  «Raum 12»; not «Fest 2026»). It is applied where a title or place is shown on a page or in
  the HTML email; never in `<title>`, the calendar, the plain-text email or shared text.
- A new small sheet lines.css, linked on every themed page right after site.css: headings,
  card and row titles, the spotlight's title and the confirmation's title are balanced and do
  not hyphenate (`hyphens:manual; text-wrap:balance`). Body text keeps its hyphenation; an
  overlong word still breaks (site.css's `overflow-wrap`), only without a hyphen.

## 6. The 500 page (Ruling 3606)

Its link colour is the page's ink (`--link:#1b2327`, its own `--text`), not the default green:
the page has no club, so no club colour.

## 7. Home-screen icons from a wide logo (Ruling 3607)

A logo wider than 2:1 (or taller than 1:2) gives the initial-letter icon (`MAX_LOGO_ASPECT`
3 → 2): a 3:1 logo filled 16% of the tile, a word 12px high on a 180px icon. The icons'
revision goes up so phones fetch the new ones. Upload and the dark plate are unchanged.

## 8. A plain welcome beside the picture (Ruling 3608)

The text beside the picture is already centred; the empty look was the picture's 4:3 floor
for one short line. With a plain welcome (its `<p>` a direct child) the picture's floor is
16:9 (`.28` instead of `.375`): at 1280 the card is about 95px lower. A longer text still
grows the card; the headline welcome keeps Ruling 2070's 4:3. cover.css may grow to 1700
bytes.

## Not in this round

Nothing is dropped. Rulings 3603 and 3605 both edit the email's fact rows and are done in one
pass.
