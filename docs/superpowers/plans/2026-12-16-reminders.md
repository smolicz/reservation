# Reminders Implementation Plan

**Goal:** Every family with a place gets one email the day before the deregistration deadline, so it either comes or frees the place in time for the waiting list.

**Architecture:**
- **The email.** A new message kind `reminder` built like `moved_up`.
- **The sending.** `signups/reminders.py` selects due sign-ups, claims each with a conditional update, and sends. An hourly cron runs `manage.py send_reminders`.
- **Hooks.** `services._give_place` and two admin save paths keep `Signup.reminded_at` right.

**Tech Stack:** Python 3.12, Django 5.2, pytest + pytest-django.

**Spec:** `docs/superpowers/specs/2026-12-16-reminders-design.md`. Section 8 ("Builder check amendments") is binding and wins where it disagrees with earlier sections.

## Global Constraints

- **Running tests.** `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest tests/ -q -p no:cacheprovider` from your worktree's root. The full suite (about 110 s) must pass before every commit. Another agent may be running its own suite in another worktree; that only makes yours slower.
- **Where you work.** Your own git worktree and branch, named in your prompt. Never push. Task 3 is the controller's.
- **TDD.** Tests first; watch them fail for the right reason; paste RED and GREEN in your report.
- **Time.** Every function that decides by time takes `now` as a parameter (default `timezone.now()`); tests pass explicit times and never sleep.
- **Translations.** All user-facing text through Django translation. Do not edit `locale/`.
- **Test language.** `LANGUAGE_CODE` defaults to `"de"`; tests asserting English set `settings.LANGUAGE_CODE = "en"`.
- **Existing tests.** Keep them; change one only where the spec changes the behaviour it checks. Report every change.
- **Staging and commits.** Stage only your own files by explicit path; `git commit -F <msgfile> -- <paths>`; never `git add -A`, `git add .` or `git commit -a`. Subjects start with `feat:`, `fix:` or `docs:`. Messages end with exactly:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
  `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. Exactly once: claim, release, overlapping runs, resets by the admin hooks.
2. Who and when: the window `[cutoff_at − 24 h, cutoff_at)`, every status, examples, cancelled sessions, empty emails.
3. `_give_place` and the admin hooks set `reminded_at` per §8.2, §8.4 and §8.5, and break nothing in the waiting list or the stale-page check.
4. The email matches the other emails (theme, plain text, German), and the command stays silent when idle.

---

### Task 1: The reminder email

**Files:** `signups/messages.py` (`REMINDER = "reminder"`), new `signups/templates/signups/email/reminder_subject.txt`, `reminder_body.txt`, `reminder_body.html`, `signups/templates/signups/privacy.html` (Ruling 76); tests: new `tests/test_reminder_email.py`, plus the reminder in `tests/test_email_html.py`'s shared checks if they are parametrised by kind.

- [ ] **Templates** per spec §2 and §8.8, built like `moved_up_*`: greeting, opening line, facts with the party, the deadline sentence, the "Change or deregister" button to `urls.manage`, the late-deregistration note, the club name (plain text).
- [ ] **Privacy** (Ruling 76): in the "Email" section, a second paragraph "Before a session you have a place in, we send you one reminder."
- [ ] **Tests:** subject (English and German default); the plain-text and HTML parts carry the session facts, the party size, the deadline in local time (a cutoff at 2027-03-12 09:00 UTC shows 10:00), the manage link, the late note; the HTML part uses the club's theme (accent in the button, like the existing email tests); the preheader is when and where; the privacy sentence on `/privacy/`.
- [ ] Full suite, commit `feat: the reminder email`.

### Task 2: Sending reminders

**Files:** `signups/models.py` + migration `signups/migrations/0005_signup_reminded_at.py`, new `signups/reminders.py`, new `signups/management/commands/send_reminders.py`, `signups/services.py` (`_give_place` only), `signups/admin.py` (`SessionAdmin.save_related`, `SignupAdmin.save_model`, `SignupAdmin.fields`/`readonly_fields`); tests: new `tests/test_reminders.py`.

- [ ] **Model:** `reminded_at = models.DateTimeField(_("reminder sent"), null=True, blank=True, editable=False)`; migration.
- [ ] **reminders.py:** `reminder_opens_at(session)`; `due_reminders(now)` (spec §4 query 1 and 2, window per §8.3, no `confirmed_at` condition, §8.7 two queries); `send_reminders(now=None, dry_run=False) -> tuple[int, int]` with the claim and release of §8.6, the notifier created once, `messages.build_message(messages.REMINDER, signup)`.
- [ ] **Command** per §8.1.
- [ ] **Hooks:** `_give_place` per §8.2 (it already saves with `update_fields`; add `reminded_at`); `SessionAdmin.save_related` per §8.4; `SignupAdmin.save_model` per §8.5; admin fields per §8.9.
- [ ] **Tests:** the spec §5 list as amended by §8: due exactly from `cutoff_at − 24 h` (one second before: not due) until `cutoff_at` (at `cutoff_at`: not due); cutoff 0 and 72; cancelled session, example, waiting, pending, cancelled sign-up, empty email, already reminded: not due; `confirmed_at = None` and CONFIRMED: due; `_give_place` inside the window sets `reminded_at`, before it clears it (confirm, move up, rejoin after a late cancel); an organiser-added CONFIRMED sign-up inside the window is due; running twice sends once; a failing notifier releases and the next run sends; a claim lost to another run sends nothing; release does not undo a reset; another exception releases and re-raises; `SessionAdmin` change of start or cutoff before the window clears, inside the window leaves it, place-only leaves it; moving a sign-up to another session clears it; the command prints nothing when idle, "Sent N reminders." when N > 0, stderr + exit 1 on failures, `--dry-run` prints and sends nothing; the admin page shows the field read-only and the stale check still passes; `due_reminders` makes 2 queries for 3 and for 30 sign-ups.
- [ ] Full suite, commit `feat: a reminder before the deregistration deadline`.

### Task 3: German, README (controller)

- [ ] `makemessages`, translate, `msgcat --width=79`, `compilemessages`; no fuzzy, no "ß".
- [ ] README: what families get, the hourly cron line, the first-run note, no switch (Ruling 77).
- [ ] `tests/test_german_round9.py`: the reminder subject and deadline sentence, the privacy sentence and the admin label in German, RED on the old `.mo`.
- [ ] Full suite, commit `feat: German for reminders; docs`.
