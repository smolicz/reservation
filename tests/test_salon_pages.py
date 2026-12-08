import re
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from salon import booking as rules
from salon.models import Booking, Customer, Review, Voucher
from tests.salon_factories import make_salon, tomorrow_at

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()


def iso(dt):
    return timezone.localtime(dt).strftime("%Y-%m-%dT%H:%M")


def test_salon_page_shows_services_team_prices_and_hours(client):
    tenant, cut, colour, anna, ben = make_salon(phone="044 123 45 67", street="Bahnhofstrasse 1", city="Zürich")
    html = client.get("/").content.decode()
    assert tenant.name in html and "Haircut" in html and "Colour" in html
    assert "Anna" in html and "Ben" in html
    assert "CHF 80.–" in html and "120.–" in html
    assert "Bahnhofstrasse 1" in html and "tel:0441234567" in html
    assert 'name="s"' in html  # services can be chosen for one booking


def test_full_booking_flow_for_a_guest(client):
    tenant, cut, colour, anna, ben = make_salon()
    r = client.get("/book/", {"s": cut.pk})
    assert "No preference" in r.content.decode() or "Keine Präferenz" in r.content.decode()
    r = client.get("/book/", {"s": cut.pk, "e": "any"})
    assert r.status_code == 200
    start = tomorrow_at(tenant, 10)
    r = client.get("/book/", {"s": cut.pk, "e": anna.pk, "d": start.date().isoformat()})
    assert iso(start).replace("T", "T") in r.content.decode().replace("&amp;", "&")
    data = {
        "s": cut.pk, "e": anna.pk, "t": iso(start), "name": "Eva Muster", "email": "Eva@Example.ch",
        "phone": "079 123 45 67", "accept": "on",
    }
    r = client.post("/book/", data)
    assert r.status_code == 302 and r.url.endswith("/book/check-email/")
    booking = Booking.objects.get()
    assert booking.status == Booking.Status.PENDING and booking.employee == anna
    assert booking.customer.email == "eva@example.ch"
    path = re.search(r"https?://[^/]+(/b/\S+/confirm/)", mail.outbox[-1].body).group(1)
    r = client.get(path)
    assert r.status_code == 200 and 'method="post"' in r.content.decode()
    booking.refresh_from_db()
    assert booking.status == Booking.Status.PENDING  # opening the link alone confirms nothing
    r = client.post(path)
    assert r.status_code == 200
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CONFIRMED
    # Proven now: the phone counts for this booking; the record gets no phone from a link.
    assert booking.contact_phone == "079 123 45 67" and booking.customer.verified_at
    assert booking.customer.phone == ""
    # The salon and the team member were told.
    assert any("anna@salon.example" in m.to for m in mail.outbox)


def test_booking_needs_the_policy_accepted_and_valid_slot(client):
    tenant, cut, colour, anna, ben = make_salon()
    start = tomorrow_at(tenant, 10)
    r = client.post("/book/", {"s": cut.pk, "e": "any", "t": iso(start), "name": "X", "email": "x@example.ch"})
    assert r.status_code == 200 and not Booking.objects.exists()
    r = client.post("/book/", {"s": cut.pk, "e": "any", "t": iso(start.replace(hour=22)), "name": "X", "email": "x@example.ch", "accept": "on"})
    assert not Booking.objects.exists()


def test_prices_cannot_be_tampered_with(client):
    tenant, cut, *_ = make_salon()
    start = tomorrow_at(tenant, 10)
    client.post("/book/", {"s": cut.pk, "e": "any", "t": iso(start), "name": "X", "email": "x@example.ch",
                           "accept": "on", "total": "1", "price": "0"})
    assert Booking.objects.get().total == Decimal("80")


def test_manage_page_cancel_and_move(client):
    tenant, cut, colour, anna, ben = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), employee=anna,
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"), verified=True)
    r = client.get(f"/b/{booking.token}/")
    assert r.status_code == 200 and "Haircut" in r.content.decode()
    r = client.post(f"/b/{booking.token}/move/", {"t": iso(tomorrow_at(tenant, 14)), "keep_employee": "1"})
    assert r.status_code == 302
    booking.refresh_from_db()
    assert timezone.localtime(booking.starts_at).hour == 14
    ics = client.get(f"/b/{booking.token}/calendar.ics")
    assert ics["Content-Type"].startswith("text/calendar") and b"BEGIN:VEVENT" in ics.content
    client.post(f"/b/{booking.token}/", {"action": "cancel"})
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED


def test_unknown_token_is_404(client):
    make_salon()
    assert client.get("/b/nope/").status_code == 404
    assert client.get("/b/nope/confirm/").status_code == 404


