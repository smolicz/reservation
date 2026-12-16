"""German for round 58, a cover that fits: the editor's field, its three styles and its help
(Ruling 1435)."""
import re
from html import unescape

import pytest
from django.utils import translation

from theming.models import Appearance
from tests.test_appearance_admin import CHANGE_URL, set_appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_field_its_styles_and_its_help_are_german(admin_client):
    set_appearance(cover_style="tall")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    select = re.search(r'<select name="cover_style"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]+)</option>', select) == [
        ("band", "Band über die ganze Breite"),
        ("tall", "Grosses Bild"),
        ("beside", "Neben dem Begrüssungstext"),
    ]
    page = text(html)
    assert "Darstellung des Titelbilds" in page
    assert "Auf dem Handy steht das Bild bei ‹Neben dem Begrüssungstext› über dem Text." in page


def test_the_models_words_are_german_too():
    with translation.override("de"):
        field = Appearance._meta.get_field("cover_style")
        assert str(field.verbose_name) == "Darstellung des Titelbilds"
        assert [str(label) for _value, label in field.choices] == [
            "Band über die ganze Breite", "Grosses Bild", "Neben dem Begrüssungstext",
        ]


def test_the_upload_help_no_longer_says_across_the_top(admin_client):
    """Ruling 1447: with three ways to sit, the picture is shown "on the home page"."""
    set_appearance()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    page = text(html)
    assert "JPEG, PNG oder WebP, bis 20 MB. Das Bild erscheint auf der Startseite. Es wird verkleinert" in page
    assert "Das Bild erscheint zuoberst" not in page
