"""Preparation and standby time, services that need several team members, flexible start times and the gap filter."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.utils import timezone

from salon import availability
from salon import booking as rules
from salon.models import Booking, Service, ServiceOption
from tenants.models import Membership
from tests.salon_factories import make_member, make_salon, tomorrow_at

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def details():
    return rules.CustomerDetails("Eva", "eva@example.ch")


def times(tenant, services, employee=None):
    day = tomorrow_at(tenant, 9).date()
    return [
        timezone.localtime(slot.start, tenant.zone).strftime("%H:%M")
        for slot in availability.free_slots(tenant, services, day, employee)
    ]


def by_team(tenant, services, hour, minute=0, employee=None):
    return rules.create_booking(
        tenant, services, tomorrow_at(tenant, hour, minute), employee=employee, details=details(), by_staff=True,
    )


def short_service(tenant, *members, minutes=30, **extra):
    service = Service.objects.create(tenant=tenant, name=f"Fringe {minutes}", duration_minutes=minutes,
                                     price=Decimal("20"), **extra)
    for member in members:
        member.services.add(service)
    return service


def test_preparation_takes_the_team_member_before_the_start():
    tenant, cut, colour, anna, ben = make_salon()
    cut.preparation_minutes = 15
    cut.save()
    booking = by_team(tenant, [cut], 11, employee=ben)
    assert booking.busy_from == tomorrow_at(tenant, 10, 45) and booking.prep_minutes == 15
    free = times(tenant, [cut], ben)
    assert free[0] == "09:30"  # getting ready from 09:15; the salon opens at 09:00
    assert "10:00" not in free  # would end at 11:00, when Ben prepares the next one from 10:45
    assert "12:00" not in free and "12:30" in free
    assert availability.conflicts(tenant, ben, tomorrow_at(tenant, 10), availability.shape([cut]))


def test_standby_time_is_booked_for_others_only_when_the_salon_allows_it():
    tenant, cut, colour, anna, ben = make_salon()
    colour.standby_minutes, colour.standby_after_minutes = 30, 30
    colour.save()
    fringe = short_service(tenant, anna)
    colouring = by_team(tenant, [colour], 10, employee=anna)
    assert colouring.standby == [[30, 60]]
    assert "10:30" not in times(tenant, [fringe], anna)

    tenant.consider_standby = True
    tenant.save()
    assert "10:30" in times(tenant, [fringe], anna)
    assert "10:00" not in times(tenant, [fringe], anna) and "11:00" not in times(tenant, [fringe], anna)
    assert not availability.conflicts(tenant, anna, tomorrow_at(tenant, 10, 30), availability.shape([fringe]))
    online = rules.create_booking(tenant, [fringe], tomorrow_at(tenant, 10, 30), employee=anna, details=details())
    assert online.employee == anna
    assert "10:30" not in times(tenant, [fringe], anna)  # the standby time is used now
    # The cut does not fit into the 30 minutes.
    assert "10:30" not in times(tenant, [cut], anna)


def test_a_new_booking_s_standby_time_can_hold_an_existing_one():
    tenant, cut, colour, anna, ben = make_salon(consider_standby=True)
    colour.standby_minutes, colour.standby_after_minutes = 30, 30
    colour.save()
    fringe = short_service(tenant, anna)
    by_team(tenant, [fringe], 10, 30, employee=anna)
    assert "10:00" in times(tenant, [colour], anna)  # Anna does the fringe while the colour takes


def test_a_variant_can_have_its_own_standby_time():
    tenant, cut, colour, anna, ben = make_salon()
    colour.standby_minutes, colour.standby_after_minutes = 30, 30
    colour.save()
    quick = ServiceOption.objects.create(service=colour, name="Quick", duration_minutes=60, price=Decimal("90"),
                                         standby_minutes=0)
    long = ServiceOption.objects.create(service=colour, name="Long", duration_minutes=120, price=Decimal("150"))
    assert availability.shape([colour.with_option(quick)]).standby == ()
    assert availability.shape([colour.with_option(long)]).standby == ((30, 60),)


def test_standby_time_must_lie_within_the_service():
    tenant, cut, *_ = make_salon()
    cut.standby_minutes, cut.standby_after_minutes = 30, 45
    with pytest.raises(ValidationError):
        cut.full_clean()


def test_a_service_for_two_takes_both_team_members():
    tenant, cut, colour, anna, ben = make_salon()
    massage = short_service(tenant, anna, ben, minutes=60, workers_needed=2)
    booking = rules.create_booking(tenant, [massage], tomorrow_at(tenant, 10), details=details(), verified=True)
    assert booking.employee == anna and list(booking.helpers.all()) == [ben]
    assert "10:00" not in times(tenant, [cut], ben)
    assert "10:00" not in times(tenant, [massage])

    by_team(tenant, [cut], 14, employee=ben)
    assert "14:00" not in times(tenant, [massage])  # Anna alone is not enough
    assert "14:00" in times(tenant, [cut], anna)

    rules.cancel_booking(booking, by_salon=True)
    assert "10:00" in times(tenant, [cut], ben)


def test_the_team_books_a_service_for_two_only_when_two_are_free():
    tenant, cut, colour, anna, ben = make_salon()
    massage = short_service(tenant, anna, ben, minutes=60, workers_needed=2)
    by_team(tenant, [cut], 14, employee=ben)
    with pytest.raises(rules.BookingError) as refused:
        by_team(tenant, [massage], 14, employee=anna)
    assert refused.value.code == rules.SLOT_TAKEN
    booking = by_team(tenant, [massage], 16, employee=anna)
    assert list(booking.helpers.all()) == [ben]


def test_moving_a_booking_for_two_takes_the_helper_along():
    tenant, cut, colour, anna, ben = make_salon()
    massage = short_service(tenant, anna, ben, minutes=60, workers_needed=2)
    booking = rules.create_booking(tenant, [massage], tomorrow_at(tenant, 10), details=details(), verified=True)
    rules.reschedule_booking(booking, tomorrow_at(tenant, 15))
    booking.refresh_from_db()
    assert list(booking.helpers.all()) == [ben]
    assert "10:00" in times(tenant, [cut], ben) and "15:00" not in times(tenant, [cut], ben)


def test_a_lapsed_hold_is_lost_when_its_helper_was_booked_meanwhile():
    tenant, cut, colour, anna, ben = make_salon()
    massage = short_service(tenant, anna, ben, minutes=60, workers_needed=2)
    held = rules.create_booking(tenant, [massage], tomorrow_at(tenant, 10), details=details())
    assert held.status == Booking.Status.PENDING
    with pytest.raises(rules.BookingError):
        by_team(tenant, [cut], 10, employee=ben)  # Ben is held for the massage
    Booking.objects.filter(pk=held.pk).update(hold_until=timezone.now() - timedelta(minutes=1))
    by_team(tenant, [cut], 10, employee=ben)
    assert rules.confirm_booking(held) == "expired"


def test_flexible_start_times_follow_the_bookings():
    tenant, cut, colour, anna, ben = make_salon()
    fringe = short_service(tenant, ben, minutes=20)
    by_team(tenant, [fringe], 10, employee=ben)  # until 10:20
    by_team(tenant, [fringe], 12, 10, employee=ben)  # from 12:10
    plain = times(tenant, [cut], ben)
    assert "10:20" not in plain and "10:30" in plain and "11:10" not in plain

    tenant.flexible_slots = True
    tenant.save()
    flexible = times(tenant, [cut], ben)
    assert "10:20" in flexible  # right after the first one
    assert "11:10" in flexible  # ends right when the next one begins
    booking = rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10, 20), employee=ben, details=details())
    assert booking.starts_at == tomorrow_at(tenant, 10, 20)


def test_the_gap_filter_hides_times_that_leave_too_short_a_gap():
    tenant, cut, colour, anna, ben = make_salon(slot_minutes=15)
    short_service(tenant, ben, minutes=30)  # the shortest service: 30 minutes
    by_team(tenant, [cut], 10, employee=ben)  # 10:00–11:00
    assert "11:15" in times(tenant, [cut], ben)

    tenant.gap_filter = "no_short_gaps"
    tenant.save()
    free = times(tenant, [cut], ben)
    assert "11:15" not in free and "11:00" in free and "11:30" in free
    assert "09:00" in free and "08:45" not in free
    assert "09:15" not in free  # 09:00–09:15 would be left over


def test_the_start_and_its_preparation_move_together():
    tenant, cut, colour, anna, ben = make_salon()
    cut.preparation_minutes = 10
    cut.save()
    booking = by_team(tenant, [cut], 11, employee=ben)
    booking.starts_at = tomorrow_at(tenant, 15)
    booking.save(update_fields=["starts_at"])
    booking.refresh_from_db()
    assert booking.busy_from == tomorrow_at(tenant, 14, 50)


def test_the_calendar_shows_the_helper_and_the_back_office_the_settings(client):
    tenant, cut, colour, anna, ben = make_salon()
    massage = short_service(tenant, anna, ben, minutes=60, workers_needed=2)
    booking = by_team(tenant, [massage], 10, employee=anna)
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    page = client.get("/admin/salon/booking/calendar/", {"date": tomorrow_at(tenant, 10).date().isoformat()})
    columns = {col["employee"].pk: col["items"] for col in page.context["columns"]}
    assert [i["helping"] for i in columns[ben.pk] if i.get("booking")] == [True]
    assert [i["helping"] for i in columns[anna.pk] if i.get("booking")] == [False]
    change = client.get(f"/admin/salon/booking/{booking.pk}/change/").content.decode()
    assert "Ben" in change
    service_page = client.get(f"/admin/salon/service/{cut.pk}/change/").content.decode()
    for field in ("preparation_minutes", "standby_minutes", "standby_after_minutes", "workers_needed"):
        assert f'name="{field}"' in service_page


def test_the_customer_sees_everyone_who_does_the_service(client):
    tenant, cut, colour, anna, ben = make_salon()
    massage = short_service(tenant, anna, ben, minutes=60, workers_needed=2)
    booking = rules.create_booking(tenant, [massage], tomorrow_at(tenant, 10), details=details(), verified=True)
    page = client.get(f"/b/{booking.token}/")
    assert page.status_code == 200
    assert "Anna, Ben" in page.content.decode()
    assert any("Anna, Ben" in m.body for m in mail.outbox)  # the confirmation email


def test_helpers_are_told_about_their_bookings():
    tenant, cut, colour, anna, ben = make_salon()
    ben.email = "ben@salon.example"
    ben.save()
    massage = short_service(tenant, anna, ben, minutes=60, workers_needed=2)
    rules.create_booking(tenant, [massage], tomorrow_at(tenant, 10), details=details(), verified=True)
    told = {address for m in mail.outbox for address in m.to}
    assert {"anna@salon.example", "ben@salon.example"} <= told


def test_the_waiting_list_counts_preparation_and_team_members():
    from salon import waitlist

    tenant, cut, colour, anna, ben = make_salon()
    day = tomorrow_at(tenant, 9).date()
    assert waitlist.fits_the_day(tenant, [cut], day)
    cut.preparation_minutes = 240
    cut.duration_minutes = 301
    cut.save()
    assert not waitlist.fits_the_day(tenant, [cut], day)  # over 9 hours: the salon is open 09:00–18:00
    pair = short_service(tenant, anna, ben, minutes=60, workers_needed=2)
    assert waitlist.fits_the_day(tenant, [pair], day)
    trio = short_service(tenant, anna, ben, minutes=60, workers_needed=3)
    assert not waitlist.fits_the_day(tenant, [trio], day)
