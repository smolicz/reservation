# Round 13: getting there — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

Two small things families need on the day itself are missing:

1. **"Is it today?"** Cards and the session page show a date tile
   ("SA 19 Dez") and the time. A parent scanning the list on the morning of
   the session has to work out which tile is today. The organiser start page
   has the same problem ("Sa, 19.12.2026, 10:00").
2. **"Where exactly?"** The place is plain text ("Turnhalle Schulhaus
   Sonnenberg", "Waldhütte beim Weiher"). On a phone a family copies it into
   a map app by hand. For outdoor sessions the place name alone may not find
   the meeting point at all.

Research:
- Design systems recommend relative words for near dates and keeping the
  explicit date next to them, because words like "next Wednesday" are read
  differently by different people ([Cloudscape timestamps](https://cloudscape.design/patterns/general/timestamps/),
  [Primer relative time](https://primer.style/product/components/relative-time/guidelines),
  a user request in [foodsharing](https://gitlab.com/foodsharing-dev/foodsharing/issues/1120)).
- Google documents one map link that works in every browser and opens the
  Maps app on phones that have it:
  `https://www.google.com/maps/search/?api=1&query=…`
  ([Google Maps URLs](https://developers.google.com/maps/documentation/urls/get-started)).
  `api=1` is required, or every parameter is ignored.

## 2. What families see

- On the home page, a session that starts today has a filled chip
  **Today** in the club colour before its other chips; tomorrow's has
  **Tomorrow**; one that has started and not yet ended has **Happening now**.
  Other sessions look as before.
- On the session page (and the confirm and manage pages, which share the
  facts block) the time row reads **Today · 10:00–11:30** (or Tomorrow,
  Happening now), the word in bold.
- On the session page the place row ends with a link **Open map**:
  "Turnhalle Schulhaus Sonnenberg · Open map". It opens the organiser's own
  map link when one is set, otherwise a Google Maps search for the place.
- Emails about a session (confirmation, reminder, moved up from the waiting
  list, manage link, session changed) carry the same **Open map** link under
  the place; the plain-text part has a line "Map: <link>".
- Organisers see the same words on their start page ("Today, 19.12.2026,
  10:00") and a new optional field **Map link** under the place.

## 3. Rulings

- **Ruling 103 — three day words, nothing more.** "Today", "Tomorrow" and
  "Happening now", decided by the club's local date (`TIME_ZONE`, Europe/
  Zurich). No "in 3 days" or weekday words: the date tile already shows the
  weekday, and counted days go wrong when a page stays open. The explicit
  date always stays visible next to the word.
  - "Happening now": not cancelled, `starts_at <= now < ends_at`.
  - "Today": not cancelled, not started, local start date = local today.
  - "Tomorrow": not cancelled, local start date = local today + 1 day.
  - Nothing for cancelled or ended sessions.
- **Ruling 104 — where the day words appear.** The home cards (as the first
  chip, `chip chip-soon`), the facts block's time row (session, confirm and
  manage pages) and the organiser start page (the word replaces the weekday
  abbreviation). Not in emails, the poster, the calendar feed or the
  editor's email preview: those are read later, when "tomorrow" is wrong.
  The editor's home preview may show the chips (it renders the real list).
- **Ruling 105 — the chip is filled with the club colour.**
  `.chip-soon { color: var(--on-accent); background: var(--accent); }`.
  `--on-accent` on `--accent` already meets 4.5:1 for buttons in both
  schemes, so no new colour is needed. The chip carries the calendar icon,
  like the others carry theirs.
- **Ruling 106 — "Open map" goes to the organiser's link or to a Google
  Maps search.** The search uses the documented cross-platform form
  `https://www.google.com/maps/search/?api=1&query=<place>` (the place is
  URL-encoded). Swiss families mostly have Google Maps; on iPhones without
  it the link opens Google Maps in the browser, which works. No embedded
  map: it would load Google's scripts and cookies on every visit and break
  the privacy page's promise that the pages load nothing from other
  servers.
- **Ruling 107 — an optional "Map link" per session.** `Session.map_link`,
  a URL field (max 500, blank), http or https only, placed right after
  "place" in the admin. Help text: "Optional. A link to the exact meeting
  point, for example a pin you shared from your map app. Without it, “Open
  map” searches for the place on Google Maps." A pasted address without a
  scheme becomes https. Changing only the map link does not send the
  "session changed" email (time and place still do; that email then carries
  the current link).
- **Ruling 108 — no map link for example sessions or cancelled sessions.**
  Example sessions have made-up places; a search would lead families to a
  real, unrelated place. An example with an organiser's map link shows it.
  A cancelled session needs no directions (its page and its cancellation
  email show none).
- **Ruling 109 — the link opens in the same tab, without a referrer.**
  `rel="noreferrer"`, no `target`. Google learns neither the session page
  nor the club's address; the back button returns to the session. Phones
  hand the link to the Maps app anyway.
- **Ruling 110 — not on cards, the poster, the calendar feed or the
  attendance list.** A card is one link already (nested links are invalid);
  the poster has its QR code; calendar apps make their own map from
  LOCATION; the attendance list is for the organiser at the place.
- **Ruling 111 — the privacy page says what the Google links do.** One
  sentence after "These pages load nothing from other servers.": "The links
  to Google Maps and Google Calendar lead to Google; Google only learns of
  your visit when you open one."
- **Ruling 112 — the site.css budget rises to 15100 bytes.** The new chip
  rule needs about 75 bytes and the budget had 115 left; the extra room
  keeps the next small fix from forcing a rewrite. Both budget tests move
  together.

## 4. Design details

### 4.1 Day words

- A pure function `signups/when.py: day_word(session, now) -> str` returns
  `"now"`, `"today"`, `"tomorrow"` or `""` (Ruling 103), using
  `timezone.localtime()` for both dates.
- A template tag `{% day_word session as word %}` in a new tag library
  `signups/templatetags/when.py` returns the translated label (or "") for
  `timezone.now()`. Labels: `pgettext("day word", "Today")`,
  `pgettext("day word", "Tomorrow")`, `pgettext("day word", "Happening now")`
  (context avoids clashing with other "Today" msgids).
- Home card: the chips row appears when there is a word, an example or a
  places count; the day chip comes first:
  `<span class="chip chip-soon">{% include "signups/icons/calendar.svg" %}{{ word }}</span>`.
- Facts block time row:
  `<span>{% if word %}<strong>{{ word }}</strong> · {% endif %}10:00–11:30</span>`.
- Organiser start page: `cu-when` becomes
  `{% if word %}{{ word }}{% else %}{{ s.starts_at|date:"D" }}{% endif %}, …`.

### 4.2 Map link

- `Session.map_href` (property): `""` when cancelled; the organiser's
  `map_link` when set; `""` for an example session without one; otherwise
  the Google Maps search URL built with `urllib.parse.urlencode`
  (`{"api": "1", "query": place}`).
- Facts block place row:
  `<span>{{ session.place }}{% if session.map_href %} · <a href="{{ session.map_href }}" rel="noreferrer">Open map</a>{% endif %}</span>`.
  The facts block is shared, so the confirm and manage pages show the link
  too (wanted: those are the pages families keep).
- HTML email facts: under the place, a link in the email link colour,
  underlined, `rel="noreferrer"`. Text email `_session.txt`: a line
  `Map: <url>` after the place line when there is a link. The text part
  must carry the URL with a bare `&` (text bodies render with autoescape
  off; the test proves it).
- Migration `signups/0007_session_map_link` (the next free number;
  check `signups/migrations/`).
- Admin: `map_link` after `place` in `session_fields`; the form field
  assumes https for a pasted address without a scheme (`assume_scheme`).

### 4.3 Translations (German)

| English | German |
|---|---|
| Today (day word) | Heute |
| Tomorrow (day word) | Morgen |
| Happening now (day word) | Läuft gerade |
| Open map | Karte öffnen |
| Map (text email label) | Karte |
| map link (field) | Kartenlink |
| the help text | Optional. Ein Link zum genauen Treffpunkt, zum Beispiel eine Stecknadel, die Sie aus Ihrer Karten-App geteilt haben. Ohne Link sucht «Karte öffnen» den Ort auf Google Maps. |
| the privacy sentence | Die Links zu Google Maps und Google Kalender führen zu Google; Google erfährt erst davon, wenn Sie einen davon öffnen. |

## 5. Tests (high level)

- `day_word` around the edges: 23:59 and 00:01 local, a session at 00:30
  tomorrow seen at 23:30 today (UTC dates differ from local dates), a DST
  change day, started-not-ended, ended, cancelled.
- Home: the chip appears first for today, tomorrow, now; absent for a
  session in two days; chips row appears for a word alone.
- Facts row on session, confirm and manage pages; no word in any email
  (HTML and text) for a session today.
- Organiser start page shows the word instead of the weekday.
- `map_href`: search URL with encoded place (`&`, `ü`, spaces); the
  organiser link wins; example without link → none; cancelled → none.
- Session page and the five emails carry the link (HTML `&amp;` in the
  attribute, text part with a bare `&`); the cancellation email does not.
- Admin: the field saves, rejects `javascript:` and `ftp:`, turns
  `maps.app.goo.gl/x` into `https://maps.app.goo.gl/x`; changing only the
  map link sends no change email.
- Privacy sentence; German for every new string (RED with the old catalogue).
- CSS: `.chip-soon` rule exists with the two variables; budget 15100.
