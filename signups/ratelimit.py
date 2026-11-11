"""A small per-address limit on form submissions, kept in the Django cache."""
from django.conf import settings
from django.core.cache import cache


def client_address(request) -> str:
    if settings.TRUST_PROXY:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def allow(request, limit: int = 10, window: int = 3600) -> bool:
    """Count this request; False once the address has used up its allowance."""
    key = f"ratelimit:signup:{client_address(request)}"
    cache.add(key, 0, timeout=window)
    try:
        count = cache.incr(key)
    except ValueError:  # expired between add and incr
        cache.set(key, 1, timeout=window)
        count = 1
    return count <= limit
