"""Loyalty points: earned with visits, spent for money off online or at the counter."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

from salon import booking as rules
from salon import loyalty
from salon.models import Booking, Customer, LoyaltyEntry
from tenants.models import Membership
from tests.salon_factories import make_member, make_salon, tomorrow_at

pytestmark = pytest.mark.django_db

LOYAL = {"loyalty_enabled": True, "loyalty_points_per_chf": 1, "loyalty_reward_points": 100,
         "loyalty_reward_amount": Decimal("20")}


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def iso(dt):
    return timezone.localtime(dt).isoformat(timespec="minutes")


def signed_in(tenant, customer) -> Client:
    browser = Client()
    session = browser.session
    session[f"customer:{tenant.pk}"] = customer.pk
    session.save()
    browser.cookies["sessionid"] = session.session_key
    return browser


def visit(tenant, service, hour, email="eva@example.ch", **kwargs):
    booking = rules.create_booking(tenant, [service], tomorrow_at(tenant, hour), verified=True,
                                   details=rules.CustomerDetails("Eva", email), **kwargs)
    Booking.objects.filter(pk=booking.pk).update(
        starts_at=timezone.now() - timedelta(days=3), ends_at=timezone.now() - timedelta(days=3) + timedelta(hours=1),
    )
    return booking


def test_a_visit_earns_points_once_and_a_no_show_takes_them_back():
    tenant, cut, *_ = make_salon(**LOYAL)
    booking = visit(tenant, cut, 10)
    assert rules.finish_past_bookings() == 1
    assert rules.finish_past_bookings() == 0
    assert loyalty.balance(booking.customer) == 80
    loyalty.settle(booking)
    assert loyalty.balance(booking.customer) == 80  # settling again changes nothing

    assert rules.set_visit_status(booking, Booking.Status.NO_SHOW)
    assert loyalty.balance(booking.customer) == 0
    assert rules.set_visit_status(booking, Booking.Status.COMPLETED)
    assert loyalty.balance(booking.customer) == 80
    kinds = list(LoyaltyEntry.objects.order_by("pk").values_list("kind", "points"))
    assert kinds == [("earned", 80), ("taken_back", -80), ("earned", 80)]


def test_no_points_while_the_programme_is_off_or_for_what_a_package_or_code_paid():
    tenant, cut, *_ = make_salon()
    booking = visit(tenant, cut, 10)
    rules.finish_past_bookings()
    assert loyalty.balance(booking.customer) == 0

    tenant.loyalty_enabled, tenant.loyalty_points_per_chf = True, 2
    tenant.save()
    booking = visit(tenant, cut, 12)
    Booking.objects.filter(pk=booking.pk).update(discount=Decimal("30.50"))
    rules.finish_past_bookings()
    assert loyalty.balance(booking.customer) == 99  # (80 − 30.50) × 2, rounded down


def test_a_signed_in_customer_spends_points_online_and_gets_them_back_on_cancelling():
    tenant, cut, *_ = make_salon(**LOYAL)
    customer = Customer.objects.create(tenant=tenant, name="Eva", email="eva@example.ch", verified_at=timezone.now())
    loyalty.adjust(customer, 150, "welcome")
    browser = signed_in(tenant, customer)
    start = tomorrow_at(tenant, 10)
    page = browser.get("/book/", {"s": cut.pk, "e": "any", "t": iso(start)})
    assert 'name="use_points"' in page.content.decode()

    r = browser.post("/book/", {"s": cut.pk, "e": "any", "t": iso(start), "name": "Eva", "email": "eva@example.ch",
                                "accept": "on", "use_points": "on"})
    assert r.status_code == 302
    booking = Booking.objects.get()
    assert booking.loyalty_amount == Decimal("20") and booking.amount_due == Decimal("60")
    assert loyalty.balance(customer) == 50
    assert "−CHF 20.–" in browser.get(r.url).content.decode()

    rules.cancel_booking(booking)
    booking.refresh_from_db()
    assert booking.loyalty_amount == 0
    assert loyalty.balance(customer) == 150
    rules.cancel_booking(booking)
    assert loyalty.balance(customer) == 150  # given back once


def test_points_need_a_signed_in_customer_and_enough_points():
    tenant, cut, *_ = make_salon(**LOYAL)
    customer = Customer.objects.create(tenant=tenant, name="Eva", email="eva@example.ch", verified_at=timezone.now())
    loyalty.adjust(customer, 150, "welcome")
    start = tomorrow_at(tenant, 10)
    # Someone who only types Eva's address cannot spend her points.
    anonymous = Client()
    assert 'name="use_points"' not in anonymous.get("/book/", {"s": cut.pk, "e": "any", "t": iso(start)}).content.decode()
    anonymous.post("/book/", {"s": cut.pk, "e": "any", "t": iso(start), "name": "Eva", "email": "eva@example.ch",
                              "accept": "on", "use_points": "on"})
    assert Booking.objects.get().loyalty_amount == 0
    assert loyalty.balance(customer) == 150
    # Straight through the rules: not verified, nothing taken.
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 12), details=rules.CustomerDetails("Eva", "eva@example.ch"),
                                   use_points=True)
    assert booking.loyalty_amount == 0

    loyalty.adjust(customer, -100, "fix")
    assert loyalty.balance(customer) == 50
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 14), customer=customer, verified=True,
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"), use_points=True)
    assert booking.loyalty_amount == 0 and loyalty.balance(customer) == 50
    loyalty.adjust(customer, -500, "never below zero")
    assert loyalty.balance(customer) == 0


def test_the_reward_never_exceeds_what_is_due():
    tenant, cut, *_ = make_salon(**{**LOYAL, "loyalty_reward_amount": Decimal("500")})
    customer = Customer.objects.create(tenant=tenant, name="Eva", email="eva@example.ch", verified_at=timezone.now())
    loyalty.adjust(customer, 100, "welcome")
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), customer=customer, verified=True,
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"), use_points=True)
    assert booking.loyalty_amount == Decimal("80") and booking.amount_due == 0
    rules.set_visit_status(booking, Booking.Status.COMPLETED)
    assert loyalty.balance(customer) == 0  # what the points paid earns nothing


def test_customer_page_shows_balance_and_history():
    tenant, cut, *_ = make_salon(**LOYAL)
    booking = visit(tenant, cut, 10)
    rules.finish_past_bookings()
    page = signed_in(tenant, booking.customer).get("/me/").content.decode()
    assert "80" in page and "+80" in page
    assert "/me/" in Client().get("/").content.decode()  # the programme is explained on the salon page


def test_counter_reward_by_staff_and_corrections_only_by_managers(client):
    tenant, cut, *_ = make_salon(**LOYAL)
    customer = Customer.objects.create(tenant=tenant, name="Eva", email="eva@example.ch", verified_at=timezone.now())
    loyalty.adjust(customer, 120, "start")
    form = {"name": "Eva", "email": "eva@example.ch", "phone": "", "notes": "",
            "bookings-TOTAL_FORMS": 0, "bookings-INITIAL_FORMS": 0,
            "loyalty_entries-TOTAL_FORMS": 0, "loyalty_entries-INITIAL_FORMS": 0}
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    page = client.get(f"/admin/salon/customer/{customer.pk}/change/").content.decode()
    assert "give_reward" in page and "points_correction" not in page
    r = client.post(f"/admin/salon/customer/{customer.pk}/change/",
                    {**form, "give_reward": "on", "points_correction": "5000", "correction_note": "sneaky"})
    assert r.status_code == 302
    assert loyalty.balance(customer) == 20  # reward given, correction ignored for staff

    client.post(f"/admin/salon/customer/{customer.pk}/change/", {**form, "give_reward": "on"})
    assert loyalty.balance(customer) == 20  # not enough left

    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    r = client.post(f"/admin/salon/customer/{customer.pk}/change/", {**form, "points_correction": "30"})
    assert r.status_code == 200  # a reason is needed
    client.post(f"/admin/salon/customer/{customer.pk}/change/", {**form, "points_correction": "30", "correction_note": "goodwill"})
    assert loyalty.balance(customer) == 50


def test_marking_visits_in_the_back_office_moves_points(client):
    tenant, cut, *_ = make_salon(**LOYAL)
    booking = visit(tenant, cut, 10)
    client.force_login(make_member(tenant, role=Membership.Role.STAFF))
    client.post("/admin/salon/booking/", {"action": "mark_completed", "_selected_action": [booking.pk], "index": 0})
    assert loyalty.balance(booking.customer) == 80
    client.post("/admin/salon/booking/", {"action": "mark_no_show", "_selected_action": [booking.pk], "index": 0})
    assert loyalty.balance(booking.customer) == 0


def test_points_stay_with_their_salon():
    tenant, cut, *_ = make_salon(**LOYAL)
    booking = visit(tenant, cut, 10)
    rules.finish_past_bookings()
    from tests.salon_factories import make_tenant

    other = make_tenant(**LOYAL)
    stranger = Customer.objects.create(tenant=other, name="Eva", email="eva@example.ch", verified_at=timezone.now())
    assert loyalty.balance(stranger) == 0
    assert loyalty.balance(booking.customer) == 80


def test_anonymising_removes_the_points_history(client):
    tenant, cut, *_ = make_salon(**LOYAL)
    booking = visit(tenant, cut, 10)
    rules.finish_past_bookings()
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    client.post("/admin/salon/customer/", {"action": "anonymise", "_selected_action": [booking.customer_id], "index": 0})
    assert not LoyaltyEntry.objects.exists()
