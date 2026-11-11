# Verein Sign-up System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A self-hosted web app where club members sign up for sessions with a name and an email link, and organisers see the headcount and a list of late cancellations and no-shows.

**Architecture:** One Django project. The `signups` app holds the core: models, the rules in `services.py`, member pages and the organiser admin. The `modules` package holds three small interfaces (identity, notifications, payments), each with one built-in implementation, chosen in settings by dotted path. The core reaches email and payments only through `modules.loader`.

**Tech Stack:** Python 3.12, Django 5.2 LTS, SQLite (PostgreSQL via `DATABASE_URL`), pytest + pytest-django, gunicorn, whitenoise, dj-database-url, Docker, Caddy.

**Spec:** `docs/superpowers/specs/2026-11-11-reservation-design.md`

## Global Constraints

- No member accounts or passwords. Only organisers log in (Django admin users).
- Member data stored: name, email, adults, children, status, flags, timestamps. Nothing else.
- Emails are sent only in response to an action. No scheduler, no background worker.
- Core code (`signups/`) never imports `django.core.mail` or any payment code; it goes through `modules.loader`.
- Server-rendered templates, mobile first, no JavaScript framework.
- All user-facing text is wrapped for translation. Source strings are English; German ships complete; `LANGUAGE_CODE` defaults to `de`.
- Default `TIME_ZONE` is `Europe/Zurich`. All datetimes are timezone-aware.
- Runtime dependencies are limited to: `django>=5.2,<6`, `gunicorn`, `whitenoise`, `dj-database-url`, `psycopg[binary]`.
- Party limits: adults 0–20, children 0–20, adults + children at least 1.
- Default cancellation cutoff: 24 hours. Default retention: 365 days.
- Licence: MIT.
- Service functions take an optional `now` argument (default `timezone.now()`) so tests control time.

## Review Focus

1. **Confirmation link opened twice** (double click, or a mail scanner fetching it first): the second visit shows the confirmed page, no error, no double count. Test in Task 4 and Task 6.
2. **Two parties confirm at the same moment for the last places:** only what fits is confirmed; the other sees "full". Test in Task 4.
3. **Same email typed differently** (`Anna@Example.ch `, `anna@example.ch`): treated as one sign-up, no duplicate. Test in Task 4.
4. **Email server unreachable during sign-up:** the member sees a plain "could not send the email, please try again" message, not an error page, and trying again works. Test in Task 6.
5. **Nonsense numbers** (0 adults and 0 children, negative, 500): the form rejects them with a readable message. Test in Task 6.

---

## File Structure

```
pyproject.toml, manage.py, LICENSE, .gitignore, .env.example
config/settings.py, urls.py, wsgi.py
modules/__init__.py
modules/notifications.py   Message, NotificationError, Notifier, EmailNotifier
modules/identity.py        IdentityBackend, EmailLinkIdentity
modules/payments.py        PaymentProvider, PayOnArrival
modules/loader.py          get_notifier(), get_identity(), get_payments()
signups/models.py          Session, Signup
signups/links.py           SignupUrls, signup_urls()
signups/messages.py        build_message() and message kind constants
signups/services.py        all sign-up and session rules
signups/forms.py           SignupForm, NumbersForm
signups/ratelimit.py       allow()
signups/views.py, urls.py  member pages
signups/admin.py           organiser area
signups/penalties.py       penalty admin view and CSV
signups/management/commands/purge_old_signups.py
signups/templates/signups/...   pages and email/ texts
locale/de/LC_MESSAGES/django.po
tests/factories.py, tests/test_*.py
Dockerfile, entrypoint.sh, compose.yaml, Caddyfile
README.md, docs/modules.md
```

---

### Task 1: Project skeleton

**Files:**
- Create: `pyproject.toml`, `manage.py`, `.gitignore`, `LICENSE`, `.env.example`, `config/__init__.py`, `config/settings.py`, `config/urls.py`, `config/wsgi.py`, `signups/__init__.py`, `signups/apps.py`, `modules/__init__.py`, `tests/__init__.py`, `tests/test_settings.py`

**Interfaces:**
- Produces: settings read from environment variables, with these names and defaults:
  `SECRET_KEY` (required unless `DEBUG=1`), `DEBUG` (`0`), `SITE_URL` (`http://localhost:8000`), `CLUB_NAME` (`Verein`), `DATABASE_URL` (`sqlite:///<BASE_DIR>/db.sqlite3`), `EMAIL_HOST`, `EMAIL_PORT` (`587`), `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` (`1`), `DEFAULT_FROM_EMAIL`, `TIME_ZONE` (`Europe/Zurich`), `LANGUAGE_CODE` (`de`), `SIGNUP_RETENTION_DAYS` (`365`), `TRUST_PROXY` (`0`).
- Produces: settings `IDENTITY_BACKEND = "modules.identity.EmailLinkIdentity"`, `NOTIFIER_BACKEND = "modules.notifications.EmailNotifier"`, `PAYMENT_BACKEND = "modules.payments.PayOnArrival"`, `LANGUAGES = [("de", "Deutsch"), ("en", "English")]`, `LOCALE_PATHS = [BASE_DIR / "locale"]`.

- [ ] **Step 1: Initialise the repository and commit the existing docs**

```bash
git init && git add docs && git commit -m "docs: design and plan"
```

- [ ] **Step 2: Create `pyproject.toml`**

Project name `reservation`, `requires-python = ">=3.12"`, the runtime dependencies from Global Constraints, a `dev` extra with `pytest` and `pytest-django`, and:

```toml
[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "config.settings"
testpaths = ["tests"]
```

Create a virtualenv and run `pip install -e ".[dev]"`.

- [ ] **Step 3: Write the failing test `tests/test_settings.py`**

```python
from django.conf import settings

def test_defaults():
    assert settings.TIME_ZONE == "Europe/Zurich"
    assert settings.LANGUAGE_CODE == "de"
    assert settings.USE_TZ is True
    assert settings.SIGNUP_RETENTION_DAYS == 365
    assert settings.PAYMENT_BACKEND == "modules.payments.PayOnArrival"
    assert "signups" in settings.INSTALLED_APPS
```

- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect failure (no `config` module)**

- [ ] **Step 5: Create the Django project files**

