# Live checks on a running deployment

These scripts use a running `compose.multi.yaml` or `compose.yaml` deployment through its real
pages over `https://`, the way customers, salon owners and staff do. They are
for checking an installation, not for production data: they create three demo
salons with test bookings, orders and accounts.

| Script | What it checks |
| --- | --- |
| `setup.sh` | Fills a fresh many-salons deployment: three demo salons (one with its own domain), their owners, a manager and a staff member, test bookings, a review, a voucher, a fully booked Saturday |
| `setup_single.sh` | Fills a fresh one-salon deployment: the demo salon, its owner, a manager and a staff member, the same test data as the first salon above |
| `walkthrough.py` | Every feature in `docs/feature-checklist.md`, as a customer, the owner and a staff member of the first salon (67 checks) |
| `settings_check.py` | The booking settings (booking window, weekdays, breaks, preparation, standby, team members needed, equipment, flexible start times, gap filter, time and price per team member) on the second salon, each changed, checked on the booking page and put back (13 checks) |
| `iso_check.py` | That salons cannot see or change each other's data: every back-office page of each owner, a manager and a staff member, searches, records opened by id, cookies and passwords used at another salon, links and form choices of another salon |

## Running them

1. Start the stack from an empty database as project `multi`, with
   `PLATFORM_DOMAIN=salons.localhost` in `.env`:

   ```
   docker compose -p multi -f compose.multi.yaml up -d
   ```

   For a test on one machine, add these names to `/etc/hosts` (pointing to
   `127.0.0.1`): `salons.localhost`, `beauty.salons.localhost`,
   `nails.salons.localhost`, `lash.salons.localhost` and `lash-lounge.localhost`.
   No public certificate authority issues certificates for `.localhost`, so
   for such a test Caddy must use its own: in a copy of `Caddyfile.multi` add
   the line `issuer internal` inside the `on_demand` block, and mount that copy
   instead of the original (a small extra compose file with
   `services: caddy: volumes: [./Caddyfile.test:/etc/caddy/Caddyfile:ro]`).
   With real names and a public certificate authority none of this is needed.

2. Fill it (from the repository root; `out/` receives the passwords, the
   seed data and Caddy's certificate authority):

   ```
   scripts/live/setup.sh . out
   ```

3. Run the checks (Python with `requests`):

   ```
   python scripts/live/walkthrough.py out/root.crt . out/passwords.txt
   python scripts/live/settings_check.py out/root.crt .
   python scripts/live/iso_check.py out/root.crt out/passwords.txt out/seed.json .
   ```

   Each prints one line per check, PASS or FAIL with what it saw, and exits
   with 1 if anything failed. The app sends emails to its log when no mail
   server is set up; the walkthrough reads the confirmation and sign-in links
   from there (`docker compose logs app`).

## The one-salon deployment

The walkthrough and the settings check also run on `compose.yaml`, started as
project `single` with `SITE_DOMAIN=termine.localhost` (or another name, given
as `LIVE_HOST` and as the third argument of `setup_single.sh`); add the name to
`/etc/hosts` for a test on one machine. With a `.localhost` name Caddy uses its
own certificate authority by itself, so the Caddyfile needs no change.

```
docker compose -p single -f compose.yaml up -d
scripts/live/setup_single.sh . out
LIVE_MODE=single python scripts/live/walkthrough.py out/root.crt . out/passwords.txt
LIVE_MODE=single python scripts/live/settings_check.py out/root.crt .
```

The isolation check needs several salons and runs only on the many-salons
deployment.

The request limits stay on: the scripts clear them between steps through
`manage.py shell`, the way an administrator would.
