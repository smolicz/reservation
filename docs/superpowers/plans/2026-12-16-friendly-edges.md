# Round 11: friendly edges — plan

Spec: docs/superpowers/specs/2026-12-16-friendly-edges-design.md (Rulings
89–94; §8 is binding over earlier sections).

Global constraints for every task:
- Tests first: write the test, see it fail for the right reason, then the
  code. Run the full suite before committing
  (`DEBUG=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider`).
- New text is translatable; do not touch `locale/` (the controller adds
  German).
- site.css stays ≤ 14990 bytes.
- Stage only your own files by explicit path; commit with
  `git commit -F <msgfile> -- <paths>`; the message ends with the two
  trailer lines given in the brief.

## Task 1 — the CSS polish (Rulings 89, 90, 91, 94)

Files: signups/templates/signups/base.html (footer),
signups/static/signups/site.css, signups/templates/signups/home.html
(subscribe card), a new tests/test_friendly_edges_css.py.

1. Footer (§8.3): markup and CSS exactly as given; test that the footer
   substring has no "·", has the `<span>` with the club name and the
   privacy link, and that the `.site-footer p` rule has `display: flex`,
   `flex-wrap: wrap` and a gap.
2. Number rows (§8.4): `container-type: inline-size` on the `.numbers` line;
   the `@container (max-width: 17.99em)` rule after `.number label`; test
   both strings.
3. Dark pictures (§8.1): the four rules; tests that each dark selector form
   has the `:is(.session-thumb, .session-hero)` brightness rule and the
   cancelled combination; that the `.cover img` lines are unchanged; that
   tests/test_member_pictures.py still passes (it reads the first
   `.session-hero {`).
4. Subscribe card (§8.5): both `cal-link`s contain the calendar icon's
   `<svg`; test it.
5. Size test: site.css ≤ 14990.

## Task 2 — friendly error pages (Rulings 92, 93)

Files: signups/templates/404.html, signups/templates/500.html,
signups/templates/signups/csrf_failure.html, signups/views.py
(`csrf_failure`), config/settings.py (`CSRF_FAILURE_VIEW`), a new
tests/test_error_pages.py.

1. 404 (§4, §8.6, §8.8): `/s/nope/` and `/nope/` answer 404 with the club
   name, `<h1>` "This page does not exist", the sentence, a button link to
   `/` ("See upcoming sessions"), and not "No Session matches" or the path.
   The page title follows the other pages' pattern.
2. CSRF (§8.6, §8.8): `Client(enforce_csrf_checks=True)` POST to a session
   page answers 403 with `<h1>` "The form has expired", the sentence, and a
   button linking to that page's path; the response body contains no POST
   value sent (send a distinctive name value and assert it is absent).
   Also the language form: POST to `/i18n/setlang/` without a token → 403
   with the link `/i18n/setlang/`.
3. 500 (§8.2): `get_template("500.html").render()` works without request or
   database (use a test without `django_db`); the output has `<h1>`
   "Something went wrong", "Please try again in a few minutes.", a link to
   `/`, site.css, and an inline `:root{…}` defining every custom property
   site.css uses without a fallback (parse site.css for `var(--name)`
   without a comma inside the parentheses, and check each `--name:` is in
   the style block).
4. Wording as in spec §2.

## Task 3 — controller

German (translations file r11_de.py), tests/test_german_round11.py with a
RED proof on the old .mo, README (a sentence under "Your first session" or
the settings section about friendly error pages, if it fits), browser check
(360/375/390/1280, light and dark: footer, number rows on the sign-up form
and manage page, dark pictures, both cal-links, 404 and CSRF pages with axe),
final review (opus), fixes.
