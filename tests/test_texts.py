"""The salon's own texts in other languages: shown in the visitor's language, the main text otherwise."""
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.utils import timezone

from salon.models import Booking, Bundle, BundleOption, BundlePart, Package, Service, ServiceCategory, ServiceOption
from tenants.models import Membership
from tenants.texts import localized
from tests.salon_factories import make_member, make_salon, tomorrow_at

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fresh():
    cache.clear()


def translated_salon():
    tenant, cut, colour, anna, ben = make_salon()
    tenant.tagline, tenant.important_info = "Ihr Coiffeur am See", "Parkplätze hinter dem Haus."
    tenant.texts = {"fr": {"tagline": "Votre coiffeur au bord du lac", "important_info": "Parking derrière la maison."}}
    tenant.save()
    ServiceCategory.objects.filter(name="Hair").update(texts={"fr": {"name": "Cheveux"}})
    Service.objects.filter(pk=cut.pk).update(description="Waschen und schneiden",
                                             texts={"fr": {"name": "Coupe", "description": "Laver et couper"}})
    facial = Service.objects.create(tenant=tenant, name="Gesicht", duration_minutes=60, price=Decimal("100"))
    ServiceOption.objects.create(service=facial, name="Mit Massage", duration_minutes=90, price=Decimal("130"),
                                 texts={"fr": {"name": "Avec massage"}})
    anna.services.add(facial)
    bundle = Bundle.objects.create(tenant=tenant, name="Schnitt & Farbe", texts={"fr": {"name": "Coupe & couleur"}})
    option = BundleOption.objects.create(bundle=bundle, name="kurz", price=Decimal("180"), texts={"fr": {"name": "court"}})
    BundlePart.objects.create(option=option, service=cut, position=0)
    BundlePart.objects.create(option=option, service=colour, position=1)
    Package.objects.create(tenant=tenant, name="5 Schnitte", service=cut, sessions=5, price=Decimal("350"),
                           texts={"fr": {"name": "5 coupes"}})
    cut.refresh_from_db()
    return tenant, cut, colour, facial, option


def test_the_text_in_the_visitors_language_or_the_main_one():
    tenant, cut, *_ = translated_salon()
    assert localized(cut, "name", lang="fr") == "Coupe" and localized(cut, "name", lang="it") == "Haircut"
    cut.texts = {"fr": "not a dict", "it": {"name": "  "}, "en": {"name": 5}}
    assert localized(cut, "name", lang="fr") == localized(cut, "name", lang="it") == localized(cut, "name", lang="en") == "Haircut"


def test_the_salon_page_shows_the_texts_in_the_chosen_language(client):
    translated_salon()
    french = client.get("/?lang=fr").content.decode()
    for text in ("Votre coiffeur au bord du lac", "Parking derrière la maison.", "Cheveux", "Coupe", "Laver et couper",
                 "Avec massage", "Coupe &amp; couleur", "court", "5 coupes"):
        assert text in french, text
    german = client.get("/?lang=de").content.decode()
    for text in ("Ihr Coiffeur am See", "Parkplätze hinter dem Haus.", "Waschen und schneiden", "Mit Massage",
                 "Schnitt &amp; Farbe", "5 Schnitte"):
        assert text in german, text
    assert "Votre coiffeur" not in german and "Laver et couper" not in german
    assert "5 coupes" in client.get("/packages/?lang=fr").content.decode()


def test_the_booking_steps_use_the_language_and_the_booking_keeps_the_salons_names(client):
    tenant, cut, colour, facial, option = translated_salon()
    variant = facial.options.get()
    start = timezone.localtime(tomorrow_at(tenant, 10)).strftime("%Y-%m-%dT%H:%M")
    page = client.get("/book/", {"s": [cut.pk, f"{facial.pk}.{variant.pk}", f"b{option.pk}"], "e": "any", "t": start,
                                 "lang": "fr"}).content.decode()
    assert "Coupe <span" in page and "Gesicht – Avec massage" in page and "Coupe (Coupe &amp; couleur – court)" in page
    response = client.post(f"/book/?s={cut.pk}&e=any&t={start}", {
        "s": cut.pk, "e": "any", "t": start, "name": "Eva", "email": "eva@example.ch", "phone": "", "accept": "on",
    })
    assert response.status_code == 302
    assert Booking.objects.get().items.get().name == "Haircut"


def test_the_team_enters_the_texts_in_the_admin(client):
    tenant, cut, colour, facial, option = translated_salon()
    client.force_login(make_member(tenant, role=Membership.Role.OWNER))
    form = client.get(f"/admin/salon/service/{cut.pk}/change/").content.decode()
    assert 'name="text_fr_name"' in form and 'value="Coupe"' in form and 'name="text_it_description"' in form
    data = {
        "name": "Haircut", "duration_minutes": 60, "buffer_minutes": 0, "preparation_minutes": 0, "standby_minutes": 0,
        "standby_after_minutes": 0, "workers_needed": 1, "price": "80", "online_bookable": "on", "is_active": "on",
        "position": 0, "weekdays": list("0123456"), "text_it_name": " Taglio ", "text_fr_name": "",
        "options-TOTAL_FORMS": 0, "options-INITIAL_FORMS": 0,
        "price_rules-TOTAL_FORMS": 0, "price_rules-INITIAL_FORMS": 0,
        "member_settings-TOTAL_FORMS": 0, "member_settings-INITIAL_FORMS": 0,
    }
    response = client.post(f"/admin/salon/service/{cut.pk}/change/", data)
    assert response.status_code == 302, response.content.decode()[:2000]
    cut.refresh_from_db()
    assert cut.texts == {"it": {"name": "Taglio"}}
    page = client.get(f"/admin/tenants/tenant/{tenant.pk}/change/").content.decode()
    assert 'name="text_fr_tagline"' in page and "Votre coiffeur au bord du lac" in page
