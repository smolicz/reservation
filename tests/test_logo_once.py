"""The logo once on the home page, and a wide logo that never pushes the page sideways
(round 31's review, Rulings 438 and 439)."""
import re
from pathlib import Path

import pytest
from django.core.cache import cache

from tests.test_cover_home import page, set_cover
from tests.test_design import css_rule
from theming.models import Appearance
from theming.theme import current_theme

pytestmark = pytest.mark.django_db
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10
CSS = (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


def set_logo(**fields):
    Appearance.objects.filter(pk=1).delete()
    Appearance.objects.create(pk=1, logo=PNG, logo_type="image/png", **fields)
    cache.clear()


def test_a_logo_alone_without_a_cover_is_shown_once(client):
    """The header shows it; a card holding nothing but the same logo again is left out."""
    set_logo()
    html = page(client)
    assert 'class="card welcome' not in html
    logo_url = current_theme().logo_url
    assert len(re.findall(r'<img src="' + re.escape(logo_url) + '"', html)) == 1


def test_a_logo_with_welcome_text_keeps_its_card(client):
    set_logo(welcome_text="Hello all")
    html = page(client)
    card = re.search(r'<section class="card welcome">(.*?)</section>', html, re.S).group(1)
    assert "<img" in card and "Hello all" in card


def test_over_a_cover_the_logo_keeps_its_card(client):
    set_cover(logo=PNG, logo_type="image/png")
    assert 'class="card welcome welcome-over-cover"' in page(client)


def test_the_header_logo_beside_the_name_takes_at_most_half_the_width():
    rule = css_rule(CSS, ".brand img")
    assert "max-width: 50%" in rule and "object-fit: contain" in rule
    assert len(CSS.encode()) <= 19400  # the shared budget (see test_member_pictures)
