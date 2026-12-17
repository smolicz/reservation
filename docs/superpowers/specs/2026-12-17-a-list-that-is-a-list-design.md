# Round 91: a list that is a list («Eine Liste, die eine Liste ist»)

Date: 2026-12-17. Rulings 4601–4609; builder check 4621… (§3); main session 4640…;
built 4660a… (§4).

## 1. Why

«List» is the default layout of the home page (Ruling 239) and is meant to be the compact
one. On a phone it is not. Measured in Chromium at 390 × 844, German, the r15check data, the
green default look, list layout, DPR 1 (the critique's findings 3, 4, 8 and 9, each checked
against the code):

- **Rows as tall as picture cards.** The three rows measure 461, 370 and 399 px (Larger text
  576, 451, 487); picture cards on the same page measure 434–480. Below 32rem site.css puts the
  session picture across the top of the row as a 3:1 strip (316 × 105 px, Ruling 19), then the
  4rem date tile beside a text column of 236 px (217 px with Larger text), where title, time,
  place, fee, categories and chips each take a line or two. The home page is 3,686 px tall
  (4,352 Larger).
- **The series row is a block.** Under a card with eleven further dates, eight chips and
  «+3 weitere» take four rows: 233 px at 390 in either layout (the critique measured 179 on
  another day, with fewer year chips) and 285 px in a 320–331 px card column at 1024–1280. In December every January chip
  carries the year («Do 7.1.2027», 111–121 px wide against 75–92 px without it, Ruling 2926).
- **«Weitere Termine» takes two rows on the session page** at every width from 320 to 1280:
  the chips, then «Alle 11 Termine» on a line of its own (Ruling 1963's `<summary>`,
  `display:list-item`, `line-height:2.3`), 130 px in all.
- **A blank band above the form.** The sign-up bar is `position:sticky` inside
  `.before-signup`; signup-bar.js hides it with `visibility:hidden` while the form is in view,
  and the hidden bar keeps its slot (Rulings 3422, 3450c: «about 100 px stay blank … the price
  of nothing jumping»). Measured: 92 px between the capacity line and the form.

Where this round departs from the critique:

