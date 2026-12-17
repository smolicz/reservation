"""Link previews (Open Graph) and the privacy page."""
import ast
import html as htmllib
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from django.urls import reverse

from tests.factories import make_session, make_signup
from theming.models import Appearance

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10
ROOT = Path(__file__).resolve().parent.parent


def get(client, path):
    response = client.get(path, **EN)
    assert response.status_code == 200
    return response.content.decode()


def meta(page, key):
    """Content of the meta tag with this property/name, unescaped; None if absent."""
    found = re.findall(
        r'<meta (?:property|name)="%s" content="([^"]*)">' % re.escape(key), page
    )
    assert len(found) <= 1
    return htmllib.unescape(found[0]) if found else None


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()


def test_home_preview_defaults(client, settings):
    page = get(client, "/")
    assert meta(page, "og:site_name") == meta(page, "og:title")
    assert meta(page, "og:type") == "website"
    assert meta(page, "og:description") == "Upcoming sessions"
    assert meta(page, "description") == "Upcoming sessions"
    assert meta(page, "og:url") == settings.SITE_URL + "/"
    assert meta(page, "og:image") is None


def test_home_preview_uses_club_name_and_welcome_text(client):
    set_appearance(club_name="Familienzentrum", welcome_text="Hello\n\n  all   of   you")
    page = get(client, "/")
    assert meta(page, "og:title") == "Familienzentrum"
    assert meta(page, "og:site_name") == "Familienzentrum"
    assert meta(page, "og:description") == "Hello all of you"
    assert meta(page, "description") == "Hello all of you"


def test_welcome_text_is_truncated_to_200_characters(client):
    set_appearance(welcome_text="x" * 500)
    description = meta(get(client, "/"), "og:description")
    assert 0 < len(description) <= 200


def test_og_image_is_absolute_with_a_logo(client, settings):
    set_appearance(logo=PNG, logo_type="image/png")
    image = meta(get(client, "/"), "og:image")
    assert image.startswith(settings.SITE_URL + "/brand/logo?v=")


def test_session_preview(client, settings):
    session = make_session(title='Say "hi" <b>', place="Hall & Co")
    page = get(client, reverse("session_detail", args=[session.public_id]))
    assert meta(page, "og:title") == 'Say "hi" <b>'
    assert "<b>" not in page.split("</head>")[0]
    description = meta(page, "og:description")
    assert meta(page, "description") == description
    from django.utils import formats, timezone

    start = timezone.localtime(session.starts_at)
    end = timezone.localtime(session.ends_at)
    assert start.strftime("%A") in description
    assert formats.date_format(start, "DATE_FORMAT") in description
    assert f"{start:%H:%M}–{end:%H:%M}" in description
    assert "Hall & Co" in description
    assert "Hall &amp; Co" in page.split("</head>")[0]
    assert meta(page, "og:url") == f"{settings.SITE_URL}/s/{session.public_id}/"


@pytest.mark.parametrize("name", ["manage", "confirm"])
def test_personal_links_never_advertise_themselves(client, settings, name):
    signup = make_signup(make_session())
    response = client.get(reverse(name, args=[signup.token]), **EN)
    assert response.status_code == 200
    page = response.content.decode()
    assert meta(page, "og:url") == settings.SITE_URL + "/"
    assert signup.token not in page.split("</head>")[0]


def test_privacy_page(client, settings):
    settings.SIGNUP_RETENTION_DAYS = 90
    settings.PRIVACY_CONTACT = "privacy@example.ch"
    set_appearance(club_name="Familienzentrum")
    page = get(client, "/privacy/")
    assert reverse("privacy") == "/privacy/"
    assert "90" in page
    assert '<a href="mailto:privacy@example.ch">privacy@example.ch</a>' in page
    assert "Familienzentrum" in page


def test_privacy_page_has_its_own_preview(client):
    set_appearance(club_name="Elan", welcome_text="Welcome to the club")
    page = get(client, "/privacy/")
    description = "What Elan stores when you sign up, and for how long."
    assert meta(page, "og:title") == "Privacy – Elan"
    assert meta(page, "og:description") == description
    assert meta(page, "description") == description
    assert meta(page, "og:url").endswith("/privacy/")


def test_privacy_preview_escapes_the_club_name_once(client):
    set_appearance(club_name='A&B "Co" <b>')
    page = get(client, "/privacy/")
    assert "<b>" not in page and "&amp;amp;" not in page
    assert meta(page, "og:title") == 'Privacy – A&B "Co" <b>'
    assert meta(page, "og:description") == 'What A&B "Co" <b> stores when you sign up, and for how long.'
    assert '<title>Privacy – A&amp;B &quot;Co&quot; &lt;b&gt;' in page


