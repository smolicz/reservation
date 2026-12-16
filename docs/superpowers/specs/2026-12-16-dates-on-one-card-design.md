# Round 63: dates on one card

Date: 2026-12-16. Rulings 1901–1914; builder check 1921–1934 (§3); built 1950a… (§4); the
German 1960 (§5); code review 1961–1965 (§6).

## 1. Why

Since round 55, an organiser can make a weekly run of sessions in a minute with **Repeat**,
and clubs will use it. The home page then lists every date as its own card. On a phone, twelve
Thursday forest afternoons make the page 8,400 px long, and the next *different* session is a
long scroll away. A session's page has the same problem: its «More sessions» shows the next
three dates of the same afternoon and nothing else.

Ticketing sites show a recurring event once, with its dates to choose from. Eventbrite lists
"multiple date" events this way, and Humanitix's recurring events work the same. This round
does it for the club:
- On the home page, dates of a kind share one card, with the further dates as small chips.
- On a session's page, «Other dates» offers the same afternoon on another day.

The word «series» stays with round 55's **Repeat**. Here the code says `more_dates`, and the
page says «More dates» / «Other dates».

## 2. Rulings

- **1901 – Dates of a kind.** Upcoming sessions in the home page's list are *of a kind* when
  these are all equal:
  - the title and the place, trimmed and compared without case;
  - the fee text, trimmed;
  - the local start and end time of day, taken from `timezone.localtime`, so a 09:00
    afternoon stays together across the change to summer time;
  - the set of category ids, taken from the prefetch.

  These may differ: the limit, the picture and the description. The card shows its first
  date's.

  It takes **three or more** dates to share a card. Two dates of the same name stay two cards:
  they are often two different evenings, and a chip is easier to miss than a card.

  A date moved to another time is its own card. That keeps a card's time true for every chip
  under it.

  Nothing is stored. Copies made with **Repeat** or **Copy** simply match, and so do sessions
  typed by hand.
- **1902 – The card and its chips.**
  - The kind's first date in the list stays exactly as today: the `<li>` line and the shared
    `_session_row.html` are unchanged.
  - Right after the card, inside the same `<li>`, comes a small row headed «More dates». Its
    chips are the kind's further dates in the list, in order. The whole card is one link, and
    links cannot nest, so the chips sit outside it, just below it. Because they share the
    `<li>`, the entry rises as one with **Rise**.
  - The later dates have no card of their own. Month headings follow the cards that remain:
    `{% regroup %}` drops a month with no card left.
  - The card shows at most **eight** chips. More dates end the row with a chip «+%(count)s
    more», which links to the first date's page at its «Other dates» (`#other-dates`).
- **1903 – A chip.**
  - It is a link to that date's page, at least 44 × 44 px.
  - Its visible text is the short weekday and date, then a short state on a second line:
    - «%(count)s left» (plural; German «%(count)s frei») while places are left;
    - «Waiting list» («Warteliste») when full, since the waiting list is always open;
    - nothing when there is no limit or the date is under way.
  - The state takes the existing chip colours: `chip-wait` for three or fewer left and for
    full, otherwise none.
  - The date's format is translatable (`pgettext("date chip", "D j M")`, German «D j.n.»),
    so it reads «Do 24.12.» and "Thu 24 Dec".
  - The link's accessible name begins with the visible text and adds, in a visually hidden
    span (`.vh`), the full date as the date tile writes it («Donnerstag, 24. Dezember 2026»)
    and the full state («Noch 15 Plätze frei» or «Ausgebucht, Warteliste offen»). These reuse
    existing strings. A name that begins with the visible words keeps speech control working.
  - When the month overview is on, the chip carries `id="s-<public_id>"`, as the `<li>` it
    replaces would have, so the overview's day links land on it (Ruling 912). `:target`
    outlines it, and `scroll-margin-top: 2.25rem` keeps it clear of the top.
- **1904 – The spotlight and the filter.**
  - A chosen category filters first, so a kind within that category stays together.
  - `pick_spotlight` runs unchanged (Ruling 469). The kinds are formed after it, from what
    remains in the list.
  - The spotlight leaves the list only when it is the first row (Ruling 457). Otherwise its
    date is in the list too and can be a card or a chip, as it is a row today. The threshold
    of three counts what remains.
