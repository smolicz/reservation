# Round 48: lists that fit

The organiser side. The two lists an organiser opens most — sessions and sign-ups — are
Django's default tables, one model field per column.

- **Sessions** have six columns: Titel, Beginn, Ort, Teilnehmerzahl («2 Erwachsene +
  3 Kinder = 5»), Maximale Personenzahl, and a green tick for «findet statt».
  - At 1440 px, with the navigation sidebar and the filter, the tick column is cut to
    «FIN» at the right edge.
  - At 390 px only Titel and Beginn show. The places are off screen to the right, with
    no sign that the table scrolls.
- **Sign-ups** have nine columns: Name, E-Mail, Anlass, Erwachsene, Kinder, Status,
  spät abgemeldet, nicht erschienen, vom Organisationsteam erfasst.
  - At 1440 px the table ends after «Erwachs…». **The status — the one thing an
    organiser looks for — is never on screen.**
  - Names wrap after the first name.
- **Database queries:** each session row costs one more query for its headcount.

This round makes each row say what an organiser needs in a few self-explaining cells.
Rows stack on a phone. It changes no data, no filter and no action.

## 1. Why

- The organiser critique, as a moderate finding: "Tables hide key columns: the
  sign-ups list shows name, e-mail, session, adults and is cut off before the status;
  the sessions list cuts «findet statt». On a phone only two columns show, with no
  scroll hint. Suggest fewer, combined columns and a stacked layout under 768 px."
- Its overall finding: «Demnächst» on the index is the best part of the organiser
  area. Its rows read «Mi, 16. Dezember 2026, 10:00 · Eltern-Kind-Turnen · 13 von 20 Plätzen
  belegt · 1 auf der Warteliste» with a fill bar. The sessions list should read the
  same.

What others do:
- **Responsive tables.** Responsive-table guides name three patterns:
  - stacked cards: the header row is hidden and each row becomes a block;
  - horizontal scrolling;
  - priority columns, where lower-priority fields are hidden on small screens.

  The guides warn that:
  - priority columns can hide critical data, which is today's problem;
  - stacked rows can lose a screen reader's table navigation;
  - cards make comparing rows harder.

  So: stack only below 768 px, keep a real table above that, and make every cell's
  content say what it is.
- **Status badges.** Design systems ask for a text label, with colour only as a second
  cue (WCAG 1.4.1), and for badges that are not focusable.

  A badge alone in a cell loses its column header for a screen reader. Here the status
  word is the badge, so it needs no extra label.

## 2. Rulings

- **Ruling 743 — the order of rounds 47 and 48, and what they share.**
  - This round is built **before** round 47, after rounds 45 and 46.
  - It creates the two pieces round 47's spec planned:
    - `signups/organiser.py` with `with_numbers(queryset)`;
    - the shared admin sheet `signups/static/signups/admin-glance.css`, which now
      holds the fill bar and this round's list rules.
  - Round 47's builder check reads them as existing. Its Ruling 739 keeps its rules
    but adds to this sheet, and the sheet's cap is set here.
- **Ruling 744 — `with_numbers(queryset)`.**
  - It annotates `taken` (confirmed adults plus children, `Coalesce(…, 0)`), `adults`,
    `children` (confirmed, each `Coalesce(…, 0)`), `pending` and `waiting` (counts).
    These are exactly `coming_up`'s expressions, plus the two parts.
  - It returns the queryset, so it works for a list and for `coming_up`.
  - `coming_up` calls it and keeps its one query and its `percent`.
  - A small function `fill_percent(session)` holds the percent rule:
    `min(100, taken * 100 // max_people)`, or 0 with no limit. Both callers use it.
  - **One query per page:** `SessionAdmin.get_queryset` returns `with_numbers(...)`.
    The list then costs the same number of queries for 1 or 50 sessions. This is
    pinned with `django_assert_num_queries` at 2 and 8 sessions.
