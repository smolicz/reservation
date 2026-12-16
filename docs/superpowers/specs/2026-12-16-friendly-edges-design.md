# Round 11: friendly edges — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

A screenshot sweep of every public page (phone 360 px and desktop 1280 px,
light and dark) found four rough edges:

1. **Error pages are Django's.** A family who opens an old link to a removed
   session, or whose form has expired, gets Django's bare "Not Found" page or
   the yellow "Forbidden (403) CSRF verification failed" page in English,
   with no way back. CSRF failures happen in real life: a sign-up form left
   open overnight, a phone that blocks cookies in an in-app browser, a form
   sent twice after the session cookie changed.
2. **The footer's dot can start a line.** On a 360 px phone, "Familienverein
   Sonnenberg · Datenschutz" wraps before the dot, so the second line reads
   "· Datenschutz".
3. **The number rows of a form disagree.** On a 360 px phone the "Erwachsene"
   label sits above its stepper, but "Kinder" sits beside its stepper: the
   longer label no longer fits beside the 176 px stepper. Sign-up form and
   the manage page both show it.
4. **Session pictures glare in dark mode.** Round 10 dims the cover picture
   in dark mode (`brightness(.85)`), but session pictures on the home page and
   the session page stay at full brightness next to it.

Already fixed while looking (commit 8c15419), recorded here:
**Ruling 85 — session pictures go beside the text only from 32rem.** On big
phones (412–430 px) the picture beside the date tile left the title and the
places pill a column of about 10rem, so both broke over several lines. Below
32rem the picture stays on top of the card.

## 2. What families see

- An unknown or removed page: the club's header and colours, an icon, the
  heading **This page does not exist** and one sentence: "The link may be
  incomplete, or the session was removed." A button **See upcoming sessions**
  goes to the home page. Status 404.
- An expired form: the club's look, the heading **The form has expired**,
  the sentence "This happens when a page stays open for a long time, or when
  your browser blocks cookies for this site. Open the page again and send
  the form once more." and a button **Open the page again** that loads the
  same address fresh. Status 403.
- A server error: a plain page in the default look (no database access):
  **Something went wrong** — "Please try again in a few minutes." and a link
  to the home page. Status 500.
- Footer, number rows and dark pictures look as intended at every width.

## 3. Rulings

- **Ruling 89 — the footer has no text separator.** The club name and the
  privacy link become two flex items with a gap; the " · " goes. A wrapped
  footer then shows the link on its own line, never a dot at a line start.
- **Ruling 90 — number rows stack together.** `.numbers` becomes an inline
  size container; below `19em` of container width every row's label takes
  the full line (`flex-basis: 100%`), so both rows look the same. Wider forms
  keep label and stepper side by side. Browsers without container queries
  keep today's behaviour.
- **Ruling 91 — all pictures dim alike in dark mode.** `.session-thumb` and
  `.session-hero` get the cover's `filter: brightness(.85)` under both dark
  selectors; a cancelled session's hero keeps its greyscale there
  (`grayscale(1) brightness(.85)`).
- **Ruling 92 — friendly 404 and CSRF pages extend the site's base.**
  `templates/404.html` (found through the app template directories, so
  `signups/templates/404.html`) extends `signups/base.html`; the CSRF page
  is a view `signups.views.csrf_failure(request, reason="")` set as
  `CSRF_FAILURE_VIEW`, rendering `signups/csrf_failure.html` with status
  403. Both say `noindex` already through the base.
- **Ruling 93 — the 500 page stands alone.** `signups/templates/500.html` is
  a complete small document: it does not extend the base and uses no
  context (Django renders it with an empty `Context`), only `{% load i18n
  static %}`, site.css and the default look. It works when the database is
  down.
- **Ruling 94 — the subscribe card's links look alike.** The Google link
  gets the same calendar icon as the first link.

## 4. Design details

- 404: `{% block title %}` "Page not found – {{ club_name }}" style like the
  other pages' titles (check how they are built and match). Content:
  `<div class="hero hero-mail">` with the `info.svg` icon (no new icon),
  `<h1 class="centred">`, `<p class="centred">`, and
  `<p><a class="button" href="{% url 'home' %}">`. Django passes
  `request_path` and `exception` to 404.html: do not show either (the
  exception text can leak model names, e.g. "No Session matches the given
  query").
- CSRF page: same pattern with `alert.svg` and `hero` in the warn colours
  (reuse `.hero` plus an existing colour class; add none if one fits). The
  button links to `request.get_full_path` (a GET of the same address; for
  the language form `/i18n/setlang/` Django redirects home). The view must
  not touch the session's sign-up data; it only renders.
- 500: the header shows no club name (no context): a plain `<main>` with
  the message; `<html lang>` from `{% get_current_language %}`.
- Admin pages keep Django's own 404 (admin raises within its own views and
  renders the same 404.html — acceptable: it is still friendly and links to
  the public home page).
