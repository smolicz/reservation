# Round 18: the programme — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

Family clubs hang a list of their coming events on the school, kindergarten
or village notice board and put the same list in the parents' newsletter.
The app prints a poster per session (round 2, round 14), but it has no list:
an organiser who wants "our programme until February" retypes the dates in a
word processor, and the copy goes stale the moment a session moves.

Research:
- For parent associations, the website and the printed flyer are by far the
  channels used most
  ([Kanton Aargau, Toolbox Kommunikation](https://www.ag.ch/media/kanton-aargau/dgs/dokumente/gesellschaft/familie-gleichstellung/toolbox-kommunikation.pdf)).
- Dates must be scannable: one consistent format with weekday, date and time
  ([Piktochart](https://piktochart.com/blog/event-flyers-tips/)).
- A sheet on a crowded board needs a heading readable from a distance; the
  detail is for reading up close
  ([Venngage](https://venngage.com/blog/how-to-design-a-flyer/)).
- Little clutter, at most two typefaces, one clear call to action
  ([Northwestern brand guide](https://northwestern.edu/brand/applying-the-brand/signage-environmental-branding/flyers.html),
  [Hagerstown CC](https://www.hagerstowncc.edu/sites/default/files/new_documents/creating-effective-event-flyers-tips.pdf)).

## 2. What organisers see

**Entry points.** On the admin start page, the "Coming up" panel gets a
link **Print programme** under its list. The session list (changelist) gets
the same link as an object tool beside "Add session".

**The programme page** is stand-alone, like the poster: a toolbar, then an
A4 sheet as a preview of the paper.

- Toolbar: "Back to the start page"; the period as three links,
  **1 month · 3 months · 6 months** (the chosen one marked with
  `aria-current="page"`); **Print**.
- The sheet:
  - the club's header bar (logo or club name), exactly as on the poster;
  - the heading **Programme** and under it the period, e.g.
    "December 2026 – February 2027";
  - the sessions grouped under month headings ("January 2027"), one row
    each: a date block (weekday abbreviation over the day number), then the
    title in bold, then "14:00–16:30 · Turnhalle Schulhaus Sonnenberg" and
    the fee when there is one. An example session carries "Example";
  - at the foot, one QR code beside **All sessions and sign-up** and the
    home page's address, and the club name.
- With no sessions in the period the sheet says "No sessions in this
  period." and still prints the header and the QR code.

## 3. Rulings

- **Ruling 163 — who and where.** Organisers with `signups.view_session` or
  `signups.change_session` (the poster's rule, `poster._session_for`).
  Admin URL `/admin/signups/session/programme/`, name
  `admin:signups_session_programme`, GET only. Others get 403; anonymous
  users the admin login.
- **Ruling 164 — the period.** `?months=1|3|6`, default 3; any other value
  means 3. The period runs from today (local date) to the last day of the
  month `months − 1` months after the current one: on 16 December, "3
  months" is 16 December to 28 February. Listed: sessions not cancelled
  whose local start date lies in the period, ordered by start; a session
  running now or later today is listed. Example sessions are listed and
  marked (the first-steps card removes them; the home page shows them too).
- **Ruling 165 — what a row says.** Date block, title, time range and
  place, and the fee when set. No places left, no waiting list, no
  descriptions, no pictures: a printed sheet hangs for weeks, and numbers
  would be wrong by the next day. The title is clamped to 2 lines, the place
  and the fee to 1 line each. A session that ends on a later day shows the
  end with its weekday: "14:00 – Sun 11:00".
- **Ruling 166 — one page when it can.** The view picks a density from the
  number of rows: up to 10 rows `roomy`, up to 18 `compact`, more `tight`
  (a class on the sheet; smaller type and padding). The builder measures in
  Chrome that 10 roomy rows, 18 compact rows and 26 tight rows, each with
  three month headings, fit one A4 page with the header and the foot. Beyond
  that the list flows onto further pages: a row never splits
  (`break-inside: avoid`), a month heading never ends a page
  (`break-after: avoid`), and the foot with the QR code comes after the last
  row.
- **Ruling 167 — one QR code, to the home page.** The home page lists every
  session and leads to the sign-up, so one code serves the whole sheet. The
  code is `settings.SITE_URL + "/"`, drawn with `signups.qr.qr_svg`, the
  visible code 28 mm wide (read up close, unlike the poster's 5–8 cm); the
  address is printed beside it without the scheme.
- **Ruling 168 — language and look.** The installation's language, as the
  poster (`LANGUAGE_CODE`, `<html lang>`), whatever the organiser's
  browser. The club's light palette, font and corners (`theme.css_for_mode
  ("light")`); stand-alone CSS like the poster, nothing from `site.css`.
  From 53rem the on-screen sheet is the printed page (Ruling 159): 296 mm
  high with 15 mm padding, clipping; narrower screens grow with the content.
  Print: `@page { size: A4; margin: 15mm }`, toolbar hidden.
- **Ruling 169 — dates.** Month headings `F Y` ("Januar 2027"); the date
  block `D` (abbreviated weekday) over `j` (day); times `H:i`. All in the
  club's time zone.
- **Ruling 170 — names.** The page title is "Programme – <club name>"; the
  sheet's `<main>` has the heading; month headings are `h2`; each row is an
  `<li>` in a list per month, its title an `h3` (screen readers can jump
  from session to session).

## 4. Translations (German)

| English | German |
|---|---|
| Print programme | Programm drucken |
| Programme | Programm |
| Programme – %(club)s | Programm – %(club)s |
| Back to the start page | Zurück zur Startseite |
| Period | Zeitraum |
| 1 month | 1 Monat |
| %(n)s months (plural) | %(n)s Monate |
| All sessions and sign-up | Alle Anlässe und Anmeldung |
| No sessions in this period. | In diesem Zeitraum sind keine Anlässe geplant. |

Reused: "Print", "Example", "Programme" contexts as needed.

## 5. Tests (high level)

- Permissions: anonymous → login redirect; staff without session
  permission → 403; view or change permission → 200; POST → 405.
- Period: default 3 months; `months=1` and `6`; junk values; the last day of
  the month; a session at 23:30 local on the last day is in, one at 00:30 the
  day after is out; a session running now is in; cancelled sessions are out;
  examples are in and marked.
- Grouping: month headings in order, rows in order; density class by count
  (10 → roomy, 11 → compact, 19 → tight).
- Content: escaped title and place; fee only when set; a session ending on a
  later day shows its weekday; the QR SVG encodes exactly the home URL; the
  address without the scheme; empty period text.
- Language: German page under an English browser when `LANGUAGE_CODE` is
  "de"; `lang="de"`.
- Entry points: the link in "Coming up" and in the changelist object tools,
  for users who may open the page only.
- CSS pins: `@page`, the shared print and wide-screen block, the
  `break-inside` / `break-after` rules.
- German strings (RED with the old catalogue, then green).

## 6. Out of scope

A picture on the programme; a server-side PDF; landscape; choosing single
sessions; sharing the programme as an image (a later round may).

## 8. Builder check amendments (binding; they win over earlier sections)

**8.1 View, URL, permission.** New module `signups/programme.py` with `programme_view(request)`. In `SessionAdmin.get_urls` (signups/admin.py) import it and add, in the list that precedes `+ super().get_urls()` (so the admin's `<path:object_id>/` catch-all cannot win; no `<int:pk>` route clashes), next to `penalties/`: `path("programme/", self.admin_site.admin_view(require_safe(programme_view)), name="signups_session_programme")` (GET/HEAD; POST gives 405). `admin_view` is outermost, so anonymous users get the login redirect first, even for POST. In poster.py split the rule out as `def may_see_sessions(user) -> bool` (view or change permission); `_session_for` calls it, behaviour unchanged. `programme_view` raises `PermissionDenied` when it is false. Render inside `translation.override(settings.LANGUAGE_CODE)` and set `Content-Language`, exactly as `poster_view`.

**8.2 Period (replaces the wording of Ruling 164 where it differs).**
- `months = {"1": 1, "3": 3, "6": 6}.get(request.GET.get("months"), 3)` (no `int()`, so junk cannot raise).
- `today = timezone.localdate()`; `n = today.year * 12 + today.month - 1 + months`; `y, m = divmod(n, 12)`; `end = make_aware(datetime.combine(date(y, m + 1, 1), time.min))`. This is the exclusive end (first day of the month after the last month); it is correct at year ends (December + 3 gives 1 March, +6 gives 1 July) and short months (28 February 2027 needs no day arithmetic).  The heading shows "Dezember 2026 – Februar 2027" with `date:"F Y"` on the first day of the first and last month, and only one month when both are the same (`months=1`).
- Queryset (one query, no joins, no annotations, no picture table): `Session.objects.filter(cancelled_at__isnull=True, ends_at__gte=timezone.now(), starts_at__lt=end).only("title","place","starts_at","ends_at","fee_text","is_example").order_by("starts_at","pk")`. This follows the home page and the "Coming up" panel (`ends_at__gte=now`): a session running now is in, one that ended earlier today is out, and a multi-day camp that began yesterday is still listed (under its start month). Ruling 164's "local start date in the period" is read this way; the lower bound is `now`, not midnight. Test: 23:30 on the last day is in, 00:30 the day after is out.
- Group in Python with `itertools.groupby` on `(local.year, local.month)` of `timezone.localtime(starts_at)`, giving `groups = [(date(y, m, 1), [sessions])]`; no `regroup`. Test the query count with 30 sessions.

**8.3 Template `signups/templates/admin/signups/programme.html`.** Stand-alone, like poster.html. Do NOT touch poster.html or extract includes from it: tests/test_poster.py reads its raw text (stamp colour, `max-height: calc(8cm * var(--qr-ratio))`, no `http://`). Copy the reset, `.vh`, `.toolbar`, `.bar`/`.logo`, `.foot` rules and the `@page`/print block, and add the programme's own tests for `@page { size: A4; margin: 15mm }`, no `http(s)://`, and `--qr-ratio`.
- Do not reuse `signups/_date_tile.html` (6.25 rem, month line, hidden long date). Use a new inline block: `<time datetime="{{ s.starts_at|date:'c' }}" class="dt"><span class="vh">{{ s.starts_at|date:"l" }}, {{ s.starts_at|date:"DATE_FORMAT" }}</span><span class="wd" aria-hidden="true">{{ s.starts_at|date:"D" }}</span><span class="day" aria-hidden="true">{{ s.starts_at|date:"j" }}</span></time>`. Box 13 mm wide, `2px solid var(--accent-edge)` border, weekday .6875rem, day 1.25rem.
- Structure: `nav.toolbar` (aria-label "Programme"; back link `{% url 'admin:index' %}`; `<span id="period-label" class="vh">Period</span>`-labelled group of three links `?months=1|3|6`, current one `aria-current="page"`; the Print button with `data-print hidden` and the same script). `<main class="sheet">`: `header.bar` (copy of the poster's), `h1` Programme, `<p class="period">`, per month `<section aria-labelledby>` with `h2` and `<ul>`, each `<li>` a grid (date | text) with `h3` title and a `<p class="meta">` ("14:00–16:30 · place · fee"; end on another local day: `{{ s.ends_at|date:"D H:i" }}`, i.e. "14:00 – Sa 11:00"). Empty period: `<p class="empty">` instead of the sections. `footer.foot` last.
- Because Chrome fragments a flex column unreliably, `.sheet` is `display: block` here (not the poster's flex column), and the poster's `overflow: hidden` / fixed height must not be copied: print `.sheet { height: auto; padding: 0; box-shadow: none }`; from 53rem on screen `.sheet { min-height: 296mm; padding: 15mm }` (the preview grows, with no clipping, on a multi-page list).
- Breaks: `li, .foot { break-inside: avoid }`, `h2 { break-after: avoid }`, `h3` clamp 2 lines, `.meta` clamp 1 line (`display: -webkit-box; -webkit-line-clamp`, as the poster's `@media print, (min-width: 40.01rem)` block).
- Foot: flex row, gap 6 mm, `margin-top: 6mm; padding-top: 4mm; border-top: 1px solid var(--border)`. `.qr-box { flex: none; width: calc(28mm * var(--qr-ratio)); height: calc(28mm * var(--qr-ratio)); margin: calc(-28mm * (var(--qr-ratio) - 1) / 2) }` (the white quiet zone must not add to the visible spacing); `.qr { width: 100%; height: 100%; display: block }`. Context: `qr = qr_svg(home)`, `qr_ratio = f"{(qr_modules(home) + 2*QUIET_ZONE)/qr_modules(home):.4f}"` (the poster's formula), `home = settings.SITE_URL + "/"`; inline `style="--qr-ratio:..."` on `.qr-box`, `role="img"` with an aria-label ("QR code: link to the home page", new msgid). Printed address: `settings.SITE_URL.split("://", 1)[-1]` (no trailing slash). The QR also shows for an empty period.
- `<title>`: `{% blocktranslate with club=theme.club_name %}Programme – {{ club }}{% endblocktranslate %}`.
- Context: `theme`, `theme_css = theme.css_for_mode("light")`, `groups`, `density`, `months`, `period_start`, `period_end`, `qr`, `qr_ratio`, `home_address`.

**8.4 Density and how many rows fit.** Content box is 267 mm. Fixed parts: bar 16 + h1 block about 22 + period 7 = about 45 mm; foot (28 mm code x ratio about 1.3 = 36 mm, plus margins) about 48 mm; three month headings about 36 mm. That leaves roughly 138 mm for rows. Ruling 166's 10 / 18 / 26 do not fit (13.8 / 7.7 / 5.3 mm per row, and a 2-line title alone is 12 mm). Binding replacement: constants `ROOMY_MAX = 8`, `COMPACT_MAX = 14` in programme.py (tests import them; boundaries 8/9 and 14/15), so up to 8 `roomy`, up to 14 `compact`, more `tight`. Start values: roomy: title 1.125rem, meta .9375rem, row pitch 16 mm (title 2 lines allowed); compact: title 1rem, meta .8125rem, pitch 9.5 mm; tight: title/meta on one line (`.tight h3, .tight .meta { display: inline }` or grid columns), .8125rem, pitch 6 mm, hides nothing but the fee after the place. The builder measures in Chrome and tunes the numbers; the promise is one page for rows with one-line titles and up to three months, and clean flow onto further pages otherwise.

**8.5 Entry points.**
- `signups/templates/admin/signups/_coming_up.html`: insert, between the closing `{% endif %}` of the list/empty branch and `<p class="cu-feed">`, `<p class="cu-print"><a href="{% url 'admin:signups_session_programme' %}">{% translate "Print programme" %}</a></p>` (shown also when the panel is empty; the panel already exists only for users with view or change permission, so no extra check). Add `.coming-up .cu-print{padding:.6rem .75rem;margin:0;border-top:1px solid var(--hairline-color)}` to the style block of `theming/templates/admin/index.html`.
- `signups/templates/admin/signups/session/change_list.html`: in `block object-tools-items` add `<li><a href="{% url 'admin:signups_session_programme' %}">{% translate "Print programme" %}</a></li>` before the penalties item. The changelist is already reachable only with view or change permission, so no `{% if perms %}`.
- Existing tests: test_coming_up's row-link regex (Share/Poster/Attendance list only) and its order test are unaffected; run test_penalties.py (reads the changelist body) to confirm.

**8.6 Translations (locale/de/LC_MESSAGES/django.po, plural forms nplurals=2).** Already present: "Print" (Drucken), "Example" (Beispiel), "Coming up", "To the home page" (Zur Startseite). Not present, to add: "Programme", "Print programme", "Programme – %(club)s", "Back to the start page" (do not reuse "To the home page"), "Period", "All sessions and sign-up", "No sessions in this period.", the QR aria-label. Replace the table's "1 month" / "%(n)s months" by one plural pair used for all three links: `{% blocktranslate count n=months_option %}{{ n }} month{% plural %}{{ n }} months{% endblocktranslate %}` (msgid "%(n)s month" / "%(n)s months"; German "%(n)s Monat" / "%(n)s Monate"). No collision of "Programme – %(club)s" with other msgids. Recompile the catalogue.

**8.7 Risks and corrections.**
- Ruling 166's row counts (8.4) and `.sheet` height/clipping (8.3) were wrong as written.
- Ruling 164's "local start date" vs "running now": resolved in 8.2; the spec's Ruling 165 "Sun 11:00" is `date:"D H:i"` (German "So 11:00").
- Month names: `F Y` is language-dependent, so the view must render inside the language override (8.1); tests under `HTTP_ACCEPT_LANGUAGE="en"` with `LANGUAGE_CODE="de"` must still see "Januar".
- Test escaping with `<b>` in title, place, fee and club name.

## 9. Final review fixes (binding)

The final review at 972cd1d found that long titles push the details off the
line. These rulings settle it and the smaller points.

- **Ruling 229 — the time is never cut.** In every density the time (and in
  tight rows the place) stays readable whatever the title's length. In tight
  rows the title shrinks with its own ellipsis and keeps at least about
  45 % of the line; the time is never shortened; the place is cut last, with
  its own ellipsis. The test that pinned the old behaviour is rewritten.
- **Ruling 230 — a stay over several days shows its end day.** When a
  session ends on another day than it starts, the end shows weekday and day
  number ("Sa 2. · 14:00 – Sa 9. 11:00" style; German short weekday, day
  number with a full stop).
- **Ruling 231 — running sessions under the first month.** A session that
  started before the period and is still running is listed under the
  period's first month; its date badge then shows day and month (e.g.
  "28.11.") so it does not read as a date in that month.
- **Ruling 232 — long titles count.** The density rule counts a title over
  70 characters as one and a half rows and each month heading after the
  first as half a row, so a sheet that would spill a lone row or the foot
  onto page 2 steps down a density instead. Measured in Chrome.
- **Ruling 233 — the fee stays.** In roomy and compact rows the place and the
  fee are each cut to one line on their own (Ruling 165); a long place no
  longer hides the fee.
- **Ruling 234 — the back link.** German "Zurück zur Übersicht" (the admin
  start page), so "Startseite" means only the public home page.
- Deferred: printing a chosen calendar month ("January only").

## 10. After the fixes (binding)

The fixes left two cases where the last page is poor: about 25–33 tight
rows put the QR foot alone on page 2, and titles in capitals wrap although
they count as short.

- **Ruling 246 — the QR code goes first on long sheets.** When the rows do
  not fit one page in tight rows, the QR block (code, "All sessions and
  sign-up", the address, the club name) moves to the top, below the period
  line, a little smaller. The rows then simply continue on page 2, and no
  page holds the foot alone. Sheets that fit on one page keep the foot at
  the bottom.
- **Ruling 247 — width, not letters.** The long-title rule estimates a
  title's width: capitals and wide letters count more than narrow ones, so
  "FAMILIEN-WALDTAG MIT ZNÜNI" counts as long as it prints.
