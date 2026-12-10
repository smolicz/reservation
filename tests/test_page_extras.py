"""Review details, the extras of the salon page, legal pages and paying online in advance."""
import json
import re
from datetime import timedelta

import pytest
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from salon import booking as rules
from salon.models import Booking, Payment, Review, Service, ServiceCategory
from tenants.models import Tenant
from tests.salon_factories import make_salon, tomorrow_at

pytestmark = pytest.mark.django_db
CHECKOUT = "tests.test_abuse_cases.FakeCheckout"


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def visit(tenant, service, employee, hour=10, email="eva@example.ch"):
    booking = rules.create_booking(tenant, [service], tomorrow_at(tenant, hour), employee=employee, by_staff=True,
                                   details=rules.CustomerDetails("Eva Muster", email))
    Booking.objects.filter(pk=booking.pk).update(status=Booking.Status.COMPLETED)
    booking.refresh_from_db()
    return booking


def review(booking, rating, **extra):
    return Review.objects.create(tenant=booking.tenant, booking=booking, employee=booking.employee,
                                 author="Eva M.", rating=rating, **extra)


def test_a_review_has_ratings_for_team_and_ambience_and_would_come_again(client):
    tenant, cut, _colour, anna, _ben = make_salon(review_approval=False)
    booking = visit(tenant, cut, anna)
    response = client.post(f"/b/{booking.token}/review/", {
        "rating": "4", "rating_staff": "5", "rating_ambience": "3", "would_return": "yes", "comment": "Gern wieder",
    })
    assert response.status_code == 302
    saved = Review.objects.get()
    assert (saved.rating, saved.rating_staff, saved.rating_ambience, saved.would_return) == (4, 5, 3, True)
    # Only the overall stars are needed.
    other = visit(tenant, cut, anna, hour=12, email="kim@example.ch")
    client.post(f"/b/{other.token}/review/", {"rating": "2"})
    second = Review.objects.get(booking=other)
    assert second.rating_staff is None and second.would_return is None
    # Out-of-range values are refused.
    third = visit(tenant, cut, anna, hour=14, email="lea@example.ch")
    client.post(f"/b/{third.token}/review/", {"rating": "5", "rating_staff": "9"})
    assert not Review.objects.filter(booking=third).exists()


def test_the_summary_shows_stars_per_level_and_reviews_can_be_sorted_and_filtered(client):
    tenant, cut, _colour, anna, _ben = make_salon()
    first = review(visit(tenant, cut, anna, 9, "a@example.ch"), 5, rating_staff=5, rating_ambience=4, would_return=True)
    review(visit(tenant, cut, anna, 11, "b@example.ch"), 5, would_return=False)
    low = review(visit(tenant, cut, anna, 13, "c@example.ch"), 2, comment="Zu lange gewartet")
    Review.objects.filter(pk=first.pk).update(created_at=timezone.now() - timedelta(days=30), is_pinned=True)

    page = client.get("/reviews/").content.decode()
    assert re.search(r'<meter min="0" max="100" value="67"', page)  # 2 of 3 reviews have five stars
    assert re.search(r'<meter min="0" max="100" value="33"', page)
    assert "50%" in page  # one of the two who answered would come again
    reviews = Review.objects.filter(tenant=tenant)
    assert list(reviews)[0] == Review.objects.get(pk=first.pk)  # pinned first by default

    worst = client.get("/reviews/?sort=worst").content.decode()
    listed = worst[worst.index('<ul class="reviews">'):]
    assert listed.index("Zu lange gewartet") < listed.index("★★★★★")
    only_two = client.get("/reviews/?stars=2").content.decode()
    assert "Zu lange gewartet" in only_two and only_two.count('class="rating"') == 1
    assert client.get("/reviews/?sort=nonsense&stars=9").status_code == 200
    assert low.rating == 2


