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
