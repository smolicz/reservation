"""Service variants (one service, several lengths and prices) and shared rooms or equipment."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from salon import availability
from salon import booking as rules
from salon.models import Booking, Resource, Service, ServiceOption
from tenants.models import Membership
from tests.salon_factories import make_member, make_salon, make_tenant, tomorrow_at

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def iso(dt):
    return timezone.localtime(dt).strftime("%Y-%m-%dT%H:%M")


def facial(tenant, anna):
    service = Service.objects.create(tenant=tenant, name="Facial", duration_minutes=60, price=Decimal("130"))
    short = ServiceOption.objects.create(service=service, name="Deep cleansing", duration_minutes=60, price=Decimal("130"))
    long = ServiceOption.objects.create(service=service, name="With massage", duration_minutes=90, price=Decimal("160"))
    anna.services.add(service)
    return service, short, long


def test_page_shows_variants_with_the_lowest_price_first(client):
    tenant, cut, colour, anna, ben = make_salon()
    service, short, long = facial(tenant, anna)
    page = client.get("/").content.decode()
    assert "Deep cleansing" in page and "With massage" in page
    assert f'value="{service.pk}.{long.pk}"' in page
    assert f'value="{service.pk}"' not in page  # a service with variants is chosen through one of them
    assert "ab CHF 130.–" in page  # the salon page is in the salon's language (German here)


def test_booking_a_variant_uses_its_length_name_and_price(client):
    tenant, cut, colour, anna, ben = make_salon()
    service, short, long = facial(tenant, anna)
    response = client.post("/book/", {
        "s": f"{service.pk}.{long.pk}", "e": "any", "t": iso(tomorrow_at(tenant, 10)),
        "name": "Eva", "email": "eva@example.ch", "phone": "", "accept": "on",
    })
    assert response.status_code == 302
    booking = Booking.objects.get()
    item = booking.items.get()
    assert (item.option, item.name, item.duration_minutes, item.price) == (long, "Facial – With massage", 90, Decimal("160"))
    assert booking.ends_at - booking.starts_at == timedelta(minutes=90) and booking.total == Decimal("160")
    assert "Facial – With massage" in mail.outbox[-1].body


def test_variants_cannot_be_skipped_or_borrowed_from_other_services(client):
    tenant, cut, colour, anna, ben = make_salon()
    service, short, long = facial(tenant, anna)
    other = make_salon(make_tenant(slug="other"))[1]
    foreign = ServiceOption.objects.create(service=other, name="Cheap", duration_minutes=5, price=Decimal("1"))
    for choice in [str(service.pk), f"{cut.pk}.{long.pk}", f"{service.pk}.{foreign.pk}", f"{service.pk}.x", "x.1"]:
        page = client.get("/book/", {"s": choice})
        assert page.context["step"] == "services", choice


def test_moving_keeps_the_booked_length():
    tenant, cut, colour, anna, ben = make_salon()
    service, short, long = facial(tenant, anna)
    booking = rules.create_booking(tenant, [service.with_option(long)], tomorrow_at(tenant, 10), verified=True,
                                   details=rules.CustomerDetails("E", "e@example.ch"))
    # Anna is busy from 15:00, so only an hour is free from 14:00: enough for the plain facial, not this one.
    rules.create_booking(tenant, [cut], tomorrow_at(tenant, 15), employee=anna, by_staff=True,
                         details=rules.CustomerDetails("F", "f@example.ch"))
    with pytest.raises(rules.BookingError):
        rules.reschedule_booking(booking, tomorrow_at(tenant, 14))
    rules.reschedule_booking(booking, tomorrow_at(tenant, 13))
    booking.refresh_from_db()
    assert booking.ends_at - booking.starts_at == timedelta(minutes=90)


def test_shared_equipment_is_used_by_one_booking_at_a_time():
    tenant, cut, colour, anna, ben = make_salon()
    laser = Resource.objects.create(tenant=tenant, name="Diode laser")
    legs = Service.objects.create(tenant=tenant, name="Laser legs", duration_minutes=60, price=Decimal("200"))
    arms = Service.objects.create(tenant=tenant, name="Laser arms", duration_minutes=30, price=Decimal("100"))
    legs.resources.add(laser)
    arms.resources.add(laser)
    for member in (anna, ben):
        member.services.add(legs, arms)
    rules.create_booking(tenant, [legs], tomorrow_at(tenant, 10), employee=anna, verified=True,
                         details=rules.CustomerDetails("A", "a@example.ch"))
    day = timezone.localtime(tomorrow_at(tenant, 10)).date()
    starts = {s.start for s in availability.free_slots(tenant, [arms], day)}
    assert tomorrow_at(tenant, 10) not in starts and tomorrow_at(tenant, 10, 30) not in starts  # Ben is free, the laser is not
    assert tomorrow_at(tenant, 11) in starts and tomorrow_at(tenant, 9, 30) in starts
    # Services without the laser are not affected.
    assert tomorrow_at(tenant, 10) in {s.start for s in availability.free_slots(tenant, [cut], day)}
    # The team cannot double-book it either.
    with pytest.raises(rules.BookingError):
        rules.create_booking(tenant, [arms], tomorrow_at(tenant, 10, 30), employee=ben, by_staff=True,
                             details=rules.CustomerDetails("B", "b@example.ch"))
    laser.capacity = 2
    laser.save()
    rules.create_booking(tenant, [arms], tomorrow_at(tenant, 10, 30), employee=ben, by_staff=True,
                         details=rules.CustomerDetails("B", "b@example.ch"))


def test_team_books_variants_and_cannot_use_other_salons_rooms(client):
    tenant, cut, colour, anna, ben = make_salon()
    service, short, long = facial(tenant, anna)
    other = make_salon(make_tenant(slug="other2"))[0]
    foreign_room = Resource.objects.create(tenant=other, name="Their cabin")
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    when = tomorrow_at(tenant, 11)
    response = client.post("/admin/salon/booking/new/", {
        "name": "Walk-in", "services": [f"{service.pk}.{short.pk}"], "employee": anna.pk,
        "day": when.date().isoformat(), "start": "11:00",
    })
    assert response.status_code == 302
    assert Booking.objects.get().items.get().option == short
    client.post(f"/admin/salon/service/{service.pk}/change/", {
        "name": "Facial", "duration_minutes": 60, "buffer_minutes": 0,
        "preparation_minutes": 0, "standby_minutes": 0, "standby_after_minutes": 0, "workers_needed": 1,
        "price": "130", "online_bookable": "on",
        "is_active": "on", "position": 0, "resources": [foreign_room.pk],
        "options-TOTAL_FORMS": 0, "options-INITIAL_FORMS": 0,
    })
    assert not service.resources.exists()


def test_a_variant_copy_is_never_saved_over_the_service():
    tenant, cut, colour, anna, ben = make_salon()
    service, short, long = facial(tenant, anna)
    with pytest.raises(ValueError):
        service.with_option(long).save()
    service.refresh_from_db()
    assert service.duration_minutes == 60 and service.price == Decimal("130")


def test_every_booking_step_works_with_a_variant(client):
    tenant, cut, colour, anna, ben = make_salon()
    service, short, long = facial(tenant, anna)
    key = f"{service.pk}.{long.pk}"
    assert client.get("/book/", {"s": key}).context["step"] in ("employee", "time")
    page = client.get("/book/", {"s": key, "e": "any"})
    assert page.context["step"] == "time" and page.context["duration"] == 90
    details = client.get("/book/", {"s": key, "e": "any", "t": iso(page.context["slots"][0].start)})
    assert details.context["step"] == "details"
    assert f'value="{key}"' in details.content.decode()
    assert "Facial – With massage" in details.content.decode()
