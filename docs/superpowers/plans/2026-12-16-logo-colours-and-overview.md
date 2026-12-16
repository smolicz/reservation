# Logo Colours and Overview Implementation Plan

**Goal:**
- Colours from the club's logo on the Appearance page.
- An email preview next to the site previews.
- Smooth page changes on member pages.
- A "Coming up" overview on the organiser start page.

**Architecture:**
- **Logo colours.** Logo-colour extraction is plain JavaScript in the existing `appearance-admin.js`.
- **Email preview.**
  - It is an organiser-area view in `theming/admin.py`.
  - It renders the confirmation email through a function shared with `signups/messages.py`.
  - It is shown in a sandboxed iframe that the existing preview reload logic refreshes.
- **Page transitions.** These are CSS only (`@view-transition`), plus a `view-transition-name` on the date tile.
- **Overview.** The overview is an inclusion of the template tag `coming_up` in an override of `admin/index.html`, backed by one annotated query.

**Tech Stack:** Python 3.12, Django 5.2, pytest + pytest-django, plain CSS and vanilla JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-16-logo-colours-and-overview-design.md`. Its **(call)** lines are binding.

## Global Constraints

- **Running tests.**
  - Run them from the repo root as `. .venv/bin/activate && DEBUG=1 pytest -q`.
  - The full suite must pass before every commit.
  - Never run two full-suite runs at the same time from one agent.
- **Dependencies.** Add none.
- **Nothing loads from another server.** No page, stylesheet or script loads anything from another server.
- **JavaScript.**
  - JavaScript is optional and only enhances; every page and form works without it.
  - No inline `<script>` in templates.
  - Size limits:
    - `appearance-admin.js`: under 6 KB (raised from 5 KB, Ruling 12).
    - `signups/static/signups/site.css`: under 20 KB.
- **Contrast.**
  - Text: at least 4.5:1.
  - Controls and focus outlines: at least 3:1.
  - This applies in light and dark mode, the organiser area's dark theme included.
  - Organiser-area UI uses Django admin's CSS variables (`--body-fg`, `--body-quiet-color`, `--border-color`, `--primary`, `--link-fg`, and so on).
- **Escaping.**
  - Free text (titles, places, club name) is always escaped.
  - Do not use `mark_safe` on anything containing free text.
- **Translations.**
  - All user-facing text goes through Django translation.
  - Do not edit `locale/`; the last task translates.
- **Test language.**
  - `LANGUAGE_CODE` defaults to `"de"`.
  - Tests that assert English text set `settings.LANGUAGE_CODE = "en"`, and admin requests send the `EN` header that the existing admin tests use (`HTTP_ACCEPT_LANGUAGE="en"`).
- **Existing tests.**
  - Keep the existing tests and the text they assert on.
  - Change one only where this spec changes the behaviour it checks, and say so in your report.
- **Commits.**
  - The subject starts with `feat:`, `fix:` or `docs:`.
  - The message ends with these two lines:
    `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
    `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. The overview's query count is fixed. Its headcount matches `Session.places_left()` and the session list's headcount column. Cancelled, ended and other sessions beyond the next five are left out. It is hidden from staff without the session view permission.
2. The email preview cannot leak or break real emails:
   - the real confirmation email is unchanged;
   - the preview links are `#`;
   - the frame is sandboxed;
   - permissions match the site preview.
3. Logo colours:
   - the swatches set the colour the same way a preset does;
   - an unreadable or grey logo shows no row;
   - object URLs are revoked;
   - the script stays within its budget.
4. Transitions:
   - they are only enabled under `prefers-reduced-motion: no-preference`;
   - the names match between list and detail and are unique per page.

---

### Task 1: "Coming up" on the organiser start page

