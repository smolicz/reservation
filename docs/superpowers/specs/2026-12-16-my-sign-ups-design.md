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
