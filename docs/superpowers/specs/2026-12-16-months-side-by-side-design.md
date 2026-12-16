# Months side by side on a phone (round 66)

## 1. Why

A club can show a month overview above the home page's list (round 53): a small calendar for
each month with a session, at most three. On a wide screen the months sit side by side. On a
phone each month takes the full width, so three months stack into a column of about 650 px at
390 px wide. A family who opens the page on a phone scrolls past three calendars before the
first session in the list, which is the thing they came for.

Calendar apps on phones answer this by showing one month at a time and letting you swipe to
the next. Chrome's guidance for accessible carousels (2025) suggests building such a row on
native scrolling with CSS scroll snap, with previous and next buttons added by a small script
for the people who cannot or do not swipe, and the content still usable without the script.
This round does that for the month overview, and only where a single month fills the row.

Nothing changes on a wide screen, in print, or for screen readers: the three tables are still
read in order, with nothing hidden from them.

## 2. Rulings

- **2201 — where.** The months scroll sideways only when the box is too narrow for two
  months side by side, that is when today's grid (`minmax(min(100%, 17rem), 1fr)`) would put
  each month on its own row. The test is a container query on the box (`container-type:
  inline-size`, `@container (width < 35.5rem)`, or the width the implementer measures as the
  point where the grid goes from one column to two: the two must agree, with a test at the
  widths on either side). With one month only, nothing changes at any width.
- **2202 — the row.** The months sit in a new `<div class="months">` inside the box, after
  the hidden heading and before the hint. In the narrow case: `display: flex`, `overflow-x:
  auto`, `scroll-snap-type: x mandatory`, `overscroll-behavior-x: contain`, one gap of 1rem,
  each table `flex: 0 0 max(86%, min(100%, 17rem))` and `scroll-snap-align: start`. At 390 px
  the next month shows its first column or so at the right edge; at 320 px a month is as wide
  as today (cells never narrower than today's 38.5 px) and nothing peeks, so the buttons
  (2204) are the cue. In the wide case the `div` is a grid exactly like today's box, so the
  wide page looks as it does now, pixel for pixel (a screenshot comparison at 1280 px is
  part of the browser check).
- **2203 — the scrollbar stays.** `scrollbar-width: thin`, not hidden. The focus ring of a
  day link is never cut by the row's edges: the row has enough padding (block and inline)
  for the outline and its offset, checked in the browser on the first and last day of a
  month.
- **2204 — previous and next.** Below the row's top edge, aligned to the end of the box, two
  buttons, «Previous month» and «Next month» (`<button type="button">` with a visible chevron
  drawn in CSS or an inline SVG with `aria-hidden="true"`, and the words as the accessible
  name in a `.vh` span). They are in the template with `hidden`; `month.js` removes `hidden`
  only when the row overflows, and puts it back when it no longer does (a `ResizeObserver` on
  the row). Without the script, or on a wide screen, they never show. Each is at least
  44 × 44 px.
- **2205 — what they do.** «Next month» scrolls the row to the start of the month after the
  one at the row's start; «Previous month» to the one before. Smooth unless the visitor asks
  for reduced motion, then instant. At the first month «Previous month» has
  `aria-disabled="true"` and does nothing; at the last, «Next month» does the same. Not the
  `disabled` attribute: a focused button that became disabled would drop the focus. The state
  follows the scroll position (on `scrollend` where the browser has it, else on `scroll`
  with a `requestAnimationFrame` guard), so a swipe updates it too. They never wrap around.
- **2206 — no carousel semantics.** No `aria-roledescription`, no live region, no
  `aria-hidden` on months out of view. The section keeps its label «Month overview»; the three
  tables stay in the reading order; a screen reader user moves through them as today. A
  keyboard user who tabs to a day link in a month out of view gets it scrolled into view by
  the browser.
- **2207 — the script.** `signups/static/signups/month.js`, at most 1200 bytes, `defer`, only
  on the home page and only when the overview has two months or more. No strings in it: the
  words are in the template. It finds the box by a class, touches nothing else on the page,
  and does nothing (no error) if the box or the buttons are missing.
- **2208 — the sheet.** `month.css` may grow to 2400 bytes (today 1778 of 1800); the cap test
  moves to 2400 with this ruling's number. Theme properties only, as today; if the buttons
  need a property not yet on the allowed list in `test_the_sheet_uses_the_themes_properties_only`
  (for example `--bg` or `--accent-ink`), it is added there with this ruling's number. The
  buttons look like the steppers on the session page (the `−`/`+` buttons): same border, same
  corner, same focus ring, reusing their rule if it can be shared without touching `site.css`
  (whose size and hash are pinned and must not change).
- **2209 — the words.** «Previous month» and «Next month», plain `{% translate %}`, German
  «Vorheriger Monat» and «Nächster Monat». Written by the main session, test first.
- **2210 — what stays.** The overview's content, its links, dots, labels, the hint «More
  months are in the list below.», the `:target` outline, print (hidden), forced colours, the
  editor's preview (the row works there too, but the preview is `inert`, so the buttons never
  show there: the script checks for an `inert` ancestor and leaves them hidden), the category
  filter. Every whole-page test of the home page without an overview stays byte for byte the
  same.

## 2b. Builder check (Rulings 2221–2228, folded in; they win over §2 where they differ)

- **2221 — one month per row on the list layout, desktop too: accepted.** On the list layout
  the page column is at most 34rem (`--col`, site.css:18), so the box never holds two months,
  at 1280 px either: today it is a column of three months there too. The row therefore
  scrolls sideways wherever the box holds one month per row, desktop list pages included,
  and the buttons (2204) are what a mouse user uses there. The «unchanged» check of 2202 is
  made where two or more months fit: the picture-cards layout and a wide spotlight, at
  1280 px.
