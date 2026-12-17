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
    # The small file's real size: CSS sets the shape, and without CSS nothing is stretched.
    assert f'width="{picture.small_width}" height="{picture.small_height}"' in img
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


def picture_queries(ctx):
    """The queries that read the picture table; none may select the picture bytes."""
    read = [q["sql"] for q in ctx.captured_queries if '"signups_sessionpicture"' in q["sql"]]
    for sql in read:
        assert not re.search(r'"signups_sessionpicture"\."(large|small)"', sql), sql
    return read


def test_home_selects_no_picture_bytes(client):
    make_picture(make_session())
    with CaptureQueriesContext(connection) as ctx:
        html = get(client, "/")
    assert "session-thumb" in html
    assert len(picture_queries(ctx)) == 1  # joined into the session query


def test_detail_selects_no_picture_bytes(client):
    s = make_session()
    make_picture(s)
    with CaptureQueriesContext(connection) as ctx:
        html = detail(client, s)
    assert "session-hero" in html
    # Its own picture, and the facts joined into the list of more sessions (Ruling 496).
    assert len(picture_queries(ctx)) == 2


def test_a_new_picture_gets_a_new_address(client):
    """Browsers keep pictures for long, so a replaced picture must not reuse the old address."""
    s = make_session()
    first = make_picture(s)
    old_home, old_detail = get(client, "/"), detail(client, s)
    second = make_picture(s, size=(1600, 900))
    assert second.updated_at > first.updated_at
    old_url = picture_url(s.public_id, "small", first.updated_at).replace("&", "&amp;")
    new_url = picture_url(s.public_id, "small", second.updated_at).replace("&", "&amp;")
    assert old_url != new_url
    assert old_url in old_home and old_url in old_detail
    new_home, new_detail = get(client, "/"), detail(client, s)
    assert new_url in new_home and new_url in new_detail
    assert old_url not in new_home and old_url not in new_detail


def test_hero_has_description_srcset_and_sizes(client):
    s = make_session()
    p = make_picture(s, description="Children building a tower", focus="bottom")
    html = detail(client, s)
    img = re.search(r"<img class=\"session-hero\"[^>]*>", html).group(0)
    small = picture_url(s.public_id, "small", p.updated_at).replace("&", "&amp;")
    large = picture_url(s.public_id, "large", p.updated_at).replace("&", "&amp;")
    assert f'src="{large}"' in img
    assert f'srcset="{small} {p.small_width}w, {large} {p.width}w"' in img
    # From 60rem the left column's width, where there is a card (Ruling 3452g).
    assert 'sizes="(min-width: 60rem) min(45rem, calc(100vw - 26rem)), (min-width: 36rem) 34rem, calc(100vw - 2rem)"' in img
    assert f'width="{p.width}" height="{p.height}"' in img
    assert 'alt="Children building a tower"' in img
    assert 'fetchpriority="high"' in img and "lazy" not in img
    assert "object-position:center bottom" in img
    assert f"view-transition-name:pic-{s.public_id}" in img
    assert html.index("session-hero") < html.index("<h1>")
    assert "is-cancelled" not in img


def test_a_picture_smaller_than_the_small_size_has_no_duplicate_srcset(client):
    """HTML allows one candidate per width; both files are the same size here."""
    s = make_session()
    p = make_picture(s, size=(600, 400))
    assert (p.width, p.small_width) == (600, 600)
    img = re.search(r"<img class=\"session-hero[^>]*>", detail(client, s)).group(0)
    assert "srcset" not in img and "sizes=" not in img
    assert 'width="600" height="400"' in img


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
    # Not cancelled, it previews as its link card (Ruling 178); cancelled, without a cover, as nothing.
    assert "twitter:card" not in detail(client, make_session(cancelled_at=timezone.now()))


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
    assert "og:image:width" not in detail(client, make_session(cancelled_at=timezone.now()))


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
    # B's row among the more sessions has no picture and no names (Rulings 517, 577).
    assert sorted(names) == sorted([f"date-{a.public_id}", f"pic-{a.public_id}"])


def test_css_rules():
    css = CSS.read_text()
    assert len(css.encode()) <= 20200  # the shared budget (Ruling 112; Ruling 514 400 for the notice; Ruling 440, rounds 32 and 35 400, rounds 24 and 26's reviews added 500, round 26 500, round 24 1000, round 23 1900, round 8 300, round 7 600; Ruling 551 400 for the more sessions, shared with printing always light (Ruling 545b))
    block = re.search(r"@media \(prefers-reduced-motion: no-preference\) \{(.*?)\n\}", css, re.S).group(1)
    assert "::view-transition-old(*.session-picture)" in block
    assert "object-fit: cover" in block
    assert "pic-" not in css.split("@media (prefers-reduced-motion")[0]
    printed = css.split("@media print")[1]
    assert ".session-thumb" in printed and ".session-hero" not in printed


def rule(css, selector):
    return re.search(re.escape(selector) + r" \{([^}]*)\}", css).group(1)


def test_pictures_are_cropped_not_stretched():
    css = CSS.read_text()
    strip = rule(css, ".session-thumb")
    assert "aspect-ratio: 3 / 1" in strip and "object-fit: cover" in strip and "height: auto" in strip
    hero = rule(css, ".session-hero")
    assert "aspect-ratio: 16 / 9" in hero and "object-fit: cover" in hero and "height: auto" in hero
    wide = css.split("@media (min-width: 32rem)")[1].split("\n}")[0]
    assert "aspect-ratio: 1" in rule(wide, ".session-thumb")
    assert "flex-wrap: nowrap" in rule(wide, ".session-card:has(.session-thumb)")
    assert "filter: grayscale(1)" in rule(css, ".session-hero.is-cancelled")


def test_the_picture_moves_beside_the_text_only_with_room_to_spare():
    # Beside the date tile and the picture, the text needs about 16rem; below
    # 32rem (big phones of 412 to 430 px) the title and the places pill broke
    # over several lines, so the picture stays on top there (Ruling 85).
    css = CSS.read_text()
    assert "@media (min-width: 26rem)" not in css
    assert css.count("@media (min-width: 32rem) {") == 1
