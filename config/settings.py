"""Settings. Everything a deployer changes comes from environment variables."""
import os
import sys
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
TESTING = "pytest" in sys.modules


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


DEBUG = env_bool("DEBUG")

SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set SECRET_KEY (or DEBUG=1 for local development).")
    SECRET_KEY = "insecure-development-key"

SITE_URL = os.environ.get("SITE_URL", "http://localhost:8000").rstrip("/")
# The name used when neither the environment nor the Appearance page gives one.
DEFAULT_CLUB_NAME = "Verein"
CLUB_NAME = os.environ.get("CLUB_NAME", DEFAULT_CLUB_NAME)
TRUST_PROXY = env_bool("TRUST_PROXY")
# The rate limits keep their counts in a cache of their own, with room for a flood of
# addresses and their counts deleted once their time is up (Rulings 1242, 1244).
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    "ratelimit": {
        "BACKEND": "signups.ratelimit.ForgettingCache",
        "LOCATION": "ratelimit",
        "OPTIONS": {"MAX_ENTRIES": 50000},
    },
}
SIGNUP_RETENTION_DAYS = int(os.environ.get("SIGNUP_RETENTION_DAYS", "365"))

_site_host = SITE_URL.split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0]
ALLOWED_HOSTS = ["*"] if DEBUG else [_site_host, "localhost", "127.0.0.1"]
CSRF_TRUSTED_ORIGINS = [SITE_URL]
CSRF_FAILURE_VIEW = "signups.views.csrf_failure"
if TRUST_PROXY:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
if SITE_URL.startswith("https://"):
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# Pluggable parts: each names a class by dotted path. See docs/modules.md.
IDENTITY_BACKEND = os.environ.get("IDENTITY_BACKEND", "modules.identity.EmailLinkIdentity")
NOTIFIER_BACKEND = os.environ.get("NOTIFIER_BACKEND", "modules.notifications.EmailNotifier")
PAYMENT_BACKEND = os.environ.get("PAYMENT_BACKEND", "modules.payments.PayOnArrival")

INSTALLED_APPS = [
    "theming",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "signups",
]

MIDDLEWARE = [
    "signups.middleware.DropVaryWhenAsked",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "signups.ratelimit.AdminLoginLimit",
    "signups.middleware.LookPreview",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "signups.context.club",
                "theming.context.theme",
            ],
        },
    },
]

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=60
    )
}
if DATABASES["default"]["ENGINE"].endswith("sqlite3"):
    # Take the write lock when a transaction starts, so two requests arriving
    # together queue up instead of one failing with "database is locked".
    DATABASES["default"].setdefault("OPTIONS", {})["transaction_mode"] = "IMMEDIATE"
if TESTING and DATABASES["default"]["ENGINE"].endswith("sqlite3"):
    # A real file, so tests can exercise two requests at the same moment.
    # One file per test process, so two runs at once do not delete each other's.
    import tempfile

    DATABASES["default"]["TEST"] = {
        "NAME": str(Path(tempfile.gettempdir()) / f"reservation-test-{os.getpid()}.sqlite3")
    }
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = os.environ.get("LANGUAGE_CODE", "de")
LANGUAGES = [("de", "Deutsch"), ("en", "English")]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = os.environ.get("TIME_ZONE", "Europe/Zurich")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"


def _immutable_file(path, url):
    # Font files never change; a new version gets a new file name.
    return "/theming/fonts/" in url


WHITENOISE_IMMUTABLE_FILE_TEST = _immutable_file

EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 15
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "noreply@localhost")
# The privacy page falls back to the club's contact address, then the sender (Ruling 2928);
# a value of only spaces is no address (Ruling 2952g).
PRIVACY_CONTACT = os.environ.get("PRIVACY_CONTACT", "").strip()
SERVER_EMAIL = DEFAULT_FROM_EMAIL

if TESTING:
    EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
elif not EMAIL_HOST:
    # No mail server configured: print emails to the log instead of failing.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