- **1905 – The session's page.**
  - **«Other dates».** When the page's session is upcoming, not started, and of a kind with
    two or more other upcoming dates not yet started, the page shows «Other dates». This
    holds wherever in the run the page's date is. It sits right after the «Add to calendar»
    and «Tell others» lines, before the places, with `id="other-dates"`. It holds up to
    twelve chips, like those of 1903; with more, a link «All dates on the home page» follows.
  - **The sticky sign-up bar.** The bar must not cover a chip that has focus:
    `scroll-margin-bottom` on the chips.
  - **«More sessions» (amends Rulings 495 and 496).** It leaves out every date of the page's
    own kind and shows at most one date (the first) of any other kind. Three dates of one
    other afternoon then no longer fill all three places.
  - **Started or cancelled sessions.** A session that has started, or is cancelled, shows no
    «Other dates».
  - **One fetch.** The page fetches the list once for both «Other dates» and «More
    sessions». It asks the database no more often than today (the test of at most eight
    queries).
  - **`more_sessions`.** It keeps its signature and gains an optional argument for what to
    leave out.
- **1906 – Elsewhere unchanged.** These keep one entry per date:
  - the printed programme;
  - the calendar feeds;
  - the emails;
  - the organiser's lists;
  - the share texts;
  - the month overview.
- **1907 – The look.**
  - The row sits just below its card, with a small «More dates» label in the muted colour.
    The chips are small rounded boxes in the card colour with the border colour, wrapping as
    needed. With picture cards, the row is the `<li>`'s second grid row, under the card.
  - The rules live in a new `signups/static/signups/dates.css`, linked from home.html's and
    session_detail.html's scripts blocks only when the page shows chips. site.css is pinned
    byte for byte, and month.css is full.
  - dates.css is at most **1,800 bytes** and holds the `:target` and scroll margins, the
    focus outline, a forced-colours border, and `@media print { … display: none }`. Print
    shows no chips, since the programme lists every date.
  - The chip list's class is `dates`, not `session-list`: motion.css and month.css match
    `.session-list > li`.
- **1908 – A page without dates of a kind.** Every page is byte for byte as before. The demo's
  five sessions all differ, so the demo home page is unchanged.
- **1909 – Queries.** No new query. The kinds are formed in Python from the list the page
  already loads (one dict keyed by the tuple, first-seen order), and are attached as
  `session.more_dates = [(session, places_left), …]` on each card's session, like
  `session.month`. The rows stay `(session, places_left)` pairs everywhere.
- **1910 – The editor's previews.** The home preview shows three sessions and takes no part,
  so it is unchanged.
- **1911 – Words.** The main session writes the German after the code lands. New:
  - «More dates» («Weitere Daten»);
  - «Other dates» («Andere Daten»);
  - «All dates on the home page» («Alle Daten auf der Startseite»);
  - «%(count)s left» (plural, «%(count)s frei»);
  - «+%(count)s more» (plural, «+%(count)s weitere»);
  - the date chip format («D j.n.»).

  Reused: «Waiting list», «Full, waiting list open», «%(n)s place(s) left» and the date
  tile's full date.
- **1912 – Accessibility.**
  - Each chip row is a `<ul role="list">` with `aria-labelledby` pointing at its label,
    `id="dates-<public_id>"`, unique per card.
  - Chips are in reading order after their card. Focus outlines are not clipped.
  - In forced colours the chips keep a visible border.
- **1913 – Tests that make three default sessions.** The test factory's default title and
  place are «Play afternoon» and «Community hall». A test that makes three or more default
  sessions at the same time now groups them.
  - If the test is about something else, give its sessions distinct titles and note it in a
    ruling.
  - If the test checks the home page's list itself, assert the new behaviour.
- **1914 – Out of scope.** These stay out:
  - kinds stored in the database;
  - signing up for several dates at once;
  - a page for a kind;
  - grouping in the organiser area;
  - grouping two dates.

## 3. Builder check (folded in)