def test_review_only_after_visit_and_once(client):
    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10),
                                   details=rules.CustomerDetails("Eva Muster", "eva@example.ch"), verified=True)
    r = client.post(f"/b/{booking.token}/review/", {"rating": 5, "comment": "Super"})
    assert r.status_code == 302 and not Review.objects.exists()
    Booking.objects.filter(pk=booking.pk).update(status=Booking.Status.COMPLETED)
    client.post(f"/b/{booking.token}/review/", {"rating": 4, "comment": "<script>alert(1)</script>"})
    client.post(f"/b/{booking.token}/review/", {"rating": 1, "comment": "again"})
    review = Review.objects.get()
    assert review.rating == 4 and review.author == "Eva M."
    assert not review.is_published  # the salon checks new reviews first (default)
    assert "&lt;script&gt;" not in client.get("/").content.decode()
    Review.objects.filter(pk=review.pk).update(is_published=True)
    html = client.get("/").content.decode()
    assert "&lt;script&gt;" in html and "<script>alert" not in html


def test_customer_login_link_works_once_and_shows_bookings(client):
    tenant, cut, *_ = make_salon()
    rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10),
                         details=rules.CustomerDetails("Eva", "eva@example.ch"), verified=True)
    mail.outbox.clear()
    r = client.post("/me/login/", {"email": "nobody@example.ch"})
    assert r.status_code == 200 and not mail.outbox  # same answer, nothing sent
    client.post("/me/login/", {"email": "EVA@example.ch"})
    path = re.search(r"https?://[^/]+(/me/login/\S+/)", mail.outbox[-1].body).group(1)
    assert client.get(path).status_code == 200  # opening the link (as mail filters do) uses nothing up
    assert client.post(path).status_code == 302
    assert "Haircut" in client.get("/me/").content.decode()
    other = client.__class__()
    assert other.post(path).status_code == 400  # used up


def test_signed_in_customer_books_without_confirmation(client):
    tenant, cut, *_ = make_salon()
    customer = Customer.objects.create(tenant=tenant, name="Eva", email="eva@example.ch")
    session = client.session
    session[f"customer:{tenant.pk}"] = customer.pk
    session.save()
    start = tomorrow_at(tenant, 10)
    r = client.post("/book/", {"s": cut.pk, "e": "any", "t": iso(start), "name": "Eva", "email": "eva@example.ch", "accept": "on"})
    booking = Booking.objects.get()
    assert booking.status == Booking.Status.CONFIRMED
    assert r.url == f"/b/{booking.token}/"


def test_rate_limit_on_booking(client):
    tenant, cut, *_ = make_salon()
    start = tomorrow_at(tenant, 10)
    codes = [
        client.post("/book/", {"s": cut.pk, "e": "any", "t": iso(start), "name": "X", "email": "bad"}).status_code
        for _ in range(12)
    ]
    assert codes[-1] == 429


def test_gift_voucher_order_and_activation(client):
    tenant, *_ = make_salon()
    r = client.post("/vouchers/", {"amount": "100", "buyer_name": "Max", "buyer_email": "max@example.ch", "recipient_name": "Eva"})
    voucher = Voucher.objects.get()
    assert r.url == f"/vouchers/{voucher.token}/"
    assert voucher.status == Voucher.Status.PENDING and voucher.balance == 0
    assert voucher.code not in client.get(r.url).content.decode()  # not before it is paid
    from salon import vouchers

    vouchers.activate(voucher)
    voucher.refresh_from_db()
    assert voucher.balance == Decimal("100") and voucher.code in mail.outbox[-1].body
    r = client.post("/vouchers/check/", {"code": voucher.code})
    assert "100" in r.content.decode()


def test_voucher_amount_limits(client):
    make_salon()
    client.post("/vouchers/", {"amount": "5", "buyer_name": "Max", "buyer_email": "max@example.ch"})
    client.post("/vouchers/", {"amount": "100000", "buyer_name": "Max", "buyer_email": "max@example.ch"})
    assert not Voucher.objects.exists()


def test_closed_booking(client):
    tenant, cut, *_ = make_salon(booking_enabled=False)
    start = tomorrow_at(tenant, 10)
    client.post("/book/", {"s": cut.pk, "e": "any", "t": iso(start), "name": "X", "email": "x@example.ch", "accept": "on"})
    assert not Booking.objects.exists()


def test_reviews_page_and_directory_hidden_in_single_mode(client):
    make_salon()
    assert client.get("/reviews/").status_code == 200
    assert client.get("/_internal/tls-check?domain=x.example").status_code == 404


def test_old_pending_booking_link_after_time_passed(client):
    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=rules.CustomerDetails("E", "e@example.ch"))
    Booking.objects.filter(pk=booking.pk).update(starts_at=timezone.now() - timedelta(hours=1))
    r = client.get(f"/b/{booking.token}/confirm/")
    assert r.status_code == 200
    booking.refresh_from_db()
    assert booking.status == Booking.Status.PENDING