`config/settings.py` reads the variables above with `os.environ`. Middleware includes `whitenoise.middleware.WhiteNoiseMiddleware` and `django.middleware.locale.LocaleMiddleware`. Cache is the default local-memory cache. In tests (`"pytest" in sys.modules`) set `EMAIL_BACKEND` to the locmem backend. When `TRUST_PROXY` is on, set `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`. `config/urls.py` mounts `admin/` only for now. `LICENSE` is the MIT text with holder "reservation contributors". `.env.example` lists every variable with a comment.

- [ ] **Step 6: Run `DEBUG=1 pytest -q` and `DEBUG=1 python manage.py check`; expect 1 passed and "no issues"**

- [ ] **Step 7: Commit** (`chore: project skeleton`)

---

### Task 2: Models

**Files:**
- Create: `signups/models.py`, `signups/migrations/0001_initial.py` (generated), `tests/factories.py`, `tests/test_models.py`

**Interfaces:**
- Produces `Session` fields: `public_id` (unique, default `secrets.token_urlsafe(6)`), `title`, `description` (blank), `place`, `starts_at`, `ends_at`, `fee_text` (blank), `max_people` (nullable positive integer), `cutoff_hours` (default 24), `cancelled_at` (nullable).
- Produces `Session` API: `cutoff_at -> datetime` (property), `is_cancelled -> bool` (property), `has_started(now=None) -> bool`, `is_open(now=None) -> bool` (not cancelled and not started), `headcount() -> tuple[int, int]` (confirmed adults, confirmed children), `places_left(exclude=None) -> int | None` (`None` when unlimited; never below 0; `exclude` is a `Signup` left out of the count).
- Produces `Signup` fields: `session` (FK, `related_name="signups"`), `name`, `email` (blank), `adults`, `children`, `status` (`Signup.Status.PENDING | CONFIRMED | CANCELLED`, default pending), `token` (unique, default `secrets.token_urlsafe(32)`), `manual` (bool), `late_cancel` (bool), `no_show` (bool), `created_at`, `confirmed_at`, `cancelled_at`.
- Produces `Signup.party_size -> int` (property) and a unique constraint on (`session`, `email`) where `email` is not empty.
- Produces test helpers `make_session(**overrides) -> Session` (default: starts in 7 days, lasts 2 hours, unlimited) and `make_signup(session, **overrides) -> Signup` (default: 1 adult, 1 child, confirmed, `confirmed_at` = now, unique email).

- [ ] **Step 1: Write `tests/factories.py` and the failing tests in `tests/test_models.py`**

```python
import pytest
from datetime import timedelta
from django.db import IntegrityError
from django.utils import timezone
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db

def test_cutoff_is_24_hours_before_start():
    s = make_session()
    assert s.cutoff_at == s.starts_at - timedelta(hours=24)

def test_headcount_counts_only_confirmed():
    s = make_session()
    make_signup(s, adults=2, children=3)
    make_signup(s, adults=1, children=1, status=Signup.Status.PENDING)
    make_signup(s, adults=1, children=1, status=Signup.Status.CANCELLED)
    assert s.headcount() == (2, 3)

def test_places_left():
    assert make_session().places_left() is None
    s = make_session(max_people=10)
    a = make_signup(s, adults=2, children=2)
    assert s.places_left() == 6
    assert s.places_left(exclude=a) == 10
    make_signup(s, adults=10, children=0, manual=True)
    assert s.places_left() == 0

def test_open_states():
    s = make_session()
    assert s.is_open()
    assert not s.is_open(now=s.starts_at)
    s.cancelled_at = timezone.now()
    assert not s.is_open()

def test_same_email_twice_in_one_session_is_rejected():
    s = make_session()
    make_signup(s, email="a@example.ch")
    with pytest.raises(IntegrityError):
        make_signup(s, email="a@example.ch")

def test_blank_emails_do_not_collide():
    s = make_session()
    make_signup(s, email="", manual=True)
    make_signup(s, email="", manual=True)

def test_tokens_are_long_and_unique():
    s = make_session()
    a, b = make_signup(s), make_signup(s)
    assert a.token != b.token and len(a.token) >= 40
```

- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_models.py -q`; expect import failure**
- [ ] **Step 3: Implement the models as listed in Interfaces and run `python manage.py makemigrations signups`**
- [ ] **Step 4: Run the tests; expect 7 passed**
- [ ] **Step 5: Commit** (`feat: session and signup models`)

---

### Task 3: Pluggable modules and messages

**Files:**
- Create: `modules/notifications.py`, `modules/identity.py`, `modules/payments.py`, `modules/loader.py`, `signups/links.py`, `signups/messages.py`, `signups/templates/signups/email/{confirm,manage_link,session_changed,session_cancelled}_{subject,body}.txt`, `tests/test_modules.py`
- Modify: `config/urls.py` (include `signups.urls`), create `signups/urls.py` with the two named routes below pointing at placeholder views that Task 6 replaces.

**Interfaces:**
- Consumes: `Signup`, `Session` from Task 2.
- Produces URL names: `confirm` at `c/<str:token>/`, `manage` at `m/<str:token>/`.
- Produces `signups.links.SignupUrls` (dataclass: `confirm: str`, `manage: str`, `session: str`) and `signup_urls(signup) -> SignupUrls`, absolute URLs built from `settings.SITE_URL`. The `session` URL is `SITE_URL + "/s/<public_id>/"`.
- Produces `signups.messages`: constants `CONFIRM = "confirm"`, `MANAGE_LINK = "manage_link"`, `SESSION_CHANGED = "session_changed"`, `SESSION_CANCELLED = "session_cancelled"`; `build_message(kind: str, signup) -> Message`. Subject and body come from the two templates for that kind, rendered with `signup`, `session`, `urls`, `club_name`, in `settings.LANGUAGE_CODE`.
- Produces `modules.notifications`: `Message` (dataclass: `kind`, `subject`, `body`), `NotificationError(Exception)`, `Notifier` base with `send(self, signup, message: Message) -> None`, and `EmailNotifier`. `EmailNotifier.send` does nothing when `signup.email` is empty and raises `NotificationError` when sending fails (`smtplib.SMTPException` or `OSError`).
- Produces `modules.identity`: `IdentityBackend` base with `start(self, signup) -> None` (issue the challenge for a pending sign-up) and `resolve(self, token: str) -> Signup | None`; `EmailLinkIdentity` sends the `CONFIRM` message through `get_notifier()` and resolves by `Signup.token`.
- Produces `modules.payments`: `PaymentProvider` base with `checkout_url(self, signup, return_url: str) -> str | None` (`None` means nothing to pay now); `PayOnArrival` always returns `None`.
- Produces `modules.loader`: `get_notifier()`, `get_identity()`, `get_payments()`, each returning a new instance of the class named in settings via `django.utils.module_loading.import_string`.

- [ ] **Step 1: Write the failing tests in `tests/test_modules.py`**

```python
import pytest
from unittest import mock
from django.core import mail
from modules import loader
from modules.notifications import EmailNotifier, NotificationError
from modules.identity import EmailLinkIdentity
from modules.payments import PayOnArrival
from signups import messages
from signups.links import signup_urls
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db

