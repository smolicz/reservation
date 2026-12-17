import re
from html import unescape

import pytest
from django.contrib.auth.models import Permission, User

from theming.models import Appearance
from theming.palette import build_palettes

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10
CHANGE_URL = "/admin/theming/appearance/1/change/"
EMAIL_URL = "/admin/theming/appearance/preview/email/"


def staff_client(client, *codenames):
    user = User.objects.create_user("helper", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="theming", codename__in=codenames)
    )
    client.force_login(user)
    return client


def test_email_preview_url_name():
    from django.urls import reverse

    assert reverse("admin:theming_appearance_email_preview") == EMAIL_URL


def test_anonymous_is_sent_to_login(client):
    response = client.get(EMAIL_URL)
    assert response.status_code == 302
    assert response["Location"].startswith("/admin/login/")


def test_staff_without_permission_is_refused(client):
    assert staff_client(client).get(EMAIL_URL).status_code == 403


def test_view_only_staff_may_look(client):
    Appearance.load()
    response = staff_client(client, "view_appearance").get(EMAIL_URL)
    assert response.status_code == 200
    assert response["X-Frame-Options"] == "SAMEORIGIN"


def test_post_is_not_allowed(admin_client):
    assert admin_client.post(EMAIL_URL).status_code == 405


def test_preview_uses_the_colour_from_the_query_string(admin_client):
    Appearance.load()
    html = admin_client.get(EMAIL_URL, {"accent": "#a23b72"}).content.decode()
    light = build_palettes("#a23b72")[0]
    assert light.accent in html
    assert build_palettes("#1f6f5c")[0].accent not in html
    assert "Anna" in html and "Spielnachmittag" in html
    assert "2 adults" in html or "2 Erwachsene" in html  # the site's words (Ruling 3603)


def test_preview_links_go_nowhere(admin_client):
    html = admin_client.get(EMAIL_URL).content.decode()
    hrefs = re.findall(r'href="([^"]*)"', html)
    # "Open map" is a real link (the sample session has a place, so it searches Google Maps).
    hrefs = [h for h in hrefs if not h.startswith("https://www.google.com/maps/search/")]
    assert hrefs and set(hrefs) == {"#"}
    assert "http" not in " ".join(hrefs)


def test_preview_uses_the_relative_logo_url(admin_client, settings):
    settings.SITE_URL = "https://club.example"
    appearance = Appearance.load()
    appearance.logo, appearance.logo_type = PNG, "image/png"
    appearance.save()
    html = admin_client.get(EMAIL_URL).content.decode()
    assert re.search(r'<img src="/brand/logo\?v=\d+"', html)
    assert "club.example" not in html


def test_preview_without_logo_shows_the_club_name(admin_client):
    appearance = Appearance.load()
    appearance.club_name = "Spielgruppe"
    appearance.save()
    html = admin_client.get(EMAIL_URL).content.decode()
    assert "<img" not in html and "Spielgruppe" in html


def test_change_page_frames_the_email_sandboxed(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    frames = [m for m in re.findall(r"<iframe[^>]*>", html) if "preview/email/" in m]
    assert len(frames) == 1
    frame = frames[0]
    assert 'sandbox="allow-same-origin"' in frame
    assert "allow-scripts" not in html
    assert "data-fit-height" in frame
    others = [m for m in re.findall(r"<iframe[^>]*>", html) if "preview/email/" not in m]
    assert len(others) == 2
    assert all("sandbox" not in m and "data-fit-height" not in m for m in others)
    assert 'data-preview-mode="light"' in frame
    assert f'data-preview-url="{EMAIL_URL}"' in frame
    assert 'title="Preview, confirmation email"' in frame
    assert re.search(r'\ssrc="' + EMAIL_URL + r'\?', unescape(frame))
    assert "appearance-preview-email" in html
