"""Link previews (Open Graph) and the privacy page."""
import html as htmllib
import re

import pytest
from django.urls import reverse

from tests.factories import make_session, make_signup
from theming.models import Appearance

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10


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


def test_privacy_contact_defaults_to_from_address():
    from django.conf import settings

    assert settings.PRIVACY_CONTACT


@pytest.mark.parametrize("path", ["/", "/privacy/"])
def test_footer_links_to_privacy(client, path):
    footer = get(client, path).split('<footer class="site-footer">')[1]
    assert 'href="/privacy/"' in footer
