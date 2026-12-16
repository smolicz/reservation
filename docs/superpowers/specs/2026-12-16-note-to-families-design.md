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
