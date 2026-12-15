# Share and try: sample data, sharing tools and club emails

Date: 2026-12-15. Status: approved by me under the owner's standing instruction
("no questions asked"); every judgement call is recorded as a **(call)**.

## Why

The owner has not seen the app yet and will try it tomorrow. Three things stand
between a club and a good first week:

1. **An empty installation tells you nothing.** A new club sees one blank list
   until it has typed in a session and signed up to it three times. A sample
   club shows every screen at once: a full session, a late cancellation, a
   no-show on the penalty list.
2. **Getting a session out is still manual.** The core flow is "copy the link
   into WhatsApp". The organiser has to write the message themselves. A poster
   on the kindergarten door needs a QR code from some website.
3. **The emails look like 1998.** The member's second impression is a plain
   text email. Since the last round, the pages carry the club's colour, logo
   and name. The emails should too.

## Changes to earlier decisions

- **(call)** The look-and-theming design listed HTML emails as a non-goal. This round reverses that. The club's look now reaches every page, so the email is the one place a member still sees a bare system. The plain-text part stays exactly as it is, so nothing is lost for clients that prefer text.
- **(call)** The same design allowed no new runtime dependencies. This round adds exactly one: `segno`, for QR codes. It is pure Python and has no dependencies of its own. A hand-written QR encoder would be the bigger risk.

## Non-goals (unchanged from the first design, re-checked)

- No waitlists, no reminders on a timer, no SMS, no shared multi-club hosting.
- No tracking: the share tools make no request to WhatsApp or anyone else until
  a person clicks.
- No new JavaScript framework. Small progressive scripts only; every page still
  works without JavaScript.

## 1. Sample data

`python manage.py demo` fills an empty installation with a sample club week.
`python manage.py demo --remove` takes it out again.

- **(call)** It refuses when any session already exists, with a message saying
  why. It never mixes examples into real data.
- **(call)** Sample sessions are marked: `Session.is_example`, a boolean that
  is not editable and defaults to false. The cost is one migration. In return,
  `--remove` deletes exactly the examples and nothing else, so a deployer can
  try the samples on the real server and clean up safely. Sign-ups go with
  their session, because the foreign key cascades.
- **(call)** Example sessions say so wherever members see them:
  - a "Beispiel"/"Example" chip on the home page card;
  - a notice on the session page: "This is an example. It shows how the page
    looks; nothing takes place." Signing up still works, so the owner can try
    the whole flow.
  - The session's page in the organiser area says it is an example and how to
    remove all examples.
- The content is in the installation's language (`LANGUAGE_CODE`). It goes
  through gettext like every other text, with Swiss German wording (CHF, no
  ß), and is relative to today in the local time zone:

  | Session | When | Shows |
  |---|---|---|
  | Parent-and-child gym | next Saturday 10:00–11:30, max 20 | 4 confirmed families (13 people), 1 pending, 1 deregistration (in time, so not late) |
  | Forest afternoon with campfire | in 10 days, 14:00–17:00, max 15 | exactly full: the "Full" chip on the home page, and "This session is full." with no form on the session page |
  | Lantern crafting | in 3 weeks, 14:00–16:30, no maximum | 2 confirmed, 1 entered by an organiser |
  | Playground meet-up | 2 weeks ago, 15:00–17:00 | 1 no-show, 1 late deregistration, so the penalty list has entries |
  | Children's flea market | in 2 weeks, cancelled | the cancelled state |

- Sample email addresses use `example.org`, which is reserved (RFC 2606), so a
  stray email goes nowhere. Sign-ups are written directly and send no email.
- The command prints each example session's link. It ends with one line on
  `--remove`.
  - **(call)** The past and the cancelled example do not appear on the home
    page, like any past or cancelled session. They are reached through their
    printed links, and the past one through the penalty list.
  - Sample names repeat across sessions. They are unique within a session.

## 2. Sharing tools for organisers

### Share panel on the session page in the organiser area

The panel replaces the read-only "link to share" field. It is a block under the
session's fields, titled "Share" ("Teilen"):

1. **Link**, with a "Copy link" button.
2. **Message for WhatsApp**, a prepared text in a read-only box, with "Copy
   text" and "Open in WhatsApp" (`https://wa.me/?text=…`).
   - **(call)** The text is in the club's language (`LANGUAGE_CODE`), because
     members read it:
     ```
     *Eltern-Kind-Turnen*
     Samstag, 9. Januar 2027, 10:00–11:30
     Turnhalle Schulhaus Sonnenberg
     Anmelden: https://example.ch/s/abc123/
     ```
   - **(call)** Asterisks make the title bold in WhatsApp. An asterisk inside
     the title is removed so it cannot break that formatting.
   - **(call)** The text gives no headcount and no places left: those go stale
     in a chat.
3. **Poster (A4) with QR code**, which opens the printable poster. Next to it,
   **QR code (PNG)** downloads the code alone, for the club's own flyers.

Rules:

- **(call)** The copy buttons need JavaScript. They are hidden until the script
  finds a clipboard to use. Without JavaScript, the link and the text can still
  be selected by hand. After a copy, a polite live region says "Copied".
