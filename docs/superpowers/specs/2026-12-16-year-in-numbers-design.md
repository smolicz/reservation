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
