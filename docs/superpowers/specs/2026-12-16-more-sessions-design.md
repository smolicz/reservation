# Round 39: more sessions on the session page

Status: spec. Rulings 495–505. No questions were asked; every open point is decided
below as a ruling.

## 1. Why

Most families reach a session page from a shared link: a WhatsApp message (round 14),
the poster's QR code, the link card (round 20). The page is about that one session. To
see what else the club offers they must guess that the club name in the header leads
to the programme. Event platforms end an event page with more events from the same
organiser for this reason, and a page that ends without a next step is a dead end,
especially on the cancelled and «has taken place» pages, which today offer only a
plain link.

## 2. What changes

At the end of the session page, a section **More sessions** with up to three other
upcoming sessions of the club, as rows that look like the home page's list, and a link
**All sessions** to the home page.

## 3. Rulings

- **Ruling 495 — which sessions.** Upcoming (not ended), not cancelled, not yet started,
  not the page's own session. Those sharing at least one category with the page's
  session come first, then the rest; within each group by start time. At most three.
  None found: no section.
- **Ruling 496 — the query.** Reuse `upcoming_sessions(now)` (one query plus one for
  the categories) and choose in Python; a club has tens of upcoming sessions, not
  thousands. The page's own session's categories are already loaded for its facts.
- **Ruling 497 — the rows.** The same markup and classes as the home page's list layout
  (`session-list`, `session-card`, the date tile, the title, the time and place lines,
  the category labels with their colour dots), always in the list layout whatever the
  home page's layout (picture cards would make three big cards under the form), and
  with the list layout's small picture on the right where there is one, loaded lazily.
  No chips (day word, places left): the row leads to the page that has them. So the
  rows need no new CSS; `cards.css` is never loaded on the session page.
- **Ruling 498 — the heading and the link.** `<section class="more-sessions"
  aria-labelledby="more-heading">` with `<h2 id="more-heading">More sessions</h2>`, the
  list, then `<p class="way-on"><a href="/">All sessions</a></p>`.
- **Ruling 499 — on every state.** The section is the last thing in `content` on every
  state (open, full, closed, cancelled, over), after the contact line. On the cancelled
  and «has taken place» pages it replaces the existing «See upcoming sessions» paragraph
  when it shows (its own **All sessions** link does that job); without other sessions
  that paragraph stays as today.