def test_loader_returns_configured_defaults():
    assert isinstance(loader.get_notifier(), EmailNotifier)
    assert isinstance(loader.get_identity(), EmailLinkIdentity)
    assert isinstance(loader.get_payments(), PayOnArrival)

def test_loader_honours_settings(settings):
    settings.PAYMENT_BACKEND = "tests.test_modules.FakePayments"
    assert isinstance(loader.get_payments(), FakePayments)

class FakePayments(PayOnArrival):
    pass

def test_urls_are_absolute(settings):
    settings.SITE_URL = "https://club.example"
    su = make_signup(make_session())
    urls = signup_urls(su)
    assert urls.confirm == f"https://club.example/c/{su.token}/"
    assert urls.manage == f"https://club.example/m/{su.token}/"

def test_identity_start_sends_confirm_link():
    su = make_signup(make_session(title="Spielnachmittag"), status=Signup.Status.PENDING, email="p@example.ch")
    EmailLinkIdentity().start(su)
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["p@example.ch"]
    assert signup_urls(su).confirm in mail.outbox[0].body
    assert "Spielnachmittag" in mail.outbox[0].subject

def test_identity_resolve():
    su = make_signup(make_session())
    assert EmailLinkIdentity().resolve(su.token) == su
    assert EmailLinkIdentity().resolve("nope") is None

def test_confirm_message_states_the_cancellation_rule():
    su = make_signup(make_session())
    body = messages.build_message(messages.CONFIRM, su).body
    assert "24" in body and signup_urls(su).manage in body

def test_notifier_skips_blank_email():
    su = make_signup(make_session(), email="", manual=True)
    EmailNotifier().send(su, messages.build_message(messages.SESSION_CANCELLED, su))
    assert mail.outbox == []

def test_notifier_wraps_send_failures():
    su = make_signup(make_session())
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        with pytest.raises(NotificationError):
            EmailNotifier().send(su, messages.build_message(messages.CONFIRM, su))

def test_pay_on_arrival_needs_nothing():
    assert PayOnArrival().checkout_url(make_signup(make_session()), "https://x/") is None
```

- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_modules.py -q`; expect import failure**
- [ ] **Step 3: Implement the modules, links, messages and email templates**

Email bodies are plain text. `confirm_body.txt` contains: session title, date, time and place; the confirm link; the manage link; the fee text; and the sentence that deregistering less than `{{ session.cutoff_hours }}` hours before the start, or not turning up, is recorded. `manage_link_body.txt` contains the manage link. `session_changed_body.txt` gives the new time and place plus the manage link. `session_cancelled_body.txt` says the session will not take place.

- [ ] **Step 4: Run the tests; expect 9 passed**
- [ ] **Step 5: Commit** (`feat: identity, notification and payment modules`)

---

### Task 4: Sign-up and confirmation rules

**Files:**
- Create: `signups/services.py`, `tests/test_signup_rules.py`

**Interfaces:**
- Consumes: Task 2 models; `get_identity()`, `get_notifier()`; `messages.build_message`, `messages.MANAGE_LINK`.
- Produces in `signups.services`:
  - `MAX_PARTY = 20`
  - `class SignupClosed(Exception)`, `class NotEnoughPlaces(Exception)`
  - `class ConfirmOutcome(enum.Enum)`: `CONFIRMED`, `ALREADY_CONFIRMED`, `FULL`, `CLOSED`
  - `normalise_email(email: str) -> str` (strip, lower-case)
  - `request_signup(session, *, name, email, adults, children, now=None) -> tuple[Signup, bool]`. Raises `SignupClosed` if `not session.is_open(now)`. New email: creates a pending sign-up, calls `get_identity().start(signup)`, returns `(signup, True)`. Existing pending sign-up for that email: updates its name and numbers, calls `start` again, returns `(signup, False)`. Existing confirmed or cancelled sign-up: sends `MANAGE_LINK` through the notifier, changes nothing, returns `(signup, False)`. `NotificationError` propagates to the caller.
  - `confirm_signup(signup, now=None) -> ConfirmOutcome`. Runs in `transaction.atomic()` and locks the session row with `select_for_update()`. `CLOSED` if the session is not open; `ALREADY_CONFIRMED` if already confirmed; `FULL` if `party_size` exceeds `places_left(exclude=signup)`; otherwise sets status and `confirmed_at` and returns `CONFIRMED`. A cancelled sign-up is not confirmable here and returns `ALREADY_CONFIRMED` unchanged (the view sends the member to the manage page).

- [ ] **Step 1: Write the failing tests in `tests/test_signup_rules.py`**

