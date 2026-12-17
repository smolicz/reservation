# Plan: round 89, the waiting list says so

Spec: `docs/superpowers/specs/2026-12-17-the-waiting-list-says-so-design.md`
(Rulings 4401–4442; §3 binds over §2). Plan file:
`docs/superpowers/plans/2026-12-17-the-waiting-list-says-so.md`. Built on top of round 88,
after rounds 85–88 have landed. Each task test-first, in `tests/test_waiting_list_says_so.py`
unless named.

1. **The flag and the sent page (4401, 4402).**
   - Add `services.party_would_wait(session, size)`.
   - `session_detail` adds `wait=1` (after `answered=1`) before the honeypot branch.
     `signup_sent` honours it only while the session `is_open()` and has a maximum. The
     context gains `waiting` and `moves_up` (`services.moves_up_automatically()`).
   - signup_sent.html: the date line on every page; with `waiting`, the chip and step 2's
     two variants.
   - Tests:
     - the flag for full, too-few-places, too-big and unlimited cases;
     - the same redirect for a known address, an unknown address and the honeypot (beside
       test_family_review's `again.url == new.url == caught.url`);
     - a forged flag on unlimited, started and called-off sessions;
     - round 88's sent template kept as a string with its git blob id: the new page differs
       by the date line only, and with the flag by the chip and step 2.
   - Move test_waiting_member_pages.py:87 to `?wait=1`.
2. **The email (4403, 4404).**
   - `messages.build_message` gives the subject template `full_now` and `subject_date`. A new
     `_subject_date(session)` returns `chip_date` when another session with the same title has
     not ended and is not cancelled, else "".
   - confirm_subject.txt: the waiting-list subject, then the `%(title)s, %(date)s` form
     (context «email subject»).
   - confirm_body.html and .txt: the sentence first and the button label when `full_now`.
   - Tests:
     - `GOLDEN` and `EMAIL_SNAPSHOTS` hold;
     - the subject in all four cases: twin coming, twin past, twin called off, other year;
     - the order in both parts.
   - Move test_waiting_list.py:377 to `FULL_LINE < link`.
3. **«Meine Anmeldungen» (4407).** `messages._entry`: the waiting state and label for a pending
   entry that would wait. Test: the HTML and text parts of the «My sign-ups» email, with one
   entry of each kind.
4. **The manage page and confirming there (4405, 4406).**
   - `IdentityBackend.manage_link_confirms = False`, `EmailLinkIdentity… = True`, with a
     docs/modules.md paragraph.
   - The `manage` view:
     - `can_confirm` (pending, open, the attribute read with `getattr`,
       `moves_up_automatically()`);
     - `would_wait` while editable;
     - `action == "confirm"` answers with a 303 to `confirm` when `can_confirm`, otherwise with
       the usual redirect back.
   - manage.html: the chip, the sentence, the form and the calendar condition
     (`status == "confirmed"`).
   - Tests:
     - GET and HEAD with `?action=confirm` change nothing;
     - `Client(enforce_csrf_checks=True)` without a token gets 403 and the sign-up stays
       pending;
     - the 303's target, and following it confirms (and joins the waiting list when full);
     - no `/c/` on the page;
     - no button with a custom backend without the attribute, with `OnlinePayments`, when
       started, cancelled or confirmed;
     - a POST in those cases changes nothing;
     - no calendar while pending;
     - round 88's manage.html, kept as a string with its git blob id, renders confirmed,
       waiting and cancelled pages byte for byte (CSRF tokens masked).
   - Add the confirm button to test_button_style's list of main buttons.
5. **The session page, the confirm page and the 404 (4408–4410).**
   - session_detail.html moves the full notice into `#signup` under the heading, as a plain
     `<p>`.
   - confirm_result.html: the waiting outcome swaps the buttons.
   - 404.html: the second paragraph.
   - Tests:
     - the paragraph's place, and no `notice` box left;
     - test_card_style's and test_dates_on_one_card's pins hold unchanged (their sessions are
       open);
     - test_moment_of_joy gains `before_round_89` for the waiting outcome only;
     - test_button_style.py:793 updated;
     - the 404's two links.
6. **Words (4411).**
   - The English with `# Translators:` comments; `tests/test_german_round89.py` xfail with the
     German of 4411.
   - README: the waiting-list paragraph.
   - docs/test-tour.md: the waiting-list steps (about lines 305–371) check the sent page's
     chip, the email's subject and order, the manage page's button, and the 404's link.
7. **Full suite, then §4** with Rulings 4460a….

**Files rounds 85–88 also touch** (rebase on them; do not undo them):
- session_detail.html: round 87's picture filters at the hero image and the end of the
  scripts block.
- base.html: round 88's `data-headings` and headings.css. This round leaves it alone.
- The `.title` capitals of round 88 also reach the sent, manage and confirm pages' titles.
- test_card_style.py and test_dates_on_one_card.py: round 87's helpers. This round adds
  none.
- README.md and docs/test-tour.md: every round.

**Untouched on purpose:** site.css (SHA pin) and every small sheet, appearance-admin.js, the
look and its codes, the confirm view, `/c/` on GET, the other emails' subjects, the organiser
pages.