- **1921 – The card is one link.** Chips sit after the card, in its `<li>`, and the `<li>`
  line and the partial stay unchanged. test_more_sessions compares them byte for byte.
  → 1902, 1907.
- **1922 – The spotlight.** It leaves the list only when it is first, and the kinds form after
  `pick_spotlight`. → 1904.
- **1923 – Overview links.** They resolve through chip ids when the overview is on. month.css
  has 22 bytes left, so dates.css carries `:target` and is 1,800 bytes. → 1903, 1907.
- **1924 – Full states.** There is no state of «full without a waiting list». The words and
  colours that already exist are used, and «%(count)s left» is plural. → 1903, 1911.
- **1925 – The key.** Free-text title, place and fee, trimmed and compared without case
  (title and place). Local times. Category ids from the prefetch. The limit and the picture
  stay out of the key. → 1901.
- **1926 – The new sheet.** site.css is pinned, so optional sheets go in the scripts blocks.
  → 1907.
- **1927 – Motion.** It animates `.session-list > li`, so the chips rise with their card and
  are not called `session-list`. → 1907.
- **1928 – Plumbing.** `session.more_dates` keeps the rows as pairs. The chips go in
  home.html, not in the shared partial. The card's chips are capped. → 1902, 1909.
- **1929 – The date format.** A translatable format, with the full date for screen readers.
  → 1903.
- **1930 – The session page.** One fetch, the signature of `more_sessions` kept, the placement
  chosen, and the section-order test updated. Rulings 495 and 496 are amended. → 1905.
- **1931 – Tests.** Defaults that group. → 1913. The demo is unchanged. → 1908.
- **1932 – Naming.** «Dates on one card», `more_dates`; the range of rulings fixed.
- **1933 – Performance.** O(n), no queries. → 1909.
- **1934 – Accessibility details.** The size of a chip, a unique label id, the forced-colours
  and print rules. → 1903, 1907, 1912.

## 4. What was built (Rulings 1950a–1950p)

**Files.** `signups/dates.py` (new: `kind_key`, `gather`, `firsts`, `other_dates`);
`signups/views.py` (`home`, `more_sessions`, `session_detail`);
`signups/templatetags/daywords.py` (the `chip_date` filter);
`signups/templates/signups/_more_dates.html` (new); `home.html` and `session_detail.html`
(one include and one stylesheet link each); `signups/static/signups/dates.css` (new, 1,594
of its 1,800 bytes); `tests/test_dates_on_one_card.py` (new); `tests/test_more_sessions.py`,
`tests/test_month_overview.py`, `tests/test_german_round53.py` (Ruling 1950m); `README.md`
(a paragraph after the month headings); `docs/test-tour.md` (step 6 of Sessions, after
**Repeat**). `_session_row.html`, the `<li>` line, site.css, month.css, motion.css,
cards.css, the models and `locale/` are unchanged; no migration.

**Tests** (`tests/test_dates_on_one_card.py`). The key: case and trimming of the title and
the place, the fee trimmed, local times across the change to summer time, start and end,
the set of categories, what may differ, no query. `gather`: three share a card, two stay
two, the order of cards and of dates, places stay with their date, no query. The home
page: one card, the flag, the spotlight first (the rest counts) and not first (a date in
the list), a category filter, the overview still counts every date, the same number of
queries with and without kinds. «Other dates»: the kind's others, two needed, none under
way, none for a page under way, cancelled or over, twelve with the following ones first,
twelve not cut. «More sessions»: the signature, `leave_out`, one date of another kind, two
of another afternoon both stay, the page's own kind left out, a kind of two kept, a
cancelled page shows its kind's next date, one fetch with at most eight queries. The
markup: the chips in the card's `<li>` after the card, unique label ids, the words and the
accessible names, the colours, no state under way, ids only with the overview, the
spotlight's id, eight then «+3 more» and «+1 more», the dates past the eighth with the
overview, «+N more» when the first is under way, month headings, picture cards, the
sheet's link and its rules, no `session-list`. Pages without kinds byte for byte as
before (home in both layouts with the overview on and off, with a kind of two and the
spotlight; a session page), compared with the templates' old lines. The session page's
placement, its headings, twelve and «All dates on the home page», no «Other dates»
without sign-up, none in the editor's preview, the chip date's format.

