"""A team member per service: team members take turns, each busy only for their own services."""
from decimal import Decimal

import pytest
from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from salon import availability, reports
from salon import booking as rules
from salon.models import Absence, Booking, Employee, MemberService, Service
from tenants.models import Membership
from tests.salon_factories import make_member, make_salon, tomorrow_at

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def iso(dt):
    return timezone.localtime(dt).strftime("%Y-%m-%dT%H:%M")


def salon_with_nails():
    """Anna cuts and colours, Ben cuts, Cleo only does manicures: nobody does a cut and a manicure."""
    tenant, cut, colour, anna, ben = make_salon()
    manicure = Service.objects.create(tenant=tenant, name="Manicure", duration_minutes=45, price=Decimal("70"))
    cleo = Employee.objects.create(tenant=tenant, name="Cleo")
    cleo.services.set([manicure])
    return tenant, cut, colour, manicure, anna, ben, cleo


def book(client, query, start):
    return client.post(f"/book/?{query}", {
        **{k: v for k, v in query_items(query)}, "t": iso(start),
        "name": "Eva", "email": "eva@example.ch", "phone": "", "accept": "on",
    })


def query_items(query):
    from urllib.parse import parse_qs
    return {k: v for k, v in parse_qs(query).items()}.items()


def test_when_nobody_does_all_the_services_team_members_take_turns(client):
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    page = client.get("/book/", {"s": [cut.pk, manicure.pk]}, HTTP_ACCEPT_LANGUAGE="en")
    assert page.context["step"] == "employee" and not page.context["team"]
    html = page.content.decode()
    assert "Nobody in the team does all these services" in html and "Choose a team member for each service" in html
    assert f'<option value="{cleo.pk}">Cleo · 45 min' in html and f'<option value="{ben.pk}">Ben · 1 h' in html
    page = client.get("/book/", {"s": [cut.pk, manicure.pk], "e": "any", "d": tomorrow_at(tenant, 10).date().isoformat()})
    slot = next(s for s in page.context["slots"] if s.start == tomorrow_at(tenant, 10))
    assert slot.employee in (anna, ben)
    response = book(client, f"s={cut.pk}&s={manicure.pk}&e=any", tomorrow_at(tenant, 10))
    assert response.status_code == 302
    booking = Booking.objects.get()
    assert booking.split and booking.ends_at == tomorrow_at(tenant, 11, 45)
    first, second = booking.items.order_by("position")
    assert first.employee in (anna, ben) and second.employee == cleo
    assert (second.busy_from, second.blocked_until) == (tomorrow_at(tenant, 11), tomorrow_at(tenant, 11, 45))
    assert list(booking.helpers.all()) == [cleo]
    assert "Manicure (Cleo)" in mail.outbox[-1].body


def test_each_team_member_is_busy_only_for_their_own_turn():
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    details = rules.CustomerDetails("Eva", "eva@example.ch")
    rules.create_booking(tenant, [cut, manicure], tomorrow_at(tenant, 10), members=[ben, cleo], details=details,
                         verified=True)
    # Cleo is free while Ben cuts, and Ben is free while Cleo does the manicure.
    rules.create_booking(tenant, [manicure], tomorrow_at(tenant, 10), employee=cleo, details=details, verified=True)
    rules.create_booking(tenant, [cut], tomorrow_at(tenant, 11), employee=ben, details=details, verified=True)
    with pytest.raises(rules.BookingError):
        rules.create_booking(tenant, [manicure], tomorrow_at(tenant, 11), employee=cleo, details=details, verified=True)
    with pytest.raises(rules.BookingError):
        rules.create_booking(tenant, [cut], tomorrow_at(tenant, 10), employee=ben, details=details, verified=True)


