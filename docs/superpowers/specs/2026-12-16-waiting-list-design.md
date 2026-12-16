# A waiting list for full sessions

Round 5. Popular sessions fill up within hours of being shared in the WhatsApp group. Today a full session is a dead end: the page says "This session is full." and nothing else. When someone deregisters two days later, the free place stays empty unless an organiser happens to notice and phones around. Parents keep refreshing the page instead.

## Why

- A family that finds a session full should be able to say "we would like to come" once, and then hear from the club, not refresh the page.
- A freed place should be filled by the next family that wants it, without an organiser doing anything.
- Today a family can also lose a place between filling in the form and opening the confirmation email: the confirmation page then says "Unfortunately there are not enough places left", and they have to start again. With a waiting list they keep their turn.

## Non-goals

- No timed offers ("confirm within 12 hours"). People are moved up automatically (Ruling 22).
- No public count of who is waiting. Each family sees its own place in the queue.
- No email when a session starts and no place became free. Their page says so.
- No waiting list on the poster or in the share text.

## 1. The model

- `Signup.Status` gets a fourth value: `WAITING = "waiting", _("on the waiting list")`. It fits the existing `max_length=10`.
- `Signup.waiting_since`: `DateTimeField(_("on the waiting list since"), null=True, blank=True, editable=False)`. Set when a sign-up joins the waiting list, cleared when it leaves it (moved up, deregistered). The queue is ordered by `(waiting_since, pk)`.
- `Signup.position()`: the 1-based place in the queue of a waiting sign-up, `None` otherwise (one `COUNT` query).
- Migration `0004` (one `AddField`, one `AlterField` for the choices).
- Waiting sign-ups never count as places taken. `places_left()` and `headcount()` are unchanged (they count `CONFIRMED` only).

## 2. The rules (`signups/services.py`)

**Joining.** Nothing changes in `request_signup`: anyone may fill in the form while the session is open, full or not, and gets the confirmation email.

- `confirm_signup(signup, now=None, *, waiting_list=False)`. When the party does not fit into the places left:
  - with `waiting_list=False` (the default, and what payment modules call after a payment, see section 6) it returns `ConfirmOutcome.FULL` as today;
  - with `waiting_list=True` the sign-up becomes `WAITING`, `waiting_since=now`, and it returns the new `ConfirmOutcome.WAITING`.
  - A sign-up that is already `WAITING` returns `ConfirmOutcome.WAITING` again (a second click on the link).
  - `confirm_signup` also accepts a `WAITING` sign-up when the places are there (a payment module confirming a moved-up member, section 6): it becomes `CONFIRMED`.
- The confirmation view passes `waiting_list=True`.

**Moving up.** `move_up(session, now=None) -> list[Signup]`, called with the session row locked, inside the caller's transaction:

