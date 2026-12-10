# reservation

Online booking for salons (hair, beauty, nails, massage, barbers) and clubs.

Customers open the salon's page, pick one or more services, a team member (or
"no preference"), a day and a free time, and book with their name and email
address. There are no customer passwords: a link in an email confirms the
booking, and another link signs customers in to see all their bookings.

It runs in two ways:

- **One salon per installation** (`TENANCY_MODE=single`), for example on a
  server at the client's premises. This is the default.
- **Many salons on one installation** (`TENANCY_MODE=multi`). Each salon has its
  own address (`<name>.<platform domain>` or its own domain), its own team,
  data and back office; nobody sees another salon's data. The platform's own
  address lists all salons with a search.

The interface is in German, French, Italian and English; each salon chooses the language of its emails.

## What it does

`docs/feature-checklist.md` compares it, point by point, with the salon page
it was modelled on, and records each feature used on a running installation
(`scripts/live/` repeats that check on any many-salons deployment).

**For customers, on the salon's page**

- Profile: name, kind of business, cover picture and logo, description,
  address with a link to the map, phone, WhatsApp, email, website, Instagram,
  Facebook, TikTok, languages spoken, payment methods, amenities, "open now",
  an "Important information" box (parking, what to bring …) and a "New" badge
  for the first three months.
