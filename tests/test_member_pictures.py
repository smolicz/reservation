import re
from pathlib import Path

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups.pictures import picture_url
from tests.factories import make_picture, make_session, make_signup

pytestmark = pytest.mark.django_db

CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"
NAME = re.compile(r"view-transition-name:([^;\"]+)")


@pytest.fixture(autouse=True)
def english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.SITE_URL = "https://club.example"


def get(client, path):
    response = client.get(path, HTTP_ACCEPT_LANGUAGE="en")
    assert response.status_code == 200
    return response.content.decode()


def detail(client, session):
    return get(client, reverse("session_detail", args=[session.public_id]))


def test_thumbnail_only_for_sessions_with_a_picture(client):
    plain = make_session(title="Plain")
    pictured = make_session(title="Pictured")
    picture = make_picture(pictured, focus="top")
    html = get(client, "/")
    assert html.count("session-thumb") == 1
    img = re.search(r"<img class=\"session-thumb\"[^>]*>", html).group(0)
    assert 'alt=""' in img
    assert 'loading="lazy"' in img and 'decoding="async"' in img
    assert f'src="{picture_url(pictured.public_id, "small", picture.updated_at).replace("&", "&amp;")}"' in img
    assert f'width="{picture.small_width}" height="{picture.small_width}"' in img
    assert "object-position:center top" in img
    assert f"view-transition-name:pic-{pictured.public_id}" in img
    assert "view-transition-class:session-picture" in img
    assert f"pic-{plain.public_id}" not in html


def test_home_headcounts_unchanged_with_pictures(client):
    a = make_session(title="A", max_people=10)
    b = make_session(title="B", max_people=10)
    make_picture(a)
    for s in (a, b):
        make_signup(s, adults=2, children=1)
        make_signup(s, adults=1, children=0)
    html = get(client, "/")
    assert html.count("6 places left") == 2


def test_home_selects_no_picture_bytes(client):
    make_picture(make_session())
    with CaptureQueriesContext(connection) as ctx:
        get(client, "/")
    assert "session-thumb" in get(client, "/")
    for q in ctx.captured_queries:
        assert not re.search(r'"signups_sessionpicture"\."(large|small)"', q["sql"])


def test_detail_selects_no_picture_bytes(client):
    s = make_session()
    make_picture(s)
    with CaptureQueriesContext(connection) as ctx:
        html = detail(client, s)
    assert "session-hero" in html
    for q in ctx.captured_queries:
        assert not re.search(r'"signups_sessionpicture"\."(large|small)"', q["sql"])


def test_hero_has_description_srcset_and_sizes(client):
    s = make_session()
    p = make_picture(s, description="Children building a tower", focus="bottom")
    html = detail(client, s)
    img = re.search(r"<img class=\"session-hero\"[^>]*>", html).group(0)
    small = picture_url(s.public_id, "small", p.updated_at).replace("&", "&amp;")
    large = picture_url(s.public_id, "large", p.updated_at).replace("&", "&amp;")
    assert f'src="{large}"' in img
    assert f'srcset="{small} {p.small_width}w, {large} {p.width}w"' in img
    assert 'sizes="(min-width: 36rem) 34rem, calc(100vw - 2rem)"' in img
    assert f'width="{p.width}" height="{p.height}"' in img
    assert 'alt="Children building a tower"' in img
    assert 'fetchpriority="high"' in img and "lazy" not in img
    assert "object-position:center bottom" in img
    assert f"view-transition-name:pic-{s.public_id}" in img
    assert html.index("session-hero") < html.index("<h1>")
    assert "is-cancelled" not in img


def test_hero_without_description_has_empty_alt(client):
    s = make_session()
    make_picture(s)
    assert 'alt=""' in re.search(r"<img class=\"session-hero\"[^>]*>", detail(client, s)).group(0)


def test_cancelled_session_hero_is_greyscale(client):
    s = make_session(cancelled_at=timezone.now())
    make_picture(s)
    assert 'class="session-hero is-cancelled"' in detail(client, s)


def test_no_picture_no_hero(client):
    s = make_session()
    html = detail(client, s)
    assert "session-hero" not in html
    assert "twitter:card" not in html


def test_other_session_pages_show_no_hero(client):
    s = make_session()
    make_picture(s)
    signup = make_signup(s)
    for path in (
        reverse("signup_sent", args=[s.public_id]),
        reverse("manage", args=[signup.token]),
        reverse("confirm", args=[signup.token]),
    ):
        assert "session-hero" not in get(client, path)


def test_og_tags_with_a_picture(client):
    s = make_session()
    p = make_picture(s, description="A tower")
    html = detail(client, s)
    small = picture_url(s.public_id, "small", p.updated_at).replace("&", "&amp;")
    assert f'<meta property="og:image" content="https://club.example{small}">' in html
    assert html.count('property="og:image"') == 1
    assert f'<meta property="og:image:width" content="{p.small_width}">' in html
    assert f'<meta property="og:image:height" content="{p.small_height}">' in html
    assert '<meta property="og:image:alt" content="A tower">' in html
    assert '<meta name="twitter:card" content="summary_large_image">' in html


def test_og_alt_omitted_when_not_described(client):
    s = make_session()
    make_picture(s)
    assert "og:image:alt" not in detail(client, s)


def test_no_picture_means_no_picture_meta(client):
    html = get(client, "/")
    assert "og:image:width" not in html and "twitter:card" not in html
    assert "og:image:width" not in detail(client, make_session())


def test_hostile_description_is_escaped(client):
    s = make_session()
    make_picture(s, description='"><script>alert(1)</script>')
    html = detail(client, s)
    assert "<script>alert(1)" not in html
    assert html.count("&lt;script&gt;alert(1)") >= 2  # alt and og:image:alt


def test_transition_names_unique_per_page(client):
    a = make_session(title="A")
    b = make_session(title="B")
    make_picture(a)
    make_picture(b)
    home = get(client, "/")
    names = NAME.findall(home)
    assert len(names) == len(set(names)) == 4
    page = detail(client, a)
    names = NAME.findall(page)
    assert sorted(names) == sorted([f"date-{a.public_id}", f"pic-{a.public_id}"])


def test_css_rules():
    css = CSS.read_text()
    assert len(css.encode()) <= 12333 + 1024
    block = re.search(r"@media \(prefers-reduced-motion: no-preference\) \{(.*?)\n\}", css, re.S).group(1)
    assert "::view-transition-old(*.session-picture)" in block
    assert "object-fit: cover" in block
    assert "pic-" not in css.split("@media (prefers-reduced-motion")[0]
    printed = css.split("@media print")[1]
    assert ".session-thumb" in printed and ".session-hero" not in printed
