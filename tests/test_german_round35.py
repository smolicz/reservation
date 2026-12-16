"""German for round 35 (a colour for each category)."""
import re

import pytest
from django.core.cache import cache
from django.urls import reverse

from signups.models import Category

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def test_the_colours_in_german(admin_client):
    html = admin_client.get(reverse("admin:signups_category_add"), **DE).content.decode()
    assert '<label id="id_colour_label">Farbe:</label>' in html
    names = re.findall(r'<label for="id_colour_\d+"><input type="radio" name="colour"[^>]*>\n (?:<i [^>]*></i>)?([^<]+)</label>', html)
    assert names == ["Keine Farbe", "Orange", "Hellblau", "Grün", "Gelb", "Blau", "Rot", "Violett"]


def test_the_list_column_in_german(admin_client):
    Category.objects.create(name="Kleinkinder", colour="sky", order=1)
    html = admin_client.get(reverse("admin:signups_category_changelist"), **DE).content.decode()
    assert '<div class="text"><span>Farbe</span></div>' in html
    assert re.search(r'<td class="field-colour_column"><span class="nowrap"><i [^>]*></i>Hellblau</span></td>', html)
