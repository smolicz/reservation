# Share and Try Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sample data for a first look, sharing tools for organisers (WhatsApp text, poster with QR code), a share button for members, and emails in the club's colours.

**Architecture:**
- Sample data is a management command backed by `signups/demo.py`. It marks its sessions with a new non-editable `Session.is_example` flag.
- Sharing text and QR codes are pure functions (`signups/sharing.py`, `signups/qr.py`) used by admin views and templates.
- Emails gain an optional HTML part. It is rendered from templates that read the club's light palette (`theming.theme.current_theme()`).

**Tech Stack:** Python 3.12, Django 5.2, pytest + pytest-django, plain CSS, small vanilla JavaScript files, `segno` for QR codes.

**Spec:** `docs/superpowers/specs/2026-12-15-share-and-try-design.md`. Its **(call)** lines are binding.

## Global Constraints

- **Tests.** Run them from the repo root as `. .venv/bin/activate && DEBUG=1 pytest -q`. The full suite must pass before every commit.
- **Dependencies.** The only new runtime dependency is `segno>=1.6`, added in Task 3, to `[project].dependencies` in `pyproject.toml`. Install it into `.venv` with `pip install 'segno>=1.6'`. Add nothing else.
- **Nothing loads from another server.**
  - No page, stylesheet or script loads anything from another server.
  - The only external URL allowed in code is the `https://wa.me/?text=` link prefix in `signups/sharing.py`. It is a link a person clicks, never something that loads by itself.
  - Emails may contain absolute URLs built from `settings.SITE_URL` only.
- **JavaScript is optional and small.**
  - Every page works without JavaScript; scripts only enhance.
  - New scripts are separate static files, with no inline `<script>` in new templates, except the poster's print button. That one may reuse the attendance list's pattern.
  - Size limits:
    - `signups/static/signups/site.css`: under 20 KB;
    - `steppers.js`: under 4 KB;
    - the new `share.js`: under 2 KB;
    - the new `admin-share.js`: under 3 KB.
- **Contrast.** Text pairs reach at least 4.5:1, and controls and focus outlines at least 3:1, in light and dark mode. Use only theme variables and the existing fixed status colours.
- **Escaping.**
  - Free text (club name, session title, place, description, member names) is always HTML-escaped in pages, poster and emails. It is URL-encoded in the WhatsApp link.
  - `mark_safe` is allowed only on markup the app generated itself: segno's SVG path output, and the existing icon includes.
- **Translations.**
  - All user-facing text goes through Django translation.
  - Do not edit `locale/` before Task 6; Task 6 translates everything.
  - Members' texts use the installation's language (`settings.LANGUAGE_CODE`) where the spec says so: the WhatsApp text, the poster and the sample data.
- **Test language.** `LANGUAGE_CODE` defaults to `"de"`. Every test that asserts English text produced through `settings.LANGUAGE_CODE` (sharing text, poster, emails, sample data) must set `settings.LANGUAGE_CODE = "en"`; admin page requests also send the `EN` header the existing admin tests use. German assertions belong to Task 6.
- **Existing tests.**
  - Keep existing test hooks and the text existing tests assert on.
  - Change an existing test only where this spec changes the behaviour it checks, and say so in your report.
  - Known case: `tests/test_admin.py::test_change_page_shows_public_link_and_headcount` keeps passing, because the link still appears in the share panel.
- **Commits.** The subject starts with `feat:`, `fix:` or `docs:`. The message ends with these two lines:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
  `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. **`demo`:**
   - refuses on a database that has any session;
   - `demo --remove` deletes only `is_example=True` sessions and their sign-ups, never a real session;
   - running `demo`, `demo --remove` and `demo` again works.
2. **Share text and WhatsApp link.** Titles and places containing `*`, `<b>`, `&`, `#`, `?`, newlines, emoji or 200 characters produce:
   - a readable message;
   - a correctly percent-encoded `wa.me` link (space → `%20`, newline → `%0A`, `&` → `%26`, `#` → `%23`);
   - escaped HTML in the admin.
3. **Poster and QR permissions:**
   - anonymous → admin login redirect;
   - staff without session permissions → 403;
   - view-only → 200;
   - unknown pk → 404.
   The QR code encodes exactly `session_url(session)`. A cancelled session's poster says "Cancelled" and has no QR code.
4. **Emails:**
   - the plain-text part is byte-identical to the output after the one wording fix, for all four kinds;
   - the HTML part escapes a name like `<script>alert(1)</script> & "Co"`;
   - its primary button's `href` is exactly the confirm or manage URL;
   - there is no logo `<img>` when the club has no logo, and an absolute logo URL when it has one.
