# Reminder before the deadline — design (round 9)

Status: approved by the controller (no questions to the user, per their
instruction; every open point is settled by a numbered Ruling).

## 1. Problem

Families sign up days or weeks ahead. Some forget; others know they cannot
come but forget to deregister. Their place is lost: the waiting list cannot
move up, and the organiser counts chairs for nobody. Clubs today send
reminders by hand in group chats.

## 2. What families get

One email per sign-up with a place, shortly before the deregistration
deadline (the session's cancellation cutoff):

> **Reminder: Kinderturnen**
>
> Hello Anna,
>
> A reminder: you have a place in this session.
>
> | When | Saturday, 19 December 2026, 10:00–11:30 |
> | Where | Turnhalle Dorf |
> | Your sign-up | Adults: 1 · Children: 2 |
>
> If you cannot come, please deregister by Friday, 18 December 2026, 10:00,
> so the next family can have the place:
>
> [Change or deregister]
>
> Please note: deregistering less than 24 hours before the start, or not
> turning up, is recorded.

Themed like every other email (club colours, font, logo; the same HTML
frame and plain-text part).

## 3. Rulings

- **Ruling 68 — who.** Sign-ups with a place (`CONFIRMED`) and an email
  address, of sessions that are not cancelled, not examples, and not yet
  started. Waiting, pending and cancelled sign-ups get none (waiting ones
  are told when they move up). Sign-ups an organiser entered without an
  email get none.
- **Ruling 69 — when.** From 24 hours before the session's deadline
  (`cutoff_at − 24 h`, `cutoff_at = starts_at − cutoff_hours`) until the
  start. With the default 24-hour cutoff that is 48 hours before the
  start. The family can still deregister without it being recorded, and the
  place reaches the waiting list in time. With a cutoff of 0 hours it is
  24 hours before the start.
- **Ruling 70 — not twice in a row.** A sign-up that got its place inside
  that window (`confirmed_at ≥ cutoff_at − 24 h`: signed up late, or moved
  up from the waiting list) gets no reminder: the confirmation or moved-up
  email with the same facts has just gone out.
- **Ruling 71 — once.** `Signup.reminded_at` (new, nullable, not editable).
  A run claims each sign-up with a conditional update
  (`reminded_at IS NULL AND status = CONFIRMED` → `reminded_at = now`) and
  sends only when the claim succeeded, so two overlapping runs never send
  twice. A failed send clears the claim, so the next run tries again (until
  the start).
- **Ruling 72 — a changed time.** When an organiser changes the time or
  place (`services.session_changed`), the change email goes out as today.
  `reminded_at` of the session's sign-ups is then set to `None` when the
  new reminder window has not opened yet (the reminder follows the new
  time), else to now (the change email, sent just now, counts as the
  reminder). One `UPDATE`.
- **Ruling 73 — running it.** `python manage.py send_reminders`, scheduled
  hourly with cron next to the daily purge (README). Idempotent and safe to
  run more often. It prints "Sent N reminders." and, when sends failed,
  "N could not be sent." (stderr, exit status 1, so cron mails the
  operator). `--dry-run` prints how many would go and sends nothing.
  No scheduler inside the web process (gunicorn has several workers and
  restarts; cron is the one dependable clock, and the purge already uses
  it).
- **Ruling 74 — the email.** Subject "Reminder: {title}"; the preheader is
  the existing when-and-where line. Body as in §2. Before the deadline the
  sentence names the deadline ("If you cannot come, please deregister by
  {deadline}, so the next family can have the place:"); after it (a late
  run) the existing sentence "If you cannot come after all, please
  deregister so the next family can have the place:". The button and the
  note about late deregistration are the existing strings. The deadline is
  shown in the club's time zone as `l, DATE_FORMAT, H:i`.
- **Ruling 75 — organisers see it.** The sign-up's organiser page shows
  "Reminder sent" (`reminded_at`, read-only) next to "on the waiting list
  since". No new list column (the list is wide already).
- **Ruling 76 — privacy.** The privacy page's "Email" section gains one
  sentence: "Before a session you have a place in, we send you one
  reminder." `reminded_at` is deleted with the sign-up (no change to the
  purge).
- **Ruling 77 — no switch.** There is no per-session or per-club switch:
  a club that does not want reminders does not schedule the command. The
  README says so. (YAGNI; a switch can come when a club asks.)

## 4. Design details

- Migration `signups/0005_signup_reminded_at`: `reminded_at =
  DateTimeField(_("reminder sent"), null=True, blank=True, editable=False)`.
