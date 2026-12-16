# Round 13: getting there — plan

Spec: docs/superpowers/specs/2026-12-16-getting-there-design.md (Rulings
103–112; §8 is binding over earlier sections).

Global constraints for every task:
- Tests first: write the test, see it fail for the right reason, then the
  code. Run the full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do not touch `locale/` (the controller adds
  German). Tests that compare English text render under
  `translation.override("en")` or send `HTTP_ACCEPT_LANGUAGE="en"`: German
  is the default language.
- Freeze time only with `monkeypatch.setattr(timezone, "now", …)` on
  `django.utils.timezone` (§8.7).
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.
- The two tasks run in parallel. Both touch
  `signups/templates/signups/_session_facts.html`, on different rows:
  Task 1 changes only the time row, Task 2 only the place row. Change
  nothing else in that file, so the controller's merge stays trivial.

## Task 1 — day words (Rulings 103, 104, 105, 112)

Files: new `signups/daywords.py`, new `signups/templatetags/daywords.py`,
`signups/templates/signups/home.html`,
`signups/templates/signups/_session_facts.html` (time row only),
`signups/templates/admin/signups/_coming_up.html`,
`signups/static/signups/site.css`, the three budget tests
(`tests/test_dark_mode_choice.py`, `tests/test_friendly_edges_css.py`,
`tests/test_home_months.py`), `tests/test_design.py` (the running-session
chip assertion, §8.3), a new `tests/test_day_words.py`.

1. `day_word(session, now) -> str` in `signups/daywords.py`: "now",
   "today", "tomorrow" or "" (Ruling 103, §8.7). Unit tests with explicit
   `now` values: 23:30 local today vs. a session at 00:30 local tomorrow
   ("tomorrow", although the UTC dates are equal), 00:01 local; a session
   that started and has not ended ("now"); `now == ends_at` (""); ended;
   cancelled (""); two days ahead (""); the DST change day (2027-03-28 in
   Europe/Zurich: a session at 10:00 seen at 00:30 the same day is "today").
2. The tag `{% day_word session as word %}` returns the translated label:
   `pgettext("day word", "Today" | "Tomorrow" | "Happening now")` or "".
3. Home card (§8.8): chip first, `<span class="chip chip-soon">` with the
   calendar icon. Tests: today, tomorrow, now each show their chip as the
   first chip; a session in two days has none; a word alone opens the chips
   row.
4. Facts time row: `<span>{% if word %}<strong>{{ word }}</strong> · {% endif %}HH:MM–HH:MM</span>`.
   Tests on the session page, the manage page and the confirm result page;
   a cancelled session today shows no word.
5. Organiser start page (§8.9): the word replaces the weekday
   abbreviation. Test with a session today.
6. No day word in any email (HTML and text) for a session today: test the
   reminder or confirmation email.
7. CSS: `.chip-soon { color: var(--on-accent); background: var(--accent); }`
   next to the other chip rules; test the rule; budget 15100 in all three
   budget tests (§8.3); fix the running-session assertion in
   `tests/test_design.py`.

## Task 2 — map link (Rulings 106–111)

Files: `signups/models.py`, new `signups/migrations/0007_session_map_link.py`
(made with `makemigrations`), `signups/admin.py`,
`signups/templates/signups/_session_facts.html` (place row only),
`signups/templates/signups/email/_facts.html`,
`signups/templates/signups/email/_session.txt`,
`signups/templates/signups/privacy.html`, a new `tests/test_map_link.py`.

1. Model field (§8.2) and `Session.map_href` property (§4.2, §8.5,
   §8.13). Unit tests: the pinned search URL for
   "Turnhalle Schulhaus & Café Müller"
   (`https://www.google.com/maps/search/?api=1&query=Turnhalle%20Schulhaus%20%26%20Caf%C3%A9%20M%C3%BCller`);
   the organiser link wins; an example without a link gives ""; an example
   with a link gives the link; a cancelled session gives "" even with a
   link.
2. Admin (§8.1): `map_link` after `place`; `formfield_for_dbfield` with
   `assume_scheme="https"`. Tests: the field saves through the admin; a
   scheme-less paste becomes https; `javascript:alert(1)` and
   `ftp://x.example/` are rejected; building the admin form emits no
   RemovedInDjango60Warning; changing only `map_link` of a session with a
   confirmed sign-up sends no email.
3. Facts place row: `{{ session.place }}{% if session.map_href %} · <a href="{{ session.map_href }}" rel="noreferrer">{% translate "Open map" %}</a>{% endif %}`.
   Tests: the session page shows it with `&amp;` in the attribute; the
   manage page shows it; a cancelled session page does not; an example
   session without a link does not.
4. Emails: HTML `_facts.html` adds the link under the place (email link
   colour, underlined, `rel="noreferrer"`); `_session.txt` adds
   `{% translate "Map" %}: <url>` after the place line when there is a
   link. Tests: confirmation and reminder emails carry the link in both
   parts (text with a bare `&`); the cancellation email has none; the
   editor's email preview (`theming/admin.py`) shows it (§8.10).
5. Privacy (Ruling 111, §8.12): the sentence after "These pages load
   nothing from other servers." in the same paragraph; test it.