1. Nothing happens if the session is not open (cancelled or started), or if the payment module does not allow it (section 6).
2. **(call)** Go through the `WAITING` sign-ups in queue order. Each one whose party fits into the places left becomes `CONFIRMED` (`confirmed_at=now`, `waiting_since=None`, `late_cancel=False`), and its places are taken. A party that does not fit keeps its place in the queue, and smaller parties behind it may move up (Ruling 23). With no maximum (`max_people` empty) everyone waiting moves up.
3. Return the sign-ups moved up. The caller sends each one the new `moved_up` email after its transaction has closed. A failed email is logged and counted, and never undoes the move (the member's page shows the truth).

`move_up` runs after every change that can free places:

- `cancel_signup` (a member deregisters, from any status);
- `change_numbers` (a party gets smaller; a waiting party gets smaller and may now fit);
- the organiser saves a session (a higher maximum, or sign-ups changed, removed or deleted in the table on the session page);
- the organiser saves or deletes a sign-up on the sign-up's own page, or deletes sign-ups from the sign-up list.

Each of these returns, or in the organiser's case reports, how many emails failed, like changing the time or place does today.

**Leaving.** `cancel_signup` on a `WAITING` sign-up makes it `CANCELLED` and clears `waiting_since`. It is never late (it was never confirmed; the existing rule already says so).

**Coming back.** `rejoin_signup` on a `CANCELLED` sign-up: if the party fits, `CONFIRMED` as today. **(call)** If it does not fit, it joins the end of the waiting list (`WAITING`, `waiting_since=now`) instead of the error "There are not enough places left". It returns the new status so the page can say which. A late cancellation that comes back onto the waiting list keeps its `late_cancel` flag until it is moved up.

**Changing the numbers while waiting** is always allowed (no places are taken). `move_up` runs afterwards.

**Session called off or changed.** `cancel_session` and `session_changed` also email the `WAITING` sign-ups: a family on the waiting list needs to know the session will not take place or has moved.

## 3. Member pages

**Session page, full** (`state == "full"`). Instead of only "This session is full.", the notice says: "This session is full. Put your name on the waiting list: if a place becomes free, you get it automatically and we email you." The usual form follows, under the heading "Waiting list", with the button "Join the waiting list". The places-left hint is not shown.

**Session page, not full but the party is too big.** No change on the page; the confirmation link puts them on the waiting list (section 2) and says so.

**Confirmation email.** When the party does not fit at the moment the email is sent, one more line: "The session is full at the moment. When you confirm, you are put on the waiting list."

**Confirmation page** (`confirm_result.html`), new outcome `waiting`: a clock icon, "You are on the waiting list", "You are number N on the waiting list. If a place becomes free, you get it automatically and we email you.", the session card with the party, and the button "Change or leave the waiting list" to the member's page. No "Add to calendar" (they do not have a place yet).

**The member's page** (`manage.html`) for a `WAITING` sign-up:

- a chip "On the waiting list" (clock icon) and "You are number N on the waiting list. If a place becomes free, you get it automatically and we email you.";
- "Change the numbers" as for a confirmed sign-up;
- a section "Leave the waiting list" with the button "Leave the waiting list" (no late warning);
- no "Add to calendar".

After "Sign up again" when the party no longer fits, the page shows the waiting state with a notice: "There are not enough places left, so you are on the waiting list." When the session has started and the sign-up is still waiting: "The session has started. No place became free for you." instead of the generic started notice.

**Session list (home).** A full session's chip reads "Full, waiting list open" instead of "Full", while sign-up is open.

## 4. The `moved_up` email

A fifth email kind, with plain text, HTML and subject templates like the others:

- Subject: "You have a place: {title}".
- Text: "Hello {name}, a place has become free and it is yours: you are now signed up for this session." The session facts and the party (adults, children). "If you cannot come after all, please deregister so the next family can have the place:" and the member's page link. The cutoff note as in the confirmation email.
- Preheader: when and where, like the others.
- **(call)** It goes out after the database change is saved, one email per sign-up moved up.

## 5. Organiser side

- The sign-up table on the session page shows the new status like the others; organisers may set it by hand.
- **Coming up** on the organiser start page adds "N on the waiting list" to a row when someone is waiting (a `Count` with a filter, in the existing query).
- The attendance list is unchanged (confirmed only), plus one line under the totals when someone is waiting: "On the waiting list: N" (parties), so the organiser at the door knows.
- When moving up sends emails, the organiser sees the same "could not be sent" warning as for a changed time or place, if any fail.

## 6. Payment modules

- **Ruling 24:** `PaymentProvider` gets a class attribute `moves_up_waiting_list = False`; `PayOnArrival` sets it to `True`. A sign-up moved up is confirmed without a payment step, which is only right when people pay on arrival. A club whose module takes payment online keeps the waiting list as a list of names the organisers handle by hand, unless its module sets the attribute. Calling `checkout_url` to find out would start a checkout as a side effect.
- The confirmation view only sends a member to `checkout_url` when the party fits. Someone who does not fit joins the waiting list and pays nothing.
- `docs/modules.md`: the new attribute, the `waiting` outcome, and that `confirm_signup` also confirms a waiting sign-up.

## 7. Words and documentation

- German (Swiss, "ss", formal "Sie"): "Warteliste", "Sie stehen auf der Warteliste", "Sie sind Nummer N auf der Warteliste", "Auf die Warteliste", "Warteliste verlassen", "Ausgebucht, Warteliste offen", email subject "Sie haben einen Platz: {title}".
- README: a paragraph under "Your first session" on what happens when a session is full.
- `docs/modules.md` as in section 6; the list of message kinds gains `moved_up`.

## 8. Builder check amendments (binding)

The builder check read this spec against the code. These points override anything above that disagrees.

1. **Queue order never sees an empty `waiting_since`.** Every path that makes a sign-up `WAITING` sets it: the services, the organiser's table and sign-up page (`_prepare_for_save` sets it for `WAITING` and clears it for any other status), the test factory and the demo. Queue order is one helper used by `move_up` and `position()`: `Coalesce("waiting_since", "created_at")`, then `pk`. The place in the queue counts from the click on the confirmation link, not from filling in the form.
2. **A party bigger than the whole session never waits.** When `party_size > max_people`, `confirm_signup` returns `FULL` even with `waiting_list=True`, and `rejoin_signup` and `change_numbers` raise `NotEnoughPlaces` as today. Such a party could never move up.
3. **No promise the club cannot keep.** `services.moves_up_automatically()` reads `getattr(get_payments(), "moves_up_waiting_list", False)`. Templates and the confirmation email get it as `moves_up`. When it is false, the sentences "you get it automatically and we email you" become "If a place becomes free, the club will contact you." The home chip is true either way.
4. **Nobody skips a payment.** The confirmation view first works out whether the party fits now. Only if it fits, and the sign-up is `PENDING` or `WAITING`, does it ask `checkout_url`; then it calls `confirm_signup(waiting_list=True)`. A waiting member who reopens the link when a place is free is sent to the checkout like a new one.
5. **"Sign up again" onto the waiting list shows its notice** through `?waiting=1` on the redirect; the page shows the notice only if the sign-up really is `WAITING`.
6. **A late cancellation stays late.** `cancel_signup` on a `WAITING` sign-up leaves `late_cancel` as it is. `move_up` clears `late_cancel` but keeps the old `confirmed_at` when it was set, like "Sign up again" does, so deregistering again is late again.
7. **Where `move_up` runs.** `cancel_signup` (when the sign-up was `CONFIRMED`), `change_numbers` (always); `SessionAdmin.save_related` on every save, after `session_changed` when that runs, with both failure counts in one warning; `SignupAdmin.save_model` (for the sign-up's session, and for its old session when the organiser moved it to another one), `delete_model` and `delete_queryset` (session ids collected before deleting, inside `transaction.atomic()`). Nothing else frees places.
8. **`move_up` locks the session row itself**, checks inside the lock whether anyone is waiting, reads `places_left()` once and counts down. An organiser who confirmed people beyond the maximum leaves no places, so nobody moves.
9. **Emails.** Services send after their atomic block and return the number of failed emails (`cancel_signup` and `change_numbers` now return it). The organiser's hooks send inside the hook, as `session_changed` already does. No `on_commit`. Failures are logged with `logging.getLogger("signups")`. Sign-ups without an email address move up silently.
10. **`confirm_signup` order:** closed → `CLOSED`; already confirmed → `ALREADY_CONFIRMED`; bigger than the session → `FULL`; fits → `CONFIRMED` (clears `waiting_since`); does not fit → `WAITING` (sets `waiting_since` if empty) or `FULL`, by the flag; a `WAITING` sign-up that does not fit stays `WAITING` whatever the flag.
11. **Wording for waiting people.** The "changed" email says "a session you are on the waiting list for" and "If this no longer suits you, leave the waiting list or change the numbers here:". The "manage link" email says "You are already on the waiting list for this session." The confirmation email's full line comes from `build_message` for `confirm` only (`full_now`, default false, so the organiser's email preview still works).
12. **Units.** The organiser start page and the attendance list count waiting *sign-ups* ("2 on the waiting list"). The sign-up's own organiser page shows "on the waiting list since" read-only.
13. **Session page.** The form shows for `open` and `full`; the steppers script loads for both; sharing ("Tell others") stays open-only.
14. **Ruling 26:** the full sample session (forest afternoon) gets one waiting family, so the feature can be seen right after `manage.py demo`.

## Rulings

- **Ruling 22:** people are moved up automatically and told by email, rather than offered a place they must claim in time. Claiming in time turns a freed place into a race between whoever reads email first, and most families on the list want the place. Cost: someone who no longer wants it must deregister; the email asks them to, and their deregistration moves the next family up.
- **Ruling 23:** a party that does not fit keeps its place, and smaller parties behind it may move up ("first who fits"). Strict order would leave places empty while a family of five waits for five free places. Cost: a large family can wait longer.
- **Ruling 24:** see section 6.
- **Ruling 25:** moving up runs when something changes, not on a timer. Places are only freed by people, so every freeing goes through code that can call `move_up`. Cost: none; no scheduler is needed.

## Done when

- A full session offers the waiting list; a party that does not fit at confirmation joins it; each family sees its number.
- Deregistering, a smaller party, a higher maximum and organiser edits fill free places from the waiting list in "first who fits" order, and each family moved up gets one email.
- Waiting families can change their numbers, leave, and are told about a cancelled or moved session.
- With a payment module that takes payment online, nobody is moved up without paying.
- German is complete, the README and `docs/modules.md` say how it works, axe is clean on the changed pages, and the full suite passes.

## 9. Final review rulings (rounds 5 and 6 together)

The whole-branch review (opus, 772d191..539bbd8) found no Critical issue,
2 Important and 6 Minor ones, each confirmed by a reproduction. Settled:

- **Ruling 50.** A stale organiser page never overwrites newer changes. Rows
  the organiser did not touch are not written; a row or sign-up page whose
  stored values changed since the page was loaded is refused with "This
  sign-up was changed meanwhile, by the family or by the waiting list. Reload
  the page to see the change." (Important: a page loaded before a move-up put
  the moved-up family back on the waiting list after its email.)
