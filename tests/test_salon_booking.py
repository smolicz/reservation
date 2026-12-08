from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.utils import timezone

from salon import availability
from salon import booking as rules
from salon.models import Absence, Booking, Closure, PromoCode, Voucher, WorkingHours
from tests.salon_factories import make_customer, make_salon, tomorrow_at

pytestmark = pytest.mark.django_db


def details(email="eva@example.ch"):
    return rules.CustomerDetails(name="Eva Muster", email=email, phone="079 123 45 67")


def test_slots_follow_opening_hours_and_duration():
    tenant, cut, colour, anna, ben = make_salon()
    day = tomorrow_at(tenant, 0).date()
    slots = availability.free_slots(tenant, [cut], day)
    starts = [s.start.strftime("%H:%M") for s in slots]
    assert starts[0] == "09:00"
    assert starts[-1] == "17:00"  # 60 minutes must fit before 18:00
    # Colour (90) plus its 30 minute break must fit too, and only Anna does colour.
    colour_slots = availability.free_slots(tenant, [colour], day)
    assert colour_slots[-1].start.strftime("%H:%M") == "16:00"
    assert {s.employee for s in colour_slots} == {anna}


def test_booking_blocks_the_time_including_the_break():
    tenant, cut, colour, anna, ben = make_salon()
    start = tomorrow_at(tenant, 10)
    rules.create_booking(tenant, [colour], start, details=details(), verified=True)
    day = start.date()
    anna_slots = [s.start.strftime("%H:%M") for s in availability.free_slots(tenant, [cut], day, anna)]
    assert anna_slots[:2] == ["09:00", "12:00"]


def test_any_employee_gets_the_free_one_and_double_booking_is_refused():
    tenant, cut, colour, anna, ben = make_salon()
    start = tomorrow_at(tenant, 11)
    first = rules.create_booking(tenant, [cut], start, details=details("a@example.ch"), verified=True)
    second = rules.create_booking(tenant, [cut], start, details=details("b@example.ch"), verified=True)
    assert {first.employee, second.employee} == {anna, ben}
    with pytest.raises(rules.BookingError) as exc:
        rules.create_booking(tenant, [cut], start, details=details("c@example.ch"), verified=True)
    assert exc.value.code == rules.SLOT_TAKEN


def test_absence_closure_and_working_hours_remove_slots():
    tenant, cut, colour, anna, ben = make_salon()
    start = tomorrow_at(tenant, 9)
    day = start.date()
    Absence.objects.create(employee=anna, starts_at=start, ends_at=start + timedelta(hours=3))
    WorkingHours.objects.create(employee=ben, weekday=day.weekday(), start=start.time().replace(hour=14), end=start.time().replace(hour=18))
    slots = availability.free_slots(tenant, [cut], day)
    assert slots[0].start.strftime("%H:%M") == "12:00"
    assert all(s.employee == anna for s in slots if s.start.hour < 14)
    Closure.objects.create(tenant=tenant, start_date=day, end_date=day, reason="Holiday")
    assert availability.free_slots(tenant, [cut], day) == []


def test_minimum_notice_and_booking_window():
    tenant, cut, *_ = make_salon(min_notice_minutes=60 * 48, max_advance_days=3)
    assert availability.free_slots(tenant, [cut], timezone.localdate() + timedelta(days=1)) == []
    far = timezone.localdate() + timedelta(days=10)
    assert availability.free_slots(tenant, [cut], far) == []


def test_guest_booking_waits_for_email_confirmation():
    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 9), details=details())
    assert booking.status == Booking.Status.PENDING and booking.hold_until
    assert "confirm" in mail.outbox[-1].subject.lower() or "bestätig" in mail.outbox[-1].subject.lower()
    assert rules.confirm_booking(booking) == "confirmed"
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CONFIRMED
    assert rules.confirm_booking(booking) == "already"


