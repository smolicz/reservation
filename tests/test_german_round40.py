"""German for round 40 (always dark)."""
import re
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone

from tests.test_always_dark import preview_headings
from tests.test_appearance_admin import CHANGE_URL, set_appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
# Round 77 (Rulings 3225, 3260d): the help's new last sentence («Fläche», as «Hintergrund» names
# the Background setting); the sentences before it are the German of Ruling 655.
HELP = ("Handys und Computer im dunklen Modus erhalten eine dunkle Fassung der Seiten. "
        "Wählen Sie «Immer hell», wenn Ihr Logo oder Ihr Titelbild nicht zu einer dunklen "
        "Seite passt, oder «Immer dunkel», wenn der Auftritt des Vereins dunkel ist. "
        "Ein dunkles Logo steht auf dunklen Seiten auf einer kleinen weissen Fläche.")


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def page(client):
    return client.get(CHANGE_URL, **DE).content.decode()


def test_the_choice_and_its_help_in_german(admin_client):
    set_appearance()
    html = page(admin_client)
    assert '<option value="on">Immer dunkel</option>' in html
    assert HELP in html


@pytest.mark.parametrize("stored, light, dark", [
    ("auto", "Heller Modus", "Dunkler Modus"),
    ("off", "Heller Modus", "Dunkler Modus: zeigt die helle Seite"),
    ("on", "Heller Modus: zeigt die dunkle Seite", "Dunkler Modus"),
])
def test_the_preview_headings_in_german(admin_client, stored, light, dark):
    set_appearance(dark_mode=stored)
    assert preview_headings(page(admin_client)) == [light, dark, "E-Mail"]


def test_an_earlier_look_names_always_dark_in_german(admin_client):
    from tests.test_earlier_looks import BASE, MODERN
    from theming.models import EarlierLook

    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "dark_mode": "on"}, used_until=now)
    EarlierLook.objects.create(**{**BASE, "dark_mode": "on"}, used_until=now - timedelta(hours=1))
    found = re.findall(r'class="appearance-preset-label">(.*?)\s*<(?:span|small)', page(admin_client), re.S)
    assert len(found) == 2 and all(label.endswith("Immer dunkel") for label in found)
    assert found[0] == "Immer dunkel"  # only what differs from the saved look (Ruling 4810, round 93)
