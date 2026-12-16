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

## 4. The builder check (Rulings 912–923)

A read-only check against the code. Where these rulings differ from §2 and §3, they win.

- **Ruling 912 — built once, from the rows before the spotlight.**
  - `month_overview(rows, today)` in `signups/month.py` builds the overview in Python
    from the rows after `home_filter` and **before** `pick_spotlight`. When the
    spotlight is the first row, the list drops it, and its day must still lead
    somewhere.
  - Each day links to the first of its sessions in time order:
    - at `#s-<public_id>`, the `<li id>` in `home.html` (never in `_session_row.html`,
      which the session page shares);
    - or the spotlight's card, which then carries the same `id`, when the list leaves
      that session out.
  - `home` and the editor's `home_preview_context` both call it, only when
    `theme.month_overview` is on.
  - The preview shows the same first three sessions as its list. With none, there is
    no overview (Ruling 907's "sample sessions" are not there).
  - The home page's query pin (`test_member_pages.py`, at most 6) holds. A new test
    compares the counts with the box on and off.
- **Ruling 913 — ids only with the overview.**
  - The row and spotlight `id`s are written only when the overview is on. With the box
    off, every page is byte for byte as before, so the four golden pages
    (`test_card_style.py`, `test_motion.py`) keep their hashes.
  - A new test checks that the on page differs from the off page only by:
    - the overview;
    - the `id`s;
    - the stylesheet link.
- **Ruling 914 — the dots.**
  - They reuse `colour_dot` (`.dot`, an inline background from `COLOUR_HEX`). Public
    pages have no CSP that forbids it, and the category labels already do it.
  - A session's dot is its first coloured category in `in_shown_order`. Without one, it
    is `.dot.dot-club`, filled with `var(--accent)` in `month.css`.
  - Dots are `aria-hidden`.
- **Ruling 915 — the setting in the editor, live.**
  - `month_overview` reaches the preview as `logo_alone` does (Ruling 357):
    - the editor script sends `month_overview=1|0`, and a change reloads the preview;
    - `preview_appearance` copies the saved value and applies the parameter when it is
      `0` or `1`.
  - This changes `appearance-admin.js`. Rounds 51 and 52 have landed by then and
    promised not to touch it. Its cap rises from **15400 to 15600**, and its size and
    SHA-256 are re-pinned in `test_card_style.py`, `test_editor_sections.py` and
    `test_theming.py`, each with this ruling's number.
  - **Pins (literals):**
    - `test_editor_sections.py`: `HOME` becomes `["layout", "month_overview"]`, and the
      posted-name order gets `month_overview` after `layout`;
    - `Meta.fields`: `month_overview` after the look fields, so `Meta.fields[:len(LOOK)]
      == LOOK` holds.
  - `Theme.month_overview: bool = False`, after `motion`.
- **Ruling 916 — names that exist.**
  - The table is `month-grid` and the box `month-box`. `.month` already styles the
    list's month headings.
  - The hidden heading uses the public pages' `.vh`, not `visually-hidden`.
- **Ruling 917 — the size of a day, measured.** The box has `padding-inline: .5rem`
  instead of the card's 1.25rem. That gives at least 48 px per cell at 390 px, with
  standard and with larger text; check both.
  - The page column is 34rem in the list layout, so the calendars **stack** there.
  - In the cards layout (64rem) they sit side by side, each at least 15rem.
- **Ruling 918 — the names a screen reader hears.**
  - **Weekday headers:**
    `<th scope="col"><span aria-hidden="true">Mo</span><span class="vh">Montag</span></th>`,
    from `date:"D"` and `date:"l"` of a fixed Monday week. Django's German gives
    «Mo … So».
  - **A day's link:**
    - its text is the visible number followed by a `.vh` text («Donnerstag,
      17. Dezember: Waldnachmittag mit Feuerstelle; Laternen basteln»);
    - the date is `l` plus `MONTH_DAY_FORMAT` («December 17» in English);
    - titles are joined by «; », because a title can hold a comma.

    So the visible number is part of the name (WCAG 2.5.3).
  - `aria-current="date"` goes on today's link, or on its number when there is no link.
  - Past days use `--muted`, never opacity, to keep contrast.
- **Ruling 919 — a running session keeps its day.** The list keeps a session that is
  under way, even one that started yesterday. A day links whenever the list holds a
  session that starts on it. "Quieter" applies only to days before today with none.
  - Dates are local: `timezone.localtime(starts_at).date()` and
    `timezone.localdate()`.
- **Ruling 920 — motion needs nothing.**
  - Ruling 650 concerns tools that do not scroll. For a jump, Ruling 648 applies: a row
    scrolled to the top is past its entry range and fully shown.
  - No motion rule is added. `scroll-margin-top: 1rem` gives breathing room; there is
    no sticky header.
  - The browser check confirms opacity 1 after a jump with fade and with rise.
  - The `:target` outline has an `outline-offset` and the card's radius.
- **Ruling 921 — print and caps.**
  - `site.css` has 86 bytes left, so nothing is added to it.
  - `month.css` has its own `@media print { .month-box { display: none } }`. It is
    linked in `home.html`'s `scripts` block before the motion sheet, which stays
    last (Ruling 642).
- **Ruling 922 — cut months are said.** When the three-month limit leaves months out,
  the last calendar is followed by a quiet line: «Weitere Monate finden Sie in der Liste
  unten.» ("More months are in the list below.").
  - Tests cover:
    - a category filter gives its own months;
    - a chosen category with no sessions gives no overview;
    - an unknown `?category=` gives all.
  - A page whose only session is the spotlight still shows the overview.
- **Ruling 923 — the words, corrected.**
  - «%(date)s: %(titles)s» stays.
  - The new sentence of Ruling 922 is added.
  - The weekday and month names are Django's.

## 5. What was built (Rulings 924a–924j)

- **Where it is:**
  - `Appearance.month_overview` (migration `theming` 0022), in «Startseite» after the
    layout and in `Meta.fields` right after the look; `Theme.month_overview` after
    `motion`.
  - `signups/month.py` builds the overview (`month_overview(rows, today)`); the home
    view and the editor's `home_preview_context` call it before `pick_spotlight`.
  - `signups/templates/signups/_month_overview.html` draws it; the dots come from the
    `day_dot` tag beside `category_dot`.
  - `signups/static/signups/month.css` is 1778 of 1800 bytes. `site.css` is unchanged.
  - `appearance-admin.js` is 15564 of 15600 bytes.
- **The browser check (Ruling 910)** passed on a check server, 123 checks:
  - At 390 and 1280 px, list and picture cards, standard and larger text, light and
    dark: every day is at least 44 px wide and high, nothing scrolls sideways, the
    calendars stack in the list layout and at 390 px, and sit three in a row with
    picture cards at 1280 px. Axe found nothing in any of the 16.
  - A tap on each marked day lands on its row, or on the spotlight's card, with
    opacity 1, the outline drawn and the row in view, with **Fade in** and with
    **Rise**, in both layouts.
  - Chromium names a day's link «19 Samstag, 19. Dezember: Eltern-Kind-Turnen».
  - In print the box is not shown. With forced colours, today keeps its ring.
  - In the editor, unticking and ticking the box reloads the previews without and
    with the overview; the email preview is not sent the tick.
- **Ruling 924a — a day's words.** The date is `l`, a comma and `MONTH_DAY_FORMAT`,
  joined in code. That is the same in German and English, so «%(date)s: %(titles)s»
  stays the only new msgid there. A space separates the visible number from the
  hidden words, so a screen reader says «19 Samstag, …».
- **Ruling 924b — side by side, measured.**
  - Ruling 903's wrapping flex row of 15rem would put two calendars side by side in
    the 34rem list column, with 36 px cells, against Ruling 917.
  - The box is therefore a grid of `auto-fill` tracks of at least 17rem. The list
    column holds one; the 64rem cards column holds three. One month alone keeps a
    third of the width instead of stretching across the page.
  - `align-items: start`: a four-week month (February 2027) keeps its own height beside
    a six-week one. The browser check found it stretched.
- **Ruling 924c — room above a target.** `scroll-margin-top` is 2.25rem, not Ruling
  920's 1rem. With **Rise**, the browser aligns the row where the animation starts it,
  1.25rem low; the row then rises, and with 1rem it ended 4 px under the top edge. With
  2.25rem it ends 1rem below the top with Rise and 2.25rem below otherwise. Still no
  motion rule.
- **Ruling 924d — where the view reads the tick.** `home` reads it from the cached
  `Appearance.load()`, not from a second `current_theme()`: a plan never changes it
  (Ruling 900). The editor's preview reads `theme.month_overview`.
- **Ruling 924e — quiet and empty days.** `Day.quiet` is a day before today with no
  session. Its cell has `class="past"` and is drawn in `--muted`. A day before today
  with a session under way is linked (Ruling 919). A day outside the month is an empty
  cell, even when the next month has a session on it.
- **Ruling 924f — the look of a day with sessions.** The link fills its cell. It is
  bold, in `--text`, on the club colour at 14 % over `--card`. So the day stands out
  by its tint and dots, and its text keeps the contrast in every look. Hover
  underlines it. The `:target` outline stays while the row is the target: "short" in
  Ruling 905 is read as thin, not as brief, so nothing moves.
- **Ruling 924g — the script's tick on its own line.**
  - `const month = form.elements.month_overview;`, its parameter, and its own `change`
    listener. The logo tick's pinned destructuring and listener loop stay as they were.
  - Beyond Ruling 915's list, these pins changed their literals only:
    - the cap of 15400 also stood in `test_dark_mode_editor.py`,
      `test_earlier_looks.py`, `test_logo_alone.py`, `test_text_size.py` and
      `test_two_colour_styles.py`;
    - the size and SHA-256 also stood in `test_motion.py` and `test_own_styles.py`;
    - the order of `Meta.fields` after the look stood in `test_logo_alone.py` and
      `test_reach_the_club.py`;
    - the name after the layout stood in `test_picture_cards.py`;
    - `test_more_sessions.py` finds the list's `<li>` line by its text, which now
      carries Ruling 913's id.
- **Ruling 924h — the model's order.** `month_overview` follows `dark_mode`, the last
  look field, in the model as in the form.
- **Ruling 924i — the size of a day, measured (Ruling 917).**
  - At 390 px: 48.6 px cells with standard text, 47.7 px with larger text. The links
    inside are 2 px narrower, for the 1 px gap between days, and 48 or 54 px high.
  - At 1280 px with picture cards, three in a row: 46.4 px cells.
  - All are above the 44 px that counts. Ruling 917's 48 px holds only for standard
    text: larger text widens the page's and the box's padding too.
- **Ruling 924j — the cut line and the caps.** «More months are in the list below.» is a
  quiet `hint` after the last calendar, across the whole box. To stay under 1800
  bytes, `month.css` leaves out `tabular-nums`: the numbers are centred anyway.

## 6. Code review (Rulings 1461–1464)

A code review of round 49 and this round. Rulings 1461–1463 are round 49's and are recorded in
its spec. Ruling 1464 is this round's. Where it differs from §2, §4 and §5, it wins.

- **1464 – A session under way counts on today (amends 919 and 924e).** A session that
  started in an earlier month and is still running took one of the three calendars. On
  16.12.2026, with a course running since 05.09.2026, the overview showed September, December
  and January, and cut February. Now, for the overview only, a session under way that started
  before today counts on today's date:
  - no month before today's month is ever chosen;
  - today's number links to the session's row, unless another session counted on today comes
    before it in the list;
  - every day before today is quiet and has no link.

  Its row in the list is unchanged.
- **1465g – Which session today leads to.** Today's sessions are in time order, as in the
  list. So a session under way comes before today's own, and of two under way, the one that
  began first comes first. The link goes to the first. The hidden words name them all:
  «Montag, 16. Dezember: Saisonkurs; Lager; Singen». A session that starts later today stays
  on today, and one that starts tomorrow stays on tomorrow.
- **1465h – Tests.** `tests/test_month_overview.py`, with «today» fixed at Monday 16 December
  2030:
  - the review's case gives December, January and February, with no cut line, and today leads
    to the course;
  - today's order, with one session under way, two, and today's own;
  - a course alone gives today's month;
  - sessions from today on keep their days.

  Ruling 919's test of a session under way since yesterday now expects yesterday quiet and
  today leading to it. A page test checks that the list keeps the course's row, the overview
  starts at today's month, and the only link is today's, to that row.
