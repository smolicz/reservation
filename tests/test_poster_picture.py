"""The session picture as a band on the printable poster."""
import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups.models import SessionPicture
from signups.pictures import picture_url
from tests.factories import make_picture, make_session

pytestmark = pytest.mark.django_db


def poster(client, s, query=""):
    return client.get(reverse("admin:signups_session_poster", args=[s.pk]) + query)


def with_picture(**kwargs):
    s = make_session()
    pic = make_picture(s, **kwargs)
    return s, SessionPicture.objects.get(pk=pic.pk)


def test_band_has_large_url_size_position_and_alt(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s, pic = with_picture(focus="top", description="Players at the board")
    html = poster(admin_client, s).content.decode()
    url = picture_url(s.public_id, "large", pic.updated_at)
    tag = re.search(r'<div class="poster-picture"><img [^>]*>', html).group(0)
    assert f'src="{url}"' in tag
    assert f'width="{pic.width}"' in tag and f'height="{pic.height}"' in tag
    assert 'style="object-position:center top"' in tag
    assert 'alt="Players at the board"' in tag
    assert html.index('<header class="bar"') < html.index('<div class="poster-picture">') < html.index("<h1")


def test_alt_is_empty_without_description(admin_client):
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    assert re.search(r'<div class="poster-picture"><img [^>]* alt=""', html)


def test_toolbar_offers_print_without_picture(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    assert '<a href="?picture=0">Print without picture</a>' in html
    assert "Print with picture" not in html
    toolbar = html[html.index('<nav class="toolbar"'):html.index("</nav>")]
    assert toolbar.index("Back to the session") < toolbar.index("Print without picture") < toolbar.index("data-print")


def test_picture_zero_removes_band_and_offers_print_with(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s, _ = with_picture()
    html = poster(admin_client, s, "?picture=0").content.decode()
    assert '<div class="poster-picture">' not in html
    assert '<a href="?">Print with picture</a>' in html
    assert "Print without picture" not in html


def test_no_picture_no_band_no_toggle(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    html = poster(admin_client, make_session()).content.decode()
    assert '<div class="poster-picture">' not in html
    assert "Print without picture" not in html and "Print with picture" not in html


def test_cancelled_has_no_band_and_no_toggle(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(cancelled_at=timezone.now())
    make_picture(s)
    html = poster(admin_client, s).content.decode()
    assert '<div class="poster-picture">' not in html
    assert "Print without picture" not in html and "Print with picture" not in html


def test_picture_bytes_are_never_loaded(admin_client):
    s, _ = with_picture()
    with CaptureQueriesContext(connection) as ctx:
        assert poster(admin_client, s).status_code == 200
    picture_queries = [q["sql"] for q in ctx.captured_queries if "signups_sessionpicture" in q["sql"]]
    assert picture_queries
    for sql in picture_queries:
        assert '"large"' not in sql and '"small"' not in sql


def test_band_css_rules(admin_client):
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    assert ".poster-picture { flex: 0 100 50mm; min-height: 30mm; margin-top: 6mm; container-type: size; }" in html
    assert (".poster-picture img { display: block; width: 100%; height: 100%; "
            "object-fit: cover; border-radius: var(--radius); }") in html


def test_print_rules_let_the_band_shrink_and_vanish(admin_client):
    """`.sheet > * { flex-shrink: 0 }` in print would otherwise stop the band from shrinking."""
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    assert ".sheet > .poster-picture { flex-shrink: 100; min-height: 0; }" in html
    assert "@container (max-height: 25mm) { .poster-picture img { display: none; } }" in html