def privacy_contact_with(**env):
    """PRIVACY_CONTACT as the settings module computes it from ``env``, spaces and all."""
    environ = {k: v for k, v in os.environ.items() if k not in ("PRIVACY_CONTACT", "DEFAULT_FROM_EMAIL")}
    environ.update(DEBUG="1", DJANGO_SETTINGS_MODULE="config.settings", **env)
    result = subprocess.run(
        [sys.executable, "-c", "from django.conf import settings; print(repr(settings.PRIVACY_CONTACT))"],
        cwd=ROOT, env=environ, capture_output=True, text=True, check=True,
    )
    return ast.literal_eval(result.stdout.strip())


def test_privacy_contact_is_empty_unless_set():
    """Ruling 2928: the setting no longer falls back to the sender; the page does, after the club."""
    assert privacy_contact_with(DEFAULT_FROM_EMAIL="x@y.ch") == ""
    assert privacy_contact_with(DEFAULT_FROM_EMAIL="x@y.ch", PRIVACY_CONTACT="") == ""
    assert privacy_contact_with(DEFAULT_FROM_EMAIL="x@y.ch", PRIVACY_CONTACT="p@y.ch") == "p@y.ch"


@pytest.mark.parametrize("setting,club,shown", [
    ("privacy@example.ch", "office@example.ch", "privacy@example.ch"),  # the setting first
    ("", "office@example.ch", "office@example.ch"),  # then the club's Email for questions
    ("", "", "sender@example.ch"),  # then the sender
])
def test_the_privacy_page_names_a_real_address(client, settings, setting, club, shown):
    """Ruling 2928: PRIVACY_CONTACT, else the club's contact address, else the sender address."""
    settings.PRIVACY_CONTACT = setting
    settings.DEFAULT_FROM_EMAIL = "sender@example.ch"
    set_appearance(contact_email=club)
    page = get(client, "/privacy/")
    [line] = [line for line in page.splitlines() if "please write to us:" in line]
    assert line.endswith(f' <a href="mailto:{shown}">{shown}</a></p>')


def test_a_privacy_contact_of_spaces_is_no_contact(client, settings):
    """Ruling 2952g: the setting is stripped, so a value of only spaces falls back to the club's
    address (and then the sender), as an empty one does."""
    assert privacy_contact_with(PRIVACY_CONTACT="   ") == ""
    assert privacy_contact_with(PRIVACY_CONTACT=" privacy@example.ch\t") == "privacy@example.ch"
    settings.PRIVACY_CONTACT = privacy_contact_with(PRIVACY_CONTACT=" \t ")
    settings.DEFAULT_FROM_EMAIL = "sender@example.ch"
    set_appearance(contact_email="office@example.ch")
    page = get(client, "/privacy/")
    [line] = [line for line in page.splitlines() if "please write to us:" in line]
    assert line.endswith(' <a href="mailto:office@example.ch">office@example.ch</a></p>')


def test_privacy_contact_with_a_name_links_to_the_address(client, settings):
    settings.PRIVACY_CONTACT = "Club Office <office@example.ch>"
    page = get(client, "/privacy/")
    assert '<a href="mailto:office@example.ch">Club Office &lt;office@example.ch&gt;</a>' in page


def test_privacy_contact_without_an_address_is_plain_text(client, settings):
    settings.PRIVACY_CONTACT = "the club office"
    page = get(client, "/privacy/")
    assert "the club office" in page and "mailto:" not in page


def test_privacy_page_explains_the_kept_device_address(client):
    from signups.ratelimit import SIGNUP_WINDOW, allow

    page = get(client, "/privacy/")
    assert "IP address" in page and "up to an hour" in page
    assert SIGNUP_WINDOW == 3600 and allow.__defaults__[1] == SIGNUP_WINDOW


def test_hostile_club_name_and_welcome_text_are_escaped_in_the_head(client):
    set_appearance(club_name='<b>&"', welcome_text='Hi <i> & "q"')
    page = get(client, "/")
    head = page.split("</head>")[0]
    name = "&lt;b&gt;&amp;&quot;"
    welcome = "Hi &lt;i&gt; &amp; &quot;q&quot;"
    assert f'<meta property="og:site_name" content="{name}">' in head
    assert f'<meta property="og:title" content="{name}">' in head
    assert f'<meta property="og:description" content="{welcome}">' in head
    assert f'<meta name="description" content="{welcome}">' in head
    assert f"<title>{name}</title>" in head
    assert "<b>" not in head and "<i>" not in head


@pytest.mark.parametrize("path", ["/", "/privacy/"])
def test_footer_links_to_privacy(client, path):
    footer = get(client, path).split('<footer class="site-footer" style="--col:64rem">')[1]  # Ruling 3424
    assert 'href="/privacy/"' in footer
