# Plan: what the tour found (round 74)

Spec: `docs/superpowers/specs/2026-12-17-what-the-tour-found-design.md` (Rulings 2901–2932).
The German for the date words, the note line and the tour text are done already
(Rulings 2907, 2908, 2912). Every task: write the test, see it fail for the right reason,
make it pass, run the neighbouring tests, commit with only your files staged by path.

Rules for the implementer:
- `signups/static/signups/site.css` is pinned: never touch it.
- Every CSS/JS file you change has a byte cap test: keep under it or raise it as the spec
  says (welcome.css 800 → 900; new home-print.css cap 150).
- Never run makemessages or compilemessages, never stage `locale/`. New msgids: list them
  in your report with their translator notes; tests that need German wait for the main
  session (mark them in the report, do not skip them).
- No gettext inside f-strings.
- Sub-rulings you make go into the spec as 2950a, 2950b, … in a new last section.

## Task 1 — sign up again with numbers (2901, 2921, 2922, 2931)

Files: `signups/services.py`, `signups/messages.py`, `signups/views.py`,
`signups/templates/signups/manage.html`, `signups/templates/signups/email/manage_link_body.txt`,
`…/manage_link_body.html`, tests (new `tests/test_sign_up_again.py`; update
`tests/test_saved_titles_links.py:104-112, 144-152`).

1. Service tests: `rejoin_signup(signup, adults=3, children=0)` writes the numbers and gives
   a place when they fit; too many → NotEnoughPlaces and nothing written (numbers and status
   as before); `answer="…"` written; no keywords → as today; never-confirmed → PENDING with
   the new numbers; full → waiting list with the new numbers.
2. Email tests: `request_signup` for a cancelled sign-up sends the manage-link email with
   the new words (assert the English msgid text) and a link
   `…/manage/<token>/?adults=2&children=1#rejoin`; confirmed and waiting keep their words;
   nothing of the sign-up changes; the HTML part's button says «Sign up again» and links
   there (the `&` escaped as `&amp;` in the HTML).
3. Page tests: GET of a cancelled sign-up's page with `?adults=3&children=2` shows steppers
   at 3 and 2 inside `<section id="rejoin">` under `<h2>Sign up again</h2>`; invalid query
   (`adults=99`, `adults=0&children=0`, `adults=x`, one missing) → the sign-up's own
   numbers; the answer box with the earlier answer when the session has a question;
   `steppers.js` linked. POST `rejoin` with numbers → place/waiting/confirm as before, with
   the numbers; too many → the page again, the error inside the section, the typed numbers
   in the steppers, nothing written; a bare `rejoin` post still works (existing tests).
   An «update» post on a cancelled sign-up still writes nothing.
4. Implement as the spec says. Run `tests/test_member_pages.py tests/test_waiting_member_pages.py
   tests/test_deregister_question.py tests/test_waiting_list.py tests/test_email_html.py
   tests/test_change_rules.py tests/test_reminders.py tests/test_review_fixes.py
   tests/test_saved_titles_links.py tests/test_question*.py` and the new file.
5. Commit: "Sign up again with the numbers just typed (Rulings 2901, 2921, 2922, 2931)".

## Task 2 — the door notice of a called-off session (2902, 2923)

Files: `signups/poster.py`, `signups/templates/admin/signups/poster.html`, `tests/test_poster.py`.
Tests: the reason appears under the sentence (escaped), not bold (`.reason` rule present);
no description for a called-off session; an open session keeps its description. Commit.

## Task 3 — the toolbars speak the organiser's language (2903, 2924)

Files: `signups/poster.py`, `signups/programme.py`, both templates; tests in
`tests/test_poster.py` and `tests/test_programme.py`. With `LANGUAGE_CODE="en"` and a German
request: sheet English, toolbar German with `lang="de"` on the nav; with the languages
equal: `<nav class="toolbar" aria-label="…">` exactly as today (no `lang`). Run
`tests/test_round2_fixes.py tests/test_poster_picture.py tests/test_german_round14.py`.
Commit.

## Task 4 — the logo once, and a welcome card that fits a phone (2905, 2925, 2915)

Files: `theming/theme.py` (two properties), `signups/templates/signups/home.html`,
`signups/static/signups/welcome.css` (+ its cap test 800 → 900), tests
(new cases beside `tests/test_logo_once.py`; `tests/test_welcome_headline.py` for the file).
1. With `logo_alone=True`: no text, no cover → no card; no text over a band cover → no
   card; text → the card without `<img`; beside cover, no text → the card with only the
   cover. With `logo_alone=False` everything as today (existing tests).
2. Beside cover with no logo and no text → the card with the cover (the old edge).
3. welcome.css gains the wrap: `.welcome{flex-wrap:wrap}` and the text part
   (`.welcome>p`, `.welcome-words`) `flex:1 1 15rem`; home.html loads welcome.css whenever
   there is a welcome text. Check in Chromium at 390 that the logo stands above the text
   and at 1280 beside it, in the beside layout nothing changes (it is a grid), and in the
   editor's phone preview the same. Screenshots to the scratchpad.
Commit.

## Task 5 — dots that never end a line (2906, 2930)

Files: `signups/templates/signups/_spotlight.html` (msgid with `·\u00a0` — write the NBSP as
the character in the msgid, and list the old and new msgids in your report),
`home.html` (subscribe card), `_session_facts.html`, `_people.html`; tests:
`tests/test_day_words.py`, `tests/test_spotlight.py`, member page tests that match
`" · "`. Tests assert the NBSP after each of these dots. Check at 390 in Chromium with the
German demo («Donnerstag, 7. Januar 2027 · 14:00–16:30») that no line ends with «·».
Commit.

## Task 6 — the year on a chip, and past midnight (2909, 2926, 2910, 2927)

Files: `signups/templatetags/daywords.py`, the templates and modules listed in the spec's
2927, tests (`tests/test_dates_on_one_card.py`, `tests/test_day_words.py`,
`tests/test_within_reach.py`, `tests/test_programme.py`, link card and share picture tests).
1. `chip_date`: a date in another local year adds the year; the same year does not.
2. `time_range` / `time_range_plain`: same day unchanged; next day «23:00–Sun 01:00» (joined
   with word joiners in `time_range`, plain dash in `_plain`); two or more days later with
   the date; local time across a DST change (end 01:00 after the switch).
3. Every family-facing place from the spec uses them; the programme's own other-day code
   folds into the filter, its output for a 23:30 session unchanged or as the new wording
   (decide and record as 2950x); the link card and share picture fit their widths with
   «23:00–So 01:00» (render and look).
Commit (two commits if clearer).

## Task 7 — README, privacy contact, printing the home page (2911, 2913, 2928, 2914, 2929)

Files: `README.md`, `config/settings.py`, `signups/views.py`,
`tests/test_previews_privacy.py`, new `signups/static/signups/home-print.css`, home.html,
a cap test. Privacy order tests: env set → it; else the club's contact address; else the
sender. README: the `LANGUAGE_CODE` row and line 18 name the «My sign-ups» exception; the
`PRIVACY_CONTACT` lines name the club's contact address. Print: Chromium `emulateMedia
print` on the demo home page: no `.category-row`, no spotlight button. Commit.

## Task 8 — the whole round

Full suite: `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider`
(about 13 minutes). axe on the manage page of a cancelled sign-up (light and dark), the
home page at 390 with a logo and a long welcome text. Add the spec's last section
(2950a…) with what you decided, commit, and report: commits, new msgids with notes, the
suite's last line, screenshots' paths.