- Opening hours for each day, holidays and closed days.
- Services in categories (with tabs to show one category), with duration,
  price or starting price ("from CHF …") and description. A service can have
  variants, each with its own duration and price (for example "Cleansing,
  60 min" and "with face massage, 90 min"); the page shows the lowest price.
  Several services can be booked together. Services can need a room or a
  piece of equipment (for example one laser): a booking uses it for its whole
  time, so two team members never book the same laser at once. Services the
  salon only books by phone are listed with "by phone". A service can cost
  more or less at certain times (for example 20% less on weekday mornings),
  a team member can take a different time or price for it (for example a
  junior takes longer), it can be bookable online on some weekdays only, and
  it can require payment in advance on its own. A service can have
  preparation time before it and standby time within it (for example while
  colour takes), which the salon can let other customers book; and it can
  need several team members at once (a massage with four hands), who are then
  all taken. Free times follow the salon's grid, and with flexible start
  times also begin right after a booking or end right before the next one;
  the salon can hide times that would leave a gap too short for any service.
- The team, with photos, job titles and their own star rating.
- Pictures (gallery).
- Reviews: overall stars, optional stars for the team and the ambience,
  "would come again" and a comment, only from customers who actually visited
  ("verified visit"), with the salon's replies; average rating and count,
  stars per level, sorting (most relevant, newest, best, lowest), filtering by
  stars, reviews the salon pinned shown first. A
  visit counts a day after the appointment, so the team can mark no-shows
  first; new reviews are shown once the salon has read them (can be switched
  off).
- Booking: services → team member or no preference (with each member's own
  time and price where it differs) → day (week view) → free times (with the
  price where a time costs less or more) → details (name, email, mobile
  phone, message, promo code, gift voucher code, package code, loyalty points,
  news by email, acceptance of the cancellation policy).
- Loyalty points (if the salon uses them): points for every franc paid for a
  visit; with enough points, money off when booking signed in, or at the
  counter. "My bookings" shows the balance and every change.
- Securing bookings with a card (if the salon uses it): customers save a card
  when they book online, nothing is charged; the salon's fee for a missed
  appointment or a late cancellation can later be charged to it. The terms
  are shown on the salon page, in the booking form and on the terms page.
- Waiting list: on a day without free times, customers leave their email
  address; once they confirm it, they are told once when a time frees up on
  that day (a cancellation, a moved booking, an expired hold, a team member
  back from absence). Whoever books first gets the time.
- Confirmation by email link (opening it shows a button, and the tick box for
  news if it was chosen; mail filters that open links confirm nothing); until
  then the time is held for a configurable number of minutes. Signed-in customers book without that step. Where payment in
  advance is required, the payment follows the confirmation.
- Their own booking page: details, add to calendar (.ics), choose another time
  (up to three times), cancel (online until the salon's free-cancellation
  deadline), pay online (also when payment in advance is not required, if the
  salon offers it), rate the visit.
- "My bookings": sign in with a one-time email link; upcoming and past
  bookings, with a link to rate past visits, and loyalty points.
- Gift vouchers: buy online (one of the salon's amounts or any amount from
  CHF 10 to 1000, a design such as birthday, love or Christmas, personal
  message, name of the recipient, a preview before ordering), code by email,
  redeem online or at the salon, check the remaining value, print.
- Special offers: packages of several sessions of a service ("Abo", for
  example 6 laser sessions for the price of 5), with the saving shown; bought
  online or at the salon, valid for a set number of months, each visit booked
  with the package code uses one session (given back if the booking is
  cancelled).
- Emails: confirmation, change, cancellation, reminder before the appointment,
  request for a review after the visit. Optional SMS for reminders and for
  changes or cancellations made by the salon.
- Favourite salons (kept in the browser) and, on the platform's address, a
  search for salons by name, service and place.
- Language switch (German, French, Italian, English); a link can choose the
  language with `?lang=de` (or `fr`, `it`, `en`), and search engines are told
  about each language version.
- Imprint, privacy policy and terms pages (the salon's own text, or a default
  built from its details), linked in the footer; search engines get the
  salon's details, opening hours and rating as schema.org data.

**For the salon, in the back office (`/admin/`)**

- Day calendar with one column per team member; click a free time to book.
- Bookings entered by the team (phone, walk-in), moving, cancelling (the
  customer is told), marking visited or did not turn up, internal notes.
- Services and categories, variants, rooms and equipment, team members with
  the services they offer, their working hours and absences, opening hours,
  holidays.
- Customers with their booking history, notes and loyalty points (give the
  reward at the counter; managers correct points with a reason); CSV
  download; deletion of personal data while keeping anonymous figures.
- Missed appointments: cancel at a customer's request so it counts as their
  cancellation; managers charge the fee for a no-show or a late cancellation
  to the saved card (once per booking; the customer is told by email).
- Services: prices at certain times, time and price per team member,
  weekdays bookable online, payment in advance per service.
- Reviews: read new ones (also by email), show, reply, hide, pin.
- Packages: offers (service, variant, sessions, price, validity, sold
  online), sold packages with remaining sessions and every use, sell or
  mark paid at the counter, use sessions at the counter.
- Waiting list: who is waiting for which day (managers can remove entries).
- Gift vouchers: sell at the counter, mark online orders paid, redeem at the
  counter; promo codes (percentage or amount, validity, maximum uses).
- Reports: bookings, visits, no-shows, cancellations and revenue per month,
  per team member, most booked services, new customers.
- Till: ring up today's visits paid at the salon, products and other items;
  pay by cash (with the change), card, TWINT or other, part with a gift
  voucher; a printable receipt with a running number; products with a price
  and, if wanted, the stock, which each sale counts down; managers cancel a
  receipt (stock and voucher value go back; the receipt stays, marked
  cancelled); the day's takings per payment method for the cash count; CSV
  download of receipts.
- Services: duration, break afterwards, preparation beforehand, standby time
  within the service (for example while colour takes), how many team members
  it needs at once, variants, prices at certain times, weekdays, rooms and
  equipment.
- Salon profile and booking rules: time grid, flexible start times, which
  free times are shown (all, or none that leave too short a gap), booking
  others in standby time, minimum notice, how far ahead,
  free-cancellation deadline and policy text, how long unconfirmed bookings
  are held, payment in advance (required or offered), reminders, review
  requests, checking reviews before they are shown, waiting list, loyalty
  points (points per franc, points for a reward, money off), securing bookings
  with a card and the fees for missed appointments and late cancellations,
  gift vouchers (how long valid, amounts offered), important information,
  legal texts, colour, time zone,
  language of emails.
- Team access with three roles: owner (everything), manager (everything except
  team access), staff (calendar, bookings, customers and the till).
- Club events with sign-up, as before (see "Events" below).

## What you need

- A server with Docker (any small Linux server will do).
- A domain name pointing at that server. For many salons: the platform domain
  and `*.platform domain` (a wildcard DNS entry).
- An email account that can send through SMTP (host, user name, password).

## Install: one salon

```sh
git clone <this repository> reservation && cd reservation
cp .env.example .env
```

Open `.env` and fill in `SITE_DOMAIN`, `SITE_URL`, `SALON_NAME`, a
`SECRET_KEY` and the email details. Then start it and create the first user:

```sh
docker compose up -d
docker compose exec app python manage.py createsuperuser
```

The site is now reachable at your domain, with HTTPS set up automatically.
Log in at `https://<your domain>/admin/` and fill in, in this order:
**Salons** (your profile and booking rules), **Opening hours**, **Service
categories**, **Services**, **Team** (tick the services each person offers;
working hours are optional and default to the opening hours).

To try it with example data first: `docker compose exec app python manage.py demo_salon`.

## Install: many salons

In `.env`, set `PLATFORM_DOMAIN` (for example `salons.example.ch`),
`PLATFORM_NAME`, `POSTGRES_PASSWORD`, a `SECRET_KEY` and the email details.
In DNS, point both `salons.example.ch` and `*.salons.example.ch` at the server.

```sh
docker compose -f compose.multi.yaml up -d
docker compose -f compose.multi.yaml exec app python manage.py createsuperuser
docker compose -f compose.multi.yaml exec app python manage.py create_tenant beauty "Beauty Studio" --owner anna --email anna@example.ch
```

The salon is now at `https://beauty.salons.example.ch/`; Anna logs in at
`https://beauty.salons.example.ch/admin/` and only ever sees her salon. More
salons: run `create_tenant` again, or add them as superuser at
`https://salons.example.ch/admin/`.

A salon can also use its own domain: as superuser, add the host name under the
salon's **Domains** (tick "use in emailed links") and point the domain at the
server. Certificates are fetched automatically, but only for host names that
belong to an active salon.

Owners give their team access under **Back-office access** (user name,
password, role). Deactivating a salon (superuser, untick **active**) takes its
pages offline at once.

## Online payment

Without further settings customers pay at the salon. To take payments online
(cards, TWINT, Apple Pay … through Stripe Checkout), set in `.env`:

```
PAYMENT_BACKEND=modules.stripe.StripeCheckout
STRIPE_SECRET_KEY=sk_live_…
STRIPE_WEBHOOK_SECRET=whsec_…
```

and add a webhook in Stripe for `checkout.session.completed` and
`checkout.session.async_payment_succeeded` pointing at
`https://<your domain>/payments/webhook/`. Gift vouchers and packages are
then paid online; bookings are paid in advance where the salon ticks
**payment in advance required**, and customers may pay a confirmed booking
online where it ticks **customers may pay online in advance** (otherwise they
pay at the salon). If a paid booking is cancelled, or a payment arrives that
cannot be used, the salon gets an email asking it to refund. Salons that tick
**secure online bookings with a card** (and set a fee) have customers save a
card through Stripe Checkout in setup mode instead; the same webhook reports
it. Fees are charged to the saved card from the booking list (action "Charge
the fee …"), as an off-session payment. With many salons, each salon's Stripe account (`acct_…`) goes into
its **payment account** (superuser only) and receives its payments directly;
add the same webhook once more with **Events on connected accounts** and put
both signing secrets into `STRIPE_WEBHOOK_SECRET`, separated by a comma. A
payment counts only if it reached the salon's own account, and only live
payments count with a live key.

## SMS

Optional, in addition to email, for customers who give a mobile number:
reminders, and changes or cancellations made by the salon (never for what the
customers just did themselves).

```
SMS_BACKEND=modules.sms.TwilioSms
TWILIO_ACCOUNT_SID=AC…
TWILIO_AUTH_TOKEN=…
TWILIO_FROM=+41…
SMS_COUNTRY_CODES=41,423,49,43,33,39
```

Texts go only to the number given with a booking whose email address was
confirmed (or that the team entered), at most four a day to any one number,
and only to the country calling codes in `SMS_COUNTRY_CODES` (default:
Switzerland, Liechtenstein, Germany, Austria, France, Italy). Also restrict the
countries in the Twilio console (Messaging → Geo permissions).

## Events

The earlier club sign-up is still included, per salon: events with a place,
start, end, fee text and a maximum number of people, published at
`/events/`. Members sign up with name and email and confirm by email; late
cancellations and no-shows are listed and can be downloaded as CSV.

## Background jobs

The `jobs` container runs every 10 minutes: reminders, review requests after
visits, telling the waiting list about freed times, removal of unconfirmed
bookings whose time has passed and of waiting list entries for past days, and
deletion of event sign-ups older than `SIGNUP_RETENTION_DAYS`. Nothing has to be scheduled
by hand.

## Update

```sh
git pull
docker compose up -d --build        # or: docker compose -f compose.multi.yaml up -d --build
```

Existing installations of the club sign-up keep their data: events are moved
to the one salon, and existing staff users get manager access to it.

When updating an installation that already took online bookings, a customer's
phone number that an unconfirmed online booking could have written into the
customer record is moved into the customer's notes, marked as not checked;
texts go to it again once the team enters it as the phone number.

## Backup

One salon (SQLite): all data, including uploaded pictures, is in the `data`
volume.

```sh
docker compose exec app sqlite3 /data/db.sqlite3 ".backup /data/backup.sqlite3"
docker compose cp app:/data/backup.sqlite3 ./backup.sqlite3
docker compose cp app:/data/media ./media
```

Many salons (PostgreSQL):

```sh
docker compose -f compose.multi.yaml exec db pg_dump -U reservation reservation > backup.sql
docker compose -f compose.multi.yaml cp app:/data/media ./media
```

## Security

- Every row belongs to a salon; every page, link, back-office list, choice and
  form is limited to the salon of the address it is opened at, and the user's
  role there. Links in emails always use the salon's own address, never the
  address a request claims.
- Unknown host names are refused; certificates are only issued for known ones.
- Links that grant access (confirm, manage, sign in) contain long random or
  signed tokens; sign-in links work once, for 30 minutes. Confirm and sign-in
  links act only when the button is pressed. The link to a booking is only ever sent to
  its email address, never shown to whoever typed that address in.
- What is typed into the online booking form stays with that booking: it never
  sets the phone number of an existing customer, the name only of a customer
  not yet confirmed, and news by email only when ticked on the confirmation
  page itself. Messages greet by name only once the address is confirmed.
- An unpaid booking holds its time for at most 30 minutes after confirmation
  plus 30 minutes at the checkout (checkouts expire as well); opening links
  again does not extend it. A promo code used up meanwhile is not honoured.
- Limits per visitor address (IPv6: per /56 network) on booking, confirming,
  cancelling, moving, paying, sign-in links, voucher orders and checks, reviews,
  event sign-ups and back-office logins; per email address on sign-in links,
  event sign-up emails and unconfirmed or unpaid bookings; per network on times
  held without confirmation or payment (3 at once, 8 a day per salon); per
  booking or voucher on moves and payments. Limits per email address count
  `name+anything@` (and Gmail addresses with dots) as the same address. The
  counters are kept in the database for the whole period, independent of any
  cache.
- Back-office logins: 10 attempts in 15 minutes per address (IPv6 /56) and 30
  per /48; 10 wrong passwords an hour and 30 a day per user name, from any
  network. A browser that has signed in to a user name before has its own
  allowance, so guessing someone's password does not lock them out.
- Online bookings are capped: one booking at most 8 hours; per customer at most
  4 upcoming bookings and 8 hours; per network 16 hours of upcoming bookings
  (three times that for neighbouring IPv6 networks of the same /48). The team can
  always book more.
- Visits and no-shows are history: they cannot be cancelled, so gift voucher
  value spent stays spent; only managers can cancel or move a booking that has
  begun, record payments and open the customer's own booking page. A booking
  is marked visited only once confirmed; confirming it in the back office
  checks its time and promo code again. A customer cannot move a booking paid
  with a gift voucher or a package past its last day.
- A package pays only for the service and variant it is for, at most as many
  visits as sessions are left; sessions are taken and given back under the
  same lock as the booking, and every use is recorded.
- A package ordered online can be paid for 24 hours, only while the offer is
  still sold online, and at the offer's price and sessions when the payment
  starts. A second payment for the same order, or one after the salon voided
  it, is reported to the salon for refund (gift vouchers too).
- Rooms and equipment are checked again whenever a booking whose hold ran
  out is confirmed or paid late.
- Waiting list: the address is confirmed with a button on the emailed page
  (link checkers confirm nothing); at most 5 days per address and 10 attempts
  per network a day (every attempt counts), plus the usual request limits;
  every refusal gives the same answer as a new entry, so the page never tells
  whether an address is on the list; services that cannot fit the day are
  refused; a cancellation checks at most 10 combinations at once and the
  regular jobs check the rest; entries are deleted when their day is over.
- Deleting a customer's personal data also removes their review text, the
  buyer details of gift vouchers and packages they bought, their waiting list
  entries, their event sign-ups, and signs
  out any browser signed in as them.
  Voucher uses are never deleted; a cancellation adds a counter-entry.
- Till receipts are never changed or deleted; only a manager can cancel one,
  which puts the products back into stock and gives a gift voucher its value
  back. Prices of products come from the product list, not from the form.
- Upgrading from an earlier version keeps a customer's phone number for texts
  only if no online booking could have set it.
- Back-office roles that may only look at something cannot run its bulk
  actions either.
- Strict Content-Security-Policy, no inline scripts, `X-Frame-Options: DENY`,
  `Referrer-Policy: same-origin`, HSTS and HTTPS redirect, secure cookies.
- Uploaded pictures are size-limited, checked and re-encoded.
- The web server in front of the app cuts off clients that send slowly:
  request headers must arrive within 10 seconds, and a request body at 1 KB
  per second or more, with no pause longer than 30 seconds and within five
  minutes in all. It reads each upload in full before passing it on, so a
  slow sender cannot hold up the app's workers.
- Payment callbacks are checked by signature, time and amount; a saved card
  counts only if it was saved with the salon's own account.
- Fees go to a saved card only by a manager's action, only for a no-show or a
  cancellation after the free-cancellation deadline that the customer asked
  for, never twice for one booking (an open or paid fee blocks another), with
  an idempotency key at Stripe. Ids from Stripe are checked before they are
  used in a request.
- Loyalty points are spent only by a signed-in customer (or by the team), and
  every change is an entry made with the customer's record locked, so points
  cannot be spent twice; cancelled bookings give them back once.
- Spreadsheet downloads cannot start formulas.

`HSTS_INCLUDE_SUBDOMAINS=1` and `HSTS_PRELOAD=1` can be set when every
subdomain of the domain is served over HTTPS.

The results of automated security scans (bandit, pip-audit, semgrep, Django's
deploy check, wapiti scans of the running site, also behind Caddy with TLS, and
a stored cross-site scripting sweep, `scripts/xss_sweep.py`), and how to run
them again, are in [docs/security-scans.md](docs/security-scans.md).

## Settings

All settings are environment variables in `.env`.

| Variable | Meaning | Default |
|---|---|---|
| `TENANCY_MODE` | `single` or `multi` | `single` |
| `SITE_DOMAIN`, `SITE_URL` | Domain and full address (single) | required in single mode |
| `SALON_NAME` | Name of the one salon when it is first created (single) | `Salon` |
| `PLATFORM_DOMAIN`, `PLATFORM_NAME` | Platform domain and its name (multi) | required in multi mode |
| `SECRET_KEY` | Long random text; `openssl rand -hex 32` | required |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Mail server | port `587`, TLS on |
| `DEFAULT_FROM_EMAIL` | Sender address; the salon's name is shown as sender | `noreply@localhost` |
| `TIME_ZONE`, `LANGUAGE_CODE` | Defaults; each salon sets its own | `Europe/Zurich`, `de` |
| `PAYMENT_BACKEND`, `STRIPE_*` | Online payment | pay at the salon |
| `SMS_BACKEND`, `TWILIO_*` | SMS | off |
| `SOCIAL_GOOGLE_*`, `SOCIAL_FACEBOOK_*`, `SOCIAL_APPLE_*` | Sign-in with Google, Facebook or Apple ([docs/social-sign-in.md](docs/social-sign-in.md)) | off |
| `SMS_COUNTRY_CODES` | Country calling codes texts may go to | `41,423,49,43,33,39` |
| `SIGNUP_RETENTION_DAYS` | Days to keep event sign-ups | `365` |
| `WEB_WORKERS` | Web server processes | `2` |
| `DATABASE_URL` | Database location | SQLite file in `/data` |

Without `EMAIL_HOST`, emails are printed to the log (`docker compose logs app`).

## Development

```sh
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
DEBUG=1 python manage.py migrate && DEBUG=1 python manage.py demo_salon
DEBUG=1 python manage.py runserver
SECRET_KEY=test pytest
```

Writing your own payment, notification or identity module: see
[docs/modules.md](docs/modules.md).
