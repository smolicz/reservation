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
