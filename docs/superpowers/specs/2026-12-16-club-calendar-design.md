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

## 8. Builder check amendments (binding; they win over earlier sections)

The builder check (sonnet, read-only) found no hard blocker and a dozen
points; all are settled here.

1. **Month grouping in the template only.** `upcoming_sessions` sets
   `session.month = timezone.localtime(session.starts_at).date().replace(day=1)`
   in its existing loop (so the theme preview gets it too). `home.html` always
   uses `{% regroup sessions by 0.month as months %}`; each group gets its own
   `<ul class="session-list" role="list">`, and the `<h2 class="month">`
   appears only `{% if months|length > 1 %}`. No `show_months` context key.
   In the preview (three sessions) headings show only when those three span
   two months; accepted.
2. **One language for the example line (Ruling 64 extended).** The shared
   event builder looks up the example line under
   `translation.override(settings.LANGUAGE_CODE)`, so the single-session file
   and the feed agree; the rest of the single-session file is unchanged.
3. **Links (Ruling 63 amended).** `feed = settings.SITE_URL +
   reverse("club_calendar")`; the subscribe link swaps its scheme
   (`https`/`http`) for `webcal`. The Google link percent-encodes the
   **https/http feed URL** itself (`quote(feed, safe="")`), the form certain to
   be fetchable. Google fetches feeds from its own servers, so its link works
   only for a public site, and Google refreshes subscribed calendars only
   about every 12 to 24 hours whatever the feed says; the README says so.
4. **Calendar-level lines** go through `_escape` (the club name may contain
   commas or semicolons) and `_fold` like the event lines. The club name comes
   from `theming.theme.club_name()`.
5. **Headers.** The feed sends `Cache-Control: public, max-age=900` (a
   cancellation reaches a calendar within 15 minutes plus the app's own polling
   delay) and no `Vary` header (`LocaleMiddleware` adds `Vary:
   Accept-Language`; the feed does not depend on it — remove it). The
   single-session file keeps `attachment` (pinned by tests/test_calendar.py).
6. **Query.** `Session.objects.filter(ends_at__gte=now - 60 days)
   .order_by("-starts_at", "-pk")[:500]`, reversed in Python; one query for the
   sessions plus the club name lookup; not `upcoming_sessions` (which drops
   cancelled sessions).
7. **The subscribe card** is
   `<section class="card subscribe" aria-labelledby="subscribe-heading"><h2 id="subscribe-heading">…</h2>…</section>`,
   rendered only `{% if not preview_mode %}`; the links come from the home
   view's context only (never a context processor), so the preview context and
   its query count stay as they are. Its links reuse the "Add to calendar"
   link style; print hides the card.
8. **Ruling 67 — organisers find the feed.** The organiser overview's
   "Coming up" panel ends with one line: "Families can subscribe to the club
   calendar:" ("Familien können den Vereinskalender abonnieren:") followed by
   the feed's https/http URL in a `<code>` element (selectable, to paste into
   an email or newsletter), shown whenever the panel is shown.
9. **DTSTAMP** stays "now" (Session has no last-change time); no `SEQUENCE`.
   Calendar apps update subscribed events by `UID`.
10. **Budget.** site.css today 13845 bytes under the 14690 cap; this round may
    use that headroom and add at most 300 bytes more (cap 14990, comment
    "round 8").
11. **Unchanged pins.** The home page's `<h1>` text, the single-session file's
    bytes for a non-example session, and `<ul class="session-list"
    role="list">` (now once per month group) stay as today.

## 9. Final review amendments (binding)

The final review (opus) asked for fixes; all are taken.

1. **Ruling 62 amended — cancelled events say so in the title.** Calendar
   apps treat `STATUS:CANCELLED` in a subscribed feed unevenly (some strike
   it through, some show an ordinary event). A cancelled session's `SUMMARY`
   is "Cancelled: {title}" (the existing msgid, "Abgesagt: …" in German),
   looked up in `settings.LANGUAGE_CODE` like the example line, and
   `STATUS:CANCELLED` stays. Normal sessions' bytes are unchanged; the single
   file and the feed stay identical.
2. **Ruling 63 back to its first form — Google gets the webcal address.**
   §8.3's switch to the https address had no evidence behind it; the widely
   used add-to-calendar libraries hand Google `cid=` the percent-encoded
   `webcal://` address. `google = "https://calendar.google.com/calendar/r?cid=" + quote(webcal, safe="")`.
   The README asks the club to click-test it once on the public site.
3. **Ruling 67 amended — what organisers share.** A plain https link to the
   `.ics` imports a one-off copy in most apps instead of subscribing. The
   organiser line becomes "Families subscribe to the club calendar on the
   home page. For “subscribe by URL” in a calendar app, use this address:"
   followed by the address; the README tells organisers to link the home
   page in newsletters and group chats.
4. **Headers.** The feed sends `Content-Language: {LANGUAGE_CODE}` (its
   body's language) whatever the request. The middleware removes only the
   `Accept-Language` token from `Vary` (another token, such as `Cookie`,
   would stay); a test pins that the home page still varies.
5. **Tests.** The local-time grouping test asserts the full
   `<h2 class="month">Februar …</h2>` heading and the heading count (the
   date tiles' hidden full dates made the old assertion pass without
   headings).
6. **README.** "Subscribe in your calendar app" works in Apple Calendar and
   Outlook; on Android, families use "Add to Google Calendar".
