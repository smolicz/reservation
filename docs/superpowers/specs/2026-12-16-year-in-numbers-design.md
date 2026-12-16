# Round 21: the year in numbers — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

Every Swiss club reports to its members once a year at the general meeting
(Generalversammlung): the board's annual report says how many events took
place and how many families came. Organisers collect these numbers by hand
from old lists. The app knows them: sessions, cancellations, confirmed
sign-ups with adults and children, no-shows and late cancellations.

## 2. What organisers see

A page **Year in numbers** in the admin, linked from the start page's
"Coming up" panel (beside "Print programme") and from the session list.

- A year switcher (the years that have sessions, newest first; by default
  the current year, and in January the year just ended — Ruling 186).
- Four big figures: **sessions held**, **families** (distinct parties),
  **children**, **adults** (people who came: confirmed sign-ups minus
  no-shows).
- A bar chart **People per month**: one bar per month (children and adults
  stacked), the value written at the bar's end.
- **Best attended**: the five sessions with the most people, with date and
  "18 of 20 places" where a maximum was set.
- Small print: cancelled sessions, late cancellations, no-shows, the share
  of places taken (over sessions with a maximum).
- **Print** (A4, light) and **Download as CSV** (one row per held session:
  date, title, place, families, adults, children, no-shows, maximum).

## 3. Rulings

