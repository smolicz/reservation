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
