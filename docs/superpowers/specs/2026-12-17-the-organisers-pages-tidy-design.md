# Round 76: the organiser's pages, tidy

The tour walked the organiser area at 1280 and 1440 and on a phone. Nothing broke, but a few
pages look unfinished next to the families' pages: buttons over a title, a table wider
than the screen, a list in an odd order. This round tidies them. The Appearance editor is
round 75's; nothing here touches it.

## 1. The buttons above a session never cover its title (Ruling 3101)

Django floats the object tools («Print attendance list», «Copy session», «Repeat»,
«History», «Call off session …») to the right and pulls them up by a negative margin, over
the subtitle. A long session title runs under them (tour shot 41-session-saved-top.png:
«Wintertreff im Wald mit Punsch, Geschichten am Feuer und Laternenspaziergang
(09.01.2027 23:00)» crossed by four buttons). On every admin page of ours, the object
tools sit on their own row under the title and subtitle, wrapping when they must, and
nothing overlaps at any width from 320 to 1920.

## 2. One way to the attendance list (Ruling 3102)

The session page offers the attendance list twice: «Print attendance list» among the object
tools and «Attendance list» in the summary card under the title. The builder check finds
whether they lead to the same page; if so, the object tool goes (the card's button is the
one the start page and the door use), and the tour's wording follows.

## 3. The sign-ups of a session fit the page (Ruling 3103)

The sign-up table at the end of a session's page is 1844px wide in a 1061px column at 1280
(and 1440): Answer, Did not turn up and Delete are reached only by scrolling sideways, and
the green header bar is cut where the scrolling starts (tour shot
67-signup-table-page-1440.png). Name and email boxes take ~270px each, the number boxes
~80px, the status list ~180px. The table fits its column at 1280 with the menu open:
number boxes sized for two digits, name and email boxes sharing what is left, the answer
as a short box that grows when focused (or a two-line text box), the tick boxes narrow.
On a phone the rows keep their current block layout (round 48).

## 4. The sessions list in the order an organiser needs (Ruling 3104)

The sessions list shows the furthest date first (`ordering = ["-starts_at"]`), so the
coming weeks sit below sessions a year away. The list starts with the coming sessions,
soonest first, then the past ones, most recent first. Clicking a column header still sorts
by it. The date hierarchy stays. The model's own ordering is not changed (other code relies
on it); only the admin list.

## 5. «No category» instead of «-» (Ruling 3105)

