"""Small response middleware."""
from django.utils.cache import cc_delim_re

from theming.look_preview import COOKIE, NotAPreview, PreviewEnded, forget, keep_from_caches, read_token


class DropVaryWhenAsked:
    """Remove the `Accept-Language` token of `Vary` from responses that say they are the same for everyone.

    LocaleMiddleware adds `Vary: Accept-Language` to every response on its way
    out; a view that does not depend on the language sets `drop_vary` so a
    shared cache can keep one copy. This sits outside LocaleMiddleware.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(response, "drop_vary", False):
            tokens = [t for t in cc_delim_re.split(response.headers.get("Vary", "")) if t]
            kept = [t for t in tokens if t.lower() != "accept-language"]
            if kept:
                response.headers["Vary"] = ", ".join(kept)
            else:
                response.headers.pop("Vary", None)
        return response


class LookPreview:
    """A look seen on a phone before it is saved (round 54, Ruling 1023).

    On the way in: the cookie's preview, or None, as ``request.look_preview``. The context
    processor wears it on the families' pages and says so on the request. On the way out: an
    HTML page that wore it is kept by no cache (Ruling 1005); a picture rendered from a template
    (the favicon) draws the saved look and keeps its headers. A cookie that is no longer good is
    deleted (Ruling 1006), unless the response sets a new one. Sits after CommonMiddleware and
    before CsrfViewMiddleware, so the CSRF failure page wears it too.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.look_preview, bad = None, False
        token = request.COOKIES.get(COOKIE)
        if token is not None:
            try:
                request.look_preview = read_token(token)
            except (NotAPreview, PreviewEnded):
                bad = True
        response = self.get_response(request)
        html = response.get("Content-Type", "").startswith("text/html")
        if html and getattr(request, "look_preview_worn", False):
            keep_from_caches(response)
        if bad and COOKIE not in response.cookies:
            forget(response)
        return response
