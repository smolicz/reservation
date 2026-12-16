"""What the review of rounds 34 and 35 found (Rulings 524-526)."""
import re

import pytest
from django.urls import reverse
from django.utils import translation

from signups.models import Category
from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from tests.test_own_styles import BASE, bound, make_styles
from theming.models import SavedStyle

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _english():
    with translation.override("en"):
        yield


# --- Ruling 524: the Remove styles boxes are one group, named by their label ------------------

def test_the_remove_boxes_are_one_group_named_by_their_label(admin_client):
    set_appearance()
    make_styles("Summer", "Winter")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert '<label id="id_remove_styles_label">Remove styles:</label>' in html
    assert '<div id="id_remove_styles" role="group" aria-labelledby="id_remove_styles_label">' in html
    boxes = re.findall(r'<input type="checkbox" name="remove_styles" value="\d+" id="id_remove_styles_\d">', html)
    assert len(boxes) == 2


# --- Ruling 525: two saves at once never keep a seventh style ---------------------------------

def save_as_the_admin_does(form):
    appearance = form.save()
    return form.save_styles(appearance)


def test_a_style_whose_place_was_taken_meanwhile_is_not_kept():
    set_appearance()
    make_styles("One", "Two", "Three", "Four", "Five")
    first, second = bound(save_style_as="A"), bound(save_style_as="B")
    assert first.is_valid() and second.is_valid()  # both counted five, before either saved
    assert save_as_the_admin_does(first) == ("A", [])
    assert save_as_the_admin_does(second) == ("", [])
    assert (first.style_refused, second.style_refused) == ("", "B")
    assert SavedStyle.objects.count() == 6
    assert not SavedStyle.objects.filter(name="B").exists()


def test_replacing_a_kept_style_still_works_when_six_are_kept():
    set_appearance()
    make_styles("One", "Two", "Three", "Four", "Five", "Six")
    form = bound(save_style_as="six", accent="#a23b72")
    assert form.is_valid()
    assert save_as_the_admin_does(form) == ("six", [])
    assert form.style_refused == ""
    assert SavedStyle.objects.get(name="six").accent == "#a23b72"


def test_the_admin_says_when_there_was_no_room(admin_client, monkeypatch):
    set_appearance()
    make_styles("One", "Two", "Three", "Four", "Five")
    from theming import forms as theming_forms
    real = theming_forms.AppearanceForm._check_room_for_the_style

    def a_sixth_arrives_meanwhile(self, cleaned):
        real(self, cleaned)
        SavedStyle.objects.create(name="Elsewhere", **BASE)  # another organiser's save

    monkeypatch.setattr(theming_forms.AppearanceForm, "_check_room_for_the_style", a_sixth_arrives_meanwhile)
    response = admin_client.post(CHANGE_URL, form_data(save_style_as="Late"), follow=True, **EN)
    shown = [str(message) for message in response.context["messages"]]
    assert "There was no room for the style “Late”: six styles are kept. Remove one and save it again." in shown
    assert not any("“Late” saved" in message for message in shown)
    assert SavedStyle.objects.count() == 6


# --- Ruling 526: a colour this version does not know never blocks a save ----------------------

def test_a_category_with_an_unknown_colour_can_be_saved(admin_client):
    category = Category.objects.create(name="Kleinkinder", order=1)
    Category.objects.filter(pk=category.pk).update(colour="teal")  # from a later version
    url = reverse("admin:signups_category_change", args=[category.pk])
    html = admin_client.get(url, **EN).content.decode()
    checked = re.findall(r'<input type="radio" name="colour" value="(\w*)"[^>]*\bchecked\b', html)
    assert checked == [""]  # «No colour», as the members' pages show it
    response = admin_client.post(url, {"name": "Kleinkinder 1-3", "order": 1}, **EN)
    assert response.status_code == 302
    category.refresh_from_db()
    assert (category.name, category.colour) == ("Kleinkinder 1-3", "")


def test_a_known_colour_is_kept(admin_client):
    category = Category.objects.create(name="Kleinkinder", order=1, colour="sky")
    url = reverse("admin:signups_category_change", args=[category.pk])
    html = admin_client.get(url, **EN).content.decode()
    assert re.findall(r'<input type="radio" name="colour" value="(\w*)"[^>]*\bchecked\b', html) == ["sky"]


def test_the_no_room_message_in_german(admin_client, monkeypatch, settings):
    from django.core.cache import cache
    settings.LANGUAGE_CODE = "de"
    cache.clear()
    set_appearance()
    make_styles("One", "Two", "Three", "Four", "Five")
    from theming import forms as theming_forms
    real = theming_forms.AppearanceForm._check_room_for_the_style

    def a_sixth_arrives_meanwhile(self, cleaned):
        real(self, cleaned)
        SavedStyle.objects.create(name="Anderswo", **BASE)

    monkeypatch.setattr(theming_forms.AppearanceForm, "_check_room_for_the_style", a_sixth_arrives_meanwhile)
    with translation.override("de"):
        response = admin_client.post(CHANGE_URL, form_data(save_style_as="Spät"), follow=True,
                                     HTTP_ACCEPT_LANGUAGE="de")
        shown = [str(message) for message in response.context["messages"]]
    assert ("Für die Vorlage «Spät» war kein Platz mehr: Es werden sechs Vorlagen aufbewahrt. "
            "Entfernen Sie eine und speichern Sie erneut.") in shown