**English msgids.**
- "More dates" and "Other dates" (no context);
- "All dates on the home page" (no context);
- msgctxt "date chip": "%(count)s left", plural "%(count)s left";
- msgctxt "date chip": "+%(count)s more", plural "+%(count)s more";
- msgctxt "date chip": "D j M" (the date format; German «D j.n.»).

Reused: "Waiting list", "Full, waiting list open", "%(n)s place left" / "%(n)s places
left", and the date tile's `l` and `DATE_FORMAT`. Each new string has a translator
comment. The German is the main session's (Ruling 1911): «Weitere Daten», «Andere Daten»,
«Alle Daten auf der Startseite», «%(count)s frei», «+%(count)s weitere», «D j.n.».

- **1950a – The module.** `signups/dates.py`: `kind_key(session)`; `gather(rows,
  least=3)` sets `more_dates` and returns the rows that keep a card; `firsts(rows,
  least=3)` does the same without setting anything, for «More sessions»;
  `other_dates(session, rows, now)` returns `(rows, cut)`. `LEAST = 3`, `PAGE_DATES = 12`.
  The home card's eight is in `_more_dates.html`, the one place that shows it.
- **1950b – The key.** `(title.strip().casefold(), place.strip().casefold(),
  fee_text.strip(), local start time, local end time, frozenset of category ids)`.
  `casefold`, so «Strasse» and «STRASSE» match and so do «ß» and «ss»; the fee keeps its
  case, as Ruling 1901 trims it only. The times are `timezone.localtime(…).time()` in the
  current time zone. On the session page the key is taken from the list's own copy of the
  page's session, whose categories are prefetched, so it asks nothing.
- **1950c – The spotlight's id.** When the spotlight's date is a chip, the chip has no id
  and the spotlight card keeps `id="s-<public_id>"`, as `_spotlight.html` gives it when its
  row is not a card in the list. Ids stay unique, and the overview's day leads to the
  spotlight, which shows that date large. `_spotlight.html` is unchanged.
- **1950d – Dates past the eighth chip.** With the overview on, the dates that have no
  chip of their own have an empty `<span id="s-<public_id>">` each, inside the «+N more»
  `<li>` before its link: the overview's day lands there, and `.dates :target ~ a`
  outlines «+N more». The spotlight's date is left out there too (1950c).
- **1950e – Where «+N more» leads.** To the first date's page at `#other-dates`; when the
  first date is under way its page has no «Other dates», so then to the first chip's
  page.
- **1950f – Which twelve.** «Other dates» takes the dates that follow the page's date
  first, then the nearest before it, up to twelve, and shows them in date order. So the
  first date's page (where «+N more» leads) adds the dates the card leaves out, and
  stepping from date to date reaches every date of a long run. With more than twelve
  others, «All dates on the home page» links to `/`.
- **1950g – «Other dates» on the page.** A `<div class="more-dates" id="other-dates">`
  right after the «Add to calendar» paragraph, so before the description, the places and
  the sign-up bar, inside `.before-signup`. Its label is an `<h2 class="dates-label">`,
  drawn as the home page's small label: the page's headings become «Other dates», «Sign
  up», «More sessions» after the title, and `test_the_headings_stay_in_order` checks both.
  It is not a labelled `<section>`: the list is labelled by the heading already, and a
  region would say the words a third time.
- **1950h – «More sessions».** The page's own kind is left out only when «Other dates»
  shows it. A kind of two keeps its other date there, and a page that is cancelled, over
  or under way shows its kind's first coming date like any other kind's. Another kind
  shows only its first date from three dates on, as the home page groups; two dates of
  another afternoon both stay. `more_sessions(session, now, limit=3, categories=None,
  rows=None, leave_out=())`: the old calls work unchanged.
- **1950i – The context.** Home: `any_more_dates`. Session page: `other_dates` (rows) and
  `other_dates_cut`, with `upcoming_sessions` fetched once for both sections. The
  partial takes `rows`, `page` and `cut`. On the session page the section and the
  stylesheet link are held off with `not preview_mode`, as «More sessions» is, though the
  editor's context has no `other_dates`.