- **(call)** A cancelled session shows no panel. It shows one line instead:
  "This session is cancelled; there is nothing to share."
- An unsaved session shows "Available after saving.", as the old field did.

### Poster

`/admin/signups/session/<pk>/poster/`, for anyone who may view or change
sessions, like the attendance list.

- A stand-alone A4 page meant for printing (`@page { size: A4; margin: 15mm }`),
  in the club's language:
  - the club's logo, or its name, at the top, on an accent bar in the club's
    colour;
  - the title, very large;
  - a date tile like the member pages, with the time, the place and the fee;
  - the first 300 characters of the description, cut at a word;
  - "Jetzt anmelden" ("Sign up now") over a large QR code (6 cm) for the
    session link, with the link written out below for people who type.
- **(call)** The QR code is always black on white, whatever the club's colour,
  because scanners read that best. It uses error correction level M with a
  4-module quiet zone.
- A "Print" button (hidden when printing and without JavaScript) and a link
  back to the session.
- **(call)** A cancelled session's poster replaces the QR box with a large
  "Cancelled" stamp: the same page then serves as the notice for the door.
- **(call)** On screen it shows as a sheet on a grey background. In print, only
  the sheet.

### QR code download

`/admin/signups/session/<pk>/qr.png`, with the same permission. It is a PNG at
scale 10, black on white, sent with
`Content-Disposition: attachment; filename="qr-<public_id>.png"`.

**(call)** QR codes come from the `segno` package, version 1.6 or later. It is
pure Python with no dependencies of its own, it is mature, and it writes SVG
and PNG without Pillow. Writing a QR encoder by hand would be the larger risk.

## 3. Share button for members

On the session page, while sign-up is open and places are left, there is a
"Tell others" button ("Weitersagen").

- **(call)** Where the phone can share (`navigator.share`), the button opens
  the system share sheet with the title, a one-line text and the URL. Otherwise
  it copies the link and says "Link copied" in a polite live region.
- It is hidden without JavaScript and when neither API exists. Nothing is sent
  anywhere until the member picks a target.
- **(call)** It sits beside the "Add to calendar" link under the session facts. It looks like that link, an icon with underlined text, because it is a light action and not the page's main one. Signing up stays the only button-shaped action above the form.

## 4. Emails in the club's colours

Every email is sent with a plain-text part and an HTML part. The text part
stays exactly as it is.

- **(call)** `Message` gets `html: str = ""`. Notifiers written for the old
  shape keep working and simply ignore it. The built-in email notifier sends
  multipart/alternative when `html` is set.
- **(call)** Layout. It follows conservative email practice:
  - a single centred table, at most 600 px wide;
  - inline styles only;
  - `role="presentation"` on layout tables;
  - `lang` set on `<html>`;
  - `<meta name="color-scheme" content="light">`;
  - a hidden preheader line;
  - no web fonts, and the system font stack.
- Content, top to bottom:
  1. The club's logo (absolute URL with `?v=`, at most 48 px high, alt text =
     club name), or the club name as text when there is no logo, over a 4 px
     accent bar.
  2. The greeting and the main sentence.
  3. **One primary button**, a "bulletproof" table button in the accent fill
     with the on-accent text:
     - "Confirm sign-up" in the confirm email;
     - "Manage my sign-up" in the manage-link and changed emails;
     - no button in the cancelled email.
  4. The session facts as a two-column table (When / Where / Admission fee),
     with the party size where the text email has it.
  5. Secondary links as plain underlined links in the link colour: "Change or
     deregister".
  6. The cancellation note, and the footer: club name, then "You are receiving
     this email because this address was used to sign up for <session>."
- **(call)** The colours come from the club's light palette, already checked
  for contrast: accent fill, on-accent, link colour, page background.
  - **(call)** No dark-mode variant: email clients invert colours by their own
    rules. A light design with AA contrast survives inversion best.
- All text is autoescaped (the text templates are not). A name like
  `<script>` must arrive as text.
- **(call)** A preview of each email for organisers is out of scope for this
  round. Recorded as a follow-up.

## 5. Docs and language

- README:
  - "Try it on your computer" gains `python manage.py demo`.
  - New short sections: "Sharing a session" and "Posters and QR codes".
  - A note that emails carry the club's look.
- German translations for every new string: Swiss spelling, "Sie".

## Testing

- Demo:
  - refuses on a non-empty database;
  - creates the table above;
  - the penalty list has entries;
  - the full session shows "This session is full." and its home card shows "Full";
  - `--remove` leaves real sessions untouched.
- Share text: a pure function, tested for the format, asterisk removal,
  translation and URL encoding.
- Poster and QR: permissions (anonymous → login, no permission → 403, view-only
  → 200), content, PNG magic bytes, `Content-Disposition`.
- Member share button: present only while open and not full; hidden by
  default.
- Emails:
  - multipart with both parts;
  - text part byte-identical to before;
  - HTML escapes hostile names;
  - the button href is the confirm URL;
  - accent colours are used;
  - the logo appears only when one is set.
- Browser:
  - Playwright screenshots of the share panel, the poster and an email;
  - axe on the poster and on the session page with the share button.
