# Round 60: a question for families

Date: 2026-12-16. Rulings 1601–1615; builder check 1621–1640; built 1650a…

## 1. Why

A playgroup needs to know about a nut allergy before the snack is bought; a forest
afternoon wants to know who brings a pram; a craft morning asks for the children's ages.
Today the family can only write an email, which reaches one organiser's inbox and is lost by
the session. Booking tools let the organiser add a question to the sign-up form, shown to the
family as one optional box, and the answer on the organiser's list. Health details are
sensitive (the Swiss data protection act counts them as particularly sensitive), so the
answer is seen by the organising team only and is deleted soon after the session, not after
the year the sign-up itself is kept.

## 2. Rulings

- **1601 – One question per session, optional.** A session may carry one question, written
  by the organiser, for example «Allergies, or anything we should know?». With a question,
  the sign-up form shows one optional text box under the numbers, labelled with the
  question. Without one, the form is as before, byte for byte.
- **1602 – The field on the session.** `Session.question`, a `CharField(max_length=200,
  blank=True)`, label «Question for families», help «Optional. Families can answer it when
  they sign up, for example about allergies. Answers are deleted the day after the
  session.». In the change form it sits right after the fields of the sign-up itself
  (people, cut-off), not among the texts of the page. Copy and Repeat take it with the rest
  (`COPIED_FIELDS`).
- **1603 – The answer on the sign-up.** `Signup.answer`, a `TextField(blank=True)`, at most
  500 characters, checked by the form (a `CharField(max_length=500)` form field with a
  `Textarea` of three rows and `maxlength`). Spaces at both ends are trimmed; an answer of
  only spaces is no answer. Its help line: «Optional. Only the club's organising team sees
  your answer, and it is deleted the day after the session.». It is not required, has no
  error of its own besides the length, and is not in the error summary unless too long.
- **1604 – Where the answer shows.** To the organising team: in the session's sign-ups in
  the admin (the inline, editable, so an answer given by phone can be typed in), on the
  attendance list at the door (under the name, after the question shown once at the top),
  and in the sign-up's own change page in the admin. To the family: on its own manage page
  (the link in its email), where it can change or clear the answer as long as it can
  change the numbers. Nowhere else.
- **1605 – Where it never shows.** Not in any email (the confirmation, the reminder, the
  change notice, «My sign-ups», the waiting-list move): an email passes through other
  servers and stays in inboxes. Not in the calendar feeds, the programme, the year in
  numbers, the link card, the session page or anything public. Not in the history
  (LogEntry change messages name the field, never its text).
- **1606 – Deleted the day after.** `purge_old_signups` also clears the answers of every
  session that ended more than a day ago (`answer=""`, one UPDATE), and says how many.
  Until the command has run, the views do not show an answer of a session that ended more
  than a day ago either, so a forgotten cron job does not keep it on screen.
- **1607 – A cancelled session or sign-up.** A cancelled sign-up keeps its answer until the
  day after the session, like any other (the organiser may restore it). The waiting list
  answers too; a family moved up from it keeps its answer.
- **1608 – The question changed or removed.** The answers stay as given; the list at the
  door shows them under the question as it is now. Removing the question hides the box on
  the form and on the manage page; the answers already given stay on the organiser's list
  until the day after the session.
- **1609 – The privacy page.** One sentence after the deletion paragraph: «If a session
  asks a question, only the club's organising team sees your answer, and it is deleted the
  day after the session.».
- **1610 – Escaping and length on the lists.** The answer is shown as text, its line breaks
  kept (`linebreaksbr` after escaping), never as HTML. On the attendance list it wraps, and a
  long one does not push the Here button off a 390 px screen.
- **1611 – Example data.** The demo's playgroup session asks «Allergies, or anything we
  should know?» and two of its sign-ups answer, so the feature is seen in a first look.
- **1612 – The German.** «Frage an die Familien»; help «Freiwillig. Familien können sie bei
  der Anmeldung beantworten, zum Beispiel zu Allergien. Die Antworten werden am Tag nach dem
  Anlass gelöscht.»; the form's help «Freiwillig. Nur das Organisationsteam des Vereins
  sieht Ihre Antwort; sie wird am Tag nach dem Anlass gelöscht.»; the privacy sentence «Wenn
  ein Anlass eine Frage stellt, sieht nur das Organisationsteam des Vereins Ihre Antwort, und
  sie wird am Tag nach dem Anlass gelöscht.»; the demo question «Allergien oder etwas, das wir
  wissen sollten?». The main session writes the German, after the code lands.
