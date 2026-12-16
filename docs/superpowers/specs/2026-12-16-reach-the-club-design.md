# Round 32: a way to reach the club

Status: spec. Rulings 360–369. No questions were asked; every open point is decided
below as a ruling. Built after round 31.

## 1. Why

A family with a question ("Can our two-year-old come too?", "We are running late")
has no way to reach the club from the site: the footer shows the club name and the
privacy link, and every email comes from `DEFAULT_FROM_EMAIL`, typically a no-reply
address, so a reply goes nowhere. Contact details are something people expect on every
site ([Nielsen Norman Group](https://nngroup.com/articles/contact-us-pages/)), usually
at the foot of each page ([Carleton University](https://carleton.ca/cutheme-docs/intermediate-training/intermediate-training-module-4-site-organization/footer-options/)).
Replies to a no-reply address bounce or are never read, and the usual fix is a
`Reply-To` header pointing to a real inbox
([Twilio](https://www.twilio.com/en-us/blog/insights/why-you-should-not-use-noreplydomain-com-in-your-emails),
[Mailgun](https://www.mailgun.com/blog/deliverability/no-reply-emails-brick-wall-email-communication/)).

## 2. What the organiser sees

On **Website → Appearance**, a new section **Contact**, after the club name and welcome
text:

> **Email for questions** — Families see it at the foot of every page and below the
> sign-up form, and their replies to the club's emails go there. Use a club address
> rather than a private one: it is shown publicly.
>
> **Links** — Up to three addresses, one per line: the club's website, Instagram or
> Facebook page. They appear at the foot of every page.

## 3. What families see

- **Footer** of every member page: the club name, then (when set) the email address as a
  link, then the links, then Privacy and the language switch, as today. A link is named
  after its site: "Instagram", "Facebook", "YouTube", "TikTok", "LinkedIn", "WhatsApp"
  (channel or group invite), otherwise the address's host without `www.` (for example
  "turnverein-muster.ch").
- **Session page**, below the sign-up form (and below the waiting-list form): "Questions?
  Write to the club: info@…" in the muted text style.
- **Emails**: a reply reaches the club. The email's foot says "Questions? Just reply to
  this email." in the plain-text and the HTML version.
- **Printed programme**: below the sessions, "Questions: info@…".

## 4. Rulings

- **Ruling 360 — fields.** `Appearance.contact_email` (`EmailField`, blank) and
  `Appearance.links` (`TextField`, blank), after `welcome_text`; one migration after
  round 31's. Not part of `LOOK`, not in earlier looks, not set by styles.
- **Ruling 361 — links are checked.** On save: blank lines dropped, each line stripped;
  at most three; each must be an `http://` or `https://` address that Django's
  `URLValidator` accepts, at most 200 characters. Errors name the line ("Line 2 is not a
  web address."). Stored one per line, as entered after stripping.
- **Ruling 362 — names of links.** Known hosts (and their subdomains) get the site's name
  from a fixed table: instagram.com, facebook.com (also fb.com), youtube.com (also
  youtu.be), tiktok.com, linkedin.com, whatsapp.com (also chat.whatsapp.com, wa.me). Any
  other address shows its host without `www.`. The names are not translated (they are
  names); nothing is fetched from the address.
- **Ruling 363 — the footer.** The links are plain text links in the footer's existing
  style, separated like the category labels (`·` with an empty alternative text); they
  open in the same tab and carry no `rel="me"` (no ownership is checked). The email address is a `mailto:` link showing the address. The
  footer wraps on narrow screens; nothing scrolls sideways.
- **Ruling 364 — the session page line.** Shown only when an email is set, below the
  form in every state where a form shows, and in the "session has taken place" and
  "cancelled" states too (a family may still have a question). The editor's session
  preview shows it too, since the previews show what families see.
- **Ruling 365 — Reply-To.** Every email to a family (confirm, manage link, moved up,
  reminder, changed, cancelled, note) carries `Reply-To: <contact_email>` when set. The
  `From` stays `DEFAULT_FROM_EMAIL` (sending as the club's own domain would fail SPF and
  DKIM checks). Emails to the organiser (none today) are not affected.
- **Ruling 366 — the email line.** With a contact email the email's foot gains "Questions?
  Just reply to this email." above the "why you are receiving this" line; without one,
  the emails stay byte-for-byte as before.
- **Ruling 367 — the privacy page** keeps `PRIVACY_CONTACT`: the person responsible for
  data protection is set by whoever runs the server, not on the Appearance page.
- **Ruling 368 — the programme.** "Questions: <address>" below the sessions, above the
  QR code's caption, in the programme's small text; nothing when no email is set. The
  poster stays as it is (its space belongs to the QR code).
- **Ruling 369 — scope.** Two fields, the footer, the session line, Reply-To and the
  email line, the programme line, the README and German. No contact form (it would need
  spam protection), no phone number (public numbers attract calls at any hour; a club
  that wants one can add a `tel:` page link later), no icons for the links.

## 5. Tests

- Model and migration; form validation (three lines, a fourth refused, `ftp://` and
  `javascript:` refused, blank lines dropped, line numbers in the errors).
- Link names: each table entry, a subdomain (`m.facebook.com`), an unknown host with and
  without `www.`.
- Footer: nothing new without the fields; the email and the links in order with both; no
  sideways scrolling at 320 px (browser check).
- Session page line in the open, full, past and cancelled states; absent without an email.
- Emails: `Reply-To` on every kind when set and absent otherwise; the new line in both
  versions; byte-for-byte as before without a contact email.
- Programme line.
- German: field labels, help, the session line, the email line, the programme line, the
  link error.

## 6. Out of scope

- A contact form, a phone number, opening hours, a postal address.
- Icons for social networks.
- A separate contact per session.

## 7. Builder check (folded in before planning)

A read-only check against the code after round 28; rounds 29–31 taken into account.

1. **Sending.** Every family email is built by `signups/messages.py` `build_message` and
   sent by `modules/notifications.py` `EmailNotifier.send` through `send_mail`, once per
   family; nothing goes to organisers. `Message` gains `reply_to: str = ""`, set from the
   theme in `build_message`. Nine tests patch `modules.notifications.send_mail` to make
   sending fail, so that name stays: a module-level `send_mail(...)` in
   `modules/notifications.py` builds an `EmailMultiAlternatives` with `reply_to` and the
   HTML alternative. A custom notifier may ignore `reply_to` (README, Extending).
2. **The email foot.** The HTML foot is `{{ club_name }}<br>` and the "why" line; the
   plain-text bodies end with the club name and have no "why" line. The new line goes
   before the club name in both: inline `{% if %}` in the HTML (21 emails are pinned by
   hash, so nothing may change without a contact email) and a shared `_questions.txt`
   include in the seven text bodies. `render_html_email` gets `contact_email` in its
   context, because the note and email previews call it directly.
3. **Footer.** The footer's `<p>` is a wrapping flex row with a gap; the club name and
   Privacy are separated by that gap only. The email and links go inside the same `<p>`,
   between the name and Privacy, separated the same way.
4. **Session page states** are cancelled, over, closed (started, not ended), full and
   open. One line after all of them covers every state.
5. **Previews.** `preview_appearance` builds an unsaved `Appearance` from a fixed list of
   fields: the contact fields are copied from the saved row. Typing in the contact fields
   does not update the previews (the script does not send them).
6. **Programme.** The QR foot comes first on a tight page (`qr_first`), so "below the
   sessions" does not always hold. The line goes in the foot's text, after the club name,
   in its small type. The one-page budgets were measured in Chrome; the browser check
   measures them again with the line.
7. **Fieldset.** `test_copy_session.py` takes the second fieldset as the cover's, so
   **Contact** comes after the cover fieldset.
8. **Validation.** `URLValidator(schemes=["http", "https"])` accepts a user name in the
   address (`https://instagram.com@evil.com`): refused too. Line numbers count the
   lines as typed, blank ones included.
9. **Names.** Host match is "equal to the domain or ends with '.' + domain" (never a plain
   suffix: `notinstagram.com` is not Instagram). Punycode hosts are shown decoded; a
   port is not shown.
10. **Sizes.** `site.css` has about 214 bytes left before rounds 30 and 31. The footer
    needs no new rule, apart from letting a long address wrap. The session line reuses
    `.hint`.
11. **Migration** `theming/0014_contact` (after rounds 30 and 31).

### Rulings from the check

- **Ruling 363 (amended) — the footer.** The address and links sit in the footer's
  existing row between the club name and Privacy, separated by its gap like the
  items there now. There is no "·", so there is no new rule beyond
  `.site-footer a { overflow-wrap: anywhere; }` for a long address at 320 px.
- **Ruling 364 (amended) — the session line** shows in every state, including "closed"
  (the hour while the session runs), placed after the state's own content.
- **Ruling 366 (amended) — the email line** comes right before the club name at the foot of
  the HTML and the plain-text versions.
- **Ruling 368 (amended) — the programme line** is in the QR foot's text, after the club
  name, wherever the foot is placed.
- **Ruling 375 — the previews** show the saved contact details; they follow the fields
  after saving, like the cover picture's file.
- **Ruling 376 — refused addresses.** Besides other schemes, an address with a user name
  or password before the host is refused ("Line 2 is not a web address."). Line numbers
  count the lines as typed.
- **Ruling 377 — the Contact fieldset** comes after the cover picture's, titled
  **Contact**, for editors and (read-only) for viewers.