- **1950j – A chip.** `<a class="date-chip">` with `<span>Do 24.12.</span>`, then the
  state `<span class="date-state">` (`chip-wait` added for three or fewer and for full),
  then `<span class="vh">, Donnerstag, 24. Dezember 2026, Noch 3 Plätze frei</span>`.
  The name begins with the visible words: "Thu 14 Mar 3 left, Thursday, March 14, 2030,
  3 places left"; without a state, "Thu 28 Mar, Thursday, March 28, 2030". A state without
  a colour is in the chip's text colour. «+N more» is `date-chip date-more`.
- **1950k – The look.** The label in `--muted`, .875rem, weight 600, the body font. Chips
  wrap with a .5rem gap; each is at least 44 × 44 px, `--card` with a 1px `--border`,
  corners `min(var(--radius), .75rem)`, the date at .9375rem and the state at .8125rem,
  never wrapping inside. Hover and focus give the border `--link`, as the cards. The row
  starts .5rem under its card; on the session page the block keeps 1.25rem below it.
  Forced colours: a `LinkText` border. Print: `.more-dates { display: none; }`.
- **1950l – Picture cards.** `.session-cards > li { grid-template-rows: 1fr auto; }`: the
  card and then its chips. Cards beside it in the same grid row stretch to the card and
  its chips together, as a taller card makes them do today. Lining up only the cards
  with `subgrid` was left out: it changes the gaps between rows on every card and the
  printed list, and does not fit the size cap.
- **1950m – Tests that group (Ruling 1913).** The full suite, run with a watch on the
  kinds, found two tests outside this round that now group default sessions, both about
  something else and both still passing: `test_month_overview.py::
  test_the_query_count_is_the_same_on_and_off` (six «Play afternoon» in two categories)
  and `test_german_round53.py::test_the_box_is_german` (four «Kinderturnen»). Their
  sessions got distinct titles, with a note. `test_more_sessions.py::
  test_the_headings_stay_in_order` gained «Other dates». No other test changed. After the
  rebase onto rounds 59 and 60, the full suite passes: 7,675 tests.
