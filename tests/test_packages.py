"""Packages of several sessions ("Abos"): offered, bought, paid, used for bookings and given back."""
import re
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from salon import booking as rules
from salon import packages
from salon.models import Booking, Package, PackagePass, PackageUse, Payment, ServiceOption
from tenants.models import Membership
from tests.salon_factories import make_member, make_salon, make_tenant, tomorrow_at

pytestmark = pytest.mark.django_db
CHECKOUT = "tests.test_abuse_cases.FakeCheckout"


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def iso(dt):
    return timezone.localtime(dt).strftime("%Y-%m-%dT%H:%M")


def offer(tenant, service, sessions=4, price="280", **extra):
    return Package.objects.create(tenant=tenant, name=f"{sessions} x {service.name}", service=service, sessions=sessions,
                                  price=Decimal(price), **extra)


def active_pass(package, **extra):
    return packages.sell_at_salon(package, buyer_name="Eva", buyer_email="eva@example.ch", **extra)


def test_offers_show_the_saving(client):
    tenant, cut, *_ = make_salon()
    offer(tenant, cut)  # 4 × 80 = 320, for 280
    page = client.get("/").content.decode()
    assert "4 x Haircut" in page and "12%" in page
    assert client.get("/packages/").status_code == 200
    Package.objects.update(sold_online=False)
    assert client.get("/packages/").status_code == 404


@override_settings(PAYMENT_BACKEND=CHECKOUT)
def test_buying_online_sends_the_code_only_after_payment(client):
    tenant, cut, *_ = make_salon()
    package = offer(tenant, cut)
    response = client.post(f"/packages/{package.pk}/", {"buyer_name": "Eva", "buyer_email": "Eva@Example.ch"})
    package_pass = PackagePass.objects.get()
    assert response.url == f"/packages/p/{package_pass.token}/"
    assert package_pass.status == PackagePass.Status.PENDING and package_pass.remaining == 0
    assert package_pass.code not in client.get(response.url).content.decode()
    client.post(response.url)
    payment = Payment.objects.get(package_pass=package_pass)
    assert payment.amount == Decimal("280") and package_pass.code not in payment.description()
    assert rules.payment_received(payment, 28000, "CHF")
    package_pass.refresh_from_db()
    assert package_pass.status == PackagePass.Status.ACTIVE and package_pass.remaining == 4
    sent = [m for m in mail.outbox if m.to == ["eva@example.ch"]]
    assert len(sent) == 1 and package_pass.code in sent[0].body
    assert package_pass.code in client.get(response.url).content.decode()
    assert not rules.payment_received(payment, 28000, "CHF")  # the same payment again changes nothing


def test_a_package_pays_for_its_sessions_and_gives_them_back_on_cancel():
    tenant, cut, colour, anna, ben = make_salon()
    package_pass = active_pass(offer(tenant, cut, sessions=2))
    booking = rules.create_booking(tenant, [cut, colour], tomorrow_at(tenant, 10), employee=anna, verified=True,
                                   package_code=package_pass.code.lower().replace("-", ""),
                                   details=rules.CustomerDetails("E", "e@example.ch"))
    assert booking.package_amount == Decimal("80") and booking.amount_due == Decimal("120")
    assert booking.items.get(service=cut).package_pass == package_pass
    package_pass.refresh_from_db()
    assert package_pass.remaining == 1
    rules.cancel_booking(booking)
    package_pass.refresh_from_db()
    booking.refresh_from_db()
    assert package_pass.remaining == 2 and booking.package_amount == 0
    assert list(PackageUse.objects.filter(package_pass=package_pass).values_list("sessions", flat=True)) == [1, -1]


def test_a_package_covers_no_more_sessions_than_are_left():
    tenant, cut, colour, anna, ben = make_salon()
    package_pass = active_pass(offer(tenant, cut, sessions=2))
    PackagePass.objects.filter(pk=package_pass.pk).update(remaining=1)
    booking = rules.create_booking(tenant, [cut, cut], tomorrow_at(tenant, 10), verified=True,
                                   package_code=package_pass.code, details=rules.CustomerDetails("E", "e@example.ch"))
    assert booking.package_amount == Decimal("80") and booking.amount_due == Decimal("80")
    package_pass.refresh_from_db()
    assert package_pass.remaining == 0
    with pytest.raises(rules.BookingError) as exc:
        rules.create_booking(tenant, [cut], tomorrow_at(tenant, 15), verified=True, package_code=package_pass.code,
                             details=rules.CustomerDetails("E", "e@example.ch"))
    assert exc.value.code == rules.BAD_PACKAGE


