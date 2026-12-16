import re
from pathlib import Path

import pytest
from django.core.cache import cache

from tests.factories import make_session, make_signup
from tests.test_appearance_admin import CHANGE_URL, form_data
from theming.models import Appearance
from theming.theme import current_theme

pytestmark = pytest.mark.django_db
SITE_CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"
METAS = re.compile(r'<meta name="theme-color"[^>]*>')


def set_dark_mode(value):
    Appearance.load()
    Appearance.objects.update(dark_mode=value)
    cache.clear()


def pages():
    session = make_session()
    signup = make_signup(session)
    return {
        "home": "/",
        "session": f"/s/{session.public_id}/",
        "privacy": "/privacy/",
        "manage": f"/m/{signup.token}/",
        "sent": f"/s/{session.public_id}/sent/",
    }


def inline_css(html):
    return re.search(r"<style>(.*?)</style>", html, re.S).group(1)


@pytest.mark.parametrize("name", ["home", "session", "privacy", "manage", "sent"])
def test_off_gives_a_light_page(client, name):
    url = pages()[name]
    set_dark_mode("off")
    response = client.get(url)
    assert response.status_code == 200
    html = response.content.decode()
    assert '<html lang="de" data-mode="light">' in html
    css = inline_css(html)
    assert "prefers-color-scheme" not in css
    assert "color-scheme:light;" in css
    metas = METAS.findall(html)
    assert metas == [f'<meta name="theme-color" content="{current_theme().theme_color_light}">']


def test_auto_is_unchanged(client):
    html = client.get("/").content.decode()
    theme = current_theme()
    assert '<html lang="de">' in html
    assert (
        f'<meta name="theme-color" content="{theme.theme_color_light}" media="(prefers-color-scheme: light)">'
        in html
    )
    assert (
        f'<meta name="theme-color" content="{theme.theme_color_dark}" media="(prefers-color-scheme: dark)">'
        in html
    )
    assert len(METAS.findall(html)) == 2
    assert inline_css(html) == theme.css


def test_a_bad_stored_value_follows_the_device(client):
    set_dark_mode("bogus")
    html = client.get("/").content.decode()
    assert '<html lang="de">' in html
    assert "prefers-color-scheme: dark" in inline_css(html)


def test_the_admin_saves_off_and_the_page_follows(admin_client, client):
    assert "prefers-color-scheme" in inline_css(client.get("/").content.decode())
    response = admin_client.post(CHANGE_URL, form_data(dark_mode="off"))
    assert response.status_code == 302
    assert Appearance.load().dark_mode == "off"
    html = client.get("/").content.decode()
    assert '<html lang="de" data-mode="light">' in html
    assert "prefers-color-scheme" not in inline_css(html)


def test_the_dimming_rules():
    css = SITE_CSS.read_text(encoding="utf-8")
    dark = re.search(r"@media \(prefers-color-scheme: dark\) \{.*?\n\}\n", css, re.S).group(0)
    assert ':root:not([data-mode="light"]) .cover img { filter: brightness(.85); }' in dark
    assert not re.search(r"^\s*\.cover img \{ filter", dark, re.M)
    assert ':root[data-mode="dark"] .cover img { filter: brightness(.85); }' in css
    assert SITE_CSS.stat().st_size <= 14990
