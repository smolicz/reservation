"""Prices at certain times, a team member's own length and price, weekdays and prepayment per service."""
from datetime import time, timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from salon import availability, pricing, waitlist
from salon import booking as rules
from salon.models import Booking, MemberService, PriceRule, ServiceOption
from tenants.models import Membership
from tests.salon_factories import make_member, make_salon, tomorrow_at

pytestmark = pytest.mark.django_db
EVERY_DAY = "0123456"


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def iso(dt):
    return timezone.localtime(dt).isoformat(timespec="minutes")


def details():
    return rules.CustomerDetails("Eva", "eva@example.ch")


def test_quiet_hours_cost_less_and_the_slots_say_so(client):
    tenant, cut, *_ = make_salon()
    PriceRule.objects.create(service=cut, weekdays=EVERY_DAY, starts=time(9), ends=time(12), percent=-20)
    morning = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=details())
    afternoon = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 14), details=details())
    assert morning.total == Decimal("64.00") and morning.items.get().price == Decimal("64.00")
    assert afternoon.total == Decimal("80")

    day = tomorrow_at(tenant, 10).date()
    page = client.get("/book/", {"s": cut.pk, "e": "any", "d": day.isoformat()}).content.decode()
    assert "CHF 64.–" in page  # morning slots show their price
    assert "09:00–12:00: -20 %" in client.get("/").content.decode()  # the rule is on the salon page


def test_prices_round_to_five_centimes():
    tenant, cut, *_ = make_salon()
    PriceRule.objects.create(service=cut, weekdays=EVERY_DAY, starts=time(9), ends=time(12), percent=-17)
    [priced] = pricing.at_time([cut], tomorrow_at(tenant, 10), tenant.zone)
    assert priced.price == Decimal("66.40")  # 66.40 exactly
    PriceRule.objects.update(percent=-13)
    [priced] = pricing.at_time([cut], tomorrow_at(tenant, 10), tenant.zone)
    assert priced.price == Decimal("69.60")


def test_a_team_member_takes_their_own_time_and_price(client):
    tenant, cut, _colour, anna, ben = make_salon()
    MemberService.objects.create(employee=ben, service=cut, duration_minutes=90, price=Decimal("70"))
    start = tomorrow_at(tenant, 10)
    with_ben = rules.create_booking(tenant, [cut], start, employee=ben, details=details())
    assert with_ben.total == Decimal("70") and with_ben.ends_at - with_ben.starts_at == timedelta(minutes=90)
    with_anna = rules.create_booking(tenant, [cut], start, employee=anna, details=details())
    assert with_anna.total == Decimal("80") and with_anna.ends_at - with_anna.starts_at == timedelta(minutes=60)

    # Ben's last start of the day leaves room for his 90 minutes (closing at 18:00).
    day = start.date()
    ben_slots = availability.free_slots(tenant, [cut], day, ben)
    anna_slots = availability.free_slots(tenant, [cut], day, anna)
    assert timezone.localtime(ben_slots[-1].start).time() == time(16, 30)
    assert timezone.localtime(anna_slots[-1].start).time() == time(17, 0)
    # Ben's 10:00 booking blocks him until 11:30.
    assert not any(timezone.localtime(s.start).time() in (time(10, 30), time(11, 0)) for s in ben_slots)

    page = client.get("/book/", {"s": cut.pk, "lang": "en"}).content.decode()
    def row(name):
        rest = page[page.index(f">{name}"):]
        return rest[:rest.index("</li>")]

    assert "1 h 30 min" in row("Ben") and "CHF 70.–" in row("Ben")  # Ben's own length and price on the team step
    assert "1 h 30 min" not in row("Anna")


def test_a_setting_for_a_variant_wins_over_the_one_for_the_service():
    tenant, cut, _colour, _anna, ben = make_salon()
    short = ServiceOption.objects.create(service=cut, name="Short", duration_minutes=30, price=Decimal("50"))
    MemberService.objects.create(employee=ben, service=cut, price=Decimal("100"))
    MemberService.objects.create(employee=ben, service=cut, option=short, duration_minutes=45)
    [general] = pricing.for_member([cut], ben)
    [variant] = pricing.for_member([cut.with_option(short)], ben)
    assert (general.price, general.duration_minutes) == (Decimal("100"), 60)
    assert (variant.price, variant.duration_minutes) == (Decimal("50"), 45)
    with pytest.raises(ValueError):
        general.save()  # an adjusted copy is never saved over the service


