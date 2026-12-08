"""A small per-address limit on form submissions, kept in the Django cache."""
from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.urls import reverse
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


def allow(request, limit: int = 10, window: int = 3600, scope: str = "signup") -> bool:
    """Count this request; False once the address has used up its allowance."""
    key = f"ratelimit:{scope}:{client_address(request)}"
    cache.add(key, 0, timeout=window)
    try:
        count = cache.incr(key)
    except ValueError:  # expired between add and incr
        cache.set(key, 1, timeout=window)
        count = 1
    return count <= limit


def allow_key(key: str, limit: int, window: int) -> bool:
    """Like allow(), for a key other than the visitor's address (for example an email address)."""
    import hashlib

    key = "ratelimit:key:" + hashlib.sha256(key.encode()).hexdigest()
    cache.add(key, 0, timeout=window)
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window)
        count = 1
    return count <= limit


class AdminLoginLimit:
    """At most 10 organiser login attempts per address in 15 minutes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST" and request.path == reverse("admin:login"):
            if not allow(request, limit=10, window=900, scope="login"):
                return HttpResponse(
                    _("Too many attempts. Please try again later."),
                    status=429,
                    content_type="text/plain; charset=utf-8",
                )
        return self.get_response(request)
