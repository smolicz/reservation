"""A small per-address limit on form submissions, kept in a cache of its own."""
import ipaddress
import time

from django.conf import settings
from django.core.cache import caches
from django.core.cache.backends.locmem import LocMemCache
from django.http import HttpResponse
from django.urls import reverse
from django.utils.connection import ConnectionProxy
from django.utils.translation import gettext as _

# How long a device address is kept for the sign-up form's limit. The privacy
# page says "up to an hour"; change both together.
SIGNUP_WINDOW = 3600
# How often at most the counts gone by are deleted (Ruling 1244).
SWEEP_SECONDS = 60


class ForgettingCache(LocMemCache):
    """The process's memory, as Django's own, with room for many counts (Ruling 1242) and
    with the counts past their time deleted, not only skipped (Ruling 1244): LocMemCache
    drops an expired entry only when it is read again or the cache is full, so on a quiet
    site a device address or a coded email address would stay in memory long after its hour."""

    def __init__(self, name, params):
        super().__init__(name, params)
        self._swept = 0.0

    def sweep(self, now: float | None = None) -> int:
        """Delete every entry whose time is up; at most once a minute. How many went."""
        now = time.time() if now is None else now
        if now - self._swept < SWEEP_SECONDS:
            return 0
        with self._lock:
            self._swept = now
            gone = [key for key, until in self._expire_info.items() if until is not None and until <= now]
            for key in gone:
                self._delete(key)
        return len(gone)


# The rate limits' own cache: a flood of other keys cannot push an address's count out of
# Django's default one, which holds 300 entries (Ruling 1242).
cache = ConnectionProxy(caches, "ratelimit")


def client_address(request) -> str:
    """The device's address, as the limits count it: an IPv6 address by its /64 network, the
    part a household or a phone is given, so that changing the rest is no new device
    (Ruling 1242)."""
    address = request.META.get("REMOTE_ADDR", "unknown")
    if settings.TRUST_PROXY:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            address = forwarded.split(",")[0].strip()
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if ip.version == 4:
        return str(ip)
    if ip.ipv4_mapped is not None:  # an IPv4 address written as IPv6 is that IPv4 address
        return str(ip.ipv4_mapped)
    return str(ipaddress.ip_network(f"{ip}/64", strict=False))


def allow_key(key: str, limit: int, window: int) -> bool:
    """Count one use of ``key``; False once it has had ``limit`` in ``window`` seconds."""
    cache.add(key, 0, timeout=window)
    try:
        count = cache.incr(key)
    except ValueError:  # expired between add and incr
        cache.set(key, 1, timeout=window)
        count = 1
    return count <= limit


def allow(request, limit: int = 10, window: int = SIGNUP_WINDOW, scope: str = "signup") -> bool:
    """Count this request; False once the address has used up its allowance."""
    return allow_key(f"ratelimit:{scope}:{client_address(request)}", limit, window)


class AdminLoginLimit:
    """At most 10 organiser login attempts per address in 15 minutes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        sweep = getattr(cache, "sweep", None)
        if sweep is not None:  # any request clears the counts gone by (Ruling 1244)
            sweep()
        if request.method == "POST" and request.path == reverse("admin:login"):
            if not allow(request, limit=10, window=900, scope="login"):
                return HttpResponse(
                    _("Too many attempts. Please try again later."),
                    status=429,
                    content_type="text/plain; charset=utf-8",
                )
        return self.get_response(request)