def test_codes_that_cannot_pay_are_refused():
    tenant, cut, colour, anna, ben = make_salon()
    other_tenant, other_cut, *_ = make_salon(make_tenant(slug="other"))
    colour_pass = active_pass(offer(tenant, colour))
    pending = packages.order(offer(tenant, cut, sessions=3), buyer_name="X", buyer_email="x@example.ch")
    foreign = active_pass(offer(other_tenant, other_cut))
    expired = active_pass(offer(tenant, cut, sessions=5))
    PackagePass.objects.filter(pk=expired.pk).update(valid_until=timezone.localdate() - timedelta(days=1))
    for code in (colour_pass.code, pending.code, foreign.code, expired.code, "AAAA-BBBB-CCCC-DDDD"):
        with pytest.raises(rules.BookingError) as exc:
            rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True, package_code=code,
                                 details=rules.CustomerDetails("E", "e@example.ch"))
        assert exc.value.code == rules.BAD_PACKAGE
    assert not Booking.objects.exists()


def test_a_package_for_one_variant_does_not_pay_for_another():
    tenant, cut, colour, anna, ben = make_salon()
    short = ServiceOption.objects.create(service=cut, name="Short", duration_minutes=30, price=Decimal("50"))
    long = ServiceOption.objects.create(service=cut, name="Long", duration_minutes=90, price=Decimal("110"))
    package_pass = active_pass(offer(tenant, cut, option=short))
    with pytest.raises(rules.BookingError):
        rules.create_booking(tenant, [cut.with_option(long)], tomorrow_at(tenant, 10), verified=True,
                             package_code=package_pass.code, details=rules.CustomerDetails("E", "e@example.ch"))
    booking = rules.create_booking(tenant, [cut.with_option(short)], tomorrow_at(tenant, 10), verified=True,
                                   package_code=package_pass.code, details=rules.CustomerDetails("E", "e@example.ch"))
    assert booking.amount_due == 0


def test_a_package_cannot_be_moved_past_its_last_day():
    tenant, cut, *_ = make_salon()
    package_pass = active_pass(offer(tenant, cut))
    day = timezone.localtime(tomorrow_at(tenant, 10)).date()
    PackagePass.objects.filter(pk=package_pass.pk).update(valid_until=day)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), verified=True, package_code=package_pass.code,
                                   details=rules.CustomerDetails("E", "e@example.ch"))
    with pytest.raises(rules.BookingError) as exc:
        rules.reschedule_booking(booking, tomorrow_at(tenant, 10) + timedelta(days=1))
    assert exc.value.code == rules.BAD_PACKAGE


@override_settings(PAYMENT_BACKEND=CHECKOUT)
def test_a_fully_covered_booking_needs_no_payment_in_advance(client):
    tenant, cut, *_ = make_salon(require_prepayment=True)
    package_pass = active_pass(offer(tenant, cut))
    response = client.post("/book/", {
        "s": cut.pk, "e": "any", "t": iso(tomorrow_at(tenant, 10)), "name": "Eva", "email": "eva@example.ch",
        "phone": "", "accept": "on", "package_code": package_pass.code,
    })
    assert response.status_code == 302
    booking = Booking.objects.get()
    assert booking.amount_due == 0 and booking.payment == Booking.Payment.AT_SALON


def test_wrong_code_on_the_booking_form_is_shown_at_the_field(client):
    tenant, cut, *_ = make_salon()
    page = client.post("/book/", {
        "s": cut.pk, "e": "any", "t": iso(tomorrow_at(tenant, 10)), "name": "Eva", "email": "eva@example.ch",
        "phone": "", "accept": "on", "package_code": "NOPE-NOPE-NOPE-NOPE",
    })
    assert page.status_code == 200 and page.context["form"].errors.get("package_code")