```python
import pytest
from django.core import mail
from signups import services
from signups.services import ConfirmOutcome, SignupClosed
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DATA = dict(name="Anna", email="anna@example.ch", adults=1, children=2)

def test_new_signup_is_pending_and_sends_one_email():
    s = make_session()
    su, created = services.request_signup(s, **DATA)
    assert created and su.status == Signup.Status.PENDING
    assert s.headcount() == (0, 0)
    assert len(mail.outbox) == 1

def test_same_email_typed_differently_is_one_signup():
    s = make_session()
    a, _ = services.request_signup(s, **DATA)
    b, created = services.request_signup(s, **{**DATA, "email": " Anna@Example.CH "})
    assert a.pk == b.pk and not created
    assert s.signups.count() == 1

def test_repeat_while_pending_updates_numbers_and_resends_confirm():
    s = make_session()
    services.request_signup(s, **DATA)
    su, _ = services.request_signup(s, **{**DATA, "children": 3})
    assert su.children == 3 and len(mail.outbox) == 2

def test_repeat_after_confirm_sends_manage_link_and_changes_nothing():
    s = make_session()
    su, _ = services.request_signup(s, **DATA)
    services.confirm_signup(su)
    again, _ = services.request_signup(s, **{**DATA, "children": 9})
    assert again.children == 2
    assert f"/m/{su.token}/" in mail.outbox[-1].body

def test_signup_refused_after_start_or_when_cancelled():
    s = make_session()
    with pytest.raises(SignupClosed):
        services.request_signup(s, now=s.starts_at, **DATA)

def test_confirm_counts_once_even_if_link_opened_twice():
    s = make_session()
    su, _ = services.request_signup(s, **DATA)
    assert services.confirm_signup(su) is ConfirmOutcome.CONFIRMED
    su.refresh_from_db()
    assert services.confirm_signup(su) is ConfirmOutcome.ALREADY_CONFIRMED
    assert s.headcount() == (1, 2)

def test_confirm_refused_when_party_does_not_fit():
    s = make_session(max_people=4)
    make_signup(s, adults=1, children=1)
    su, _ = services.request_signup(s, **DATA)  # party of 3, 2 left
    assert services.confirm_signup(su) is ConfirmOutcome.FULL
    su.refresh_from_db()
    assert su.status == Signup.Status.PENDING

def test_two_parties_for_the_last_places_only_one_gets_in():
    s = make_session(max_people=3)
    a, _ = services.request_signup(s, **DATA)
    b, _ = services.request_signup(s, **{**DATA, "email": "b@example.ch"})
    assert services.confirm_signup(a) is ConfirmOutcome.CONFIRMED
    assert services.confirm_signup(b) is ConfirmOutcome.FULL
    assert sum(s.headcount()) == 3

def test_confirm_after_start_is_closed():
    s = make_session()
    su, _ = services.request_signup(s, **DATA)
    assert services.confirm_signup(su, now=s.starts_at) is ConfirmOutcome.CLOSED
```

- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_signup_rules.py -q`; expect import failure**
- [ ] **Step 3: Implement the functions listed in Interfaces**
- [ ] **Step 4: Run the tests; expect 9 passed**
- [ ] **Step 5: Commit** (`feat: sign-up and confirmation rules`)

---

### Task 5: Deregistering, coming back, changing numbers, session changes

**Files:**
- Modify: `signups/services.py`
- Create: `tests/test_change_rules.py`

**Interfaces:**
- Consumes: Task 4 services and exceptions.
- Produces in `signups.services`:
  - `cancel_signup(signup, now=None) -> None`. Raises `SignupClosed` once the session has started or is cancelled. Sets status cancelled and `cancelled_at`. Sets `late_cancel = True` only when `signup.confirmed_at < session.cutoff_at <= now`. A pending sign-up is cancelled without a flag.
  - `rejoin_signup(signup, now=None) -> None`. For a cancelled sign-up: raises `SignupClosed` if the session is not open, `NotEnoughPlaces` if the party does not fit; otherwise status confirmed, `confirmed_at = now`, `late_cancel = False`, `cancelled_at = None`.
  - `change_numbers(signup, adults, children, now=None) -> None`. Raises `SignupClosed` if the session is not open, `NotEnoughPlaces` if the new party exceeds `places_left(exclude=signup)`. Lowering always succeeds.
  - `session_changed(session) -> int`. Clears `late_cancel` on every sign-up of the session, sends `SESSION_CHANGED` to every confirmed sign-up, and returns the number of sends that raised `NotificationError`.
  - `cancel_session(session, now=None) -> int`. Sets `cancelled_at`, clears `late_cancel` and `no_show` on its sign-ups, sends `SESSION_CANCELLED` to every confirmed sign-up, returns the number of failed sends.

- [ ] **Step 1: Write the failing tests in `tests/test_change_rules.py`**

```python
import pytest
from datetime import timedelta
from django.core import mail
from signups import services
from signups.services import NotEnoughPlaces, SignupClosed
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
H = lambda n: timedelta(hours=n)

def confirmed(s, hours_before_start, **kw):
    return make_signup(s, confirmed_at=s.starts_at - H(hours_before_start), **kw)

def test_cancel_before_cutoff_is_free():
    s = make_session(); su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(25))
    assert su.status == Signup.Status.CANCELLED and not su.late_cancel
    assert s.headcount() == (0, 0)

def test_cancel_inside_cutoff_is_late_but_allowed():
    s = make_session(); su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(23))
    assert su.status == Signup.Status.CANCELLED and su.late_cancel

def test_cancel_exactly_at_cutoff_is_late():
    s = make_session(); su = confirmed(s, 100)
    services.cancel_signup(su, now=s.cutoff_at)
    assert su.late_cancel

def test_signup_made_inside_cutoff_is_never_late():
    s = make_session(); su = confirmed(s, 3)
    services.cancel_signup(su, now=s.starts_at - H(1))
    assert not su.late_cancel

def test_custom_cutoff_hours():
    s = make_session(cutoff_hours=48); su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(30))
    assert su.late_cancel

def test_no_cancel_after_start():
    s = make_session(); su = confirmed(s, 100)
    with pytest.raises(SignupClosed):
        services.cancel_signup(su, now=s.starts_at)

def test_rejoin_clears_late_flag():
    s = make_session(); su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(5))
    services.rejoin_signup(su, now=s.starts_at - H(4))
    assert su.status == Signup.Status.CONFIRMED and not su.late_cancel

def test_rejoin_refused_when_full():
    s = make_session(max_people=2); su = confirmed(s, 100)
    services.cancel_signup(su, now=s.starts_at - H(50))
    make_signup(s, adults=1, children=1)
    with pytest.raises(NotEnoughPlaces):
        services.rejoin_signup(su, now=s.starts_at - H(40))

def test_change_numbers_within_and_beyond_capacity():
    s = make_session(max_people=5); su = confirmed(s, 100, adults=1, children=1)
    make_signup(s, adults=1, children=1)
    services.change_numbers(su, 1, 2)              # 3 of 3 available to this party
    with pytest.raises(NotEnoughPlaces):
        services.change_numbers(su, 2, 2)
    services.change_numbers(su, 1, 0)              # lowering always works
    assert su.party_size == 1

def test_change_numbers_allowed_inside_cutoff_but_not_after_start():
    s = make_session(); su = confirmed(s, 100)
    services.change_numbers(su, 2, 2, now=s.starts_at - H(1))
    with pytest.raises(SignupClosed):
        services.change_numbers(su, 1, 1, now=s.starts_at)

