# Club Calendar Implementation Plan

**Goal:** Families subscribe once to a public club calendar (`/calendar.ics`) and see new, moved and cancelled sessions in their own calendar. The home page offers the subscription and groups sessions by month when they span several months. Organisers see the feed's address to share.

**Architecture:**
- **Feed.** `signups/calendar.py` gets one shared event builder used by the single-session file and the new `club_ics`. A new view serves the feed with cache headers.
- **Links.** `signups/links.py` builds the feed, `webcal://` and Google links from `SITE_URL`.
- **Home.** `upcoming_sessions` adds a local month key; `home.html` regroups by it and adds a subscribe card outside the preview.
- **Organisers.** The "Coming up" panel shows the feed address.

**Tech Stack:** Python 3.12, Django 5.2, pytest + pytest-django, plain CSS.

**Spec:** `docs/superpowers/specs/2026-12-16-club-calendar-design.md`. Section 8 ("Builder check amendments") is binding and wins where it disagrees with earlier sections.

## Global Constraints

- **Running tests.** `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest -q -p no:cacheprovider` from your worktree's root. The full suite (about 110 s) must pass before every commit. Never run two full suites at once.
- **Where you work.** Your own git worktree and branch, named in your prompt. Never push. Task 3 is the controller's.
- **TDD.** Tests first; watch them fail for the right reason; paste RED and GREEN in your report.
- **Budgets.** `signups/static/signups/site.css` at most 14990 bytes (§8.10). No new JS files; no JavaScript needed in this round.
- **Contrast.** Text at least 4.5:1, controls and focus outlines at least 3:1, light and dark.
- **Escaping.** Free text (club name, titles, places, descriptions) escaped in HTML and in iCalendar (`_escape`).
- **Privacy.** The feed carries only what public pages show; no sign-up data.
- **Translations.** All user-facing text through Django translation. Do not edit `locale/`.
- **Test language.** `LANGUAGE_CODE` defaults to `"de"`; tests asserting English set `settings.LANGUAGE_CODE = "en"` and send `HTTP_ACCEPT_LANGUAGE="en"`.
- **Existing tests.** Keep them; change one only where the spec changes the behaviour it checks (expected: the CSS cap). Report every change.
- **Staging and commits.** Stage only your own files by explicit path; `git commit -F <msgfile> -- <paths>`; never `git add -A`, `git add .` or `git commit -a`. Subjects start with `feat:`, `fix:` or `docs:`. Messages end with exactly:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
  `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. The single-session file is byte-identical for normal sessions; the feed's events are the same events.
2. iCalendar validity: CRLF, folding at 75 octets (calendar-level lines too), escaping, required properties.
3. Privacy and caching of a public, cached feed.
4. Month grouping in local time; headings only with two or more months; accessible heading structure.
5. The theme preview's home page and its query count unchanged apart from month headings.

---

### Task 1: The club calendar feed

**Files:** `signups/calendar.py`, `signups/links.py`, `signups/views.py` (a new `club_calendar` view only), `signups/urls.py`; tests: new `tests/test_club_calendar.py`.

- [ ] **Shared builder** (spec §3, §5, Rulings 61, 64, §8.2): `_vevent_lines(session, now, host)`; for an example session the description starts with the example line looked up under `translation.override(settings.LANGUAGE_CODE)`. `session_ics` wraps one event; its output for a non-example session is byte-identical to today.
- [ ] **Feed** (§3, Rulings 59, 60, 62, §8.4–8.6): `club_ics(sessions, club_name, now=None)` with `BEGIN:VCALENDAR`, `VERSION:2.0`, the same `PRODID`, `METHOD:PUBLISH`, `X-WR-CALNAME:<escaped club name>`, `REFRESH-INTERVAL;VALUE=DURATION:PT6H`, `X-PUBLISHED-TTL:PT6H`, the events, `END:VCALENDAR`; all lines escaped where free text and folded. View `club_calendar` (`@require_safe`) at `calendar.ics` (name `club_calendar`): the §8.6 query, `club_name()` from `theming.theme`, rendered under `translation.override(settings.LANGUAGE_CODE)`; `text/calendar; charset=utf-8`, `Content-Disposition: inline; filename="calendar.ics"`, `Cache-Control: public, max-age=900`, no `Vary`.
- [ ] **Links** (Ruling 63 as amended by §8.3): `club_calendar_links()` in `signups/links.py` returning a frozen dataclass with `feed` (the http/https URL), `webcal` and `google`.
- [ ] **Tests** (spec §6, feed and links parts): headers (content type, inline disposition, cache, no Vary); calendar name escaped (a club name with a comma and a semicolon); refresh properties; events in start order within the window (ended 61 days ago absent, 59 present); cancelled → `STATUS:CANCELLED`; example → German example line first even with `Accept-Language: en`; the single-session file of an example also starts its description with the German line; no sign-up names or emails in the feed; every physical line ≤ 75 octets and CRLF-terminated; the single-session file for a normal session byte-identical to before (build the expected text by hand or keep the existing tests green and add one exact comparison); HEAD 200, POST 405; 500 cap keeps the latest 500 by start; a constant number of queries for 3 and for 30 sessions; links for https and http `SITE_URL`, Google link percent-encodes the feed URL.
- [ ] Full suite, commit `feat: a club calendar families can subscribe to`.

### Task 2: The home page and the organiser panel

**Files:** `signups/views.py` (`upcoming_sessions` month key; `home` context gains `calendar_links`), `signups/templates/signups/home.html`, `signups/static/signups/site.css`, `signups/templates/admin/signups/_coming_up.html` and the `organiser` template tags (or the panel's context) for Ruling 67; tests: new `tests/test_home_months.py`; `tests/test_member_pictures.py` CSS cap → 14690 + 300 with comment "round 8: the calendar card and month headings may add 300 bytes".

- [ ] **Month key and headings** (Ruling 65, §8.1, §8.11): as §8.1; headings `<h2 class="month">{{ month.grouper|date:"F Y" }}</h2>`; cards unchanged.
- [ ] **Subscribe card** (§2, §8.7, Ruling 66): after the list or the empty notice, outside preview mode; heading "Always up to date", the sentence, the two links (calendar icon on the first, like "Add to calendar"); hidden in print.
- [ ] **Organiser panel** (Ruling 67, §8.8): the line and the `<code>` feed URL at the end of "Coming up".
- [ ] **CSS:** `.month` (muted colour, smaller than h1; the existing h2 margins), `.subscribe` links; within budget.
- [ ] **Tests:** headings only with two or more months; German month names; local-time grouping (00:30 Zurich on 1 February heads February although it is 31 January in UTC); one `<ul class="session-list" role="list">` per group; the card with both links (`webcal://…/calendar.ics`, Google link) on the home page, absent in the theme preview (`page=home`), and the preview's query count unchanged; the card hidden in print (CSS rule inside `@media print`); the organiser panel shows the feed URL; the empty home page still shows the card.
- [ ] Full suite, commit `feat: month headings on the home page and a calendar to subscribe to`.

### Task 3: German, README (controller)

- [ ] `makemessages`, translate, `msgcat --width=79`, `compilemessages`; no fuzzy, no "ß".
- [ ] README: the club calendar (what families get, the Google refresh delay, where organisers find the address), month headings.
- [ ] `tests/test_german_round8.py`: the card and the organiser line in German, RED on the old `.mo`.
- [ ] Full suite, commit `feat: German for the club calendar; docs`.
