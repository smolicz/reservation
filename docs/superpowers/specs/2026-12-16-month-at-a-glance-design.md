# Round 53: a month at a glance

The families' side, switched on by the organiser. The home page lists the coming
sessions one below the other. That is the best way to read and sign up, but it hides
the shape of the month. A parent planning the holidays asks "which Saturdays are taken?",
and can answer only by scrolling the whole list.

This round adds an optional **month overview** above the list: a small calendar for each
month that has coming sessions. The days with a session are marked and lead to that
session in the list.

## 1. Why

- **Calendars and lists answer different questions.** Event-calendar makers agree on the
  split:
  - a grid shows the shape of a week or a month;
  - a list gets to the details (when, where, sign up) without an extra tap.

  Many sites therefore offer both.
- **The grid's known problem is the phone.** Titles do not fit in a seventh of 390 px.
  The usual advice is to fall back to the list on phones. This design avoids the problem
  instead:
  - the cells hold only the day's number and a dot for each session;
  - the list below holds the words.

  A 7-column grid of numbers fits a phone: 358 px / 7 ≈ 51 px per cell, above the
  44 px target.
- **It is a choice, not a default.** A club with three sessions a month gains little;
  a club with twenty gains much. The organiser decides in the editor's «Startseite»
  section, next to the layout.

## 2. Rulings

- **Ruling 900 — the setting.**
  - `Appearance.month_overview`: a `BooleanField`, default off, label «Monatsübersicht
    zeigen». It sits in the «Startseite» section after `layout`. Help: «Über der Liste
    ein kleiner Kalender für jeden Monat mit Anlässen. Ein Tag mit Anlass führt zu ihm.»
  - It is **not** part of `LOOK`:
    - saved styles, earlier looks, planned looks (round 51) and look codes (round 52) do
      not carry it;
    - it is a page setting, like the notice.
  - Migration `theming` 0022, after round 51's 0021.
  - `Theme.month_overview` carries it to the templates.
- **Ruling 901 — which months, which sessions.**
  - Exactly the sessions the list shows, after the category filter. The overview is
    drawn from the same list, never queried separately, so the two always agree.
  - One calendar per month that holds at least one of those sessions, in order, at
    most **three**. Months beyond the third are left out; the list still shows them.
  - With no sessions, no overview.
- **Ruling 902 — the calendar.**
  - A `<table class="month">` per month:
    - its `<caption>` is the month and year in the club's language («Dezember 2026»,
      `date:"F Y"`);
    - a header row holds the weekday abbreviations, **Monday first**, as is usual in
      Switzerland. They come from Django's date names, and each has an `<abbr>` with
      the full name.
    - Weeks are rows, and days outside the month are empty cells.
  - **A day with sessions:**
    - its number is a link to the first of its sessions in the list (`#s-<public_id>`,
      an `id` added to each row of the list);
    - below the number, one dot per session, at most three. Each dot is in its
      session's category colour (round 35), or the club colour without a category;
    - the link's accessible name is the full date and the titles: «Donnerstag,
      17. Dezember: Waldnachmittag mit Feuerstelle, Laternen basteln».
  - **Today** has a ring in the club colour and `aria-current="date"`.
  - **Past days** of the current month are drawn quieter. They hold no link, because
    the list shows no past sessions.
  - **A cancelled session** is never in the list (round 45), so it is never in the
    overview.
- **Ruling 903 — the size of a day.**
  - Each cell is square-ish: at least 44 × 44 px at 390 px.
  - Links fill their cell, so the whole cell is the target.
  - The grid takes the content width (`table-layout: fixed`).
  - At 1280 px the calendars sit side by side, up to three in a row, each at least
    15rem wide (a wrapping flex row).
- **Ruling 904 — where on the page.**
  - Below the filter row and the spotlight, above the first month of the list. It
    belongs to the list.
  - It has a heading `<h2 class="visually-hidden">` «Monatsübersicht», so a screen
    reader user can skip it by headings.
- **Ruling 905 — following a link.**
  - The target row gets `scroll-margin-top` so it is not under the sticky header, if
    there is one. Check this.
  - With motion on (round 42), a row reached by a link is shown at once, not faded in.
    The scroll-driven fade keys on the view, and a jump lands the row in view; check
    that it is not left faint, as Ruling 650 warned.
  - `:target` gives the row a short outline in the club colour, so the eye finds it.
- **Ruling 906 — the look.**
  - New `signups/static/signups/month.css`, at most 1800 bytes, loaded only when the
    overview is shown, as `cards.css` is.
  - It uses the theme's custom properties only: colours, radius and font. So every
    look, dark mode, larger text, the second colour and the card styles all apply.
  - The calendar sits in a `card` box like the other home-page boxes, with the card
    style of round 41.
  - In print, the overview is hidden. The programme (round 18) is the printed form.
- **Ruling 907 — the editor's preview.** The home preview in the editor shows the
  overview when the box is ticked, as it shows the layout. The preview's sample sessions
  produce at least one marked day.
- **Ruling 908 — speed.**
  - No extra query: the overview is built in Python from the list's sessions.
  - Weeks come from `calendar.Calendar(firstweekday=0).monthdatescalendar`.
  - The home page's pinned query count stays the same with the overview on.
- **Ruling 909 — tests (minimum).**
  - **The months:**
    - one, two, three, and four (only three shown);
    - with a category filter, only that category's days;
    - with no sessions, nothing.
  - **The days:**
    - the links and their names (German and English);
    - the dots: one, three, and five (three shown);
    - the dot colours, from the category and from the club colour;
    - today's `aria-current`;
    - past days unlinked;
    - Monday first;
    - a month starting on a Sunday and one ending on a Monday.
  - **The page:**
    - the `id` on each row;
    - `month.css` only when on;
    - the same query count with the overview on and off;
    - the setting's place in the editor;
    - not in `LOOK`: saving a style does not carry it.
  - **Golden pages** that change only by the new row `id`s are re-taken with a diff
    that shows just that.
- **Ruling 910 — the browser check.**
  - At 390 px and 1280 px, light and dark, list and cards layouts, and with larger
    text: the cells are at least 44 px and nothing scrolls sideways.
  - A tap on a day lands on its session, not under anything, and not faint with motion
    on.
  - Axe on the home page.
- **Ruling 911 — not in this round.**
  - A day view or a week view.
  - Arrows to move between months.
  - Showing past sessions.
  - The overview on the session page.

## 3. Words

| English | German |
|---|---|
| Show a month overview | «Monatsübersicht zeigen» |
| Above the list, a small calendar for each month with sessions. A day with a session leads to it. | «Über der Liste ein kleiner Kalender für jeden Monat mit Anlässen. Ein Tag mit Anlass führt zu ihm.» |
| Month overview | «Monatsübersicht» |
| %(date)s: %(titles)s | «%(date)s: %(titles)s» |

The weekday and month names come from Django's catalogue. The main session adds the
German after landing and proves it red first.