- **Ruling 184 — who and where.** Organisers with view or change permission
  on sessions (the poster's rule). Admin URL `/admin/signups/session/year/`
  (`?year=2026`), name `admin:signups_session_year`, GET only.
- **Ruling 185 — what counts.** *Held*: not cancelled, not an example,
  ended before now, starting in the year (club time zone). *People*: sum of
  adults and children of confirmed sign-ups that are not no-shows.
  *Families*: distinct parties over the year — the lower-cased email, or
  for a sign-up without email (entered by an organiser) the trimmed,
  lower-cased name. *Cancelled sessions*: sessions in the year with
  `cancelled_at` set (examples excluded). Sessions still to come in the
  current year are not counted, and a line says "Up to today; 4 more
  sessions are planned this year."
- **Ruling 186 — which year.** `?year=` accepts a year that has at least one
  non-example session; anything else means the default: the current year,
  except in January, when the previous year is the default if it has
  sessions (the general meeting reports the year that just ended).
- **Ruling 187 — the chart.** Plain HTML and CSS, no script and no chart
  library: a list of months, each a bar whose width is its share of the
  largest month, children and adults as two segments in two tints of the
  club colour (the darker for children), with the number at the end and a
  visually hidden sentence per month ("March: 42 people, 30 children and 12
  adults"). Months without sessions show "–". Colours meet 3:1 against the
  card and the segments differ in lightness, not only hue; a legend names
  both. The figures are also in the CSV.
- **Ruling 188 — privacy.** Only totals on the page; no names or emails.
  The CSV has one row per session, no person data.
- **Ruling 189 — print.** The page prints on one A4 page: the admin's
  header, sidebar and buttons are hidden in print, the year and the club
  name form the heading. The organiser can paste the printout or the numbers
  into the annual report.
- **Ruling 190 — speed.** Two or three aggregate queries for the year
  (sessions with annotated sums; distinct families; per-month sums),
  independent of the number of sign-ups.

## 4. Translations (German)

| English | German |
|---|---|
| Year in numbers | Jahr in Zahlen |
| Sessions held | Durchgeführte Anlässe |
| Families | Familien |
| Children | Kinder |
| Adults | Erwachsene |
| People per month | Personen pro Monat |
| Best attended | Am besten besucht |
| %(taken)s of %(max)s places | %(taken)s von %(max)s Plätzen |
| Cancelled sessions | Abgesagte Anlässe |
| Late cancellations | Späte Abmeldungen |
| No-shows | Nicht erschienen |
| Places taken | Belegte Plätze |
| Up to today; %(n)s more session is planned this year. (plural) | Bis heute; dieses Jahr ist noch %(n)s weiterer Anlass geplant. / … sind noch %(n)s weitere Anlässe geplant. |
| %(month)s: %(people)s people, %(children)s children and %(adults)s adults | %(month)s: %(people)s Personen, %(children)s Kinder und %(adults)s Erwachsene |

(Existing msgids reused where they exist: "Print", "Download as CSV",
"Year".)

## 5. Tests (high level)

- Counting: held vs cancelled vs example vs future; no-shows subtracted;
  pending, waiting and deregistered sign-ups not counted; families by email
  (case-insensitive) and by name for manual sign-ups; a session at 23:30 on
  31 December local time counts for that year.
- Year choice: default rules (January), junk values, a year without
  sessions.
- Chart: widths proportional, the largest month at 100 %, empty months,
  hidden sentences, legend.
- Best attended: order, ties by date, "of N places" only with a maximum.
- CSV: header, one row per held session, no person data, content type and
  file name.
- Permissions (403, login redirect), query count independent of sign-ups.
- German strings (RED, then green).

## 6. Out of scope

Comparisons between years, charts per session, exports to Excel formats,
numbers for single families.

## 8. Builder check amendments (binding; they win over earlier sections)

**8.1 View, URL, permission.** New `signups/year.py` with `year_view`. In `SessionAdmin.get_urls`, right after `penalties/` and before any `<int:pk>` route (the admin's `<path:object_id>/` catch-all comes last): `path("year/", self.admin_site.admin_view(require_safe(year_view)), name="signups_session_year")` (GET/HEAD; POST gives 405; anonymous users are redirected to login). Put the import last in the import block. Permission: `may_see_sessions(user)` in `signups/poster.py` (view or change; round 18 extracts it too, so whichever lands first creates it and `_session_for` calls it); else `PermissionDenied`. No language override (an admin page, unlike the poster).

**8.2 Year rule.** `tz = timezone.get_current_timezone()`, `today = timezone.localdate()`. `years = Session.objects.filter(is_example=False).annotate(y=ExtractYear("starts_at", tzinfo=tz)).values_list("y", flat=True).distinct().order_by("-y")` (the explicit `order_by` is needed: Meta ordering would break DISTINCT). Default: `today.year - 1` if `today.month == 1` and it is in `years`, else `today.year` (empty state if no sessions). `?year=` counts only if `isdigit()` and in `years`; otherwise default (never 404 or ValueError). Bounds: `make_aware(datetime(y,1,1), tz)` to `make_aware(datetime(y+1,1,1), tz)`, `starts_at__gte/__lt` (not `__year`). A session belongs to its start year; 23:30 on 31 December is in that year.

**8.3 Definitions and queries (4, constant).** `HELD = Q(cancelled_at__isnull=True, is_example=False, starts_at__gte=start, starts_at__lt=end, ends_at__lte=now)`. Party key: `Case(When(email="", then=Concat(Value("n:"), Lower(Trim("name")))), default=Concat(Value("e:"), Lower("email")))` (Lower on email too: `.update()` skips `save()`; prefixes avoid a name colliding with an address). `came = Q(signups__status="confirmed", signups__no_show=False)`.
1. `years` (8.2).
2. Rows: `Session.objects.filter(HELD).annotate(adults=Coalesce(Sum("signups__adults", filter=came),0), children=…, families=Count(party, distinct=True, filter=came), no_shows=Count("signups", filter=Q(signups__status="confirmed", signups__no_show=True)), late=Count("signups", filter=Q(signups__status="cancelled", signups__late_cancel=True))).only("title","place","starts_at","max_people").order_by("starts_at","pk")`. One join, so sums are not inflated.
3. Year families: `Signup.objects.filter(session__in=Session.objects.filter(HELD).values("pk"), status="confirmed", no_show=False).annotate(party=…).aggregate(n=Count("party", distinct=True))` (not the sum of per-session families).
4. Small print: `Session.objects.filter(is_example=False, starts_at__gte=start, starts_at__lt=end).aggregate(cancelled=Count("pk", filter=Q(cancelled_at__isnull=False)), planned=Count("pk", filter=Q(cancelled_at__isnull=True, ends_at__gt=now)))`.

Months, figures, best five and share come from the rows in Python (no `TruncMonth`: no second tz path; a few hundred rows a year); month = `timezone.localtime(starts_at).month`. People = adults + children of confirmed, non-no-show sign-ups. No-shows and late cancellations count sign-ups (as the penalties page does), over held sessions; a `no_show` flag on a pending, waiting or deregistered sign-up is ignored. Best five: sort by `(-people, starts_at)`, people over 0; "N of M places" only with `max_people`. Places taken = sum(people) / sum(max) over held sessions with a maximum, whole percent; line absent when none has a maximum. Test: max query count equal with 2 and 30 sign-ups, page and CSV.

**8.4 Template** `signups/templates/admin/signups/year.html`, extends `admin/base_site.html`; context `{**admin.site.each_context(request), "title": f"{_('Year in numbers')} {year}", "opts": Session._meta, …}`. `{% block breadcrumbs %}` as delete_confirmation.html: Home, app, Sessions (changelist), Year in numbers. Content order: a GET form with a labelled `<select name="year">` and a button (no script); `<p class="yin-club">` (club name, print only); `<dl class="yin-figures">`; chart; best attended `<ol>` (title links to the change page); small print `<ul>`; `<p class="yin-tools">` with the Print button (`hidden`, shown by a small inline script as in poster.html) and `<a class="button" href="?year=Y&format=csv">`. The "Up to today; N more…" line only if `planned > 0`. New footnote: "Families are counted by email address, entries without one by name." Hide text with the admin's `.visually-hidden`.

**8.5 Chart.** `<ol class="yin-chart">`, always 12 `<li>` (empty and future months "–"), grid `3.5rem 1fr 3rem`: month `date:"M"` (aria-hidden); `.yin-track` (aria-hidden; flex, 1.1rem, `var(--darkened-bg)`, 1px `var(--border-color)`) with `.yin-c` then `.yin-a` (2px `var(--body-bg)` between); value in the fixed right column (aligned; replaces "at the bar's end"); a `.visually-hidden` sentence (`date:"F"`; empty month: "%(month)s: no sessions", new msgid). Widths are integers from the view: `a = round(adults/max_month*100)`, `c = round(people/max_month*100) - a`, minimum 1 for a non-zero part, largest month 100. Reason: with German localisation `12.5` renders `12,5`, invalid CSS (else use `unlocalize`). Children are the darker tone in both modes. Legend: two swatches, "Children", "Adults".

**8.6 Colours: not `--primary`.** In light the club's `--primary` is `palette.link`, but in dark Django's `#264b5d` stays: 2.0:1 on `#121212`, 1.7:1 on `#212121`. So compute server-side, `chart_colours(theme)` in `year.py`, against the card (`--body-bg`) and track (`--darkened-bg`): `LB = ADMIN_LIGHT_BACKGROUNDS[:2]` (`#fff`, `#f8f8f8`), `DB = ADMIN_DARK_BACKGROUNDS[:2]` (`#121212`, `#212121`; tests already pin them to Django's CSS). Light: `children = step_until(theme.light.accent, BLACK, LB, 7.0)`; `adults` = the lightest `mix(WHITE, children, 0.02*k)` (k=1..50, stop at first failure) still at least 3:1 on LB. Dark: `adults = step_until(theme.dark.accent, WHITE, DB, 7.0)`; `children` = the darkest `mix(BLACK, adults, 0.02*k)` still at least 3:1 on DB. I ran seven accents (default green, yellow, white, black, red, blue, grey): every segment at least 3.0:1 on both backgrounds in both modes, and the tones differ by at least 2.2:1. Tests assert both for those accents. Emit one `<style>` in `{% block extrastyle %}` after `{{ block.super }}`: `.yin{--yin-a:L;--yin-c:L}`, `@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .yin{D}}`, `html[data-theme="dark"] .yin{D}` (the pattern of `Theme.admin_css`).

**8.7 Print CSS (last in the same style).** `@page{size:A4;margin:15mm}`. `@media print`: `#header,.breadcrumbs,#nav-sidebar,#toggle-nav-sidebar,.skip-to-content-link,#footer,.messagelist,.yin-nav,.yin-tools{display:none!important}`; `.main{display:block}`; `.content{padding:0}`; `html,body{background:#fff!important;color:#000!important}`; on `.yin` force the light set (`--body-bg:#fff;--body-fg:#000;--body-quiet-color:#444;--border-color:#999;--darkened-bg:#f8f8f8;` and the light `--yin-a/-c`); `.yin-seg{-webkit-print-color-adjust:exact;print-color-adjust:exact}` (else bars vanish); `.yin-club{display:block}`; `break-inside:avoid` on blocks. Keep `h1` (printed heading with the club name). Test the raw CSS as test_poster does.

**8.8 CSV.** As `penalties_view`: `text/csv; charset=utf-8`, BOM, `delimiter=";"`, `_safe_cell` (import from `signups.penalties`) on title and place. Header `date;title;place;families;adults;children;no_shows;maximum`; date local `%Y-%m-%d %H:%M`; maximum empty if none; ordered by start; file `year-in-numbers-2026.csv` (resolved year). One `year_data(year)` serves page and CSV; an empty year gives the header only.

**8.9 Entry points (merge with round 18).** `_coming_up.html`: round 18 puts `<p class="cu-print">` before `<p class="cu-feed">`. Add `<p class="cu-year"><a href="{% url 'admin:signups_session_year' %}">{% translate "Year in numbers" %}</a></p>` as the next sibling, same anchor (on conflict keep both, programme first). Style, its own line in `theming/templates/admin/index.html`: `.coming-up .cu-year{padding:.6rem .75rem;margin:0;border-top:1px solid var(--hairline-color)}.coming-up .cu-print+.cu-year{border-top:0;padding-top:0}`. `change_list.html`: the year `<li>` right after the penalties item (round 18's goes before it). No extra checks. Run test_coming_up and test_penalties.

**8.10 Translations.** Present: "Print" (Drucken), "Download as CSV", "Children", "Adults", "Home", "Session", "sessions", "Late cancellations and no-shows". Absent, add: "Year" (Jahr), "Families", "Year in numbers", the rest of the §4 table, the footnote, "%(month)s: no sessions", the select label. Recompile.

**8.11 Risks.** No-show on a non-confirmed sign-up is ignored here but listed on the penalties page, so the two can differ (test it). Families without email: "Müller" and "Familie Müller" count twice, one shared address once; hence the footnote. A session running now is not held; one ending after New Year counts for its start year. Escape titles (test `<b>`).