- **No picture at all in a compact row**, not a 56 px square: at 320 px with Larger text a
  3rem tile and a square leave the title under 7.5rem (Ruling 19's own argument, still true).
- **Two chips and «Alle N Termine» on the home page, decided on the server**, not «three or
  four by container width»: with the month overview each chip carries the id a day in the
  calendar links to, and a chip hidden by a container query would swallow that jump.
- **The year on a chip only when it is a year or more away**, so turn-of-year chips stay
  narrow; the critique left the year rule alone and asked for one row anyway.

## 2. Rulings

- **4601 — a compact row on a phone.** A new sheet, `signups/static/signups/rows.css`
  (screen only; cap 1000 bytes; 937 as drafted), turns each list row below 32rem (the width at
  which site.css switches from the strip to the square) into one flex row: the date tile, 3rem
  wide, beside the title; time, place, fee and categories flowing after them on one or two
  lines at .9375rem; the chips on a line of their own. The markup of `_session_row.html` does
  not change: `.session-text` becomes `display:contents`, so its parts join the card's own flex
  row in source order (a `<span>` has no role, so the reading order and the accessible name of
  the card's link stay as they are). From 32rem up, and in print, rows are as today. The
  sheet, exactly (the builder may only format it):

  ```css
  @media screen and (max-width: 31.99rem) {
    .session-list .session-card { align-items: center; gap: .125rem .75rem; padding: 1rem; }
    .session-list .session-text { display: contents; }
    .session-list .date-tile { width: 3rem; padding: .3rem 0 .35rem; margin-bottom: .25rem; }
    .session-list .date-tile .wd { font-size: .6875rem; }
    .session-list .date-tile .day { font-size: 1.375rem; }
    .session-list .date-tile .mon { font-size: .75rem; }
    .session-list .session-text > strong { flex: 1 1 calc(100% - 3.75rem); margin: 0 0 .25rem; }
    .session-list .session-text > .meta { font-size: .9375rem; gap: .375rem; }
    .session-list .session-text > .chips { flex: 1 1 100%; margin-top: .375rem; }
    .session-list .session-thumb { display: none; }
  }
  ```

  Linked where list rows are: on the home page in the slot cards.css has today,
  `{% if theme.layout == "cards" %}…cards.css…{% elif sessions %}<link … rows.css>{% endif %}`
  (picture-card pages and pages without sessions keep their bytes); on the session page, on a
  line of its own right after the dates.css line, `{% if more_sessions and not preview_mode %}`
  («More sessions» uses the same partial and measures 339 and 248 px today).

  Measured with the sheet (cards are the `.session-card` links; the series row is separate):

  | width | Standard, px | Larger text, px |
  |---|---|---|
  | 320 | 281, 225, 219 | 370, 279, 301 |
  | 360 | 259, 219, 219 | 316, 253, 246 |
  | 390 | 233, 219, 194 (was 461, 370, 399) | 316, 253, 246 (was 576, 451, 487) |
  | 430 | 233, 194, 194 | 291, 246, 246 |
  | 600, 1280 | as today | as today |

  At 390 the home page is 2,942 px (was 3,686), 3,420 with Larger text (was 4,352); «More
  sessions» 233 and 219 (was 339, 248). The 233 px row is the one with three chips on two
  lines (Heute, Beispiel, Ausgebucht – Warteliste offen); every row with one line of chips is
  under 220 px. No sideways scrolling at any width.
- **4602 — no picture in a compact row.** The thumb is `display:none` below 32rem; a lazy
  image that is not displayed is not fetched, so phones also save the download. Reasons: the
  list is for scanning dates and times; a club that wants its pictures large on phones has
  «Bildkarten» (picture cards are unchanged); the session page's own picture is unchanged; and
  a square beside the title costs the title its width (4601's 320 px Larger-text row). Ruling
  19's 3:1 strip is withdrawn for the list. The session editor's crop preview «In the list on
  phones» (`signups/admin.py` `FRAMES`, the `strip` frame, 12rem × 3:1) shows a crop families
  no longer see: it goes, with its `.picture-frame-strip` rule in
  `admin/signups/session/change_form.html`; the preview keeps «On the session page» and «In
  the list on larger screens». Its msgid becomes unused (no new words).
- **4603 — the year on a chip when it is a year or more away.** `chip_date` writes the year
  only when the local date is on or after the same day of next year (seen on 29 February,
  that day is 1 March), so within the coming twelve months each day and month happens once
  and needs no year; «Do 7.1.» seen on 17 December means next January. Farther dates keep «Sa 1.1.2028»
  (the msgid and its context «date chip, another year» stay). The screen-reader text keeps the
  full date with the year. Replaces Ruling 2926's «not this year's» and the year cases of
  2952d.
- **4604 — the home page's series row: two chips and «Alle N Termine».** With up to three
  further dates every date is a chip, as today. With more, the first two are chips and the
  third chip is a link «Alle N Termine» to the page «+N more» links to today (the first date's
  page, the next date's when the first is under way) with `?dates=all#other-dates` (Ruling
  3452d), where «Alle N Termine» opens. N is the number that page's own «Alle N Termine» shows:
  the further dates, one fewer when the card's session is under way. The words are the
  existing msgid «All %(count)s dates» (context «date chip»; German «Alle %(count)s Termine»);
  «+%(count)s more» goes. With the month overview, the dates from the third on keep their ids
  as empty spans in that chip's `<li>` (as dates past the eighth do today), and dates.css's
  `.dates :target ~ a` outlines the chip. The chip wraps to two lines like a date chip (4605's
  rule). Both layouts (the row is the same under a list row and a picture card). Replaces
  1902's «at most eight chips … +N more». Measured: one row, 73 px, at every width from 320 to
  1280 (Standard), 81 px with Larger text from 360 up; at 320 with Larger text it wraps to two
  rows (142 px), the fallback.
- **4605 — the session page's «Weitere Termine» in one row.** «Alle N Termine» (the existing
  `<details>`) ends the chips' row as a chip of at most two lines; opened, its list takes the
  row's place as today. dates.css, the «All N dates» block replaced by:

  ```css
  #other-dates:has(details) { display: flex; flex-wrap: wrap; align-items: center; gap: .25rem .5rem; }
  #other-dates:has(details) > .dates-label, .all-dates[open] { flex: 1 0 100%; margin: 0; }
  .date-more, .all-dates summary { max-width: 6.5rem; white-space: normal; text-align: center; }
  .all-dates summary { display: list-item; align-content: center; cursor: pointer; }
  .all-dates[open] summary { margin: .25rem 0 .5rem; }
  .more-dates:has(.all-dates[open]) > .dates { display: none; }
  @container (width < 40rem) { #other-dates:has(details) > ul > :nth-child(4) { display: none; } }
  @container (width < 30rem) { #other-dates:has(details) > ul > :nth-child(3) { display: none; } }
  @container (width < 17.5rem) { #other-dates:has(details) > ul > :nth-child(2) { display: none; } }
  ```

  The new 17.5rem step is for Larger text at 320 px (a container rem is the root's 18 px
  there). The summary keeps its marker and is 44 px tall at least (`.date-chip`); one English
  line («All 11 dates» fits in 6.5rem at some counts) is centred by `align-content`. dates.css
  grows from 1,918 to 2,394 bytes: its cap goes from 2000 to 2400. Measured: one row (73 px;
  81 with Larger text) at 320, 360, 375, 390, 412, 430, 600 and 1280, Standard and Larger
  (was 130); two chips and «Alle» below 30rem, three to 40rem, four above. Amends 1963 (the
  summary below the chips), 3423 and 3450d (the steps' room), 3452c (steps measured with a
  year: a chip a year or more away may still push «Alle» onto a second line; accepted).
- **4606 — the bar is fixed, and leaves no band.** signup-bar.css: the bar is
  `position:fixed` at the screen's foot, inset like the page's column
  (`inset:auto max(1rem, (100% - var(--col)) / 2) 0; width:auto`), so hidden it takes no
  room; `.before-signup`'s 1rem bottom padding (the parking space) goes; the footer gains
  `padding-bottom: calc(5rem + env(safe-area-inset-bottom))` on narrow screens, so the page
  ends above the bar (padding on `body` would leave a band of page colour under the footer).
  Kept: `scroll-padding-bottom:5rem` (a focused field never under the bar, WCAG 2.4.11), the
  safe-area padding, the radius, the shadow (`0 -2px 12px rgb(0 0 0 / .12)`, test_button_style
  counts it), the focus ring, forced colours, «hidden from 48rem and in print», the script.
  Exactly:

  ```css
  @media (max-width: 47.99rem) {
    html { scroll-padding-bottom: 5rem; }
    .site-footer { padding-bottom: calc(5rem + env(safe-area-inset-bottom)); }
    .signup-bar {
      --r: min(var(--radius-button), var(--radius));
      position: fixed; inset: auto max(1rem, (100% - var(--col)) / 2) 0; z-index: 1; width: auto;
      padding-bottom: calc(.625rem + env(safe-area-inset-bottom));
      border-radius: var(--r) var(--r) 0 0;
      box-shadow: 0 -2px 12px rgb(0 0 0 / .12);
    }
  }
  ```

  The sheet is SHA-pinned (test_the_session_page.py
  `test_the_bars_sheet_stays_as_it_was`): the pin goes, replaced by a cap of 1100 bytes (1,036
  as drafted) and tests of these declarations. Measured at 390 (and 320, both text sizes): the
  gap above the form 24 px (27 Larger; it was 92), which is the capacity line's own margin; the
  bar 358 × 52 at the bottom, visible at the top of the page, hidden with the form in view,
  visible again at the page's end, where the footer's last link ends 64 px above it; nothing
  moves when it hides (the form's top is the same before and after). Without script the bar
  always shows and the footer's padding keeps the page's end clear. Tab order is unchanged
  (the bar is still before the form in the source). Replaces 3422's «its space stays» and
  3450c's «about 100 px stay blank»; 627/630/721's «settles above the form» stays amended.
- **4607 — what stays byte for byte, and the proof.** site.css, cards.css,
  `_session_row.html` and the templates' other lines are untouched. Pages that change:
  - a home page in the list layout with sessions, and a session page with «More sessions»:
    one `<link>` to rows.css;
  - a home page with a kind of four or more further dates (either layout): its series row;
  - any page with a chip less than a year away in the next calendar year: that chip's text.

  A new helper `before_round_91(html)` in tests/test_card_style.py takes the rows.css link
  out, asserting it is there exactly once on list home pages with sessions and session pages
  with «More sessions» and nowhere else; every byte-for-byte page test applies it after the
  earlier helpers (test_card_style, test_dates_on_one_card, test_heading_font, and the ones
  rounds 85–88 added). A pinned page whose fixture has a series of more than three further
  dates or a near next-year chip is re-pinned only with its diff, limited to that row, in §4.
  Picture-card pages without such a series, list pages without sessions and session pages
  without «More sessions» keep their pins as they are. The static sheets (dates.css,
  signup-bar.css) change no page's bytes.
- **4608 — the tests.** In tests/test_a_list_that_is_a_list.py unless named:
  - rows.css: the declarations above, cap 1000, linked exactly where 4601 says (both
    layouts, with and without sessions, preview included, session pages with and without
    «More sessions»);
  - Chromium at 320, 360, 390 and 430, German, both text sizes, and with round 88's Large and
    Capitals headings: every list row with one line of chips ≤ 220 px at 390 Standard, ≤ 320
    with Larger text, the title's left edge right of the tile, no thumb displayed and no image
    request for it, no sideways scrolling; at 600 the row is as today (the square shows);
  - `chip_date` at 17 December 2026: 7 January 2027 without the year, 17 December 2027 with
    it, 16 December 2027 without; seen on 29 February 2028, 28 February 2029 without it and
    1 March 2029 with it; the local date decides (2952d's 00:30 on New Year's Day);
  - the series row: 3 further dates give 3 chips and no «Alle»; 11 give 2 chips and «Alle 11
    Termine» linking to `?dates=all#other-dates`; under way gives «Alle 10 Termine» and the
    next date's page; with the overview the ids of the third to eleventh date are in the
    «Alle» chip's `<li>`; Chromium: one row at 320–1280 Standard;
  - «Weitere Termine»: one row (all items share one top within 2 px) at the widths of 4605
    in German and English, both text sizes; opened, the list replaces the chips;
  - the bar: the gap above the form ≤ 28 px at 390 both text sizes; the bar's rectangle at
    the viewport's bottom, inside the column; hidden with the form in view and the form's top
    unchanged; at the page's end the footer's links above the bar; with focus on the bar it
    stays (3452 tests keep passing);
  - test_admin_pictures: two frames.
- **4609 — the words.** No new strings. The home chip reuses «All %(count)s dates»; give it a
  `# Translators:` comment («on the home page, the last chip under a card when it shows only
  the first two further dates: a link to every date, e.g. "All 11 dates"»). «+%(count)s more»
  (context «date chip») and «In the list on phones» become unused; the main session drops
  them from the .po. No `test_german_round91.py` is needed: a test renders the German home page
  and finds «Alle 11 Termine». README («Layout of the home page»): «On phones the list shows
  each session as a compact row, without its picture; picture cards show the pictures.» and
  the series row's two chips; docs/test-tour.md: the home page at 390 (rows, series row), the
  session page (one row of dates, no gap above the form).

## 3. Builder check (Rulings 4621–4639) and what the main session decided

The read-only builder check binds over §2 where they differ; the main session's rulings bind over both.


Measured in Chromium on a copy of the integ checkout with the draft applied (work copy `bc91/work`), full suite run on it: 40 failed, 10277 passed. The checkout was not touched.

**4621 — Measured numbers stand, test limits do not.** The draft's row-height table reproduces exactly with the draft rows.css (390 S: 233/219/194; 390 L 316/253/246; 320 S 281/225/219; 320 L 370/279/301; baseline 461/370/399; page 3102 vs 3686). Hidden thumbs are not fetched (0 image requests). But with round 88 headings simulated, «≤220 px at 390 S for a row with one line of chips» fails: Large 233/259/194 (long German title 259), 390 L 331/291/262; Capitals 233/238/194, 390 L 316/268/246. Ruling: pin the limits as ≤265 at 390 S, ≤340 at 390 L, ≤330 at 320 S, ≤400 at 320 L (all with headings Large or Capitals), and test with Standard headings only; the Large/Capitals numbers go in the spec as a comment, not as a test. A 79-character German compound title: 317 at 320 S, 247 at 390 S, no sideways scroll.

**4622 — `display:contents` on `.session-text` is safe.** Applied only to `<span class="session-text">` (no role, no tabindex, not a landmark). Chromium accessibility snapshot of the list is identical before and after. Add one test: the rule selects `.session-text` only, nothing with a role.

**4623 — Ruling 4640 is overturned by measurement: no picture in compact rows.** A 3.5rem square at the end of the title row adds height: 390 S long-title row 225 vs 219 (title wraps to 3 lines, column 196 vs 264 px); 390 L 316/279 vs 316/253; 320 S 287/249/225 vs 281/225/219; 320 L 403/358/334 vs 370/279/301 with the title column down to 102 px (4–7 lines) — it breaks. 3rem square: still 390 S 223 vs 219 and 320 L 330 vs 279. So below 32rem the picture stays hidden (`display:none`; lazy hidden images are not fetched). The admin preview «In the list on phones» (the `.picture-frame-strip`) is removed as the draft says; the msgid «In the list on phones» and «+%(count)s more» become unused (no test checks .po for unused ids; leave them, do not compile-clean).

**4624 — Fixed sign-up bar: keep the draft CSS, three facts to state.** (a) No `viewport-fit=cover` in base, so `env(safe-area-inset-bottom)` is 0: keep the `env()` padding as harmless, do not add `viewport-fit`. (b) Keyboard: JS hides the bar whenever any part of the form is within 16 px of the viewport, so it cannot cover a focused field (2.4.11); mobile browsers put fixed bars behind the keyboard; no-JS keeps `scroll-padding-bottom:5rem`. (c) No script: bar always shown, overlays the form bottom, page end reachable thanks to the footer padding (last footer link 76 px above bar at S, 81 at L). Print: bar `display:none`. Forced colours: the bar is ButtonFace/ButtonText with 2 px border (measured). Bar 358×52 at 390, 288 wide at 320, 59 high at Larger text. Gap above the form: 92 → 24 px for an open session.

**4625 — The draft's «3452 tests keep passing» is wrong.** With a fixed bar, focus on the bar does not scroll the page. `test_the_session_page::test_on_a_phone_tab_onto_the_bar_keeps_it_and_enter_brings_the_form` fails (y stays 0). Ruling: Enter or click on the bar must scroll the form into view by script (`form.scrollIntoView({block:"start"})` on click of the bar link, keeping the href `#anmelden` as no-script fallback); update the test to press Enter and expect the form in view. `test_on_a_phone_the_bar_shows_only_while_the_form_is_out_of_view` must restrict its «never just above the form» check to `step["form"]["top"] > 0` (after passing the form the bar shows again).

**4626 — signup-bar.css: the SHA pin becomes a cap.** `test_the_session_page::test_the_bars_sheet_stays_as_it_was` is replaced by declaration checks (`position:fixed`, `bottom:0`, no `sticky`) plus size cap 1100 B (measured 1036). `test_within_reach::test_the_sheet_is_small` cap 900 → 1100. `test_within_reach::test_below_48rem_the_bar_sticks_to_the_bottom`: `sticky` → `fixed`, drop the `.before-signup{padding-bottom:1rem}` assertion, assert the footer padding instead. site.css is untouched and its pin stays. Round 90 claims signup-bar.css unchanged and may add its own SHA pin: that pin must also become the same cap.

**4627 — 4603 (year only when a year or more away): accepted.** Rule: year shown if date ≥ same day next year (29 Feb → 1 March). Chips are future-only (`other_dates` returns only not-started sessions), month headings already read «Januar 2027», screen-reader text keeps the full date. December/January with a German family: in December «Do 7.1.» is read as next January, which is correct; there is no ambiguity inside the year window. It also removes new-year flakiness from date-dependent tests. Round 89 emails (4404/4425 subject via `chip_date`) now omit the year for dates under a year away: update r89 text/tests that pin a year.

**4628 — 4604 «Alle N Termine» chip: accepted; N counts all further dates** (rows, minus 1 when the card's own session is under way). Threshold >3 kept. For N ≤ 4 the target page shows chips without `<details>`; the label is still true. GET `?dates=all` is read-only; no CSRF or token change; no email change.

**4629 — 4605 session-page «Weitere Termine» in one row: the draft step fails; use `<20rem`.** With the draft's 17.5rem step English gives 123 px at 320 S and 138 px at 360/375/390 L (117+103+8+117+8 = 353 vs container 354: zero slack). Ruling: replace the step by `@container (width < 20rem) { … :nth-child(2){display:none} }`. Measured then: 73 px (S) / 81 px (L) one row at all widths 320–1280, German and English; cost: one chip + «Alle» at 320 S and ≤390 L. dates.css stays under the 2400 B cap. Home series row (German): 73 px at 320–1280 S, 81 px L from 360, 142 px (two rows) at 320 L; English home series 127 at 320 S and 142 at 320/360 L (wrap fallback, accepted).

**4630 — Called-off, past and series sessions.** Called-off and past sessions appear in no list row (views filter `cancelled_at__isnull=True`), but their own pages show «Weitere Termine» rows and load rows.css; no bar there. No change needed; add no test.

**4631 — Page-hash helper `before_round_91`.** Strips the `rows.css` link (home: scripts block; session page: after dates.css) and nothing else. Apply it in: `test_card_style` (the two list pages; cards page unchanged), `test_dates_on_one_card` (`VARYING_1964` does not blank `<style>`: re-pin), `test_motion` (PAGES_NONE), and **`test_cover_style::test_the_band_page_is_byte_identical` (5 pages; missed by the draft)**. `test_heading_font` does NOT need the helper (draft wrong).

**4632 — Admin strip removal.** Remove `strip` from FRAMES and `.picture-frame-strip` from change_form.html; update tests expecting three frames/captions.

**4633 — German.** «Alle %(count)s Termine», «Weitere Termine» in Swiss spelling (no «ß»), formal «Sie» unaffected; the chip's visible text and aria-label both carry the count.

**4634 — Accessibility.** Targets: chips and «Alle» link keep min 24×24 px (WCAG 2.5.8); focus ring unchanged; reduced motion — no animation added; forced colours — nothing relies on colour alone.

**4635 — Fixture fragility.** Several Chromium tests have 1 px slack at 320 S; give those assertions 2 px tolerance and do not tune the CSS to the fixture.

**4636 — Docs.** README «Layout of the home page» (~line 628) and docs/test-tour.md updated: compact rows, no picture below 32rem, fixed bar.

**4637 — Round overlaps.** r88 (headings) see 4621; r89 4408 moves the full-session notice into the card, changing the full-state gap in 4624; r89 subject years see 4627; r90 SHA see 4626; r92 re-pins the same `test_dates_on_one_card` page hashes: build r91 first.

**4638 — Security.** No state change on GET, no new token, no prefetch effect; the bar is a plain link.

**4639 — Test update list** (existing tests to change):
- test_admin_pictures: `test_change_page_with_picture_shows_frames_script_and_remove` (3 → 2 frames/captions)
- test_copy_session: `test_a_failed_save_keeps_the_note_and_the_preview`, `test_the_add_form_previews_the_source_picture_and_offers_remove` (missed by draft)
- test_german_round4: `test_previews_and_remove_in_german`
- test_card_style: `test_soft_renders_the_pages_byte_for_byte_as_before[home-list-auto]`, `[session-list-off]` (use before_round_91)
- test_cover_style: `test_the_band_page_is_byte_identical[fields0..4-list]` (5)
- test_motion: `test_no_motion_renders_the_pages_byte_for_byte_as_before[home-list-auto-none/slide, preview-list-auto-none/slide, session-cards-auto-none/slide, session-list-off-none/slide]` (8)
- test_dates_on_one_card: `test_a_chip_in_another_year_adds_the_year`, `test_the_chips_under_a_card_name_the_year_when_it_is_another`, `test_at_most_eight_chips_then_more`, `test_every_date_of_a_year_of_weeks_can_be_reached`, `test_more_dates_land_on_the_more_chip_with_the_overview`, `test_one_more_is_singular`, `test_the_chips_words`, `test_the_overview_s_hint_stays_and_more_says_how_many`, `test_the_pages_without_kinds_are_served_as_before_round_63[home, list, overview, session page]`, `test_the_sheet_is_small_and_has_its_rules` (cap 2000 → 2400)
- test_german_round63: `test_the_card_s_chips_are_german`, `test_one_more_date_is_german_too` (missed by draft)
- test_the_session_page: `test_more_on_the_home_card_asks_for_every_date`, `test_the_bars_sheet_stays_as_it_was`, `test_the_dates_sheet_keeps_a_narrow_row_to_one_line` (cap 2000 + container rules), `test_the_other_dates_take_one_row_and_open_the_rest_in_place[de]/[en]`, `test_four_dates_with_a_year_never_wrap_between_the_steps`, `test_on_a_phone_tab_onto_the_bar_keeps_it_and_enter_brings_the_form`, `test_on_a_phone_the_bar_shows_only_while_the_form_is_out_of_view`
- test_within_reach (missed by draft): `test_the_sheet_is_small`, `test_below_48rem_the_bar_sticks_to_the_bottom`

### What the main session decided

- **4640 — (struck by 4623).** The main session had asked for a small square picture in a
  compact row. The builder check measured that it adds height at 390 px (225 against 219 px) and
  leaves a 102 px title column at 320 px with Larger text; compact rows show no picture, as the
  draft said.
- **4641 — the builder check stands.** Rulings 4621–4639 are accepted in full: the row limits of
  4621 (≤ 265 px at 390 px Standard text, ≤ 340 px Larger, with Standard headings), the fixed bar
  with the script and test changes of 4625 (a tap or Enter on the bar scrolls to the form; the
  bar shows only while the form's top is below the window), the `<20rem` step of 4629, and
  `before_round_91` where 4631 lists it.
- **4642 — order.** Round 91 is built after round 90 and before round 92, which re-pins the same
  page hashes in tests/test_dates_on_one_card.py.

## 4. Built (Rulings 4660a…)

Built on c60871a (rounds 86–90 with their German). §3 and 4640–4642 were followed; where they
left a choice, or where a fact they quote no longer held:

- **4660a — An earlier year keeps its year.** `chip_date` shows the year from the same day next
  year on (29 February → 1 March), as 4603, and also for a date in an earlier year (a past date
  in December seen in January must not read as this year). Msgid and context unchanged.
- **4660b — Round 88's fifteen-letter check is done as a phone draws.** test_heading_style's
  Chromium harness keeps classic 15 px scrollbars, so at 320 px the compact title column is
  179 px and «Kinderflohmarkt» in Literata Large or Capitals needs 184–187 px; on a phone
  (overlay scrollbar) the column is 194–196 px and it fits. That test now skips compact rows at
  320 px; test_on_a_phone_a_fifteen_letter_title_stays_whole_beside_the_tile checks them with
  overlay scrollbars, five fonts × three heading styles.
- **4660c — `.session-list > li { min-width: 0; }` in rows.css.** 4621's «no sideways scroll» did
  not hold: a flex row's min-content (tile, gap, longest word) widened the `.session-list` grid's
  auto column, 27 px at 320 px with Large headings and Larger text, 175 px for a 42-letter
  compound at Standard, on the home page and in «More sessions». The line stops it; a test
  guards it with two long German titles. rows.css is 875 bytes (cap 1000).
- **4660d — The one-row checks run as a phone draws.** With classic scrollbars English Larger
  text at 411–416 px wraps «Other dates» (box 361 px, row 365 px) and the home series row wraps
  at 320 px Standard (box 273, row 284). Phones have overlay scrollbars, so those Chromium
  tests launch Chromium with its default hidden scrollbars (`on_a_phone`); the other tests keep
  the classic-scrollbar harness.
- **4660e — The home series row under picture cards** also wraps at 600 px Standard (276 px
  columns) and 1024 px Larger (317 px columns), besides 320 px Larger (4629). Accepted as
  4629's wrap fallback; the test lists the expected wraps.
- **4660f — No script for the bar.** 4625 asked for `scrollIntoView` on the bar's click. The
  bar's href (`#signup`, not `#anmelden`) already scrolls to the form on Enter or a tap (measured
  y 0 → 465 at 390 px), as it did before; the plan keeps signup-bar.js untouched, so it is.
  Chromium moves focus to the body on fragment navigation, so the tab test checks that focus
  does not scroll, Enter brings the form, and Tab goes into it. After the form the bar shows
  again (4606); 4641's «only while the form's top is below the window» is read as 4625's test
  restriction (`form top > 0`).
- **4660g — No page re-pinned.** `before_round_91` (test_card_style) strips the rows.css link;
  on a page with «More sessions» exactly one link with its newline. It runs first in
  test_card_style, test_motion and test_dates_on_one_card (contrary to 4631, no re-pin was
  needed there), and in test_cover_style's band test. Every pinned hash is unchanged.
- **4660h — Tests 4639 missed.** test_session_picture_colours' sheet order gains «rows» after
  «lines»; test_heading_style (4660b); test_waiting_list_says_so's two year tests (4627) become
  «a year or more away» and also check a date 300 days ahead has none;
  test_four_dates_with_a_year_never_wrap_between_the_steps sees its dates from 2026-12-17
  instead of 2027-12-17 so that they still carry a year.
- **4660i — No makemessages.** The plan's step 7 runs it; the builder's brief forbids it. No new
  msgid. The home chip reuses «All %(count)s dates» (context «date chip», plural; German «Alle
  %(count)s Termine», already in the catalogue) with its new Translators comment. Now unused,
  for the main session to drop: «+%(count)s more» (context «date chip») and «In the list on
  phones».

**Tests moved** (4639 and 4660h). test_dates_on_one_card: the year tests become
`test_a_chip_a_year_or_more_away_adds_the_year` and
`test_the_chips_under_a_card_name_the_year_a_year_or_more_away`; the eight-chip tests become
`test_two_chips_then_all_dates`, `test_all_dates_counts_every_further_date` (was
`test_one_more_is_singular`), `test_more_dates_land_on_the_all_chip_with_the_overview` and
`test_the_overview_s_hint_stays_and_all_says_how_many`; `test_the_chips_words`,
`test_every_date_of_a_year_of_weeks_can_be_reached` («All 51 dates») and the sheet cap follow.
test_the_session_page: `test_all_on_the_home_card_asks_for_every_date`,
`test_the_bars_sheet_fixes_the_bar_and_stays_small`, the dates-sheet, one-row, year-sweep, tab
and scrolled tests as 4625/4629/4660f. test_within_reach:
`test_below_48rem_the_bar_is_fixed_at_the_bottom` and its cap. test_german_round63:
`test_all_dates_on_the_card_is_german_too` («Alle 9 Termine») and «Alle 13 Termine».
test_admin_pictures, test_copy_session (two places), test_german_round4: two frames, no «In the
list on phones». The page-hash tests as 4660g.

**Facts rechecked.** dates.css 1918 → 2353 bytes (cap 2000 → 2400); signup-bar.css 858 → 1059
bytes, its SHA pin replaced by its rules and cap 1100 (4626; test_within_reach 900 → 1100; round
90 added no pin of its own); rows.css new, 875 bytes, cap 1000; site.css untouched.

**Measured** (Chromium, the r15 sample club with a 60-character title, a full session, one with
a waiting list and an example; German; home row heights, longest and sum of five, before → after):

| | 320 S | 390 S | 320 L | 390 L |
|---|---|---|---|---|
| Standard headings | 553/2204 → 283/1291 | 462/1892 → 235/1075 | 585/2520 → 372/1586 | 578/2269 → 318/1345 |
| Large | 584/2318 → 310/1338 | 467/1947 → 235/1097 | 591/2584 → 388/1673 | 584/2336 → 318/1422 |
| Capitals | 569/2230 → 284/1292 | 457/1905 → 235/1069 | 579/2508 → 372/1583 | 572/2254 → 318/1375 |

Below 32rem the home page fetches 1 picture (the spotlight's) instead of 3–4; from 600 px all 5
and the rows as before. No sideways scrolling on the home page, the series page and the full
page at 320–1280 px, nor with picture cards. «Weitere Termine»: one row, 73 px (S) / 81 px (L),
1 chip at 320 (and 360–390 L), 2 at 360–430, 3 at 600, 4 at 1280. Home series row: one row
(3 chips) everywhere in the list but 320 L (142 px). The bar: 0 px from the screen's foot, as
wide as the column (288 at 320, 358 at 390), 52 px (59 L); the gap above the form 24 px (S) /
27 px (L) at every phone width; hidden while the form is in view. axe-core: no violations on the
home page (390, 1280; light, dark, always dark, Larger text, picture cards) and the session pages
(series, full with waiting list, 60-character title).

**Full suite** on the round's last code commit, one process: 11082 passed in 1183.20s (0:19:43).

## 5. Code review (Rulings 4661a…)

A read-only review at 358c0e0 found no High, one Medium and three Low findings, and confirmed the
rest (compact rows at true widths 320–430, chips, «Other dates», the fixed bar under focus, zoom,
print, forced colours and reduced motion; axe-core clean). The main session rules:

- **4661a — «All N dates» on the home page counts what the target page counts (M1).** With the
  spotlight on a series' first date, `spotlight.py` takes that date out of the rows before
  `dates.gather` builds `more_dates`, so the home chip read «Alle 10 Termine» and the page it
  links to «Alle 11 Termine». `home_cards` sets `card.all_count` from the rows *before* the
  spotlight is split off: the target is the next date when the series is under way, else the
  card itself, and the count is `len(dates.other_dates(target, rows, now)[1])`. The template
  shows `all_count`. A test puts the spotlight on a series' first date and compares the chip's N
  with the target page's own «All N dates».
- **4661b — Once the form has gone past, the bar stays hidden (L1).** Ruling 4641, binding, says
  the bar shows only while the form's top is below the window; 4660f read 4625's «after passing
  the form the bar shows again» as a test restriction. 4641 wins: below the form the bar is no
  help (the form is one short scroll up) and it covers the «More sessions» rows. The observer
  treats the form as reached when it intersects *or* its top is above the window
  (`e.isIntersecting || e.boundingClientRect.top < 0`). Without JavaScript the bar stays as it
  is (4660f). A Chromium test scrolls past the form and finds the bar hidden; 4625's scrolled
  test changes with it. signup-bar.js's cap moves only if it must, by the bytes added.
- **4661c — signup-bar.css is checked whole (L2).** The SHA pin went in r91 (4626); its
  replacement checked parts. The test compares the whole sheet with comments squeezed out with
  the ruled text, as rows.css already is, so an added rule fails without Chromium.
- **4661d — Every date before today names its year (L3).** 4603's chip without a year now means
  exactly «today or within the coming twelve months». The reviewer's four-week rule would still
  have shown «Mi 2.12.» on 17 December; one rule is simpler. The test that wanted «Fri 1 Jan»
  for yesterday changes to «Fri 1 Jan 2027» (4660a's earlier-year case stays), and a new case
  covers a date earlier in the current year (2 December seen on 17 December).
- **4661e — 4621's 265 px is the fixture's number (note).** A 60-character title with a fee and
  three categories makes a 276 px row at 390 px Standard (336 px Larger). The rows still keep their
  words and do not scroll sideways; the limit stays a regression check on the fixture, and §4's
  table is not reworded.

## 6. What the fixer decided (Rulings 4662a…)

4661a–4661d were built as ruled (4661e needs no change), but for one point of 4661b:

- **4662a — The observer's root reaches far above the window, instead of 4661b's
  `|| e.boundingClientRect.top < 0`.** With its one threshold, 0, an IntersectionObserver
  reports the form only when it starts or stops intersecting, so 4661b's test is read only at
  those moments. A jump over the form that never puts it on screen (the End key, `scrollTo`, a
  link to the page's top) sends no report. Measured in Chromium at 390 px with that expression:
  from the landing straight to the page's end the bar stayed shown; after scrolling through the
  form to the end, a jump back to the top left it hidden there, where it is wanted most (at 320
  px too). signup-bar.js gives the observer `rootMargin: "99999px 0px 16px"` and keeps
  `near = isIntersecting`: a form anywhere above the window intersects, so «in view or gone past»
  is one state and every change between it and «below» is reported, jumps included. Measured: the
  bar hidden after a jump and after a scroll to the end, shown after either jump back to the top,
  hidden with the form in view; the End and Home keys likewise. The rule is 4661b's (4641's «only
  while the form's top is below the window»), and so is the cap's move: 500 → 527 bytes, 4 for the
  margin and 23 for the comment's «or above» and rulings' numbers.

**Tests moved.** test_the_session_page: `test_the_bars_script_stays_small` (was `…_within_500_bytes`),
`test_the_script_hides_the_bar_once_any_part_of_the_form_is_on_screen_or_above_it` (the root
margin) and `test_on_a_phone_the_bar_shows_only_while_the_form_is_below` (was `…_out_of_view`; shown
exactly while the form's top is below the window and its 16 px). test_a_list_that_is_a_list: the
bar's end-of-page check finds it hidden, and back at the top shown;
`test_on_a_phone_the_bar_stays_hidden_once_the_form_has_gone_past` (4661b, jumps and scrolls);
`test_with_the_spotlight_on_the_first_date_all_n_dates_counts_what_its_page_counts` (4661a);
`test_a_date_earlier_this_year_names_its_year` (4661d); the bar sheet compared whole (4661c) there,
in test_the_session_page's `test_the_bars_sheet_fixes_the_bar_and_stays_small` and in
test_within_reach's `test_the_sheet_is_small`. README and the test tour: the bar stays aside below
the form.