def test_the_salon_page_shows_its_extras(client):
    tenant, *_ = make_salon(
        category="Coiffeur", important_info="Bitte 10 Minuten früher kommen.", whatsapp="+41 79 123 45 67", name='Salon "Zur Rose" </script>',
    )
    nails = ServiceCategory.objects.create(tenant=tenant, name="Nails")
    Service.objects.create(tenant=tenant, category=nails, name="Manicure", duration_minutes=45, price=50)
    page = client.get("/").content.decode()
    assert "Bitte 10 Minuten früher kommen." in page
    assert 'href="https://wa.me/41791234567"' in page
    assert 'class="badge"' in page  # new on the platform
    assert 'data-category=""' in page and "#cat-" in page
    # Structured data: valid JSON, and the name cannot end the script element early.
    block = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1)
    assert "</script" not in block
    business, breadcrumbs = json.loads(block)
    assert business["name"] == 'Salon "Zur Rose" </script>' and business["@type"] == "HairSalon"
    assert breadcrumbs["@type"] == "BreadcrumbList"
    assert len(business["openingHoursSpecification"]) == 7

    Tenant.objects.filter(pk=tenant.pk).update(created_at=timezone.now() - timedelta(days=200))
    assert 'class="badge"' not in client.get("/").content.decode()


def test_a_whatsapp_number_needs_the_country_code():
    tenant, *_ = make_salon()
    tenant.whatsapp = "079 123 45 67"
    with pytest.raises(Exception):
        tenant.full_clean()


def test_legal_pages_have_defaults_and_the_salons_own_text(client):
    tenant, *_ = make_salon(email="info@salon.example")
    home = client.get("/").content.decode()
    for path in ("/imprint/", "/privacy/", "/terms/"):
        assert f'href="{path}"' in home
        assert client.get(path).status_code == 200
    assert "info@salon.example" in client.get("/imprint/").content.decode()
    tenant.imprint = "Rose GmbH, CHE-123.456.789"
    tenant.save()
    assert "CHE-123.456.789" in client.get("/imprint/").content.decode()


def test_review_rules_page_follows_the_salons_review_setting(client):
    tenant, *_ = make_salon(email="info@salon.example")
    tenant.review_approval = True
    tenant.save()
    home = client.get("/").content.decode()
    assert 'href="/review-rules/"' in home
    assert 'href="/review-rules/"' in client.get("/reviews/").content.decode()
    page = client.get("/review-rules/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert "verified visit" in page and "before it is shown" in page and "mailto:info@salon.example" in page
    tenant.review_approval = False
    tenant.save()
    assert "before it is shown" not in client.get("/review-rules/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    german = client.get("/review-rules/", HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert "Bewertungsregeln" in german and "verifizierter Besuch" in german


@override_settings(PAYMENT_BACKEND=CHECKOUT)
def test_a_confirmed_booking_may_be_paid_online_when_the_salon_offers_it(client):
    tenant, cut, _colour, anna, _ben = make_salon(offer_online_payment=False)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), employee=anna, by_staff=True,
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"))
    assert booking.status == Booking.Status.CONFIRMED and booking.payment == Booking.Payment.AT_SALON
    assert 'value="pay_now"' not in client.get(f"/b/{booking.token}/").content.decode()
    client.post(f"/b/{booking.token}/", {"action": "pay_now"})
    assert not Payment.objects.exists()

    tenant.offer_online_payment = True
    tenant.save()
    assert 'value="pay_now"' in client.get(f"/b/{booking.token}/").content.decode()
    response = client.post(f"/b/{booking.token}/", {"action": "pay_now"})
    payment = Payment.objects.get()
    assert response.url == f"https://checkout.example/cs_test_{payment.pk}"
    assert payment.amount == booking.amount_due
    assert rules.payment_received(payment, 8000, "CHF")
    booking.refresh_from_db()
    assert booking.payment == Booking.Payment.PAID and booking.status == Booking.Status.CONFIRMED
    assert 'value="pay_now"' not in client.get(f"/b/{booking.token}/").content.decode()

    # Cancelled after paying: the salon is asked to refund.
    mail.outbox.clear()
    rules.cancel_booking(booking)
    salon_mail = [m for m in mail.outbox if "eva@example.ch" not in m.to]
    assert salon_mail
    body = salon_mail[0].body.lower()
    assert "refund" in body or "zurück" in body


@override_settings(PAYMENT_BACKEND=CHECKOUT)
def test_a_payment_finished_after_the_visit_is_flagged_for_refund():
    tenant, cut, _colour, anna, _ben = make_salon(offer_online_payment=True)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), employee=anna, by_staff=True,
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"))
    rules.start_advance_payment(booking, "https://salon.example/")
    Booking.objects.filter(pk=booking.pk).update(status=Booking.Status.COMPLETED)
    mail.outbox.clear()
    assert rules.payment_received(Payment.objects.get(), 8000, "CHF")
    assert mail.outbox  # the salon is told to check and refund