def test_session_changed_clears_late_flags_and_notifies_confirmed_only():
    s = make_session()
    make_signup(s, email="in@example.ch")
    make_signup(s, email="out@example.ch", status=Signup.Status.CANCELLED, late_cancel=True)
    make_signup(s, email="", manual=True)
    assert services.session_changed(s) == 0
    assert [m.to for m in mail.outbox] == [["in@example.ch"]]
    assert not s.signups.filter(late_cancel=True).exists()

def test_cancel_session_notifies_and_wipes_penalties():
    s = make_session()
    make_signup(s, email="in@example.ch", no_show=True)
    services.cancel_session(s)
    assert s.is_cancelled and len(mail.outbox) == 1
    assert not s.signups.filter(no_show=True).exists()
```

- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_change_rules.py -q`; expect attribute errors**
- [ ] **Step 3: Implement the five functions**
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed**
- [ ] **Step 5: Commit** (`feat: cancellation, rejoin, number changes, session changes`)

---

### Task 6: Member pages

**Files:**
- Create: `signups/forms.py`, `signups/ratelimit.py`, `signups/views.py`, `signups/templates/signups/{base,home,session_detail,signup_sent,confirm_result,manage}.html`, `signups/static/signups/site.css`, `tests/test_member_pages.py`
- Modify: `signups/urls.py` (replace the Task 3 placeholders)

**Interfaces:**
- Consumes: everything in `signups.services`; `get_identity()`, `get_payments()`; `NotificationError`.
- Produces URL names and paths: `home` `/`, `session_detail` `/s/<public_id>/`, `signup_sent` `/s/<public_id>/sent/`, `confirm` `/c/<token>/`, `manage` `/m/<token>/`.
- Produces `SignupForm` (fields `name`, `email`, `adults`, `children`, plus a hidden honeypot `website`) and `NumbersForm` (`adults`, `children`). Both enforce the party limits from Global Constraints.
- Produces `ratelimit.allow(request, limit=10, window=3600) -> bool`, counting per client address in the Django cache. The address is the first entry of `X-Forwarded-For` when `settings.TRUST_PROXY` is on, otherwise `REMOTE_ADDR`.

Behaviour:
- **Home:** lists sessions that have not ended and are not cancelled, soonest first.
- **Session page (GET):** shows title, date, time, place, description, fee text, and the cancellation rule with the session's cutoff hours. Shows the form when open and not full; otherwise a "full", "sign-up closed" or "cancelled" notice and no form. Unknown `public_id` gives 404.
- **Session page (POST):** a filled honeypot returns the "sent" redirect without creating anything. Over the rate limit returns status 429 with a message. A valid form calls `request_signup` and redirects to `signup_sent`. `NotificationError` re-renders the form with "We could not send the email. Please try again in a moment." `SignupClosed` re-renders the page in its closed state.
- **Sent page:** says to check the inbox; identical whether the sign-up was new or a repeat.
- **Confirm (GET):** `get_identity().resolve(token)`; unknown token gives 404. A cancelled sign-up redirects to `manage`. Otherwise call `get_payments().checkout_url(signup, return_url=<manage URL>)`; if it returns a URL, redirect there; else call `confirm_signup` and render `confirm_result.html` for the outcome: confirmed and already-confirmed look the same and show the manage link; full and closed explain why.
- **Manage (GET):** shows the sign-up, its status, and the session. Read-only once the session has started or is cancelled. Inside the cutoff, and only when cancelling would be recorded as late, the deregister button is preceded by a warning that says so.
- **Manage (POST):** field `action` is `cancel`, `update` or `rejoin`, calling the matching service. `NotEnoughPlaces` and `SignupClosed` re-render with a message. Success redirects back to `manage`.

- [ ] **Step 1: Write the failing tests in `tests/test_member_pages.py`**

```python
import pytest
from datetime import timedelta
from unittest import mock
from django.core import mail
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=2, website="")

@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()

def url(s): return reverse("session_detail", args=[s.public_id])

def test_home_lists_only_upcoming_live_sessions(client):
    make_session(title="Upcoming")
    make_session(title="Past", starts_at=timezone.now() - timedelta(days=2), ends_at=timezone.now() - timedelta(days=2))
    make_session(title="Called off", cancelled_at=timezone.now())
    body = client.get("/").content.decode()
    assert "Upcoming" in body and "Past" not in body and "Called off" not in body

def test_session_page_shows_rule_and_form(client):
    s = make_session(fee_text="CHF 5")
    body = client.get(url(s)).content.decode()
    assert "CHF 5" in body and "24" in body and 'name="email"' in body

def test_signup_flow_end_to_end(client):
    s = make_session()
    r = client.post(url(s), FORM)
    assert r.status_code == 302 and r.url == reverse("signup_sent", args=[s.public_id])
    su = Signup.objects.get()
    r = client.get(reverse("confirm", args=[su.token]))
    assert r.status_code == 200 and reverse("manage", args=[su.token]) in r.content.decode()
    assert s.headcount() == (1, 2)

def test_confirm_link_opened_twice_shows_same_page(client):
    s = make_session(); client.post(url(s), FORM); su = Signup.objects.get()
    first = client.get(reverse("confirm", args=[su.token]))
    second = client.get(reverse("confirm", args=[su.token]))
    assert first.status_code == second.status_code == 200
    assert s.headcount() == (1, 2)

@pytest.mark.parametrize("adults,children", [(0, 0), (-1, 2), (500, 0), (1, 21)])
def test_nonsense_numbers_rejected(client, adults, children):
    s = make_session()
    r = client.post(url(s), {**FORM, "adults": adults, "children": children})
    assert r.status_code == 200 and Signup.objects.count() == 0

def test_email_failure_shows_message_and_retry_works(client):
    s = make_session()
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        r = client.post(url(s), FORM, HTTP_ACCEPT_LANGUAGE="en")
    assert r.status_code == 200 and "could not send" in r.content.decode().lower()
    assert client.post(url(s), FORM).status_code == 302
    assert Signup.objects.count() == 1 and len(mail.outbox) == 1

def test_honeypot_creates_nothing(client):
    s = make_session()
    assert client.post(url(s), {**FORM, "website": "http://spam"}).status_code == 302
    assert Signup.objects.count() == 0

def test_rate_limit(client):
    s = make_session()
    for i in range(10):
        client.post(url(s), {**FORM, "email": f"p{i}@example.ch"})
    assert client.post(url(s), {**FORM, "email": "p11@example.ch"}).status_code == 429

def test_full_started_and_cancelled_sessions_hide_the_form(client):
    full = make_session(max_people=2); make_signup(full)
    started = make_session(starts_at=timezone.now() - timedelta(minutes=5))
    off = make_session(cancelled_at=timezone.now())
    for s in (full, started, off):
        assert 'name="email"' not in client.get(url(s)).content.decode()

def test_unknown_links_are_404(client):
    assert client.get("/s/nope/").status_code == 404
    assert client.get("/c/nope/").status_code == 404
    assert client.get("/m/nope/").status_code == 404

def test_manage_cancel_update_rejoin(client):
    s = make_session(); su = make_signup(s, adults=1, children=1)
    m = reverse("manage", args=[su.token])
    client.post(m, {"action": "update", "adults": 2, "children": 3})
    assert s.headcount() == (2, 3)
    client.post(m, {"action": "cancel"})
    assert s.headcount() == (0, 0)
    client.post(m, {"action": "rejoin"})
    assert s.headcount() == (2, 3)

def test_get_never_cancels(client):
    s = make_session(); su = make_signup(s)
    client.get(reverse("manage", args=[su.token]) + "?action=cancel")
    su.refresh_from_db()
    assert su.status == Signup.Status.CONFIRMED

def test_late_warning_shown_only_when_it_applies(client):
    s = make_session(starts_at=timezone.now() + timedelta(hours=5))
    old = make_signup(s, confirmed_at=timezone.now() - timedelta(days=3))
    fresh = make_signup(s, confirmed_at=timezone.now())
    assert 'data-late-warning' in client.get(reverse("manage", args=[old.token])).content.decode()
    assert 'data-late-warning' not in client.get(reverse("manage", args=[fresh.token])).content.decode()

def test_manage_is_read_only_after_start(client):
    s = make_session(starts_at=timezone.now() - timedelta(minutes=1)); su = make_signup(s)
    m = reverse("manage", args=[su.token])
    assert 'name="action"' not in client.get(m).content.decode()
    client.post(m, {"action": "cancel"})
    su.refresh_from_db()
    assert su.status == Signup.Status.CONFIRMED
```

