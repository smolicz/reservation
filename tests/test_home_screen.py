"""On the home screen: the app manifest and the icons drawn from the saved appearance
(Rulings 126–134, §8)."""
import io
import json
import math
import re
import warnings
from datetime import datetime, timezone as dt_timezone

import pytest
from django.contrib.auth.models import Permission, User
from django.core.cache import cache
from django.utils.html import escape
from PIL import Image, ImageChops, ImageColor

from signups import messages
from tests.factories import make_session, make_signup
from theming import fonts, icons
from theming.icons import ICONS, render_icon
from theming.models import Appearance
from theming.theme import current_theme

pytestmark = pytest.mark.django_db

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
LOGO_INK = "#c0392b"
KINDS = list(ICONS)
SIZES = {"apple": 180, "icon-192": 192, "icon-512": 512, "maskable-512": 512}


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


def opened(png: bytes) -> Image.Image:
    assert png.startswith(PNG_MAGIC)
    image = Image.open(io.BytesIO(png))
    image.load()
    return image


def rgb(colour: str) -> tuple[int, int, int]:
    return ImageColor.getrgb(colour)


def ink_box(image: Image.Image, tile: str):
    """The box of the pixels that differ from the tile colour by more than 64 (§8.13)."""
    flat = Image.new("RGBA", image.size, rgb(tile) + (255,))
    flat.alpha_composite(image.convert("RGBA"))
    red, green, blue = ImageChops.difference(flat.convert("RGB"), Image.new("RGB", image.size, rgb(tile))).split()
    most = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    return most.point(lambda value: 255 if value > 64 else 0).getbbox()


def assert_in_content_box(box, size: int, shape: str):
    """Centred within 3 % of the size, inside the 70 % × 52 % box (1 px slack), and for
    maskable with every corner inside the 62 % circle."""
    left, top, right, bottom = box
    assert abs((left + right) / 2 - size / 2) <= 0.03 * size, box
    assert abs((top + bottom) / 2 - size / 2) <= 0.03 * size, box
    assert right - left <= 0.70 * size + 1, box
    assert bottom - top <= 0.52 * size + 1, box
    assert left >= 0.15 * size - 1 and right <= 0.85 * size + 1, box
    assert top >= 0.24 * size - 1 and bottom <= 0.76 * size + 1, box
    if shape == "maskable":
        for x in (left, right):
            for y in (top, bottom):
                assert math.hypot(x - size / 2, y - size / 2) <= 0.31 * size + 1, box


def assert_fills_content_box(box, size: int, shape: str):
    """Fitted, not just inside: the box touches at least one of its limits (within 3 %)."""
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    reached = [width >= 0.67 * size, height >= 0.49 * size]
    if shape == "maskable":
        reached.append(math.hypot(width, height) >= 0.59 * size)
    assert any(reached), box


def logo_bytes(size=(200, 100), colour=LOGO_INK, fmt="PNG", mode="RGB", **save_kwargs) -> bytes:
    out = io.BytesIO()
    Image.new(mode, size, colour).save(out, format=fmt, **save_kwargs)
    return out.getvalue()


# ---- The icons (Rulings 126–128, 133) ----

def test_the_four_icons():
    assert ICONS == {
        "apple": (180, "full"),
        "icon-192": (192, "rounded"),
        "icon-512": (512, "rounded"),
        "maskable-512": (512, "maskable"),
    }


@pytest.mark.parametrize("kind,mode", [
    ("apple", "RGB"), ("icon-192", "RGBA"), ("icon-512", "RGBA"), ("maskable-512", "RGB"),
])
@pytest.mark.parametrize("with_logo", [False, True])
def test_each_icon_is_a_png_of_its_size_and_mode(kind, mode, with_logo):
    image = opened(render_icon(current_theme(), logo_bytes() if with_logo else None, kind))
    assert image.format == "PNG"
    assert image.size == (SIZES[kind], SIZES[kind])
    assert image.mode == mode


