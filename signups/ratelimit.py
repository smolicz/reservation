"""Small limits on form submissions per visitor network or per key, counted in the database."""
import hashlib
import hmac
import ipaddress
import unicodedata
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _


def client_address(request) -> str:
    """The visitor's address.

    Behind our own reverse proxy the last X-Forwarded-For entry is the one the
    proxy added; earlier entries come from the client and could be anything,
    so they are never used (that would let anyone dodge the limits).
    """
    if settings.TRUST_PROXY:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            return forwarded.split(",")[-1].strip()[:64] or "unknown"
    return request.META.get("REMOTE_ADDR", "unknown")


IPV6_PREFIX = 56


def bucket(address: str) -> str:
    """What one visitor is counted as: an IPv4 address, or the /56 network of an IPv6 address.

    One internet connection usually gets a whole IPv6 /64 or /56, so counting
    single addresses would let anyone dodge the limits by changing the last bits.
    """
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if ip.version == 6:
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        return str(ipaddress.ip_network(f"{ip}/{IPV6_PREFIX}", strict=False))
    return str(ip)


def wide_bucket(address: str) -> str:
    """The wider network: the /48 of an IPv6 address (one site or customer); otherwise the same as bucket()."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if ip.version == 6 and not ip.ipv4_mapped:
        return str(ipaddress.ip_network(f"{ip}/48", strict=False))
    return bucket(address)


def mailbox(email: str) -> str:
    """The mailbox an address delivers to, for limits per address.

    Lower case, without a "+tag" (most providers deliver name+anything@ to name@)
    and, for Gmail, without dots, so that variants of one address share one limit.
    """
    local, _, domain = (email or "").strip().lower().rpartition("@")
    if not local:
        return domain
    local = local.split("+", 1)[0]
    if domain in ("gmail.com", "googlemail.com"):
        local, domain = local.replace(".", ""), "gmail.com"
    return f"{local}@{domain}"


def _pseudonym(value: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()[:32]


def client_key(request) -> str:
    """A pseudonym for the visitor's network, to store with a booking (never the address itself)."""
    return _pseudonym(bucket(client_address(request)))


def client_keys(request) -> tuple[str, str]:
    """The network pseudonym, and one for the wider network (an IPv6 /48; for IPv4 the same address)."""
    address = client_address(request)
    return _pseudonym(bucket(address)), _pseudonym(wide_bucket(address))


def allow(request, limit: int = 10, window: int = 3600, scope: str = "signup") -> bool:
    """Count this request; False once the address has used up its allowance."""
    return _hit(f"{scope}:{bucket(client_address(request))}", limit, window)


def allow_wide(request, limit: int, window: int, scope: str) -> bool:
    """Like allow(), for the wider network (IPv6 /48), so that changing to the next /56 does not help.

    For IPv4 the wider network is the address itself, which allow() already counts.
    """
    address = client_address(request)
    wide = wide_bucket(address)
    if wide == bucket(address):
        return True
    return _hit(f"{scope}:{wide}", limit, window)


def allow_key(key: str, limit: int, window: int) -> bool:
    """Like allow(), for a key other than the visitor's address (for example an email address)."""
    return _hit(f"key:{key}", limit, window)


def _hit(key: str, limit: int, window: int) -> bool:
    """Count one hit on a counter in the database and say whether it is within the limit.

    Not the cache: the database cache neither keeps a window when counting up
    nor keeps entries once it is full, which would quietly shorten every limit.
    The row lock makes the count exact with any number of worker processes.
    """
    from signups.models import RateCounter

    digest = hashlib.sha256(key.encode()).hexdigest()
    now = timezone.now()
    with transaction.atomic():
        counter, created = RateCounter.objects.select_for_update().get_or_create(
            key=digest, defaults={"count": 1, "expires_at": now + timedelta(seconds=window)}
        )
        if not created:
            if counter.expires_at <= now:
                counter.count, counter.expires_at = 1, now + timedelta(seconds=window)
            else:
                counter.count += 1
            counter.save(update_fields=["count", "expires_at"])
    return counter.count <= limit


def used_up(key: str, limit: int) -> bool:
    """True when allow_key(key, ...) has been called limit times within its current window (counts nothing)."""
    from signups.models import RateCounter

    digest = hashlib.sha256(f"key:{key}".encode()).hexdigest()
    return RateCounter.objects.filter(key=digest, expires_at__gt=timezone.now(), count__gte=limit).exists()


def forget_expired(now=None) -> int:
    """Delete counters whose window has ended (run by the jobs command)."""
    from signups.models import RateCounter

    deleted, _ = RateCounter.objects.filter(expires_at__lte=now or timezone.now()).delete()
    return deleted


class AdminLoginLimit:
    """Limits on back-office logins.

    Per network: 10 attempts in 15 minutes per address (IPv6 /56) and 30 per /48.
    Per user name: 10 wrong passwords an hour and 30 a day, whatever network they
    come from. So that nobody can lock the team out by typing wrong passwords for
    their user names, a browser that has signed in to that user name before keeps
    its own allowance (10 wrong passwords in 15 minutes) instead.
    """

    COOKIE = "known_login"
    SALT = "signups.ratelimit.known-login"
    KNOWN_FOR = 365 * 86400
    PER_ACCOUNT = [("hour", 10, 3600), ("day", 30, 86400)]
    PER_KNOWN_BROWSER = [("known", 10, 900)]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method != "POST" or request.path != reverse("admin:login"):
            return self.get_response(request)
        # As the login form reads it (NFKC), so that look-alike spellings share one allowance.
        account = unicodedata.normalize("NFKC", request.POST.get("username") or "").strip().casefold()[:150]
        browser = self._known_browser(request, account)
        if browser:
            counters = [(f"admin-login-{name}:{browser}", limit, window) for name, limit, window in self.PER_KNOWN_BROWSER]
        else:
            counters = [(f"admin-login-{name}:{account}", limit, window) for name, limit, window in self.PER_ACCOUNT]
        if (
            not allow(request, limit=10, window=900, scope="admin-login")
            or not allow_wide(request, limit=30, window=900, scope="admin-login-wide")
            or any(used_up(key, limit) for key, limit, _window in counters)
        ):
            return HttpResponse(
                _("Too many attempts. Please try again later."),
                status=429,
                content_type="text/plain; charset=utf-8",
            )
        response = self.get_response(request)
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and response.status_code == 302:
            self._remember_browser(response, account)
        elif response.status_code == 200:  # the form again: wrong user name or password
            for key, limit, window in counters:
                allow_key(key, limit, window)
        return response

    def _known_browser(self, request, account: str) -> str:
        """The id of this browser if it signed in to this user name before, else ""."""
        try:
            value = signing.loads(request.COOKIES.get(self.COOKIE, ""), salt=self.SALT, max_age=self.KNOWN_FOR)
        except signing.BadSignature:
            return ""
        if not isinstance(value, dict) or value.get("u") != account:
            return ""
        return str(value.get("b", ""))[:64]

    def _remember_browser(self, response, account: str) -> None:
        import secrets

        value = signing.dumps({"u": account, "b": secrets.token_urlsafe(16)}, salt=self.SALT)
        response.set_cookie(
            self.COOKIE, value, max_age=self.KNOWN_FOR, path=reverse("admin:login"),
            secure=settings.SESSION_COOKIE_SECURE, httponly=True, samesite="Lax",
        )