The late warning element carries the attribute `data-late-warning`.

- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_member_pages.py -q`; expect failures**
- [ ] **Step 3: Implement forms, rate limit, views, URLs, templates and a small stylesheet**

`base.html` sets the viewport meta tag, shows `CLUB_NAME`, and uses one narrow column readable on a phone. Number inputs use `inputmode="numeric"`. Every state-changing form uses POST with the CSRF token.

- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed**
- [ ] **Step 5: Run `DEBUG=1 python manage.py runserver`, create a session in the shell, and walk the flow in a browser at phone width**
- [ ] **Step 6: Commit** (`feat: member sign-up, confirm and manage pages`)

---

### Task 7: Organiser admin

**Files:**
- Create: `signups/admin.py`, `tests/test_admin.py`

**Interfaces:**
- Consumes: `services.session_changed`, `services.cancel_session`, `signups.links.signup_urls`.
- Produces: `SessionAdmin` and `SignupAdmin` registered on the default admin site.

Behaviour:
- **Session list:** title, start, place, headcount as "A adults + C children = N", maximum, cancelled yes/no. Ordered by start, newest first.
- **Session form:** fields from the spec (title, description, place, start, end, fee text, maximum, cutoff hours). Read-only on the form: the public link (absolute URL, for copying into WhatsApp) and the headcount. Sign-ups appear as an inline table with name, email, adults, children, status, late flag, no-show mark, all editable; pending and cancelled rows are visibly distinguished by the status column.
- **Saving a changed session:** when `starts_at` or `place` differs from the stored value, call `session_changed` after saving. If it returns a non-zero count, show an admin warning naming how many emails failed.
- **Cancelling:** an admin action "Cancel selected sessions" calls `cancel_session` for each, with the same warning on failures.
- **Deleting:** `has_delete_permission` is false for a session that has any sign-up.
- **Manual sign-ups:** a sign-up created in the admin (inline or its own form) is saved with `manual=True`, `status=CONFIRMED`, `confirmed_at=now`, and no email is sent. Email is optional. The maximum is not enforced here.
- **Sign-up list:** filters by session, status, late flag, no-show; actions "Mark as no-show" and "Clear no-show".

- [ ] **Step 1: Write the failing tests in `tests/test_admin.py`**

```python
import pytest
from datetime import timedelta
from django.core import mail
from django.urls import reverse
from signups.models import Session, Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db

def session_post(s, **changes):
    data = dict(title=s.title, description=s.description, place=s.place,
                starts_at_0=s.starts_at.date(), starts_at_1=s.starts_at.time(),
                ends_at_0=s.ends_at.date(), ends_at_1=s.ends_at.time(),
                fee_text=s.fee_text, max_people="", cutoff_hours=s.cutoff_hours)
    data.update({"signups-TOTAL_FORMS": 0, "signups-INITIAL_FORMS": 0,
                 "signups-MIN_NUM_FORMS": 0, "signups-MAX_NUM_FORMS": 1000})
    data.update(changes)
    return data

def test_change_page_shows_public_link_and_headcount(admin_client, settings):
    settings.SITE_URL = "https://club.example"
    s = make_session(); make_signup(s, adults=2, children=3)
    body = admin_client.get(reverse("admin:signups_session_change", args=[s.pk])).content.decode()
    assert f"https://club.example/s/{s.public_id}/" in body
    assert "2" in body and "3" in body and "5" in body

def test_moving_the_place_emails_confirmed_members_and_clears_late_flags(admin_client):
    s = make_session(place="Hall A")
    make_signup(s, email="in@example.ch")
    make_signup(s, email="gone@example.ch", status=Signup.Status.CANCELLED, late_cancel=True)
    admin_client.post(reverse("admin:signups_session_change", args=[s.pk]), session_post(s, place="Hall B"))
    assert [m.to for m in mail.outbox] == [["in@example.ch"]]
    assert not Signup.objects.filter(late_cancel=True).exists()

def test_editing_only_the_description_sends_nothing(admin_client):
    s = make_session(); make_signup(s)
    admin_client.post(reverse("admin:signups_session_change", args=[s.pk]), session_post(s, description="new"))
    assert mail.outbox == []

def test_cancel_action(admin_client):
    s = make_session(); make_signup(s, email="in@example.ch")
    admin_client.post(reverse("admin:signups_session_changelist"),
                      {"action": "cancel_sessions", "_selected_action": [s.pk]})
    s.refresh_from_db()
    assert s.is_cancelled and len(mail.outbox) == 1