5. **Member share button:** rendered only while the session is open and not full, and hidden in the HTML by default (`hidden` attribute). No page loads anything new from another server.

---

### Task 1: Sample data (`manage.py demo`)

**Files:**
- Modify: `signups/models.py`: add `is_example = models.BooleanField(_("example"), default=False, editable=False)` to `Session`.
- Create: `signups/migrations/0002_session_is_example.py` (check the latest existing migration number and follow it). Generate it with `python manage.py makemigrations signups -n session_is_example`.
- Create: `signups/demo.py`, `signups/management/commands/demo.py`.
- Modify: `signups/templates/signups/home.html` (example chip), `signups/templates/signups/session_detail.html` (example notice), `signups/templates/admin/signups/session/change_form.html` (note for organisers), `signups/static/signups/site.css` (`.chip-neutral` if needed).
- Create: `signups/templates/signups/icons/info.svg`. It is a circle with an "i", in the same stroke style, size and `aria-hidden` handling as the other icons.
- Test: `tests/test_demo.py`

**Interfaces:**
- `signups/demo.py`:
  - `class ExamplesExist(Exception)`.
  - `create_examples(now: datetime | None = None) -> list[Session]`:
    - raises `ExamplesExist` if `Session.objects.exists()`;
    - otherwise creates the five sessions from the spec table, with their sign-ups;
    - runs inside `transaction.atomic()` and `translation.override(settings.LANGUAGE_CODE)`.
  - `remove_examples() -> int` deletes `Session.objects.filter(is_example=True)` and returns the number of sessions removed.
- Command `demo`:
  - Without options, calls `create_examples()` and prints `title – link` for each session, then the `--remove` hint. On `ExamplesExist` it raises `CommandError("There are already sessions …; demo only fills an empty installation.")`.
  - `--remove` prints how many example sessions were removed.

**Details:**
- **Times** are local (`timezone.localtime(now)`), built with `timezone.make_aware(datetime.combine(day, time(h, m)))`.
  - "Next Saturday" is never today: if today is Saturday, take the one in 7 days.
  - Use exactly the spec's table: offsets, hours, maxima and the sign-up mix.
- **Sign-ups** are created directly, so no email is sent.
  - Confirmed ones get `confirmed_at`.
  - Deregistered ones get `status=CANCELLED` and `cancelled_at`; late ones also get `late_cancel=True`.
  - The organiser-entered one has `manual=True` and an empty email.
  - Emails are `firstname.lastname@example.org`. Names may repeat across sessions but are unique within one session: the database allows one sign-up per email per session.
  - The gym session's deregistration is in time: `status=CANCELLED`, `cancelled_at` set, `late_cancel=False`. A late flag on a session days away would contradict the cancellation rule in `signups/services.py`.
- **Names**, the same in every language: Anna Meier, Luca Brunner, Sara Keller, Noah Huber, Mia Schneider, Elias Weber, Lea Fischer, Jonas Graf, Nina Baumann, David Frei, Laura Moser, Tim Steiner, Lina Roth, Leon Wyss, Emma Gerber, Ben Kunz.
- **The full session** ("Forest afternoon with campfire", max 15) has confirmed parties totalling exactly 15.
- **The past session** has at least 3 confirmed sign-ups: one with `no_show=True`, plus one late deregistration (`late_cancel=True`). The penalty list then has exactly two rows, both from this session.
- **The cancelled session** has `cancelled_at` set and two confirmed sign-ups.
- **Texts** in English source with `gettext`:
  - titles: "Parent-and-child gym", "Forest afternoon with campfire", "Lantern crafting", "Playground meet-up", "Children's flea market";
  - places: "School gym Sonnenberg", "Forest hut at the Weiher", "Family centre, craft room", "Playground Lindenhof", "Schoolyard Sonnenberg";
  - fees: "CHF 5 per family, paid on arrival", "Free", "CHF 3 per child for material";
  - one or two plain sentences of description each.
- **Example chip** on the home card. It has the info icon and the text "Example", in a neutral style that uses theme variables (`--muted` text on `--bg`, or similar), with 4.5:1 contrast. Show it before the places chip.
- **Session page notice**, placed directly under the `<h1>`:
  `<p class="notice" data-example>{% include "signups/icons/info.svg" %}<span>{% translate "This is an example. It shows how the page looks; nothing takes place." %}</span></p>`
- **Admin change form:** in `{% block form_top %}`, when `original.is_example`, show:
  `<p class="help">{% translate "This is an example session. Remove all examples with: python manage.py demo --remove" %}</p>`

