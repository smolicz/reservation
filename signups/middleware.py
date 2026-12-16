"""Small response middleware."""
from django.utils.cache import cc_delim_re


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
