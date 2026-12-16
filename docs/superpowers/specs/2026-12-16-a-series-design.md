# Round 55: a series of sessions

The organiser's side. A playgroup meets every Monday morning; a gym class every Thursday
after school; a parents' café every other Saturday. Today the organiser makes each of those
sessions by hand: round 19's **Copy** makes one copy at a time, with the next free week
already filled in. A term of twelve Mondays is twelve copies, twelve saves.

This round adds **Repeat** to a saved session. One page asks how often and until when,
shows the dates it would make, each with a tick box, and makes the ticked ones in one go.
A holiday is a tick taken away.

## 1. Why

- **Event platforms all have this, and they split it the same way.**
  - Eventbrite separates a single event with several dates from a *recurring* event of
    identical sessions, and caps a schedule at 365 dates
    ([Eventbrite](https://www.eventbrite.ca/help/en-ca/articles/256014/create-and-manage-multiple-date-or-recurring-events/)).
  - Humanitix: recurring dates share the same tickets, prices and capacity, can be added
    in bulk and removed one by one afterwards
    ([Humanitix](https://help.humanitix.com/en/articles/8888608)).
- **Holidays are the hard part, and a list of dates to untick is the plain answer.**
  - Planning Pod has a "Set Dates to Skip" step after the rule, for holidays or meetings
    that happen only every third week
    ([Planning Pod](https://planningpod.com/help-center/managing-repeat-events)).
  - The Events Calendar's users ask how to skip holidays, and the answer there was to make
    the series and delete the dates that clash
    ([The Events Calendar forum](https://theeventscalendar.com/support/forums/topic/how-to-skip-holidays-on-recurring-events/)).
  - TYPO3's Calendarize keeps holiday lists as reusable exception groups
    ([Calendarize](https://docs.typo3.org/p/lochmueller/calendarize/main/en-us/UserManual/CreateRecurringEventWithExceptions.html)).
    Swiss school holidays differ by canton and by commune, so a built-in list would be
    wrong for most clubs. A tick per date is always right.
- **The pieces are here.**
  - Round 19 knows what a copy takes (`COPIED_FIELDS`, the categories, the picture).
  - `signups/copying.py` moves a session by whole weeks of the wall clock, so a series
    across the change to summer time keeps its 09:00.

## 2. Rulings

- **Ruling 1101 — where.**
  - A **Repeat** link sits beside round 19's **Copy** on a saved session's page, for
    anyone who may add sessions.
  - It opens `/admin/signups/session/<pk>/repeat/`, with the admin's breadcrumbs: Start ›
    Anmeldungen › Anlässe › the session › «Repeat».
  - The page is refused (403) to someone who may not add sessions, and is 404 for a
    session that doesn't exist.
  - A cancelled session can be repeated: its copies are not cancelled, as with Copy.
- **Ruling 1102 — the rule: every one, two or four weeks, until a day.**
  - **How often:** «Every week», «Every two weeks» or «Every four weeks», as three radio
    buttons. Every week is the default.
  - **Until:** a date, the browser's own date field (round 49), required. Its default is
    twelve weeks after the session (a school term).
  - The dates are the session's own wall-clock times moved on by 1, 2 or 4 weeks at a
    time (`copying._moved`), from the first step after the session up to and including
    the until day.
  - Monthly rules ("the first Saturday of the month") are not offered. Four weeks covers
    most monthly meetings, and the ticks cover the rest.
- **Ruling 1103 — at most 52 dates, at most a year ahead.**
  - The until day may be at most one year after the session's day. A later day is refused
    on the until field: «Up to one year after the session.»
  - With every week and a year, that is 52 dates at most. Nothing larger can be made in one
    go.
  - An until day before the first date is refused too: «No date fits. Choose a later
    day.»
- **Ruling 1104 — two steps on one page.**
  - **Step 1** is the rule, with «Show the dates» (a GET form, so the browser's Back
    works).
  - **Step 2** is the same page with the dates listed under the rule, so the rule can
    still be changed.
  - Each date is a tick box, ticked, labelled like the admin's other dates
    («Mo, 11. Januar 2027, 09:00–11:00»; the house pattern of Ruling 1028).
  - The button reads «Make 12 sessions», with the number of ticked dates, kept in step by
    a few lines of script. Without the script it reads «Make the ticked sessions».
  - The dates are one `fieldset` with a `legend` («Dates»), so a screen reader hears the
    group.
- **Ruling 1105 — a date that already has the session is shown, unticked, and can't be
  made twice.**
  - A date where a session with the same title already starts at the same moment (not
    cancelled) is listed with «already there», its box unticked and disabled. This is
    round 19's own test of a taken week (Ruling 235).
  - On Make, the server checks again in the same transaction and skips a date that has
    become taken. So a second click, a reload of the POST, or a colleague making the same
    series makes no doubles.
- **Ruling 1106 — what each new session is.**
  - Exactly what round 19's copy would hold, saved as it is:
    - `COPIED_FIELDS`;
    - the categories;
    - the picture (`_copy_picture`) with its description and focus;
    - the start and end moved by the same weeks.
  - Never the sign-ups, the notes, the cancelled state, the example flag, the spotlight or
    the public link. Each gets its own link, as any new session does.
  - Each is an ordinary session. There is no "series" object, and changing one later
    doesn't change the others. A series that needs a change is changed one by one, as
    today.
  - Nothing is sent to anyone.
- **Ruling 1107 — Make, then where.**
  - Make is a POST with the CSRF token. It runs in one transaction: all ticked dates or none.
  - It redirects (303) to the sessions list filtered to the session's title. A message
    says «12 sessions made, from Monday 11 January to Monday 29 March 2027.», or the
    singular, with the first and last date.
  - Each new session gets a "Added" entry in the admin's history, with the message
    «Repeated from “Spielgruppe”», so the recent actions on the start page show them
    (Ruling 895).
  - A POST with no ticked date makes nothing and shows the page again with «Tick at least
    one date.».
  - A ticked date that isn't one of the rule's dates (a changed form) is refused as a
    whole: 400.
- **Ruling 1108 — the sizes.**
  - The page's styles are in its own `<style>`, in the admin's look.
  - Every tick box row is a 44 px target (the label wraps the box).
  - The radio buttons and the until field are 44 px tall, and the button is the admin's
    default button.
  - At 390 px nothing scrolls sideways.
- **Ruling 1109 — tests.**
  - Permissions: anonymous, a viewer, an adder.
  - The rule's dates for 1, 2 and 4 weeks.
  - Across the change to summer time and back (09:00 stays 09:00).
  - A session over midnight.
  - The until limits.
  - Taken dates unticked and disabled, and skipped again on Make.
  - What a new session holds and doesn't (sign-ups, notes, spotlight, cancelled,
    example).
  - The picture copied.
  - The categories.
  - The history entries.
  - The message, singular and plural.
  - No email sent.
  - A double POST makes no doubles.
  - The 400 for a foreign date.
  - The query count does not grow with the number of dates more than linearly. The
    INSERTs are one per session (pictures may add one each).
- **Ruling 1110 — the words.**

| English msgid | German |
|---|---|
| Repeat | Wiederholen |
| Repeat “%(title)s” | «%(title)s» wiederholen |
| How often | Wie oft |
| Every week | Jede Woche |
| Every two weeks | Alle zwei Wochen |
| Every four weeks | Alle vier Wochen |
| Until | Bis |
| Show the dates | Daten anzeigen |
| Dates | Daten |
| already there | schon vorhanden |
| Make %(count)s session / Make %(count)s sessions | %(count)s Anlass erstellen / %(count)s Anlässe erstellen |
| Make the ticked sessions | Angekreuzte Anlässe erstellen |
| Tick at least one date. | Bitte mindestens ein Datum ankreuzen. |
| Up to one year after the session. | Höchstens ein Jahr nach dem Anlass. |
| No date fits. Choose a later day. | Kein Datum passt. Bitte einen späteren Tag wählen. |
| %(count)s session made, on %(first)s. / %(count)s sessions made, from %(first)s to %(last)s. | %(count)s Anlass erstellt, am %(first)s. / %(count)s Anlässe erstellt, vom %(first)s bis %(last)s. |
| Repeated from “%(title)s” | Wiederholt von «%(title)s» |

## 3. The builder check (Rulings 1111–1125)

A read-only check against the code. Where this section and §2 disagree, this section wins.
The round is built after round 49 lands: both touch `signups/admin.py` and the session's
`change_form.html`, though not the same lines.

- **Ruling 1111 — the dates: `copying.series_dates(start, end, step_weeks, until_day, now)`.**
  - Round 19's `copy_dates` can't be reused: it jumps to the first free week after now.
  - Each date is `_moved(source, k * step)` for k = 1, 2, …, never one moved from the
    last. Chaining would drift for good after a skipped hour.
  - A date is in when the local day of its start is on or before the until day.
  - The end follows by the same wall-clock weeks, with `copy_dates`'s fallback for the
    hour the clocks go back.
  - **Never in the past (this check's question, settled):** a date whose start isn't after
    now is left out. An old session can be repeated into the future, but its first steps
    that have gone by are not listed.
- **Ruling 1112 — a new session is built directly, not through the add form.**
  - `Session(**{name: getattr(source, name) for name in COPIED_FIELDS}, starts_at=…,
    ends_at=…).save()`, then `.categories.set(...)` with the source's category keys.
  - `.save()`, not `bulk_create`: `Session.save` tidies the place, and the categories
    need keys.
  - The model's defaults give the rest: no spotlight, not cancelled, not an example, a
    new public link. Notes (round 22) and sign-ups are not copied.
  - Creating sends nothing. A test checks `mail.outbox`.
- **Ruling 1113 — the picture: its bytes are copied once per session, read once.**
  - `_copy_picture` gains an optional `picture=` argument. The source's picture row is read
    once and saved again for each new session, so there is one blob SELECT for the
    series.
  - Each copy keeps its own bytes, as with Copy. A 20 MB picture times 52 copies grows the
    database. The page says nothing about this; README's paragraph mentions it in one
    sentence.
- **Ruling 1114 — the link:**
  - `<li>` with «Repeat» right after Copy in `object-tools-items`;
  - shown with `original`, `change` and `perms.signups.add_session`;
  - the URL is `{% url 'admin:signups_session_repeat' original.pk %}`;
  - the pinned order (Print … < Copy < History < Call off) holds.
- **Ruling 1115 — the route and who may use it.**
  - `path("<int:pk>/repeat/", …, name="signups_session_repeat")` goes in
    `SessionAdmin.get_urls`, before `super().get_urls()`.
  - It needs `has_add_permission` **and** `has_view_permission` for the session. Round 19's
    copy needs view too, and this page shows the session's data. Otherwise 403 (GET and
    POST); 404 for a missing session.
  - **Template:** `admin/signups/session/repeat.html`, modelled on `note.html` (its
    `extrastyle`, `bodyclass`, breadcrumbs and an inline `<script>`).
- **Ruling 1116 — the form posts the rule, and the ticks are step numbers.**
  - Step 2's POST form carries `every` and `until` as hidden fields. The server works the
    dates out again from them.
  - Each tick's value is its step number `k`. A number that isn't one of the dates the
    rule gives, or a rule that doesn't hold (bad `every`, `until` out of bounds), answers
    400. No date is parsed from the POST.
  - **Taken dates:** one query, `title` equal, not cancelled, `starts_at` among the
    candidates. Same instant, to the microsecond. After round 49 all starts made in the
    admin are whole minutes.
  - **Inside the transaction:** the source row is locked with `select_for_update()` (as
    `services._lock` does), and the taken query runs again there.
- **Ruling 1117 — Make in one transaction; when nothing is left to make.**
  - `transaction.atomic()` around everything. About five queries per session: linear in
    the number of dates.
  - If every ticked date has become taken, nothing is made. The page comes back with the
    dates shown as taken and a warning: «These dates are already there.»
- **Ruling 1118 — the history: one entry per session, in the club's language.**
  - `LogEntry.objects.log_actions(..., action_flag=ADDITION, change_message=…)` writes all
    entries in one query.
  - The message «Repeated from “%(title)s”» is a plain string, written under
    `translation.override(settings.LANGUAGE_CODE)`, as `notes.py` writes its own.
  - Twelve additions fill the start page's recent actions with the twelve new sessions
    (Ruling 895). That is what happened, and it is accepted. Each line names its date.
- **Ruling 1119 — the redirect and the message.**
  - A 303 to the sessions list with `?q=<title>`. The admin's search also finds other
    titles containing the words, and places. That is accepted: the new sessions are among
    what it shows, by date.
  - The message uses `ngettext` with the house keys:
    - «%(n)d session made, on %(first)s.»
    - «%(n)d sessions made, from %(first)s to %(last)s.»
  - `first` and `last` come from `_day_and_date` («Mo, 11. Januar 2027»).
- **Ruling 1120 — a date's label.**
  - `date_format(local, "D")`, `"DATE_FORMAT"`, and the start and end `"H:i"` joined
    with «–»: «Mo, 11. Januar 2027, 09:00–11:00».
  - A taken date adds «(already there)».
- **Ruling 1121 — the until day's bounds.**
  - At most **365 days** after the later of the session's day and today. No
    `replace(year=…)`, which fails on 29 February.
  - With every week, that gives 52 dates at most.
  - The default is twelve weeks after the session's day, or after today for an old
    session.
  - Before the first date: «No date fits. Choose a later day.»
- **Ruling 1122 — CSRF and access as the admin does them.**
  - Step 1 is a GET without a token.
  - Make is a POST with `{% csrf_token %}`.
  - Anonymous users go to the login page.
  - A cancelled session can be repeated.
- **Ruling 1123 — the tick list.**
  - No "tick all" or "untick all": the dates start ticked, and a term has only a few
    holidays.
  - The button's own text carries the count and changes as boxes are ticked: «Make 11
    sessions». A screen reader hears it on the button, with no live region needed.
  - Taken dates are disabled and not posted. The server's own check is the guard.
- **Ruling 1124 — words.**
  - No msgid in §2's table exists yet. The plurals use `%(n)d`, as «%(n)d Anlass
    abgesagt.» does.
  - The German follows the catalogue: «Anlass» and «Anlässe», «Datum».
  - Two msgids change in §2's table:
    - «Make %(n)d session» / «Make %(n)d sessions» (German «%(n)d Anlass erstellen» /
      «%(n)d Anlässe erstellen»);
    - «%(n)d session made, on %(first)s.» / «%(n)d sessions made, from %(first)s to
      %(last)s.» (German «%(n)d Anlass erstellt, am %(first)s.» / «%(n)d Anlässe
      erstellt, vom %(first)s bis %(last)s.»).
  - One msgid is new: «These dates are already there.» → «Diese Daten gibt es schon.».
- **Ruling 1125 — docs.**
  - README's organiser section: a Repeat paragraph after Copy's.
  - `docs/test-tour.md`: a step after "Copy session".

## 4. Built (Rulings 1140a–1140j)

Where the build settles what §3 leaves open, these record what was done.

- **Ruling 1140a — an old session's latest until day stays below a 53rd week.** For a
  session still to come, the latest until day is 365 days after its day, as Ruling 1121
  says, and a year of weeks is 52 dates. For an old session, 365 days after today would
  hold 53 weekly dates when the first date still to come falls today or tomorrow. So
  `until_bounds` takes the earlier of 365 days after today and the day before the 53rd
  weekly day from today on (the session's weekday, counted from today). The latest is
  then 363 to 365 days after today, and the list never passes 52 dates
  (`copying.MAX_DATES`). The proposed day stays twelve weeks after today.
- **Ruling 1140b — a date's times are joined as in the session list.** The label is
  `_day_and_date` and the start and end through `time_range`, the helper the session
  list and the card use: the en dash is held to both times by word joiners, so
  «09:00–11:00» never breaks over two lines on a phone.
- **Ruling 1140c — the until box knows its latest day, and the server says why.** The
  date box carries `max`, so the browser's picker greys out the days after it. The rule's
  form is `novalidate`, as the admin's own forms are, so a day typed past it reaches the
  server and gets «Up to one year after the session.» in the page's language. There is no
  `min`: the first date depends on how often, and «No date fits. Choose a later day.»
  covers it.
- **Ruling 1140d — the button's words for each count come from the page.** The page
  carries, with `json_script`, «Make %(n)d session(s)» for every count from 0 to the
  number of free dates, made with `ngettext` on the server. The script only counts the
  ticked boxes and picks that entry, so it has no words of its own and any language's
  plural rules hold. Without the script the button reads «Make the ticked sessions». The
  same script lets Make be pressed once, as the note and call-off pages do (Ruling 253):
  without it, a double click's second answer, the one the browser shows, would be the
  page again with «These dates are already there.» after the first had made them.
- **Ruling 1140e — the page's heading and the session's date.** The `h1` is «Repeat
  “%(title)s”» and the admin's subtitle (`h2`) under it is the session's own date and
  times, in the dates' format, so the organiser sees what is repeated. The breadcrumbs
  are Home › the app › Sessions › the session › Repeat (Ruling 1101), the session as the
  change page names it.
- **Ruling 1140f — step 2 is a GET with the rule's fields.** The page shows the dates
  when the address has `every` or `until`. A rule that does not hold there (an unknown
  «how often», a day that is no date, a day too late or too early) shows step 1 with the
  error on its field, not a 400: only Make's POST answers 400 (Ruling 1116).
- **Ruling 1140g — Make reads the step numbers strictly.** A tick counts only when its
  value is exactly one of the rule's step numbers as the page wrote it («2», never «02»
  or « 2»). The same step ticked twice makes one session. The dates are made in the order
  of their steps, so the message's first and last are the earliest and the latest. A page
  left open until one of its dates has begun answers 400 on Make, as a changed form does:
  that date is no longer one of the rule's. Showing the dates again lists the rest.
- **Ruling 1140h — a date taken meanwhile is skipped without a word.** When some ticked
  dates have become taken by the time of Make, the others are made and the message counts
  only those made, from the first made to the last. Only when none is left does the page
  come back, with «These dates are already there.» above the dates. «Tick at least one
  date.» stands in the same place, and the page then shows every free date ticked again,
  as on its first showing.
- **Ruling 1140i — a series costs four queries per session.** One INSERT for the
  session, two for its categories (`set()` asks which are there, then inserts the rest),
  one for its picture; the history is one INSERT for the whole series, and the source's
  picture is read once. The test allows at most five per session.
- **Ruling 1140j — the page's look, as the call-off page's.** A page of its own does not
  load the admin's `forms.css`, so its buttons sit in the page's own `.repeat-actions`
  row (as the call-off page's `.cancel-actions`), not in a `.submit-row` that would be
  padded but unboxed on a phone. Step 2 stands under a hairline. The legends «How often»
  and «Dates» are bold like the «Until» label, and 1rem on narrow screens, as Django
  makes every label there. A taken date's words are in the quiet colour, beside its
  greyed-out box.

## 5. The German (Ruling 1141)

- **1141 – The history line.** «Repeated from “%(title)s”» is «Wiederholung von
  «%(title)s»» (a noun, as the history's other lines read, and the title in the house's
  guillemets). The other words are §2's table as amended by §3: «%(n)d Anlass erstellen»
  / «%(n)d Anlässe erstellen», «%(n)d Anlass erstellt, am %(first)s.» / «%(n)d Anlässe
  erstellt, vom %(first)s bis %(last)s.», «Diese Daten gibt es schon.», and «Bis» with a
  capital for the field's label.

## 6. After the code review (Rulings 1142–1147)

The review read the round's diff and ran three of its findings in a scratch test. It found
no wrong date in the rule itself: spring forward, fall back, a session over midnight, a
start exactly now and old sessions up to two weeks back all gave at most 52 dates and none
gone by. Six things around the rule were settled.

- **1142 – Shown again, the page ticks what was posted.** After «These dates are already
  there.» or «Tick at least one date.», the page used to tick every free date again. The
  free dates left are then mostly the ones the organiser unticked on purpose, a holiday
  say, and one more press would have made them. Now only the posted steps still free are
  ticked; shown first, every free date is ticked as before.
- **1143 – Nothing left to make, no Make button.** When every date of the rule is already
  there, the list stays, each box disabled, and «These dates are already there.» stands
  where the warning goes. There is no button that could only say «Tick at least one date.».
  Step 1 stays, for a later until day.
- **1144 – An old session gets its 52.** Today counted as an old session's first weekly
  day even when its time today was gone by, so the latest until day came a week early and
  the series held 51. `until_bounds` takes `now`: a first date already gone by counts
  from next week. The latest day only moves later as the day goes on, so a day offered in
  the morning still holds for Make in the afternoon.
- **1145 – A start changed meanwhile.** Each tick names a step, counted from the source's
  start. The page posts that start too; when the source's start differs under the lock,
  nothing is made and the page shows the dates as they are now, none ticked, under «This
  session was changed in the meantime. Check the dates again.». A post without the field
  (not from the page) is not checked.
- **1146 – Restored ticks.** After Back, the browser may tick a box the server has since
  disabled. The count leaves disabled boxes out and never reads past its words, and the
  form has `autocomplete="off"`.
- **1147 – One lock for the title.** Make locks every session of the source's title, in
  the order of their keys, not the source alone: on a database with row locks, two people
  repeating the original and a copy of it at once wait for each other instead of making
  doubles. SQLite already takes the whole database for the transaction.