- **2222 — the query.** `container: month / inline-size` on `.month-box`; the rules go on the
  new `.months` child, `@container month (width < 35rem)` (35rem = 2 × 17rem + the 1rem gap,
  measured on the content box). rem in a container query follows the root, so «Larger text»
  stays consistent; one test with larger text.
- **2223 — the wide grid moves to `.months`.** `.months { display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 17rem), 1fr)); align-items: start;
  gap: 1rem }` as the box has today; `padding-inline: .5rem` stays on the box; the hint loses
  `grid-column` and gets `margin: 1rem .5rem 0` so the wide page does not move.
  `test_the_grid_cells_and_dots` moves to `.months` with this ruling's number. In the narrow
  rules `align-items: start` and `min-width: 0` on the tables.
- **2224 — the ring.** `:focus-visible` is 3px with a 2px offset (site.css:64), so the narrow
  row has `padding: .375rem` with `margin-inline: -.375rem` (the tables do not move) and
  `scroll-padding-inline: .375rem`. The `:target` clause of 2203 is struck: the list items
  are outside the row.
- **2225 — the buttons are steppers.** `<button type="button" class="step">` (site.css:204–209:
  3rem square, `--text`, `--card`, `--border`, and the `aria-disabled` look). No new theme
  property; the allowed list does not change. month.css adds only the wrapper rule
  (`.month-nav`: flex, end-aligned, a gap) and the narrow rules.
- **2226 — the script tag and the caps.** The tag goes in the scripts block inside the same
  condition as the sheet, and only with `overview.months|length > 1 and not preview_mode`.
  `test_on_the_page_differs_only_by_the_overview_the_ids_and_the_sheet` also strips the
  script tag (a `SCRIPT` pattern), with this ruling's number. `month.js` may be up to
  1600 bytes. It scrolls with `row.scrollTo({left, behavior})`, never `scrollIntoView`.
- **2227 — not in the preview, decided on the server.** The editor's preview is an iframe
  whose `<main>` is `inert`; the buttons and the script are left out when `preview_mode`
  (as motion.css is). The script needs no `inert` check; the test is «no month.js and no
  month buttons in the preview». The row's CSS still applies there.
- **2228 — where the buttons sit, and the rest.** Above the row, end-aligned, inside the
  `<section>`, after the hidden heading: `<div class="month-nav" hidden>` holding the two
  buttons (the `div` is hidden, not each button; the script unhides the `div`). The
  `<section>`'s opening tag does not change (the `BOX` pattern). `test_every_string_is_translated`
  goes red until the main session writes the German: expected, not the implementer's to fix.
  If the `rules()` helper cannot read `@container`, the container-query test asserts on the
  text.

## 3. Out of scope

- A row of month names to jump to (Chrome's «markers»): three months do not need it.
- Swiping between months on a wide screen.
- Showing more than three months.

## 4. Tests (outline)

- the template: the `.months` wrapper with the tables in it; the two buttons with `hidden`,
  `type="button"` and their words; not there with one month; no `month.js` with one month or
  no overview; `month.js` with `defer` with two or three.
- the sheet: within 2400 bytes; theme properties only; a container query; the narrow rules
  (flex, overflow-x, snap type, snap align, thin scrollbar); `site.css` unchanged.
- the script: within 1200 bytes; no words; reads `inert`; uses `aria-disabled`, never
  `disabled`; respects `prefers-reduced-motion`.
- whole-page: the home page without an overview unchanged (hash before and after).
- browser (main session): 390 and 320 px light and dark, German: the peek at 390, none at
  320, the buttons, swiping and their states, focus rings not cut, axe clean, no sideways
  scroll of the page itself; 1280 px unchanged.

## 5. German (Ruling 2260)

«Previous month» → «Vorheriger Monat», «Next month» → «Nächster Monat»: the words a screen
reader says for the two buttons; the chevrons say nothing. Proven red first in
`tests/test_german_round66.py` (the buttons read «Previous month» on a German page before the
catalogue had them).

## 6. What was built (Rulings 2250a–2250g)

Recorded in full in the plan; in short:

- **2250a** The chevrons are two icon partials, `icons/chevron-left.svg` and
  `chevron-right.svg`, drawn like the other icons and hidden from screen readers.
- **2250b** The script tells the buttons apart by their order, without a data attribute.
- **2250c** The narrow rules apply only with two months or more
  (`.months:has(> :nth-child(2))`, `.months > :not(:only-child)`): one month looks as before.
- **2250d** `gap` and `align-items` are not repeated inside the container query.
- **2250e** Next goes to the first month that starts after the row's scroll position,
  Previous to the last that starts before it (2 px of slack); `aria-disabled="true"` at the
  ends.
- **2250f** One listener, on `scrollend` where the browser has it and otherwise on `scroll`,
  once a frame.
- **2250g** The narrow row is `position: relative`, so the day words hidden for sight scroll
  and clip with it: without it the page was 921 px wide on a 390 px screen.

Checked in a browser at 390 and 320 px, light and dark, with axe clean; month.css is 2,358
bytes (cap 2,400) and month.js 1,553 (cap 1,600). Known: at the last month the scroll is
clamped, so the Sunday column of the month before shows at the left edge (from the 86 %
width; left as specified).

## 7. Merged beside round 63's pins (Ruling 2261)

Round 63's review pinned three whole pages by their sha256 as the code before round 63
served them (Ruling 1964); this round was built beside it and changes one of them, the home
page with the month overview. The test now takes this round's three additions out of that
page (month.js's tag, the nav with the wrapper's start, the wrapper's end), each found exactly
once, and the bytes left are the pinned ones: round 63 still changed nothing else there, and
this round changed only what it meant to. The other two pages must not have the nav or the
script at all.