**Tests (`tests/test_demo.py`):**
- `create_examples` on an empty database:
  - makes 5 sessions, all `is_example`;
  - one is cancelled, one is in the past, one has `places_left() == 0`; that one's page says "This session is full." and its home card shows the "Full" chip;
  - the next-Saturday one starts on a Saturday at 10:00 local time, in the future.
- Freeze "now" on a Saturday: the gym session is 7 days later.
- It refuses (`ExamplesExist`) when a real session exists, and changes nothing.
- `remove_examples` leaves a real session and its sign-ups untouched (create the real session after the examples).
- `call_command("demo")` output contains each session link. A second call raises `CommandError`. `call_command("demo", "--remove")` reports 5.
- Penalties: `penalty_rows()` in `signups/services.py` yields exactly two rows, both for the past example session (one no-show, one late deregistration). Filter by that session's title in the assertion.
- With `LANGUAGE_CODE="en"` the titles are English. Do not test the German text before Task 6.
- Home page:
  - the example chip text "Example" appears for example sessions;
  - it does not appear on a real session.
- Session page: `data-example` is present on example sessions and absent on others.
- Admin change form shows the remove hint on example sessions.
- `mail.outbox == []` after `create_examples`.

- [ ] Write the failing tests and run them (RED).
- [ ] Add the model field and migration; `python manage.py makemigrations --check` must then be clean.
- [ ] Implement `signups/demo.py` and the command, the templates, the icon and the CSS. The admin note goes in `{% block form_top %}`, which exists in Django 5.2's `admin/change_form.html`.
- [ ] Run the full suite (GREEN), check the CSS budget, and commit: `feat: sample data to try the app in a minute`.

---

### Task 2: Share panel in the organiser area

**Files:**
- Create: `signups/sharing.py`, `signups/templates/admin/signups/session/_share.html`, `signups/static/signups/admin-share.js`.
- Modify:
  - `signups/admin.py`: remove `"public_link"` from `fields` and `readonly_fields`, and delete the `public_link` method if nothing else uses it.
  - `signups/templates/admin/signups/session/change_form.html`:
    - `{% block after_field_sets %}{{ block.super }}{% if change and original %}{% include "admin/signups/session/_share.html" %}{% endif %}{% endblock %}`;
    - `{% block extrahead %}{{ block.super }}<script src="{% static 'signups/admin-share.js' %}" defer></script>{% endblock %}`. **`{{ block.super }}` is mandatory in `extrahead`**: it loads the admin's own JavaScript.
- Test: `tests/test_sharing.py`

**Interfaces (`signups/sharing.py`):**
- `share_text(session) -> str`. In `translation.override(settings.LANGUAGE_CODE)` and the current time zone, it returns:
  ```
  *{title}*
  {weekday}, {DATE_FORMAT date}, {HH:MM}–{HH:MM}
  {place}
  {"Sign up:"} {session_url(session)}
  ```
  - Use `date_format(localtime(...), "DATE_FORMAT")`, with the weekday from `date_format(..., "l")`.
  - Remove every `*` from the title.
  - Collapse any whitespace in the title and place, newlines included, to single spaces.
  - Strip both.
  - Lines are joined with `"\n"`.
- `whatsapp_url(text: str) -> str` returns `"https://wa.me/?text=" + urllib.parse.quote(text, safe="")`.

**Panel (`_share.html`)**, rendered inside the change form when `original` exists:

```html
<fieldset class="module aligned share-panel" aria-labelledby="share-heading">
  <h2 id="share-heading">Share</h2>
  <div class="form-row">
    <label for="share-link">Link</label>
    <input id="share-link" type="text" readonly value="{{ link }}" class="vTextField">
    <button type="button" class="button" data-copy="share-link" hidden>Copy link</button>
  </div>
  <div class="form-row">
    <label for="share-text">Message for WhatsApp</label>
    <textarea id="share-text" rows="5" readonly class="vLargeTextField">{{ text }}</textarea>
    <button type="button" class="button" data-copy="share-text" hidden>Copy text</button>
    <a class="button" href="{{ whatsapp }}" target="_blank" rel="noopener noreferrer">Open in WhatsApp</a>
  </div>
  {# TASK 3 adds this row. Do not add it in Task 2: the URL names do not exist yet. #}
  {# <div class="form-row"><a href="{% url 'admin:signups_session_poster' original.pk %}">Poster (A4) with QR code</a> · <a href="{% url 'admin:signups_session_qr' original.pk %}">QR code (PNG)</a></div> #}
  <p class="share-status" role="status" aria-live="polite"></p>
</fieldset>
```

