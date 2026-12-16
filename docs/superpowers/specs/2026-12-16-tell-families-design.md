# Round 45: tell families with care

The organiser side. Two actions email every family of a session at once: calling a session
off, and changing its time or place. Today one runs from a list action without a question,
and the other runs silently on Save. This round asks first, says who will hear and who
will not, and reports after.

## 1. Why

A design critique of the organiser pages (390 and 1440 wide, German, demo data) rated
these the two critical findings.

- **Cancelling.** The only way is the list action «Ausgewählte Anlässe absagen», then
  «Ausführen». It runs at once and emails every confirmed and waiting family.
  - There is no count, no undo, and the row's checkbox is 13 px on a phone.
  - The session page itself shows only a read-only «Abgesagt am: –».
- **Changing time or place.** Saving a changed start or place emails every confirmed and
  waiting family and clears their late-deregistration marks
  (`save_related` → `services.session_changed`).
  - Nothing warns before Save, and Django's ordinary success message follows.
  - A typo fixed in «Ort» emails everyone.
- **Families without an email address.** These are sign-ups an organiser entered by
  hand. Both actions skip them without a word (`EmailNotifier.send` returns when the
  address is empty), so nobody tells them.

Guides on calling events off agree:
- state the cancellation plainly, with a short reason;
- say what happens next;
- keep the message the same everywhere it appears.

