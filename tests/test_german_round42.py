"""German for round 42 (motion when scrolling, Rulings 594 and 644)."""
import re
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone

from tests.test_appearance_admin import CHANGE_URL, set_appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
HELP = ("Wie die Anlässe erscheinen, wenn Familien scrollen. Auf Handys und Computern mit "
        "«Bewegung reduzieren» bewegt sich nichts.")


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def page(client):
    return client.get(CHANGE_URL, **DE).content.decode()


def test_the_choice_its_options_and_its_help_in_german(admin_client):
    set_appearance()
    html = page(admin_client)
    assert re.search(r'<label class="required" for="id_motion">Bewegung beim Scrollen:</label>', html)
    for value, label in (("none", "Keine Bewegung"), ("fade", "Einblenden"), ("rise", "Hochgleiten")):
        assert re.search(rf'<option value="{value}"( selected)?>{label}</option>', html)
    assert HELP in html


def test_an_earlier_look_names_its_motion_in_german(admin_client):
    from tests.test_earlier_looks import MODERN
    from theming.models import EarlierLook

    set_appearance(**{**MODERN, "motion": "fade"})
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "motion": "rise"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "motion": "none"}, used_until=now - timedelta(hours=1))
    found = re.findall(r'class="appearance-preset-label">(.*?)\s*<(?:span|small)', page(admin_client), re.S)
    assert any(" · Hochgleiten" in label for label in found), found
    assert any(" · Ohne Bewegung" in label for label in found), found