- **Markup rules:**
  - Every string is translated; the HTML above only shows the structure.
  - Inputs and textarea have no `name`, so nothing is submitted with the form.
  - The poster and QR links are added in Task 3. In this task, leave them out and say so in the report. Task 3 adds them.
- **Context:** override `SessionAdmin.render_change_form(self, request, context, add=False, change=False, form_url="", obj=None)`. When `obj` is not None, add `share_cancelled = obj.is_cancelled`; when it is also not cancelled, add `share_link`, `share_text` and `share_whatsapp` (use these names in the template). Then return `super().render_change_form(...)`. Do not override `change_view`.
- **Enter key:** pressing Enter in the readonly `#share-link` input would submit the form. `admin-share.js` stops Enter there. Without JavaScript the browser merely saves the unchanged form, which is harmless; say so in the report.
- **Cancelled session:** instead of the panel, show
  `<p class="help">{% translate "This session is cancelled; there is nothing to share." %}</p>`.
- **`admin-share.js`:**
  - If `navigator.clipboard` exists, un-hide every `[data-copy]` button.
  - On click: copy the target element's `value`, then set `.share-status` to the button's `data-done` text. The template provides it, translated as "Copied".
  - On failure, select the field's text and set the status to `data-failed` ("Select the text and copy it").
  - No other behaviour.

**Tests:**
- `share_text`:
  - exact output for a fixed session in English;
  - asterisks removed;
  - newlines in place or title collapsed;
  - the URL equals `session_url`.
- `whatsapp_url`: round-trips through `urllib.parse.unquote`, and `&`, `#`, `?`, space and newline are encoded.
- Admin change page:
  - contains the link, the escaped text (a title `<b>&` appears as `&lt;b&gt;&amp;`), the wa.me URL, and copy buttons with `hidden`;
  - the elements with ids `share-link` and `share-text` carry no `name` attribute (scope the check to those two elements; the rest of the form has names);
  - the cancelled session shows the cancelled sentence and no panel.
- The add page has no panel.
- The existing `test_change_page_shows_public_link_and_headcount` still passes unchanged.
- Posting the change form still saves. Use the existing `session_post` helper; the panel adds no fields.

- [ ] RED, then implement, GREEN, budget check, and commit: `feat: share panel with WhatsApp text for organisers`.

---

### Task 3: Poster and QR code

**Files:**
- Modify:
  - `pyproject.toml`: add `"segno>=1.6"` to dependencies;
  - `signups/admin.py`: two URLs in `get_urls`;
  - `_share.html`: the poster and QR links;
  - `README.md` only if the install instructions list dependencies. They probably do not.
- Create: `signups/qr.py`, `signups/poster.py`, `signups/templates/admin/signups/poster.html`.
- Test: `tests/test_poster.py`

**Interfaces:**
- `signups/qr.py`:
  - `qr_svg(data: str) -> SafeString`:
    - `segno.make(data, error="m", micro=False).svg_inline(scale=1, border=4, omitsize=True, dark="#000", light="#fff", svgclass="qr")`;
    - returns `mark_safe(...)` of that result.
    - **(call)** This is safe: segno writes only path data. The data is never embedded as text, so do not pass `title` or `desc`.
  - `qr_png(data: str) -> bytes`: segno PNG to a `BytesIO`, `scale=10`, `border=4`, black on white.
- `signups/poster.py`:
  - `poster_view(request, pk)` and `qr_view(request, pk)`, with the same permission rule as `attendance_view`: `view_session` or `change_session`, else `PermissionDenied`. Use `get_object_or_404`.
  - URL names `signups_session_poster` (`<int:pk>/poster/`) and `signups_session_qr` (`<int:pk>/qr.png`), wrapped in `self.admin_site.admin_view`.
  - `qr_view` returns `HttpResponse(qr_png(session_url(s)), content_type="image/png")` with `Content-Disposition: attachment; filename="qr-<public_id>.png"`.
  - `poster_view` renders in `translation.override(settings.LANGUAGE_CODE)`. Its context:
    - `session`;
    - `link`;
    - `qr` (None when cancelled);
    - `description`: `textwrap.shorten(" ".join(session.description.split()), 300, placeholder="…")`, which cuts at a word;
    - **`theme_css = current_theme().css_for_mode("light")`**, passed explicitly so it overrides the context processor's light-and-dark `theme_css`. The poster is always light.

**Template (`poster.html`)** is stand-alone. It does not extend the admin, and it has `lang` set to the language.