def test_expired_hold_is_lost_when_someone_else_took_the_time():
    tenant, cut, colour, anna, ben = make_salon()
    start = tomorrow_at(tenant, 9)
    pending = rules.create_booking(tenant, [cut], start, employee=anna, details=details())
    Booking.objects.filter(pk=pending.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    rules.create_booking(tenant, [cut], start, employee=anna, details=details("x@example.ch"), verified=True)
    assert rules.confirm_booking(pending) == "expired"
    pending.refresh_from_db()
    assert pending.status == Booking.Status.CANCELLED


def test_customer_cancels_before_the_deadline_only():
    tenant, cut, *_ = make_salon(cancel_hours=24)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 17), details=details(), verified=True)
    now = booking.starts_at - timedelta(hours=23)
    with pytest.raises(rules.BookingError):
        rules.cancel_booking(booking, now=now)
    rules.cancel_booking(booking, now=booking.starts_at - timedelta(hours=25))
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED


def test_reschedule_moves_the_booking_and_frees_the_old_time():
    tenant, cut, colour, anna, ben = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 9), employee=anna, details=details(), verified=True)
    rules.reschedule_booking(booking, tomorrow_at(tenant, 15), employee=anna)
    booking.refresh_from_db()
    assert booking.starts_at == tomorrow_at(tenant, 15)
    assert "09:00" in [s.start.strftime("%H:%M") for s in availability.free_slots(tenant, [cut], booking.starts_at.date(), anna)]


def test_promo_code_and_voucher_reduce_the_price_and_voucher_returns_on_cancel():
    tenant, cut, *_ = make_salon()
    PromoCode.objects.create(tenant=tenant, code="SUMMER", percent_off=10)
    voucher = Voucher.objects.create(
        tenant=tenant, amount=Decimal("50"), balance=Decimal("50"), status=Voucher.Status.ACTIVE,
        valid_until=timezone.localdate() + timedelta(days=30),
    )
    booking = rules.create_booking(
        tenant, [cut], tomorrow_at(tenant, 9), details=details(), verified=True,
        promo_code="summer", voucher_code=voucher.code.replace("-", "").lower(),
    )
    assert booking.discount == Decimal("8.00")
    assert booking.voucher_amount == Decimal("50")
    assert booking.amount_due == Decimal("22.00")
    voucher.refresh_from_db()
    assert voucher.balance == 0
    rules.cancel_booking(booking, by_salon=True)
    voucher.refresh_from_db()
    assert voucher.balance == Decimal("50")


def test_invalid_codes_are_refused():
    tenant, cut, *_ = make_salon()
    PromoCode.objects.create(tenant=tenant, code="OLD", amount_off=Decimal("5"), is_active=False)
    for kwargs in ({"promo_code": "OLD"}, {"promo_code": "NOPE"}, {"voucher_code": "AAAA-BBBB-CCCC-DDDD"}):
        with pytest.raises(rules.BookingError):
            rules.create_booking(tenant, [cut], tomorrow_at(tenant, 9), details=details(), verified=True, **kwargs)
    assert not Booking.objects.exists()


def test_staff_booking_may_be_outside_hours_but_never_overlap():
    tenant, cut, colour, anna, ben = make_salon()
    customer = make_customer(tenant)
    late = tomorrow_at(tenant, 19)
    b = rules.create_booking(tenant, [cut], late, employee=anna, customer=customer, by_staff=True)
    assert b.status == Booking.Status.CONFIRMED
    with pytest.raises(rules.BookingError):
        rules.create_booking(tenant, [cut], late + timedelta(minutes=30), employee=anna, customer=customer, by_staff=True)


def test_reminders_and_review_requests_are_sent_once():
    tenant, cut, *_ = make_salon(reminder_hours=96)
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 9), details=details(), verified=True)
    mail.outbox.clear()
    assert rules.send_reminders() == 1
    assert rules.send_reminders() == 0
    assert len(mail.outbox) == 1
    # The team has a day to mark a no-show before the visit counts and a review is asked for.
    assert rules.finish_past_bookings(now=booking.ends_at + timedelta(hours=2)) == 0
    after = booking.ends_at + rules.VISIT_GRACE
    assert rules.finish_past_bookings(now=after) == 1
    booking.refresh_from_db()
    assert booking.status == Booking.Status.COMPLETED
    assert "/review/" in mail.outbox[-1].body


def test_stale_unconfirmed_bookings_are_dropped():
    tenant, cut, *_ = make_salon()
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 9), details=details())
    rules.finish_past_bookings(now=booking.hold_until + timedelta(days=2))
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED
