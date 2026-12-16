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
