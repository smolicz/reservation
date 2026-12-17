"""The logo once on the home page, and a wide logo that never pushes the page sideways
(round 31's review, Rulings 438 and 439)."""
import re
from dataclasses import replace
from pathlib import Path
from unittest import mock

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
    assert len(CSS.encode()) <= 20200  # the shared budget (see test_member_pictures)


# ---- the logo once, with the logo alone in the header (Rulings 2905, 2925) ----

def card(html):
    found = re.search(r'<section class="card welcome[^"]*">(.*?)</section>', html, re.S)
    return found and found.group(1)


def logo_count(html):
    return len(re.findall(r'<img src="' + re.escape(current_theme().logo_url) + '"', html))


def test_alone_without_text_or_cover_there_is_no_card(client):
    set_logo(logo_alone=True)
    html = page(client)
    assert card(html) is None and logo_count(html) == 1


@pytest.mark.parametrize("style", ["band", "tall"])
def test_alone_over_a_cover_without_text_there_is_no_card(client, style):
    # Ruling 438's «over a cover the card stays» is narrowed: not with the logo alone.
    set_cover(logo=PNG, logo_type="image/png", logo_alone=True, cover_style=style)
    html = page(client)
    assert card(html) is None and "welcome-over-cover" not in html and logo_count(html) == 1


@pytest.mark.parametrize("cover", [None, "band", "beside"])
def test_alone_with_text_the_card_leaves_the_logo_out(client, cover):
    fields = {"logo": PNG, "logo_type": "image/png", "logo_alone": True, "welcome_text": "Hello all"}
    if cover:
        set_cover(cover_style=cover, **fields)
    else:
        set_logo(**{k: v for k, v in fields.items() if k not in ("logo", "logo_type")})
    html = page(client)
    assert "<img" not in card(html).split('<div class="cover')[0] and "Hello all" in card(html)
    assert logo_count(html) == 1


def test_alone_beside_a_cover_without_text_the_card_holds_only_the_cover(client):
    set_cover(logo=PNG, logo_type="image/png", logo_alone=True, cover_style="beside")
    html = page(client)
    inside = card(html)
    assert inside.strip().startswith('<div class="cover cover-beside') and "<p" not in inside
    assert logo_count(html) == 1


@pytest.mark.parametrize("fields", [{}, {"welcome_text": "Hello all"}])
def test_not_alone_the_card_keeps_the_logo(client, fields):
    set_cover(logo=PNG, logo_type="image/png", **fields)
    html = page(client)
    assert logo_count(html) == 2 and 'class="card welcome welcome-over-cover"' in html


def theme_of(**fields):
    from theming.theme import Cover

    base = current_theme()
    cover = fields.pop("cover", None)
    if cover:
        fields["cover"] = Cover("a", "b", 640, 240, 640, 240, "center", style=cover)
    return replace(base, **fields)


@pytest.mark.parametrize("fields, logo, card_shown", [
    ({}, False, False),
    ({"logo_url": "/l"}, True, False),  # in the header already (Ruling 438)
    ({"logo_url": "/l", "logo_alone": True}, False, False),
    ({"welcome_text": "Hi"}, False, True),
    ({"welcome_text": "Hi", "logo_url": "/l"}, True, True),
    ({"welcome_text": "Hi", "logo_url": "/l", "logo_alone": True}, False, True),
    ({"cover": "band"}, False, False),
    ({"cover": "band", "logo_url": "/l"}, True, True),
    ({"cover": "tall", "logo_url": "/l", "logo_alone": True}, False, False),
    ({"cover": "beside"}, False, True),  # the old edge: the cover lives in the card
    ({"cover": "beside", "logo_url": "/l", "logo_alone": True}, False, True),
    ({"logo_alone": True}, False, False),  # the tick without a logo changes nothing
])
def test_the_two_properties(fields, logo, card_shown):
    theme = theme_of(**{"welcome_text": "", "logo_url": None, "logo_alone": False, "cover": None, **fields})
    assert (theme.welcome_logo, theme.show_welcome_card) == (logo, card_shown)


def test_a_beside_cover_with_no_logo_and_no_text_is_drawn_in_its_card(client):
    # The known edge: such a theme (a look's preview can make one) drew nothing.
    set_cover(cover_style="beside")
    theme = theme_of(welcome_text="", logo_url=None, cover="beside")
    with mock.patch("theming.context.current_theme", return_value=theme):
        html = page(client)
    inside = card(html)
    assert inside is not None and inside.strip().startswith('<div class="cover cover-beside')
