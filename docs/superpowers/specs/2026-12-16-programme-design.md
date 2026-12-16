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
