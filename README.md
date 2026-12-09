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

**For customers, on the salon's page**

- Profile: name, kind of business, cover picture and logo, description,
  address with a link to the map, phone, email, website, Instagram, Facebook,
  TikTok, languages spoken, payment methods, amenities, "open now".
- Opening hours for each day, holidays and closed days.
- Services in categories, with duration, price or starting price ("from CHF …")
  and description. Several services can be booked together.
- The team, with photos, job titles and their own star rating.
- Pictures (gallery).
- Reviews: stars and comment, only from customers who actually visited
  ("verified visit"), with the salon's replies; average rating and count. A
  visit counts a day after the appointment, so the team can mark no-shows
  first; new reviews are shown once the salon has read them (can be switched
  off).
- Booking: services → team member or no preference → day (week view) → free
  times → details (name, email, mobile phone, message, promo code, gift voucher
  code, news by email, acceptance of the cancellation policy).
- Confirmation by email link (opening it shows a button, and the tick box for
  news if it was chosen; mail filters that open links confirm nothing); until
  then the time is held for a configurable number of minutes. Signed-in customers book without that step. Where payment in
  advance is required, the payment follows the confirmation.
- Their own booking page: details, add to calendar (.ics), choose another time
  (up to three times), cancel (online until the salon's free-cancellation
  deadline), pay online, rate the visit.
- "My bookings": sign in with a one-time email link; upcoming and past bookings.
- Gift vouchers: buy online (any amount from CHF 10 to 1000, personal message,
  name of the recipient), code by email, redeem online or at the salon, check
  the remaining value.
- Emails: confirmation, change, cancellation, reminder before the appointment,
  request for a review after the visit. Optional SMS for reminders and for
  changes or cancellations made by the salon.
- Favourite salons (kept in the browser) and, on the platform's address, a
  search for salons by name, service and place.
- Language switch (German, French, Italian, English).

**For the salon, in the back office (`/admin/`)**

- Day calendar with one column per team member; click a free time to book.
- Bookings entered by the team (phone, walk-in), moving, cancelling (the
  customer is told), marking visited or did not turn up, internal notes.
- Services and categories, team members with the services they offer, their
  working hours and absences, opening hours, holidays.
- Customers with their booking history and notes; CSV download; deletion of
  personal data while keeping anonymous figures.
- Reviews: read new ones (also by email), show, reply, hide.
- Gift vouchers: sell at the counter, mark online orders paid, redeem at the
  counter; promo codes (percentage or amount, validity, maximum uses).
- Reports: bookings, visits, no-shows, cancellations and revenue per month,
  per team member, most booked services, new customers.
- Salon profile and booking rules: time grid, minimum notice, how far ahead,
  free-cancellation deadline and policy text, how long unconfirmed bookings
  are held, payment in advance, reminders, review requests, checking reviews
  before they are shown, gift vouchers, colour, time zone, language of emails.
- Team access with three roles: owner (everything), manager (everything except
  team access), staff (calendar, bookings and customers).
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
`https://<your domain>/payments/webhook/`. Gift vouchers are then paid online;
bookings are paid in advance where the salon ticks **payment in advance
required**. With many salons, each salon's Stripe account (`acct_…`) goes into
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
visits, removal of unconfirmed bookings whose time has passed, and deletion of
event sign-ups older than `SIGNUP_RETENTION_DAYS`. Nothing has to be scheduled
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
  with a gift voucher past the voucher's last day.
- Deleting a customer's personal data also removes their review text, the
  buyer details of gift vouchers they bought, their event sign-ups, and signs
  out any browser signed in as them.
  Voucher uses are never deleted; a cancellation adds a counter-entry.
- Upgrading from an earlier version keeps a customer's phone number for texts
  only if no online booking could have set it.
- Back-office roles that may only look at something cannot run its bulk
  actions either.
- Strict Content-Security-Policy, no inline scripts, `X-Frame-Options: DENY`,
  `Referrer-Policy: same-origin`, HSTS and HTTPS redirect, secure cookies.
- Uploaded pictures are size-limited, checked and re-encoded.
- Payment callbacks are checked by signature, time and amount.
- Spreadsheet downloads cannot start formulas.

`HSTS_INCLUDE_SUBDOMAINS=1` and `HSTS_PRELOAD=1` can be set when every
subdomain of the domain is served over HTTPS.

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
