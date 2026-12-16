# Round 46: at the door

The organiser side. The attendance list is used at the door, usually on a phone. Today it
only looks tickable: its squares are print-only `<span>`s. Recording who did not come
means scrolling a 1222 px-wide sign-up table on the session page, or using a bulk action
in the full sign-ups list. This round makes the list a tool for the door, and keeps it
a paper list when printed.

## 1. Why

The organiser critique rated it critical: "Attendance can't be marked on a phone. … The
«Nicht erschienen» column … starts 1216 px into a 360 px-wide scroll area on a phone."
Families who did not come matter for the club (the penalties page and the year in
numbers read `no_show`), so the job has to be easy at the moment it happens.

There is a second problem. Today the only stored fact is `no_show`, and nobody can know
it until the session is over. At the door an organiser knows only who *has* arrived. So
the list records arrivals as they happen, and one deliberate step afterwards turns the
families who did not arrive into no-shows.

## 2. What changes

- `Signup.arrived_at`, a nullable time.
- On screen, each confirmed family's row has a large toggle «Da». It saves at once and
  updates the counts at the top.
- Once the session has started, a button marks every family not ticked as «nicht
  erschienen».
- The breadcrumb leads back to the session. Today's sessions in «Demnächst» link to
  «Anwesenheit erfassen».
- Printing is unchanged: empty squares, or a tick for a family already marked as arrived.

## 3. Rulings

- **Ruling 671 — the field.**
  - `Signup.arrived_at = DateTimeField(_("arrived at"), null=True, blank=True,
    editable=False)`, in the next free signups migration.
  - It is shown read-only in the sign-up admin next to `no_show`.
  - Demo data leaves it empty.
- **Ruling 672 — who can tick.**
  - Viewing stays as today (view or change session).
  - Ticking needs `signups.change_signup`. Without it the list renders exactly as today,
    read-only, with no toggles and no forms.
  - A cancelled session shows its list read-only, with the line «Dieser Anlass ist
    abgesagt.» above it.
- **Ruling 673 — the toggle.**
  - Each confirmed row's last cell holds a small form: POST to the same URL with the
    sign-up's pk and `arrived=1` or `arrived=0`.
  - The form contains one `<button type="submit" name="arrived">`. Its text is «Da»
    with a check icon (inline SVG, `aria-hidden`), and it carries
    `aria-pressed="true|false"`.
  - Its accessible name is «Angekommen: Lina Roth»: `aria-label` built from
    `blocktranslate` with the name.
  - It is at least 44 × 44 px at every width, and pressed and unpressed differ by more
    than colour: the check icon is filled when pressed and an outline when not.
  - The values are explicit, not a flip. Two organisers ticking the same family give
    the same result, and a reload resends nothing harmful.
- **Ruling 674 — what a tick stores.**
  - `arrived=1` sets `arrived_at` to now if it was empty, and always clears `no_show`
    (a family that arrives late is not a no-show).
  - `arrived=0` clears `arrived_at` and leaves `no_show` alone.
  - Only confirmed sign-ups of this session can be changed. Any other pk is a 404.
  - The save uses `update_fields`, so a concurrent edit of the same sign-up's numbers is
    not overwritten.
- **Ruling 675 — without the script.** The POST redirects to the list with
  `#signup-<pk>` (each row has that id). The page reloads at the same row, and the tick
  shows. Errors (a wrong pk) are a plain 404.
- **Ruling 676 — with the script.**
  - A small script, `signups/static/signups/attendance.js` (cap 1800 bytes), takes over
    the submit.
  - It `fetch`es the same POST with `X-Requested-With: fetch`. The view answers that
    with JSON: `{"arrived": true, "families": 5, "people": 12}`.
  - The script sets `aria-pressed` and the button's value for the next press. It updates
    the live line (Ruling 677) without a reload.
  - On a network failure it leaves the button as it was and shows «Nicht gespeichert –
    bitte noch einmal tippen.» in the live line. A tick that did not save never looks
    saved.
  - The button is disabled while its request runs.
