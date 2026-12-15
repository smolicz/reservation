# reservation

A small sign-up system for clubs. An organiser publishes a session and shares
its link, for example in a WhatsApp group. Members sign up with a name and an
email address and confirm through a link in an email; there are no accounts or
passwords. The organiser sees how many people are coming and who cancelled
late or did not turn up.

Each club runs its own copy. The interface is in German and English.

## Try it on your computer

You can try everything on your own computer first, without a server, a domain
or a mail account. Emails are not sent; they appear in the terminal instead,
so you can open the confirmation links from there.

With [Docker](https://docs.docker.com/get-docker/) installed, run this in the
project folder:

```sh
docker build -t reservation .
docker run --rm --name reservation -p 8000:8000 \
  -e SECRET_KEY=try-it-out -e SITE_URL=http://localhost:8000 reservation
```

In a second terminal, create your organiser login:

```sh
docker exec -it reservation python manage.py createsuperuser
```

Then open <http://localhost:8000/admin/>, log in, and follow
**Your first session** below. Open the session's link to sign up as a member;
the email with the confirmation link is printed in the first terminal. Pages
are in German or English, depending on your browser's language. Everything is
deleted when you stop it with Ctrl+C.

Without Docker, Python 3.12 works too; see **Development** at the end.

## What you need

- A server with Docker (any small Linux server will do).
- A domain name pointing at that server, for example `anmeldung.example.ch`.
- An email account that can send through SMTP (host, user name, password).

## Install

```sh
git clone <this repository> reservation && cd reservation
cp .env.example .env
```

Open `.env` and fill in the domain, the site address, a secret key, the club
name and the email details. Then start it and create the first organiser:

```sh
docker compose up -d
docker compose exec app python manage.py createsuperuser
```

The site is now reachable at your domain, with HTTPS set up automatically.

## Your first session

1. Log in at `https://<your domain>/admin/`.
2. Under **Sessions**, add a session: title, place, start, end and, if you
   like, the admission fee as text and a maximum number of people.
3. Save, open the session again and copy the **link to share** into your group.

On the session's page you see the headcount and everyone who signed up. People
who answer some other way can be added by hand in the same table. After the
session, tick **did not turn up** where needed. **Late cancellations and
no-shows**, at the top of the session list, shows them across all sessions
and can be downloaded as a CSV file.

To call a session off, select it in the list and choose **Cancel selected
sessions**. Everyone signed up gets an email. Changing the time or place of a
session also emails everyone signed up.

More organisers can be added under **Users**; tick **Staff status** and give
them the permissions for sessions and sign-ups.

## Update

```sh
git pull
docker compose up -d --build
```

## Backup

All data is in one file. Make a copy and take it off the server:

```sh
docker compose exec app sqlite3 /data/db.sqlite3 ".backup /data/backup.sqlite3"
docker compose cp app:/data/backup.sqlite3 ./backup.sqlite3
```

To restore, stop the application, copy the file back to `/data/db.sqlite3`
and start it again.

## Deleting old data

Names and email addresses of sign-ups are deleted once the session ended more
than `SIGNUP_RETENTION_DAYS` days ago (365 by default). This happens when the
following command runs, so schedule it daily on the server with `crontab -e`:

```
15 3 * * * cd /path/to/reservation && docker compose exec -T app python manage.py purge_old_signups
```

## Settings

All settings are environment variables in `.env`.

| Variable | Meaning | Default |
|---|---|---|
| `SITE_DOMAIN` | Domain the web server answers on | required |
| `SITE_URL` | Full address, used in emailed links | required |
| `SECRET_KEY` | Long random text; `openssl rand -hex 32` | required |
| `CLUB_NAME` | Name shown on pages and in emails | `Verein` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Mail server | port `587`, TLS on |
| `DEFAULT_FROM_EMAIL` | Sender address | `noreply@localhost` |
| `TIME_ZONE` | Time zone for all dates | `Europe/Zurich` |
| `LANGUAGE_CODE` | Language of emails and the default for pages (`de` or `en`) | `de` |
| `SIGNUP_RETENTION_DAYS` | Days to keep sign-ups after a session | `365` |
| `DATABASE_URL` | Database location | SQLite file in `/data` |

Without `EMAIL_HOST`, emails are printed to the log (`docker compose logs app`)
instead of being sent, which is useful for trying things out.

### Using PostgreSQL

SQLite is enough for a club. For a larger installation set
`DATABASE_URL=postgres://user:password@host:5432/dbname` in `.env` and restart.
Existing SQLite data is not moved over automatically.

## Example: Google Cloud

1. In Compute Engine, create a VM: machine type `e2-micro`, region
   `europe-west6` (Zurich), Debian or Ubuntu image, 10 GB disk, and tick
   **Allow HTTP traffic** and **Allow HTTPS traffic**.
2. Under **VPC network → IP addresses**, reserve a static external address for
   the VM, and point your domain's A record at it.
3. Connect with SSH and install Docker: `curl -fsSL https://get.docker.com | sudo sh`.
4. Follow **Install** above.

Google Cloud blocks outgoing mail on port 25. Use your mail provider's port
587, which is the default here.

## Extending

Sign-up identity, notifications and payments are replaceable modules; see
[docs/modules.md](docs/modules.md).

## Development

```sh
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
DEBUG=1 pytest
DEBUG=1 python manage.py migrate
DEBUG=1 python manage.py createsuperuser
DEBUG=1 python manage.py runserver
```

After changing any text, update the German translation:

```sh
DEBUG=1 python manage.py makemessages -l de --ignore ".venv/*" --ignore "tests/*" --no-location
# translate the new entries in locale/de/LC_MESSAGES/django.po, then
DEBUG=1 python manage.py compilemessages -l de --ignore .venv
```

## Licence

MIT, see [LICENSE](LICENSE).