- All new strings translatable; German by the controller afterwards.

## 5. Tests (high level)

- `/s/nope/` and `/nope/` answer 404 with the club name, the heading, the
  button to `/`, and without "No Session matches".
- A POST without a CSRF token (use `Client(enforce_csrf_checks=True)`) to a
  session page answers 403 with the heading and a link to that page's path.
- `500.html` renders with an empty `Context` (no request, no database) and
  contains the message and `site.css`.
- CSS: the footer rule, the container query, the dark dimming rules for the
  two picture classes and the cancelled combination; site.css stays within
  its budget (14990 bytes).
- The footer markup has no " · ".
- The subscribe card's two links both carry the calendar icon.

## 8. Builder check amendments (binding; they win over earlier sections)

1. **Ruling 91 selectors (exact).** Inside the existing `@media
   (prefers-color-scheme: dark)` block, before its closing brace:
   `:root:not([data-mode="light"]) :is(.session-thumb, .session-hero) { filter: brightness(.85); }`
   and `:root:not([data-mode="light"]) .session-hero.is-cancelled { filter: grayscale(1) brightness(.85); }`.
   After the `:root[data-mode="dark"] .cover img` line, the same two rules
   with `:root[data-mode="dark"]`. Do not touch the `.cover img` lines
   (tests pin them). Never write a rule head that starts `... .session-hero {`
   or `... .session-thumb {`: tests/test_member_pictures.py's `rule()` takes
   the first `.session-hero {` in the file. The cancelled rule ends in
   `.session-hero.is-cancelled {`; that test still passes because it checks
   the prefix `filter: grayscale(1)` — state this in the test you add.
2. **Ruling 93 needs fixed colours.** site.css reads `--bg --card --text
   --muted --border --accent --on-accent --accent-edge --link --header
   --on-header --font --radius --radius-button` (and any other custom
   property it uses without a fallback: grep `var(--` and list them all) with
   no fallbacks. 500.html carries an inline `<style>:root{…}</style>` with
   fixed light values taken from the default palette (theming/palette.py,
   theming/theme.py defaults for the default accent `#1f6f5c`). Generate the
   values once from the real code and paste them; a test renders 500.html
   and checks that every `var(--x)` used in site.css without a fallback is
   defined in that style block. The home link is a literal `href="/"`, not
   `{% url %}` (a broken URLconf is a common cause of a 500). Test with
   `get_template("500.html").render()`.
3. **Ruling 89 markup.** `<p><span>{{ club_name }}</span> <a href="{% url
   'privacy' %}">…</a></p>`, no `·`; CSS extends the existing rule:
   `.site-footer p { margin: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 0 .75rem; }`.
   The dot also goes on one line. Tests assert on the footer substring only
   (the head contains " · " elsewhere).
4. **Ruling 90 syntax.** `.numbers { …existing…; container-type: inline-size; }`
   on its one line (tests/test_design.py's `css_rule` matches `^\.numbers\s*\{`
   and the grid columns), and after the `.number label` rule:
   `@container (max-width: 17.99em) { .number label { flex-basis: 100%; } }`
   (max-width form for Safari 16.0–16.3; `em` is the container's 17 px, so
   about 306 px). At 360 and 375 px both rows stack; at 390 px both stay
   beside their steppers. Verify with screenshots.
5. **Ruling 94.** Add the `calendar.svg` include inside the second
   `cal-link` too. Problem list item 5: the Google link had no icon while
   the first had one.
6. **CSRF page colours:** `hero hero-wait` with `alert.svg` (no new CSS).
   404: `hero hero-mail` with `info.svg`.
7. **Budget:** site.css ≤ 14990 bytes (tests/test_dark_mode_choice.py,
   tests/test_home_months.py, tests/test_member_pictures.py).
8. **Ruling 92 wording:** the file is `signups/templates/404.html` (not
   under `signups/templates/signups/`). `CSRF_FAILURE_VIEW =
   "signups.views.csrf_failure"`; the view is
   `render(request, "signups/csrf_failure.html", status=403)` and ignores
   `reason` (the Origin header can reach it). The 404 and CSRF templates
   never print `request_path`, `exception`, `reason` or POST data. The CSRF
   button is `href="{{ request.get_full_path }}"`.
9. **Tests that hit the base template need `django_db`** (the theme context
   processor reads the database). A database outage turns a 404 into a 500
   page, which is acceptable.
10. Admin 404s use the same page with the public look and a link to the
    public home; acceptable.
