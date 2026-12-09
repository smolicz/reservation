"""Request checks and response headers that apply to every page."""
import secrets

from django.http import HttpResponseBadRequest

FORM_TYPES = ("application/x-www-form-urlencoded", "multipart/form-data")


def _has_nul(pairs) -> bool:
    return any("\x00" in key or any("\x00" in value for value in values) for key, values in pairs)


class RejectNullCharacters:
    """Answer 400 when the address, the query, a form field or a cookie contains a NUL character.

    No page has a use for one, and PostgreSQL refuses text containing it with an error, so such a value
    reaching a database query (a booking link, a search) would otherwise end in a server error. The check
    runs just before the page's view, after the CSRF check (this middleware comes after Django's in
    MIDDLEWARE), so a form posted from elsewhere is refused for that first, whatever it contains.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if self._found(request):
            return HttpResponseBadRequest("Bad request.", content_type="text/plain; charset=utf-8")
        return None

    @staticmethod
    def _found(request) -> bool:
        if "\x00" in request.path:
            return True
        if _has_nul((key, [value]) for key, value in request.COOKIES.items()):
            return True
        if _has_nul(request.GET.lists()):
            return True
        # Uploaded file names need no check: Django drops non-printable characters from them.
        return request.method == "POST" and request.content_type in FORM_TYPES and _has_nul(request.POST.lists())


class ContentSecurityPolicy:
    """Content-Security-Policy with a per-request nonce for the few inline <style> blocks."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.csp_nonce = secrets.token_urlsafe(16)
        response = self.get_response(request)
        if "Content-Security-Policy" in response:
            return response
        style = f"'self' 'nonce-{request.csp_nonce}'"
        if request.path.startswith("/admin/"):
            style = "'self' 'unsafe-inline'"  # the Django admin sets a few style attributes
        response["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data:; "
            f"style-src {style}; "
            "script-src 'self'; "
            "connect-src 'self'; "
            "font-src 'self'; "
            "object-src 'none'; "
            "base-uri 'none'; "
            "frame-ancestors 'none'; "
            "form-action 'self' https://checkout.stripe.com"
        )
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        return response