@pytest.mark.parametrize("kind", ["apple", "maskable-512"])
def test_apple_and_maskable_are_opaque_squares_in_the_club_colour(kind):
    set_appearance(accent="#a23b72")
    theme = current_theme()
    image = opened(render_icon(theme, None, kind))
    size = image.width
    for corner in ((0, 0), (size - 1, 0), (0, size - 1), (size - 1, size - 1)):
        assert image.getpixel(corner) == rgb(theme.light.accent)


@pytest.mark.parametrize("kind", ["icon-192", "icon-512"])
def test_rounded_icons_have_transparent_corners(kind):
    theme = current_theme()
    image = opened(render_icon(theme, None, kind))
    size = image.width
    for corner in ((0, 0), (size - 1, 0), (0, size - 1), (size - 1, size - 1)):
        assert image.getpixel(corner)[3] == 0
    # Inside the 22 % radius: still transparent just off the corner's diagonal.
    assert image.getpixel((round(0.03 * size), round(0.03 * size)))[3] == 0
    assert image.getpixel((size // 2, size // 2))[3] == 255
    assert image.getpixel((size // 2, 1))[3] == 255  # the straight edge reaches the border
    assert image.getpixel((size // 2, 2))[:3] == rgb(theme.light.accent)


@pytest.mark.parametrize("kind", ["icon-192", "icon-512"])
def test_the_corner_radius_is_22_percent(kind):
    # Along the diagonal the corner's arc crosses at r·(1 − 1/√2) from the edge: with
    # r = 0.22·S that is 0.0644·S (15 % would give 0.044·S, 30 % 0.088·S).
    image = opened(render_icon(current_theme(), None, kind))
    size = image.width
    first = next(i for i in range(size) if image.getpixel((i, i))[3] >= 128)
    assert abs(first + 0.5 - 0.22 * size * (1 - 1 / math.sqrt(2))) <= 1
    # The straight edges start where the arcs end.
    assert image.getpixel((round(0.25 * size), 0))[3] == 255
    assert image.getpixel((0, round(0.25 * size)))[3] == 255
    assert image.getpixel((round(0.15 * size), 0))[3] < 255


def test_the_letter_is_the_on_accent_colour_on_the_accent():
    set_appearance(accent="#f2b705", club_name="Waldkinder")
    theme = current_theme()
    image = opened(render_icon(theme, None, "apple"))
    colours = sorted(image.getcolors(maxcolors=180 * 180), reverse=True)
    assert colours[0][1] == rgb(theme.light.accent)
    assert colours[1][1] == rgb(theme.light.on_accent)
    assert ink_box(image, theme.light.accent) is not None


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("name", ["Quartierverein", "Jugendtreff", "Waldkinder", "gartenclub", "Ölberg", "1. FC"])
def test_the_letter_is_fitted_and_centred_by_its_ink(kind, name):
    set_appearance(club_name=name)
    theme = current_theme()
    size, shape = ICONS[kind]
    box = ink_box(opened(render_icon(theme, None, kind)), theme.light.accent)
    assert_in_content_box(box, size, shape)
    assert_fills_content_box(box, size, shape)


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("letter", ["g", "Q", "J", "W"])
@pytest.mark.parametrize("stem", sorted({fonts.stem_for(key) for key in Appearance.Font.values}))
def test_any_letter_sits_in_the_optical_middle(kind, letter, stem):
    # Descenders and wide letters: the ink box, not the line box, is centred (§8.4).
    size, shape = ICONS[kind]
    image = icons.letter_tile(letter, stem, "#1f6f5c", "#ffffff", size, shape)
    box = ink_box(image, "#1f6f5c")
    assert_in_content_box(box, size, shape)
    assert_fills_content_box(box, size, shape)


@pytest.mark.parametrize("key", [*Appearance.Font.values, "gone"])
def test_the_letter_is_bold_in_the_club_font(monkeypatch, key):
    set_appearance(club_name="Sonnenberg")
    Appearance.objects.filter(pk=1).update(font=key)
    cache.clear()
    fonts.has_glyph(fonts.stem_for(key), "S")  # the glyph check, cached: the spy sees the drawing
    calls = []
    real = fonts.load

    def spy(*args):
        calls.append(args)
        return real(*args)

    monkeypatch.setattr(fonts, "load", spy)
    kind = "maskable-512"
    box = ink_box(opened(render_icon(current_theme(), None, kind)), current_theme().light.accent)
    assert {call[0] for call in calls} == {fonts.stem_for(key)}
    assert {call[1] for call in calls} == {"latin"}
    assert {call[3] for call in calls} == {700}
    assert_in_content_box(box, *ICONS[kind])


def test_a_letter_from_the_latin_ext_file(monkeypatch):
    set_appearance(club_name="Łódź")
    fonts.has_glyph(fonts.stem_for(Appearance.load().font), "Ł")  # cached: the spy sees the drawing
    calls = []
    real = fonts.load

    def spy(*args):
        calls.append(args)
        return real(*args)

    monkeypatch.setattr(fonts, "load", spy)
    box = ink_box(opened(render_icon(current_theme(), None, "apple")), current_theme().light.accent)
    assert {call[1] for call in calls} == {"latin-ext"}
    assert_in_content_box(box, *ICONS["apple"])


def same_picture(first: bytes, second: bytes) -> bool:
    difference = ImageChops.difference(opened(first).convert("RGBA"), opened(second).convert("RGBA"))
    return difference.getbbox(alpha_only=False) is None


def test_an_empty_club_name_draws_the_installation_name(settings):
    settings.CLUB_NAME = "Zebra"
    set_appearance(club_name="")
    empty = render_icon(current_theme(), None, "apple")
    set_appearance(club_name="Zebra")
    assert same_picture(empty, render_icon(current_theme(), None, "apple"))
    set_appearance(club_name="Affe")
    assert not same_picture(empty, render_icon(current_theme(), None, "apple"))


@pytest.mark.parametrize("name", ["🎉", "Жуки", "日本クラブ", "مرحبا", "Ƈolor", "ƀad"])
def test_a_name_the_fonts_cannot_draw_gives_a_question_mark(name):
    # No letter at all, or one neither file has: never the fonts' empty box (§8.4).
    set_appearance(club_name="?")
    question = render_icon(current_theme(), None, "maskable-512")
    set_appearance(club_name=name)
    assert same_picture(render_icon(current_theme(), None, "maskable-512"), question)


@pytest.mark.parametrize("stem", sorted({fonts.stem_for(key) for key in Appearance.Font.values}))
@pytest.mark.parametrize("letter", ["Ƈ", "Ƀ", "Ɔ"])
def test_a_letter_inside_a_range_but_not_in_the_file_gives_a_question_mark(stem, letter):
    # latin-ext's range holds these, but none of the files has them: never the box.
    assert fonts.subset_of(letter) == "latin-ext"
    question = icons.letter_tile("?", stem, "#1f6f5c", "#ffffff", 180, "full")
    drawn = icons.letter_tile(letter, stem, "#1f6f5c", "#ffffff", 180, "full")
    assert ImageChops.difference(drawn, question).getbbox(alpha_only=False) is None


# ---- With a logo (Rulings 127, 133; §8.5, §8.6) ----

@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
def test_a_logo_sits_on_a_white_card_tile(kind, fmt):
    theme = current_theme()
    size, shape = ICONS[kind]
    image = opened(render_icon(theme, logo_bytes(fmt=fmt), kind))
    assert image.getpixel((size // 2, 3))[:3] == rgb(theme.light.card)
    if shape != "rounded":
        assert image.getpixel((0, 0)) == rgb(theme.light.card)
    box = ink_box(image, theme.light.card)
    assert_in_content_box(box, size, shape)
    assert_fills_content_box(box, size, shape)


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("logo_size", [(10, 200), (200, 10), (300, 300), (2000, 1000)])
def test_any_logo_shape_fits_the_content_box(kind, logo_size):
    theme = current_theme()
    size, shape = ICONS[kind]
    box = ink_box(opened(render_icon(theme, logo_bytes(logo_size), kind)), theme.light.card)
    assert_in_content_box(box, size, shape)
    assert_fills_content_box(box, size, shape)


@pytest.mark.parametrize("kind", KINDS)
def test_a_tiny_logo_is_enlarged_at_most_four_times(kind):
    box = ink_box(opened(render_icon(current_theme(), logo_bytes((12, 8)), kind)), current_theme().light.card)
    left, top, right, bottom = box
    assert (right - left, bottom - top) == (48, 32)
    assert_in_content_box(box, *ICONS[kind])


def test_a_logo_keeps_its_transparency():
    logo = Image.new("RGBA", (200, 100), (0, 0, 0, 0))
    logo.paste(rgb(LOGO_INK) + (255,), (100, 0, 200, 100))  # only the right half is drawn
    out = io.BytesIO()
    logo.save(out, format="PNG")
    theme = current_theme()
    image = opened(render_icon(theme, out.getvalue(), "apple"))
    left, top, right, bottom = ink_box(image, theme.light.card)
    assert left >= 89 and right - left == 63  # the right half of a 126 px wide logo
    assert image.getpixel((60, 90)) == rgb(theme.light.card)


def test_a_logo_is_turned_upright():
    exif = Image.Exif()
    exif[0x0112] = 6  # stored on its side: turned 90° on display
    box = ink_box(
        opened(render_icon(current_theme(), logo_bytes((200, 40), fmt="JPEG", exif=exif), "apple")),
        current_theme().light.card,
    )
    left, top, right, bottom = box
    assert bottom - top > right - left


def test_an_animated_logo_shows_its_first_frame():
    frames = [Image.new("RGB", (100, 100), colour) for colour in (LOGO_INK, "#0000ff")]
    out = io.BytesIO()
    frames[0].save(out, format="PNG", save_all=True, append_images=frames[1:])
    image = opened(render_icon(current_theme(), out.getvalue(), "apple"))
    assert image.getpixel((90, 90)) == rgb(LOGO_INK)


def test_a_logo_draws_when_pillow_has_no_pixel_limit(monkeypatch):
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", None)
    theme = current_theme()
    image = opened(render_icon(theme, logo_bytes(), "apple"))
    assert image.getpixel((0, 0)) == rgb(theme.light.card)
    assert image.getpixel((90, 90)) == rgb(LOGO_INK)


BROKEN = {
    "junk": b"not a picture",
    "cut short": logo_bytes()[:60],
    "png header only": PNG_MAGIC + b"0" * 10,
    "gif": logo_bytes(fmt="GIF"),  # not a logo type
}


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("broken", list(BROKEN))
def test_a_logo_that_cannot_be_drawn_gives_the_letter(kind, broken):
    set_appearance(club_name="Sonnenberg")
    theme = current_theme()
    assert same_picture(render_icon(theme, BROKEN[broken], kind), render_icon(theme, None, kind))


@pytest.mark.parametrize("warning", ["ignore", "error"])
def test_a_logo_with_too_many_pixels_gives_the_letter(monkeypatch, warning):
    # Pillow also checks the letter's own bitmap (about 300 × 300 px at the probe size),
    # so the limit stays above that.
    theme = current_theme()
    letter = render_icon(theme, None, "apple")
    with warnings.catch_warnings():
        warnings.simplefilter(warning, Image.DecompressionBombWarning)
        monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 400 * 400 - 1)  # where Pillow warns
        assert same_picture(render_icon(theme, logo_bytes((400, 400)), "apple"), letter)
        assert same_picture(render_icon(theme, logo_bytes((600, 600)), "apple"), letter)  # Pillow's error
        monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 400 * 400)
        assert not same_picture(render_icon(theme, logo_bytes((400, 400)), "apple"), letter)


# ---- The icon views (Rulings 126, 130; §8.2, 8.8, 8.11) ----

IMMUTABLE = "public, max-age=31536000, immutable"
ICON_URLS = {
    "/apple-touch-icon.png": "apple",
    "/apple-touch-icon-precomposed.png": "apple",
    "/icons/icon-192.png": "icon-192",
    "/icons/icon-512.png": "icon-512",
    "/icons/maskable-512.png": "maskable-512",
}
MANIFEST_URL = "/manifest.webmanifest"


@pytest.mark.parametrize("url", list(ICON_URLS))
def test_each_icon_url_serves_its_png(client, url):
    kind = ICON_URLS[url]
    response = client.get(url)
    assert response.status_code == 200
    assert response["Content-Type"] == "image/png"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Content-Security-Policy"] == "default-src 'none'"
    image = opened(response.content)
    assert image.size == (SIZES[kind], SIZES[kind])
    assert same_picture(response.content, render_icon(current_theme(), None, kind))


@pytest.mark.parametrize("url", [
    "/icons/apple.png", "/icons/icon-1024.png", "/icons/maskable-192.png", "/icons/icon-192.jpg",
    "/icons/icon-192.png/", "/apple-touch-icon-180x180.png",
])
def test_other_icon_names_are_not_found(client, url):
    assert client.get(url).status_code == 404


def test_the_icons_draw_the_saved_logo(client):
    set_appearance(logo=logo_bytes(), logo_type="image/png")
    theme = current_theme()
    image = opened(client.get("/apple-touch-icon.png").content)
    assert image.getpixel((0, 0)) == rgb(theme.light.card)
    assert image.getpixel((90, 90)) == rgb(LOGO_INK)


def test_a_damaged_saved_logo_gives_the_letter(client):
    set_appearance(club_name="Sonnenberg", logo=PNG_MAGIC + b"0" * 10, logo_type="image/png")
    response = client.get("/icons/maskable-512.png")
    assert response.status_code == 200
    assert same_picture(response.content, render_icon(current_theme(), None, "maskable-512"))


def test_the_logo_bytes_are_read_only_when_there_is_a_logo(client):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    current_theme()  # the cached appearance
    with CaptureQueriesContext(connection) as queries:
        client.get("/apple-touch-icon.png")
    assert len(queries) == 0
    set_appearance(logo=logo_bytes(), logo_type="image/png")
    current_theme()
    with CaptureQueriesContext(connection) as queries:
        client.get("/apple-touch-icon.png")
    assert len(queries) == 1


@pytest.mark.parametrize("url", [*ICON_URLS, MANIFEST_URL])
def test_cached_for_good_only_under_the_current_version(client, url):
    version = current_theme().version
    assert client.get(f"{url}?v={version}")["Cache-Control"] == IMMUTABLE
    for stale in (url, f"{url}?v=1", f"{url}?v={version}0", f"{url}?v="):
        response = client.get(stale)
        assert response.status_code == 200
        assert response["Cache-Control"] == "no-cache", stale


@pytest.mark.parametrize("url", [*ICON_URLS, MANIFEST_URL])
def test_the_same_for_every_language(client, url):
    # Not "Vary: Accept-Language": a shared cache keeps one copy (§8.8).
    for language in ("de", "en"):
        response = client.get(url, HTTP_ACCEPT_LANGUAGE=language)
        assert "accept-language" not in response.get("Vary", "").lower()


@pytest.mark.parametrize("url", [*ICON_URLS, MANIFEST_URL])
def test_head_works_and_post_is_refused(client, url):
    head = client.head(url)
    assert head.status_code == 200
    assert head["Content-Type"] == client.get(url)["Content-Type"]
    assert client.post(url).status_code == 405


def test_saving_the_appearance_moves_the_version(client):
    Appearance.load()
    Appearance.objects.filter(pk=1).update(updated_at=datetime(2026, 1, 1, tzinfo=dt_timezone.utc))
    cache.clear()
    old = current_theme().version
    set_appearance(accent="#a23b72")
    new = current_theme().version
    assert new != old
    assert client.get(f"/icons/icon-512.png?v={old}")["Cache-Control"] == "no-cache"
    assert client.get(f"/icons/icon-512.png?v={new}")["Cache-Control"] == IMMUTABLE
    assert {icon["src"].rpartition("?v=")[2] for icon in manifest(client)["icons"]} == {str(new)}


# ---- The manifest (Ruling 129; §8.9) ----

def manifest(client, **extra) -> dict:
    response = client.get(MANIFEST_URL, **extra)
    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/manifest+json")
    return json.loads(response.content.decode("utf-8"))


def test_the_manifest(client, settings):
    settings.LANGUAGE_CODE = "de"
    set_appearance(club_name="Quartierverein Sonnenberg", accent="#a23b72", background="tinted")
    theme = current_theme()
    version = theme.version
    # The visitor's language changes nothing: every visitor gets the same file.
    assert manifest(client, HTTP_ACCEPT_LANGUAGE="en") == {
        "id": "/",
        "name": "Quartierverein Sonnenberg",
        "start_url": "/",
        "scope": "/",
        "display": "minimal-ui",
        "lang": "de",
        "dir": "ltr",
        "theme_color": theme.light.accent,
        "background_color": theme.light.bg,
        "icons": [
            {"src": f"/icons/icon-192.png?v={version}", "sizes": "192x192", "type": "image/png",
             "purpose": "any"},
            {"src": f"/icons/icon-512.png?v={version}", "sizes": "512x512", "type": "image/png",
             "purpose": "any"},
            {"src": f"/icons/maskable-512.png?v={version}", "sizes": "512x512", "type": "image/png",
             "purpose": "maskable"},
        ],
    }


def test_the_manifest_icons_are_served(client):
    for icon in manifest(client)["icons"]:
        response = client.get(icon["src"])
        assert response.status_code == 200
        assert response["Content-Type"] == icon["type"]
        assert opened(response.content).size == tuple(int(n) for n in icon["sizes"].split("x"))
        assert response["Cache-Control"] == IMMUTABLE


@pytest.mark.parametrize("name", ['Club "Elan" </script><b>&', "Zäme für Familie – Łódź", "a\\b\nc"])
def test_the_club_name_round_trips(client, name):
    set_appearance(club_name=name)
    assert manifest(client)["name"] == name.strip()


def test_the_manifest_is_utf8_without_escapes(client):
    set_appearance(club_name="Zäme")
    assert "Zäme".encode() in client.get(MANIFEST_URL).content


def test_an_empty_club_name_gives_the_installation_name(client, settings):
    settings.CLUB_NAME = "Familienzentrum"
    set_appearance(club_name="")
    assert manifest(client)["name"] == "Familienzentrum"


def test_the_manifest_carries_no_picture_headers(client):
    assert "Content-Security-Policy" not in client.get(MANIFEST_URL)


# ---- The page head (Ruling 131; §8.10) ----

HEAD_TAGS = re.compile(
    r'<link rel="(?:manifest|apple-touch-icon)"[^>]*>|<meta name="apple-mobile-web-app-title"[^>]*>'
)


def head_of(html: str) -> str:
    return html.split("</head>", 1)[0]


def test_member_pages_carry_the_three_tags(client):
    set_appearance(club_name='Zäme "Elan" & <Co>')
    version = current_theme().version
    session = make_session()
    for url in ("/", f"/s/{session.public_id}/", "/privacy/", "/no-such-page/"):
        response = client.get(url)
        head = head_of(response.content.decode())
        assert HEAD_TAGS.findall(head) == [
            f'<link rel="manifest" href="/manifest.webmanifest?v={version}">',
            f'<link rel="apple-touch-icon" href="/apple-touch-icon.png?v={version}">',
            '<meta name="apple-mobile-web-app-title" content="Zäme &quot;Elan&quot; &amp; &lt;Co&gt;">',
        ], url
        # After the tab icon, which stays as it is.
        assert head.index(f'<link rel="icon" href="/favicon.svg?v={version}">') < head.index('rel="manifest"')
        assert len(HEAD_TAGS.findall(response.content.decode())) == 3


def test_the_tags_name_the_installation_without_a_club_name(client, settings):
    settings.CLUB_NAME = "Familienzentrum"
    set_appearance(club_name="")
    assert '<meta name="apple-mobile-web-app-title" content="Familienzentrum">' in client.get("/").content.decode()


def test_the_organiser_area_has_no_tags(admin_client):
    for url in ("/admin/", "/admin/theming/appearance/1/change/"):
        assert HEAD_TAGS.findall(admin_client.get(url).content.decode()) == [], url


def test_the_emails_have_no_tags(settings):
    settings.SITE_URL = "https://club.example"
    signup = make_signup(make_session(), status="pending")
    html = messages.build_message(messages.CONFIRM, signup).html
    assert "<html" in html
    assert HEAD_TAGS.findall(html) == []
    assert "manifest" not in html and "apple-touch-icon" not in html


def tag_versions(client) -> set[str]:
    head = head_of(client.get("/").content.decode())
    return {tag.rpartition("?v=")[2].rstrip('">') for tag in HEAD_TAGS.findall(head) if "?v=" in tag}


def test_saving_the_appearance_changes_the_version_in_the_tags(client):
    Appearance.load()
    Appearance.objects.filter(pk=1).update(updated_at=datetime(2026, 1, 1, tzinfo=dt_timezone.utc))
    cache.clear()
    before = tag_versions(client)
    set_appearance(accent="#a23b72")
    after = tag_versions(client)
    assert len(before) == len(after) == 1
    assert before != after == {str(current_theme().version)}


# ---- The organiser's preview (Ruling 132; §8.12) ----

CHANGE_URL = "/admin/theming/appearance/1/change/"
HELP = "How the club appears when members add the page to their phone's home screen. Shows the saved look."


def image_tag(html: str, src: str) -> str:
    [tag] = re.findall(rf'<img [^>]*src="{re.escape(src)}"[^>]*>', html)
    return tag


def assert_home_screen_row(html: str):
    version = current_theme().version
    assert "On the home screen" in html
    apple = image_tag(html, f"/apple-touch-icon.png?v={version}")
    android = image_tag(html, f"/icons/maskable-512.png?v={version}")
    for tag in (apple, android):
        assert 'alt=""' in tag and 'width="60"' in tag and 'height="60"' in tag
    assert "border-radius:13px" in apple
    assert "border-radius:50%" in android
    assert html.index(apple) < html.index("<figcaption") < html.index(android)
    assert re.search(r"<figcaption[^>]*>iPhone</figcaption>", html)
    assert re.search(r"<figcaption[^>]*>Android</figcaption>", html)
    assert re.search(rf'<p class="help"[^>]*>{re.escape(escape(HELP))}</p>', html)
    # In the main fieldset, right after the club name.
    assert html.index("field-club_name") < html.index("field-home_screen_icons") < html.index("field-welcome_text")


def test_the_appearance_page_shows_the_home_screen_icons(admin_client):
    set_appearance(club_name="Sonnenberg", logo=logo_bytes(), logo_type="image/png")
    response = admin_client.get(CHANGE_URL, HTTP_ACCEPT_LANGUAGE="en")
    assert response.status_code == 200
    assert_home_screen_row(response.content.decode())


def test_a_view_only_organiser_sees_them_too(client):
    user = User.objects.create_user("viewer", password="x", is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="view_appearance"))
    client.force_login(user)
    set_appearance(club_name="Sonnenberg")
    response = client.get(CHANGE_URL, HTTP_ACCEPT_LANGUAGE="en")
    assert response.status_code == 200
    html = response.content.decode()
    assert 'name="club_name"' not in html  # viewing only
    assert_home_screen_row(html)


def test_the_preview_shows_the_saved_version_after_a_save(admin_client):
    Appearance.load()
    Appearance.objects.filter(pk=1).update(updated_at=datetime(2026, 1, 1, tzinfo=dt_timezone.utc))
    cache.clear()
    old = current_theme().version
    set_appearance(accent="#a23b72")
    html = admin_client.get(CHANGE_URL, HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert f"?v={old}" not in html
    assert_home_screen_row(html)


def test_the_preview_images_are_served(admin_client, client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, HTTP_ACCEPT_LANGUAGE="en").content.decode()
    version = current_theme().version
    for src in (f"/apple-touch-icon.png?v={version}", f"/icons/maskable-512.png?v={version}"):
        image_tag(html, src)
        response = client.get(src)
        assert response.status_code == 200 and response["Content-Type"] == "image/png"
