# Round 8 — the club calendar and a calmer home list

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; every open choice is a numbered Ruling).

## 1. Why

Families already add one session at a time to their calendar ("Add to
calendar", round 2). A club with a weekly programme wants families to
**subscribe once**: new sessions then appear in the phone's calendar by
themselves, a moved session moves, a cancelled one shows as cancelled. Every
calendar app supports subscribing to an iCalendar feed (Apple Calendar and
Outlook through a `webcal://` link; Google Calendar through its "add by URL"
link).

The home page lists every upcoming session in one column. With a busy
programme, month headings make it quicker to find "the one in March".

## 2. What families see

- On the home page, below the list of sessions (or below the empty notice),
  a small card **"Always up to date"** ("Immer auf dem neusten Stand") with
  one sentence: "Subscribe to the club calendar: new sessions, changes and
  cancellations then appear in your calendar by themselves." ("Abonnieren Sie
  den Vereinskalender: Neue Anlässe, Änderungen und Absagen erscheinen dann
  von selbst in Ihrem Kalender.") and two links: **"Subscribe to the
  calendar"** ("Kalender abonnieren", the `webcal://` link, calendar icon)
  and **"In Google Calendar"** ("In Google Kalender").
- When the upcoming sessions span two or more calendar months, the list has
  a heading per month ("Dezember 2026", "Januar 2027") in the club's local
  time zone. With one month only, no month heading (the list is short).

## 3. The feed

- URL `/calendar.ics` (name `club_calendar`), GET and HEAD only,
  `text/calendar; charset=utf-8`, `Content-Disposition: inline;
  filename="calendar.ics"`, `Cache-Control: public, max-age=900`.
- One `VCALENDAR` with `X-WR-CALNAME` = the club name, `X-WR-CALDESC` empty
  (omitted), `REFRESH-INTERVAL;VALUE=DURATION:PT6H` and
  `X-PUBLISHED-TTL:PT6H` (refresh hints), `METHOD:PUBLISH`, the same `PRODID`
  as the single-session file.
- One `VEVENT` per session that ends after `now - 60 days`, ordered by start,
  including cancelled sessions (`STATUS:CANCELLED`) and example sessions
  (Ruling 61). At most 500 events (the newest by start win if there are more;
  a club calendar never comes near).
- Each `VEVENT` is exactly the one the single-session file has (same `UID`,
  same fields), built by one shared function, so a family that added a
  session by hand and later subscribes sees the same event data.

## 4. Rulings

- **Ruling 59.** The feed is public, like the home page: it lists only what
  the home page and session pages already show (title, place, times, fee
  text, description, link). No sign-up data, no counts.
- **Ruling 60.** Past sessions stay in the feed for 60 days after they end,
  so a subscribed calendar keeps recent history instead of events vanishing
  the moment they end; older ones drop out.
- **Ruling 61.** Example sessions (from `manage.py demo`) are in the feed
  with the example notice as the first line of their description ("This is an
  example. It shows how the page looks; nothing takes place." — the existing
  translated string), so a club trying the app sees its feed work. The
  single-session file gets the same line for an example (shared function).
  `manage.py demo --remove` deletes them, and subscribed calendars drop them
  on the next refresh.
- **Ruling 62.** Cancelled sessions stay in the feed with
  `STATUS:CANCELLED` (calendar apps show them struck through or remove them),
  so a family that subscribed learns of the cancellation.
- **Ruling 63.** Links: the subscribe link is `SITE_URL` with its scheme
  replaced by `webcal` (`https://example.ch/calendar.ics` →
  `webcal://example.ch/calendar.ics`). The Google link is
  `https://calendar.google.com/calendar/r?cid=` + the percent-encoded
  `webcal://` URL. Both open in the same tab (they hand over to an app).
- **Ruling 64.** The feed's text (calendar name, the example line) is in the
  site's default language (`settings.LANGUAGE_CODE`), not the requester's:
  a calendar app fetches without a person's language, and one subscription
  is shared by a whole family.
- **Ruling 65.** Month headings are `<h2 class="month">` with the month and
  year (`{{ date|date:"F Y" }}`, German month names in German), each
  followed by its own `<ul class="session-list">`; the cards are unchanged.
  The date tiles stay (they show the day). Headings only when the list spans
  two or more months (Ruling 65 is about scanning, not decoration).
- **Ruling 66.** The subscribe card is not shown inside the theme editor's
  preview (it is not part of the look and its links would leave the
  preview); the preview's home page is otherwise unchanged.

## 5. Design details

- `signups/calendar.py`: `_vevent_lines(session, now, host)` returns the
  `VEVENT` lines; `session_ics(session, now=None)` wraps one event (output
  byte-identical to today for a non-example session — the existing tests
  pin it); `club_ics(sessions, club_name, now=None)` wraps many with the
  calendar properties of §3. Folding and escaping as today.
- `signups/views.py`: `club_calendar(request)` (`@require_safe`), the query:
  `Session.objects.filter(ends_at__gte=now - 60 days).order_by("starts_at")`,
  the last 500 (slice in SQL: order by `-starts_at`, `[:500]`, then reverse
  in Python). Rendered under `translation.override(settings.LANGUAGE_CODE)`.
  `signups/urls.py`: `path("calendar.ics", views.club_calendar,
  name="club_calendar")`.
- `signups/links.py`: `club_calendar_links()` returning a small dataclass
  `(webcal, google)` from `SITE_URL`.
- `home.html`: month grouping by `{% regroup %}` on a month key computed in
  the view (the local month, e.g. `session.month = localtime(starts_at).date().replace(day=1)`),
  `show_months` in the context (True when there are two or more groups); the
  subscribe card after the list/notice, not in preview mode.
- `site.css`: `.month` heading (smaller than h1, muted colour, top margin);
  `.subscribe` card (reuses `.card`; links laid out like the "Add to
  calendar" link). Budget: site.css may grow by at most 500 bytes (the cap in
  `tests/test_member_pictures.py` `test_css_rules` moves to 14690 + 500 with a
  comment).
- Print: the subscribe card is hidden in print.

## 6. Tests (high level)

- Feed: content type, disposition, cache header; calendar name = club name;
  refresh properties; one event per session in the window, ordered; a
  session that ended 61 days ago is absent, one that ended 59 days ago
  present; cancelled → `STATUS:CANCELLED`; example → the notice line first
  (German by default, regardless of `Accept-Language: en`); no sign-up names
  or emails anywhere in the feed; each line ≤ 75 octets; CRLF endings; the
  single-session file for a normal session unchanged byte for byte; HEAD
  works; POST is 405; at most 500 events; the query count is constant (no
  per-session query).
- Links: `webcal://` from https and from http `SITE_URL`; the Google link
  encodes it.
- Home: the subscribe card with both links, not in the theme preview; month
  headings only with two or more months, in German month names, in local
  time (a session at 23:30 local on 31 January heads January even though it
  is February 1 in UTC — or the reverse case, whichever the time zone makes
  testable); each month's cards in their own list; print hides the card.
- German strings render.

## 7. Out of scope

- Per-family private feeds (only their own sign-ups), feed tokens, filtering
  by category, alarms (`VALARM`), time-zone definitions (`VTIMEZONE`; UTC
  times are used as today), a "past sessions" page.