- **1613 – The migration.** One migration in `signups`, adding both fields with their
  defaults; no data migration.
- **1614 – Accessibility.** The box has a real `<label>` (the question), the help line is
  its `aria-describedby`, and an error for length is announced like the others. The text box
  is at least 44 px high and 16 px text on a phone (no zoom on focus in iOS).
- **1615 – Out of scope.** More than one question, required questions, choices instead of
  text, and a club-wide default question. One optional question covers the need found.

## 3. The builder check (Rulings 1621–1640)

A read-only check of the code against the rulings above. Where it found a gap or a clash,
these bind.

- **1621 – Placement.** The admin has no single "sign-up" group: `cutoff_hours` is under
  When and `max_people` under Places and fee. `question` goes last in Places and fee, after
  `fee_text`. No new fieldset: tests index the Picture group by position.
- **1622 – The form knows its session.** `SignupForm(..., session=None)`: without a session
  or without a question, `answer` is removed in `__init__`, so the markup, the error summary
  and `cleaned_data` are as before and a posted `answer` is ignored. The view passes the
  session in both of its constructions; the Appearance editor's preview passes none. With a
  question, the field's label is the question, `aria-describedby="answer-help"`, and with
  an error `answer_error answer-help`, as the email field does. `summary()` lists `answer`
  after the children.
- **1623 – Byte for byte.** Without a question the session page is unchanged: the hashes of
  `PAGES_BEFORE` (test_card_style) and `PAGES_NONE` (test_motion) and the form-tag pins stay
  green. New markup sits inside `{% if %}` blocks that add no whitespace when false.
- **1624 – Saving.** `services.request_signup(..., answer="")` writes it on create, and on
  the re-send for a pending sign-up, which already updates the name and the numbers. A
  confirmed or waiting sign-up asked again only gets its link, as now; its answer is not
  touched. `address.js` keeps its list of fields to remember in the tab, without `answer`:
  a health detail never goes into the browser's storage. «Not your address?» therefore does
  not bring the answer back; the family types it again.
- **1625 – Length.** `Signup.answer = TextField(max_length=500, blank=True, default="")`,
  so the admin's form enforces 500 too. The form field turns CRLF into LF and strips before
  counting, as `notes.normalise_note` does, so the browser's `maxlength` and the server agree.
- **1626 – The manage page.** A `ManageForm(NumbersForm)` adds `answer` when the session has
  a question. Saving writes `answer` with the numbers; when only the answer changed, only
  `answer` is written: no move up from the waiting list, no email. Without a question the
  box is absent and the answer is never written, so removing the question does not blank
  the answers on the next save. The «Saved: …» notice stays as it is. When the page cannot
  be changed any more (the session started or was called off), the family's answer shows as
  text until it expires; a cancelled sign-up shows none.
- **1627 – When answers expire.** `Session.answers_expired(now=None)` is true from 24 hours
  after `ends_at`. The manage page, the attendance list, the sign-up inline and the sign-up
  admin page use it: an expired answer is not shown, and the admin's forms leave the field
  out, so a stale admin page cannot write a cleared answer back.
- **1628 – The purge.** `purge_old_signups` first clears the answers of sessions that ended
  more than 24 hours ago (one UPDATE, only rows with an answer), then deletes as before. It
  prints «Cleared N answers.» on its own line before «Deleted N sign-ups.», which stays word
  for word. The README's paragraph on the daily job says it now also clears answers.
- **1629 – The attendance list.** Only confirmed sign-ups are listed there, so answers of
  waiting and pending sign-ups are seen in the admin only. The answer goes inside the name
  cell, under the name, as `<div class="answer">`, never as a row of its own; the question
  shows once above the table when at least one answer is shown, and «Answers» when the
  question has been removed since. The list prints with its answers: that is what the door
  needs, and the README says the paper is the organisers' to throw away.
- **1630 – The text box's style.** site.css has no room (Ruling 921 pins it byte for byte).
  The box's style is a small sheet of its own, `signups/static/signups/answer.css`, loaded
  only on a page that shows the box, before the motion sheet (Ruling 642). It gives the
  textarea the text inputs' look: full width, 3rem high at least, 17 px text, the card
  background, the border and radius, and the error border.