- **Ruling 500 — view transitions.** Each row's date tile carries `date-<its public
  id>` and its picture `pic-<its public id>` as on the home page, so a click flies them
  into that session's page. These names are unique on the page: the page's own session
  is never among the rows.
- **Ruling 501 — the order on the page.** After the sign-up form and the rule line, so
  it never pushes the form down; on a phone it is below the fold, where a family looks
  after reading.
- **Ruling 502 — not in the preview, emails or print.** The editor's previews show the
  session page without it (the preview's context does not ask for it). Hidden in print
  (a printed session page is about that session).
- **Ruling 503 — the sent and confirm pages.** Unchanged: there the next step is the
  email.
- **Ruling 504 — headings.** The session page's headings stay in order: h1 the title,
  h2 the sign-up card, h2 More sessions. The rows' titles are `<strong>` as on the home
  page, not headings.
- **Ruling 505 — examples.** Example sessions appear like any other (marked by the
  session page itself once opened).

## 4. Words

| English | German |
| --- | --- |
| More sessions | Weitere Anlässe |
| All sessions | Alle Anlässe |

## 5. Tests (minimum)

- Three at most; own session never; cancelled, started and ended never; same-category
  first, then by date; none → no section.
- On cancelled and over pages the section replaces «See upcoming sessions»; without
  others the old paragraph stays.
- The markup reuses the list classes; no `cards.css` link; unique `view-transition-name`s.
- Heading order; the link to the home page.
- Query count of the session page rises by at most two.
- Browser check at 320/390/1280: the rows look like the home page's list; no sideways
  scroll; axe 0 violations.

## 6. Builder check

A read-only builder check compared the spec with the code (main and round 37's
worktree). Its findings are decided here; where a ruling below differs from §3, this
section wins. (Rulings 506–515 went to round 38's builder check, so this continues at
516.)

- **Ruling 516 — one shared row.** The contents of the home list's `<li>` move into
  `signups/_session_row.html` with explicit variables: `cards` (picture-card branch,
  passed by the home page as `theme.layout == "cards"`, never read inside the partial
  from `theme`), `chips` (`"all"` on the home page, `"example"` on the session page),
  `picture` (show the thumbnail; off on the session page) and `eager` (the home page's
  rule for its first three pictures, computed in `home.html`, since the partial must not
  use `forloop.parentloop`). The home page's HTML stays byte-identical (its tests pass
  unchanged). Built on top of round 37, which moves the chips into
  `_session_chips.html`; the row includes that.
- **Ruling 517 — no pictures in the rows.** The rows on the session page show no
  thumbnail: under 32rem the list layout puts a picture full width above the text, so
  three rows would be three tall pictures under the form. The date tile carries the
  row's colour. So Ruling 500's picture name does not apply; the date tile keeps
  `date-<its public id>`.
- **Ruling 518 — the Example chip stays.** Rows of example sessions show the «Example»
  chip (as Ruling 472 decided for the spotlight: an example stays marked wherever it
  shows); no day word, no places left.
- **Ruling 519 — the function.** `more_sessions(session, now, limit=3)` in
  `signups/views.py`: `upcoming_sessions(now)`, without the page's own session and those
  already started, then a stable sort by (shares no category with the page's session,
  start); the first three. A page whose session has no categories orders the rest by
  date only. «Upcoming» is relative to the view's `now`, the same `now` the view
  already has. It runs after the POST handling, so a redirect never pays for it.
- **Ruling 520 — the page's own categories once.** `session_detail` loads
  `list(session.categories.all())` once and gives it to the facts partial and to
  `more_sessions`, so the section costs two queries and the page at most eight. A test
  pins the ceiling.
- **Ruling 521 — not in the preview.** `{% if more_sessions and not preview_mode %}`;
  the editor's `preview_context` never passes `more_sessions`.
- **Ruling 522 — print.** `.more-sessions` joins the `display: none` list in
  `site.css`'s print block (a few bytes; the cap is handled with round 38's raise).
- **Ruling 523 — tests that change.** `test_reach_the_club.py`'s «the contact line
  ends main» becomes «the contact line comes before the section»;
  `test_design.py`'s «one view-transition name on the session page» counts the own
  date tile plus one `date-<id>` per row, each unique; `test_session_over.py`'s
  `WAY_ON` checks stay valid (one session only) and new tests cover the replacement.
- **Ruling 523a — more tests change (found while building).** Ruling 523's list is not
  complete: any test whose session page has other upcoming sessions now sees the section.
  `test_reach_the_club.py`'s per-state «last content» for the over and cancelled pages is
  their notice (the old paragraph gives way to the section's link);
  `test_categories_home.py`'s «labels cost one query» counts the page's own labels apart
  from the list's, and its plain page looks for labels above the section only;
  `test_category_colours.py` counts the facts' dots above the section;
  `test_member_pictures.py` expects a second picture query (the facts the list joins in,
  never the bytes) and the other session's date tile among the transition names;
  `test_spotlight.py`'s exact `site.css` size (19396, round 37 left it untouched) becomes
  the shared cap of 19800, which Ruling 522's 16 bytes need.

## §7 On landing (Ruling 551)

**Ruling 551.** Round 38 (the notice) had already raised the site.css cap to 19800 for its own
band. With both rounds in, site.css is 19810 bytes: the more-sessions print rule crosses the cap by
ten bytes. Shaving ten bytes elsewhere would mean rewriting rules that other tests pin by their
text, so the cap rises once more, by 400 to 20200, in all eight tests that share it and in the
notice's own test. Round 40 (always dark) adds no page CSS and keeps this cap.

## §8 Review of rounds 38 and 39 (Rulings 577–579)

- **Ruling 577 — the rows' date tiles carry no transition name.**
  - **The problem.** A row's tile was named `date-<public_id>`, the same name the session
    has on the home list and on its own page. A view transition matches names across the
    two pages, so every session shown on both flew between them, not only the one
    clicked:
    - home to a session page: four tiles flew;
    - a session page to home: four tiles flew;
    - session A to session B through a row: A's big tile slid down into B's rows.

    Ruling 500 had only checked that names are unique within one page.
  - **The fix.** The shared row takes `still=True` on the session page, and its tile then
    has no name. The home list's rows keep theirs, and the home page renders byte for
    byte as before.
  - **What is lost.** Clicking a row on a session page cross-fades the page instead of
    flying the tile. Naming only the clicked row would take `pageswap`/`pagereveal`
    script, which this page does not have.
- **Ruling 578 — sessions with the same start keep the order they were made in.**
  `upcoming_sessions` orders by `starts_at` and then `pk`. Two sessions starting at the
  same minute then come in the same order on every database and every run, on the home
  list and in the more-sessions rows alike.
- **Ruling 579 — the more-sessions query stays as built.** It reads the home page's
  list in Python, one query plus the categories, and keeps three. A club has tens of
  upcoming sessions, and the page stays within its eight queries. Filtering in the
  database would save nothing a family notices.