- `signups/reminders.py`:
  - `reminder_opens_at(session)` → `session.cutoff_at − 24 h`.
  - `due_reminders(now)` → list of sign-ups: query 1 the candidate sessions
    (`cancelled_at` null, `is_example` false, `starts_at > now`), keep those
    with `reminder_opens_at(s) ≤ now` in Python (the cutoff is per session);
    query 2 their `CONFIRMED` sign-ups with an email, `reminded_at` null,
    and `confirmed_at < reminder_opens_at(session)` (checked in Python,
    session attached without another query).
  - `send_reminders(now=None, dry_run=False) → (sent, failed)`: claim,
    build `messages.REMINDER`, send through `get_notifier()`, release the
    claim on `NotificationError`.
- `signups/messages.py`: `REMINDER = "reminder"`; `build_message` adds
  `before_cutoff` (`timezone.now() < session.cutoff_at`) for this kind.
- Templates `signups/email/reminder_subject.txt`, `reminder_body.txt`,
  `reminder_body.html`, built like `moved_up_*` (facts with the party).
- `signups/management/commands/send_reminders.py` with `--dry-run`.
- `signups/services.py` `session_changed`: Ruling 72.
- `signups/admin.py` `SignupAdmin`: `reminded_at` in `fields` and
  `readonly_fields`.
- `signups/templates/signups/privacy.html`: Ruling 76.
- README: the cron line, what families get, Ruling 77.

## 5. Tests (high level)

- Due: a confirmed sign-up is due exactly from `cutoff_at − 24 h` (one
  second before: not due); not after the start; cutoff 0 and cutoff 72
  both work; cancelled session, example session, waiting, pending,
  cancelled sign-up, empty email, already reminded: not due; confirmed
  inside the window: not due; a late cancel that rejoined (old
  `confirmed_at`): due.
- Once: running twice sends once; a failing notifier clears the claim and
  the next run sends; a claim lost to another run (simulate by setting
  `reminded_at` between selection and claim) sends nothing.
- Email: subject, German by default, both deadline sentences, the manage
  link, party size, the club's theme in the HTML part, the plain-text part.
- `session_changed`: window not open → cleared; open → set; the change
  email still sent.
- Command: output counts, `--dry-run` sends nothing and claims nothing,
  failures go to stderr with exit status 1.
- Admin: the field shows read-only; the stale-page check still passes
  (the field is not a form field).
- Privacy page shows the sentence (German too).
- Query count of `due_reminders` is constant (2) for 3 and for 30 sign-ups.

## 8. Builder check amendments (binding; they win over earlier sections)

The builder check (sonnet, read-only) found three blockers and eight points
to fold in. All are settled here.

1. **Silent when idle (Ruling 73 amended).** Cron mails any output, and the
   command runs hourly. It prints nothing when nothing was sent and nothing
   failed; "Sent N reminders." only when N > 0; failures as "N could not be
   sent." on stderr, then exit status 1 (`CommandError`). `--dry-run` always
   prints "N reminders would be sent." and claims nothing.
2. **"Just notified" is recorded, not guessed (Ruling 70 replaced).** The
   confirm link sends no email (the confirmation email goes out at sign-up),
   an organiser's sign-up sends none, and a rejoin after a late cancellation
   keeps the old `confirmed_at`. So `confirmed_at` says nothing about the
   last email. New rule: `services._give_place` (confirm, move up, rejoin)
   sets `reminded_at = now` when the reminder window is already open
   (`now ≥ reminder_opens_at(session)`), else `None`. A family that just
   acted, or just got the moved-up email, gets no reminder on top; one that
   gets its place before the window gets the reminder later. Organiser paths
   in the admin never set it, so a family an organiser entered with an
   email inside the window gets the reminder (its only email).
   `due_reminders` has no `confirmed_at` condition at all (this also removes
   the crash on `confirmed_at = None`).
3. **The window ends at the deadline (Ruling 69 amended).** Reminders go
   out in `[cutoff_at − 24 h, cutoff_at)`. After the deadline a reminder
   would ask for a deregistration that is recorded as late. There is one
   deadline sentence only; `before_cutoff` and the late variant are dropped;
   `build_message` does not change apart from the new kind. A run that
   misses the whole window (server down for a day) sends nothing for it.
4. **A moved time or deadline (Ruling 72 replaced).** `session_changed` is
   called only when the start or the place changed
   (`SessionAdmin.save_related`), and not for a change of `cutoff_hours`.
   New rule, in `SessionAdmin.save_related`: when `starts_at` or
   `cutoff_hours` changed and the new window has not opened yet, the
   session's `CONFIRMED` sign-ups get `reminded_at = None` (one `UPDATE`):
   the reminder follows the new time. When the window is already open,
   nothing changes: a family already reminded got the change email; one not
   yet reminded gets its reminder at the next run, with the new details and
   the deadline (useful right after a change). A change of place alone does
   not touch `reminded_at`. `_notify_attending` is unchanged.
5. **A sign-up moved to another session** (`SignupAdmin.save_model`, where
   `old_session_id != obj.session_id`): `reminded_at = None`; the new
   session's window decides. The family hears nothing else about the move,
   so a reminder for the new session is welcome.