- **1631 – The demo.** The demo has no playgroup: the question goes on «Parent-and-child
  gym», and Anna Meier and Sara Keller answer. Not on the past session, whose answers the
  purge would clear.
- **1632 – The migration.** `signups` 0016, both fields with `default=""`; the existing
  `makemigrations --check` test stays green.
- **1633 – The German.** The builder adds no `.po` entries and runs no makemessages; the main
  session writes the German after the code lands (Ruling 1612's words).
- **1634 – A question changed or removed (replaces part of 1608).** With the question
  removed, the family no longer sees or changes its answer; the organisers can clear it in
  the inline. The answer is still cleared the day after the session.
- **1635 – Escaping.** Everywhere the answer shows it goes through Django's escaping, then
  `linebreaksbr`; the label (the question) is escaped like any label. A test uses
  `<script>` in both.

## 4. What was built (Rulings 1650a–1650n)

### The builder's rulings

- **1650a – The answer's box in the admin.** In the session's sign-up table it is the last
  column, after «did not turn up», and on the sign-up's own page the last field, after
  «arrived at», so the columns and fields already there keep their places (a test pins
  `arrived_at` right after `no_show`). A box of two rows. The table has it only while the
  session asks a question or one of its sign-ups holds an answer, and the sign-up's page
  only while its session asks or it holds one: a club that never asks sees its pages as
  before. Neither has it from 24 hours after the end (Ruling 1627), and the sign-up's add
  page never has it (its session is not chosen yet; the change page has it once saved).
- **1650b – A save never writes an answer it had no box for.** An admin save writes
  every column but `reminded_at` and `arrived_at` (Ruling 686); without the answer's box
  on the page it leaves `answer` out too, so the purge clearing it between the page's read
  and its write is never undone. The admin's box keeps the answer as the families' form
  does (Ruling 1625: line breaks as "\n", no space at either end, then at most 500).
- **1650c – The purge's words and moment.** «Cleared N answers.» has no singular, as
  «Deleted N sign-ups.» has none (management commands speak English only). It clears the
  sessions whose end is 24 hours ago or more, the same moment `answers_expired` turns
  true, so no answer is kept a moment after the pages stopped showing it.
- **1650d – The length error.** The answer's only error is the club's own sentence, like
  the form's others (Ruling 601): «Please shorten your answer to 500 characters (it has
  520).», on the sign-up form and the manage page (the admin keeps Django's words). In the
  error summary it comes last, after the people error, as the box comes after the numbers.
- **1650e – Sent again without the box.** `request_signup(..., answer=None)`: None means
  the form had no box. A pending sign-up sent again then keeps its answer (the question was
  removed meanwhile, Ruling 1634); a string, even an empty one, replaces it. A new sign-up
  without a box has none.
- **1650f – The browser keeps nothing.** The box carries `autocomplete="off"`, so the
  browser keeps no form history of it and does not fill it back in from the session
  history, and `spellcheck="false"`, so a browser's spelling service that sends text to a
  server never gets it. Its help line is the form field's `help_text`, shown under the box
  as `<p class="hint" id="answer-help">`.
- **1650g – No cache keeps a page with an answer.** A family page that holds an answer is
  sent with `Cache-Control: private, no-store`, as the admin's pages are: the sign-up form
  sent back with an answer in its box (an error, too many attempts), and the manage page
  that shows one. A page with an empty box is cached as before.
- **1650h – The manage page.** With the box, the section's heading reads «Change your
  sign-up» (the form holds more than the numbers); without it «Change the numbers» as
  before. The box sits under the numbers, before Save, as on the sign-up form, with the
  stored answer in it. Once the page can no longer be changed, the answer shows as text at
  the end of the sign-up's card, `<dl class="answer-given">` with the question as `<dt>`,
  for every status but a cancelled one, only while the session still asks (Ruling 1634) and
  until it expires. answer.css is linked when either shows, and styles both.
- **1650i – Saving only the answer.** When the posted numbers are the stored ones and the
  form has the box, `services.change_answer` writes `answer` alone, under the session's
  lock and only while the session is open; otherwise `change_numbers(..., answer=…)`
  writes it with the numbers and moves up as before. A save that changed nothing writes
  the answer alone too, so it no longer runs the move up, which had nothing new to do.
- **1650j – The list at the door.** The question, or «Answers», is a bold line between the
  live count and the table, not a heading, shown only when a confirmed family's answer is
  shown. The answer is under the name in the name cell, in the admin's quiet colour on
  screen and black on paper; it wraps with the cell's `overflow-wrap: anywhere`. Measured
  at 390 × 844 with a 500-character answer: nothing scrolls sideways and every Here button
  stays at 292–367 px.
- **1650k – The demo's words.** The question and the two answers are marked for translation
  like the demo's titles and descriptions, so a German demo shows them in German once the
  German is written (Ruling 1612 gives the question's; the answers, «Lukas is allergic to
  nuts.» and «We bring a pram for the little one.», have a translators' comment each). Anna
  Meier and Sara Keller are confirmed, so the list at the door shows both; no other example
  asks or answers, and test_demo's counts stay.
- **1650l – The privacy sentence.** A paragraph of its own under «When it is deleted», right
  after the deletion paragraph, in Ruling 1609's words. It names no number («the day after
  the session»), so it does not follow `SIGNUP_RETENTION_DAYS`.
- **1650m – README and the tour.** The README's paragraph follows the spotlight's, where the
  session's fields are described: where to type the question, who sees the answers and
  where, that no email, calendar, programme or public page holds them and the history only
  names the field, when they go, that the printed list is the organisers' to throw away
  (Ruling 1629), and that Copy and Repeat take the question. The purge paragraph says the
  command clears the answers first and that the pages stop showing them at that moment even
  before it runs. The test tour has a new step 7 in «As a family» (sign up for
  «Parent-and-child gym» with an answer, change only the answer, look at the organisers'
  table and list); the steps after it move down by one.
- **1650n – The admin's lists.** The answer has no column in the sessions' or the sign-ups'
  list, and the sign-ups' search looks in the name and the email only, as before: an
  organiser reads an answer on the sign-up's page, in the session's table or on the list at
  the door (Ruling 1604), never in a list shown on a shared screen.

### Where it is

`signups/models.py` (`Session.question`, `Signup.answer`, `ANSWERS_KEPT`,
`Session.answers_expired`), migration `0016_session_question_signup_answer`;
`signups/forms.py` (`AnswerField`, `add_answer`, `describe_answer_error`, `ManageForm`);
`signups/services.py` (`request_signup(..., answer=)`, `change_numbers(..., answer=)`,
`change_answer`); `signups/views.py` (the session and manage pages,
`keep_answer_from_caches`); `signups/admin.py` (the field in «Places and fee», the box in the
inline and on the sign-up's page, `_answers_shown`, `_fields_but_reminded(answer=)`);
`signups/attendance.py` and `admin/signups/attendance.html`; `signups/session_detail.html`,
`signups/manage.html`, `signups/privacy.html`; `signups/static/signups/answer.css` (new,
761 bytes); `purge_old_signups`; `signups/demo.py`; README; `docs/test-tour.md`.
`site.css` and `address.js` are unchanged.

### Tests

102 new tests in five files. `tests/test_family_question.py` (29): the fields and the
migration, the expiry, the admin's field, table and page, Copy and Repeat, a stale page or
a save that read an expired answer never writing it back, the history naming the field and
never the text, the purge. `tests/test_family_answer_form.py` (33): the box, its label, help,
length and error, the summary, the saving and the pending re-send, escaping, the page
byte for byte without a question, no email of any kind holding the answer (the confirmation,
the link again, the move up, the reminder, a note, «My sign-ups», a changed time, the
calling off), signing up writing no history, `address.js` remembering its four fields only
(in node, with a sent form holding an answer), `autocomplete="off"` and `no-store`.
`tests/test_family_answer_pages.py` (30): the manage page's box and its saving, the answer as
text after the start, the question removed, the page a day after, `no-store`, the list at the
door and in print, escaping. `tests/test_family_question_words.py` (6): the privacy sentence
and the demo. `tests/test_family_answer_nowhere.py` (4): with answers of confirmed, pending
and waiting families of a session to come and of one just ended, no public page, feed or
picture (home, both calendars, the session page, «Check your email», «My sign-ups», another
family's manage page, the link card) and nothing printed or shared (programme, year in
numbers and its CSV, poster, QR code, picture to share) nor the admin's lists holds it, while
the list at the door does.

**Re-pinned**, each for the new field only: `tests/test_admin.py`'s `session_post` sends
`question` back as loaded (the session form has the field, Ruling 1602);
`tests/test_copy_session.py`'s source session and `COPIED` gain the question (Copy takes
it); `tests/test_session_at_a_glance.py`'s `PLACES` gains `question` (Ruling 1621). The page
hashes in `test_card_style` and `test_motion` were not touched: without a question the
session page is the same byte for byte (Ruling 1623).

### English msgids

All without context: "question for families"; "Optional. Families can answer it when they
sign up, for example about allergies. Answers are deleted the day after the session.";
"answer"; "Optional. Only the club's organising team sees your answer, and it is deleted
the day after the session."; "Please shorten your answer to %(limit_value)d characters (it
has %(show_value)d)."; "Change your sign-up"; "Answers"; "If a session asks a question, only
the club's organising team sees your answer, and it is deleted the day after the session.";
"Allergies, or anything we should know?"; "Lukas is allergic to nuts."; "We bring a pram for
the little one.".

### Browser check

Playwright and Chromium, an own server and database made by `demo`, at 390 × 844 and
1280 × 900, light and dark; screenshots in the scratchpad. axe (WCAG 2.0/2.1 A and AA and
best practice) finds nothing on any page checked: the gym's session page with its question,
the lantern session's without one, the form sent back with a 520-character answer, the
manage page with the box, the manage page of a started session with the answer as text, and
the list at the door of both sessions. Nothing scrolls sideways on any of them. The box is
316 × 89 px at 390 and 502 × 89 px at 1280, 17 px text, the card's colours in both modes,
`aria-describedby="answer-help"`; with the length error `aria-invalid="true"` and
`aria-describedby="id_answer_error answer-help"`, the sentence «Please shorten your answer to
500 characters (it has 520).» under it and the red border. A sent sign-up leaves one entry in
the tab's storage, `signup:<id>` with the name, email and numbers only, and no answer, before
and after sending; «Check your email» does not show it, and the four confirmation emails
in the server's console hold none of it. Saving only the answer on the manage page comes back
«Gespeichert: 2 Erwachsene · 1 Kind» with the new answer in the box and sends no email. The
form sent back with an answer and both manage pages are `Cache-Control: private, no-store`;
the list at the door has the admin's `no-store`. On the list at 390 the answers wrap under
the names and every Here button stays at 292–367 px, the table ending at 375. Printed (print
emulation and a PDF), the question is above the table and the answers under the names in
black.

### Not done here

The German (Rulings 1612, 1633) is the main session's, including the two demo answers, for
which 1612 has no words; so is a look at the German pages at 390, where the session's
question is the label and the German help line is longer. `tests/test_my_signups_email.py::
test_the_subject_and_the_text_in_english` fails before this round as after it: its golden
text lacks the «Name: …» line of `my_signups_body.txt`.

## 5. The German (Ruling 1660)

- **1660 – The words of Ruling 1612, as written, and the rest in the same voice.**
  - **From Ruling 1612:** «Frage an die Familien», with its help «Freiwillig. Familien
    können sie bei der Anmeldung beantworten, zum Beispiel zu Allergien. Die Antworten werden
    am Tag nach dem Anlass gelöscht.». The form's help «Freiwillig. Nur das Organisationsteam
    des Vereins sieht Ihre Antwort; sie wird am Tag nach dem Anlass gelöscht.». The privacy
    sentence «Wenn ein Anlass eine Frage stellt, sieht nur das Organisationsteam des Vereins
    Ihre Antwort, und sie wird am Tag nach dem Anlass gelöscht.». The demo's question
    «Allergien oder etwas, das wir wissen sollten?».
  - **The rest:**
    - «Antwort» and «Antworten»;
    - the manage page's heading «Anmeldung ändern», beside «Personenzahl ändern» when there
      is no box;
    - the error «Bitte kürzen Sie Ihre Antwort auf %(limit_value)d Zeichen (sie hat
      %(show_value)d).».
  - **The demo's two answers, which 1612 did not give:** «Lukas hat eine Nussallergie.» and
    «Wir bringen den Kinderwagen für die Kleine mit.».
  - **The purge's «Cleared N answers.»** It is a command's output for the operator, and stays
    English like the command's other lines.
  - `tests/test_german_round60.py` (7 tests) was red on the catalogue before and is green.
    The catalogue has 810 translated messages.