- **Head:** `{{ theme_css }}` (light only, see above) and an inline `<style>`.
  - **(call)** The poster does not link `site.css`: its `body` flex layout, hyphenation and dark `--bad` would fight print. It copies only the date-tile rules it needs (`.date-tile`, `.wd`, `.day`, `.mon`, `.vh`, `.icon` in `site.css`).
  - Include the tile with `{% include "signups/_date_tile.html" with when=session.starts_at %}`.
  - The "Cancelled" stamp uses a fixed red with at least 4.5:1 on white; check the value with `theming.palette.contrast`.
- **Body:** `<main class="sheet">`, containing, in order:
  1. Header bar with the accent background: the logo (`theme.logo_url`, alt = club name) or the club name in on-accent text.
  2. `<h1>` title, `font-size: clamp(2rem, 7vw, 3.4rem)`. In print, 30pt or more.
  3. The date tile (reuse `signups/_date_tile.html`), with the time, place and fee as lines with icons. Reuse the member icons.
  4. The description paragraph.
  5. **Not cancelled:** a box with the heading "Sign up now"; the QR SVG wrapped in `<div class="qr-box" role="img" aria-label="{% translate 'QR code: link to sign up' %}">` (6 cm square in print, 240 px on screen, `.qr{shape-rendering:crispEdges}`); and the link text below it in a large, breakable style (`overflow-wrap: anywhere`).
     **Cancelled:** a large "Cancelled" stamp in the fixed bad colour, plus "This session has been cancelled."
  6. Footer: the club name.
  - Long titles: `h1{overflow-wrap:anywhere}`. A 200-character title must not push the QR box onto a second printed page.
- **Screen only:**
  - a toolbar above the sheet: a "Print" button (`data-print`, `hidden` until script) and "Back to the session", linking to the admin change page;
  - the sheet is centred on a grey background, A4 ratio, with a shadow.
- **Print:**
  - `@page { size: A4; margin: 15mm }`;
  - the toolbar is hidden, and there is no background colour except the header bar;
  - add `print-color-adjust: exact; -webkit-print-color-adjust: exact` on the bar.
- **Fonts:** `theme.font_stack`; radius from the theme.

**Tests:**
- Permissions:
  - anonymous → 302 to the admin login;
  - staff without permissions → 403;
  - staff with only `view_session` → 200 for both views;
  - unknown pk → 404.
- The poster:
  - contains the escaped title, place and fee, the link, and an `<svg` with class `qr`;
  - its `lang` matches `LANGUAGE_CODE`;
  - a cancelled session has no `class="qr"` and has the "Cancelled" text.
- QR PNG:
  - starts with `b"\x89PNG\r\n\x1a\n"`;
  - has the Content-Disposition filename;
  - decodes to the session URL. Decoding is optional: assert instead that `segno.make(url, error="m")` gives the same matrix size as the one used, or skip decoding. Do not add a decoding dependency.
- `qr_svg` output contains no `<script`, no `title` element and no session text.
- The share panel now links to both views.

- [ ] RED, `pip install 'segno>=1.6'`, implement, GREEN. Playwright: screenshot the poster on screen, and print it to PDF (`emulateMedia({media:"print"})`, `page.pdf({format:"A4"})`) for a normal and a 200-character title; report the page counts (must be 1). Commit: `feat: printable poster and QR code for each session`.

---

### Task 4: Share button for members

**Files:**
- Create: `signups/static/signups/share.js`, `signups/templates/signups/icons/share.svg`.
- Modify: `signups/templates/signups/session_detail.html`, `signups/static/signups/site.css`.
- **Do not modify `signups/views.py`.** Everything the button needs is available in the template.
- Test: extend `tests/test_design.py`, or create `tests/test_member_share.py`.

**Markup**, only when `state == "open"`, inside the existing `<p class="add-to-calendar">` paragraph, after the calendar link (the final fix wave turned that link into an inline `a.cal-link` under the facts — read the current template first). The button must look like the neighbouring `cal-link` (link colour, underline, icon), so give it `class="cal-link"` and add a small button reset in `site.css` (`button.cal-link{background:none;border:0;padding:0;font:inherit;cursor:pointer}` plus whatever `.cal-link` needs), keeping the target at least 24 × 24 px (WCAG 2.5.8) and a visible focus ring. Separate the two with spacing, not a text separator:

```html
<button type="button" class="cal-link" data-share
        data-title="{{ session.title }}" data-text="{{ share_line }}" data-url="{{ share_url }}"
        data-done="{% translate 'Link copied' %}" hidden>
  {% include "signups/icons/share.svg" %}{% translate "Tell others" %}
</button>
<span class="share-status vh" role="status" aria-live="polite"></span>
```