6. **Claim and release (Ruling 71 detailed).** Claim:
   `filter(pk=…, reminded_at__isnull=True, status=CONFIRMED).update(reminded_at=now)`
   → send only when it returns 1. Release:
   `filter(pk=…, reminded_at=now).update(reminded_at=None)`, so a reset by
   rule 4 or 5 is never undone. `NotificationError` releases and counts a
   failure; any other exception releases and re-raises. A family that
   deregisters in the second between selection and claim may still get the
   reminder (accepted; the claim checks the status).
7. **Queries.** `due_reminders` makes exactly 2 queries (sessions, then
   their sign-ups with the session attached in Python or by
   `select_related`), pinned for 3 and 30 sign-ups. The send loop creates
   the notifier once (as `send_moved_up` does); its query count is not
   pinned.
8. **Email details (Ruling 74 amended).** Subject
   `{% blocktranslate with title=session.title %}Reminder: {{ title }}{% endblocktranslate %}`;
   the default preheader (when and where). Deadline sentence:
   `{% blocktranslate with day=session.cutoff_at|date:"l" date=session.cutoff_at|date:"DATE_FORMAT" time=session.cutoff_at|date:"H:i" %}If you cannot come, please deregister by {{ day }}, {{ date }}, {{ time }}, so the next family can have the place:{% endblocktranslate %}`
   (aware datetime, shown in the club's time zone). Opening line: "A
   reminder: you have a place in this session." Facts with `party=True`,
   the existing "Change or deregister" button and the existing late note.
   The English example in §2 reads "Friday, December 18, 2026, 10:00".
   The window is absolute time; across a daylight-saving change it shifts
   by an hour on the clock (harmless).
9. **Admin (Ruling 75 detailed).** `reminded_at` goes into
   `SignupAdmin.fields` and `readonly_fields` next to `waiting_since`, on
   the sign-up's own page only; the inline on the session page is
   unchanged. It is not a form field, so the stale-page check ignores it.
10. **Translations and tests.** Every new string gets German in the `.po`
    (no fuzzy, no "ß"), the `.mo` recompiled. `tests/test_email_html.py`'s
    pattern (sentences in order, one button) covers the reminder.
11. **README.** The hourly line, copied from the purge line:
    `0 * * * * cd /path/to/reservation && docker compose exec -T app python manage.py send_reminders`.
    The first run after turning it on reminds every sign-up already inside a
    window. The app runs one gunicorn worker with threads, so "several
    workers" in Ruling 73 reads "restarts and threads"; the reason for cron
    stands.

## 9. Final review amendments (binding)

The whole-round review (with fixes) found one Important issue and ten Minor
ones. Rulings 86–88 settle them; the fix wave implements 1–9 below.

1. **Ruling 86 — say what `reminded_at` means.** Under §8.2 it is also set
   when a family gets its place inside the window, when no reminder goes out.
   The field gets the help text "Also set when the family got its place
   within a day of the deadline: no reminder is needed then." (a migration
   for the help text), and the README sentence becomes "The sign-up's page in
   the organiser area shows when its reminder was sent, or that none was
   needed."
2. **The claim re-checks the session.** The claim filter adds
   `session__cancelled_at__isnull=True`. After a successful claim the run
   re-reads the session; if it is cancelled, or `now` is no longer inside
   `[reminder_opens_at, cutoff_at)` (moved meanwhile), it releases its claim
   and skips the send. The email is built from the fresh session, so it never
   carries a time the organiser has just changed.
3. **The failure log names the reason:**
   `logger.warning("Could not send the reminder for sign-up %s: %s", pk, exc)`.
4. **`Session.cutoff_at` is computed in UTC** (`self.starts_at.astimezone(UTC)
   - timedelta(hours=...)`), so a form's Zurich-aware `starts_at` and a
   database value give the same instant on a daylight-saving weekend.
5. **Ruling 87 — a cutoff of 0 hours has no "late" sentence.** The "Please
   note: deregistering less than N hours …" note in the confirm, moved-up and
   reminder emails (text and HTML) shows only when `session.cutoff_hours`;
   the session page's rule reads "You can deregister at any time before the
   start." alone then.
6. **Ruling 88 — a cutoff change tells the organiser what it does not do.**
   The cutoff field's help text becomes "Deregistering later than this many
   hours before the start is recorded as late. Families who already had
   their reminder are not told about a change." (migration with item 1).
7. **docs/modules.md** lists `reminder` among the message kinds.
8. **README wording:** "for the example sessions"; "(they have just been
   told, or have just acted)".
9. **Test gap:** a family that deregisters between selection and claim gets
   no reminder (the `status=CONFIRMED` condition of the claim is pinned).
10. German wording (controller): "Zur Erinnerung: Sie haben einen Platz für
    diesen Anlass." and the new strings.
11. Not changed: the SQLite lock while an admin save sends emails (existed
    before; nothing is lost or sent twice) — listed in the deferred minors.
