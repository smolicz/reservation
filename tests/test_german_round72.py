"""German for round 72, a moment of joy: the tick box in «Formen und Kopfzeile» and its help
(Rulings 2809, 2830). «Vereinsfarben» and «Bewegung reduzieren» as the editor says them
elsewhere; formal and with Swiss «ss»."""
from html import unescape

import pytest

from tests.test_appearance_admin import CHANGE_URL
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}

LABEL = "Eine kleine Feier, wenn eine Anmeldung bestätigt wird"  # the moment (Ruling 2865)
HELP = (
    "Wenn eine Familie ihre Anmeldung bestätigt, zeichnet sich das Häkchen von selbst, und einige "
    "Konfettischnipsel in den Vereinsfarben fliegen einmal heraus. Nie auf Handys und Computern mit "
    "«Bewegung reduzieren»."
)


def test_the_tick_box_is_german(admin_client):
    Appearance.load()
    html = unescape(admin_client.get(CHANGE_URL, **DE).content.decode())
    assert LABEL in html and HELP in html
    assert "A small celebration" not in html and "pieces of confetti" not in html


def test_the_model_speaks_german_too():
    from django.utils import translation

    field = Appearance._meta.get_field("celebrate")
    with translation.override("de"):
        assert str(field.verbose_name) == LABEL
        assert str(field.help_text) == HELP
        assert "ß" not in str(field.help_text) + str(field.verbose_name)
