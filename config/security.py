"""Content-Security-Policy with a per-request nonce for the few inline <style> blocks."""
import secrets


class ContentSecurityPolicy:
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
