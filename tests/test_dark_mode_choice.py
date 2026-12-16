import re
from pathlib import Path

import pytest
from django.core.cache import cache

from signups.models import Signup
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
    pending = make_signup(session, status=Signup.Status.PENDING, email="pending@example.org")
    return {
        "confirm": f"/c/{pending.token}/",
        "home": "/",
        "session": f"/s/{session.public_id}/",
        "privacy": "/privacy/",
        "manage": f"/m/{signup.token}/",
        "sent": f"/s/{session.public_id}/sent/",
    }


def inline_css(html):
    return re.search(r"<style>(.*?)</style>", html, re.S).group(1)


def with_print(screen):
    """A members' page's whole CSS from its ``screen`` part: the colours of its first block
    again, light, for paper (Ruling 540). For the tests that pin a page's CSS byte for byte."""
    colours = re.match(r":root\{color-scheme:[^;]+;(--bg:.*?)--font:", str(screen)).group(1)
    return f"{screen}@media print{{:root{{color-scheme:light;{colours}}}}}"


@pytest.mark.parametrize("name", ["home", "session", "privacy", "manage", "sent", "confirm"])
def test_off_gives_a_light_page(client, name):
    url = pages()[name]
    set_dark_mode("off")
    response = client.get(url)
    assert response.status_code == 200
    html = response.content.decode()
    assert '<html lang="de" data-mode="light">' in html
    css = inline_css(html)
    assert "prefers-color-scheme" not in css
    # "only light" also keeps browsers that darken websites on their own away.
    assert "color-scheme:only light;" in css
    assert html.count('<meta name="color-scheme" content="only light">') == 1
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
    assert inline_css(html) == with_print(theme.css)  # and light on paper (Ruling 540)
    assert 'name="color-scheme"' not in html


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
    dark = re.search(r"@media screen and \(prefers-color-scheme: dark\) \{.*?\n\}\n", css, re.S).group(0)
    assert ':root:not([data-mode="light"]) .cover img { filter: brightness(.85); }' in dark
    assert not re.search(r"^\s*\.cover img \{ filter", dark, re.M)
    assert ':root[data-mode="dark"] .cover img { filter: brightness(.85); }' in css
    assert SITE_CSS.stat().st_size <= 20200  # round 24 added the categories, round 26 the mail hint, round 24's review 500, round 26's review; 400 for the wrapping labels (Ruling 440), the contact (round 32) and the category dots (round 35); 400 for the notice (Ruling 514); 400 for the more sessions (Ruling 551), shared with printing always light (Ruling 545b)


def test_every_rule_of_the_dark_block_spares_always_light_pages():
    # An unguarded rule in this block would darken part of an "Always light" page.
    css = SITE_CSS.read_text(encoding="utf-8")
    dark = re.search(r"@media screen and \(prefers-color-scheme: dark\) \{\n(.*?)\n\}\n", css, re.S).group(1)
    heads = re.findall(r"^\s*([^{}\n]+?)\s*\{", dark, re.M)
    assert heads
    for head in heads:
        assert head.startswith(':root:not([data-mode="light"])'), head
