# Round 56: all my sign-ups

The families' side. A family that comes to the playgroup, the gym hour and the forest
afternoon has three sign-ups, and each lives in its own email. To change one, they search
their inbox for the right email. When that email is gone, the only way is to ask the club.

This round adds **My sign-ups**: a small page where a family types its email address. The
site then sends one email to that address listing every sign-up for a session still to
come, each with its link to view, change or cancel. There is no account and no password,
and the page says the same thing whether the address is known or not.

## 1. Why

- **Every ticket site has this, and the shape is the same: type the address, get the
  links by email.**
  - Brushfire sends "a link to access your events" to the address used for registering
    ([Brushfire](https://support.brushfire.com/hc/en-us/articles/202812170-Find-or-Edit-My-Tickets-Orders)).
  - TryBooking's Resend Tickets page takes the booking email
    ([TryBooking](https://learn.trybooking.com/en/articles/41812-looking-up-bookings-and-resending-tickets)).
  - Humanitix resends every order under the address
    ([Humanitix](https://help.humanitix.com/en/articles/8906226-my-attendees-can-t-find-their-tickets-what-can-i-do)).
  - TicketSpice asks for the name and address
    ([TicketSpice](https://help.ticketspice.com/en/articles/8852288-i-can-t-find-my-tickets-how-do-i-get-them-resent)).
- **Sending to the address is the proof.** Whoever reads the email owns the address. The
  page itself shows nothing, so typing someone else's address only sends them an email
  they can ignore.
- **The pieces are here.**
  - Every sign-up already has its own manage link (`m/<token>/`).
  - The emails already wear the club's look.
  - The rate limiter already counts per device.

## 2. Rulings

- **Ruling 1201 — where.**
  - The page is `/my/`, the same in every language, like `/s/…/`.
  - It is linked:
    - from every family page's footer, after the contact and before «Privacy»: «My
      sign-ups»;
    - from every email that has a manage link, as one line under the questions: «All your
      sign-ups: %(url)s».
- **Ruling 1202 — the page.**
  - **Content:**
    - the heading «My sign-ups»;
    - one sentence: «Type the email address you signed up with. We send you one email with
      all your sign-ups for sessions still to come, each with its link to change or cancel
      it.»;
    - one email field (`autocomplete="email"`, required);
    - the honeypot the sign-up form has;
    - a button: «Send me my sign-ups».
  - **Same look as the sign-up form:** the field, its label and its error messages.
    Round 26's typo hint is offered here too, as on the sign-up form.
  - **After sending,** whatever the address: a 303 to `/my/sent/` with «If this address
    has sign-ups for sessions still to come, the email is on its way. It can take a few
    minutes; look in the spam folder too.» The page also has a link back to the home
    page.
  - The address is never shown back. A wrong address can be typed again on `/my/`.
- **Ruling 1203 — no way to learn whether an address is known.**
  - The answer page is the same for a known address, an unknown one, an address with only
    past sign-ups, the honeypot, and the rate limit.
  - The address is not stored anywhere, and the logs show only `/my/`.
  - The time the request takes can differ when an email is sent. For a club's site that
    is accepted: an attacker learns at most that someone with that address signed up for
    something. It is recorded here so a later round can send in the background.
- **Ruling 1204 — the limits.**
  - At most 5 requests per device in an hour (`ratelimit.allow(..., limit=5,
    scope="my")`), and at most 3 emails to the same address in an hour. The address's key
    is a hash, never the address.
  - Over the limit, the answer page is the same and no email goes out (Ruling 1203).
- **Ruling 1205 — which sign-ups.**
  - The address is matched as the sign-up form stores it (one spelling per address,
    `models.py`).
  - **Included:** sign-ups for sessions that haven't ended (`ends_at` after now) and
    aren't cancelled, with status:
    - confirmed;
    - on the waiting list, with its number (round 5);
    - waiting for confirmation: listed with its confirm link instead of the manage link,
      and the words «Not confirmed yet».
  - Cancelled and removed sign-ups are left out. So are sessions that are over or called
    off.
  - **Order:** by the session's start.
  - None at all: no email (Ruling 1203).
- **Ruling 1206 — the email.**
  - **Subject:** «Your sign-ups at %(club)s».
  - **Body:**
    - «Hello,» (no name: a family may have used several names);
    - the list, one entry per sign-up: the session's title, its day and time, its place,
      the people («2 adults, 1 child»), the state when not plain confirmed, and the link;
    - the questions line;
    - the club's name.
  - It comes in HTML and text, in the club's look, like the confirmation email, through
    the same `render_html_email` and the same sending path as the other emails.
  - The language is the one the page was in when the request was made.
  - It is not a note (round 22) and is not counted anywhere.
- **Ruling 1207 — the links in it are the existing ones.**
  - Each sign-up's manage link (`m/<token>/`), or its confirm link (`c/<token>/`), exactly
    as the sign-up's own emails have them. No new token is made, and nothing is
    invalidated.
  - An address that is in the hands of someone else is already a risk to every email the
    club sends. This email adds no new one.
- **Ruling 1208 — tests.**
  - **The page:** the GET; CSRF; the honeypot; an invalid address shows the form's error;
    the footer link on every family page; the line in the confirmation and reminder
    emails.
  - **The sending:**
    - known, unknown, past-only, honeypot and over-limit all give the same 303 and the
      same answer page;
    - only the known address with sessions to come gets the email;
    - the email lists the right sign-ups in order, with the right links (manage, or
      confirm for a pending one) and a waiting number;
    - it leaves out cancelled sign-ups and called-off or past sessions;
    - the address is matched case-insensitively, as stored.
  - **The limits:** per device and per address.
  - **The answer page** has no address in it.
  - **German and English** email subjects.
- **Ruling 1209 — the words.**

| English msgid | German |
|---|---|
| My sign-ups | Meine Anmeldungen |
| Type the email address you signed up with. We send you one email with all your sign-ups for sessions still to come, each with its link to change or cancel it. | Geben Sie die E-Mail-Adresse ein, mit der Sie sich angemeldet haben. Wir schicken Ihnen eine E-Mail mit allen Anmeldungen für kommende Anlässe, jede mit ihrem Link zum Ändern oder Abmelden. |
| Send me my sign-ups | Anmeldungen zuschicken |
| If this address has sign-ups for sessions still to come, the email is on its way. It can take a few minutes; look in the spam folder too. | Wenn es für diese Adresse Anmeldungen für kommende Anlässe gibt, ist die E-Mail unterwegs. Das kann einige Minuten dauern – schauen Sie auch im Spam-Ordner nach. |
| Your sign-ups at %(club)s | Ihre Anmeldungen bei %(club)s |
| All your sign-ups: %(url)s | Alle Ihre Anmeldungen: %(url)s |
| Not confirmed yet | Noch nicht bestätigt |

The German for "Hello,", the people, the waiting number and the links' words are the
catalogue's; the builder check names them.

## 3. The builder check (Rulings 1211–1225)

A read-only check against the code. Where this section and §2 disagree, this section wins.
The round is built after round 54 lands: both touch `signups/templates/signups/base.html`
(54 the `<body>` line, 56 the footer), and only this round changes the pinned page hashes.

- **Ruling 1211 — the query.**
  - `Signup.objects.filter(email=<as stored>, session__starts_at__gt=now,
    session__cancelled_at__isnull=True, session__is_example=False)`.
  - It excludes `status="cancelled"`, uses `select_related("session")`, and orders by the
    session's start, then the key.
  - The address is normalised by `services.normalise_email`, as the sign-up form stores
    it (lowercased and stripped in `save()`), and matched exactly.
  - Removed sign-ups are cancelled ones, so there is no other status.
  - No index on the address: a scan is fine at a club's size, and there is no migration.
- **Ruling 1212 — examples are left out.** The demo's sign-ups have real-looking
  addresses, and the reminders already skip examples.
- **Ruling 1213 — "still to come" means not started.** Replaces §2's "not ended": a
  session that has started can no longer be changed (`Session.is_open`), so its link
  isn't needed.
- **Ruling 1214 — at most 30 sign-ups in the email.**
  - The first 30 by date. When there are more, a last line says «%(n)d more sign-ups are
    not listed here.» (plural).
  - The waiting number uses the existing short msgid «On the waiting list: %(n)s». It costs
    one COUNT per waiting row, at most 30.
- **Ruling 1215 — a new email kind.**
  - `messages.MY_SIGNUPS` with `my_signups_subject.txt`, `my_signups_body.html` and
    `my_signups_body.txt`.
  - It is rendered in the **page's** language (`translation.override(get_language())`),
    because the family asked from that page. `render_html_email` gains an optional `lang`
    so the HTML's `lang` attribute follows.
  - `preheader()` and the base's "why" block name a session. The new kind has its own
    preheader («Your sign-ups at %(club)s») and its own "why" line: «You are receiving
    this because someone asked for the sign-ups of this address on %(club)s's site.»
  - Light only, like every email (`color-scheme: light`).
- **Ruling 1216 — sending.**
  - Through the notifier, as the other emails go, with the first sign-up found as the
    addressee.
  - A `NotificationError` is caught and logged without the address, as
    `services.send_moved_up` does.
  - The page's answer is the same either way (Ruling 1203). It is never «We could not send
    the email»: that would tell whether the address is known.
- **Ruling 1217 — the links.**
  - `links.signup_urls(signup)`: `.confirm` for a pending sign-up, `.manage` for the
    rest. Both are built from `settings.SITE_URL`.
- **Ruling 1218 — the other emails stay as they are.**
  - §2's line «All your sign-ups: %(url)s» in every email with a manage link is dropped
    for this round.
  - The text part's questions include is shared with emails without a manage link, the
    HTML has no such include, and the line would re-pin twenty-odd email snapshots.
  - The footer link on every family page is how families find the page. A later round can
    add the line to the confirmation email alone.
- **Ruling 1219 — the form.**
  - `MySignupsForm` is a plain form with `email` and the honeypot `website`. Its field
    markup and attributes are the sign-up form's: `autocomplete="email"`, `data-hint`,
    `aria-describedby`, and the `.hp` honeypot.
  - Round 26's typo hint is `address.js`, loaded on `/my/`. The form has no
    `data-session`, so the script stores nothing.
- **Ruling 1220 — the view.**
  - `my_signups` (GET, HEAD, POST) and `my_sent` (GET, HEAD), at `my/` and `my/sent/`.
  - **The order of checks:**
    1. the device limit;
    2. the form;
    3. the honeypot;
    4. the address limit;
    5. the query;
    6. the email.
  - **The answers:**
    - An invalid address shows the form's error (status 200), like any form.
    - Every valid address, the honeypot, and either limit give the same **303** to
      `/my/sent/`. The redirect is built by hand, because the house `redirect()` gives 302.
    - Over the limit, the answer is the same 303, not the session page's 429 (Ruling
      1203). That is a deliberate difference.
- **Ruling 1221 — the limits.**
  - `ratelimit.allow_key(key, limit, window)`, with `allow` refactored onto it.
  - **Per device:** 10 an hour (scope `my`), the same as the sign-up form, because school
    and shared addresses are common.
  - **Per address:** 3 an hour. The key is `hmac(SECRET_KEY, address)`: a plain hash of
    an address can be guessed.
  - Someone can use up an address's three requests for an hour. That is accepted: it
    sends nothing, and the family's own emails still work.
- **Ruling 1222 — the footer, the pins, the privacy page.**
  - «My sign-ups» comes right before «Privacy» in the footer.
  - **Re-pinned with this ruling named:**
    - the footer substring in `tests/test_friendly_edges_css.py`;
    - the footer lines in `tests/test_reach_the_club.py`;
    - the three page hashes of `PAGES_BEFORE` (`tests/test_card_style.py`);
    - the six of `PAGES_NONE` (`tests/test_motion.py`).
  - Each hash is re-taken by checking that the only difference from the page before the
    round is the new link.
  - `site.css` is not touched: the page uses the existing classes.
  - **The privacy page** gets a new sentence after the device-address one, and the old one
    is kept as it is: «On “My sign-ups” we also keep the device address, and a coded form
    of the email address typed, for up to an hour, to limit misuse. The email with the
    sign-ups goes only to the address typed, and only if it has sign-ups.» The window is
    `SIGNUP_WINDOW`, for both.
- **Ruling 1223 — URLs.** `my/` and `my/sent/` clash with nothing, round 54's `look/…`
  included.
- **Ruling 1224 — words.**
  - «change or cancel» becomes «change or deregister», the catalogue's «Ändern oder
    abmelden».
  - The people line is `_people.html`'s («2 Erwachsene · 1 Kind»), not §2's comma.
  - «Hello,» is new: «Guten Tag» (the catalogue's greeting has no comma).
  - The rest of §2's table stands, except the dropped «All your sign-ups» line (Ruling
    1218).
  - **New msgids:**
    - «%(n)d more sign-ups are not listed here.» → «%(n)d weitere Anmeldung ist hier
      nicht aufgeführt.» / «%(n)d weitere Anmeldungen sind hier nicht aufgeführt.»;
    - the "why" line → «Sie erhalten diese E-Mail, weil jemand auf der Website von
      %(club)s die Anmeldungen dieser Adresse angefordert hat.»;
    - the privacy sentence → «Für «Meine Anmeldungen» speichern wir ebenfalls die Adresse
      Ihres Geräts und eine verschlüsselte Form der eingegebenen E-Mail-Adresse, höchstens
      eine Stunde lang, um Missbrauch zu verhindern. Die E-Mail mit den Anmeldungen geht nur
      an die eingegebene Adresse, und nur wenn es Anmeldungen gibt.»
- **Ruling 1225 — left to right, light emails.** Both languages are left to right. The
  email follows `email/base.html`: inline styles, the club's palette, `_button.html`, and a
  compact entry per sign-up modelled on `_facts.html`.

## 4. What was built (Rulings 1240a–1240o)

Where the build differs from or adds to §2 and §3, these record what was done.

**Files.**

- New: `signups/mine.py` (`address_key`, `coming_signups`, `send_coming`);
  `signups/templates/signups/my_signups.html` and `my_sent.html`;
  `signups/templates/signups/email/my_signups_subject.txt`, `my_signups_body.html` and
  `my_signups_body.txt`.
- Changed: `signups/ratelimit.py` (`allow_key`, `allow` on top of it); `signups/messages.py`
  (`MY_SIGNUPS`, its preheader, `render_html_email(..., lang=None)`, `Entry`,
  `build_my_signups`); `signups/forms.py` (`MySignupsForm`; the email field's and the
  honeypot's attributes shared with `SignupForm`); `signups/views.py` (`my_signups`,
  `my_sent`); `signups/urls.py` (`my/`, `my/sent/`); `signups/templates/signups/base.html`
  (the footer link); `signups/templates/signups/privacy.html` (the new paragraph);
  `README.md`; `docs/test-tour.md` (§4, step 9).
- `site.css` and `address.js` are not touched, and there is no migration.

**Tests.** `tests/test_my_signups_query.py` (14: the limits, the HMAC, the query),
`tests/test_my_signups_email.py` (15: the email in both languages, its entries, links,
escaping, the 30 and the rest, its size and queries), `tests/test_my_signups_pages.py` (29:
the addresses, the page, an invalid address, the same 303 for every case, both limits, the
address kept nowhere and logged nowhere, a failed send, the notifier, the email's language,
CSRF, the footer on every family page, the privacy paragraph).

**Re-pinned for Ruling 1222**, each after a diff against the page before the round that
shows only ` <a href="/my/">My sign-ups</a>` right before Privacy: the footer substring in
`tests/test_friendly_edges_css.py`; the four footer lines in `tests/test_reach_the_club.py`
(`MY_SIGNUPS`); the three hashes of `PAGES_BEFORE` (`tests/test_card_style.py`) and the other
three of `PAGES_NONE` (`tests/test_motion.py`). §3's «nine» is these six: `PAGES_NONE`
includes `PAGES_BEFORE`.

**Rulings.**

- **Ruling 1240a — the number of the rest.** `coming_signups` gives the first 30 and how
  many more there are. It reads at most 31 rows; only when a 31st comes back does one COUNT
  give the exact number, so 32 sign-ups say «2 more», not «1 more».
- **Ruling 1240b — each entry's link and its words are the sign-up's own.** A pending one:
  «Confirm sign-up» to its confirm link; a waiting one: «Change or leave the waiting list»;
  a place: «Change or deregister»; each as a `_button.html`. All three are the catalogue's.
- **Ruling 1240c — a compact entry.** When, Where and «Your sign-up» (in `_people.html`'s
  words), without the map and the fee, which the session page has; the state as a bold line
  under the rows; no bottom padding in the box, since the button's margin gives it.
- **Ruling 1240d — the text part.** Each link is «words: address» on one line, and, like the
  other emails, the text part has no "why" line.
- **Ruling 1240e — the line for the rest is built with `ngettext`,** so its msgid is §3's
  «%(n)d more sign-ups are not listed here.», with the singular «%(n)d more sign-up is not
  listed here.».
- **Ruling 1240f — the size.** 30 entries make about 73 KB of HTML (10 KB for three),
  tested under 90 KB, below the 102 KB at which Gmail cuts an email.
- **Ruling 1240g — the language is an argument.** `build_my_signups(signups, more, lang)`
  and `send_coming(address, now, lang)`; the view passes `translation.get_language()`, the
  page's.
- **Ruling 1240h — the privacy sentence is its own paragraph** right after the
  device-address one, which stays as it was; round 54's cookie paragraph (Ruling 1043) stays
  where it is.
- **Ruling 1240i — the page's sentence is the field's help line.** It carries
  `id="email-help"`, so the field's `aria-describedby` is the sign-up form's own «email-help
  mail-hint», and the field's markup is the sign-up form's byte for byte.
- **Ruling 1240j — back with an error,** the field has `autofocus` and the title starts with
  «Error:». With one field there is no error summary.
- **Ruling 1240k — a failed send logs only the error's class** («Could not send the
  my-sign-ups email (SMTPRecipientsRefused).»), not its text, which can name the recipient,
  and not the sign-up's key.
- **Ruling 1240l — the answer page.** The sent page's mail hero, the catalogue's «Check your
  email» as its heading, the sentence, and the catalogue's «To the home page» as a secondary
  button. Its title is «Check your email – My sign-ups – <club>».
- **Ruling 1240m — what each limit counts.** The device limit counts every POST, an invalid
  one too, and over it even an invalid address gets the 303 (Ruling 1220's order). The
  address limit counts only valid requests without the honeypot, so a bot filling the
  honeypot cannot use up a family's three. Its cache key is `ratelimit:my-address:<HMAC>`.
- **Ruling 1240n — the link preview.** Both pages keep the base's (the club's name and
  welcome), with their own path.
- **Ruling 1240o — the browser check's own sessions.** The demo's sessions are examples, which
  Ruling 1212 leaves out, so the check gave one demo address three real sessions (a place, the
  second place on a waiting list, one not confirmed). A demo address with only example
  sign-ups got the same answer page and no email.

**The browser check** (port 8560, own SQLite file, `manage.py demo` plus the three real
sessions, Chromium, German, 390 and 1280 px, light and dark): the footer link sits right
before «Datenschutz» and is 44 px tall; `/my/` shows «Meinten Sie name@gmail.com?» for
`name@gmial.com`, and the hint's button puts it in the field; an invalid address comes back
with the German error, the focus in the field and «Fehler:» in the title; the known address,
typed in capitals with spaces, gave one email in the console with the three entries in date
order, «Auf der Warteliste: 2», and the confirm link for the pending one; its three links
open the two manage pages and confirm the third; an unknown address and an example-only
one gave the same page (3496 bytes each time) and no email; the server's log names only
`/my/` and `/my/sent/`. No sideways scroll anywhere, the email included (its buttons 48 px
tall); axe reports no violations on `/my/`, `/my/sent/`, the home page and the privacy page,
in either scheme and width.

**Not done here.** The German of the new msgids is the main session's (`locale/` is not
touched), so the German pages show «My sign-ups» and the other new words in English until
then; `tests/test_my_signups_email.py` checks the German subject through the catalogue, so it
holds before and after. §2's line in the other emails stays dropped (Ruling 1218).

## 5. The German (Ruling 1241)

- **1241 – The German.** §3's table, with the page's sentence ending «zum Ändern oder
  Abmelden» (the English now says "change or deregister"). "Hello," is «Guten Tag», as the
  other emails greet without a name and without a comma. The privacy sentence says the
  address is kept in a «codierte Form» — coded, not encrypted: it is a keyed hash that
  cannot be turned back. The why line: «Sie erhalten diese E-Mail, weil jemand auf der
  Website von %(club)s die Anmeldungen dieser Adresse angefordert hat.» The line for the
  rest: «%(n)d weitere Anmeldung ist hier nicht aufgeführt.» / «%(n)d weitere Anmeldungen
  sind hier nicht aufgeführt.»

## 6. After the code review (Rulings 1242–1245)

The review found that the page tells nothing about an address: the status, the redirect,
the body, the cookies and both limits are the same for a known, an unknown and a past-only
address; only the time to send differs, as Ruling 1203 accepts. Four things were settled.

- **1242 – A flood cannot reset an address's count.** The limits counted in Django's default
  cache, which holds 300 entries and drops the oldest third when full: about 280 posts for
  other addresses from rotating IPv6 addresses pushed the victim's count out, and three more
  emails went to the victim each round. The limits now have a cache of their own
  (`CACHES["ratelimit"]`, 50,000 entries), which nothing else fills, and an IPv6 device is
  counted by its /64 network, the part a household or a phone is given; an IPv4 address
  written as IPv6 is that IPv4 address. A flood now needs some 17,000 posts from as many
  /64 networks within the hour. The admin login's counts and the sign-up form's move with
  them, so a flood no longer resets those either. A restart still empties the counts, as it
  always did; an attacker cannot cause one.
- **1243 – «n more» never below none.** The 31 rows and the count are two reads; a sign-up
  cancelled between them could give «-1 more sign-ups…». The number is now at least 0, and
  no transaction is opened for it (under SQLite's IMMEDIATE mode that would take the write
  lock for a read).
- **1244 – Up to an hour means up to an hour.** Django's memory cache drops an expired entry
  only when it is read again or the cache is full, so on a quiet site a device address or a
  coded email address stayed in memory long after the hour the privacy page names. The
  rate limits' cache deletes the counts past their time, at most once a minute, and every
  request to the site gives it the chance. The privacy page stays as it is.
- **1245 – Each entry names its sign-up.** A sign-up someone made with a mistyped address
  appeared in that address's email as «Your sign-up», with a button that confirms it. Each
  entry now shows the name the sign-up was made under, in both parts of the email, so a
  stranger's sign-up is seen for what it is.
