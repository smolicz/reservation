"""Settings. Everything a deployer changes comes from environment variables."""
import os
import secrets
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
    SECRET_KEY = secrets.token_urlsafe(50)  # development only; sessions end at each restart

# single: one salon per installation (for example on the client's premises).
# multi: one installation serves many salons, each under its own host name.
TENANCY_MODE = os.environ.get("TENANCY_MODE", "single").strip().lower()
if TENANCY_MODE not in {"single", "multi"}:
    raise ImproperlyConfigured("TENANCY_MODE must be 'single' or 'multi'.")

SITE_URL = os.environ.get("SITE_URL", "http://localhost:8000").rstrip("/")
SITE_HOST = SITE_URL.split("://", 1)[-1].split("/", 1)[0]
SALON_NAME = os.environ.get("SALON_NAME") or os.environ.get("CLUB_NAME", "Salon")
CLUB_NAME = SALON_NAME  # older name of the same setting
TRUST_PROXY = env_bool("TRUST_PROXY")
SIGNUP_RETENTION_DAYS = int(os.environ.get("SIGNUP_RETENTION_DAYS", "365"))

PLATFORM_DOMAIN = os.environ.get("PLATFORM_DOMAIN", "").strip().lower().rstrip(".")
PLATFORM_SCHEME = "http" if env_bool("PLATFORM_HTTP") else "https"
PLATFORM_NAME = os.environ.get("PLATFORM_NAME", "Salons")
if TENANCY_MODE == "multi" and not PLATFORM_DOMAIN:
    raise ImproperlyConfigured("Set PLATFORM_DOMAIN for TENANCY_MODE=multi.")

if TENANCY_MODE == "multi":
    # Every host is checked against the tenants table by tenants.middleware.TenantMiddleware,
    # which answers 404 before anything else uses an unknown host name.
    ALLOWED_HOSTS = ["*"]
    CSRF_TRUSTED_ORIGINS = []
    _https = PLATFORM_SCHEME == "https"
else:
    _site_host = SITE_HOST.split(":", 1)[0]
    ALLOWED_HOSTS = [_site_host, "localhost", "127.0.0.1"] + (["testserver"] if TESTING else [])
    CSRF_TRUSTED_ORIGINS = [SITE_URL]
    _https = SITE_URL.startswith("https://")
if TRUST_PROXY:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
if _https:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    LANGUAGE_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.environ.get("HSTS_SECONDS", "31536000"))
    # Every host under the platform domain is ours in multi mode; in single mode the salon's
    # domain may have other sites below it, so it is the deployer's choice.
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("HSTS_INCLUDE_SUBDOMAINS", TENANCY_MODE == "multi")
    SECURE_HSTS_PRELOAD = env_bool("HSTS_PRELOAD")
    if TRUST_PROXY:
        SECURE_SSL_REDIRECT = True
        SECURE_REDIRECT_EXEMPT = [r"^_internal/"]  # asked by the web server over the internal network
# Preloading and subdomain HSTS are deliberate opt-ins (see the README), not omissions.
SILENCED_SYSTEM_CHECKS = ["security.W021"] + ([] if TENANCY_MODE == "multi" else ["security.W005"])
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"  # links carry tokens; never send them to other sites
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# Pluggable parts: each names a class by dotted path. See docs/modules.md.
IDENTITY_BACKEND = os.environ.get("IDENTITY_BACKEND", "modules.identity.EmailLinkIdentity")
NOTIFIER_BACKEND = os.environ.get("NOTIFIER_BACKEND", "modules.notifications.EmailNotifier")
PAYMENT_BACKEND = os.environ.get("PAYMENT_BACKEND", "modules.payments.PayOnArrival")

# Sign-in with Google, Facebook or Apple (docs/social-sign-in.md); a provider is offered once its keys are set.
SOCIAL_LOGIN = {
    provider: {
        "client_id": os.environ.get(f"SOCIAL_{provider.upper()}_CLIENT_ID", ""),
        "client_secret": os.environ.get(f"SOCIAL_{provider.upper()}_CLIENT_SECRET", ""),
    }
    for provider in ("google", "facebook", "apple")
}
SMS_BACKEND = os.environ.get("SMS_BACKEND", "modules.sms.NoSms")
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM = os.environ.get("TWILIO_FROM", "")
# Texts go only to numbers with these country calling codes (Switzerland, Liechtenstein and neighbours).
SMS_COUNTRY_CODES = os.environ.get("SMS_COUNTRY_CODES", "41,423,49,43,33,39").split(",")
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")

INSTALLED_APPS = [
    "config.apps.ReservationAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "tenants",
    "salon",
    "signups",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "tenants.middleware.TenantMiddleware",
    "config.security.ContentSecurityPolicy",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "config.language.QueryLanguage",
    "django.middleware.common.CommonMiddleware",
    "signups.ratelimit.AdminLoginLimit",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.security.RejectNullCharacters",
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
    # With the write-ahead log, pages are read while a booking is written, and
    # a writer waits up to 20 seconds for the lock instead of 5.
    DATABASES["default"].setdefault("OPTIONS", {}).update(
        transaction_mode="IMMEDIATE", timeout=20, init_command="PRAGMA journal_mode=WAL;"
    )
if TESTING and DATABASES["default"]["ENGINE"].endswith("sqlite3"):
    # A real file, so tests can exercise two requests at the same moment.
    import tempfile

    DATABASES["default"]["TEST"] = {"NAME": str(Path(tempfile.gettempdir()) / "reservation-test.sqlite3")}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = os.environ.get("LANGUAGE_CODE", "de")
LANGUAGES = [("de", "Deutsch"), ("fr", "Français"), ("it", "Italiano"), ("en", "English")]
LOCALE_PATHS = [BASE_DIR / "locale"]
LANGUAGE_COOKIE_SAMESITE = "Lax"
LANGUAGE_COOKIE_HTTPONLY = True  # no script reads it
TIME_ZONE = os.environ.get("TIME_ZONE", "Europe/Zurich")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"


def _static_headers(headers, path, url):
    """Static files are served before Django's own headers are added; they get the same frame rule."""
    headers["X-Frame-Options"] = "DENY"


WHITENOISE_ADD_HEADERS_FUNCTION = _static_headers

MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))
SERVE_MEDIA = env_bool("SERVE_MEDIA", True)
MAX_UPLOAD_BYTES = 8_000_000
FILE_UPLOAD_MAX_MEMORY_SIZE = 2_621_440
DATA_UPLOAD_MAX_MEMORY_SIZE = 10_000_000
DATA_UPLOAD_MAX_NUMBER_FIELDS = 2000

if TESTING:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
else:
    # Shared by all worker processes. Rate limits do not use the cache (see signups/ratelimit.py).
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "cache_table"}}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "WARNING")},
}

EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 15
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "noreply@localhost")
SERVER_EMAIL = DEFAULT_FROM_EMAIL

if TESTING:
    EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
elif not EMAIL_HOST:
    # No mail server configured: print emails to the log instead of failing.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
