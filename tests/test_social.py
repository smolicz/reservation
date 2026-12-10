"""Sign-in with Google, Facebook or Apple: state bound to the browser, verified email only, safe redirects."""
import base64
import hashlib
import json
import time
from urllib.parse import parse_qs, urlparse

import pytest
from django.core.cache import cache
from django.test import override_settings

from salon import social
from salon.models import Customer
from tests.salon_factories import make_salon, make_tenant

pytestmark = pytest.mark.django_db

KEYS = {p: {"client_id": f"{p}-id", "client_secret": f"{p}-secret"} for p in ("google", "facebook", "apple")}


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


@pytest.fixture
def provider(monkeypatch):
    """A fake provider: records what was sent and answers as told."""
    calls = {"post": [], "get": [], "tokens": {"access_token": "token-1"}, "profile": {}}
    monkeypatch.setattr(social, "_post_form", lambda url, data: calls["post"].append((url, data)) or calls["tokens"])
    monkeypatch.setattr(social, "_get_json", lambda url, token: calls["get"].append((url, token)) or calls["profile"])
    return calls


def start(client, name, next_url=""):
    response = client.get(f"/me/login/with/{name}/", {"next": next_url} if next_url else {}, secure=True)
    assert response.status_code == 302
    return parse_qs(urlparse(response.url).query), response


def id_token(**claims):
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"eyJhbGciOiJub25lIn0.{payload}.sig"


def test_nothing_is_offered_until_the_operator_sets_keys(client):
    make_salon()
    assert client.get("/me/login/with/google/").status_code == 404
    assert "Continue with" not in client.get("/me/login/").content.decode()
    with override_settings(SOCIAL_LOGIN=KEYS):
        page = client.get("/me/login/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
        assert "Continue with Google" in page and "Continue with Apple" in page
        assert client.get("/me/login/with/myspace/").status_code == 404


@override_settings(SOCIAL_LOGIN=KEYS)
def test_google_signs_in_a_new_customer_with_a_verified_address(client, provider):
    tenant, *_ = make_salon()
    params, response = start(client, "google", next_url="/book/?s=1")
    assert params["client_id"] == ["google-id"] and params["code_challenge_method"] == ["S256"]
    cookie = response.cookies[social.STATE_COOKIE]
    assert cookie["httponly"] and cookie["secure"] and cookie["samesite"] == "None" and cookie["path"] == "/me/login/"
    state = params["state"][0]
    provider["profile"] = {"email": "Eva@Example.ch", "email_verified": True, "name": "Eva Muster"}
    back = client.get("/me/login/with/google/back/", {"state": state, "code": "abc"}, secure=True)
    assert back.status_code == 303 and back.url.startswith("/me/login/social/done/?token=")
    url, sent = provider["post"][0]
    assert url == "https://oauth2.googleapis.com/token" and sent["code"] == "abc"
    challenge = base64.urlsafe_b64encode(hashlib.sha256(sent["code_verifier"].encode()).digest()).rstrip(b"=").decode()
    assert challenge == params["code_challenge"][0]
    done = client.get(back.url, secure=True)
    assert done.status_code == 302 and done.url == "/book/?s=1"
    customer = Customer.objects.get(tenant=tenant)
    assert (customer.email, customer.name) == ("eva@example.ch", "Eva Muster") and customer.verified_at
    assert "eva@example.ch" in client.get("/me/", secure=True).content.decode()
    # The token is spent with the cookie: opening it again does nothing.
    assert client.get(back.url, secure=True).status_code == 400


@override_settings(SOCIAL_LOGIN=KEYS)
def test_a_state_from_another_browser_or_an_unverified_address_signs_nobody_in(client, provider):
    make_salon()
    params, _response = start(client, "google")
    assert client.get("/me/login/with/google/back/", {"state": "other", "code": "abc"}, secure=True).status_code == 400
    params, _response = start(client, "google")
    provider["profile"] = {"email": "eva@example.ch", "email_verified": False}
    response = client.get("/me/login/with/google/back/", {"state": params["state"][0], "code": "abc"}, secure=True)
    assert response.status_code == 400
    params, _response = start(client, "facebook")
    provider["profile"] = {"id": "1", "name": "Eva"}  # no address given
    response = client.get("/me/login/with/facebook/back/", {"state": params["state"][0], "code": "abc"}, secure=True)
    assert response.status_code == 400
    params, _response = start(client, "google")
    client.cookies.pop(social.STATE_COOKIE)
    response = client.get("/me/login/with/google/back/", {"state": params["state"][0], "code": "abc"}, secure=True)
    assert response.status_code == 400
    assert not Customer.objects.exists()


@override_settings(SOCIAL_LOGIN=KEYS)
def test_apple_comes_back_by_form_post_and_its_id_token_is_checked(client, provider):
    tenant, *_ = make_salon()
    for wrong in ({"aud": "someone-else"}, {"iss": "https://evil.example"}, {"exp": int(time.time()) - 5},
                  {"nonce": "guess"}, {"email_verified": "false"}):
        params, _response = start(client, "apple")
        assert params["response_mode"] == ["form_post"]
        claims = {"iss": "https://appleid.apple.com", "aud": "apple-id", "exp": int(time.time()) + 300,
                  "nonce": params["nonce"][0], "email": "eva@example.ch", "email_verified": "true", **wrong}
        provider["tokens"] = {"id_token": id_token(**claims)}
        response = client.post("/me/login/with/apple/back/", {"state": params["state"][0], "code": "c"}, secure=True)
        assert response.status_code == 400, wrong
    params, _response = start(client, "apple")
    provider["tokens"] = {"id_token": id_token(
        iss="https://appleid.apple.com", aud="apple-id", exp=int(time.time()) + 300, nonce=params["nonce"][0],
        email="eva@example.ch", email_verified="true",
    )}
    assert client.get("/me/login/with/apple/back/", {"state": params["state"][0], "code": "c"}).status_code == 405
    response = client.post("/me/login/with/apple/back/", {
        "state": params["state"][0], "code": "c", "user": json.dumps({"name": {"firstName": "Eva", "lastName": "M"}}),
    }, secure=True)
    assert response.status_code == 303
    assert client.get(response.url, secure=True).url == "/me/"
    assert Customer.objects.get(tenant=tenant).name == "Eva M"


@override_settings(SOCIAL_LOGIN=KEYS)
def test_only_pages_of_this_salon_are_gone_back_to_and_tokens_stay_with_their_salon(client, provider):
    tenant, *_ = make_salon()
    params, _response = start(client, "google", next_url="https://evil.example/")
    provider["profile"] = {"email": "eva@example.ch", "email_verified": True}
    back = client.get("/me/login/with/google/back/", {"state": params["state"][0], "code": "abc"}, secure=True)
    assert client.get(back.url, secure=True).url == "/me/"
    other = make_tenant(slug="other-salon")
    token = social.done_token(other, "google", params["state"][0], {"email": "x@example.ch", "name": ""}, "")
    assert social.read_done_token(token, tenant, params["state"][0]) is None
    assert social.read_done_token(token, other, "another-state") is None


def test_only_https_addresses_are_opened():
    with pytest.raises(social.SocialError):
        social._post_form("file:///etc/passwd", {})
    with pytest.raises(social.SocialError):
        social._get_json("http://example.com/", "t")
