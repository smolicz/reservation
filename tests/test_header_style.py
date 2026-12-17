import re
from itertools import product
from pathlib import Path

import pytest
from django.core.cache import cache
from django.urls import reverse

from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_appearance_admin import (
    CHANGE_URL, EN, PREVIEW_URL, form_data, set_appearance, staff_client, style_of,
)
from theming.models import Appearance
from theming.palette import build_palettes, contrast
from theming.presets import PRESETS
from theming.theme import current_theme

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).parent.parent
STEPS = (0, 32, 64, 96, 128, 160, 192, 224, 255)  # 729 colours
GRID = ["#%02x%02x%02x" % rgb for rgb in product(STEPS, repeat=3)]
COLOURS = (
    [p["accent"] for p in PRESETS]
    + ["#000000", "#ffffff", "#ffff00", "#0000ff", "#808080"]
    + GRID
)


@pytest.mark.parametrize("tinted", [False, True])
def test_the_coloured_header_is_readable_and_stands_out(tinted):
    for accent in COLOURS:
        light, dark = build_palettes(accent, tinted=tinted, coloured_header=True)
        assert contrast(light.on_header, light.header) >= 4.5, accent
        assert contrast(dark.on_header, dark.header) >= 4.5, accent
        assert contrast(dark.header, dark.bg) >= 1.2, accent


def test_the_light_header_is_the_card_in_both_modes():
    for accent in COLOURS:
        for palettes in (build_palettes(accent), build_palettes(accent, tinted=True)):
            for palette in palettes:
                assert palette.header == palette.card, accent
                assert palette.on_header == palette.text, accent


def test_the_coloured_header_uses_the_button_colour_in_light_mode():
    light, _ = build_palettes("#1d5fa8", coloured_header=True)
    assert (light.header, light.on_header) == (light.accent, light.on_accent)


def test_css_carries_the_header_variables():
    theme = current_theme()
    css = str(theme.css)
    light_block, dark_block = css.split("@media", 1)
    for block, palette in ((light_block, theme.light), (dark_block, theme.dark)):
        assert f"--header:{palette.header};" in block
        assert f"--on-header:{palette.on_header};" in block
    for mode, palette in (("light", theme.light), ("dark", theme.dark)):
        assert f"--header:{palette.header};--on-header:{palette.on_header};" in str(
            theme.css_for_mode(mode)
        )


def test_the_browser_bar_follows_the_header():
    plain = current_theme()
    assert plain.theme_color_dark == plain.dark.card
    set_appearance(header="colour")
    coloured = current_theme()
    assert coloured.theme_color_dark == coloured.dark.header != coloured.dark.card
    assert coloured.theme_color_light == coloured.light.accent
    # Round 85 (Ruling 4033): the second colour's band is the bar's colour in both modes.
    set_appearance(header="second", second_colour="#1f4e8c")
    second = current_theme()
    assert second.theme_color_light == second.light.header == "#1f4e8c" != second.light.accent
    assert second.theme_color_dark == second.dark.header


def member_pages():
    s = make_session()
    su = make_signup(s, status=Signup.Status.PENDING)
    return [
        reverse("home"),
        reverse("session_detail", args=[s.public_id]),
        reverse("signup_sent", args=[s.public_id]),
        reverse("confirm", args=[su.token]),
        reverse("manage", args=[su.token]),
        reverse("privacy"),
    ]


def test_member_pages_carry_the_class_only_with_the_colour_header(client):
    """Round 85 (Ruling 4021.3): with either coloured band, the club colour's or the second
    colour's; the second without a second colour is the club colour's (Ruling 4022)."""
    pages = member_pages()
    for page in pages:
        assert "site-header-colour" not in client.get(page, follow=True).content.decode(), page
    set_appearance(second_colour="#1f4e8c")
    cache.clear()
    for page in pages:
        assert "site-header-colour" not in client.get(page, follow=True).content.decode(), page
    for values in ({"header": "colour"}, {"header": "second"}, {"header": "second", "second_colour": ""}):
        set_appearance(**values)
        cache.clear()
        for page in pages:
            html = client.get(page, follow=True).content.decode()
            assert re.search(r'<header class="site-header site-header-colour"', html), (page, values)


def test_the_editor_shows_and_saves_the_header(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert 'name="header"' in html and "Club colour" in html
    response = admin_client.post(CHANGE_URL, form_data(header="colour"))
    assert response.status_code == 302
    assert Appearance.objects.get().header == "colour"


def test_a_view_only_organiser_sees_the_header_read_only(client):
    set_appearance(header="colour")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="header"' not in html
    assert re.search(r"<label[^>]*>\s*Header:?\s*</label>\s*<div class=\"readonly\">Club colour</div>", html)


def test_preset_buttons_carry_their_header(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    expected = {"forest": "light", "lake": "colour", "berry": "colour",
                "sunshine": "light", "coral": "light", "slate": "colour",
                "alpine": "colour", "meadow": "light", "harbour": "colour"}
    assert {p["key"]: p["header"] for p in PRESETS} == expected
    for preset in PRESETS:
        assert f'data-accent="{preset["accent"]}"' in html
        assert f'data-header="{preset["header"]}"' in html
    assert re.search(r'names = \["accent", "background", "font", "corners", "header"\]',
                     (ROOT / "theming/static/theming/appearance-admin.js").read_text())


def test_the_preview_follows_the_header(admin_client):
    html = admin_client.get(PREVIEW_URL, {"header": "colour"}).content.decode()
    assert "site-header-colour" in html
    set_appearance(header="colour")
    html = admin_client.get(PREVIEW_URL, {"header": "</style>"}).content.decode()
    assert "site-header-colour" in html  # a bad value keeps the saved one
    html = admin_client.get(PREVIEW_URL, {"header": "light"}).content.decode()
    assert "site-header-colour" not in html


def test_the_style_sheet_uses_the_header_variables():
    css = (ROOT / "signups/static/signups/site.css").read_text()
    assert "var(--header)" in css and "var(--on-header)" in css
    assert ".site-header-colour" in css
    assert "--header: #fff; --on-header: #000" in css.split("@media print")[1]
