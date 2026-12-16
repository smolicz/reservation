"""The cover picture on the home page and in link previews."""
import re
from pathlib import Path

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from signups.pictures import process
from tests.factories import jpeg_bytes, make_picture, make_session, make_signup
from tests.test_design import css_rule
from theming.models import Appearance

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
SITE_CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


def set_cover(size=(2400, 900), **fields):
    appearance = Appearance.objects.defer("logo", "cover_large", "cover_small").get_or_create(pk=1)[0]
    appearance.set_cover(process(jpeg_bytes(size)))
    for name, value in fields.items():
        setattr(appearance, name, value)
    appearance.save()
    return appearance


def page(client, path="/"):
    response = client.get(path, **EN)
    assert response.status_code == 200
    return response.content.decode()


def meta(html, key):
    found = re.findall(r'<meta (?:property|name)="%s" content="([^"]*)">' % re.escape(key), html)
    return found[0] if found else None


def band(html):
    match = re.search(r'<div class="cover">(.*?)</div>', html, re.S)
    return match.group(1) if match else None


def test_band_comes_before_main_with_an_empty_alt_and_the_focus(client):
    set_cover(cover_focus="bottom")
    html = page(client)
    assert 0 < html.index('<div class="cover">') < html.index("<main")
    assert html.index("</header>") < html.index('<div class="cover">')
    img = band(html)
    assert 'alt=""' in img and 'fetchpriority="high"' in img and 'decoding="async"' in img
    assert 'sizes="100vw"' in img and 'style="object-position: center bottom"' in img
    assert 'src="/brand/cover/small.jpg?v=' in img
    assert 'width="1600"' in img and 'height="600"' in img
    assert 'view-transition-name' not in img


def test_srcset_only_when_the_large_file_is_larger(client):
    set_cover()
    img = band(page(client))
    assert re.search(r'srcset="/brand/cover/small\.jpg\?v=\d+ 640w, /brand/cover/large\.jpg\?v=\d+ 1600w"', img)
    set_cover(size=(600, 300))  # no larger than the small file
    assert "srcset" not in band(page(client))


def test_welcome_card_sits_over_the_cover(client):
    set_cover()
    Appearance.objects.filter(pk=1).update(welcome_text="Hello all")
    cache.clear()
    assert 'class="card welcome welcome-over-cover"' in page(client)


def test_welcome_card_with_a_logo_sits_over_the_cover(client):
    set_cover()
    Appearance.objects.filter(pk=1).update(logo=b"\x89PNG\r\n\x1a\n" + b"0" * 10, logo_type="image/png")
    cache.clear()
    assert 'class="card welcome welcome-over-cover"' in page(client)


def test_cover_without_logo_or_welcome_text_has_no_card_and_no_class(client):
    set_cover()
    html = page(client)
    assert band(html) and "welcome" not in html


def test_without_a_cover_there_is_no_band_and_no_class(client):
    Appearance.objects.filter(pk=1).delete()
    Appearance.objects.create(pk=1, welcome_text="Hello all")
    html = page(client)
    assert 'class="cover"' not in html and "welcome-over-cover" not in html
    assert 'class="card welcome"' in html


def test_other_pages_never_show_the_band(client):
    set_cover()
    session = make_session()
    signup = make_signup(session)
    paths = [reverse("session_detail", args=[session.public_id]), "/privacy/",
             reverse("manage", args=[signup.token])]
    for path in paths:
        assert 'class="cover"' not in page(client, path), path


def test_home_og_image_is_the_small_cover(client, settings):
    appearance = set_cover()
    html = page(client)
    image = meta(html, "og:image")
    assert image.startswith(settings.SITE_URL + "/brand/cover/small.jpg?v=")
    assert meta(html, "og:image:width") == str(appearance.cover_small_width)
    assert meta(html, "og:image:height") == str(appearance.cover_small_height)
    assert meta(html, "twitter:card") == "summary_large_image"
    assert meta(html, "og:image:alt") is None


def test_session_with_its_own_picture_keeps_it(client):
    set_cover()
    session = make_session()
    make_picture(session)
    html = page(client, reverse("session_detail", args=[session.public_id]))
    assert f"/s/{session.public_id}/picture/" in meta(html, "og:image")
    assert "cover" not in meta(html, "og:image")


def test_cancelled_session_without_a_picture_uses_the_cover(client):
    # A session that is not cancelled previews as its link card (Ruling 178).
    set_cover()
    session = make_session(cancelled_at=timezone.now())
    html = page(client, reverse("session_detail", args=[session.public_id]))
    assert "/brand/cover/small.jpg?v=" in meta(html, "og:image")
    assert meta(html, "twitter:card") == "summary_large_image"


def test_cover_wins_over_the_logo_and_the_logo_stays_without_a_cover(client):
    Appearance.objects.create(pk=1, logo=b"\x89PNG\r\n\x1a\n" + b"0" * 10, logo_type="image/png")
    assert "/brand/logo?v=" in meta(page(client), "og:image")
    assert meta(page(client), "twitter:card") is None
    set_cover()
    assert "/brand/cover/small.jpg?v=" in meta(page(client), "og:image")


def test_the_css_rules():
    css = SITE_CSS.read_text(encoding="utf-8")
    assert "height: clamp(8rem, 30vw, 20rem)" in css_rule(css, ".cover")
    assert "overflow: hidden" in css_rule(css, ".cover")
    assert "background: var(--border)" in css_rule(css, ".cover")
    assert "object-fit: cover" in css_rule(css, ".cover img")
    over = css_rule(css, ".welcome-over-cover")
    assert "position: relative" in over and "margin-top: -3rem" in over
    dark = re.search(r"@media screen and \(prefers-color-scheme: dark\) \{.*?\n\}\n", css, re.S).group(0)
    assert ":root:not([data-mode=\"light\"]) .cover img { filter: brightness(.85); }" in dark
    printing = css.split("@media print", 1)[1]
    assert ".cover" in printing and "display: none" in printing
    assert ".welcome-over-cover { margin-top: 0; }" in printing
    assert "background: var(--card)" in css_rule(css, ".card")
    assert SITE_CSS.stat().st_size <= 20_200
