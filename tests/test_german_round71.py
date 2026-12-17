"""German for round 71, a welcome that speaks up: the choice, its two values and its help
(Ruling 2733). «Begrüssungstext» and «Schrift für Überschriften» as elsewhere in the editor;
Swiss «ss» in «gross» and «Grösse»."""
from html import unescape

import pytest

from tests.test_appearance_admin import CHANGE_URL
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}

HELP = (
    "Mit «Erste Zeile als Überschrift» erscheint die erste Zeile des Begrüssungstexts gross, "
    "in der Schrift für Überschriften; die weiteren Zeilen folgen in der üblichen Grösse. "
    "Eine kurze erste Zeile wirkt am besten."
)


def test_the_choice_is_german(admin_client):
    Appearance.load()
    html = unescape(admin_client.get(CHANGE_URL, **DE).content.decode())
    assert "Darstellung des Begrüssungstexts" in html
    assert "Schlichter Text" in html and "Erste Zeile als Überschrift" in html
    assert HELP in html
    for english in ("Style of the welcome text", "First line as a headline", "A short first line"):
        assert english not in html


def test_the_model_speaks_german_too():
    from django.utils import translation

    field = Appearance._meta.get_field("welcome_style")
    with translation.override("de"):
        assert str(field.verbose_name) == "Darstellung des Begrüssungstexts"
        assert [str(label) for _, label in field.choices] == ["Schlichter Text", "Erste Zeile als Überschrift"]
        assert "ß" not in str(field.help_text)