def test_the_salon_sells_and_uses_packages_at_the_counter(client):
    tenant, cut, *_ = make_salon()
    package = offer(tenant, cut)
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    response = client.post("/admin/salon/packagepass/add/", {
        "package": package.pk, "buyer_name": "Walk-in", "buyer_email": "", "status": "active",
        "uses-TOTAL_FORMS": 0, "uses-INITIAL_FORMS": 0,
    })
    assert response.status_code == 302
    sold = PackagePass.objects.get()
    assert (sold.remaining, sold.price, sold.status) == (4, Decimal("280"), PackagePass.Status.ACTIVE)
    change = {"buyer_name": "Walk-in", "buyer_email": "", "valid_until": sold.valid_until.isoformat(),
              "status": "active", "uses-TOTAL_FORMS": 0, "uses-INITIAL_FORMS": 0}
    client.post(f"/admin/salon/packagepass/{sold.pk}/change/", {**change, "use_now": 5})
    sold.refresh_from_db()
    assert sold.remaining == 4
    client.post(f"/admin/salon/packagepass/{sold.pk}/change/", {**change, "use_now": 1})
    sold.refresh_from_db()
    assert sold.remaining == 3 and sold.uses.get().sessions == 1


def test_lowest_role_cannot_activate_or_sell_packages(client):
    tenant, cut, *_ = make_salon()
    package = offer(tenant, cut)
    pending = packages.order(package, buyer_name="X", buyer_email="x@example.ch")
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    assert client.get("/admin/salon/packagepass/").status_code == 200
    # Staff may look at a sold package; the page is read-only.
    page = client.get(f"/admin/salon/packagepass/{pending.pk}/change/")
    assert page.status_code == 200 and 'name="status"' not in page.content.decode()
    client.post("/admin/salon/packagepass/", {"action": "mark_paid", "_selected_action": [pending.pk], "index": 0})
    client.post("/admin/salon/packagepass/add/", {"package": package.pk, "status": "active",
                                                  "uses-TOTAL_FORMS": 0, "uses-INITIAL_FORMS": 0})
    pending.refresh_from_db()
    assert pending.status == PackagePass.Status.PENDING and PackagePass.objects.count() == 1
    assert not [m for m in mail.outbox if re.search(pending.code, m.body)]


def test_package_purchases_are_rate_limited(client):
    tenant, cut, *_ = make_salon()
    package = offer(tenant, cut)
    codes = [client.post(f"/packages/{package.pk}/", {"buyer_name": "E", "buyer_email": "e@example.ch"}).status_code
             for _ in range(12)]
    assert codes.count(429) == 2 and PackagePass.objects.count() == 10


@pytest.mark.parametrize("service", ["", "x'\"<>", "999999"])
def test_a_package_without_a_valid_service_is_refused_at_the_field(client, service):
    tenant, *_ = make_salon()
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    response = client.post("/admin/salon/package/add/", {"name": "10 x", "service": service, "sessions": 10, "price": "500"})
    assert response.status_code == 200
    assert "service" in response.context["adminform"].form.errors
    assert not Package.objects.exists()


@pytest.mark.parametrize("row", ["abc", "999999"])
def test_the_package_list_refuses_an_unknown_row(client, row):
    tenant, cut, *_ = make_salon()
    package = offer(tenant, cut)
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    response = client.post("/admin/salon/package/", {
        "form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 1, "form-0-id": row, "form-0-position": 1, "_save": "Save",
    })
    assert response.status_code == 200
    package.refresh_from_db()
    assert package.position == 0 and Package.objects.count() == 1


def test_the_package_list_shows_a_missing_variant_instead_of_failing(client):
    """A variant added to the service later makes the package incomplete; the list cannot fix that itself."""
    tenant, cut, *_ = make_salon()
    package = offer(tenant, cut)
    ServiceOption.objects.create(service=cut, name="Long hair", duration_minutes=60, price=Decimal("90"))
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    response = client.post("/admin/salon/package/", {
        "form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 1, "form-0-id": package.pk, "form-0-position": 3,
        "form-0-sold_online": "on", "form-0-is_active": "on", "_save": "Save",
    })
    assert response.status_code == 200
    assert response.context["cl"].formset.forms[0].non_field_errors()
    package.refresh_from_db()
    assert package.position == 0


def test_a_service_with_a_package_links_to_its_offer(client):
    tenant, cut, colour, *_ = make_salon()
    package = offer(tenant, cut)
    page = client.get("/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert page.count('class="offer-link"') == 1
    assert f'href="#offer-{package.pk}"' in page and f'<li id="offer-{package.pk}">' in page
    assert "Sonderangebote ansehen" in client.get("/", HTTP_ACCEPT_LANGUAGE="de").content.decode()
    Package.objects.update(sold_online=False)
    assert 'class="offer-link"' not in client.get("/").content.decode()