def test_moving_a_booking_keeps_its_length_and_price():
    tenant, cut, _colour, _anna, ben = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), employee=ben, details=details(), verified=True)
    MemberService.objects.create(employee=ben, service=cut, duration_minutes=120, price=Decimal("200"))
    rules.reschedule_booking(booking, tomorrow_at(tenant, 14))
    booking.refresh_from_db()
    assert booking.ends_at - booking.starts_at == timedelta(minutes=60) and booking.total == Decimal("80")


def test_a_service_bookable_on_some_weekdays_only(client):
    tenant, cut, *_ = make_salon()
    start = tomorrow_at(tenant, 10)
    weekday = start.weekday()
    cut.weekdays = "".join(d for d in EVERY_DAY if d != str(weekday))
    cut.save()
    assert availability.free_slots(tenant, [cut], start.date()) == []
    assert availability.free_slots(tenant, [cut], start.date() + timedelta(days=1))
    assert not waitlist.fits_the_day(tenant, [cut], start.date())
    with pytest.raises(rules.BookingError):
        rules.create_booking(tenant, [cut], start, details=details())
    # The team may still book it on that day.
    staff = rules.create_booking(tenant, [cut], start, employee=cut.employees.first(), by_staff=True, details=details())
    assert staff.status == Booking.Status.CONFIRMED
    assert "Bookable online on" in client.get("/?lang=en").content.decode()


@override_settings(PAYMENT_BACKEND="tests.test_abuse_cases.FakeCheckout")
def test_a_service_can_require_payment_in_advance():
    tenant, cut, colour, *_ = make_salon()
    colour.require_prepayment = True
    colour.save()
    plain = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), details=details())
    paid = rules.create_booking(tenant, [colour], tomorrow_at(tenant, 12), details=details())
    assert plain.payment == Booking.Payment.AT_SALON
    assert paid.payment == Booking.Payment.OPEN


def test_the_back_office_sets_times_prices_and_weekdays(client):
    tenant, cut, colour, anna, ben = make_salon()
    other_variant = ServiceOption.objects.create(service=colour, name="Long", duration_minutes=120, price=Decimal("200"))
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    form = {
        "name": cut.name, "duration_minutes": 60, "buffer_minutes": 0,
        "preparation_minutes": 0, "standby_minutes": 0, "standby_after_minutes": 0, "workers_needed": 1,
        "price": "80", "online_bookable": "on",
        "is_active": "on", "position": 0, "weekdays": ["0", "1", "2", "3", "4"],
        "options-TOTAL_FORMS": 0, "options-INITIAL_FORMS": 0,
        "price_rules-TOTAL_FORMS": 1, "price_rules-INITIAL_FORMS": 0,
        "price_rules-0-weekdays": ["0", "1"], "price_rules-0-starts": "09:00", "price_rules-0-ends": "11:00",
        "price_rules-0-percent": "-10",
        "member_settings-TOTAL_FORMS": 1, "member_settings-INITIAL_FORMS": 0,
        "member_settings-0-employee": ben.pk, "member_settings-0-duration_minutes": "75",
    }
    assert client.get(f"/admin/salon/service/{cut.pk}/change/").status_code == 200
    r = client.post(f"/admin/salon/service/{cut.pk}/change/", form)
    assert r.status_code == 302, r.content.decode()[:3000]
    cut.refresh_from_db()
    assert cut.weekdays == "01234"
    assert PriceRule.objects.get().weekdays == "01" and MemberService.objects.get().duration_minutes == 75

    # A variant of another service is refused.
    form.update({"member_settings-0-option": other_variant.pk, "member_settings-0-employee": anna.pk,
                 "price_rules-TOTAL_FORMS": 0})
    r = client.post(f"/admin/salon/service/{cut.pk}/change/", form)
    assert r.status_code == 200 and MemberService.objects.count() == 1