def test_the_language_can_be_chosen_in_the_address(client):
    make_salon()
    page = client.get("/?lang=fr")
    assert page.cookies["django_language"].value == "fr"
    assert page.cookies["django_language"]["httponly"]
    html = page.content.decode()
    assert '<html lang="fr">' in html
    assert re.search(r'<link rel="canonical" href="[^"]+/\?lang=fr">', html)
    assert 'hreflang="it"' in html and 'hreflang="x-default"' in html
    # The language switch does not return to an address that would undo it.
    assert 'name="next" value="/"' in html
    assert '<html lang="fr">' in client.get("/reviews/").content.decode()  # remembered
    assert client.get("/?lang=xx").status_code == 200  # unknown codes are ignored
    with_query = client.get("/reviews/?sort=newest&lang=it").content.decode()
    assert 'name="next" value="/reviews/?sort=newest"' in with_query


def test_breadcrumbs_lead_from_the_platform_in_multi_mode(settings):
    from salon import seo, views

    settings.TENANCY_MODE = "multi"
    settings.PLATFORM_DOMAIN = "salons.example"
    tenant, *_ = make_salon(city="Zürich")
    _business, crumbs = seo.salon_data(tenant, views.opening_table(tenant), views.rating_summary(tenant))
    names = [c["name"] for c in crumbs["itemListElement"]]
    assert names == [settings.PLATFORM_NAME, "Zürich", tenant.name]
    assert crumbs["itemListElement"][1]["item"] == "https://salons.example/?city=Z%C3%BCrich"


def test_static_files_may_not_be_framed():
    from django.conf import settings

    headers = {}
    settings.WHITENOISE_ADD_HEADERS_FUNCTION(headers, "/srv/static/salon/salon.js", "/static/salon/salon.js")
    assert headers["X-Frame-Options"] == "DENY"


def test_the_chosen_services_count_is_shown_only_with_the_script(client):
    make_salon()
    home = client.get("/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    # salon.js counts the ticked boxes and shows it; without the script the span stays hidden.
    assert re.search(r'<span class="chosen-count" hidden[^>]*>Chosen services: <strong data-chosen-count>0</strong></span>', home)
    assert 'name="s"' in home


def test_reviews_show_the_month_of_the_visit_and_full_days_the_salon_phone(client):
    tenant, cut, _colour, anna, _ben = make_salon(review_approval=False, phone="+41 44 123 45 67")
    booking = visit(tenant, cut, anna)
    review(booking, 5)
    page = client.get("/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert f"visited {timezone.localtime(booking.starts_at):%m.%Y}" in page
    assert f"visited {timezone.localtime(booking.starts_at):%m.%Y}" in client.get("/reviews/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    tenant.max_advance_days = 0  # nothing can be booked: every day is full
    tenant.save()
    page = client.get("/book/", {"s": cut.pk, "e": "any"}, HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert 'href="tel:+41441234567"' in page