- `share_url` is `{{ site_url }}` followed by `{% url 'session_detail' session.public_id %}` (build it with `{% url … as path %}`). `site_url` comes from the `signups.context` processor.
- `share_line` is the meta description sentence the template already builds at the top with `{% blocktranslate asvar description … %}`. Reuse it, so no new msgid is needed. If the `meta` block's variable is not visible in `content`, move the `asvar` so both blocks can use it, and check.
- Create `icons/share.svg`: three connected dots or an arrow out of a box, in the same style as the other icons.
- The status span uses the existing `.vh` utility class.
- **`site.css` must gain `[hidden]{display:none!important}`.** `.cal-link` sets `display:inline-flex`, which beats the browser's own `[hidden]` rule, so without it the button would show, dead, without JavaScript.
- The `button.cal-link` reset must restore what `a` gets globally: `color:var(--link)`, `text-decoration:underline`, the same `text-underline-offset`, the same focus ring, the same target height, and `cursor:pointer`.
- Load `share.js` with `defer`, only when `state == "open"`, alongside `steppers.js`.

**`share.js`:**
- If `navigator.share` exists, un-hide the button. On click, call `navigator.share({title, text, url})`. Ignore `AbortError`.
- Else, if `navigator.clipboard` exists, un-hide it. On click, call `clipboard.writeText(url)` and set the status text to `data-done`.
- Otherwise leave it hidden. Use no other API.

**Tests:**
- An open session has `data-share`, with `hidden` and the exact URL.
- A full, closed or cancelled session has no `data-share`.
- The script tag appears only when open.
- `share.js` is under 2 KB.
- `site.css` contains a `[hidden]` rule with `display:none`.
- With `settings.SITE_URL = "https://club.example"`, the page HTML contains no `https://` URL that does not start with `https://club.example`.

- [ ] RED, implement, GREEN. Playwright at 390 px, with screenshots of both:
  - With JavaScript, on `http://localhost`, the button is visible. Chromium on Linux has no `navigator.share`, so the clipboard path runs; grant `clipboard-read` and `clipboard-write`. Clicking puts the URL on the clipboard and fills the status.
  - With `javaScriptEnabled: false`, the button is not visible.
  Commit: `feat: share button for members`.

---

### Task 5: Emails in the club's colours

**Files:**
- Modify:
  - `modules/notifications.py`: `Message` gets `html: str = ""` as its **last** field. `EmailNotifier` passes `html_message=message.html or None` to `send_mail`.
  - `signups/messages.py`: render `signups/email/{kind}_body.html` and set `html`.
- Create:
  - `signups/templates/signups/email/base.html`;
  - `confirm_body.html`, `manage_link_body.html`, `session_changed_body.html`, `session_cancelled_body.html`;
  - `_facts.html` (the session facts table);
  - `_button.html` (the bulletproof button).
- Test: `tests/test_email_html.py`

**First, one wording fix (Ruling 22 of the previous round).** `confirm_body.txt` says `Signed up: {{ adults }} adults, {{ children }} children`. With 1 adult that reads "1 adults". Replace that `blocktranslate` with the label–value form the pages already use, and reuse that msgid exactly so it is already translated: `{% blocktranslate with adults=signup.adults children=signup.children %}Adults: {{ adults }} · Children: {{ children }}{% endblocktranslate %}`. Update any existing test that asserts the old sentence and name it in the report. Commit this on its own: `fix: no "1 adults" in the confirmation email`.

**Then, before changing anything else,** add a test that pins the text body of all four kinds for a fixed sign-up as exact golden strings. Use English, `SITE_URL="https://club.example"`, a fixed token and fixed times. This test must pass before and after the HTML work: the HTML part must not change the text part.

**Context for HTML:** everything the text uses, plus:
- `subject`: render the subject first and add it to the context before rendering the HTML;
- `palette` (`current_theme().light`);
- `font_stack`;
- `button_radius`;
- `logo_url` (absolute: `settings.SITE_URL + theme.logo_url`, or None);
- `preheader`: one sentence per kind, for example "Please confirm your sign-up for {title}.";
- `lang` (`settings.LANGUAGE_CODE`).

Render the HTML inside the same `translation.override` as the text, and `.strip()` it: a leading `{% load %}` line would otherwise put a newline before `<!DOCTYPE html>`.

`font_stack` contains quoted family names. Inside `style="…"` they autoescape to `&quot;`, which is valid; tests must not grep for the raw quote.

Logos may be WebP, which some email clients do not show. The `alt` is always the club name, so the header still reads correctly.

**`base.html` skeleton** (inline styles only):

