"""German for round 51, a look for a season: the planning fields, their checks and
messages, the remove boxes and the editor's notice («Vorlage», «Erscheinungsbild»)."""
import pytest
from django.utils import translation

from tests.test_appearance_admin import set_appearance
from tests.test_look_for_a_season import (  # noqa: F401 (on_the_13th is a fixture)
    CHANGE_URL, a_style, day, messages_of, notice_of, on_the_13th, plan, plan_data, plan_pks,
)
from theming.forms import AppearanceForm
from theming.models import Appearance

pytestmark = pytest.mark.django_db


def german_errors(*args, **changes):
    with translation.override("de"):
        form = AppearanceForm(data=plan_data(*args, **changes), instance=Appearance.load())
        form.is_valid()
        return {name: [str(e) for e in errors] for name, errors in form.errors.items()}


def test_the_notice_is_german(admin_client, on_the_13th):
    set_appearance()
    plan("Advent", day(1), day(26))
    html = admin_client.get(CHANGE_URL).content.decode()
    assert notice_of(html) == (
        "Bis zum 26. Dezember 2026 zeigt die Website – auch mit ihren Symbolen und Bildern – "
        "die Vorlage «Advent». Änderungen am Erscheinungsbild gelten ab dem 27. Dezember 2026, "
        "alles andere sofort.")


def test_the_fields_and_the_boxes_are_german(admin_client, on_the_13th):
    set_appearance()
    a_style("Sommer")
    plan("Advent", day(1), day(26))
    plan("Neujahr", day(31), day(31))
    html = admin_client.get(CHANGE_URL).content.decode()
    assert ">Für eine Zeit planen:</label>" in html
    # Rulings 3025, 3026 («vom»/«bis» before); 3051b: a style is a «Vorlage».
    assert ">Erster Tag:</label>" in html and ">Letzter Tag:</label>" in html
    assert '<option value="" selected>Vorlage wählen</option>' in html
    assert ("Die Website zeigt diese Vorlage an diesen Tagen und kehrt danach von selbst zum "
            "Erscheinungsbild oben zurück.") in html
    assert "Pläne entfernen" in html
    assert "Advent, 1. Dezember 2026 – 26. Dezember 2026 (läuft jetzt)" in html
    assert "Neujahr, 31. Dezember 2026<" in html


def test_the_checks_are_german(on_the_13th):
    set_appearance()
    style = a_style("Advent")
    assert german_errors(style, day(20))["plan_until"] == ["Bitte Vorlage, ersten und letzten Tag wählen."]
    assert german_errors(style, day(20), day(18))["plan_until"] == ["Der letzte Tag liegt vor dem ersten."]
    assert german_errors(style, day(1), day(10))["plan_until"] == ["Der letzte Tag ist schon vorbei."]
    plan("Winter", day(18), day(22))
    assert german_errors(style, day(20), day(24))["plan_from"] == ["Das überschneidet sich mit «Winter»."]
    removing = german_errors(style, day(25), day(26), remove_styles=[str(style.pk)])
    assert removing["plan_style"] == ["Diese Vorlage wird gerade entfernt."]


def test_six_plans_are_the_most_in_german(on_the_13th):
    set_appearance()
    style = a_style("Advent")
    for number in range(6):
        plan(f"Plan {number + 1}", day(14 + 2 * number), day(14 + 2 * number))
    assert german_errors(style, day(30), day(31))["plan_style"] == [
        "Höchstens sechs Pläne. Bitte zuerst einen entfernen."]


def test_the_messages_are_german(admin_client, on_the_13th):
    set_appearance()
    style = a_style("Advent")
    plan("Alt", day(14), day(15))
    response = admin_client.post(
        CHANGE_URL, plan_data(style, day(20), day(26), remove_plans=plan_pks("Alt"), _continue="1"),
        follow=True)
    found = messages_of(response)
    assert "Pläne entfernt: Alt." in found and "Plan «Advent» gespeichert." in found
