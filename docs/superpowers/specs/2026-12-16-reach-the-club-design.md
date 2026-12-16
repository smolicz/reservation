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
