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


def block(html, opening):
    """The body of the CSS block that starts with ``opening`` (balanced braces)."""
    at = html.index(opening) + len(opening)
    depth, i = 1, at
    while depth:
        depth += {"{": 1, "}": -1}.get(html[i], 0)
        i += 1
    return html[at:i - 1]


def test_band_css_rules(admin_client):
    """The 6 mm gap above the picture is inside the band (Ruling 158): a band that gives
    way takes its gap along instead of leaving 6 mm of text space empty."""
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    assert ".poster-picture { flex: 0 100 56mm; min-height: 36mm; container-type: size; }" in html
    img = block(html, ".poster-picture img {")
    assert "height: calc(100% - 6mm); margin-top: 6mm;" in img
    assert "object-fit: cover;" in img


def test_print_rules_let_the_band_shrink_and_vanish(admin_client):
    """`.sheet > * { flex-shrink: 0 }` would otherwise stop the band from shrinking."""
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    shared = block(html, "@media print, screen and (min-width: 53rem) {")
    assert ".sheet > * { flex-shrink: 0; }" in shared
    assert ".sheet > .poster-picture { flex-shrink: 100; min-height: 0; }" in shared
    assert shared.index("flex-shrink: 0") < shared.index("flex-shrink: 100")
    assert "@container (max-height: 31mm) { .poster-picture img { display: none; } }" in shared


def test_wide_screen_preview_is_the_printed_page(admin_client):
    """Ruling 159: on a wide screen the sheet has the printed content height and the same
    title sizes and shrink rules, so the preview shows whether the picture prints."""
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    screen = block(html, "@media screen and (min-width: 53rem) {")
    assert ".sheet { height: 296mm; aspect-ratio: auto; padding: 15mm; overflow: hidden; }" in screen
    printed = block(html, "@media print {")
    assert "height: 266mm;" in printed  # 296 mm less 2 x 15 mm padding
    shared = block(html, "@media print, screen and (min-width: 53rem) {")
    for rule in (".info { flex-shrink: 1; min-height: 0; overflow: hidden; }",
                 "h1 { font-size: 44pt; }", "h1.long { font-size: 30pt; }"):
        assert rule in shared
        assert rule not in printed  # one copy, shared by paper and preview


def test_description_gives_room_to_the_picture(admin_client):
    """Ruling 160: beside a picture the description keeps 6 lines (4 under a long title),
    so an ordinary poster keeps its picture; the long-title rule also holds with the
    example notice between title and details."""
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    clamps = block(html, "@media print, (min-width: 40.01rem) {")
    assert ".description { -webkit-line-clamp: 9; }" in clamps
    assert "h1.long ~ .info .description { -webkit-line-clamp: 5; }" in clamps
    assert ".poster-picture ~ .info .description { -webkit-line-clamp: 6; }" in clamps
    assert ".poster-picture ~ h1.long ~ .info .description { -webkit-line-clamp: 4; }" in clamps
    order = [clamps.index(r) for r in (".description { -webkit-line-clamp: 9",
                                       "h1.long ~ .info .description",
                                       ".poster-picture ~ .info .description",
                                       ".poster-picture ~ h1.long ~ .info .description")]
    assert order == sorted(order)


def test_toolbar_keeps_links_together_and_print_at_the_end(admin_client):
    s, _ = with_picture()
    html = poster(admin_client, s).content.decode()
    toolbar = block(html, ".toolbar {")
    assert "space-between" not in toolbar
    assert "margin-left: auto;" in block(html, ".toolbar button {")