- **1950n – Scroll margins.** Chips and the anchors of 1950d have `scroll-margin-top:
  2.25rem`, as month.css's rows (1rem below the top, also after Rise's 1.25rem). The
  chips have `scroll-margin-bottom: 5.5rem`, which by itself clears the bar (3.25rem and
  an iPhone's 34px home-indicator area); `signup-bar.css`'s `scroll-padding-bottom: 5rem`
  adds to it below 48rem. Measured at 390 × 844 and 390 × 600: a chip reached with Tab is
  at least 116 px above the bar. Without either rule (at 390 × 700) the first chips were
  52 px under it.
- **1950o – In the browser** (port 8616, the demo plus a weekly run of twelve «Waldnachmittag
  mit Feuerstelle», made from the demo's by the shell as Repeat makes them). The demo
  alone: the home page, a category's page and two session pages, German and English,
  byte for byte as before (Ruling 1908). With the run: the home page at 390 from 7,260 to
  3,093 px in the list and from 8,161 to 3,195 px with picture cards; at 1280 from 5,264
  to 2,634 px and from 4,515 to 2,603 px; 14 cards became 3 with 9 chips (eight and «+3
  more»). No sideways scroll at 390 or 1280, light or dark, either layout, or on a
  session page. Chips are at least 81 px wide and 44 px tall («+3 more»; a date chip
  with its state is 46.4 px), on the session page at least 82.9 × 46.4 px. axe: nothing, light and dark, 390
  and 1280, both layouts and a session page with «Other dates». With Rise and motion
  allowed, axe reports colour contrast only on rows still fading in (51 nodes, 128 on the
  same data before this round); with reduced motion, nothing before or after. Rise moves
  the `<li>` with its chips as one. With the overview, a tap on 16 Jan lands on its chip,
  outlined in `--accent-edge`, 36 px from the top (16 px with Rise, as month.css's rows),
  and a tap on 27 Feb lands on «+3 more», outlined, 36 px from the top. A chip's focus
  ring shows whole in both layouts; in forced colours the chips keep a 1px `LinkText`
  border. Printed, no chip shows on the home page or a session page.
- **1950p – Words.** «More dates», «Other dates», «All dates on the home page», «%(count)s
  left» and «+%(count)s more» as listed above; the two chip words and the date format
  have the context «date chip», since «left» and «more» are short and stand alone.

## 5. The German (Ruling 1960)

- **Ruling 1960 — the words in German, as 1911 planned.** The card's label reads «Weitere
  Daten», the session page's heading «Andere Daten», and its link «Alle Daten auf der
  Startseite». A chip's places read «1 frei» and «20 frei» (one form for both numbers, as a
  chip has no room for «Plätze»; the hidden part still says «Noch 1 Platz frei»). The last chip
  reads «+5 weitere», and «+1 weitere» too: «weitere» stands for «weitere Daten», so the
  plural is right after one. The chip's date is `D j.n.`, «Do 14.3.», as Swiss calendars
  write it. `tests/test_german_round63.py` pins all six, and was red before the catalogue
  had them.

## 6. Code review (Rulings 1961–1965)

The review found three faults and one blind test. Its probes and its fuzz are now in
`tests/test_dates_on_one_card.py`. The owner was away, so the builder decided the details below
(1965a…).

- **Ruling 1961 — «More sessions» leaves out the page's whole kind.** *Found:* `leave_out`
  held only the twelve dates that «Other dates» shows. With a run of more than thirteen, the
  rest of the page's own kind was still offered, and `dates.firsts()` kept one of them, often
  in the first place. *Done:* when «Other dates» shows, «More sessions» leaves out every
  upcoming date of the page's kind. Tested with runs of 14, 16 and 30, from the first date and
  from the middle of the run, with and without a category shared with another session. Ruling
  1905's "at most one date of any other kind" stays as Ruling 1950h amended it, and that is
  confirmed: a kind of two keeps both its dates, and a kind of three or more keeps only its
  first. A test shows both beside a run of twenty.
- **Ruling 1962 — examples never group with real sessions.** *Found:* `kind_key` left out
  `is_example`, and neither **Copy** (`_copied_values`) nor **Repeat** (`COPIED_FIELDS` in
  `_make`) copies the flag. So copies of a demo example matched it. The example's card carried
  the real dates, a real date's page showed the example as an unmarked chip, and «More
  sessions» elsewhere kept only the example. *Done:* the key's last member is
  `session.is_example`. The tests make three copies of the demo's forest afternoon with the
  **Repeat** page itself. Then the example's card has no chips, and the copies share a card of
  their own. A copy's «Other dates» are the other two copies, and the example's page has none.
  The gym's «More sessions» shows the example, the first copy and the lantern crafting.
- **Ruling 1963 — every date can be reached.** *Found:* the home card shows eight chips, and
  its «+N more» leads to the first date's page. That page showed twelve, and its «All dates on
  the home page» led back to the eight. So with fourteen dates or more, the later dates were on
  no page, and a weekly run all year has 52. *Done:*
  - «Other dates» keeps its twelve as they were (Ruling 1950f).
  - When the kind has more other upcoming dates than twelve, a disclosure takes the link's
    place, under the twelve: `<details class="all-dates">`, its summary «All 51 dates».
  - Inside it are the same chips for every other upcoming date of the kind, in date order, in
    their own `<ul class="dates" role="list">` labelled by the summary.
  - Open, it hides the twelve: `.more-dates:has(.all-dates[open]) > .dates`. Where `:has()`
    is not supported, both lists show.
  - The home card's «+N more» still leads to the first date's page at `#other-dates`. From
    there, a test reaches all 52 dates of a weekly run.
  - The words «All dates on the home page» are gone.
- **Ruling 1963b — the month overview's hint stays.** «More months are in the list below»
  (Ruling 922) still shows when the overview's three months cannot hold every date. A kind's
  later dates are one step away, behind «+N more», which says how many. Accepted, and a test
  pins both.
- **Ruling 1964 — a test that sees the view.** *Found:*
  `test_a_home_page_without_kinds_is_as_before` renders the template's old lines with this
  round's view, so a change in the view's context passes unseen. *Done:* a fixed programme at a
  fixed clock is served whole: the home page in the list with the overview, the home page with
  picture cards, and one session page. The sha256 of each must equal the hash pinned from a
  checkout of 7e793c6, the commit before round 63 (1965j).
- **Ruling 1965 — the builder's details.**
  - **1965a – One list for both.** `dates.other_dates(session, rows, now)` now returns
    `(shown, every)`:
    - `shown` is the twelve, chosen as 1950f says.
    - `every` is every other date of the kind not yet started, in date order. «More
      sessions» leaves all of these out.
    - When `every` holds more than `shown`, the view also passes it as `all_other_dates`.
      The partial takes it as `every`.

    This amends 1950a and 1950i: `cut` and `other_dates_cut` are gone, and the view still
    fetches the list once.
  - **1965b – The key.** It has seven members now: 1950b's six, then `is_example`. Examples
    can still share a card with examples, but the demo's five all differ (Ruling 1908).
    **Copy** and **Repeat** are unchanged: a copy is never an example (Ruling 173).
  - **1965c – One chip, three lists.** The chip's markup moved, unchanged, to
    `signups/templates/signups/_date_chip.html`. The home page's chips, «Other dates» and
    «All N dates» all include it. On the session page there is no `overview`, so its chips
    have no id. Sixteen pages with chips were saved before the move and compared after it
    (both layouts, overview on and off, three session pages each). Only the `?v=` stamps and
    the share card's version differed, as they do on every run.
  - **1965d – The summary.** It is `<summary class="date-chip" id="all-dates-<public_id>">`.
    - The class brings the chip's look and the `--link` border on hover and focus. It also
      brings the scroll margins, which keep the sign-up bar off it, and the forced-colours
      `LinkText` border.
    - `display: list-item` brings back the browser's own marker, ▸ closed and ▾ open, over
      the chip's flex. The marker is text, so forced colours draw it. It has no transition,
      so reduced motion needs no rule of its own. Nothing in dates.css moves.
    - The focus ring is site.css's own 3px `--link` outline.
    - `line-height: 2.3` centres the words in 44.5 px, and `width: fit-content` keeps the
      summary as wide as its words.
    - `margin: .5rem 0` keeps it .5rem from the twelve, and the open list .5rem from it.
      Closed, the bottom margin falls into the block's own 1.25rem.
    - `cursor: pointer`, as on the chips, which are links.
  - **1965e – The count and the words.** The count is the number of other dates of the kind
    not yet started, as «Other dates» counts them. The page's own date is not one of them, so
    a run of 52 reads «All 51 dates». The string is `blocktranslate` with `count`, so the
    catalogue gets a plural entry. In English, both forms read "All %(count)s dates". Its
    context is «date chip», like the chips' own words (Ruling 1950p), and it has a translator
    comment. The German is the main session's (Ruling 1911). Until the catalogue has it, a
    German page shows the English words. `tests/test_german_round63.py` no longer looks for
    «Alle Daten auf der Startseite». Nothing else in that file changed.
  - **1965f – Ids.** The full list is labelled by the summary's `all-dates-<public_id>`, next
    to the heading's `dates-<public_id>`. A test finds no id twice on a session page with
    the disclosure, even with the overview on, and no `s-` id at all.
  - **1965g – The sheet's size.** dates.css is 1,791 of its 1,800 bytes, and the cap stays.
    Two changes made the room: one margin on the summary instead of two rules, and the
    picture cards' comment lost ", under the card".
  - **1965h – A link chip under an open list.** When the summary opens, it moves up to where
    the twelve were. The chip that comes to lie under the pointer then shows site.css's
    hover fade (0.12s, only without reduced motion). That is the chips' own, not the
    disclosure's.
  - **1965i – Weeks on the wall clock in tests.** Five tests of this round built their dates
    by adding weeks to `timezone.now()` in UTC:
    - `test_other_dates_leave_out_dates_under_way`;
    - `test_no_other_dates_for_a_page_under_way_cancelled_or_over`;
    - `test_a_date_under_way_has_no_state`;
    - `test_with_the_first_under_way_more_leads_to_the_next_date`;
    - `test_no_other_dates_without_sign_up`.

    Across a change of the clocks, their later dates fell an hour off and so were another
    kind. Pinned to 10 March 2027, two of them failed. They now add the weeks to
    `timezone.localtime(…)`, and all pass on 10 March and 15 October 2027. The new tests and
    the fuzz do the same.
  - **1965j – Where the pinned hashes come from.**
    - *Source:* `git archive 7e793c6` was unpacked in a scratch folder. There the test's
      programme, clock and masks, copied word for word, printed a sha256 per page; two runs
      printed the same three hashes. This round's code serves the same bytes.
    - *Clock:* Monday 4 March 2030, 09:30.
    - *Programme:* fixed public ids. It holds a session under way, a full one later that day,
      two dates of one afternoon (the first in the spotlight, which is not the list's first
      row), one session with no limit, one in April with two categories, and one cancelled.
    - *Settings:* English, the dots pattern, a club name and a welcome text.
    - *Masks:* the CSRF token, the `?v=` stamps and the share card's version.
    - *Proof:* a view that dropped the second date of a kind of two from the home list failed
      both home pages, and a «More sessions» one card short failed the session page. The
      old tests passed both changes.
  - **1965k – The review's probes.**
    - The one that asked for every date *on the home page* is answered by 1963 on the first
      date's page instead. Its test follows «+N more».
    - The overview's hint probe became 1963b's test.
    - The spotlight-with-overview probe is a test as it was.
    - The fuzz runs 24 seeded programmes of up to four kinds, with runs of up to thirty dates
      and a date under way. It checks three things: no id twice, every in-page anchor found,
      and every date of each card's kind reached, either on the home page or on the page its
      «+N more» leads to. With the disclosure taken out, 12 of the 24 fail.
  - **1965l – In the browser.**
    - *Setup:* port 8640, the demo plus 52 weekly copies of its forest afternoon, made as
      **Repeat** makes them.
    - *Cards:* the home card is the first copy, not the example, with eight chips and «+43
      more». The example's page has no «Other dates».
    - *Sizes:* on the first date's and the 26th date's pages, closed and open, at 390 and
      1280, light and dark, the summary is 121.2 × 44.5 px. Chips are at least 83 × 46.4 px.
      The marker is `disclosure-closed`, then `disclosure-open`. Open, the twelve are hidden
      and 51 chips show.
    - *axe and scrolling:* axe found nothing in 20 runs: the two pages, closed and open, and
      the home page, in each of the four views. There is no sideways scroll anywhere.
    - *Keyboard:* 17 Tabs from the top reach the summary, right after the twelfth chip, with
      the 3px ring. Enter opens it. The next Tab lands on the full list's first chip, and 51
      Tabs visit all 51 chips. Shift+Tab leads back, and Enter closes it.
    - *The sign-up bar:* at 390 × 844 and 390 × 600 the bar sticks. A focused summary is 116
      px above it, and every focused chip at least 116 px. At 1280 the bar is in the flow.
    - *Forced colours:* at 390 and 1280, light and dark, the summary keeps a 1px border in
      the system's link colour, its marker turns, and the focus ring shows.
    - *Motion:* nothing animates on opening or closing with reduced motion. Without it,
      only 1965h's hover fade runs.
    - *Print:* not checked again in the browser. The print rule is unchanged and hides
      `.more-dates`, the disclosure with it.
  - **1965m – Words.**
    - *New:* msgctxt "date chip": "All %(count)s dates", plural "All %(count)s dates".
    - *Removed:* "All dates on the home page".
    - `locale/` is untouched: the main session writes the German. The README's paragraph
      on dates of a kind now names «All 20 dates», and says an example never shares a card
      with real sessions.

- **1966 — German for the review's words.** «All %(count)s dates» (context «date chip») is
  «Alle %(count)s Daten» in both forms: it only ever shows with thirteen dates or more. The
  removed «All dates on the home page» leaves the catalogue. Proven first by
  `test_all_dates_is_german`, red with the English summary.