```html
<!DOCTYPE html>
<html lang="{{ lang }}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light">
<title>{{ subject }}</title>
</head>
<body style="margin:0;padding:0;background:{{ palette.bg }};">
<div style="display:none;max-height:0;overflow:hidden;">{{ preheader }}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:{{ palette.bg }};">
<tr><td align="center" style="padding:24px 12px;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:600px;background:{{ palette.card }};border-top:4px solid {{ palette.accent }};">
    <tr><td style="padding:24px 28px 8px;font-family:{{ font_stack }};">
      {% if logo_url %}<img src="{{ logo_url }}" alt="{{ club_name }}" height="48" style="height:48px;width:auto;border:0;display:block;">
      {% else %}<p style="margin:0;font-size:18px;font-weight:700;color:{{ palette.text }};">{{ club_name }}</p>{% endif %}
    </td></tr>
    <tr><td style="padding:8px 28px 24px;font-family:{{ font_stack }};font-size:16px;line-height:1.5;color:{{ palette.text }};">
      {% block content %}{% endblock %}
    </td></tr>
    <tr><td style="padding:16px 28px 24px;font-family:{{ font_stack }};font-size:14px;line-height:1.5;color:{{ palette.muted }};border-top:1px solid {{ palette.border }};">
      {{ club_name }}<br>{% block why %}{% endblock %}
    </td></tr>
  </table>
</td></tr>
</table>
</body>
</html>
```

- **`_button.html`:**
  `<table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:20px 0;"><tr><td style="border-radius:{{ button_radius }};background:{{ palette.accent }};"><a href="{{ href }}" style="display:inline-block;padding:12px 22px;font-family:{{ font_stack }};font-size:16px;font-weight:700;color:{{ palette.on_accent }};text-decoration:none;border-radius:{{ button_radius }};">{{ label }}</a></td></tr></table>`
  The palette fields are `bg, card, text, muted, border, accent, on_accent, link`, plus whatever the final fix wave added; read `theming/palette.py`. The button uses `accent` with `on_accent`.
- **Each kind's content** mirrors its text template: the same sentences and the same order.
  - The main link becomes the button: confirm → `urls.confirm`; manage_link and session_changed → `urls.manage`; cancelled has no button.
  - Other links are underlined text links in `palette.link`.
  - The facts table has When, Where and Admission fee. Where the text has the party size, the table adds one row whose value is the same "Adults: 1 · Children: 2" string.
  - Add the "why" line: "You are receiving this email because this address was used to sign up for {title}."
- **Whitespace:** keep the HTML templates tidy with `{% spaceless %}`, or accept the whitespace. Do not let template whitespace leak into `href`s.
- **Escaping:** autoescape stays on in HTML templates. Never use `|safe` on user text.

**Tests:**
- The golden text bodies are unchanged.
- Each kind has `html` starting with `<!DOCTYPE html>` and containing `lang="en"` when `LANGUAGE_CODE="en"`.
- The confirm HTML has `href="<confirm url>"` exactly once on the button. It also contains the manage URL.
- A hostile name appears escaped (`&lt;script&gt;`), and the raw `<script>` does not appear.
- The accent colour of a club set to `#a23b72` appears in the HTML.
- No logo → no `<img`. With a logo → `src="https://club.example/brand/logo?v=` (see how `theme.logo_url` is built).
- `EmailNotifier` sends a message whose `alternatives` contain one `text/html` part. Check `mail.outbox[0].alternatives`.
- A custom notifier subclass that builds `Message(kind, subject, body)` positionally still works.
- `cancelled` HTML has no button table.

- [ ] Golden test first (GREEN on old code), then the RED HTML tests, then implement, then GREEN. Render one email to a file and screenshot it with Playwright at 600 px and 375 px for the report. Update `docs/modules.md` where it describes `Message`; it lists three fields. Commit: `feat: emails in the club's colours`.

---

### Task 6: German, README and checks

**Files:** `locale/de/LC_MESSAGES/django.po` and `.mo`, `README.md`, and maybe `.env.example`.