The category filter on the sessions list ends with «-» (Django's empty value) for sessions
without a category. It reads «No category» («Ohne Kategorie»).

## 6. The attendance list (Rulings 3106–3108)

From tour shot 67-attendance.png:

- **3106 — the way back.** The breadcrumb reads «Home › Sessions › Eltern-Kind-Turnen ›
  Attendance», skipping «Programme», which every other page of the section shows. It reads
  «Home › Programme › Sessions › … › Attendance».
- **3107 — one heading for one thing.** «Attendance» (h1), the session's title, then
  «Attendance list» (h2) say the same twice. The h1 is the session's title's page heading
  as the other pages have it; the duplicate heading goes (the builder check proposes the
  exact headings, keeping the printed sheet's own title).
- **3108 — the Total row's line** stops at the Children column, short of the table's right
  edge. It runs the full width, as the rows above.
- The «Print» button is the same height as the «Here» buttons (44px).

## 7. The club's logo in the organiser header (Ruling 3109)

The organiser header shows the club's logo at about 24px high beside the club name; a logo
with words in it (the demo's «FV Sonnenberg») cannot be read. It shows at 40px high, as on
the families' header, within the bar's height; the name stays beside it.

## 8. The buttons say what they do the same way (Ruling 3110)

The main save button reads «SAVE» in capitals beside «Save and add another» and «Save and
continue editing» in sentence case, and the object tools are all capitals. The builder
check finds where the capitals come from; the save button and the object tools use the
same sentence case as every other button of ours (an organiser reads «Call off session …»
more easily than «CALL OFF SESSION …»).

## 9. Builder check (Rulings 3121–3131)

A read-only builder check walked the code. Its corrections to the text above stand:
SessionAdmin has no `ordering` (the order is the model's Meta, `-starts_at`); the admin
logo is `height="32"`, not 24; there is no round-48 phone layout for the sign-up inline
(on a phone the table scrolls sideways inside `.inline-group`), so the phone is left as it
is; the object tool and the card button lead to the same page.

Where the shared admin CSS goes: the inline `<style>` of
`theming/templates/admin/base_site.html`. Its tail is pinned
(`style.endswith(HELP_RULE + TOOLS_RULE)`, tests/test_plain_words.py), so new rules go
before `.help,p.help,…`, never after the phone tools rule. admin-glance.css (91 bytes free)
is not used. site.css is not touched.

- **3121 (3101).** In base_site.html's style, before HELP_RULE:
  `@media (min-width:768px){#content-main>.object-tools{float:none;position:static;display:flex;flex-wrap:wrap;justify-content:flex-end;gap:6px;margin:0 0 1rem;padding:0}#content-main>.object-tools li{float:none;height:auto;margin:0}}`.
  The row follows the title and subtitle in normal flow, right-aligned as the sessions
  list's own rule already does (change_list.html, pinned, kept as it is). Below 768 Django's
  rule and Ruling 804's tools rule already give a wrapping row. Lists-that-fit Ruling 781b
  now holds on every page.
- **3122 (3102).** Same URL, same pk: the «Print attendance list» object tool goes
  (change_form.html). The summary card's «Attendance list» / «Record attendance» stays.
  The msgid goes obsolete. Tests: test_copy_session.py:792, test_repeat_session.py:295 drop
  it from the expected order. The tour's step 5.2 reads «In the summary card, **Attendance
  list**, then **Print**». Look-and-theming's line about «a "Print attendance list" link»
  is superseded.
- **3123 (3103).** CSS only (widget markup is pinned), in the session change_form's inline
  `<style>`, at ≥768 px:
  `@media (min-width:768px){#signups-group td input:not([type=checkbox]),#signups-group td select,#signups-group td textarea{box-sizing:border-box}#signups-group thead th{padding:5px 6px;white-space:normal}#signups-group td{padding:8px 6px}#signups-group .field-name input{width:9rem}#signups-group .field-email input{width:11rem}#signups-group .field-adults input,#signups-group .field-children input{width:3.25rem}#signups-group .field-status select{width:7rem}#signups-group .field-answer textarea{width:100%;min-width:9rem}}`.
  Checked in Chromium at 1280 and 1440 with the menu open, with and without the answer
  column: no sideways scroll (`scrollWidth <= clientWidth` on `#signups-group`); if it still
  scrolls at 1280, the email box takes 9.5rem (record as a sub-ruling). The phone stays as
  it is.
- **3124 (3104).** `SessionAdmin.get_ordering(request)`: coming first, soonest first, then
  past, latest first — `[Case(When(Q(ends_at__gte=now), then=0), default=1).asc(),
  Case(When(Q(ends_at__gte=now), then=F("starts_at")), output_field=DateTimeField()).asc(nulls_last=True),
  F("starts_at").desc()]` with `now = timezone.now()`. A session under way counts as coming
  (`ends_at__gte`, as `has_taken_place`). Meta.ordering stays `["-starts_at"]`; the header
  sort links (`?o=`) and the date hierarchy work as before; the changelist's query count is
  unchanged. Lists-that-fit's «the model's default ordering is still the list's» is
  superseded; test_lists_that_fit.py:393-399 is rewritten (keep the Meta assert; add a
  coming + past case).
- **3125 (3105).** `CategoryFilter(admin.RelatedFieldListFilter)` next to SpotlightFilter
  sets `self.empty_value_display = _("No category")`; `list_filter = [("categories",
  CategoryFilter), ("spotlight", SpotlightFilter)]`. Query strings unchanged. German
  «Ohne Kategorie» (main session).
- **3126 (3106).** The attendance page's breadcrumb gains `› Programme ›` (the app_list
  link, as year.html and repeat.html). **3126b:** the session's «Write to the families»
  (note) and «Call off» (cancel) pages gain the same crumb; remove-examples keeps Ruling
  157's crumbs. test_at_the_door.py:502-513 follows.
- **3127 (3107).** The attendance view's `title` becomes «Attendance list» (existing
  msgid, «Anwesenheitsliste»), `subtitle` stays the session title, and the template's own
  `<h2>Attendance list</h2>` goes: h1 «Attendance list», h2 the session, on screen and on
  paper; the last crumb and the tab title follow. Ruling 700's «title "Attendance" … the h2
  stays» is reversed. If «Attendance» is then unused, it goes obsolete.
- **3128 (3108).** The Total row: `.attendance-table tfoot th,.attendance-table tfoot
  td{border:0;border-top:1px solid var(--border-color)}` on screen and, in print, a later
  `.attendance-table tfoot th,.attendance-table tfoot td{border:1px solid #000}`; the
  pinned rules stay byte for byte. Measured in Chromium: the line spans the table.
- **3129.** The «Print» button: a new rule `.button[data-print]{box-sizing:border-box;min-block-size:44px;height:auto;line-height:1.25;padding:10px 15px}`
  (the no-shows button's pinned selector is not extended).
- **3130 (3109).** The admin header logo: `height="40"` and
  `#site-name img{block-size:40px;inline-size:auto;max-inline-size:100%;background:#fff;padding:4px;border-radius:8px}`
  — the families' coloured header puts its logo on the same white plate
  (`.site-header-colour .brand img`), and the organiser header is always the club colour.
  The name stays beside it; on a phone it may wrap under it.
- **3131 (3110).** Before HELP_RULE:
  `.submit-row input.default,.object-tools a:link,.object-tools a:visited{text-transform:none;letter-spacing:0}.object-tools a:link,.object-tools a:visited{font-size:.8125rem}`.
  Table headings, the inline's heading and the user tools keep Django's capitals (they are
  labels, not buttons).

German for this round (main session): «No category» → «Ohne Kategorie». Obsolete: «Print
attendance list», perhaps «Attendance».

## Implementation notes (3150a…)

These amend §9; where they differ, they win.

- **3150a — the save button's selector is `form .submit-row input.default` (amends 3131).**
  Change forms load Django's forms.css after base_site.html's style, and its
  `.submit-row input.default{text-transform:uppercase}` weighs the same as 3131's
  `.submit-row input.default`, so it won (measured in Chromium: the spec's selector left
  «SAVE»). One more element in the selector outweighs it; every such button sits in a form.
  The object tools' selectors are as 3131 has them (base.css comes before the style).
- **3150b — the logo is 40 px, its plate 48 px (3130).** The admin keeps the browser's
  `content-box`, so `block-size:40px` is the picture itself and the 4 px of white plate go
  round it: 48 px in all, the bar 68 px high at 1280 (on the families' header, which is
  `border-box`, the 40 px include the plate). At 390 the club name wraps under the logo.
- **3150c — the start page's pin (test_lists_that_fit.py, `INDEX_BEFORE`) takes the
  three shared rules of 3121, 3130 and 3131 out before hashing**, as it already takes out
  round 48's moved rules; the rest of the start page is pinned as before.
- **3150d — the sign-up table's rule is in the always-present style of the session's
  change_form.html (3123)**, so the add page's table, empty until «Add another sign-up»,
  is sized the same way.
- **3150e — Django's hidden first column and a saved row's 2em top stay (amends 3123).**
  3123's `#signups-group thead th{padding:…}` and `#signups-group td{padding:8px 6px}`
  outweigh Django's `th.original`/`td.original` (the empty first column became 12 px wide)
  and `tr.has_original td{padding-top:2em}`: in Chromium the family's name that Django
  writes above a saved row ran into the name box. The rules read
  `#signups-group thead th:not(.original){…}` and
  `#signups-group .form-row td:not(.original){padding-inline:…}`: only the cells' sides change.
- **3150f — the sizes that fit (amends 3123).** At 1280 with the menu open `#signups-group`
  is 901 px wide (1061 px is 1440's). With 3123's sizes the table with the answer column
  was 967 px in English and 1025 px in German; the email fallback (9.5rem) alone left it
  943/1001. As built: the email box 9.5rem, the cells 4 px a side (headings `5px 4px`),
  the answer's `min-width:5rem`; the name, number and status boxes as 3123 has them.
  Measured: `scrollWidth` = `clientWidth` = 901 at 1280 and 1061 at 1440, in English and
  German, with and without the answer column; the answer box 133 px (English) and 90 px
  (German) at 1280, 252/216 px at 1440; the 52 px number boxes show two digits; at 390
  nothing changed (the table scrolls in its box, 1341/360 px, 2129/360 with the answer).
- **3150g — no heading claims the list's own order (3124).** Django marks the column of
  the model's ordering as sorted: «When» showed as sorted latest first while the list is in
  3124's order. `SessionAdmin.get_changelist` returns a `SessionChangeList` that marks no
  heading until one is clicked, so the headings link to `?o=1`, `?o=2` and `?o=3` (were
  `?o=1.-2`, `?o=2`, `?o=3.-2`). A clicked heading's ties keep the latest start first (the
  list adds `-starts_at` after the clicked column, as `.-2` did), so each heading gives the
  rows it gave before; an empty `?o=` («Remove from sorting») gives 3124's order back.
  test_lists_that_fit.py's drill-down test follows the new order within a year.
- **3150h — the call-off page for several sessions (the list's action) shares cancel.html,
  so its crumb reads «Home › Programme › Sessions › Call off» too (3126b).**
  Measured in Chromium (3128, 3129): the Total row's top border spans the table, 351 of
  351 px at 1280 (464/464 with answers, 360/360 at 390, 436/436 at 1440; before, the Total
  cell had none: 246 of 351); printed, every Total cell keeps its 1 px black frame; the
  Print button is 44 px high, as the Here buttons (35 px before, 29 at 390).
- **3150i — the session pickers follow the list (3124).** Django asks the sessions'
  admin for its order wherever it lists sessions to choose from: the sign-ups list's
  «By session» filter and the sign-up form's session box now start with the coming
  sessions, soonest first, then the past ones (before: the furthest date first). Kept: it
  is the order an organiser needs there too. Where code lists sessions itself (the
  call-off page for several, the start page, the programme) its own order stands; the
  model's `Meta.ordering` is unchanged.
- **3150j — a space after the brace of the two media queries that open with an id
  (3121, 3123):** `@media (min-width:768px){ #content-main>…` and `{ #signups-group …`.
  `{#` starts a Django template comment; one not closed on its line is printed as it
  stands, and tests/test_template_comments.py refuses it in every template.

## Merged (Ruling 3151a)

- **3151a.** German «Ohne Kategorie». Its test needed a category: Django leaves the filter out
  when there is nothing to choose, and the German filter's title is «Kategorien».

## After the code review (Rulings 3152a–3152e)

- **3152a — the sign-up table, measured with scrollbars.** The fit of 3150f was measured with
  the scrollbars hidden; a desktop browser on Windows or Linux shows a 15px scrollbar on this
  long page, and the German table with answers then scrolls sideways by 3px at 1280. And the
  7rem status list cut two of the four statuses («auf der Wartel…», «waiting for con…») at
  every width. Ruling 3123's 7rem is amended: the status list shows its longest choice whole,
  in German and English, at every width from 768px; the room comes from the name and email
  boxes (a long name or address scrolls inside its box, and stays whole on every email) and
  from the answer box, whose minimum becomes 4rem. At 1280 and wider, with scrollbars shown,
  the page never scrolls sideways, with or without the answer column. Between 768 and 1279,
  if the whole table cannot fit, it scrolls inside its own box (as on phones), never the page.
- **3152b — a wide logo keeps its shape.** The header logo in the organiser's pages gets
  `object-fit:contain` and `box-sizing:border-box`, as the families' header has: its height
  is fixed, so a logo wider than about 7:1 was squashed on a small phone.
- **3152c — tests that do not age.** The three order tests that name 2030 and 2031 dates use
  dates counted from today, so they do not start failing when those dates pass.
- **3152d — tests that can fail.** The order's query count is pinned as a number; the tools
  row's place is measured in the browser (below the subtitle, not beside it), not read from
  Django's markup order; the sign-up table test checks that the answer column is there with a
  question and absent without one.
- **3152e — an unknown sort column.** A `?o=` that names no sortable column (the tick-box
  column, a stale number) leaves the organiser's order as it is, as plain Django does, instead
  of switching to newest first with no heading marked.
- **3152f — the plate within the 40px.** With `box-sizing:border-box` the organiser header's
  logo box is 40px with its 4px plate, the picture 32px, as on the families' coloured header;
  the header at 1280 is 60px (was 68). Kept: the two headers now match, and a wide logo fits.
- **3152g — measured with scrollbars.** The sign-up table: name 7.25rem, email 7.75rem, the
  status list `width:auto` (its longest choice, arrow included), the answer at least 4rem. At
  1280 and 1440, German and English, with and without answers, the table fits its box with a
  15px scrollbar; at 768 and 1024 it scrolls inside its box and the page never sideways.