- **Ruling 745 — the sessions list's columns.** `list_display` becomes
  `["session_column", "when_column", "places_column"]`, with `list_display_links =
  ["session_column"]`.
  - **«Anlass»** (`session_column`, ordering `title`):
    - the title, which is the link;
    - then a muted second line with the place;
    - then badges, as text: «Abgesagt» for a cancelled session, «Beispiel» for an
      example, «Im Rampenlicht» for a ticked spotlight.
  - **«Wann»** (`when_column`, ordering `starts_at`):
    - first line: the weekday and date, as «Demnächst» writes them, with «Heute» or
      «Morgen» from the same `day_word` tag;
    - second line: round 44's `time_range` («10:00–12:00»).
  - **«Plätze»** (`places_column`, ordering `taken`):
    - With a maximum: «Demnächst»'s «13 von 20 Plätzen belegt» and its fill bar.
    - Without: «5 angemeldet».
    - Then a muted line with the confirmed adults and children:
      «2 Erwachsene, 3 Kinder», with each part's own plural.
    - Then «Demnächst»'s pending and waiting phrases, when they are not zero.
    - For a cancelled session: only «Abgesagt» in the first column, and this cell shows
      «–», because its numbers no longer mean anything.
  - **What goes:** the separate Ort, Teilnehmerzahl, Maximale Personenzahl and
    «findet statt» columns. Their contents are in the three cells, and nothing is lost.
  - `headcount_display` stays as the change form's read-only field. It is untouched
    here; round 47 moves it.
- **Ruling 746 — the sign-ups list's columns.** `list_display` becomes
  `["family_column", "session_column", "people_column", "status_column"]`, with
  `list_display_links = ["family_column"]` and `list_select_related = ["session"]`.
  - **«Familie»** (`family_column`, ordering `name`): the name, which is the link.
    Then a muted line with the email address, or «keine E-Mail-Adresse» in italics.
    Long addresses break anywhere (`overflow-wrap: anywhere`).
  - **«Anlass»** (`session_column`, ordering `session__starts_at`):
    - the session's title as plain text;
    - then a muted line with its date and start time, written as in Wann
      («Mi, 16. Dezember 2026, 10:00»).
    - It is not a link, because the row has one link.
  - **«Personen»** (`people_column`, ordering none): «2 Erwachsene, 1 Kind», with each
    part's own plural. A part that is zero is left out, unless both are zero («0»).
  - **«Status»** (`status_column`, ordering `status`):
    - the status's own label, as a badge with a coloured dot (`aria-hidden`):
      - confirmed: green;
      - pending: amber;
      - waiting: blue;
      - cancelled: grey.
    - Then small text badges for the flags that are set: «spät abgemeldet», «nicht
      erschienen», «von Hand erfasst». The first two use the fields' verbose names; the
      third is a new short label, because the field's long name does not fit.
    - Round 46 adds «da» (arrived) here: its builder check reads this.
  - **What goes:** the E-Mail, Erwachsene, Kinder and three flag columns. The filters
    for status and the three flags stay.
- **Ruling 747 — colour is never the only cue.**
  - The dot only repeats the status word.
  - Badge text is `var(--body-fg)` on `var(--darkened-bg)` with a 1px
    `var(--border-color)` border, so it follows Django's light and dark themes.
    Its contrast is the body text's.
  - Each dot colour gets a light and a dark value, at ≥ 3:1 against the row's
    background in both themes (WCAG 1.4.11, non-text), set through
    `@media (prefers-color-scheme: dark)` and Django's `[data-theme="dark"]` and
    `[data-theme="light"]`, as Django's own variables are.
  - In forced colours the dot is `CanvasText`.
