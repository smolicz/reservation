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

(Filled in after the read-only builder check.)