- [ ] Run `python manage.py makemessages -l de --no-obsolete` (check how the previous Task 8 ran it, for example `--no-location`, and keep the same flags). Translate every new string.
  - Swiss spelling: "ss", never "ß". Address members with "Sie".
  - Terms:
    - Example → "Beispiel"; Share → "Teilen";
    - Copy link → "Link kopieren"; Copy text → "Text kopieren"; Copied → "Kopiert";
    - Open in WhatsApp → "In WhatsApp öffnen";
    - Message for WhatsApp → "Nachricht für WhatsApp";
    - Poster (A4) with QR code → "Plakat (A4) mit QR-Code"; QR code (PNG) → "QR-Code (PNG)";
    - Sign up now → "Jetzt anmelden"; Sign up: → "Anmelden:";
    - Tell others → "Weitersagen"; Link copied → "Link kopiert";
    - Cancelled → "Abgesagt".
  - Sample session titles:
    - "Eltern-Kind-Turnen"
    - "Waldnachmittag mit Feuerstelle"
    - "Laternen basteln"
    - "Spielplatztreff"
    - "Kinderflohmarkt"
  - Sample places:
    - "Turnhalle Schulhaus Sonnenberg"
    - "Waldhütte am Weiher"
    - "Familienzentrum, Bastelraum"
    - "Spielplatz Lindenhof"
    - "Pausenplatz Schulhaus Sonnenberg"
  - Fees:
    - "CHF 5 pro Familie, bar vor Ort"
    - "Gratis"
    - "CHF 3 pro Kind für Material"
- [ ] Compile with `compilemessages`. Check that the .po has 0 fuzzy entries, 0 untranslated and no "ß".
- [ ] German tests:
  - the WhatsApp text in German starts with `*Eltern-Kind-Turnen*` for the demo session;
  - the poster says "Jetzt anmelden";
  - the confirm email HTML contains "Anmeldung bestätigen" (or whatever the translation of the button label is).
- [ ] README:
  - add `docker exec -it reservation python manage.py demo` to "Try it on your computer", with one sentence on `--remove`;
  - say that posters, QR codes and WhatsApp texts use `SITE_URL`, so it must be the club's real address before anything is printed or shared;
  - a short "Sharing a session" section covering the panel, WhatsApp, poster and QR;
  - one sentence that emails carry the club's colours and logo;
  - fix any README sentence the round made untrue, for example about the language switch.
- [ ] Run the full suite, `makemigrations --check`, size budgets, and confirm no `ß` in `locale/`. Commit: `feat: German for sharing, sample data and emails; docs`.

---

### Task 7: Polish from the previous round's deferred list

These are the minors the look-and-theming round deferred. Each is small; do them in this order, each with a test first.

**Files:** as needed in `signups/views.py`, `signups/static/signups/site.css`, `signups/templates/signups/privacy.html`, `theming/views.py` (favicon letter), `tests/`. Translate any new string into German in this task (same rules as Task 6) and recompile the `.mo`.

1. **Home page queries.** The home page calls `places_left()` per session (one or more queries each). Annotate the confirmed headcount in the home queryset so the page uses a fixed number of queries whatever the number of sessions. Test with `django_assert_max_num_queries` for 1 and for 10 sessions (same bound).
2. **Capacity bar and header stripe for pale colours.** The bar fill and the 4 px header stripe use `--accent`; for pale club colours that is about 1.4:1 against the page. Use `--accent-edge` (≥ 3:1 by construction, identical to the accent for most colours). Test: the CSS rules use `var(--accent-edge)`; Playwright screenshot of the home and session page with accent `#f8c8dc`.
3. **Stepper row at 200 % text on a 320 px screen.** At 320 px viewport with 200 % text size (Chromium: set `html{font-size:200%}` via an injected style, or the page zoom), the adults/children stepper row is about 46 px wider than the card. Make the row wrap (label above the control when there is no room) without changing the 390 px layout. Verify with Playwright at 320 px + 200 % text: no element of `.numbers` is wider than its card, and no horizontal scrollbar on the page; screenshot it.
4. **Privacy page preview.** `privacy.html` inherits the home page's link-preview title/description. Give it its own: title "Privacy" + club name; description one sentence ("What {club} stores when you sign up, and for how long."). Test both meta tags.
5. **Favicon letter.** The favicon letter is `club_name[0].upper()`; for "ß" that is "SS". Use the first character of the upper-cased first letter. Test with a club named "ßeta" → one letter.
6. **Test hygiene.** (a) `test_no_external_urls` (find it with grep) reads every static file as UTF-8; skip binary suffixes (`.png`, `.ico`, `.woff2`, `.jpg`, `.webp`) explicitly. (b) Add a test that every icon in `signups/templates/signups/icons/` has `aria-hidden="true"` and `focusable="false"`. (c) Calendar tests: a pure-ASCII 200-character title folds into lines ≤ 75 octets with a leading space on continuations; a place containing `;`, `,`, `\` and a newline is escaped in `LOCATION`; `DTSTAMP` is `YYYYMMDDTHHMMSSZ`.

- [ ] One commit per item or two; the subject says what changed for the person using it (`fix: home page stays fast with many sessions`, etc.).
- [ ] Full suite, budgets, `makemigrations --check`, `.po` without fuzzy/untranslated/ß.