- **Ruling 677 — the counts.**
  - Above the table, a line in a `<p role="status" aria-live="polite">`: «Da: 5 von 8
    Familien · 12 von 19 Personen» (people are adults plus children of the arrived
    families). Both parts use ngettext where German needs it.
  - The existing «Erwachsene · Kinder · Total» line stays for print and as the plan.
  - Without permission to tick, the live line is not shown.
- **Ruling 678 — afterwards: the no-shows.**
  - Once `starts_at` has passed, the session is not cancelled and the user may tick, a
    form under the table offers «Alle ohne «Da» als nicht erschienen markieren (3
    Familien)».
  - It is a POST with `action=no_shows`. It sets `no_show=True` on confirmed sign-ups
    of this session without `arrived_at`, and `no_show=False` on those with it.
  - It then redirects with «3 Familien als nicht erschienen markiert.» (ngettext).
  - Before the start the form is not shown, so nobody is marked absent while families
    are still arriving.
  - When every family has arrived, the button reads «Alle sind da – nichts zu
    markieren» and is disabled.
  - The step can be repeated: running it again after a late tick gives the same result
    as running it once at the end.
- **Ruling 679 — the page around it.**
  - The breadcrumb is «Start › Anlässe › [Titel] › Anwesenheit». [Titel] links to the
    session's change page.
  - At 390 wide:
    - the table keeps its four columns;
    - the name cell wraps;
    - the number columns shrink to their content;
    - nothing scrolls sideways.
  - The print button and hint stay.
- **Ruling 680 — print.**
  - The print stylesheet hides the toggles' forms and the no-show form, and shows the
    `.tick` square in their place.
  - The square holds a ✓ for a family with `arrived_at`.
  - The live line is hidden in print.
- **Ruling 681 — «Demnächst».** For a session that starts today (Zurich date), the
  «Anwesenheitsliste» link in its row reads «Anwesenheit erfassen». The URL is the same.
  Other days keep the old label.
- **Ruling 682 — the session page's sign-up table.** It does not change. The
  `no_show` column there stays the way to correct one family later.
- **Ruling 683 — tests (minimum).**
  - Permissions: view-only users see no forms, and a POST from them is 403.
  - A tick sets `arrived_at` and clears `no_show`; an untick clears `arrived_at` and
    leaves `no_show`.
  - The POST is idempotent.
  - A pk from another session or not confirmed is a 404.
  - Without `X-Requested-With`, the POST redirects to the row anchor. With it, it answers
    JSON with the right counts.
  - No-shows:
    - hidden before the start and on a cancelled session;
    - marks exactly the confirmed sign-ups without `arrived_at`, and clears the flag on
      those with it;
    - reports the count.
  - The «Demnächst» label is today-only, using Zurich midnight.
  - Print CSS hides the forms.
  - The script is under its cap and loaded only on this page.
  - At 390 wide nothing scrolls sideways (browser check), and each toggle measures at
    least 44 × 44.
  - Axe finds no violation on the page with and without permission to tick.
- **Ruling 684 — not in this round.**
  - Ticking families on the waiting list or unconfirmed sign-ups.
  - Signing up a walk-in family from the door.
  - Seeing another organiser's ticks live without a reload.
  - Counting single people within a family.

## 4. Words

| English | German |
|---|---|
| arrived at | «angekommen um» |
| Here (button) | «Da» |
| Arrived: %(name)s | «Angekommen: %(name)s» |
| Here: %(n)d of %(total)d families · %(people)d of %(all)d people | «Da: %(n)d von %(total)d Familien · %(people)d von %(all)d Personen» |
| Not saved – please tap again. | «Nicht gespeichert – bitte noch einmal tippen.» |
| Mark everyone without “Here” as did not turn up (%(n)d families) | «Alle ohne «Da» als nicht erschienen markieren (%(n)d Familien)» (ngettext: «(1 Familie)») |
| Everyone is here – nothing to mark | «Alle sind da – nichts zu markieren» |
| %(n)d families marked as did not turn up. | «%(n)d Familien als nicht erschienen markiert.» (ngettext) |
| This session is called off. | «Dieser Anlass ist abgesagt.» |
| Record attendance | «Anwesenheit erfassen» |
| Attendance (breadcrumb) | «Anwesenheit» |

