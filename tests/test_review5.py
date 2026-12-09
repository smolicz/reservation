"""Findings of the fifth security review (packages, rooms and equipment, waiting list), kept as tests."""
import hashlib
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from salon import booking as rules
from salon import packages, waitlist
from salon.models import Absence, Booking, Package, PackagePass, Payment, Resource, Service, Voucher, WaitlistEntry
from signups import ratelimit
from signups.models import RateCounter
from tests.salon_factories import make_salon, tomorrow_at

pytestmark = pytest.mark.django_db
CHECKOUT = "tests.test_abuse_cases.FakeCheckout"


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


# --- 1. A withdrawn or repriced package cannot be paid at the old price later -------------------


@override_settings(PAYMENT_BACKEND=CHECKOUT)
def test_a_withdrawn_offer_cannot_be_paid_and_a_repriced_one_costs_todays_price(client):
    tenant, cut, *_ = make_salon()
    promo = Package.objects.create(tenant=tenant, name="10 x Cut", service=cut, sessions=10, price=Decimal("400"))
    urls = [client.post(f"/packages/{promo.pk}/", {"buyer_name": "M", "buyer_email": "m@example.ch"}).url
            for _ in range(3)]

    Package.objects.filter(pk=promo.pk).update(price=Decimal("780"))
    client.post(urls[0])
    assert Payment.objects.get().amount == Decimal("780")
    assert PackagePass.objects.get(payments__isnull=False).price == Decimal("780")

    Package.objects.filter(pk=promo.pk).update(sold_online=False)
    page = client.post(urls[1])
    assert page.status_code == 200 and Payment.objects.count() == 1

    Package.objects.filter(pk=promo.pk).update(sold_online=True)
    PackagePass.objects.filter(payments__isnull=True).update(created_at=timezone.now() - timedelta(days=2))
    client.post(urls[2])
    assert Payment.objects.count() == 1  # an old order cannot be paid any more


# --- 2. A late confirm or payment respects rooms and equipment ----------------------------------


def laser_salon(**fields):
    tenant, _cut, _colour, anna, ben = make_salon(**fields)
    laser = Resource.objects.create(tenant=tenant, name="Laser", capacity=1)
    legs = Service.objects.create(tenant=tenant, name="Laser legs", duration_minutes=60, price=Decimal("200"))
    legs.resources.add(laser)
    anna.services.add(legs)
    ben.services.add(legs)
    return tenant, legs, anna, ben


