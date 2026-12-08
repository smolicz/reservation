"""Small limits on form submissions per visitor network or per key, counted in the database."""
import hashlib
import hmac
import ipaddress
from datetime import timedelta

from django.conf import settings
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


def _pseudonym(value: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()[:32]


def client_key(request) -> str:
    """A pseudonym for the visitor's network, to store with a booking (never the address itself)."""
    return _pseudonym(bucket(client_address(request)))


def client_keys(request) -> tuple[str, str]:
    """The network pseudonym, and one for the wider network (an IPv6 /48; for IPv4 the same address)."""
    address = client_address(request)
    narrow = bucket(address)
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        ip = None
    if ip is not None and ip.version == 6 and not ip.ipv4_mapped:
        wide = str(ipaddress.ip_network(f"{ip}/48", strict=False))
    else:
        wide = narrow
    return _pseudonym(narrow), _pseudonym(wide)


def allow(request, limit: int = 10, window: int = 3600, scope: str = "signup") -> bool:
    """Count this request; False once the address has used up its allowance."""
    return _hit(f"{scope}:{bucket(client_address(request))}", limit, window)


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


def forget_expired(now=None) -> int:
    """Delete counters whose window has ended (run by the jobs command)."""
    from signups.models import RateCounter

    deleted, _ = RateCounter.objects.filter(expires_at__lte=now or timezone.now()).delete()
    return deleted


class AdminLoginLimit:
    """At most 10 organiser login attempts per address in 15 minutes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST" and request.path == reverse("admin:login"):
            if not allow(request, limit=10, window=900, scope="admin-login"):
                return HttpResponse(
                    _("Too many attempts. Please try again later."),
                    status=429,
                    content_type="text/plain; charset=utf-8",
                )
        return self.get_response(request)
