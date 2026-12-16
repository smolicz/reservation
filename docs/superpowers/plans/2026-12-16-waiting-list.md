# Waiting List Implementation Plan

**Goal:** A full session offers a waiting list. Freed places go to the waiting families in "first who fits" order, automatically, with one email each. Families see their number, can change their numbers or leave, and hear about a cancelled or moved session.

**Architecture:**
- **Model.** A fourth sign-up status `WAITING` and a `waiting_since` time; one queue-order helper.
- **Rules.** `signups/services.py` decides who waits and who moves up (`move_up`), sends the new `moved_up` email after its transaction, and reports failed emails.
- **Member pages** show the waiting list on a full session, the waiting outcome after the confirmation link, and the waiting state on the member's page.
- **Organiser side** calls `move_up` after every save or delete that can free places, and shows how many are waiting.

**Tech Stack:** Python 3.12, Django 5.2, pytest + pytest-django, plain CSS. No new dependencies, no new scripts.

**Spec:** `docs/superpowers/specs/2026-12-16-waiting-list-design.md`. Its **(call)** lines and section 8 ("Builder check amendments") are binding; section 8 wins where it disagrees with earlier sections.

## Global Constraints

- **Running tests.**
  - Run them from the repo root (or your worktree's root) as `DEBUG=1 /home/user/reservation/.venv/bin/python -m pytest -q -p no:cacheprovider`.
  - The full suite must pass before every commit.
  - Never run two full-suite runs at the same time from one agent.
- **Where you work.** Task 1 works in the main checkout `/home/user/reservation` on branch `claude/brave-euler-0s28qv`. Tasks 2 and 3 run in parallel, each in its own git worktree on its own branch made from Task 1's commit (the controller creates them and gives you the path); work, test and commit only there, and never push. Task 4 is done by the controller.
- **TDD.** Write each test first and watch it fail for the right reason before writing the code. Say in your report which tests you saw fail.
- **Transactions.** No `transaction.on_commit` (it never runs in these tests, and cannot feed the organiser's warning). Services send emails after their `with transaction.atomic()` block has closed.
- **No new JavaScript.** `signups/static/signups/site.css`: under 20 KB and at most 600 bytes larger than before this round (13 161 bytes at the start).
- **Contrast.** Text at least 4.5:1, controls and focus outlines at least 3:1, in light and dark mode. Reuse existing chip and notice classes and colours where you can.
- **Escaping.** Free text (titles, names, club name) is always escaped. No `mark_safe` on anything containing free text.
- **Translations.**
  - All user-facing text goes through Django translation.
  - Do not edit `locale/`; Task 4 translates.
- **Test language.**
  - `LANGUAGE_CODE` defaults to `"de"`.
  - Tests that assert English text set `settings.LANGUAGE_CODE = "en"`, and requests send `HTTP_ACCEPT_LANGUAGE="en"` (admin tests use the `EN` dict from `tests/test_admin.py`).
- **Existing tests.** Keep them and the text they assert on. Change one only where the spec changes the behaviour it checks; the tests expected to change are listed in each task. Say in your report which you changed and why.
- **Staging.** Stage only your own files, by explicit path, and commit with `git commit -F <msgfile> -- <your paths>`. Never `git add -A`, `git add .` or `git commit -a`.
- **Commits.**
  - The subject starts with `feat:`, `fix:` or `docs:`.
  - The message ends with these two lines:
    `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
    `Claude-Session: https://claude.ai/code/session_01Uj7TX3ok3GY9irQE7xhG2J`

## Review Focus

1. Queue order: "first who fits", stable on SQLite and PostgreSQL, never sorted on an empty `waiting_since`; positions count from 1 and agree with the order `move_up` uses.
2. Every path that frees places moves people up exactly once, and nothing else moves people up; a party bigger than the session never waits.
3. Late cancellations stay late through the waiting list; leaving the waiting list is never late.
4. Nobody is confirmed without the payment module's say: checkout only when the party fits, for `PENDING` and `WAITING`; no automatic moving up unless `moves_up_waiting_list` is true.
5. Emails: one `moved_up` per family moved up, sent after the change is saved; waiting families get "cancelled" and "changed"; failures are counted, logged and shown to the organiser; pages and emails never promise automatic places when the module does not move people up.

---

### Task 1: The waiting list's rules and the `moved_up` email

**Files:**
- `signups/models.py`, `signups/migrations/0004_*.py` (generated with `makemigrations`; check `makemigrations --check` is clean afterwards);
- `signups/services.py`, `signups/messages.py`, `modules/payments.py`;
- `signups/templates/signups/email/`: new `moved_up_subject.txt`, `moved_up_body.txt`, `moved_up_body.html`; changes to `confirm_body.txt`/`.html`, `session_changed_body.txt`/`.html`, `manage_link_body.txt`/`.html`;
- `signups/demo.py` (Ruling 26);
- `tests/factories.py`, `tests/test_waiting_list.py` (new), `tests/test_email_html.py` (add the new kind), `tests/test_change_rules.py` (one test changes on purpose).

- [ ] **Model** (spec §1, §8.1): `Status.WAITING = "waiting", _("on the waiting list")`; `waiting_since = DateTimeField(_("on the waiting list since"), null=True, blank=True, editable=False)`. A module-level helper `queue_order()` returning `(Coalesce("waiting_since", "created_at"), "pk")` (use it with `.order_by(*queue_order())` and in `position()`). `Signup.position() -> int | None`: 1-based place among the session's `WAITING` sign-ups in queue order, one `COUNT` query (count those strictly before this one by the same two keys, plus 1); `None` unless `WAITING`.
- [ ] **Payments** (spec §6): `PaymentProvider.moves_up_waiting_list = False`, `PayOnArrival.moves_up_waiting_list = True`. In services: `def moves_up_automatically() -> bool: return bool(getattr(get_payments(), "moves_up_waiting_list", False))`.
- [ ] **`confirm_signup(signup, now=None, *, waiting_list=False)`** in the order of spec §8.10, adding `ConfirmOutcome.WAITING = "waiting"`. "Fits" means `left is None or party_size <= left` with `left = session.places_left(exclude=signup)`; "bigger than the session" means `max_people is not None and party_size > max_people`. Confirming sets `confirmed_at=now`, clears `waiting_since`; joining sets `waiting_since=now` only if it was empty. Default behaviour (`waiting_list=False`) for a pending sign-up that does not fit stays `FULL` (pinned by `tests/test_signup_rules.py` and `tests/test_review_fixes.py`).
- [ ] **`move_up(session, now=None) -> list[Signup]`** (spec §2 and §8.6, §8.8):
  - returns `[]` without locking when `not moves_up_automatically()`;
  - inside `transaction.atomic()`: lock the session row (`Session.objects.select_for_update().get(pk=session.pk)`), return `[]` if it is not open or nobody is `WAITING`; `left = locked.places_left()` once (call it as a method: `tests/test_review_fixes.py` monkeypatches it); walk the `WAITING` sign-ups in `queue_order()`; each one that fits becomes `CONFIRMED` (`waiting_since=None`; if `late_cancel` was set, clear it and keep `confirmed_at`, else `confirmed_at=now`), `left -= party_size` unless `left is None`; set `signup.session = locked` on each; return them.
  - `send_moved_up(signups) -> int`: build and send `messages.MOVED_UP` for each one with an email address; count `NotificationError`s and log each with `logging.getLogger("signups").warning(...)` (no personal data in the log line beyond the sign-up's pk).
- [ ] **Callers** (spec §8.7, §8.9):
  - `cancel_signup` now returns the number of failed emails. It calls `move_up` inside its atomic block only when the sign-up was `CONFIRMED`, and sends after the block. A `WAITING` sign-up that leaves keeps `late_cancel` as it is and clears `waiting_since`.
  - `change_numbers` returns the number of failed emails and always calls `move_up` (a waiting party that got smaller may move up itself; it then gets the email too). For a `WAITING` sign-up the numbers change freely, except a party bigger than the session (`NotEnoughPlaces`). For a confirmed one the existing rule stays, plus the same "bigger than the session" check.
  - `rejoin_signup` returns the new status: `CONFIRMED` when it fits (unchanged path), `NotEnoughPlaces` when the party is bigger than the session, otherwise `WAITING` with `waiting_since=now` (late flag kept).
  - `_notify_confirmed` (rename if you like, e.g. `_notify_attending`) sends to `CONFIRMED` and `WAITING` sign-ups, so `cancel_session` and `session_changed` reach waiting families.
- [ ] **Messages** (spec §4, §8.3, §8.11): constant `MOVED_UP = "moved_up"`; `build_message` adds `moves_up` (from `services.moves_up_automatically()`; import inside the function to avoid a cycle) to every context, and for `CONFIRM` only `full_now` (`True` when the session has a maximum and the party does not fit `places_left(exclude=signup)`). Templates read both with a false default, because `theming/admin.py` builds its own preview context. The preheader for `moved_up` is when and where, like the others.
- [ ] **Email templates:**
  - `moved_up` subject "You have a place: {{ session.title }}"; text and HTML per spec §4, built like `confirm_body.*` (same includes, button to `urls.manage` in the HTML labelled "Change or deregister", the cutoff note).
  - `confirm_body.*`: when `full_now`, after the confirm link: "The session is full at the moment. When you confirm, you are put on the waiting list."
  - `session_changed_body.*` and `manage_link_body.*`: the waiting wording of spec §8.11 when `signup.status == "waiting"`.
- [ ] **Demo** (Ruling 26): the forest afternoon (full) gets one `WAITING` family (`waiting_since` set, two days ago), named like the others, 1 adult + 2 children. Its existing counts stay; check `tests/test_demo.py` still passes and add one assertion that it has one waiting family.
- [ ] **Factory:** `make_signup` sets `waiting_since` to the current time when `status="waiting"` and none is given.
- [ ] **Tests** (`tests/test_waiting_list.py`, English): every rule above, at least:
  - confirm: fits → confirmed; does not fit with the flag → waiting (position 1, then 2 for the next); without the flag → `FULL`; bigger than the session → `FULL` with the flag; a second confirm of a waiting one stays waiting; a waiting one that now fits → confirmed, `waiting_since` cleared; closed → `CLOSED`;
  - queue: "first who fits" (a 3-person party first, a 1-person party second, 1 place frees: the second moves up, the first keeps position 1); positions agree with `move_up`'s order; a row with empty `waiting_since` (made with `Signup.objects.filter(...).update(waiting_since=None)`) sorts by `created_at`;
  - moving up: on a deregistration of a confirmed party; not on a deregistration of a pending or waiting one; on a smaller party; everyone moves up when the maximum is removed (call `move_up` directly after `max_people=None`); nothing moves for a cancelled or started session, or when an organiser confirmed beyond the maximum; `move_up` with a module whose `moves_up_waiting_list` is false (and with one that lacks the attribute) moves nobody;
  - emails: one `moved_up` per family moved up, none to a sign-up without email; the failed count comes back from `cancel_signup` when the notifier raises; cancelling or changing a session emails waiting families too; the confirmation email has the full line only when the party does not fit, and the "changed" and "manage link" emails use the waiting wording;
  - late flag: late cancel → sign up again when full → waiting with `late_cancel` still true → leave → still true; late cancel → waiting → moved up → `late_cancel` false and `confirmed_at` unchanged, so deregistering again after the cutoff is late again;
  - rejoin: fits → confirmed; does not fit → waiting at the end of the queue; bigger than the session → `NotEnoughPlaces`;
  - change numbers: a waiting party may grow (up to the session's size) and shrink; bigger than the session → `NotEnoughPlaces`.
- [ ] **Existing tests that change on purpose:** `tests/test_change_rules.py::test_rejoin_refused_when_full` (rejoin now waits; rename it to say so). `tests/test_email_html.py`: add `moved_up` to `KINDS` and a `GOLDEN` entry (and to any other per-kind table there) — additions only.
- [ ] Commit: `feat: a waiting list moves families up when places free`.

### Task 2: The waiting list on member pages

Runs in its own worktree from Task 1's commit, in parallel with Task 3.

**Files:** `signups/views.py` (`session_detail`, `confirm`, `manage`), `signups/templates/signups/session_detail.html`, `confirm_result.html`, `manage.html`, `home.html`, `signups/static/signups/site.css`, `tests/test_waiting_member_pages.py` (new), and the existing tests listed below.

- [ ] **Session page** (spec §3, §8.13): for `state == "full"` show the notice (with the `moves_up` wording of §8.3) and the sign-up form under the heading "Waiting list" with the button "Join the waiting list"; no places-left hint. `steppers.js` loads for `open` and `full`; the share line ("Tell others") stays open-only. The form posts exactly as today.
- [ ] **Confirmation view** (spec §8.4, §8.10): compute whether the party fits now; only when it fits and the sign-up is `PENDING` or `WAITING` ask `checkout_url`; then `confirm_signup(signup, waiting_list=True)`. Pass `position` and `moves_up` to the page. `confirm_result.html` gets a `waiting` branch before the final `else` (clock icon, "You are on the waiting list", the number sentence, the session card with the party, button "Change or leave the waiting list" to the member's page, the hint line; no "Add to calendar"). The `full` branch stays for parties bigger than the session.
- [ ] **Member's page** (spec §3, §8.5): a `WAITING` branch in the status block (chip "On the waiting list" with the clock icon, class `status-waiting`, the number sentence); "Change the numbers" as for confirmed; a section "Leave the waiting list" with that button (`action=cancel`, no late warning); no "Add to calendar". After `rejoin` the view redirects with `?waiting=1` when the result is `WAITING`; the notice "There are not enough places left, so you are on the waiting list." shows only if the sign-up really is waiting. When the session has started and the sign-up is still waiting: "The session has started. No place became free for you." instead of the generic started notice. `NotEnoughPlaces` keeps its existing message.
- [ ] **Home:** the full chip reads "Full, waiting list open" (the list only shows open sessions).
- [ ] **CSS:** `.status-waiting` with the pending chip's colours (or share its rule).
- [ ] **Tests** (`tests/test_waiting_member_pages.py`, English, through the client): the full page has the form, heading and button and posts a sign-up; a confirmation link for a party that does not fit shows `data-outcome="waiting"` and "number 1", a second one "number 2"; a waiting member reopening the link when a place is free is confirmed, and with a payment module (`settings.PAYMENT_BACKEND` pointing at a test class with `moves_up_waiting_list = False` that returns a URL) is sent to checkout instead; with such a module a full-session confirmation joins the waiting list without checkout and the pages use the "club will contact you" wording; the member's page in the waiting state (chip, number, both forms, no calendar link); leaving the list; "Sign up again" when full shows the notice and the waiting state, and `?waiting=1` on a confirmed sign-up shows no notice; the started-while-waiting notice; the home chip; axe-relevant structure: each new section has a real heading.
- [ ] **Existing tests that change on purpose:**
  - `tests/test_member_pages.py::test_confirm_when_full_explains_and_does_not_count` → `data-outcome="waiting"`, status `WAITING`, headcount still (0, 0);
  - `tests/test_member_pages.py::test_full_started_and_cancelled_sessions_hide_the_form` → a full session now shows the form; keep the started and cancelled cases;
  - `tests/test_demo.py::test_full_session_page_and_home_chip` → the full page now has `name="email"`; the chip text;
  - `tests/test_design.py::test_home_shows_welcome_text_and_places` → the `Full</span>` pattern becomes the new chip text.
- [ ] Commit: `feat: families can join the waiting list of a full session`.

### Task 3: The waiting list for organisers

Runs in its own worktree from Task 1's commit, in parallel with Task 2.

**Files:** `signups/admin.py`, `signups/templatetags/organiser.py`, `signups/templates/admin/signups/_coming_up.html`, `signups/attendance.py`, `signups/templates/admin/signups/attendance.html`, `tests/test_waiting_admin.py` (new).

- [ ] **`_prepare_for_save`** (spec §8.1): sets `waiting_since` (now) when the status is `WAITING` and it is empty; clears it for any other status.
- [ ] **Hooks** (spec §8.7, §8.9):
  - `SessionAdmin.save_related`: after the existing `session_changed` call (when it runs), always `services.move_up(form.instance)` and `services.send_moved_up(...)`; add both failure counts and call `_warn_failed` once.
  - `SignupAdmin.save_model`: remember the stored `session_id` before saving (`Signup.objects.filter(pk=obj.pk).values_list("session_id", flat=True).first()` for a change); after saving, `move_up` the sign-up's session and, if it changed, the old one; send and warn once.
  - `SignupAdmin.delete_model` and `delete_queryset`: collect the session ids first; delete and move up inside `transaction.atomic()`; send and warn once.
  - The sign-up's own organiser page shows `waiting_since` read-only.
- [ ] **Coming up** (spec §5): `waiting=Count("signups", filter=Q(signups__status=Signup.Status.WAITING))` in the existing annotate; the row adds "{n} on the waiting list" (plural forms) when `n > 0`. Check the query count test still holds.
- [ ] **Attendance list:** `waiting_count` (sign-ups); one line under the totals when it is above zero: "On the waiting list: {n}".
- [ ] **Tests** (`tests/test_waiting_admin.py`, English, through `admin_client`): raising the maximum on the session page moves the first who fits up and emails them, with no "session changed" email unless the time or place changed too; deregistering a confirmed sign-up in the session page's table (status set to cancelled) and deleting one (inline `DELETE`) both move someone up; the sign-up's own page: changing status, moving it to another session (the old session's waiting family moves up), deleting it, and bulk-deleting from the list all move up; an organiser setting a sign-up to `WAITING` by hand sets `waiting_since`, and setting it back clears it; a failing notifier shows the existing "could not be sent" warning; the overview and the attendance list show the waiting count, and nothing when nobody waits.
- [ ] Commit: `feat: organisers' changes fill free places from the waiting list`.

### Task 4: German, README and module docs

Done by the controller after Tasks 2 and 3 are merged.

**Files:** `locale/de/LC_MESSAGES/django.po` / `.mo`, `README.md`, `docs/modules.md`, `tests/test_german_round5.py` (new).

- [ ] `makemessages` with the project's usual flags; translate every new msgid in Swiss German ("ss", formal "Sie"); `WAITING` must read differently from `PENDING` ("wartet auf Bestätigung"): "auf der Warteliste". `msgcat --width=79`, `compilemessages`; no fuzzy, no untranslated, no ß.
- [ ] README: a paragraph under "Your first session" (spec §7); the "Try it" sample-week sentence mentions the waiting family.
- [ ] `docs/modules.md`: `moves_up_waiting_list`, when `checkout_url` is called, `confirm_signup(waiting_list=...)` and the `waiting` outcome, the `moved_up` kind.
- [ ] German tests: the full session page, the waiting confirmation page, the member's waiting page, the `moved_up` email subject and body, the home chip, the overview count.
- [ ] Commit: `feat: German for the waiting list; docs`.