def test_a_late_confirmation_does_not_double_book_the_equipment(client):
    tenant, legs, anna, ben = laser_salon()
    start = tomorrow_at(tenant, 10)
    first = rules.create_booking(tenant, [legs], start, employee=anna, details=rules.CustomerDetails("A", "a@example.ch"))
    Booking.objects.filter(pk=first.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    rules.create_booking(tenant, [legs], start, employee=ben, verified=True, details=rules.CustomerDetails("B", "b@example.ch"))
    client.post(f"/b/{first.token}/confirm/")
    first.refresh_from_db()
    assert first.status == Booking.Status.CANCELLED


@override_settings(PAYMENT_BACKEND=CHECKOUT)
def test_a_late_payment_does_not_double_book_the_equipment():
    tenant, legs, anna, ben = laser_salon(require_prepayment=True)
    start = tomorrow_at(tenant, 10)
    first = rules.create_booking(tenant, [legs], start, employee=anna, verified=True,
                                 details=rules.CustomerDetails("A", "a@example.ch"))
    rules.start_payment(first, "https://salon.example/")
    Booking.objects.filter(pk=first.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    rules.create_booking(tenant, [legs], start, employee=ben, by_staff=True, details=rules.CustomerDetails("B", "b@example.ch"))
    assert rules.payment_received(Payment.objects.get(booking=first), 20000, "CHF")
    first.refresh_from_db()
    assert first.status == Booking.Status.CANCELLED  # and the salon is asked to refund


# --- 3. A payment for an order that cannot use it is reported for refund ------------------------


@override_settings(PAYMENT_BACKEND=CHECKOUT)
def test_paying_a_package_twice_or_after_it_was_voided_asks_the_salon_to_refund(client):
    tenant, cut, *_ = make_salon(notify_email="salon@salon.example")
    package = Package.objects.create(tenant=tenant, name="4 x Cut", service=cut, sessions=4, price=Decimal("280"))
    url = client.post(f"/packages/{package.pk}/", {"buyer_name": "M", "buyer_email": "m@example.ch"}).url
    client.post(url)
    client.post(url)
    first, second = Payment.objects.order_by("pk")
    mail.outbox.clear()
    assert rules.payment_received(first, 28000, "CHF")
    assert rules.payment_received(second, 28000, "CHF")
    to_salon = [m for m in mail.outbox if m.to == ["salon@salon.example"]]
    assert len(to_salon) == 1 and "4 x Cut" in to_salon[0].subject

    voucher = Voucher.objects.create(tenant=tenant, amount=Decimal("50"), buyer_email="v@example.ch",
                                     valid_until=timezone.localdate() + timedelta(days=30), status=Voucher.Status.VOID)
    late = Payment.objects.create(tenant=tenant, voucher=voucher, amount=Decimal("50"), currency="CHF")
    mail.outbox.clear()
    assert rules.payment_received(late, 5000, "CHF")
    assert [m.to for m in mail.outbox] == [["salon@salon.example"]]


# --- 4. Joining the waiting list tells nobody whether an address is on it ----------------------


def test_the_waiting_list_answers_the_same_whatever_is_on_it(client):
    tenant, cut, colour, anna, ben = make_salon()
    day = timezone.localdate() + timedelta(days=3)
    waitlist.confirm(waitlist.join(tenant, [colour], day, name="V", email="victim@example.ch"))

    def join(email, service, when, n):
        return client.post(f"/waitlist/?s={service.pk}&e=any&d={when:%Y-%m-%d}", {
            "s": service.pk, "e": "any", "d": when.isoformat(), "name": "X", "email": email, "phone": "",
        }, REMOTE_ADDR=f"203.0.113.{n}")

    for n in range(waitlist.MAX_PER_NETWORK):
        assert join(f"x{n}@example.ch", cut, day, 7).url == "/waitlist/sent/"
    # An hour later: only the network's daily count is still running.
    client_key = ratelimit._pseudonym(ratelimit.bucket("203.0.113.7"))
    daily = hashlib.sha256(f"key:waitlist-net:{tenant.pk}:{client_key}".encode()).hexdigest()
    assert RateCounter.objects.filter(key=daily).exists()
    RateCounter.objects.exclude(key=daily).delete()
    mail.outbox.clear()
    answers = {
        join("victim@example.ch", colour, day, 7).url,  # waits for exactly this
        join("victim@example.ch", colour, day + timedelta(days=1), 7).url,  # does not
        join("nobody@example.ch", colour, day, 7).url,  # unknown address
    }
    assert answers == {"/waitlist/sent/"}
    assert not mail.outbox and WaitlistEntry.objects.filter(email="nobody@example.ch").count() == 0


# --- 5. Waiting list entries cannot make every cancellation expensive ---------------------------


def test_a_long_waiting_list_does_not_slow_down_cancelling():
    tenant, cut, colour, anna, ben = make_salon()
    start = tomorrow_at(tenant, 0)
    day = timezone.localtime(start, tenant.zone).date()
    Absence.objects.create(employee=ben, starts_at=start, ends_at=start + timedelta(days=1))
    Absence.objects.create(employee=anna, starts_at=start, ends_at=tomorrow_at(tenant, 17))
    long_ones = []
    for n in range(6):
        service = Service.objects.create(tenant=tenant, name=f"Long {n}", duration_minutes=100, price=Decimal("90"))
        anna.services.add(service)
        long_ones.append(service)
    # Services that can never fit the day are refused.
    with pytest.raises(waitlist.WaitlistError):
        waitlist.join(tenant, long_ones, day, name="X", email="x@example.ch")
    kept = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 17), employee=anna, by_staff=True,
                                details=rules.CustomerDetails("K", "k@example.ch"))
    # Many entries, each for a different combination that does not fit the hour that frees up.
    n = 0
    for first in long_ones:
        for second in [None, *long_ones]:
            if second is first:
                continue
            services = [first] if second is None else [first, second]
            waitlist.join(tenant, services, day, employee=anna, name="X", email=f"w{n}@example{n}.ch")
            n += 1
    WaitlistEntry.objects.update(confirmed_at=timezone.now())
    other = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 9) + timedelta(days=1), employee=anna,
                                 by_staff=True, details=rules.CustomerDetails("O", "o@example.ch"))
    with CaptureQueriesContext(connection) as quiet:
        rules.cancel_booking(other, by_salon=True, notify=False)
    with CaptureQueriesContext(connection) as busy:
        rules.cancel_booking(kept, by_salon=True, notify=False)
    assert n == 36
    per_check = (len(busy) - len(quiet)) / waitlist.INLINE_CHECKS
    assert per_check < 20, per_check  # only INLINE_CHECKS combinations, not all 36
    assert WaitlistEntry.objects.filter(notified_at__isnull=False).count() == 0