The main session adds the German after landing and proves it red first.

## 5. The builder check (Rulings 685–700)

A read-only builder check ran against HEAD; round 45 is due to land first. Its findings,
decided. Where they differ from §3, these win.

- **Ruling 685 — the migration.** It is signups 0015, and depends on round 45's 0014
  (`Session.cancel_reason`). It is generated after round 45 lands, so there is a single
  leaf.
- **Ruling 686 — a stale save never unticks.** `_fields_but_reminded()` (signups/admin.py)
  writes every column back except the pk and `reminded_at`. It is used by both the
  sign-up admin and the session page's inline. Without a change, an organiser saving the
  session page while someone ticks at the door would silently untick that family.
  `arrived_at` joins `reminded_at` in the exclusions, and the docstring says why. A test
  saves a stale inline form after a tick and finds the tick kept.
- **Ruling 687 — in the sign-up admin.** `arrived_at` is in `SignupAdmin.fields` and
  `readonly_fields`, next to `no_show`. It is on the form page only: not in
  `list_display`, not in the inline (Ruling 682).
- **Ruling 688 — calling off clears ticks.** `services.cancel_session` also sets
  `arrived_at=None`, as it already clears `no_show`. The test in test_change_rules
  that covers this is extended.
- **Ruling 689 — what counts.** The year in numbers and the penalties page read only
  `no_show`, unchanged. A tick alone changes no statistic; only the step of Ruling 678
  does. Until someone runs it, an unticked family of a past session still counts as
  having come, as today.
- **Ruling 690 — the script, concretely.**
  - Plain JavaScript; the page loads no framework and no JS catalogue.
  - Each row form holds hidden inputs `signup` and `arrived`, plus the visible button
    (`name="arrived"`), so the form works without the script.
  - The script posts `new FormData(form)` after `fd.set("arrived", button.value)`, with
    header `X-Requested-With: fetch` and `credentials: "same-origin"`. The CSRF token
    travels in the form data from the row's `{% csrf_token %}`.
  - A response that is not ok, or not JSON, counts as not saved.
  - The failure text comes from `data-error` on the live line.
  - The JSON carries the finished, translated live line as `"line"`. The script sets it
    with `textContent` and never builds a sentence or a plural. The cap stays 1800
    bytes.
- **Ruling 691 — permissions and input, per method.**
  - The view takes GET, HEAD and POST only; anything else is 405.
  - GET needs view or change session, as today.
  - POST needs that plus `signups.change_signup`, checked before the body is read.
    Without it: 403.
  - `signup` must parse as an int and `arrived` must be exactly "0" or "1"; anything
    else is 400.
  - The sign-up is looked up as a confirmed sign-up of this session, else 404.
  - A tick or a no-show step on a cancelled session is 403.
  - A no-show step before the start is 400; the button is not only hidden, the server
    refuses too.
  - Only `signup`, `arrived` and `action` are read from the POST.
- **Ruling 692 — one atomic update.**
  - A tick is `filter(...).update(arrived_at=Coalesce(F("arrived_at"), Value(now)),
    no_show=False)`; an untick is `update(arrived_at=None)`.
  - No read-modify-write, so two simultaneous ticks keep the first time.
  - The JSON's counts are a fresh aggregate taken after the update.
- **Ruling 693 — «today» in «Demnächst».** The label «Anwesenheit erfassen» uses the day
  word's rule (`daywords.day_word`, "today" or "now"): it covers a session that starts
  today in Zurich time and one that is under way. All others keep «Anwesenheitsliste».
  The tests use explicit Zurich datetimes around midnight. `test_german_round3`'s pin
  on a future session holds.
- **Ruling 694 — the no-show step's count and repeat.**
  - The button's count is every confirmed family without `arrived_at`. It stays stable,
    and it matches the list.
  - The message counts the rows that changed to `no_show=True`:
    `filter(no_show=False, arrived_at__isnull=True).update(no_show=True)`.
  - A repeat that changes nothing shows the info «Nichts geändert: Alle ohne «Da» sind
    bereits als nicht erschienen markiert.».
  - After the step, a no-show POST redirects to the top of the list, not to a row.