- **Ruling 748 — rows stack on a phone.** Below 768 px (Django's own breakpoint for the
  change list's layout), the list rules in admin-glance.css, scoped to
  `#changelist #result_list`, apply:
  - `thead` is hidden visually, not with `display: none`, so the sort links stay for a
    screen reader.
  - Each `tr` is a grid: the checkbox in a 2rem column, then each cell on its own line
    in the second column.
  - A cell's padding shrinks to `.15rem .5rem`. The row keeps Django's hairline
    between rows.
  - Every cell says what it is by its content, so no visual label is added.
  - `#changelist .results` loses its horizontal scroll, since nothing overflows.
  - These rules apply only on the sessions and sign-ups lists. The sheet is linked from
    their `change_list.html`, and its selectors also need
    `.model-session` or `.model-signup` on `body`, which Django already sets.
- **Ruling 749 — the sheet.**
  - `admin-glance.css` holds:
    - the fill bar (`.cu-bar`, moved from the index's inline `<style>`, which loses
      those two rules and links the sheet);
    - the muted line (`.gl-sub`);
    - the badges (`.gl-badge`, `.gl-dot` and its four status classes);
    - Ruling 748's phone rules.
  - Cap: **2000 bytes**. Round 47 adds its card rules and may raise the cap to 2800 in
    its own spec.
  - The index's rendered page is byte-identical except for the moved rules and the new
    link.
- **Ruling 750 — markup.** Each column method returns `format_html` / `format_html_join`
  output and escapes every value: the title, the place and the email can hold `<`. The
  badges are `<span class="gl-badge">`. The muted lines are `<span class="gl-sub">`, a
  block. No inline styles, except the fill width, which the bar already sets this way.
- **Ruling 751 — the column headings.** «Anlass», «Wann», «Plätze», «Familie»,
  «Personen» and «Status».
  - Wann is round 47's msgid "When": this round adds it first, round 47 reuses it.
  - «Plätze» is a new msgid "Places".
  - «Anlass» is the model's verbose name, through `Session._meta.verbose_name` with
    `capfirst`.
  - «Status» is the field's verbose name.
- **Ruling 752 — tests (minimum).**
  - **Columns:** each list's `list_display`, `list_display_links` and the sign-ups
    list's `list_select_related`; the headings in English and German; each cell's
    content for:
    - an open session with a maximum, an unlimited one, a full one with a waiting list
      and pending sign-ups, a cancelled one, an example and a spotlight;
    - a sign-up in each status and with each flag, and one without an email address.
  - **Escaping:** a title, place, name and email with `<b>` are escaped.
  - **Sorting:** each sortable column's `ordering`, and that clicking its heading
    returns 200 in the right order.
  - **Queries:** the sessions list's query count is the same at 2 and 8 sessions; the
    sign-ups list's is the same at 2 and 8 sign-ups over 2 sessions.
  - **Shared numbers:** `coming_up` still makes one query and gives the same
    taken/pending/waiting/percent as before, on the same fixture.
  - **The sheet:** its cap; that it is linked from both lists and the index; that the
    index lost the inline bar rules; the phone rules' media query and scope; the
    forced-colours rule.
  - **The rest stays:** filters, search, date hierarchy, actions and object tools on
    both lists. Existing pins of those lists change only their literals.
- **Ruling 753 — the browser check.**
  - Both lists at 390, 768, 1024 and 1440 px, light and dark:
    - no horizontal scrolling at any width;
    - at 1440 every column is fully visible with the sidebar open;
    - at 390 every row is a stacked block, with the checkbox top left.
  - Select all, run an action, and sort by each column.
  - Axe on both lists at 390 and 1440, light and dark: no new violations against the
    baseline of the pages before this round. Django's own known findings are listed
    by rule id.
- **Ruling 754 — not in this round.**
  - Category, user and group lists: few columns, they fit.
  - A default «coming only» filter on the sessions list: it changes what organisers see
    first, and their bookmarks.
  - Inline status editing in the list.
  - Hiding Django's navigation sidebar.

## 3. Words

| English | German |
|---|---|
| When | «Wann» (new, shared with round 47) |
| Places | «Plätze» |
| Family | «Familie» |
| People | «Personen» |
| %(n)s adult / adults | «%(n)s Erwachsene/r»: «1 erwachsene Person» / «%(n)s Erwachsene» |
| %(n)s child / children | «1 Kind» / «%(n)s Kinder» |
| no email address | «keine E-Mail-Adresse» |
| entered by hand | «von Hand erfasst» |
| Cancelled (badge) | «Abgesagt» |
| In the spotlight | «Im Rampenlicht» |
| Example | «Beispiel» (existing) |

For «1 adult», German uses «1 erwachsene Person», because «1 Erwachsener» assumes a
gender.

The main session adds the German after landing and proves it red first.

## 4. The builder check (Rulings 766–781)

A read-only check against the code found that the stacked layout as first written would
have hidden «select all» and the sort links on a phone. It also found the first link
column cannot hold only the title, and the German date example was wrong. Where these
rulings differ from §2, they win.

- **Ruling 766 — the link is the whole first cell.**
  - Django wraps the whole value of a `list_display_links` column in one `<a>`
    (`admin_list.items_for_result`), and makes that cell a `<th>`.
  - Building our own link would lose `_changelist_filters`, so Save would no longer
    return to the filtered list. So the link holds the whole cell:
    - for sessions, the title, the place line and the badges;
    - for sign-ups, the name and the address line.

    The link names the row fully, which also tells two «Anna Meier»s apart.
  - CSS: `#result_list a .gl-sub` and `a .gl-badge` get `color: var(--body-quiet-color)`
    or `var(--body-fg)` and `text-decoration: none`, so only the title or name reads as
    a link.
  - Tests pin the cell's link text.
  - The phone rules style `th` and `td` alike.
- **Ruling 767 — on a phone the heading row stays, compact.** Replaces Ruling 748's
  hidden `thead`.
  - `thead tr` becomes a wrapping flex row: the select-all box first, then the sortable
    headings as their normal links, then Django's sort arrows.
  - A heading that cannot sort («Personen») is visually hidden there.
  - So on a phone an organiser can still select all and sort.
- **Ruling 768 — the stacked rows, exactly.** At `@media (max-width: 767px)`, Django's
  own mobile breakpoint, scoped to `#changelist #result_list`:
  - `table`, `thead`, `tbody` are `display: block`.
  - Each `tbody tr` is `display: grid; grid-template-columns: 2rem 1fr`.
  - Cells (`th`, `td`) get `grid-column: 2`, `border: 0` and padding `.15rem .5rem`.
  - The row has `border-bottom: 1px solid var(--hairline-color)`.
  - Django's zebra stripes stay.
  - A row without the checkbox (a view-only user, no actions) spans its cells across
    the whole width: `tr:not(:has(.action-checkbox)) > *` → `grid-column: 1 / -1`.
  - `#changelist-form .results` (Django's real selector) gets `overflow-x: visible`.
  - **Table semantics.** On a phone, a browser may stop announcing the stacked list as
    a table. This is accepted and recorded. Every cell says what it is, the heading row
    keeps the sort links, and above 767 px the table is a plain table. Overriding
    `change_list_results.html` to add ARIA roles is not done.
- **Ruling 769 — how the sheet is linked.**
  - `{% block extrastyle %}{{ block.super }}<link …admin-glance.css>` in each list's
    `change_list.html`.
    - The sign-up list gets a new `signups/templates/admin/signups/signup/change_list.html`
      for it.
    - The index (`theming/templates/admin/index.html`) links it too.
  - Django's `responsive.css` loads after `extrastyle`, so the rules carry the
    `#changelist #result_list` ids to win.
  - Ruling 748's body-class requirement is dropped: the ids already limit the rules.
- **Ruling 770 — the cap is 2800 bytes, with variables.**
  - A draft of everything Ruling 749 lists came to about 2100 bytes. So the cap is
    **2800**, replacing 2000.
  - The four dot colours are custom properties set once per theme: `--gl-ok`,
    `--gl-wait`, `--gl-list`, `--gl-off`. Each `.gl-dot.s-…` rule is then one short line.
  - Round 47 adds its card rules to this sheet and sets the cap it then needs in its own
    builder check. Its spec is edited to read the sheet and `with_numbers` as existing,
    not as things it creates (Ruling 781).
- **Ruling 771 — the dot colours.**

  | | Confirmed | Pending | Waiting | Cancelled |
  |---|---|---|---|---|
  | Light | `#1a7f37` | `#9a6700` | `#0969da` | `#6e7781` |
  | Dark | `#3fb950` | `#d29922` | `#58a6ff` | `#8b949e` |

  - The lowest contrast is 3.58:1 against the light backgrounds, including the selected
    row `#ffffcc`, and 4.3:1 against the dark ones, including `#00363a`.
  - A test checks each colour against `theming.theme.ADMIN_LIGHT_BACKGROUNDS` and
    `ADMIN_DARK_BACKGROUNDS` with `theming.palette.contrast`, at ≥ 3:1.
  - The dark values apply under `prefers-color-scheme: dark` (unless
    `[data-theme="light"]`) and under `[data-theme="dark"]`, as Django's own variables
    do.
  - The dot is its own `.gl-dot`, not `base_site.html`'s `.dot`. That one keeps a
    category's colour in forced colours (`forced-color-adjust: none`). A status dot
    turns `CanvasText` there, because its word says it all.
- **Ruling 772 — dates as the admin already writes them.**
  - The examples in §1 and §2 were wrong. «Demnächst» and `_day_and_date` write «Mi,
    16. Dezember 2026» (`D` plus `DATE_FORMAT`).
  - **Wann**'s first line is `_day_and_date(starts_at)`, or the day label (Ruling 773)
    in its place of the weekday, as «Demnächst» does.
  - A sign-up's session line is `_day_and_date(starts_at)` plus «, 10:00».
- **Ruling 773 — the day label in Python.**
  - `signups/daywords.py` gets a public `day_label(session, now)` returning the
    translated label for `day_word`:
    - «Läuft gerade» (the existing "Happening now" msgid);
    - «Heute»;
    - «Morgen»;
    - or "".
  - The template tag uses it, so both say the same.
  - A running session shows «Läuft gerade», where Ruling 745 named only Heute and
    Morgen.
- **Ruling 774 — annotate only the list.**
  - `SessionAdmin.get_queryset` applies `with_numbers` only when the request's
    `resolver_match.url_name` is `signups_session_changelist`. That covers both the list
    and action POSTs, which go to the list's URL.
  - The change, delete and history views keep the plain queryset.
  - Tests:
    - a session in two categories, listed under a category filter, counts once;
    - the date hierarchy's drill-down still works;
    - the round 45 cancel action still works from the annotated list;
    - the model's default ordering (`-starts_at`) is still the list's.
- **Ruling 775 — `coming_up` keeps its slice after the annotation** and its existing
  query-count pin (`tests/test_coming_up.py`).
- **Ruling 776 — sorting by status in a useful order.**
  - On the list, `SignupAdmin.get_queryset` annotates `status_rank`:
    - pending 0 (needs the organiser);
    - confirmed 1;
    - waiting 2;
    - cancelled 3.
  - The Status column orders by it. The default order of the list is unchanged.
- **Ruling 777 — the sign-ups list's flags.** Round 46 lands first. Its `arrived_at` is
  not a list column; in the Status cell it is a badge «da» (round 46's msgid for the
  button, pgettext "attendance button"), next to «spät abgemeldet», «nicht erschienen»
  and «von Hand erfasst».
- **Ruling 778 — words already there.**
  - «Wann» is the existing msgid "When".
  - «Anlass» is the existing msgid "session", with `capfirst`.
  - New ones: "Places", "Family", "People", "no email address", "entered by hand",
    "In the spotlight", and the adult and child plurals.
- **Ruling 779 — the one existing pin that moves.** `tests/test_first_steps.py` reads the
  index's inline CSS for `.coming-up .cu-bar span{…var(--link-fg)…}`.
  - It now reads the sheet. The selector becomes the unscoped `.cu-bar span`, because
    the lists use the bar too.
  - The other index pins (`.cu-print`, `.cu-year`) stay where they are.
- **Ruling 780 — the browser check adds:**
  - at 390 px, select all from the heading row and sort by each sortable heading;
  - a ticked (selected) row still shows its dot.
- **Ruling 781 — round 47's spec is corrected.**
  - It reads `with_numbers` and `admin-glance.css` as existing.
  - It drops «created by round 47» and its 1500-byte cap.
  - Its heading example becomes «Heute, 14. März 2030, 15:00–17:00».

## 5. Built (Rulings 781a–781m)

Where the build differs from or adds to §2 and §4, these record what was done.

- **Ruling 781a — the rows stack wherever the list is narrow (replaces Ruling 768's media
  query).** Beside Django's navigation sidebar and the filter, a 768 px screen leaves the
  list 199 px and a 1024 px screen 455 px; before this round both lists scrolled sideways
  there, and Ruling 753 asks for no sideways scrolling at 768 and 1024. So
  `#changelist-form` is an inline-size container and Ruling 768's rules, unchanged and
  still scoped to `#changelist #result_list`, apply at `@container (max-width:40rem)`.
  - At 390 px the list is 360 px wide, so a phone stacks as before.
  - At 1440 px with the sidebar open it is 791 px, and at 1280 px about 670 px: a plain
    table.
  - A browser without container queries shows the plain table, scrolling inside its box
    as before this round.
- **Ruling 781b — the sessions list's tools get their own row from 768 px.** From 768 to
  1024 px Django floats the three tools beside the title, and the float squeezed the
  whole list to 0 px wide next to it. This was so before this round too. The rule that
  gave them their own row on wide screens now starts at 768 px, not 1025 px. Below 768 px
  Django stops floating them itself. `tests/test_programme.py` pins the rule; only its
  literal changed.
- **Ruling 781c — a part of «Personen» never breaks inside.** «2 Erwachsene, 1 Kind»
  broke after «1» in a narrow column. Each part is Django's `<span class="nowrap">`, so a
  line breaks only after the comma. This holds in both lists.
- **Ruling 781d — badges may wrap.** «wartet auf Bestätigung» with its dot was wider than
  the 199 px list. `.gl-badge` has no `white-space: nowrap`, so a badge wraps only when it
  is wider than the line.
- **Ruling 781e — the heading row, concretely (refines Ruling 767).**
  - The select-all box's heading is `flex: 0 0 2rem` and has no inline padding, so it
    sits above the rows' boxes. Before this, the first heading's link lay over it, and
    a tap selected nothing.
  - The row carries the darkened background and the hairlines across its full width. Its
    headings have no borders of their own.
- **Ruling 781f — the adult and child plurals have a context.** They are
  `npgettext("organiser list", "%(n)s adult", "%(n)s adults", n)` and the same for
  "%(n)s child"/"%(n)s children". The plain "%(n)s adult" already exists as «%(n)s
  Erwachsener» on the families' pages and the year page, and §3 wants «1 erwachsene
  Person» here.
  - Until the German is added, Django falls back to the plain msgid, so the lists read
    «1 Erwachsener».
- **Ruling 781g — a called-off session's badges.** Its first cell holds only «Abgesagt»,
  read literally from Ruling 745. «Beispiel» and «Im Rampenlicht» are left out; a
  called-off session is never in the spotlight (`pick_spotlight`).
- **Ruling 781h — the Places cell's people line.** It shows only when someone is
  confirmed, with a part that is 0 left out as in «Personen». An empty session reads «0
  von 20 Plätzen belegt» or «0 angemeldet» alone. The pending and waiting phrases share
  one muted line, joined by « · » as in «Demnächst».
- **Ruling 781i — Wann's time line** is a muted `.gl-sub`, like the place under the
  title.
- **Ruling 781j — the status cell's marks**, in this order:
  1. «Da», round 46's `pgettext("attendance button", "Here")`;
  2. the late-cancellation field's verbose name;
  3. the no-show field's verbose name;
  4. "entered by hand".

  The late-cancellation field's German verbose name is «späte Abmeldung», not «spät
  abgemeldet» as §1 and §2 write. The badge uses the field's name (Ruling 746), and the
  German stays the catalogue's. The address line's «keine E-Mail-Adresse» is in `<i>`.
- **Ruling 781k — the link's colours.** `.gl-sub` and `.gl-badge` set their own colours
  everywhere, so inside the row's link they stay muted and body-coloured without a rule
  of their own. `#result_list a .gl-sub, #result_list a .gl-badge` only sets
  `text-decoration: none`. When the link has keyboard focus, Django's underline still
  reaches the block lines, because CSS carries it into blocks. This is accepted.
- **Ruling 781l — the index, byte for byte.** A test renders the start page on a fixed
  programme, with its ids and token masked. It takes the sheet's link out and puts the
  two old rules back, and then finds the page as served before this round (sha256).
- **Ruling 781m — what goes.** `SessionAdmin.is_live` goes with its column, so the msgid
  "taking place" is no longer used.
  - Sign-ups' «Mark as no-show» and «Clear no-show» have no permission of their own, so a
    view-only user still sees the checkboxes and can run them. This was so before this
    round. It is not changed here, because this round changes no action (Ruling 754).
  - The view-only rule of Ruling 768 is therefore seen on the sessions list.

Browser check (Chromium, its own server and database, both lists, German):
- **Sideways scrolling.** None at 390, 768, 1024 and 1440 px, light and dark.
- **Layout by list width.**
  - At 390, 768 and 1024 px (a list 360, 199 and 455 px wide) every row is a stacked
    grid with its box top left.
  - At 1440 px with the sidebar open, every column is fully on screen in a plain table.
- **At 390 px.**
  - Select-all works from the heading row.
  - Every sortable heading sorts. «Personen» is hidden only visually (1 × 1 px).
  - «Clear no-show» on all sign-ups runs and the «nicht erschienen» badges go.
  - «Cancel selected sessions» asks on its page, without sideways scrolling.
  - A view-only user's session rows use the whole width.
- **Status dots.**
  - A selected row (#ffffcc) keeps its dot at 4.42:1 or more.
  - Against every row they sit on, the dots measure at least 4.28:1 in light and 5.24:1 in
    dark.
  - Django's theme switch gives the dark dots on a light system and the light dots on a
    dark one.
  - In forced colours every dot is CanvasText.
- **Accessibility.** Axe finds no violation at 390 and 1440 px, light and dark, on either
  list, as before this round.

## 6. After landing (Ruling 892)

- **The start page's pin.** Round 48 was built before rounds 44 and 50 changed the start
  page's style (help text size, the tools on a phone) and the app's name («Programm»). So
  `INDEX_BEFORE` is re-taken from this branch just before round 48 landed. Without the
  moved rules and the stylesheet link, today's start page is that page byte for byte.
- **Ruling 892 — a viewer cannot mark or clear no-shows.**
  - The build found that «Mark as no-show» and «Clear no-show» had no permission of their
    own. Django lets anyone who may view the sign-ups list run its actions, so a view-only
    user could change sign-ups.
  - Both actions now say `permissions=["change"]`, as «Cancel selected sessions» does. A
    viewer's list shows no action menu, and a forged post changes nothing.
  - The test is `tests/test_admin.py::test_a_viewer_cannot_mark_no_shows`, red before the
    change.
- **German.** `tests/test_german_round48.py`, red with the old catalogue: «Plätze»,
  «Familie», «Personen», «1 erwachsene Person», «2 Erwachsene, 1 Kind», «keine
  E-Mail-Adresse», «von Hand erfasst» and «Im Rampenlicht» (as the existing «im
  Rampenlicht zeigen»).
- **Ruling 893 — the lists stay tables down to 34rem (amends Ruling 781a).**
  - Ruling 781a meant a plain table at 1280 px with the sidebar open, measured then at
    about 670 px. With today's filter panel the list is 631 px there, under 40rem, so
    both lists stacked on a common laptop.
  - The rows now stack below `@container (max-width:34rem)` (544 px). Lists: 1280 px →
    631 px, a table; 1180 px → 531 px, stacked; 1024 px → 455 px, stacked; 600 px → 570
    px, a table; 390 px → 360 px, stacked. No width scrolls sideways.
  - In a four-column sign-ups list at 631 px the address cell is about 117 px, and
    `overflow-wrap:anywhere` broke «anna.meier@ex / ample.org». The family cell now puts
    `<wbr>` after the «@» (both halves escaped), so it reads «anna.meier@ / example.org».
    A longer first half still breaks where it must.
  - One breakpoint for both lists, not one each: a second copy of the stacking rules
    would cost about 1 KB of the sheet's cap.
  - Axe finds nothing at 600 and 1280 px, light and dark, on either list.
  - The tests are `tests/test_list_breaks.py`, red before the change; round 48's pins of
    the address and the breakpoint changed only in their literals.
- **Ruling 895 — «Zuletzt bearbeitet», one line per thing.**
  - Django's list on the start page shows the organiser's last ten log lines as they
    are. On the check server, saving the appearance six times and a category three times
    left ten lines for three things, the bottom quarter of a phone screen.
  - The start page now overrides only Django's `sidebar` block, as Django draws it, but
    filled by `recent_objects` (`signups/templatetags/recent.py`). It reads the newest
    100 log lines in one query and keeps the newest line of each thing, ten things at
    most.
  - A thing deleted last shows as deleted, without a link, as in Django's list.
  - With no log lines the block's output is Django's byte for byte, so the start page's
    pin (Ruling 781's `INDEX_BEFORE`) holds.
  - On the check server: three lines instead of ten, and the page at 390 px 300 px
    shorter.
  - The tests are `tests/test_recent_actions.py`, red before the change.
