import hashlib
import hmac
import io
import json
import time
from decimal import Decimal

import pytest
from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, RequestFactory, override_settings
from PIL import Image

from salon import booking as rules
from salon.models import Booking, Payment
from signups import ratelimit
from tenants.images import reencode
from tests.salon_factories import make_salon, tomorrow_at

pytestmark = pytest.mark.django_db


def test_security_headers(client):
    make_salon()
    r = client.get("/")
    csp = r["Content-Security-Policy"]
    assert "script-src 'self'" in csp and "frame-ancestors 'none'" in csp and "unsafe-inline" not in csp
    assert r["X-Frame-Options"] == "DENY"
    assert r["X-Content-Type-Options"] == "nosniff"
    assert r["Referrer-Policy"] == "same-origin"
    nonce = csp.split("'nonce-")[1].split("'")[0]
    assert f'nonce="{nonce}"' in r.content.decode()


def test_forwarded_for_cannot_be_spoofed():
    rf = RequestFactory()
    request = rf.get("/", HTTP_X_FORWARDED_FOR="1.2.3.4, 203.0.113.9", REMOTE_ADDR="10.0.0.2")
    with override_settings(TRUST_PROXY=True):
        assert ratelimit.client_address(request) == "203.0.113.9"
    with override_settings(TRUST_PROXY=False):
        assert ratelimit.client_address(request) == "10.0.0.2"


def _png(size=(10, 10)):
    out = io.BytesIO()
    Image.new("RGB", size, "red").save(out, "PNG")
    return out.getvalue()


def test_uploads_are_reencoded_and_non_images_refused():
    clean = reencode(SimpleUploadedFile("x.png", _png() + b"<script>alert(1)</script>", content_type="image/png"))
    data = clean.read()
    assert data.startswith(b"\x89PNG") and b"<script>" not in data
    with pytest.raises(forms.ValidationError):
        reencode(SimpleUploadedFile("x.svg", b"<svg xmlns='http://www.w3.org/2000/svg'><script>1</script></svg>"))
    with pytest.raises(forms.ValidationError):
        reencode(SimpleUploadedFile("x.png", b"<html>hi</html>"))


def test_decompression_bomb_refused():
    out = io.BytesIO()
    Image.new("1", (9000, 9000)).save(out, "PNG")
    with pytest.raises(forms.ValidationError):
        reencode(SimpleUploadedFile("bomb.png", out.getvalue()))


def _signed(payload: bytes, secret="whsec_test", stamp=None):
    stamp = stamp or int(time.time())
    sig = hmac.new(secret.encode(), f"{stamp}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={stamp},v1={sig}"


@override_settings(PAYMENT_BACKEND="modules.stripe.StripeCheckout", STRIPE_WEBHOOK_SECRET="whsec_test")
def test_webhook_requires_a_valid_signature_and_matching_amount(client):
    tenant, cut, *_ = make_salon(require_prepayment=True)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10),
                                   details=rules.CustomerDetails("E", "e@example.ch"), verified=True)
    assert booking.status == Booking.Status.PENDING and booking.payment == Booking.Payment.OPEN
    payment = Payment.objects.create(tenant=tenant, booking=booking, amount=Decimal("80"), currency="CHF", provider_ref="cs_1")

    def event(amount):
        return json.dumps({"type": "checkout.session.completed", "data": {"object": {
            "id": "cs_1", "payment_status": "paid", "amount_total": amount, "currency": "chf"}}}).encode()

    body = event(8000)
    assert client.post("/payments/webhook/", body, content_type="application/json",
                       HTTP_STRIPE_SIGNATURE=_signed(body, "wrong")).status_code == 400
    assert client.post("/payments/webhook/", body, content_type="application/json",
                       HTTP_STRIPE_SIGNATURE=_signed(body, stamp=int(time.time()) - 3600)).status_code == 400
    booking.refresh_from_db()
    assert booking.status == Booking.Status.PENDING
    cheap = event(100)
    client.post("/payments/webhook/", cheap, content_type="application/json", HTTP_STRIPE_SIGNATURE=_signed(cheap))
    booking.refresh_from_db()
    assert booking.status == Booking.Status.PENDING
    payment.status = Payment.Status.OPEN
    payment.save()
    assert client.post("/payments/webhook/", body, content_type="application/json",
                       HTTP_STRIPE_SIGNATURE=_signed(body)).status_code == 200
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CONFIRMED and booking.payment == Booking.Payment.PAID