- **Ruling 695 — hand corrections.**
  - The session page's `no_show` box and the sign-up list's actions leave `arrived_at`
    alone. The toggle shows `arrived_at` only.
  - The step of Ruling 678 sets `no_show` from `arrived_at` for the whole session.
    Running it again therefore overrides an earlier hand correction for that session.
    That is the point of the step, and the button names the step.
- **Ruling 696 — plurals (replaces §4's single row for the live line).**
  - German plural forms vary on one number. The live line is therefore three msgids:
    - `ngettext("%(n)d of %(total)d family", "%(n)d of %(total)d families", total)`;
    - `ngettext("%(n)d of %(total)d person", "%(n)d of %(total)d people", all)`;
    - `_("Here: %(families)s · %(people)s")`.
  - Each plural follows its total ("1 von 1 Familie", "5 von 8 Familien").
  - The button's count and the message are ngettext on their own count.
- **Ruling 697 — words.**
  - The button is `pgettext("attendance button", "Here")`, «Da».
  - The toggle's accessible name «Angekommen: %(name)s» and the field «angekommen um»
    keep «angekommen».
  - The existing column heading "Arrived" («Anwesend») stays, since the
    existing heading is pinned. The breadcrumb's last crumb is a new msgid,
    "Attendance" («Anwesenheit»).
  - The no-show button's msgid quotes with “…” and its German uses «…», as elsewhere.
- **Ruling 698 — the 44 px target, and how it is tested.**
  - The button has `min-inline-size: 44px; min-block-size: 44px`, inline-flex and
    centred.
  - The toggle cell's padding is `4px 8px` with `vertical-align: middle`, overriding
    the admin's top alignment.
  - The unit tests pin these declarations as strings. The real measurement at 390 wide,
    the no-sideways-scroll check and axe run in the builder's browser check, as manual
    steps; no browser harness is added to `tests/`.
- **Ruling 699 — the square on screen and on paper.**
  - The table gets class `can-tick` when toggles are shown. Then `.tick` is hidden on
    screen and the forms are hidden in print.
  - Without permission to tick, the page is today's page, with the square visible.
  - In print, the square of a family with `arrived_at` holds a ✓ (centred; line-height
    set).
  - The live line joins the print-hidden list.
- **Ruling 700 — breadcrumb and title.**
  - The breadcrumb copies the note page's pattern (`note.html`), with `opts =
    Session._meta`: Start › Anlässe › [session title, linked to its change page] ›
    Anwesenheit.
  - The page's `title` becomes "Attendance", with the session's title as `subtitle`, so
    the tab reads «Anwesenheit | …». The h2 «Anwesenheitsliste» stays.

## 6. Built (Rulings 700a–700h)

Where the build differs from or adds to §3 and §5, these record what was done.

- **Ruling 700a — moving a sign-up clears its tick.** When the sign-up's own page moves
  it to another session, `arrived_at` is cleared with `reminded_at`: the tick was for
  the old session's door. Calling off (Ruling 688) and this are the only admin paths
  that write it; every other admin save leaves it out (Ruling 686).
- **Ruling 700b — a step that only clears a mark is reported.** The no-show step says
  «Nichts geändert: …» only when neither update changed a row. When it only cleared
  `no_show` on a family with a tick (a hand correction, Ruling 695), it reports the
  success message with its count, «0 Familien als nicht erschienen markiert.», since
  something did change.
- **Ruling 700c — the toggle's name begins with its visible word (refines Rulings 673,
  697).** Axe reports `label-content-name-mismatch` (WCAG 2.5.3, Label in Name) for the
  name «Angekommen: Lina Roth» on a button that reads «Da», and Ruling 683 asks for no
  violation. The name is therefore `pgettext("attendance button", "Here: %(name)s")`,
  «Da: Lina Roth» once translated, and someone using voice control can say what they
  see. The msgid "Arrived: %(name)s" is not used.
- **Ruling 700d — the tab title.** `title` is "Attendance" and `subtitle` the session's
  title, as on the note page (Ruling 700). The admin's `base_site.html` puts the
  subtitle first, so the tab reads «[Titel] | Anwesenheit | [Verein]», like the note
  and cancel pages, not «Anwesenheit | …».
- **Ruling 700e — read-only pages.** Without `change_signup`, or on a called-off
  session, the list has no forms, no live line, no script and no no-show step, and the
  square stays on screen. It now holds a ✓ for a family with `arrived_at` on screen as
  in print; that square is `role="img"` with the name «Anwesend» (the column's existing
  msgid), and an empty square stays `aria-hidden`. «Dieser Anlass ist abgesagt.» shows
  to everyone who may see the list, in bold, under the h2. Every row has its
  `id="signup-<pk>"`, with or without toggles.
- **Ruling 700f — nobody signed up.** Without confirmed families there is no table, so
  there is no live line and no no-show step either, only «Noch niemand hat sich
  angemeldet.».
- **Ruling 700g — the view, concretely.** The URL takes GET, HEAD and POST through
  `require_http_methods` in `admin.py`, as the cancel URL does (Ruling 716n). An
  `action` other than `no_shows` is 400. On a called-off session a tick is 403 before
  the sign-up is looked up. The tick's update itself is the lookup: when it matches no
  confirmed sign-up of this session, the answer is 404. The no-show step's two updates
  run in one transaction. `_fields_but_reminded()` keeps its name.
- **Ruling 700h — the page, concretely.**
  - The name cell has `overflow-wrap: anywhere`, so a long name never makes the table
    wider than a phone. At 390 wide a long compound surname can break inside the word.
  - The toggle is a pill with a 2 px border in the button colour; pressed, it takes the
    button colours (`--button-bg`, `--button-fg`), as the admin's buttons do in each
    mode and look. The no-show button is the admin's `.button`, at least 44 px high,
    and wraps.
  - The script listens for `submit` on the document. If disabling the button during
    the request took the keyboard's focus away, it gives the focus back. It is 1625
    bytes.
  - Browser check (Chromium, 390 × 844 and 1280 × 900, light and dark): each toggle
    90.9 × 44 px, the no-show button 44 px high, nothing scrolls sideways; ticks save
    without a reload and survive one; a failed, non-ok or non-JSON answer shows «Nicht
    gespeichert …» and leaves the toggle as it was; without JavaScript the page comes
    back at the row; print shows the squares with ✓ and no buttons; axe finds no
    violation with and without permission to tick.

## 7. The browser check after landing (Ruling 890)

- **Ruling 890 — the step's count keeps up.**
  - At 390 px in German, ticking a family updated the live line to «Da: 1 von 4
    Familien», while the step's button still offered to mark «(4 Familien)».
  - A tick's JSON answer now also carries `step`, the button's finished text from
    `no_show_label()` (the same function the page uses), and `absent`. The script puts
    the text on the button and disables it at 0, so «Alle sind da – nichts zu
    markieren» appears without a reload.
  - `attendance.js` is 1777 bytes, under its 1800 cap.
  - The tests are in `tests/test_door_count.py`, and the JSON test's expected answer
    gained the two keys.

## The code review (Ruling 975)

- **Ruling 975 — the printed square follows a tick made without a reload.**
  - The script changed the button, the hidden input, the live line and the no-show step,
    but not the row's square. On paper, that square holds ✓ for every family that
    arrived (Rulings 680, 699).
  - So a list printed after ticks at the door, without a reload, showed empty squares for
    the families just ticked, and ✓ for a family just unticked.
  - After a saved tick, the script now writes ✓ into the row's `.tick`, or empties it.
  - On a page where the organiser can tick, the square is shown only on paper. Its
    `role="img"` and label from the page load stay as they were: hidden on screen,
    nothing reads them.
  - `attendance.js` is 1960 bytes. Its cap goes from 1800 to 2000.
  - Tests: two node tests in `tests/test_at_the_door.py` run the script against a
    stand-in page. Both failed before the fix.