- **Ruling 51.** Only a family that had a place before gets it back directly
  with "Sign up again". One that never had a place goes back through the
  confirmation link, which takes payment first. (Important: leave the waiting
  list, then sign up again skipped an online payment; the same hole existed
  for pending sign-ups.)
- **Ruling 52.** The confirmation link gives a place without checkout only
  when it checked the fit itself or payment is on arrival; a place that frees
  in the milliseconds between is not taken unpaid.
- **Ruling 53.** Lowering a maximum below a waiting party's size warns the
  organiser and names the families.
- **Ruling 54.** After an organiser's save or delete that moved families up,
  an info message names them (families without email learn it from the
  organiser).
- **Ruling 55.** A waiting sign-up an organiser moves to another session joins
  the end of that session's list.
- Docs: a WAITING outcome after a payment is refunded like FULL. A threaded
  move-up test guards the locking. README wording fixed.
- Declined, as already ruled: organiser emails inside the admin transaction
  (§8.9), silent move-up for families without email (§8.9; Ruling 54 now tells
  the organiser), logged email failures on member actions (§2), the cover's
  60 s cache after removal and upscaling past 1600 px (round 6 §8.17), the
  editor's missing home preview (Ruling 34; round 7 adds it), the GET
  confirmation link (round 1), "first who fits" (Ruling 23), online payments
  and the waiting list by hand (Ruling 24), late moves and no-shows
  (Ruling 22), hand-set WAITING with free places moving straight up
  (b491537), and "Von der Warteliste abmelden" (3ba1a93).
