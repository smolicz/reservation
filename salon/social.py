"""Sign-in with Google, Facebook or Apple, besides the link by email.

A provider is offered only when the operator has set its keys (see docs/social-sign-in.md). The flow is
the OAuth 2.0 authorization code flow:

* The start page sets a random ``state`` in a short-lived cookie bound to this browser and sends the
  browser to the provider. Google also gets a PKCE challenge, Apple a nonce, both made from the state.
* The provider sends the browser back with a code (Apple by a form post from its own site, which is
  why the cookie is SameSite=None and the code is checked against it, not against the session).
* The code is exchanged directly with the provider over TLS (fixed addresses, nothing taken from the
  request), for the verified email address and the name.
* The browser is then sent on to a finish page with a signed, two-minute token that only works
  together with the same state cookie; the finish page signs the customer in to this salon.

Only an email address the provider says it verified is used.
"""
import base64
import hashlib
import hmac
import json
import secrets
import time
import urllib.parse
import urllib.request

from django.conf import settings
from django.core import signing

STATE_COOKIE = "social_state"
STATE_AGE = 10 * 60
DONE_SALT = "salon.social-done"
DONE_AGE = 120
TIMEOUT = 10

PROVIDERS = {
    "google": {
        "name": "Google",
        "authorize": "https://accounts.google.com/o/oauth2/v2/auth",
        "token": "https://oauth2.googleapis.com/token",  # nosec B105 - an address, not a password
        "userinfo": "https://openidconnect.googleapis.com/v1/userinfo",
        "scope": "openid email profile",
    },
    "facebook": {
        "name": "Facebook",
        "authorize": "https://www.facebook.com/v19.0/dialog/oauth",
        "token": "https://graph.facebook.com/v19.0/oauth/access_token",  # nosec B105 - an address, not a password
        "userinfo": "https://graph.facebook.com/v19.0/me?fields=id,name,email",
        "scope": "email public_profile",
    },
    "apple": {
        "name": "Apple",
        "authorize": "https://appleid.apple.com/auth/authorize",
        "token": "https://appleid.apple.com/auth/token",  # nosec B105 - an address, not a password
        "issuer": "https://appleid.apple.com",
        "scope": "name email",
    },
}


class SocialError(Exception):
    pass


def configured() -> list[tuple[str, str]]:
    """(key, name) of the providers whose keys are set."""
    keys = getattr(settings, "SOCIAL_LOGIN", {}) or {}
    return [(key, PROVIDERS[key]["name"]) for key in PROVIDERS if keys.get(key, {}).get("client_id")]


def keys(provider: str) -> dict:
    found = (getattr(settings, "SOCIAL_LOGIN", {}) or {}).get(provider) or {}
    if provider not in PROVIDERS or not found.get("client_id") or not found.get("client_secret"):
        raise SocialError("not configured")
    return found


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _derived(state: str, purpose: str) -> str:
    return _b64(hmac.new(settings.SECRET_KEY.encode(), f"{purpose}:{state}".encode(), hashlib.sha256).digest())


def new_state() -> str:
    return secrets.token_urlsafe(32)


def authorize_url(provider: str, state: str, redirect_uri: str) -> str:
    info, own = PROVIDERS[provider], keys(provider)
    params = {
        "client_id": own["client_id"], "redirect_uri": redirect_uri, "response_type": "code",
        "scope": info["scope"], "state": state,
    }
    if provider == "google":
        verifier = _derived(state, "pkce")
        params.update({
            "code_challenge": _b64(hashlib.sha256(verifier.encode()).digest()), "code_challenge_method": "S256",
            "prompt": "select_account",
        })
    if provider == "apple":
        params.update({"response_mode": "form_post", "nonce": _derived(state, "nonce")})
    return f"{info['authorize']}?{urllib.parse.urlencode(params)}"


def _https(url: str) -> str:
    """Only the providers' own https addresses above are ever opened."""
    if not url.startswith("https://"):
        raise SocialError("not an https address")
    return url


def _post_form(url: str, data: dict) -> dict:
    request = urllib.request.Request(
        _https(url), data=urllib.parse.urlencode(data).encode(), method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310  # nosec B310 - fixed https URL
        return json.loads(response.read(100_000))


def _get_json(url: str, token: str) -> dict:
    request = urllib.request.Request(
        _https(url), headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310  # nosec B310 - fixed https URL
        return json.loads(response.read(100_000))


def _id_token_claims(id_token: str) -> dict:
    """The claims of an ID token received straight from the provider's token endpoint over TLS; there the
    TLS connection stands in for the signature (OpenID Connect Core 1.0, 3.1.3.7)."""
    try:
        payload = id_token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError):
        raise SocialError("bad id token") from None
    if not isinstance(claims, dict):
        raise SocialError("bad id token")
    return claims


def identity(provider: str, code: str, state: str, redirect_uri: str, apple_user: str = "") -> dict:
    """Exchange the code for the customer's verified email address and name."""
    info, own = PROVIDERS[provider], keys(provider)
    data = {
        "grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri,
        "client_id": own["client_id"], "client_secret": own["client_secret"],
    }
    if provider == "google":
        data["code_verifier"] = _derived(state, "pkce")
    try:
        tokens = _post_form(info["token"], data)
        if not isinstance(tokens, dict):
            raise SocialError("bad token response")
        if provider == "apple":
            claims = _id_token_claims(str(tokens.get("id_token") or ""))
            if (
                claims.get("iss") != info["issuer"] or claims.get("aud") != own["client_id"]
                or not isinstance(claims.get("exp"), int) or claims["exp"] < time.time()
                or not hmac.compare_digest(str(claims.get("nonce") or ""), _derived(state, "nonce"))
            ):
                raise SocialError("id token not for us")
            verified = claims.get("email_verified") in (True, "true")
            email, name = claims.get("email"), _apple_name(apple_user)
        else:
            access = tokens.get("access_token")
            if not isinstance(access, str) or not access:
                raise SocialError("no access token")
            profile = _get_json(info["userinfo"], access)
            if not isinstance(profile, dict):
                raise SocialError("bad profile")
            email, name = profile.get("email"), profile.get("name")
            # Google says whether it checked the address; Facebook gives only a confirmed address, if any.
            verified = profile.get("email_verified") is True if provider == "google" else bool(email)
    except (OSError, ValueError) as exc:
        raise SocialError("provider unreachable") from exc
    if not isinstance(email, str) or "@" not in email or not verified:
        raise SocialError("no verified email")
    return {"email": email.strip().lower()[:254], "name": str(name or "").strip()[:200]}


def _apple_name(user: str) -> str:
    """Apple sends the name only the first time, as JSON in the form post."""
    try:
        name = json.loads(user or "{}").get("name") or {}
        return f"{name.get('firstName', '')} {name.get('lastName', '')}".strip()
    except (ValueError, AttributeError):
        return ""


def state_digest(state: str) -> str:
    return hashlib.sha256(state.encode()).hexdigest()


def done_token(tenant, provider: str, state: str, found: dict, next_url: str) -> str:
    return signing.dumps(
        {"t": tenant.pk, "p": provider, "s": state_digest(state), "e": found["email"], "n": found["name"], "u": next_url},
        salt=DONE_SALT,
    )


def read_done_token(token: str, tenant, state: str) -> dict | None:
    try:
        data = signing.loads(token, salt=DONE_SALT, max_age=DONE_AGE)
    except signing.BadSignature:
        return None
    if not isinstance(data, dict) or data.get("t") != tenant.pk or not state:
        return None
    if not hmac.compare_digest(str(data.get("s") or ""), state_digest(state)):
        return None
    return data
