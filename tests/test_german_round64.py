"""German for round 64, a sign for each category: the field, «no sign» and the twelve signs'
names, in the category form and in the model (Ruling 2060)."""
import re
from html import unescape

import pytest
from django.urls import reverse
from django.utils import translation

from signups.models import Category

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
GERMAN = ["Kein Bildzeichen", "Ball", "Pinsel", "Musik", "Blatt", "Buch", "Kinderwagen", "Wasser",
          "Kochen", "Forschen", "Spiele", "Zelt", "Stern"]


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_category_form_is_german(admin_client):
    page = text(admin_client.get(reverse("admin:signups_category_add"), **DE).content.decode())
    assert "Bildzeichen:" in page
    at = page.index("Bildzeichen:")
    found = [page.index(word, at) for word in GERMAN]
    assert found == sorted(found)  # in the form's order, «Kein Bildzeichen» first


def test_the_list_s_column_is_german(admin_client):
    Category.objects.create(name="Kleinkinder", sign="pram")
    page = text(admin_client.get(reverse("admin:signups_category_changelist"), **DE).content.decode())
    assert "Bildzeichen" in page and "Kinderwagen" in page


def test_the_models_words_are_german_too():
    with translation.override("de"):
        field = Category._meta.get_field("sign")
        assert str(field.verbose_name) == "Bildzeichen"
        assert [str(label) for _value, label in field.choices] == GERMAN