def test_session_with_signups_cannot_be_deleted(admin_client):
    s = make_session(); make_signup(s)
    r = admin_client.post(reverse("admin:signups_session_delete", args=[s.pk]), {"post": "yes"})
    assert r.status_code == 403 and Session.objects.filter(pk=s.pk).exists()

def test_empty_session_can_be_deleted(admin_client):
    s = make_session()
    admin_client.post(reverse("admin:signups_session_delete", args=[s.pk]), {"post": "yes"})
    assert not Session.objects.filter(pk=s.pk).exists()

def test_manual_signup_is_confirmed_without_email_and_may_exceed_max(admin_client):
    s = make_session(max_people=1)
    admin_client.post(reverse("admin:signups_signup_add"),
                      {"session": s.pk, "name": "Via WhatsApp", "email": "", "adults": 2, "children": 2,
                       "status": Signup.Status.CONFIRMED})
    su = Signup.objects.get()
    assert su.manual and su.status == Signup.Status.CONFIRMED and su.confirmed_at
    assert s.headcount() == (2, 2) and mail.outbox == []

def test_no_show_actions(admin_client):
    su = make_signup(make_session())
    cl = reverse("admin:signups_signup_changelist")
    admin_client.post(cl, {"action": "mark_no_show", "_selected_action": [su.pk]})
    su.refresh_from_db(); assert su.no_show
    admin_client.post(cl, {"action": "clear_no_show", "_selected_action": [su.pk]})
    su.refresh_from_db(); assert not su.no_show

def test_admin_requires_login(client):
    assert client.get(reverse("admin:signups_session_changelist")).status_code == 302
```

Action names are `cancel_sessions`, `mark_no_show`, `clear_no_show`.

- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_admin.py -q`; expect failures**
- [ ] **Step 3: Implement `signups/admin.py`**

Detect changed fields in `save_model` through `form.changed_data`. Set the manual defaults in `SignupAdmin.save_model` and in `SessionAdmin.save_formset` for new inline rows.

- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed**
- [ ] **Step 5: Commit** (`feat: organiser admin`)

---

### Task 8: Penalty list and CSV

**Files:**
- Create: `signups/penalties.py`, `signups/templates/admin/signups/penalties.html`, `tests/test_penalties.py`
- Modify: `signups/services.py`, `signups/admin.py` (register the URL and link to it from the session list)

**Interfaces:**
- Produces `services.PenaltyRow` (dataclass: `name`, `email`, `session_title`, `session_starts_at`, `kind`) where `kind` is `"late"` or `"no_show"`, and `services.penalty_rows() -> list[PenaltyRow]`: one row per flag (a sign-up with both flags yields two rows), sessions that were cancelled excluded, newest session first.
- Produces admin URL name `admin:signups_penalties` at `admin/signups/penalties/`, staff only. `?format=csv` returns `text/csv` with header `name,email,session,date,kind` and the attachment filename `penalties.csv`.

- [ ] **Step 1: Write the failing tests in `tests/test_penalties.py`**

```python
import csv, io, pytest
from django.urls import reverse
from django.utils import timezone
from signups import services
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db

def test_rows():
    s = make_session(title="Play")
    make_signup(s, name="Late", status=Signup.Status.CANCELLED, late_cancel=True)
    make_signup(s, name="Absent", no_show=True)
    make_signup(s, name="Fine")
    make_signup(make_session(cancelled_at=timezone.now()), name="Ignored", no_show=True)
    rows = services.penalty_rows()
    assert sorted((r.name, r.kind) for r in rows) == [("Absent", "no_show"), ("Late", "late")]
    assert rows[0].session_title == "Play"

def test_page_and_csv(admin_client):
    make_signup(make_session(title="Play"), name="Absent", email="a@example.ch", no_show=True)
    u = reverse("admin:signups_penalties")
    assert "Absent" in admin_client.get(u).content.decode()
    r = admin_client.get(u + "?format=csv")
    assert r["Content-Type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(r.content.decode())))
    assert rows[0] == ["name", "email", "session", "date", "kind"]
    assert rows[1][0] == "Absent" and rows[1][4] == "no_show"

def test_staff_only(client):
    assert client.get(reverse("admin:signups_penalties")).status_code == 302
```

- [ ] **Step 2: Run `DEBUG=1 pytest tests/test_penalties.py -q`; expect failures**
- [ ] **Step 3: Implement `penalty_rows`, the view (wrapped in `admin_site.admin_view`), the template extending `admin/base_site.html`, and the URL via `SessionAdmin.get_urls`**

Values written to the CSV that begin with `=`, `+`, `-` or `@` are prefixed with a single quote, so a name cannot run as a spreadsheet formula.

- [ ] **Step 4: Add a test for that prefix (name `=SUM(A1)` exports as `'=SUM(A1)`), then run `DEBUG=1 pytest -q`; expect all passed**
- [ ] **Step 5: Commit** (`feat: penalty list with CSV export`)

---

### Task 9: Data retention command

**Files:**
- Create: `signups/management/__init__.py`, `signups/management/commands/__init__.py`, `signups/management/commands/purge_old_signups.py`, `tests/test_purge.py`

**Interfaces:**
- Produces: `python manage.py purge_old_signups` deletes every sign-up whose session ended more than `settings.SIGNUP_RETENTION_DAYS` days ago, keeps the sessions, and prints `Deleted N sign-ups.`

- [ ] **Step 1: Write the failing test**

```python
import pytest
from datetime import timedelta
from django.core.management import call_command
from django.utils import timezone
from signups.models import Session, Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db

def test_purge(capsys):
    ago = lambda d: timezone.now() - timedelta(days=d)
    old = make_session(starts_at=ago(366), ends_at=ago(366))
    recent = make_session(starts_at=ago(364), ends_at=ago(364))
    make_signup(old); make_signup(recent)
    call_command("purge_old_signups")
    assert Signup.objects.filter(session=old).count() == 0
    assert Signup.objects.filter(session=recent).count() == 1
    assert Session.objects.count() == 2
    assert "Deleted 1 sign-ups." in capsys.readouterr().out
```

- [ ] **Step 2: Run it; expect "Unknown command"**
- [ ] **Step 3: Implement the command**
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed**
- [ ] **Step 5: Commit** (`feat: purge old sign-ups`)

---

### Task 10: German translation