**Files:**
- `signups/templatetags/organiser.py` (new) and `signups/templatetags/__init__.py` if missing;
- `signups/templates/admin/index.html` (new; extends `admin/index.html` with Django's recursive extends);
- `signups/templates/admin/signups/_coming_up.html` (new);
- `tests/test_coming_up.py` (new).

- [ ] **Query.** `coming_up(user, limit=5)` returns `None` when the user lacks `signups.view_session`.
  - Otherwise it returns the next `limit` sessions in one query: `cancelled_at__isnull=True`, `ends_at__gte=now` (as the home view), ordered by `starts_at`.
  - The query is annotated, on the one `signups` join, with:
    - the confirmed headcount, `Coalesce(Sum(F("signups__adults") + F("signups__children"), filter=Q(signups__status=CONFIRMED)), 0)`, the same as the home view's annotation in `signups/views.py:53-62` and `Session.places_left()`;
    - the pending count, `Count("signups", filter=Q(signups__status=PENDING))`.
  - Use `user.has_perm("signups.view_session")`; Django's change permission does not imply view, and the spec says "may view sessions".
  - Precompute `percent` for the bar (0–100, capped).
- [ ] **Template.** An inclusion tag or simple tag plus `{% include %}`, your choice; keep the template logic small.
  - The panel is `<section class="module coming-up" aria-labelledby="coming-up-heading">` with an `<h2>` "Coming up". It contains a list or table of rows as in spec section 4.
  - Links:
    - the change page `admin:signups_session_change` (+ `#share-heading` for Share);
    - `admin:signups_session_poster`;
    - `admin:signups_session_attendance`.
  - The poster and attendance views accept view or change permission (`signups/poster.py:21`, `signups/attendance.py:20`), and the overview requires view, so every link shown can be opened.
  - Example sessions (`is_example`) show a small "Example" label (reuse the msgid "Example").
  - The admin start page's content is only about 600 px wide on desktop (`.dashboard #content`). Rows must wrap (flex-wrap) so that the date, title, numbers and the three links fit at 600 px and at 320 px.
  - The bar is decorative (`aria-hidden="true"`); the text carries the numbers.
  - Use admin CSS variables only, in a small `<style>` in the override's `extrastyle` block with `{{ block.super }}`. Check the dark admin theme.
- [ ] **Override.** `admin/index.html` puts the panel at the top of `{% block content %}` and then `{{ block.super }}`. The panel appears only when the tag returned a list.
  - The empty state reads "No sessions coming up." plus an "Add session" link when the user has `signups.add_session`.
- [ ] **Tests:**
  - superuser sees rows in order;
  - cancelled and ended sessions are absent;
  - the limit is 5;
  - "13 of 20 places taken" / "13 signed up" (no limit) / "2 not yet confirmed";
  - staff without permission do not see the panel;
  - view-only staff see it without the "Add session" link;
  - escaped hostile title;
  - the number of queries on the start page is equal for 1 and 10 upcoming sessions (`CaptureQueriesContext`, compare the two counts; the page also runs auth and session queries, so don't pin an absolute number);
  - an over-booked session (more confirmed than places) shows its true count and a full (100 %) bar;
  - the Share link ends with `#share-heading`, and that id exists on a live session's change page. Cancelled sessions have no share panel (`_share.html` shows only a note), and the overview never lists them.
- [ ] **Browser check.** Screenshots of the admin index at 1280 px light and dark and at 320 px. The demo server can be started on any free port with a scratch database (`DATABASE_URL=sqlite:////path`).
- [ ] Commit: `feat: organiser start page shows what is coming up`.

### Task 2: Email preview on the Appearance page

**Files:**
- `signups/messages.py`;
- `theming/admin.py`;
- `theming/templates/admin/theming/appearance/change_form.html`;
- `tests/test_email_html.py` or `tests/test_theming.py`;
- a new `tests/test_email_preview.py`.

- [ ] **Shared render function.** Split the rendering out of `build_message` into a function that takes the template context (it must contain `session`, `signup`, `urls`, `club_name`), the theme and `logo_url`, and returns `(subject, html)`.
  - It owns the subject rendering, the preheader (`preheader(kind, context)` needs `session`) and the HTML context (palette, email font, button radius, `lang`).
  - `build_message` calls it inside its `translation.override(settings.LANGUAGE_CODE)` with exactly what it uses today: the absolute logo URL `settings.SITE_URL + theme.logo_url`.
  - The golden tests in `tests/test_email_html.py` must pass unchanged.
  - The subject used for `<title>` comes from the same subject template.
- [ ] **Preview view.** In `theming/admin.py`, add `preview/email/` → `theming_appearance_email_preview`, wrapped like the site preview (`admin_view`, `_require_view_or_change`, `require_safe`, `xframe_options_sameorigin`). It renders `CONFIRM` for:
  - `_sample_session()`;
  - an unsaved `Signup(name="Anna", adults=2, children=1)`;
  - `urls = SignupUrls("#", "#", "#")` (the dataclass in `signups/links.py`; do not call `signup_urls()`, which reverses URLs with the token);
  - the theme from `preview_appearance(request.GET)`;
  - the logo's relative URL, `theme.logo_url`.
  It renders inside `translation.override(settings.LANGUAGE_CODE)`, as the real email does.
- [ ] **Template.** Add a third preview figure, "Email". Its iframe has:
  - `src` set to the preview URL with the current look;
  - `data-preview-url` set to the email preview URL;
  - `data-preview-mode="light"`;
  - `sandbox=""`, an empty sandbox: no scripts, no navigation;
  - a `title`.
  - In `render_change_form`, the `previews` list today holds only light and dark. Add a third entry with the email URL, a label, a title, and `mode="light"`.
  - The existing `<style>` sets `.appearance-preview iframe{block-size:720px}`, and CSS beats a `height` attribute. Give the email figure a class (e.g. `appearance-preview-email`) with `block-size:1000px` for its iframe and `flex-basis:640px`, because the email is 600 px wide.
  - Existing test `tests/test_appearance_admin.py::test_change_page_offers_presets_and_two_previews` (about lines 170–185) asserts exactly two iframes on the site preview URL. Update it deliberately: filter by the site preview URL for the two, assert the third iframe is the email preview, rename the test, and say so in your report.
  The existing script reloads it with the others; verify in a browser that changing the colour reloads the email preview.
- [ ] **Tests:**
  - anonymous → login redirect;
  - staff without permission → 403;
  - view-only → 200;
  - the query string colour appears;
  - the hrefs are `#`;
  - with a logo the `img src` is relative `/brand/logo?v=`;
  - the change page has the iframe with `sandbox`;
  - the golden tests still pass.
- [ ] **Browser check.** Screenshot the Appearance page with the three previews at 1280 px.
- [ ] Commit: `feat: Appearance page previews the confirmation email`.

### Task 3: Colours from the logo

**Files:**
- `theming/static/theming/appearance-admin.js`;
- `theming/templates/admin/theming/appearance/change_form.html` (data attributes on the existing script tag: `data-logo-url` only when a logo is saved, and `data-swatch-label` = translated "Use colour %s" and `data-swatches-label` = translated "From your logo:");
- `theming/admin.py` if the context needs the logo URL;
- `tests/test_theming.py`.

- [ ] Implement the extraction and the swatch row as in spec section 1.
  - **Placement.** Insert the row after the colour picker (`picker.insertAdjacentElement("afterend", row)`), in the accent field's form row (`.form-row.field-accent`). Do not put it inside the `.help` text.
  - **Logo URL.** `render_change_form` passes the saved logo's URL (`theme_from(obj).logo_url`, or None) into the template context. The script tag gets `data-logo-url` only when there is one.
  - **Swatches.** Each swatch is a button. Its background is the colour, and it has a 1px border in `--body-quiet-color`. Its visible focus comes from admin defaults; check them. Its `aria-label` comes from the label with `%s` replaced.
  - **On click.** Set the accent and sync the picker, the same way a preset sets it. Then call `reloadPreviews()`.
  - **Logo field.** On `change` of the logo file input (`logo_upload`), rebuild the row from the chosen file: use `URL.createObjectURL` and revoke it after load or error. If the file is not an image, remove the row. If the selection is cleared, show the saved logo's colours again (or no row without a saved logo).
  - **Size.** Measure with `wc -c`. Keep the code readable, without minifying. If it is over budget, drop comments first.
  - **`%s` in the label.** `{% translate "Use colour %s" %}` is extracted with a `python-format` flag. Check that `msgfmt -c` would pass; the German string keeps `%s`.
  - **Failures.** On a load error, a canvas error or no candidates, show no row. Never throw.
- [ ] **Tests (Python):**
  - the script tag carries `data-logo-url` only with a saved logo;
  - the labels are present and translated through Django;
  - the script is under 6 KB.
- [ ] **Browser check (Playwright).** Write three PNG logos to the scratchpad with Python's `zlib` and `struct` (no Pillow): one-colour red, multi-colour (blue + orange), and grey only. Then:
  - upload each through the form;
  - count the swatches (≥1, ≥2, 0);
  - click one and confirm the accent field changed and the previews reloaded;
  - also choose a file without saving and confirm the row updates.
  Report the swatch colours found.
- [ ] Commit: `feat: Appearance page suggests colours from the club's logo`.

### Task 4: Smooth page changes

**Files:**
- `signups/static/signups/site.css`;
- `signups/templates/signups/_date_tile.html`;
- `signups/templates/signups/home.html`;
- `signups/templates/signups/_session_facts.html`;
- `tests/test_design.py`.

- [ ] Add the `@view-transition` rule inside `@media (prefers-reduced-motion: no-preference)`. Add durations of about .25 s for `::view-transition-group(*)`, `::view-transition-old(root)` and `::view-transition-new(root)`, inside the same media query.
- [ ] `_date_tile.html` takes an optional `vt_name`. When given, it renders `style="view-transition-name:date-{{ vt_name }}"`, placed after `class` (`class="date-tile"{% if vt_name %} style="…"{% endif %}>`). `home.html` and `_session_facts.html` pass `session.public_id`.
  - `_session_facts.html` is used by the session, manage and confirm-result pages, one session per page. The poster (`admin/signups/poster.html`) also includes the tile; leave it without a name.
  - Existing test `tests/test_design.py` (about line 213) matches `<time datetime="[^"]+" class="date-tile">` and will fail. Update its regex deliberately to `class="date-tile"[^>]*>`, and say so in your report. `html.count('class="date-tile"')` checks keep passing.
  - Print needs no rule: view transitions don't apply to print.
  - `public_id` uses URL-safe base64 characters (`A–Z a–z 0–9 - _`). With the `date-` prefix that is a valid CSS identifier; test one that starts with `-` or a digit.
- [ ] **Tests:**
  - the CSS rule is inside the reduced-motion query;
  - the home and detail pages carry matching names;
  - names on the home page are unique;
  - the site.css budget holds.
- [ ] **Browser check.** In Chromium, open the home page, click a session and record that `document.startViewTransition` support exists. A screenshot mid-transition is optional. Check that print and the reduced-motion emulation show no transition.
- [ ] Commit: `feat: member pages change smoothly; the date tile moves into place`.

### Task 5: German and README

**Files:**
- `locale/de/LC_MESSAGES/django.po` and `.mo`;
- `README.md`;
- German tests.

- [ ] makemessages with the flags of round 2's Task 6:

  ```
  DEBUG=1 python manage.py makemessages -l de --ignore ".venv/*" --ignore "tests/*" --ignore ".superpowers/*" --ignore "staticfiles/*" --no-location --no-obsolete
  ```

  Then:
  - translate every new string (Swiss spelling, "Sie");
  - remove fuzzy flags after checking each entry;
  - `msgcat --width=79`;
  - compilemessages;
  - check 0 fuzzy, 0 untranslated, no "ß".

  Terms:
  - Coming up → "Demnächst";
  - From your logo: → "Aus Ihrem Logo:";
  - Use colour %s → "Farbe %s verwenden";
  - Email → "E-Mail";
  - Attendance list → "Anwesenheitsliste" (already in the .po);
  - Poster → "Plakat";
  - Add session → "Anlass hinzufügen" (the .po calls a session "Anlass");
  - "{n} of {max} places taken", "{n} signed up", "{n} not yet confirmed", "No sessions coming up.", the "Email" preview label and its iframe title: translate in the same voice as the existing strings (for example, "Anlässe" for sessions, "angemeldet", "noch nicht bestätigt").
  - Translate every new string, including those above.
- [ ] Start from a clean, committed state: round 2's German pass edited `locale/` just before this round.
- [ ] German tests: the overview heading "Demnächst"; the swatch label attribute in German.
- [ ] README: one short paragraph each on logo colours, the email preview and the start page overview, in the organiser section.
- [ ] Full suite, `makemigrations --check`, and the size budgets. Commit: `feat: German for the overview and logo colours; docs`.
