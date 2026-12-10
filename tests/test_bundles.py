"""Bundles: several services booked together at one price, with options (as "Manicure & Pedicure")."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.utils import timezone

from salon import availability, pricing, waitlist
from salon import booking as rules
from salon.models import (
    Booking, Bundle, BundleOption, BundlePart, MemberService, PriceRule, Service, ServiceOption,
)
from tenants.models import Membership
from tests.salon_factories import make_member, make_salon, make_tenant, tomorrow_at

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def iso(dt):
    return timezone.localtime(dt).strftime("%Y-%m-%dT%H:%M")


def nails(tenant, anna):
    """Manicure 45 min CHF 70, Pedicure (plain 45 min CHF 80 / with polish 75 min CHF 100), and the bundle."""
    manicure = Service.objects.create(tenant=tenant, name="Manicure", duration_minutes=45, price=Decimal("70"))
    pedicure = Service.objects.create(tenant=tenant, name="Pedicure", duration_minutes=45, price=Decimal("80"))
    plain = ServiceOption.objects.create(service=pedicure, name="plain", duration_minutes=45, price=Decimal("80"))
    polish = ServiceOption.objects.create(service=pedicure, name="with polish", duration_minutes=75, price=Decimal("100"))
    anna.services.add(manicure, pedicure)
    bundle = Bundle.objects.create(tenant=tenant, name="Manicure & Pedicure")
    without = BundleOption.objects.create(bundle=bundle, name="without polish", price=Decimal("135"))
    BundlePart.objects.create(option=without, service=manicure, position=0)
    BundlePart.objects.create(option=without, service=pedicure, service_option=plain, position=1)
    with_polish = BundleOption.objects.create(bundle=bundle, name="with polish", price=Decimal("160"), position=1)
    BundlePart.objects.create(option=with_polish, service=manicure, position=0)
    BundlePart.objects.create(option=with_polish, service=pedicure, service_option=polish, position=1)
    return bundle, without, with_polish, manicure, pedicure


def test_shares_add_up_to_the_price_in_five_centimes():
    assert pricing.shares(Decimal("135"), [Decimal("70"), Decimal("80")]) == [Decimal("63"), Decimal("72")]
    assert pricing.shares(Decimal("100"), [1, 1, 1]) == [Decimal("33.35"), Decimal("33.30"), Decimal("33.35")]
    assert pricing.shares(Decimal("50"), [0, 0]) == [Decimal("25"), Decimal("25")]
    assert sum(pricing.shares(Decimal("10.03"), [1, 1, 1])) == Decimal("10.03")
    assert all(s >= 0 for s in pricing.shares(Decimal("10.03"), [1, 1, 1]))


def test_choice_keys_read_bundle_options():
    assert availability.choice_keys(["b5", "12", "12.3", "b5", "b", "bx", "b-1", "5b"]) == [("b", 5), (12, None), (12, 3)]


def test_the_salon_page_shows_each_option_with_its_services_time_and_price(client):
    tenant, cut, colour, anna, ben = make_salon()
    bundle, without, with_polish, *_ = nails(tenant, anna)
    page = client.get("/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert "Manicure &amp; Pedicure" in page and 'class="badge">Bundle<' in page
    assert "Manicure | Pedicure – plain · 1 h 30 min" in page and "Manicure | Pedicure – with polish · 2 h" in page
    assert "CHF 135.–" in page and "CHF 160.–" in page
    assert f'value="b{without.pk}"' in page and f'value="b{with_polish.pk}"' in page
    assert "the price may change accordingly" in page
    # An option is shown only while all its services are offered online.
    Service.objects.filter(name="Manicure").update(online_bookable=False)
    page = client.get("/").content.decode()
    assert f'value="b{without.pk}"' not in page and "Manicure &amp; Pedicure" not in page
    Service.objects.filter(name="Manicure").update(online_bookable=True)
    Bundle.objects.update(is_active=False)
    assert f'value="b{without.pk}"' not in client.get("/").content.decode()


def test_booking_a_bundle_books_its_services_at_the_bundle_price(client):
    tenant, cut, colour, anna, ben = make_salon()
    bundle, without, with_polish, manicure, pedicure = nails(tenant, anna)
    # Neither Anna's own price nor a cheaper hour changes what the bundle costs.
    MemberService.objects.create(employee=anna, service=manicure, price=Decimal("90"))
    PriceRule.objects.create(service=manicure, weekdays="0123456", starts="09:00", ends="18:00", percent=-50)
    page = client.get("/book/", {"s": f"b{with_polish.pk}", "e": "any"})
    assert page.context["step"] == "time"
    assert page.context["total"] == Decimal("160")
    response = client.post("/book/", {
        "s": f"b{with_polish.pk}", "e": "any", "t": iso(tomorrow_at(tenant, 10)),
        "name": "Eva", "email": "eva@example.ch", "phone": "", "accept": "on",
    })
    assert response.status_code == 302
    booking = Booking.objects.get()
    items = list(booking.items.order_by("position"))
    assert [(i.service, i.duration_minutes) for i in items] == [(manicure, 45), (pedicure, 75)]
    assert items[1].option.name == "with polish"
    assert sum(i.price for i in items) == booking.total == Decimal("160")
    assert items[0].name == "Manicure (Manicure & Pedicure – with polish)"
    assert booking.ends_at - booking.starts_at == timedelta(minutes=120) and booking.employee == anna


def test_a_bundle_can_be_chosen_with_other_services_but_not_past_the_limit():
    tenant, cut, colour, anna, ben = make_salon()
    bundle, without, with_polish, *_ = nails(tenant, anna)
    chosen = availability.chosen(tenant, [str(cut.pk), f"b{without.pk}"])
    assert [s.shown_part_name for s in chosen] == ["Haircut", "Manicure", "Pedicure – plain"]
    assert availability.keys_of(chosen) == [str(cut.pk), f"b{without.pk}"]
    many = [Service.objects.create(tenant=tenant, name=f"S{i}", duration_minutes=5, price=1) for i in range(5)]
    chosen = availability.chosen(tenant, [str(s.pk) for s in many] + [f"b{without.pk}"])
    assert len(chosen) == 5  # the bundle's two services would make seven


def test_bundles_of_another_salon_or_with_a_missing_variant_are_not_booked(client):
    tenant, cut, colour, anna, ben = make_salon()
    bundle, without, with_polish, manicure, pedicure = nails(tenant, anna)
    other, *_ = make_salon(make_tenant(slug="elsewhere"))
    theirs = BundleOption.objects.create(bundle=Bundle.objects.create(tenant=other, name="Theirs"), price=1)
    BundlePart.objects.create(option=theirs, service=Service.objects.filter(tenant=other).first())
    assert availability.chosen(tenant, [f"b{theirs.pk}"]) == []
    assert client.get("/book/", {"s": f"b{theirs.pk}"}).context["step"] == "services"
    # A part without its variant (the service got variants later) leaves the option out.
    BundlePart.objects.filter(option=without, service=manicure).update()
    ServiceOption.objects.create(service=manicure, name="French", duration_minutes=50, price=80)
    assert availability.chosen(tenant, [f"b{without.pk}"]) == []


def test_parts_must_belong_to_the_salon_and_name_a_variant_when_there_are_some():
    tenant, cut, colour, anna, ben = make_salon()
    bundle, without, with_polish, manicure, pedicure = nails(tenant, anna)
    other_cut = make_salon(make_tenant(slug="elsewhere2"))[1]
    with pytest.raises(ValidationError):
        BundlePart(option=without, service=other_cut).full_clean()
    with pytest.raises(ValidationError):
        BundlePart(option=without, service=pedicure).full_clean()
    with pytest.raises(ValidationError):
        BundlePart(option=without, service=cut, service_option=pedicure.options.first()).full_clean()
    BundlePart(option=without, service=cut).full_clean()


def test_the_team_books_bundles_and_edits_them_in_the_admin(client):
    tenant, cut, colour, anna, ben = make_salon()
    bundle, without, with_polish, *_ = nails(tenant, anna)
    client.force_login(make_member(tenant, role=Membership.Role.MANAGER))
    form = client.get("/admin/salon/booking/new/").content.decode()
    assert f'value="b{without.pk}"' in form
    when = tomorrow_at(tenant, 11)
    response = client.post("/admin/salon/booking/new/", {
        "name": "Walk-in", "services": [f"b{without.pk}"], "employee": anna.pk,
        "day": when.date().isoformat(), "start": "11:00",
    })
    assert response.status_code == 302
    assert Booking.objects.get().total == Decimal("135") and Booking.objects.get().items.count() == 2
    assert client.get(f"/admin/salon/bundle/{bundle.pk}/change/").status_code == 200
    assert client.get(f"/admin/salon/bundleoption/{without.pk}/change/").status_code == 200
    other = make_salon(make_tenant(slug="elsewhere3"))[0]
    theirs = Bundle.objects.create(tenant=other, name="Theirs")
    theirs_option = BundleOption.objects.create(bundle=theirs, price=1)
    assert client.get(f"/admin/salon/bundle/{theirs.pk}/change/").status_code in (302, 404)
    assert client.get(f"/admin/salon/bundleoption/{theirs_option.pk}/change/").status_code in (302, 404)


def test_the_waiting_list_keeps_the_bundle():
    tenant, cut, colour, anna, ben = make_salon()
    bundle, without, *_ = nails(tenant, anna)
    services = availability.chosen(tenant, [f"b{without.pk}"])
    day = tomorrow_at(tenant, 10).date()
    entry = waitlist.join(tenant, services, day, name="Eva", email="eva@example.ch")
    assert entry.services == f"b{without.pk}"
    assert len(availability.chosen(tenant, entry.services.split(","))) == 2


def test_demo_salon_has_a_bundle_and_texts_in_other_languages(client):
    from django.core.management import call_command

    from tenants.resolve import default_tenant
    call_command("demo_salon")
    tenant = default_tenant()
    bundle = Bundle.objects.get(tenant=tenant)
    assert [o.name for o in bundle.options.order_by("position")] == ["mit Lack", "mit Gel"]
    assert all(o.parts.count() == 2 for o in bundle.options.all())
    page = client.get("/", HTTP_ACCEPT_LANGUAGE="fr").content.decode()
    assert "Mains et pieds complet" in page
    assert "Merci d&#x27;arriver 5 minutes" in page or "Merci d'arriver 5 minutes" in page
    option = bundle.options.get(name="mit Lack")
    response = client.get(f"/book/?s=b{option.pk}&e=any")
    assert response.status_code == 200