**Files:**
- Create: `locale/de/LC_MESSAGES/django.po`, `locale/de/LC_MESSAGES/django.mo`, `tests/test_translations.py`
- Modify: any template or Python file with user-facing text not yet wrapped in `{% translate %}` / `gettext_lazy`

**Interfaces:**
- Consumes: all templates, forms, admin labels, model `verbose_name`s and email templates from earlier tasks.

- [ ] **Step 1: Write the failing tests**

```python
import pathlib, pytest
from django.core import mail
from django.urls import reverse
from signups import services
from tests.factories import make_session

pytestmark = pytest.mark.django_db
PO = pathlib.Path("locale/de/LC_MESSAGES/django.po")

def test_every_string_is_translated():
    import re
    text = PO.read_text(encoding="utf-8")
    entries = text.split("\n\n")[1:]                      # skip the header entry
    untranslated = [e for e in entries if re.search(r'^msgstr ""\s*$', e, re.M) and 'msgstr[0]' not in e]
    assert untranslated == []
    assert "#, fuzzy" not in text

def test_german_page_and_email(client, settings):
    settings.LANGUAGE_CODE = "de"
    s = make_session()
    body = client.get(reverse("session_detail", args=[s.public_id]), HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert "Anmelden" in body and "Sign up" not in body
    services.request_signup(s, name="Anna", email="a@example.ch", adults=1, children=1)
    assert "bestätigen" in mail.outbox[0].body.lower()

def test_english_for_english_browsers(client):
    s = make_session()
    body = client.get(reverse("session_detail", args=[s.public_id]), HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert "Sign up" in body
```

The sign-up button's source string is `Sign up`, translated `Anmelden`. The confirm email body uses the verb `bestätigen`.

- [ ] **Step 2: Run them; expect failure (no catalogue)**
- [ ] **Step 3: Run `python manage.py makemessages -l de`, translate every entry into natural Swiss-standard German (use "ss", not "ß"; address members with "Sie"), then `python manage.py compilemessages`**
- [ ] **Step 4: Run `DEBUG=1 pytest -q`; expect all passed**
- [ ] **Step 5: Commit** (`feat: German translation`)

---

### Task 11: Packaging and documentation

**Files:**
- Create: `Dockerfile`, `entrypoint.sh`, `.dockerignore`, `compose.yaml`, `Caddyfile`, `README.md`, `docs/modules.md`, `tests/test_example_module.py`

**Interfaces:**
- Consumes: the environment variables from Task 1 and the three base classes from Task 3.

- [ ] **Step 1: Write `Dockerfile` and `entrypoint.sh`**

Base image `python:3.12-slim`. Install the project, run `collectstatic` at build time, run as a non-root user, expose 8000. `entrypoint.sh` runs `python manage.py migrate --noinput`, then `gunicorn config.wsgi --bind 0.0.0.0:8000 --workers 1 --threads 4`. One worker keeps SQLite writes and the in-memory rate limit consistent. In the image, `DATABASE_URL` defaults to `sqlite:////data/db.sqlite3`.

- [ ] **Step 2: Write `compose.yaml` and `Caddyfile`**

Two services: `app` (built from the Dockerfile, `env_file: .env`, volume `data:/data`, `TRUST_PROXY=1`) and `caddy` (`caddy:2`, ports 80 and 443, its own data volume). `Caddyfile`: `{$SITE_DOMAIN} { reverse_proxy app:8000 }`. Add `SITE_DOMAIN` to `.env.example`.

- [ ] **Step 3: Verify the packaging**

Run: `docker build -t reservation . && docker compose config -q`
Expected: build succeeds; `config` prints nothing.

Run: `docker run --rm -e SECRET_KEY=x -e SITE_URL=http://localhost:8000 -p 8000:8000 -d --name rsv reservation && sleep 5 && curl -s -o /dev/null -w "%{http_code}" localhost:8000/ ; docker rm -f rsv`
Expected: `200`

- [ ] **Step 4: Write `docs/modules.md` and its test**

The document explains the three interfaces from Task 3 with their exact method signatures, the three settings that select them, and one worked example of each kind. For payments it states the contract: return a checkout URL from `checkout_url`, and when the provider reports payment, call `signups.services.confirm_signup(signup)`. `tests/test_example_module.py` contains the payment example from the document as real code and proves the contract:

```python
import pytest
from django.urls import reverse
from modules.payments import PaymentProvider
from signups import services
from signups.models import Signup
from tests.factories import make_session

pytestmark = pytest.mark.django_db

class ExampleGateway(PaymentProvider):
    def checkout_url(self, signup, return_url):
        return f"https://pay.example/checkout?ref={signup.token}"

def test_custom_payment_module_gates_confirmation(client, settings):
    settings.PAYMENT_BACKEND = "tests.test_example_module.ExampleGateway"
    s = make_session()
    su, _ = services.request_signup(s, name="A", email="a@example.ch", adults=1, children=1)
    r = client.get(reverse("confirm", args=[su.token]))
    assert r.status_code == 302 and r.url.startswith("https://pay.example/checkout")
    su.refresh_from_db()
    assert su.status == Signup.Status.PENDING
    services.confirm_signup(su)            # what the gateway's callback does
    assert s.headcount() == (1, 1)
```

- [ ] **Step 5: Write `README.md`**

Sections, in order: what it is (three sentences); requirements (a server with Docker, a domain name, an SMTP account); install (copy `.env.example` to `.env`, fill in, `docker compose up -d`, `docker compose exec app python manage.py createsuperuser`); first session (log in at `/admin/`, create a session, copy its public link); update (`git pull && docker compose up -d --build`); backup (`docker compose exec app sqlite3 /data/db.sqlite3 ".backup /data/backup.sqlite3"`, then copy the file off the server; install the `sqlite3` package in the image for this); data retention (a host cron line running `docker compose exec -T app python manage.py purge_old_signups` daily); switching to PostgreSQL (`DATABASE_URL`); worked example for Google Cloud (create an e2-micro VM in `europe-west6`, reserve a static IP, open ports 80 and 443, install Docker, then the install steps; note that Google Cloud blocks outbound port 25, so use the SMTP provider's port 587); writing modules (link to `docs/modules.md`); development (`pip install -e ".[dev]"`, `DEBUG=1 pytest`); licence.

- [ ] **Step 6: Run `DEBUG=1 pytest -q`; expect all passed. Rebuild the image and repeat the `curl` check from Step 3.**
- [ ] **Step 7: Commit** (`feat: Docker packaging and documentation`)