Sources:
- [Eventtia, how to write an event cancellation email](https://www.eventtia.com/how-to-write-an-event-cancellation-email/)
- [Eventbrite, gracefully cancel an event](https://www.eventbrite.co.uk/blog/gracefully-cancel-event-ds00/)
- [The Events Calendar, cancellation announcements](https://theeventscalendar.com/blog/event-cancellation-announcement-examples/)

The «Beispiele entfernen» page already shows the pattern to reuse: it says exactly what
will happen, offers one red button that names the action, and a plain way back.

## 2. What changes

- A confirmation page for calling a session off. It is reached from a new button on the
  session page and from the list action. It holds an optional short reason, which goes
  into the email and onto the families' session page.
- On the session page, a note appears when the start or the place is edited. It says
  how many families will get an email and offers «only a correction, send no email».
- After either action, a report: how many families were told, who could not be told by
  email, and whose email failed.

## 3. Rulings

- **Ruling 658 — who is told.**
  - The families told are the confirmed and waiting sign-ups. This is the set that
    `_notify_attending` emails today, and it does not change.
  - Among them, those with an empty email address are "families without an address".
    They are named by their sign-up name on both confirmation surfaces and in both
    reports.
  - A new `services.attending(session)` returns the queryset; `_notify_attending`, the
    page and the note all use it, so the count can never disagree with the send.
- **Ruling 659 — the cancel page.**
  - A new admin view `admin:signups_session_cancel` at `<pk>/cancel/`. It needs the
    change permission, like the list action.
  - GET shows:
    - the title, the day and time (the same formatting as the attendance list);
    - «4 Familien erhalten eine E-Mail.» (ngettext);
    - when some have no address: «Ohne E-Mail-Adresse – bitte selbst informieren:»
      followed by the names as a list;
    - when nobody is signed up: «Niemand ist angemeldet. Es wird keine E-Mail
      gesendet.»;
    - a reason field (Ruling 661);
    - the red button «Ja, absagen und 4 Familien informieren» (ngettext; with nobody
      to tell: «Ja, absagen»);
    - «Abbrechen», which returns to the session page.
  - POST cancels through `services.cancel_session`, then redirects to the session page
    with the report (Ruling 663).
  - A session already cancelled redirects to its page with an info message «Dieser
    Anlass ist bereits abgesagt.». A session that has already started (starts_at in
    the past) gets the same treatment with «Dieser Anlass hat bereits begonnen.». The
    model allows cancelling a past session, but nobody needs to be told about it.
  - The breadcrumb is «Start › Anlässe › [Titel] › Absagen».
- **Ruling 660 — where the button is.**
  - On the session page's top tools, last, «Anlass absagen …» links to the cancel page.
    It shows only when the session is saved, not cancelled, has not started, and the
    user has the change permission.
  - The admin's `.object-tools` links are all one style. This one gets a class
    `cancel-session` styled in the session admin CSS as the admin's delete colour
    (`var(--delete-button-bg)`) with white text. It is the only red one, so it is never
    mistaken for Copy or Attendance.
  - The ellipsis says that a question follows.
- **Ruling 661 — the reason.**
  - `Session.cancel_reason`: `TextField(_("reason for calling off"), blank=True,
    max_length=300)`. Migration signups 0014 (or the next free number).
  - On the cancel page it is a textarea of three rows, labelled «Grund (freiwillig)»,
    with the help text «Steht in der E-Mail und auf der Seite des Anlasses, z. B.
    «Wegen Schnee fällt der Waldnachmittag aus.»».
  - It is stripped, and whitespace runs are collapsed to single spaces (as
    `normalise_note` does).
  - It is set before the emails are built, so each email carries it.
  - The admin shows it read-only next to «Abgesagt am» once the session is cancelled.
    It is never editable afterwards: the families have already read it.
- **Ruling 662 — the reason, where families see it.**
  - The cancelled email gains one paragraph after «Leider findet dieser Anlass nicht
    statt:» and the facts, only when there is a reason. In text it is the reason as
    typed; in HTML it is an escaped `<p>`.
  - The families' session page puts it in the cancelled notice, after the existing
    sentence, as its own `<p>`.
  - The same text appears in both, so the message is consistent across channels.
  - The calendar entry (`.ics`) of a cancelled session already says
    STATUS:CANCELLED; the reason is not added there (Ruling 670).
- **Ruling 663 — the report after cancelling.**
  - Success: «Abgesagt. 4 Familien wurden per E-Mail informiert.» (ngettext). With
    nobody to tell: «Abgesagt.».
  - When some have no address: a warning «Ohne E-Mail-Adresse, bitte selbst
    informieren: Lina Roth, Marco Keller.» (names joined with ", ").
  - Failed sends keep the existing `_warn_failed` warning.
- **Ruling 664 — the list action asks too.**
  - `cancel_sessions` returns an intermediate page, the same template in its
    several-sessions form, the way Django's own delete-selected does. It lists each
    selected session that can be cancelled, with its family count and the names
    without an address, plus one reason field for all.
  - Sessions already cancelled or already started are listed apart as «Wird nicht
    geändert:» and are skipped.
  - The page posts back to the changelist with `action=cancel_sessions`, the selected
    pks and `post=yes`. Then the action cancels and reports one combined message:
    «2 Anlässe abgesagt. 7 Familien wurden per E-Mail informiert.»
  - If nothing selected can be cancelled, the action returns no page and shows
    «Keiner der gewählten Anlässe kann abgesagt werden.».
- **Ruling 665 — a change of time or place says what Save will do.**
  - On the change page of a session that has families to tell and is not cancelled,
    a block sits after the fieldset holding the start. It is hidden with the `hidden`
    attribute and holds:
    - «Beim Speichern erhalten 4 Familien eine E-Mail über die neue Zeit oder den
      neuen Ort.» (ngettext);
    - the names without an address, as in Ruling 659;
    - a checkbox `just_a_correction`, labelled «Nur eine Korrektur – keine E-Mail
      senden».
  - A small script (Ruling 668) removes `hidden` as soon as the start's date or time
    input or the place input differs from its initial value, and hides the block again
    when all three are back.
  - Without the script the block stays hidden and the box stays unticked, which is
    today's behaviour.
- **Ruling 666 — only a correction.** `just_a_correction` is a non-model field on the
  session form (BooleanField, not required, initial False).
  - When it is ticked and the start or the place changed, `save_related` neither emails
    the families nor clears the late marks: nothing has really changed for them. It
    still moves up waiting families and updates reminders exactly as today.
  - The message is «Gespeichert. Die Familien wurden nicht informiert (nur eine
    Korrektur).»
  - When nothing relevant changed, the box is ignored.
- **Ruling 667 — the report after a change.** When families were emailed about a
  change, the success message is «Die neue Zeit oder der neue Ort wurde 4 Familien per
  E-Mail mitgeteilt.» (ngettext). The names without an address follow as a warning, as
  in Ruling 663. Django's own «wurde erfolgreich geändert» message still comes first.
- **Ruling 668 — the script.** `signups/static/signups/admin-change-note.js` is loaded
  only on the session change page through the admin's `Media`. It has no dependencies
  and a size cap of 1500 bytes.
  - It watches `input` and `change` events on `#id_starts_at_0`, `#id_starts_at_1` and
    `#id_place`, comparing each to its `defaultValue`.
  - Django's calendar and clock shortcuts set `.value` and fire `change`, so they count.
- **Ruling 669 — accessibility.**
  - The block has `role="status"` only while it is shown, so the sentence is announced
    once, when it appears.
  - The checkbox has a real label.
  - On the cancel page, the button meets 44 px height at 390 wide, and the reason
    textarea is labelled.
- **Ruling 670 — not in this round.**
  - An undo after cancelling. The emails are gone, so an undo would need a second
    email («findet doch statt»); that is a round of its own.
  - Preset reasons.
  - The reason in the calendar feed.
  - A preview of the email: the note feature has one, and the cancel email is short.
  - The other organiser findings (attendance at the door, the session page's layout,
    lists that fit a phone, quicker dates) are later rounds.

## 4. Words

| English | German |
|---|---|
| Call off session … | «Anlass absagen …» |
| Call off | «Absagen» (breadcrumb) |
| %(n)d family gets an email. / %(n)d families get an email. | «%(n)d Familie erhält eine E-Mail.» / «%(n)d Familien erhalten eine E-Mail.» |
| No email address – please tell them yourself: | «Ohne E-Mail-Adresse – bitte selbst informieren:» |
| Nobody is signed up. No email is sent. | «Niemand ist angemeldet. Es wird keine E-Mail gesendet.» |
| Reason (optional) | «Grund (freiwillig)» |
| reason for calling off | «Grund der Absage» |
| The reason's help text | «Steht in der E-Mail und auf der Seite des Anlasses, z. B. «Wegen Schnee fällt der Waldnachmittag aus.»» |
| Yes, call off and tell %(n)d family / families | «Ja, absagen und %(n)d Familie informieren» / «… %(n)d Familien informieren» |
| Yes, call off | «Ja, absagen» |
| This session is already called off. | «Dieser Anlass ist bereits abgesagt.» |
| This session has already started. | «Dieser Anlass hat bereits begonnen.» |
| Called off. %(n)d family / families told by email. | «Abgesagt. %(n)d Familie wurde per E-Mail informiert.» / «… %(n)d Familien wurden …» |
| Called off. | «Abgesagt.» |
| No email address, please tell them yourself: %(names)s. | «Ohne E-Mail-Adresse, bitte selbst informieren: %(names)s.» |
| Not changed: | «Wird nicht geändert:» |
| %(n)d sessions called off. | «%(n)d Anlässe abgesagt.» (ngettext) |
| None of the selected sessions can be called off. | «Keiner der gewählten Anlässe kann abgesagt werden.» |
| When you save, %(n)d families get an email about the new time or place. | «Beim Speichern erhalten %(n)d Familien eine E-Mail über die neue Zeit oder den neuen Ort.» (ngettext) |
| Only a correction – send no email | «Nur eine Korrektur – keine E-Mail senden» |
| Saved. The families were not told (only a correction). | «Gespeichert. Die Familien wurden nicht informiert (nur eine Korrektur).» |
| The new time or place was sent to %(n)d families by email. | «Die neue Zeit oder der neue Ort wurde %(n)d Familien per E-Mail mitgeteilt.» (ngettext) |

The main session adds the German after landing and proves it red first. The English
list action label «Cancel selected sessions» stays.

## 5. Tests (minimum)

- `services.attending` matches what `_notify_attending` emails: confirmed and waiting
  only, cancelled sign-ups excluded.
- Cancel page:
  - GET shows the count, the names without an address and the right button text;
  - POST cancels, stores the stripped reason, sends one email per family with an
    address (with the reason in text and HTML, escaped), and redirects with the report;
  - already cancelled and already started both redirect with their message;
  - it needs the change permission (403 without);
  - it never cancels on GET.
- The button shows only under the conditions of Ruling 660.
- The list action:
  - the first POST renders the page and cancels nothing;
  - the confirming POST cancels only what can be cancelled and reports once;
  - nothing cancellable gives the message and no page.
- The families' page shows the reason inside the cancelled notice, escaped, and nothing
  extra without one.
- A change with the box unticked emails as today. With it ticked, no email, late marks
  kept, and moving up still runs. Without a relevant change the box is ignored.
- The note block is present (hidden) only when there are families and the session is
  not cancelled. Its count and names are right.
- The script: size cap, loaded only on the session change page, and the three ids it
  watches exist on that page.
- The reason is read-only in the admin once set.

## 6. The builder check (Rulings 701–716)

A read-only builder check ran against HEAD and round 43's finished worktree. Its
findings, decided. Where they differ from §3, these win.

- **Ruling 701 — a permission hole, closed.** `cancel_sessions` has no `permissions=`,
  so today a view-only staff user can call sessions off from the list. The action
  becomes `@admin.action(description=…, permissions=["change"])`. The cancel view checks
  `self.has_change_permission(request)` and raises `PermissionDenied` (403). The red
  button shows only with that permission. A test covers a view-only user: no action in
  the dropdown, and 403 on the page.
- **Ruling 702 — when a session can still be called off (replaces Ruling 659's
  "already started").**
  - Calling off is refused only once the session has taken place (`ends_at <= now`),
    with «Dieser Anlass hat bereits stattgefunden.».
  - A session that is under way, such as a snow day noticed five minutes in, can still
    be called off, as the list action allows today. Calling off also clears the
    no-show and late marks, which is right at that moment.
  - The button, the page and the list action use one predicate. It is a model method
    `Session.has_taken_place(now=None)`.
- **Ruling 703 — services keep their shape.**
  - `session_changed` and `cancel_session` still return the number of failed sends;
    existing tests pin that.
  - `cancel_session(session, now=None, *, reason="")` stores the reason and the time
    with one guarded update before any email is built:
    `Session.objects.filter(pk=…, cancelled_at__isnull=True).update(...)`. If no row
    changed, another request got there first, and it returns 0 without sending.
  - The views compute `services.attending(session)` once and derive the count told and
    the names without an address from that same list. "Told" is the number with an
    address minus the failed sends.
  - The submit button is disabled on submit, as the note page does (Ruling 253).
- **Ruling 704 — the cancelled email, byte for byte.** Hash tests pin the cancelled
  email. Without a reason, the text and HTML output must stay identical: no stray
  newline or space from the new `{% if %}`. With a reason, the text gets the reason as
  its own paragraph before «Sie müssen nichts tun.», and the HTML gets one escaped
  `<p>` at the same place.
- **Ruling 705 — the reason field.**
  - `Session.cancel_reason` is `editable=False`, so it never appears in a generic form.
    It shows through `readonly_fields` only when the session is cancelled.
  - It is not added to the copied fields: a copy is never called off.
  - The cancel page uses its own `forms.Form`. Its `CharField(max_length=300,
    required=False)` collapses whitespace in `to_python`, before the length check. An
    error shows on the page.
- **Ruling 706 — where the reason shows to families (refines Ruling 662).**
  - Round 43 moved the cancelled notice right after the h1. The notice becomes `<div
    class="notice notice-bad">` holding the icon and a `<div>`. That `<div>` holds the
    existing sentence's `<p>` and, with a reason, `<p class="cancel-reason">`. A `<p>`
    is never nested in a `<p>`.
  - The manage page (which the email links to) shows the same reason, through a
    shared include `signups/_cancel_reason.html`. The door poster does not.
- **Ruling 707 — the shortcuts do not fire events (corrects Ruling 668).**
  - Django's calendar, clock, «Heute» and «Jetzt» set `.value` and fire nothing.
  - The script listens to `input`, `change`, `focusin`, `focusout` and `click` on the
    form, and re-checks in a `setTimeout(…, 0)`. It also checks once on load, because
    browsers restore typed values on reload and back.
- **Ruling 708 — the baseline is the saved session, not `defaultValue`.**
  - After a failed save, `defaultValue` is the typed value. So the note block carries
    `data-saved-date`, `data-saved-time` and `data-saved-place`, formatted as the
    widgets render them, from the saved object.
  - When the form comes back bound with `starts_at` or `place` in `changed_data`, the
    block is rendered already shown.
- **Ruling 709 — where the note and the script go.**
  - The block sits in `{% block submit_buttons_bottom %}`, just above the save row.
    That is where the decision is made, and the start's fieldset has no end of its own
    to hang it on.
  - The block's style adds `[hidden]{display:none !important}` for the admin CSS.
  - The script is a `<script defer>` in the change form's `extrahead`, only when
    `change` and the block is rendered. There is no `Media` class: one would load the
    script on the add page and the list too.
  - There is no separate session admin CSS file. The red button's rule goes in the
    change form's existing `<style>`:
    `.object-tools a.cancel-session:link, .object-tools a.cancel-session:visited {background: var(--delete-button-bg)}`,
    and on `:hover` and `:focus`, `var(--delete-button-hover-bg)`.
- **Ruling 710 — the live region.** A permanent, empty `<div role="status">` wraps the
  block. The script toggles the hidden inner block inside it, so screen readers
  announce it when it appears.
- **Ruling 711 — the correction box on the form.**
  - `just_a_correction` is declared on `SessionAdminForm`. It is deleted in `__init__`
    on the add page and for users without the change permission, as `new_category` is.
  - It is rendered by hand in the note block.
  - `changed_data` drops it, so Django's history never logs it, and a ticked box alone
    does not count as a change.
  - `save_related` reads it from `form.cleaned_data`.
- **Ruling 712 — messages come after Django's.**
  - Django adds its own «… wurde erfolgreich geändert» in `response_change`, after
    `save_related`. So `save_related` stores the outcome on the request (told, names
    without an address, failed). `response_change` calls `super()` first, then adds the
    Ruling 667 message, the names warning and `_warn_failed`.
  - The correction message is the info «Die Familien wurden nicht informiert (nur eine
    Korrektur).», with no "Saved." in front, because Django already says that.
  - The moved-up report stays where it is.
- **Ruling 713 — the list action's page, exactly.**
  - It posts back to the changelist with `{% csrf_token %}`, one hidden
    `_selected_action` per session that can be called off (`unlocalize`), exactly one
    `action=cancel_sessions`, `post=yes`, and the reason. This mirrors Django's own
    delete-selected confirmation.
  - The confirming POST checks again which sessions can be called off, from fresh rows,
    and reports the actual numbers.
  - The button counts sign-ups across the sessions; a family in two sessions counts
    twice.
  - A family count of 0 gives «Ja, absagen».
- **Ruling 714 — names, capped.**
  - The cancel page lists every name without an address in a `<ul>`.
  - Messages use the existing `names_of()` cap (notes.py, at most 20).
  - The message reuses the note feature's existing msgid "No email address, please tell
    them yourself: %(names)s". No near-duplicate is added.
  - Failed sends stay a count, as `_warn_failed` gives today; they are not named.
- **Ruling 715 — who is never told.** Unconfirmed sign-ups (pending) are not in
  `attending()`: they never hear of a change or a cancellation, as today. The confirm
  link of a pending sign-up for a cancelled session already shows the cancelled page.
- **Ruling 716 — smaller points.**
  - The cancel page's buttons are at least 44 px tall at 390 wide. Its own `<style>`
    sets them, and «Abbrechen» uses `class="button cancel-link"` with the existing
    "Cancel" msgid.
  - The breadcrumb copies the note page's block, with the session's title alone.
  - A nonexistent pk is a 404.
  - The cancel view does nothing on GET or HEAD; only POST cancels.
  - The unused msgid "The selected sessions were cancelled." goes.
  - English copy in round 45 says "called off" throughout; the existing action label
    stays.
  - A test confirms `makemigrations --check` passes after the migration (0014).

## 7. Built (Rulings 716a–716q)

Where the build differs from or adds to §3 and §6, these record what was done.

- **Ruling 716a — the reports are built from sentences.** «Called off.» or «%(n)d
  sessions called off.» (ngettext, with a singular) comes first, and «%(n)d families
  were told by email.» (ngettext) is added when anyone was told. So there is no single
  "Called off. %(n)d families told by email." msgid. When nobody was told, the message
  is «Called off.» alone. After a change, «The new time or place was sent to …» shows
  only when at least one family was told.
- **Ruling 716b — the names message.** It reuses the note msgid "No email address,
  please tell them yourself: %(names)s" and adds the full stop in code (Ruling 714).
- **Ruling 716c — the cancel page's headings.** The h1 is «Call off» and the session's
  title is the subtitle (h2), as on the admin's other pages. In the list's form, each
  session has its own h2.
- **Ruling 716d — one module.** The cancel page, its form, the families' counts and the
  reports live in `signups/calling_off.py`. `admin.py` keeps the URL, the view's
  permission check and the action, and delegates.
- **Ruling 716e — the guarded update, from the caller's side.** `cancel_session`
  normalises the reason itself too. A request that loses the guarded update leaves its
  instance unchanged, so the view sees `not session.is_cancelled` and says «This
  session is already called off.» instead of reporting.
- **Ruling 716f — `attending()` read after calling off.** The views read
  `services.attending(session)` once, after `cancel_session`, for the report. Nobody
  can join or leave a session that is called off, so it is the same list the emails
  went to.
- **Ruling 716g — the script listens on the document (refines Ruling 707).** The
  calendar and clock boxes hang from `<body>`, outside the form, so their clicks never
  reach the form. The script listens on `document` to `input`, `change`, `focusin`,
  `focusout` and `click`, re-checks in `setTimeout(…, 0)`, checks once on load and
  again on `pageshow`. It trims the values and reads «14:00:00» as «14:00». It is
  1203 bytes.
- **Ruling 716h — the note's style.** The hidden rule is scoped:
  `.change-note[hidden] { display: none !important; }`. The note's rules are written
  only when the note is. The note uses the admin's warning colours.
- **Ruling 716i — no site.css change.** The families' notice puts the sentence and the
  reason in the existing `status` class (grid gap, paragraphs without margin).
- **Ruling 716j — the include holds the whole notice.** `signups/_cancel_reason.html`
  is the whole `<div class="notice notice-bad">`, icon included. The session page and
  the manage page include it in place of the old `<p>`.
- **Ruling 716k — one warning for failed sends after a change (refines Ruling 712).**
  When the start or the place changed, the failed moved-up emails are counted in the
  same one warning as the failed change emails, after Django's message
  (`test_waiting_admin` pins one warning). The moved-up names stay where they were.
  Without a change of start or place, the moved-up failures are warned as before.
- **Ruling 716l — the correction message needs families.** «The families were not
  told (only a correction).» shows only when there were families to tell.
- **Ruling 716m — the note with nobody to email.** The note shows when anyone is
  signed up, even if none has an address: it then says 0 families get an email and
  names those to tell.
- **Ruling 716n — the cancel URL takes GET, HEAD and POST only.** Other methods get
  405.
- **Ruling 716o — date order.** The list's page lists the sessions by start, then pk.
- **Ruling 716p — «Not changed:».** Each skipped session shows its title and its day
  and time.
- **Ruling 716q — axe.** The only finding on the change page, an empty
  `<th class="original">` in the inline's table head, is Django's own `tabular.html`
  and was there before this round. The cancel pages and the families' pages have none.

## 8. The code review (Rulings 880–886)

A code review of rounds 42–45 (`4cb308b..809b4e4`) found nothing serious in permissions,
CSRF, escaping, plurals, `time_range`, the motion sheet or the sign-up bar. It found six
edges in this round. Each gets a ruling and a test that fails first.

- **Ruling 880 — a Save never undoes a call-off.**
  - The change form reads the session without a lock and writes every column back. On
    Postgres, a Save that started before another organiser called the session off
    would make it live again, reason and all.
  - So:
    - `SessionAdmin.save_model` saves a changed session with `update_fields` set to
      every field except `cancelled_at` and `cancel_reason`. Neither is on the form, so
      nothing the organiser did is lost.
    - `save_related` re-reads `cancelled_at` and `cancel_reason` before it decides on
      the "changed" email. A session called off in the meantime gets no "changed"
      email, and no move-up emails either: `move_up` already refuses a cancelled
      session, and now sees it as one.
    - `cancel_session` calls `session.refresh_from_db()` after a successful claim,
      inside the transaction. The cancellation email then carries the time and place
      as stored, even if a Save changed them a moment before.
  - **Tests:**
    - a Save built from a stale, live copy leaves a called-off session called off,
      with its reason;
    - no "changed" email for it;
    - the cancellation email carries the place stored after a concurrent Save. Both
      are simulated by changing the row between reading and saving.
- **Ruling 881 — «Nur eine Korrektur» keeps the map pin.** A typo fixed in the place is
  not a new meeting point (Ruling 666). `clean()` keeps `map_link` when the box is
  ticked, and the "map link removed" warning is not shown. Unticked, Ruling 135 stands.
- **Ruling 882 — the note says what it cannot count.**
  - The note counts the families as they are saved now. When anything in the sign-ups
    table below has been changed in the same form, the note adds: «Änderungen an den
    Anmeldungen unten sind hier nicht mitgezählt.» ("Changes to the sign-ups below are
    not counted here.")
  - The text reaches the script through a `data-` attribute. The report after Save
    stays the exact count.
- **Ruling 883 — the script and the server agree on "changed".**
  - **The script:**
    - compares times by hours, minutes and seconds as numbers ("9:00" = "09:00:00");
    - compares dates by year, month and day as numbers. A four-digit first group is
      year-month-day, otherwise day-month-year. A two-digit year is 20yy, as Django's
      `%y` reads it.
  - **The server:**
    - takes the place's stored value without surrounding spaces as the form's initial
      value, so a place stored with spaces (shell, import) is not "changed" by every
      Save;
    - `Session.save()` strips the place, so new rows never carry spaces.
  - `admin-change-note.js` stays within its 1500-byte cap.
- **Ruling 884 — the test stands on its own.**
  `test_the_reason_field_is_not_editable_and_never_copied` reads the English label
  inside `translation.override("en")`, so it passes when its file runs alone.
- **Ruling 885 — a long reason wraps.** In `site.css`:
  - `.notice>div{min-width:0}`, so the reason's block can shrink;
  - `.cancel-reason{overflow-wrap:anywhere}`.

  A 300-character unbroken reason causes no sideways scroll at 390 px; this is checked in
  the browser.
- **Ruling 886 — not changed.** The review's other checks hold. A row lock for every
  Save was considered and refused: `update_fields` closes the gap without holding a lock
  while emails go out.

## The code review (Ruling 976)

- **Ruling 976 — in English, a month-first date could hide the note. Round 49 settles it.**
  - The note's script reads a date whose first number isn't four digits as day first
    (Ruling 883). Django's English formats also take `06/05/2027` as month first. Typing
    that on the English page changed the date on Save while the note stayed hidden, with
    its "Only a correction" box inside it.
  - The German page was never affected: its formats are day first.
  - Round 49 replaces the date box with the browser's own date field. Its value is always
    `YYYY-MM-DD` in every language, and the script reads that as it is. So the fix is round
    49's, and its test is written when round 49 lands.