def test_the_customer_may_choose_a_team_member_for_each_service(client):
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    MemberService.objects.create(employee=ben, service=cut, price=Decimal("60"))
    page = client.get("/book/", {"s": [cut.pk, colour.pk]}, HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert "Or choose a team member for each service" in page and "prices may vary by team member" in page
    query = f"s={cut.pk}&s={colour.pk}&m={ben.pk}&m={anna.pk}&e=any"
    page = client.get(f"/book/?{query}", HTTP_ACCEPT_LANGUAGE="en")
    assert page.context["step"] == "time"
    assert "Free times with: Haircut – Ben; Colour – Anna." in page.content.decode()
    page = client.get(f"/book/?{query}&t={iso(tomorrow_at(tenant, 10))}", HTTP_ACCEPT_LANGUAGE="en")
    assert page.context["total"] == Decimal("180")  # Ben's own price for the cut
    assert "Haircut <span class=\"muted\">· Ben ·" in page.content.decode()
    assert book(client, query, tomorrow_at(tenant, 10)).status_code == 302
    booking = Booking.objects.get()
    items = list(booking.items.order_by("position"))
    assert [(i.employee, i.price) for i in items] == [(ben, Decimal("60")), (anna, Decimal("120"))]
    # Colour has 30 minutes of clean-up after it: Anna is busy until 13:00, the customer leaves at 12:30.
    assert (items[1].busy_from, items[1].blocked_until) == (tomorrow_at(tenant, 11), tomorrow_at(tenant, 13))
    assert booking.ends_at == tomorrow_at(tenant, 12, 30) and booking.blocked_until == tomorrow_at(tenant, 13)
    assert booking.total == Decimal("180")


def test_team_members_must_offer_the_service_they_are_chosen_for(client):
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    for members in ([ben.pk, ben.pk], [anna.pk], [anna.pk, anna.pk, anna.pk], ["x", anna.pk], [cleo.pk, anna.pk]):
        page = client.get("/book/", {"s": [cut.pk, colour.pk], "m": members})
        assert page.context["step"] == "employee", members
    assert availability.free_slots(tenant, [cut, colour], tomorrow_at(tenant, 10).date(), members=[ben, ben]) == []


def test_the_same_team_member_for_services_in_a_row_makes_one_turn():
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    booking = rules.create_booking(tenant, [cut, colour], tomorrow_at(tenant, 10), members=[anna, anna],
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"), verified=True)
    first, second = booking.items.order_by("position")
    assert booking.split and first.employee == second.employee == anna
    assert (first.busy_from, first.blocked_until) == (second.busy_from, second.blocked_until)
    assert (first.busy_from, first.blocked_until) == (tomorrow_at(tenant, 10), tomorrow_at(tenant, 13))
    assert len(availability.booked_turns(booking)) == 1


def test_moving_keeps_the_team_members_and_their_turns():
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    details = rules.CustomerDetails("Eva", "eva@example.ch")
    booking = rules.create_booking(tenant, [cut, manicure], tomorrow_at(tenant, 10), members=[ben, cleo],
                                   details=details, verified=True)
    rules.reschedule_booking(booking, tomorrow_at(tenant, 14))
    booking.refresh_from_db()
    first, second = booking.items.order_by("position")
    assert (first.employee, second.employee, booking.employee) == (ben, cleo, ben)
    assert (second.busy_from, second.blocked_until) == (tomorrow_at(tenant, 15), tomorrow_at(tenant, 15, 45))
    assert booking.ends_at == tomorrow_at(tenant, 15, 45)
    # Cleo is away at 16:45, so the manicure cannot come then.
    Absence.objects.create(employee=cleo, starts_at=tomorrow_at(tenant, 16, 45), ends_at=tomorrow_at(tenant, 18))
    with pytest.raises(rules.BookingError):
        rules.reschedule_booking(booking, tomorrow_at(tenant, 16))
    with pytest.raises(rules.BookingError):
        rules.reschedule_booking(booking, tomorrow_at(tenant, 16), by_salon=True)
    rules.reschedule_booking(booking, tomorrow_at(tenant, 9), by_salon=True)
    booking.refresh_from_db()
    assert booking.items.order_by("position")[1].busy_from == tomorrow_at(tenant, 10)


def test_a_lapsed_hold_cannot_take_back_a_turn_that_is_gone():
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    booking = rules.create_booking(tenant, [cut, manicure], tomorrow_at(tenant, 10), members=[ben, cleo],
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"), verified=True)
    assert rules._hold_problem(booking, timezone.now()) is None
    Absence.objects.create(employee=cleo, starts_at=tomorrow_at(tenant, 11, 30), ends_at=tomorrow_at(tenant, 12))
    assert rules._hold_problem(booking, timezone.now()) == rules.SLOT_TAKEN


def test_the_team_sees_each_turn_and_cannot_hand_the_booking_to_one_member(client):
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    booking = rules.create_booking(tenant, [cut, manicure], tomorrow_at(tenant, 10), members=[ben, cleo],
                                   details=rules.CustomerDetails("Eva", "eva@example.ch"), verified=True)
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    page = client.get("/admin/salon/booking/calendar/", {"date": tomorrow_at(tenant, 10).date().isoformat()})
    html = page.content.decode()
    assert "10:00–11:00 Eva" in html and "11:00–11:45 Eva" in html
    response = client.post(f"/admin/salon/booking/{booking.pk}/change/", {
        "employee": anna.pk, "starts_at_0": tomorrow_at(tenant, 10).date().isoformat(), "starts_at_1": "10:00",
        "status": booking.status, "payment": booking.payment, "staff_note": "",
    }, HTTP_ACCEPT_LANGUAGE="en")
    assert response.status_code == 200 and "Only the time can be changed here" in response.content.decode()
    booking.refresh_from_db()
    assert booking.employee == ben
    Booking.objects.filter(pk=booking.pk).update(status=Booking.Status.COMPLETED)
    report = dict(reports.yearly(tenant, booking.starts_at.year)["employees"])
    assert report == {"Ben": {"bookings": 1, "revenue": Decimal("80")}, "Cleo": {"bookings": 1, "revenue": Decimal("70")}}


def test_services_needing_two_people_are_not_shared_out():
    tenant, cut, colour, manicure, anna, ben, cleo = salon_with_nails()
    Service.objects.filter(pk=manicure.pk).update(workers_needed=2)
    manicure.refresh_from_db()
    day = tomorrow_at(tenant, 10).date()
    assert availability.free_slots(tenant, [cut, manicure], day) == []
    assert availability.free_slots(tenant, [cut], day, members=[None]) != []
