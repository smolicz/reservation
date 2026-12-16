"""Small response middleware."""


class DropVaryWhenAsked:
    """Remove `Vary` from responses that say they are the same for everyone.

    LocaleMiddleware adds `Vary: Accept-Language` to every response on its way
    out; a view that does not depend on the language sets `drop_vary` so a
    shared cache can keep one copy. This sits outside LocaleMiddleware.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(response, "drop_vary", False):
            response.headers.pop("Vary", None)
        return response