def test_csv_cells_cannot_start_formulas():
    from signups.penalties import _safe_cell

    for bad in ("=HYPERLINK(1)", "+1", "-1", "@SUM", "\t=1", "\r=1"):
        assert _safe_cell(bad).startswith("'")


def test_language_switch_does_not_redirect_elsewhere(client):
    make_salon()
    r = client.post("/i18n/setlang/", {"language": "en", "next": "https://evil.example/"})
    assert r.status_code == 302 and "evil" not in r.url


def test_admin_login_is_rate_limited(client):
    from django.core.cache import cache

    cache.clear()
    codes = [client.post("/admin/login/", {"username": "x", "password": "y"}).status_code for _ in range(12)]
    assert codes[-1] == 429


def test_one_address_cannot_hoard_unconfirmed_times():
    tenant, cut, *_ = make_salon()
    for hour in (9, 10, 11):
        rules.create_booking(tenant, [cut], tomorrow_at(tenant, hour), details=rules.CustomerDetails("E", "e@example.ch"))
    with pytest.raises(rules.BookingError) as exc:
        rules.create_booking(tenant, [cut], tomorrow_at(tenant, 12), details=rules.CustomerDetails("E", "e@example.ch"))
    assert exc.value.code == rules.TOO_MANY


def test_login_links_per_address_are_limited(client):
    from django.core import mail
    from django.core.cache import cache

    from salon.models import Customer

    cache.clear()
    tenant, *_ = make_salon()
    Customer.objects.create(tenant=tenant, name="E", email="e@example.ch")
    for _ in range(5):
        client.post("/me/login/", {"email": "e@example.ch"}, REMOTE_ADDR="10.0.0.1")
    assert len(mail.outbox) == 3


@override_settings(PAYMENT_BACKEND="modules.stripe.StripeCheckout", STRIPE_WEBHOOK_SECRET="whsec_test")
def test_late_payment_for_a_lost_time_does_not_double_book():
    from datetime import timedelta

    from django.utils import timezone

    tenant, cut, colour, anna, ben = make_salon(require_prepayment=True)
    start = tomorrow_at(tenant, 10)
    first = rules.create_booking(tenant, [cut], start, employee=anna, details=rules.CustomerDetails("E", "e@example.ch"), verified=True)
    Booking.objects.filter(pk=first.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    other = rules.create_booking(tenant, [cut], start, employee=anna, customer=first.customer, by_staff=True)
    payment = Payment.objects.create(tenant=tenant, booking=first, amount=Decimal("80"), currency="CHF", provider_ref="cs_9")
    rules.payment_received(payment, 8000, "CHF")
    first.refresh_from_db()
    assert first.status == Booking.Status.CANCELLED and other.status == Booking.Status.CONFIRMED


@pytest.mark.parametrize("path, data", [
    ("/b/abc\x00/", None),  # booking, voucher and package links: PostgreSQL refuses NUL in a query
    ("/vouchers/abc\x00/", None),
    ("/packages/p/abc\x00/", None),
    ("/book/", {"s": "1\x00"}),
    ("/reviews/", {"sort\x00": "new"}),
    ("/_internal/tls-check", {"domain": "x.example\x00"}),
])
def test_nul_character_in_the_address_or_query_is_refused(client, path, data):
    make_salon()
    r = client.get(path, data)
    assert r.status_code == 400
    assert r["X-Frame-Options"] == "DENY" and "frame-ancestors 'none'" in r["Content-Security-Policy"]


def test_nul_character_in_a_form_field_or_cookie_is_refused(client):
    make_salon()
    assert client.post("/me/login/", {"email": "a\x00@example.ch"}).status_code == 400
    upload = SimpleUploadedFile("a.png", _png(), content_type="image/png")
    assert client.post("/me/login/", {"email": "a@example.ch", "note\x00": "x", "picture": upload}).status_code == 400
    # Python's cookie jar refuses such a value, so the header is written as it would arrive.
    assert client.get("/", HTTP_COOKIE="sessionid=abc\x00").status_code == 400
    assert client.get("/").status_code == 200
    assert client.get("/book/", {"s": "1"}).status_code == 200


def test_csrf_check_comes_before_the_nul_check():
    make_salon()
    strict = Client(enforce_csrf_checks=True)
    assert strict.post("/me/login/", {"email": "a\x00@example.ch", "csrfmiddlewaretoken": "x\x00"}).status_code == 403


def test_payment_callback_refuses_a_form_upload(client):
    make_salon()
    upload = SimpleUploadedFile("a.txt", b"x", content_type="text/plain")
    assert client.post("/payments/webhook/", {"file": upload}).status_code == 400
