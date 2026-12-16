"""The link card: a 1200 × 630 JPEG preview of a session for chat apps (Rulings 178–183)."""
import io

import pytest
from django.core.cache import cache
from PIL import Image, ImageColor, ImageDraw

from signups import share_picture
from signups.pictures import process
from signups.share_picture import _cropped, _tile, _title_options, cover_bytes, text_width, texts_for
from tests.factories import jpeg_bytes, make_session
from tests.test_cover import with_cover
from theming.theme import current_theme


def two_colour_jpeg(first="#d62828", second="#1d4ed8", size=(1200, 1200), across=False):
    """Two halves: top and bottom, or with `across` left and right."""
    image = Image.new("RGB", size, first)
    half = (size[0] // 2, 0, *size) if across else (0, size[1] // 2, *size)
    image.paste(ImageColor.getrgb(second), half)
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=95)
    return out.getvalue()


def close(pixel, colour, tolerance=8):
    expected = ImageColor.getrgb(colour) if isinstance(colour, str) else colour
    return all(abs(a - b) <= tolerance for a, b in zip(pixel, expected))


# ---- The share picture's helpers take a size (§8.1) ----

@pytest.mark.django_db
def test_cover_bytes_are_the_large_cover_or_none():
    assert cover_bytes() is None
    processed = process(jpeg_bytes((1600, 600), colour="#e76f51"))
    with_cover(processed)
    assert cover_bytes() == processed.large


@pytest.mark.parametrize("anchor_x,left,right", [(0.0, "#d62828", "#d62828"), (1.0, "#1d4ed8", "#1d4ed8"),
                                                 (0.5, "#d62828", "#1d4ed8")])
def test_cropped_fills_the_asked_size_from_the_asked_side(anchor_x, left, right):
    data = process(two_colour_jpeg(size=(1600, 600), across=True)).large
    picture = _cropped(data, (450, 630), "middle", anchor_x)
    assert picture.size == (450, 630)
    assert close(picture.getpixel((10, 315)), left, tolerance=24)
    assert close(picture.getpixel((440, 315)), right, tolerance=24)


def test_cropped_keeps_the_focus_and_refuses_what_it_cannot_draw():
    data = process(two_colour_jpeg(size=(1200, 1200))).large
    assert close(_cropped(data, (1200, 300), "top", 0.5).getpixel((600, 150)), "#d62828", tolerance=24)
    assert close(_cropped(data, (1200, 300), "bottom", 0.5).getpixel((600, 150)), "#1d4ed8", tolerance=24)
    assert _cropped(b"not a picture", (450, 630), "middle", 0.5) is None


@pytest.mark.parametrize("width", [450, 766])
def test_title_options_wrap_to_the_given_width(width):
    title = "Grosser Familiennachmittag im Gemeinschaftszentrum mit Basteln und Spielen"
    groups = _title_options(title, "figtree", width, sizes=(64, 58, 52, 48))
    assert groups
    for group in groups:
        for size, lines in group:
            assert size in (64, 58, 52, 48)
            assert 1 <= len(lines) <= 3
            for line in lines:
                assert text_width(line, "figtree", size, 800) <= width


def test_title_options_default_to_the_posters_sizes():
    [whole, *_rest] = _title_options("Play afternoon", "figtree", 744)
    assert [size for size, _lines in whole] == [76, 68, 62, 56]


@pytest.mark.django_db
def test_the_tile_draws_in_the_given_box_and_colours(settings):
    settings.LANGUAGE_CODE = "en"
    palette = current_theme().light
    image = Image.new("RGB", (400, 400), palette.accent)
    box = (100, 80, 276, 276)
    texts = texts_for(make_session(title="Play afternoon"), "figtree")
    _tile(image, ImageDraw.Draw(image), texts, box, "figtree", palette, 20, fill=palette.bg, ink=palette.link)
    assert image.getpixel((110, 178)) == ImageColor.getrgb(palette.bg)
    assert image.getpixel((90, 178)) == ImageColor.getrgb(palette.accent)
    inside = image.crop((103, 83, 273, 273))
    colours = {colour for _count, colour in inside.getcolors(maxcolors=100_000)}
    assert ImageColor.getrgb(palette.link) in colours  # the date in the given ink
    assert ImageColor.getrgb(palette.on_accent) not in colours


@pytest.mark.django_db
def test_the_tile_defaults_to_the_club_colour():
    cache.clear()
    palette = current_theme().light
    image = Image.new("RGB", (400, 400), palette.bg)
    texts = texts_for(make_session(), "figtree")
    _tile(image, ImageDraw.Draw(image), texts, (100, 80, 276, 276), "figtree", palette, 20)
    assert image.getpixel((110, 178)) == ImageColor.getrgb(palette.accent)


def test_the_poster_still_calls_the_helpers_at_its_own_size(monkeypatch):
    calls = []
    real = share_picture._title_options
    monkeypatch.setattr(share_picture, "_title_options",
                        lambda title, stem, width, **kw: calls.append(width) or real(title, stem, width, **kw))
    share_picture.layout(share_picture.Texts(
        club="Club", title="Play afternoon", when="Sat", place="Hall", weekday="SAT", day="6", month="Mar",
        example="", sign_up="Sign up now", link="club.example/s/AbCdEfGh/",
    ), "figtree")
    assert calls == [share_picture.TITLE_WIDTH]
