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
EOF
git add docs/superpowers/specs/2026-12-16-tell-families-design.md; git commit -q -m "Round 45 spec: tell families with care (Rulings 658-670), from the organiser critique

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J"; for i in 1 2 3 4; do git push -q -u origin claude/brave-euler-0s28qv && break || sleep $((2**i)); done; git log --oneline -1