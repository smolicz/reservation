# Round 63: dates on one card

Date: 2026-12-16. Rulings 1901–1914; builder check 1921–1934 (§3); built 1950a… (§4).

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
