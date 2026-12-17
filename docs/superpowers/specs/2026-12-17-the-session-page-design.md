# Round 79: the session page, the way families read it

A design critique (on f7e4979, screenshots in the scratchpad's crit79/) found that the
session page works but reads in an odd order and repeats itself near the form: on a phone
the sticky «Anmelden · Noch 3 Plätze frei» bar parks right above the form, whose own heading
says «Anmelden» and «Noch 3 Plätze frei» again; eleven «Weitere Termine» chips (three rows)
sit between the facts and the description; on a computer the page is one narrow column and
the club's name in the header jumps from x=128 on the home page to x=368 on a session page.
Event sites families know (Luma, Eventbrite) put the details on the left and a sign-up card
that stays in view on the right.

## 1. Two columns on a computer (Ruling 3401)

From a width the builder check proposes (about 60rem), the session page has two columns:
the picture, title, facts, description, other dates and «More sessions» on the left; the
sign-up card (its heading, places left, the form, or the waiting-list form, or the state
of a called-off, full or past session) on the right, staying in view while the left
column scrolls (`position:sticky`), never taller than the window (it scrolls inside if it
must). The manage, confirm and sent pages are not changed. Print, «larger text», every
background and card style, light and dark, and the «Bewegung reduzieren» setting work as
before. Below that width the page is one column as today.

## 2. One call to sign up on a phone (Ruling 3402)

The sign-up bar shows while the form is out of view and hides while any part of the form
is on screen (an IntersectionObserver; without script the bar is as today). It never sits
above the form. With two columns there is no bar.

## 3. Other dates take one row (Ruling 3403)

«Other dates» show the next few dates in one row (as many as fit, at most four) and an
«All N dates» chip that shows the rest in place (a disclosure; no new page). They move
below the description, above the form, on a phone; on a computer they stay in the left
column under the description.

## 4. A header that stays put (Ruling 3404)

The header's inner box (club name or logo, the pattern, the edge) has one width on every
families' page, the home page's, so the club's name does not move when a family opens a
session. Pages keep their own content width below it.

## 5. Not in this round

The status chips (round 80), the manage page's layout, the email.

## 6. Builder check (Rulings 3421–3425)

A read-only builder check walked the code and rendered a skeleton in Chromium. Its
corrections stand: only the open and the full session have a sign-up card (`#signup`);
called-off, closed and past sessions keep their one column. The bar is already hidden from
48rem, so with two columns (60rem) there is none. The bar parks above the form by design
(it is sticky inside `.before-signup`, Rulings 627/630/721); this round changes that. The
twelve other dates are Ruling 1950f's limit, not a bug. `--col` is 34rem except on a
picture-cards home page (64rem), so the header jumps only for clubs with picture cards
today — but with two columns the session page is 64rem for every club.

- **3421 — two columns, pure CSS.** New `signups/static/signups/session-columns.css`
  (cap 900), linked on the session page for open and full only, after site.css:
  `@media screen and (min-width:60rem)`: `body:has(main > #signup){--col:64rem}`,
  `main:has(> #signup)` a grid `minmax(0,1fr) 22rem`, `grid-template-rows:repeat(9,auto) 1fr`,
  `column-gap:2rem`; every child in column 1; `#signup` in column 2, `grid-row:1/-1`,
  `align-self:start`, `position:sticky;top:1rem;scroll-margin-top:1rem`,
  `max-block-size:calc(100dvh - 2rem)` (with a `100vh` fallback), `overflow-y:auto`. No
  wrapper markup (the pinned adjacency of `.before-signup` and `#signup`, and `main` ending
  with `</section>`, stay). Print is one column (screen only). The picture's `sizes` stays.
  «Larger text» at 960 px still fits (left column 496 px).
- **3422 — the bar hides while the form is on screen.** New
  `signups/static/signups/signup-bar.js` (cap 450, deferred, only with the bar): an
  IntersectionObserver on `#signup` with `rootMargin:"0px 0px 16px"` sets the bar's
  `visibility` to hidden while any part of the form is in view (its space stays, so nothing
  jumps). Without script the bar is as today. Rulings 627/630/721 («settles just above the
  form») are amended.
- **3423 — four other dates.** `PAGE_DATES = 4` (signups/dates.py): the following dates
  first, then the nearest before (1950f's order); «All N dates» (the existing `<details>`)
  from five others on. The «Other dates» block moves below the description, above the
  capacity line (the two template lines move unchanged). In a container narrower than 30rem
  with «All N dates» present, the fourth chip hides behind it
  (`#other-dates{container-type:inline-size}` and an `@container (max-width:30rem)` rule in
  dates.css; cap 1800 → 2000). Rulings 1950f/1950g/1963 are amended (four, after the
  description).
- **3424 — one header width.** The header, the notice band and the footer carry
  `style="--col:64rem"` in base.html on every families' page, in both layouts: the club's
  name, the notice and the footer start at the same place on every page, and the two-column
  session page lines up with them. A list home page keeps its 34rem column under the wider
  header (a narrow reading column under a site-wide band). Picture-cards Ruling 8.3 («header,
  main and footer share one inner width») is reversed for the header, band and footer.
  (The check offered «the home page's width»; for a list club that would put a 34rem header
  over the 64rem two-column session page.)
- **3425 — what stays.** The manage, confirm, sent, privacy and my sign-ups pages keep their
  width; «More sessions» stays after the form in the markup (Ruling 501) and sits in the
  left column on a computer.

## 7. What the builder decided (Rulings 3450a–3450j)

- **3450a — the card's place in the grid.** `#signup` gets `margin-block:1rem 0` from
  60rem: a grid item's margins do not collapse, so site.css's 1rem below the card would add
  to `main`'s own padding; 1rem above is the space it keeps from the window's top once it
  sticks. `align-content:start` keeps the left column's rows from spreading
  apart when `main` (a flex item) is taller than its content; the last `1fr` row takes what
  the card adds below the details.
- **3450b — what the left column holds.** Every child of `main` but the card: the details,
  then the rule («You can deregister…»), the club's address and «More sessions», which come
  after the card in the markup (3425). For the same reason as 3450a their margins add up
  beside the card (about 2.5rem between the places line and the rule); site.css stays as it
  is. «Larger text» at 960 px leaves the left column 477 px, not the check's 496: a desktop
  scrollbar takes 15 px; the tests accept 470 and up.
- **3450c — the bar's script.** `signup-bar.js` is linked right after `signup-bar.css`,
  deferred, wherever the bar is; not in the editor's preview, where there is no bar (the
  columns sheet is linked there: the preview is the page as families see it). It reads the
  last entry the observer reports, and does nothing without IntersectionObserver. The hidden
  bar keeps its room (3422), so on a phone, with the form in view, about 100 px stay blank
  above the card; that is the price of nothing jumping.
- **3450d — four dates, narrower still.** A second container step,
  `@container (max-width:20rem)`, hides the third chip too where «All N dates» is there: at
  320 px two chips and «All N dates» take one row (chips measure 82–121 px in German, 104–147
  px in English, the wider ones with a year). With a year on every chip a row of three may
  still wrap in English at 390 px; accepted. With four others or fewer there is no «All N
  dates», so no chip hides and the row may wrap on a phone: every date stays reachable.
- **3450e — dates.css within 2000.** The cap the plan raised (1800 → 2000) holds the two
  container rules only with shorter comments: the file's comments were cut down, no rule
  changed (1997 bytes).
- **3450f — the editor's look-preview band carries `--col:64rem` too.** It sits above the
  header in the editor's preview of a look; with the same width it keeps lining up with the
  club's name under it.
- **3450g — no new texts.** The translators' comment in `_more_dates.html` now says «only the
  first four»; the `.po` files keep the old comment until the main session's next
  `makemessages`. Comments that said «twelve» (views.py, `_more_dates.html`) say «four»
  (dates.PAGE_DATES).
- **3450h — focus after a failed sign-up on a computer.** From 60rem the card scrolls, so
  the browser's step for `#signup` focuses the card itself, not the page, and the error
  summary lost focus at load (626k came back only from the body). steppers.js now brings
  focus back at load whenever the focused element holds the marked one (the body, or the
  card around the summary), still never from a field the family is in. Amends 626k.
- **3450i — pinned pages keep their hashes.** `before_round_79` (tests/test_card_style.py)
  takes out the columns sheet's link (once, where there is a card), the bar's script (once,
  with the bar) and the `style="--col:64rem"` attributes (header, footer, notice band,
  look-preview band, each counted), and runs after `before_round_80` wherever pinned pages
  are hashed (test_card_style, test_motion, test_dates_on_one_card). No hash changed. Tests
  that match the header, notice band or footer tags themselves now expect the attribute:
  test_club_notice, test_german_round38, test_point_at_the_preview, test_appearance_admin,
  test_pattern_band, test_logo_alone, test_header_edge, test_look_on_a_phone,
  test_previews_privacy.
- **3450j — a page without other dates is unchanged.** The «Other dates» condition moved to
  the description's line, so the session page without other dates (and every preview) is
  byte for byte what it was.
- **3450k — the merge onto round 81 (main session).** Round 79's `dates.css` was written
  before round 81 moved the picture cards' chip row into `cards.css`'s subgrid (Ruling 3602),
  and the merge brought back the old `.session-cards > li` rule; it is taken out again. The
  README keeps round 80's sentence on «More sessions» (Ruling 3552a) beside the four dates.

## 8. The code review (Rulings 3452a–3452j)

A read-only code review of 764664e..8f2c878 found no high-severity bug. The merge repair
left nothing of rounds 80 and 81 undone. Focus after a failed sign-up, print, forced colours,
dark mode and axe all held from 768 to 1440 px. Its findings, ruled:

- **3452a — the bar never hides while it has focus (medium).** On a phone, Tab onto the
  sign-up bar scrolled the page (the bar sits in the 5rem scroll padding), the form came into
  view, the bar hid, and Chromium moved focus to the body: no focus ring, a jumped page.
  The bar now stays visible while it has focus, and the hide test runs again when it loses
  focus. `signup-bar.js` may grow to 500 bytes. A Chromium test at 390 px tabs onto the bar
  of a full and an open session and finds it visible and focused, and Enter brings the form.
- **3452b — the sign-up button stays in view in a tall card (medium).** On a laptop
  (1440×780 in German with a question, 1366×657 in English, and after any failed
  sign-up), the card's own scroll hid «Anmelden» below its edge with nothing to say the card
  scrolls. From 60rem the card's submit button is `position: sticky; bottom: 0` inside the
  card, on the card's own background with a hairline above it, and the card gets a
  `scroll-padding-bottom` of the button's height, so a focused field is never under it.
  Chromium tests at 1440×780 and 1366×657 (German, with a question, also after a failed
  sign-up) find the whole button inside the card's visible box. Short cards look as before.
- **3452c — four dates with a year fit (low).** English chips that show a year need 553 px
  for four. The container steps move to the widths measured with a year (about 35rem and
  26rem; the builder measures), and a test uses dates across a new year.
- **3452d — «+N more» opens every date (low).** The home card's «+3 more» showed four dates
  the family had already seen. Its link now asks for `?dates=all`, which renders «All N
  dates» open on the session page (a server-side `open`, so no script and every browser).
  Any other value is ignored, and the page is otherwise the same.
- **3452e — older iPhones.** `seen.at(-1)` becomes `seen[seen.length - 1]` (Safari before 15.4
  has no `Array.prototype.at`).
- **3452f — the bar's first frames (accepted).** On a short page the bar shows for about
  40 ms before it hides. That is harmless.
- **3452g — the picture's `sizes`.** It gains a `(min-width: 60rem)` entry for the width the
  left column draws (640 px, 720 px with larger text), so the browser never stretches a
  smaller file.
- **3452h — one column under a 64rem header (accepted).** From 768 to 959 px, and in print, a
  session page's 34rem column does not line up with the 64rem header, as Ruling 3424
  accepted for list home pages.
- **3452i — words.** 3450d and 3450e are corrected in this section: «All N dates» sits on its
  own line under the chips, and after the merge dates.css is 1889 bytes. The comment in
  `tests/test_german_round63.py` says «four chips».
- **3452j — the editor's preview stays one column (accepted).** Its page frames are never
  60rem wide, so organisers see the phone layout there, as before.

### What the fixes decided (Rulings 3452k–3452r)

- **3452k — the bar's script (3452a, 3452e).** The bar hides only while the form is within
  16 px of the window and the bar is not `document.activeElement`. The observer keeps its last
  entry's answer and the bar's `blur` asks again. The script is exactly 500 bytes, so the cap
  rose from 450 to 500 (`test_the_bars_script_stays_within_500_bytes`). It uses
  `seen[seen.length - 1]`, and a test finds no `.at(` in it. At 390 px, with the window ending
  40 px above the form, Tab from «Add to calendar» onto the bar scrolls the page and brings the
  form in, and the bar stays visible and focused. Enter brings the form into the window's top
  half, and Tab into the form hides the bar. With the old script focus fell to the body.
- **3452l — the sticky button's look (3452b).** From 60rem the card's submit button is
  `position: sticky; bottom: 0`. Chromium narrows a sticky box by its scroller's padding, so the
  button rests 1.25rem above the card's inner edge, where it always sat.
  - **How it is drawn.** The button's own `0 0 0 .75rem var(--card)` shadow fills round its
    corners (the pill buttons included). Its `::before` (`inset: -2px; z-index: -1`) casts two
    square shadows: one in the card's colour covers the card's padding beside and below the
    button, and the other, 1px higher in `var(--border)`, shows as a 1px line about .75rem above
    the button, from edge to edge.
  - **Why shadows.** They are ink, so they add no scrollable overflow and do not depend on the
    1.5px border, which Chromium snaps to whole device pixels. A pseudo-element with a real size
    gave a horizontal scrollbar, and one placed by the border let a strip of text peek out.
  - **When the line shows.** The card is a `container-type: scroll-state` container. The line
    takes `var(--border)` (through `--more`) only while the card says more of it is below. Where
    it says nothing is (at its end, or a short card), neither line nor band is drawn. A short
    card at 1280×900 is drawn as before, within two levels on the sticky layer's edge pixels, in
    soft, outlined and bold cards, light and dark, and soft and round corners.
  - **Other browsers.** A browser without scroll-state queries (Safari and Firefox today) keeps
    the band and draws no line, so a short card there shows no line either. Forced colours drop
    the shadows; the button stays opaque. Print is untouched, because the sheet is
    `@media screen`.
  - **Focus.** The card's `scroll-padding-bottom` is 6.5rem: 1.25rem of padding, the 3.25rem
    button, the .75rem band, and about 1.25rem more. Chromium scrolls a focused box only until
    its caret's line is clear, and ignores `scroll-margin`, so a tall answer box shows its top
    48 px above the band, not all of it. At 1440×780 in German with a question (bold cards) and
    at 1366×657 in English, fresh and after a failed sign-up, every field Tab reaches clears the
    band, the last one is the answer, and the button is wholly inside the card's visible box. At
    the card's end the button is at its static place, with no line. Both cases pass the same
    checks with larger text.
  - **Size.** session-columns.css grew from 846 to 1585 bytes, so the cap is 1600, the least
    step of 50 (`test_the_columns_sheet_stays_within_1600_bytes`).
- **3452m — the card at load (as before).** At 1440×780 a fresh page draws the card from 105
  to 853 px, so its foot, and the button with it, is below the window until the page scrolls by
  the header (about 90 px). The card then sticks at 16–764 px with the button at 690–742 px, and
  133 px left to scroll inside it. After a failed sign-up, `#signup` puts the card at the top at
  once. This was so before round 79's review and is left as it is.
- **3452n — the date steps, measured (3452c).**
  - **The rules.** `@container (width < 40rem)` hides the fourth chip and
    `@container (width < 30rem)` the third, where «All N dates» is there.
  - **Chip widths.** These were measured with Inter, the widest font found here. The widest
    English chip with a year is 153.8 px («Wed 28 May 2030»; the bundled fonts reach 146–148
    px), and the widest German chip is 133.6 px («Mo 28.10.2030»). With 8 px gaps, four chips
    take 639.1 px (39.94rem) and three take 477.3 px (29.83rem).
  - **The sweep.** We swept 768 to 1440 px at every pixel, in English and German, normal and
    larger text, with three programmes (across a new year, next May, Mondays).
    - The old steps (30/20rem) wrapped from 768 px up to 964–1055 px, depending on the
      programme and language, and up to 1185 px with larger text.
    - The review's 35/26rem still wrapped at 977–1055 px in English, and at 960–1003 and
      1099–1185 px with larger text.
    - With 40/30rem nothing wraps. Four chips show from 1056 px, or 1188 px with larger text;
      three show in one column (768–959 px); two show with larger text at 960–1007 px.
  - **Phones.** On phones up to 511 px wide (wider with larger text) two chips now show
    beside «All N dates», where three showed before. This holds for German chips without a
    year too.
  - **Size.** dates.css is 1918 of its 2000 bytes.
- **3452o — `?dates=all` (3452d).** Only that exact value opens «All N dates», as a server-side
  `open`. `All`, `1`, empty, `date=all` and `all ` change nothing. The page is otherwise the
  same byte for byte, except the language switch's way back, which keeps the question, so the
  dates stay open in the other language. With four other dates or fewer there is no «All N
  dates», and the question changes nothing.
- **3452p — the picture's `sizes` (3452g).** Open and full sessions, the ones with a card and
  two columns, ask for `(min-width: 60rem) min(45rem, calc(100vw - 26rem))` first. The other
  states keep one column and the old `sizes`. Lengths in `sizes` use the browser's own 16 px rem,
  so 45rem covers the 720 px that larger text draws. At 960, 1100, 1280 and 1440 px, in normal
  and larger text, Chromium asks for min(720, width − 416) px and never draws wider than what it
  asked for. At 1440 px it draws 640 px (720 with larger text). With the old `sizes`, at 1100
  px it asked for 544 and drew 640.
- **3452q — pinned pages.** No pinned page has a «+N more» link or a picture, and the new rules
  are in sheets the pinned pages only link to, so no hash changed and `before_round_79` is as
  it was.
- **3452r — left for later.**
  - **Three chips on phones.** Steps that knew whether a chip carries a year could keep three
    on phones. A container query cannot see that, so it would take a class from the template.
  - **One column with larger text.** The one-column `34rem` still asks for 544 px where the
    column draws 612 px. This predates the review and is outside 3452g.

### Merged with round 84 and round 85 (Ruling 3452s)

- **3452s — bold keeps its shadow on the sticky button.** The fixes of 3452b were built before
  round 84's button styles. Their sticky button set `box-shadow` on `#signup [type="submit"]`,
  an id selector that beat bold's `3px 3px 0` shadow (and its hover and press), so a bold
  button in the two-column card lost its shadow from 60rem. The button's shadow list now
  starts with `var(--bold, 0 0 #0000)`, which bold sets to its shadow, its hover and its press,
  and bold's `::before` starts 5px out instead of 2px, clear of the 4px hover shadow; every
  other style is drawn as before. session-columns.css is 1961 bytes; its cap is 2000. The
  thumbnail's tint on paper (3954c), built before round 85, now reads round 85's
  `header_of` like the rest of `look_thumb`.
