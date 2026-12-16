# Round 22: a note to the families — design

Date: 2026-12-16. Status: approved by the controller (the user asked for no
questions; rulings are recorded here).

## 1. Problem

Before a session the organiser often has one more thing to say: "Please
bring indoor shoes", "We meet at the back entrance", "Bring a lantern if you
have one". Today the app only writes to families when the time or place
changes, or when the session is called off. For anything else the organiser
copies addresses out of the admin into their own mail program: slow, easy
to get wrong, and it shows every family's address to every other family
when someone forgets BCC.

Research:
- Event tools let the host send a message ("blast") to everyone registered,
  under the event's branding, from the event's page
  ([Luma: Sending or scheduling event blasts](https://help.luma.com/p/sending-or-scheduling-event-blasts)).
- Guidance for such messages: short, specific subject; logistics people need
  (when to arrive, where to go, what to bring)
  ([Eventbrite: event reminder emails](https://www.eventbrite.com/blog/event-reminder-email-template/)).
- Luma warns that its own reminders may already cover the timing; the note
  should not replace the app's reminder (round 9) but add to it.

## 2. What organisers and families see

On a session's page in the organiser area, next to the Share panel, a
**Write to the families** link opens a short page: who it goes to, a text
box, **Preview**, then **Send**. Each family gets its own email in the
club's look: the note, then the session's facts and the family's own
manage link. Nobody sees anyone else's address. The session page lists the
notes already sent.

## 3. Rulings

- **Ruling 198 — who gets the note.** Every sign-up of the session that is
  confirmed and has an email address. A checkbox **Also the waiting list**
  (off by default) adds the waiting sign-ups. Pending (unconfirmed),
  cancelled and no-email sign-ups get nothing. The page says before sending:
  "Goes to 12 families." and names the confirmed families without an email
  address: "No email address, please tell them yourself: Meier, Rossi."
  A session that is cancelled or over (ended) has no link and the page
  answers 404 for it; a session with nobody to write to shows the page with
  the count 0 and no Send button.
- **Ruling 199 — the note.** Plain text, 1–1000 characters, line breaks
  kept, no HTML (escaped), links not made clickable (copy-paste is enough
  and avoids phishing-looking mails). Subject: "Note about «<title>»"
  (German: "Mitteilung zu «<title>»"). The organiser cannot set the subject:
  it is always recognisable as about this session.
- **Ruling 200 — the email.** A new message kind `NOTE`, in the club's look
  like the others: greeting with the family's name, "A note from <club>
  about <title>:", the note in a quiet framed block (white-space: pre-line),
  then the session facts (`_facts.html`) and the family's manage-link button,
  and the plain-text version. Preheader: the note's first 90 characters.
- **Ruling 201 — preview, then send.** **Preview** shows the email as the
  first recipient will get it (an iframe with `srcdoc`, sandboxed, like the
  Appearance email preview) with the count again, and **Send to 12
  families**. Send re-validates and recounts at that moment: if the count
  changed since the preview, it shows the preview again with the new count
  and "The number of families changed; check and send again." instead of
  sending.
- **Ruling 202 — once only.** Each sent note is stored (`SessionNote`:
  session, text, include_waiting, recipients, failed, sent_at, sent_by).
  A second send of the same text to the same session within 10 minutes is
  refused with "This note was already sent at 14:02." (a double click or a
  reload). After sending, the organiser lands on the session's page with
  "Note sent to 12 families." (and the failed count as a warning, as the
  change notices do).
- **Ruling 203 — the record.** The session page shows **Notes sent**: date
  and time, how many families, who sent it, and the text (collapsed after
  two lines with `<details>`). Notes are deleted with their session.
  An admin `LogEntry` (CHANGE on the session, message "Sent a note to 12
  families.") keeps the history page complete.
- **Ruling 204 — permission.** `signups.change_session`. Organisers with
  view-only access see the notes sent but no link.
- **Ruling 205 — the sender.** Emails go through the notifier like every
  other message (`get_notifier().send(signup, message)`), one per family,
  in the installation's language (as all member emails). No Reply-To is
  added; the footer already names the club.

## 4. Translations (German)

| English | German |
|---|---|
| Write to the families | Den Familien schreiben |
| Note about «%(title)s» | Mitteilung zu «%(title)s» |
| A note from %(club)s about %(title)s: | Eine Mitteilung von %(club)s zu %(title)s: |
| Also the waiting list | Auch an die Warteliste |
| Goes to %(n)s family. / Goes to %(n)s families. | Geht an %(n)s Familie. / Geht an %(n)s Familien. |
| No email address, please tell them yourself: %(names)s | Ohne E-Mail-Adresse, bitte selbst benachrichtigen: %(names)s |
| Preview | Vorschau |
| Send to %(n)s family / Send to %(n)s families | An %(n)s Familie senden / An %(n)s Familien senden |
| The number of families changed; check and send again. | Die Zahl der Familien hat sich geändert. Bitte prüfen und nochmals senden. |
| This note was already sent at %(time)s. | Diese Mitteilung wurde bereits um %(time)s gesendet. |
| Note sent to %(n)s family. / Note sent to %(n)s families. | Mitteilung an %(n)s Familie gesendet. / Mitteilung an %(n)s Familien gesendet. |
| Notes sent | Gesendete Mitteilungen |
| Note | Mitteilung |

## 5. Tests (high level)

- Recipients: confirmed with email; plus waiting when ticked; never
  pending, cancelled or no-email; the no-email names listed.
- 404 for a cancelled or past session; no link there; no link for
  view-only.
- Validation: empty and 1001 characters refused; HTML escaped in the email;
  line breaks kept.
- Preview shows the count and the email; Send with a changed count shows
  the preview again and sends nothing.
- Send: one email per family, each with its own manage link and only its
  own address; subject; plain text; `SessionNote` stored; message shown.
- Double send within 10 minutes refused; after 10 minutes allowed.
- The record on the session page; LogEntry written.
- German subject and body under an English browser.

## 6. Out of scope

Scheduling a note for later; SMS; attachments; replies collected in the
app; notes to all sessions at once.

## 8. Builder check amendments (binding; they win over earlier sections)

The builder read the code at 6b504c9.

- **§8.1 The message.** `NOTE = "note"` in signups/messages.py; `build_message(kind, signup, *,
  note="")` puts `note` in the context (only `NOTE` reads it). Templates `note_subject.txt`,
  `note_body.html`, `note_body.txt` in the shape of `session_changed_*`. `NOTE` joins `KINDS` and
  `GOLDEN` in tests/test_email_html.py (with a default note in that fixture).
- **§8.2 Preheader.** `" ".join(note.split())`, cut with `Truncator(...).chars(90)`.
- **§8.3 Reused msgids.** "Preview", "Hello %(name)s," (`blocktranslate with name=signup.name`) and
  "Manage my sign-up" are reused exactly. New ones are listed in §4 below.
- **§8.4 Plurals** with `ngettext` / `blocktranslate count`, `%(n)d`: "Goes to %(n)d family." /
  "families."; "Send to %(n)d family" / "families"; "Note sent to %(n)d family." / "families.";
  the record line "%(n)d family" / "%(n)d families". German "bitte selbst informieren".
- **§8.5 Without email.** Confirmed sign-ups (plus waiting when ticked) with `email=""`, in queue
  order, autoescaped, joined with ", "; at most 20 names, then "and %(n)d more". Never put names
  into a `messages.*` string.
- **§8.6 When a note is allowed.** One helper `note_allowed(session, now)` in a new
  `signups/notes.py`: not cancelled and `now < session.ends_at` (a note during a running session can
  still help). It decides both the link and the view's 404. **Example sessions are allowed** (the
  controller overrides the builder's suggestion): their addresses are reserved example domains
  (Ruling 171), and organisers trying the app can try the note too.
- **§8.7 Recipients.** `note_recipients(session, include_waiting) -> (with_email, without_email)` in
  `signups/notes.py`, used by the page, the preview and the send; each sign-up gets
  `signup.session = session`.
- **§8.8 Sending.** `services.send_note(session, text, include_waiting, user, now=None) ->
  SessionNote` holds the guard, the loop (`except NotificationError: failed += 1` plus a
  `logger.warning` naming the sign-up's pk) and the record. The admin view calls it, then
  `_warn_failed`.
- **§8.9 Once only, safely.** Text is normalised (`\r\n`/`\r` → `\n`, ends stripped) before
  validation, length counting, comparing and storing. Inside `transaction.atomic()`, lock the session
  row (`select_for_update`, as `_lock` does), refuse when a note with the same session and exactly the
  same normalised text has `sent_at >= now − 10 minutes`, else create the `SessionNote` (failed 0) and
  commit; send after the commit; then update `failed`. The refusal names the earlier time in local
  time ("14:02", `timezone.localtime`).
- **§8.10 Count check.** The preview form carries hidden `text`, `include_waiting` and `expected`
  (re-validated on Send, never trusted). Send recounts; a different count re-renders the preview with
  the new count and the Ruling 201 message, and sends nothing. Preview and Send are POST with CSRF;
  GET shows the empty form.
- **§8.11 Preview.** `<iframe srcdoc="{{ preview_html }}" sandbox="">` with a fixed height. The HTML is
  built with `build_message(NOTE, first_recipient, note=text)` but with placeholder links
  (`SignupUrls("#", "#", "#")`, as the Appearance email preview does): no family's manage token
  appears in the organiser's page. With nobody to write to, the preview uses a placeholder name.
- **§8.12 Subject.** The title is a context value; a test checks a title with `<b>` is escaped in
  the HTML `<title>` and raw in the subject.
- **§8.13 Line breaks.** HTML: `{{ note|linebreaksbr }}` (escapes, then `<br>`); no `white-space:
  pre-line` (classic Outlook ignores it). Text part: the raw note. Test: `a<script>b\nc` →
  `&lt;script&gt;b<br>c` and `a<script>b\nc`.
- **§8.14 Links** stay plain text (mail apps may still make them clickable); no `urlize`.
- **§8.15 Model and migration.** `SessionNote`: `session` FK CASCADE `related_name="notes"`, `text`,
  `include_waiting`, `recipients`, `failed` (default 0), `sent_at` (default now), `sent_by` FK user
  `null=True, on_delete=SET_NULL`, `sent_by_name` (copy of the username), ordering
  `["-sent_at", "-pk"]`. Migration `0008_sessionnote` (renumbered if another round's lands first).
  Not registered in the admin. Notes go with their session (in practice: example sessions removed by
  Remove examples, since sessions with sign-ups cannot be deleted).
- **§8.16 History.** `self.log_change(request, session, message)` with the `ngettext` "Note sent to
  %(n)d families." text.
- **§8.17 View and URL.** `path("<int:pk>/note/", self.admin_site.admin_view(note_view),
  name="signups_session_note")`; 403 without `signups.change_session`; 404 for an unknown or
  disallowed session; context as `remove_examples_view`; template
  `admin/signups/session/note.html` extending `admin/base_site.html`.
- **§8.18 The session page.** New partial `admin/signups/session/_notes.html`, included on a new line
  right after the `_share.html` include; `render_change_form` gets one line,
  `context.update(notes_context(request, saved))`. The link shows when `note_allowed` and the user
  may change; the record shows to anyone who may view: date and time, count, sender, and the text in
  `<details>` whose `<summary>` is the first line.
- **§8.19 Merge-friendly placement.** All logic in `signups/notes.py` (as poster.py and attendance.py);
  admin.py gets only the URL entry (after the `share.png` entry) and the one context line; no edits
  to `_coming_up.html` or `change_list.html`.
- **§8.20 Tests** (tests/test_note.py): recipients (confirmed with email only; waiting when ticked;
  no-email names listed and escaped); 404 for cancelled and ended, 200 for a running and for an
  example session; 403 without change permission; no link for view-only or cancelled; empty,
  whitespace-only and 1001 characters refused, 1000 accepted, CRLF counted once; escaping and line
  breaks (§8.13); preview with count and no token; changed count sends nothing and stores nothing;
  one mail per family with its own manage link and only its own address; German subject and greeting
  under an English browser; second send within 10 minutes refused with the local time (winter and
  summer), allowed after 10 minutes and for a different text, CRLF variant counts as the same; a
  failing send counted, warned and stored, the others still sent; the record and the LogEntry; note
  deleted with its session; the email-HTML suite includes `NOTE`; `makemigrations --check`.
- **§8.21 Messages after sending.** "Note sent to N families." with N = recipients − failed, shown
  only when N > 0; the `_warn_failed` warning when failed > 0. The note is stored either way.

### §4 amended (German)

| English | German |
|---|---|
| Write to the families | Den Familien schreiben |
| Note about «%(title)s» | Mitteilung zu «%(title)s» |
| A note from %(club)s about %(title)s: | Eine Mitteilung von %(club)s zu %(title)s: |
| Also the waiting list | Auch an die Warteliste |
| Goes to %(n)d family. / Goes to %(n)d families. | Geht an %(n)d Familie. / Geht an %(n)d Familien. |
| No email address, please tell them yourself: %(names)s | Ohne E-Mail-Adresse, bitte selbst informieren: %(names)s |
| and %(n)d more | und %(n)d weitere |
| Send to %(n)d family / Send to %(n)d families | An %(n)d Familie senden / An %(n)d Familien senden |
| The number of families changed; check and send again. | Die Zahl der Familien hat sich geändert. Bitte prüfen und nochmals senden. |
| This note was already sent at %(time)s. | Diese Mitteilung wurde bereits um %(time)s gesendet. |
| Note sent to %(n)d family. / Note sent to %(n)d families. | Mitteilung an %(n)d Familie gesendet. / Mitteilung an %(n)d Familien gesendet. |
| Notes sent | Gesendete Mitteilungen |
| No notes sent yet. | Noch keine Mitteilungen gesendet. |
| Note | Mitteilung |
| %(n)d family / %(n)d families | %(n)d Familie / %(n)d Familien |

## 9. Final review fixes (binding)

The final review at b855c8e reproduced five ways a family could get a wrong
or misleading note, or a failure could go unseen. These rulings settle them.

- **Ruling 248 — what is sent is what is in the box.** Send posts the text
  box and the waiting-list box, plus hidden copies of what was previewed.
  If they differ, nothing is sent and the preview is shown again for the new
  text with "The note changed since the preview; check and send again."
  (Works without JavaScript, like the count check.)
- **Ruling 249 — waiting families know where they stand.** A family on the
  waiting list gets the note with one more line: "You are on the waiting
  list for this session. If a place becomes free, we will let you know."
  (in both the HTML and the text part; reuse existing wording where the
  catalogue has it).
- **Ruling 250 — long words wrap.** A pasted long link or word wraps inside
  the note box of the email; the email never gets wider than the phone.
- **Ruling 251 — the guard works per family.** Each stored note keeps which
  sign-ups it reached and which it did not (a new field on `SessionNote`;
  migration `0009_sessionnote_outcome`, renumbered at merge if round 24's
  `0009_category` lands first). Within the ten-minute window, a family
  that already received the same text from the same session is left out.
  So: a double click sends once; a note that reached nobody can be sent
  again at once; ticking the waiting list after a note to the confirmed
  families sends it to the waiting families only, and the preview says how
  many already got it ("2 families already got this note at 08:20 and are
  left out."). When nobody is left, the page says the note was already sent
  and repeats that send's outcome ("…to 2 of 4 families; 2 could not be
  reached: Meier, Rossi").
- **Ruling 252 — failures stay visible.** The "Notes sent" list shows each
  note's outcome: "4 families", or "2 of 4 families · not reached: Meier,
  Rossi", and "with the waiting list" when it was ticked. Names of families
  are shown only here, to organisers, never in messages or logs.
- **Ruling 253 — the button is pressed once.** The send button is disabled
  when the form is submitted (a few lines of script; the server guard stays
  the real protection).
- **Ruling 254 — an interrupted send is recorded.** An unexpected error from
  the notifier for one family is logged with its traceback and counts that
  family as not reached; the note and its outcome are stored whatever
  happens (try/finally), and the history entry is written.
- **Ruling 255 — the preview shows the subject** above the email.
- **Ruling 256 — history in the club's language.** The history entry is
  written in the installation's language, not the sender's browser
  language.
- **Ruling 257 — wording.** The email opens "A note from %(club)s about
  «%(title)s»:" (German "Eine Mitteilung von %(club)s zu «%(title)s»:").
  German: "Ohne E-Mail-Adresse, bitte selbst informieren: …" and "Die
  Mitteilung konnte an keine Familie gesendet werden."
