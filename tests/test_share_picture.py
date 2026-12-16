"""The share picture: a 1080 × 1350 PNG of a session, drawn on the server."""
import io
import re
from datetime import datetime
from pathlib import Path

import pytest
import segno
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from PIL import Image, ImageChops, ImageColor, ImageFont

from signups import share_picture
from signups.links import session_url
from signups.models import SessionPicture
from signups.pictures import process, save_picture
from signups.qr import QUIET_ZONE, qr_image, qr_modules
from signups.share_picture import (
    BOTTOM_LIMIT, CONTENT_WIDTH, PAD, QR_SIZE, QR_X, QR_Y, SIGN_UP_WIDTH, TITLE_WIDTH, WIDTH, clean_text,
    font_runs, layout, share_picture_name, share_picture_png, text_width, texts_for,
)
from tests.factories import jpeg_bytes, make_picture, make_session
from tests.test_cover import with_cover
from tests.test_pictures import jpeg_claiming
from theming.models import Appearance
from theming.theme import current_theme

LINK = "https://club.example/s/AbCdEfGh/"
LONG_LINK = "https://anmeldung.elternverein-sonnenberg.example/s/AbCdEfGh/"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


# ---- The QR code at an exact size ----

def code_matrix(data):
    """The poster's code: M or better, as a list of rows of 0 (light) and 1 (dark)."""
    code = segno.make(data, error="m", micro=False)
    return [[1 if value else 0 for value in row] for row in code.matrix_iter(scale=1, border=0)]


@pytest.mark.parametrize("data,size", [(LINK, 232), (LONG_LINK, 232), (LINK, 100), (LINK, 233)])
def test_qr_image_is_a_white_square_of_the_asked_size(data, size):
    image = qr_image(data, size)
    assert image.size == (size, size)
    assert image.mode in ("1", "L", "RGB")
    pixels = image.convert("L")
    assert {value for _count, value in pixels.getcolors()} == {0, 255}  # whole pixels: no grey edges


@pytest.mark.parametrize("data", [LINK, LONG_LINK])
@pytest.mark.parametrize("size", [232, 100, 257])
def test_qr_image_holds_the_posters_code_module_for_module(data, size):
    modules = qr_modules(data)
    scale = size // (modules + 2 * QUIET_ZONE)
    assert scale >= 2
    offset = (size - modules * scale) // 2  # centred
    pixels = qr_image(data, size).convert("L")
    centre = offset + scale // 2
    sampled = [
        [int(pixels.getpixel((centre + col * scale, centre + row * scale)) == 0) for col in range(modules)]
        for row in range(modules)
    ]
    assert sampled == code_matrix(data)
    # Every pixel of a module has the module's colour.
    for row in (0, modules // 2, modules - 1):
        for col in range(modules):
            want = 0 if code_matrix(data)[row][col] else 255
            for dy in (0, scale - 1):
                for dx in (0, scale - 1):
                    assert pixels.getpixel((offset + col * scale + dx, offset + row * scale + dy)) == want


@pytest.mark.parametrize("size", [232, 100, 257])
def test_qr_image_keeps_white_margins_of_at_least_the_quiet_zone(size):
    modules = qr_modules(LINK)
    scale = size // (modules + 2 * QUIET_ZONE)
    offset = (size - modules * scale) // 2
    assert offset >= QUIET_ZONE * scale
    pixels = qr_image(LINK, size).convert("L")
    margin = [
        pixels.getpixel((x, y))
        for y in range(size) for x in range(size)
        if not (offset <= x < offset + modules * scale and offset <= y < offset + modules * scale)
    ]
    assert margin and set(margin) == {255}


# ---- Text the fonts can draw (Ruling 118) ----

@pytest.mark.parametrize("raw,clean", [
    ("Laternenumzug 🏮 im Park", "Laternenumzug im Park"),
    ("🏮 Laternenumzug 🏮", "Laternenumzug"),
    ("Łódź", "Łódź"),
    ("über", "über"),  # decomposed: NFC first
    ("Familien‍treff", "Familientreff"),  # zero-width joiner (Cf)
    ("👨‍👩‍👧 Treff", "Treff"),
    ("Spiel\tund\nSpass", "Spiel und Spass"),  # whitespace separates words
    ("  Basteln   am  Mittwoch ", "Basteln am Mittwoch"),
    ("Herz ❤️ Verein", "Herz Verein"),  # variation selector goes with the emoji
    ("Café 日本 Кафе", "Café"),
    ("Privatzeichen\ud800", "Privatzeichen"),  # private use (Co), lone surrogate (Cs)
    ("Kinder­kleider­börse", "Kinderkleiderbörse"),  # soft hyphen (Cf)
    ("„Zäme“ – 5 € …", "„Zäme“ – 5 € …"),
    ("", ""),
])
def test_clean_text(raw, clean):
    assert clean_text(raw) == clean


def test_font_runs_pick_the_subset_whose_range_holds_each_character():
    assert font_runs("Łódź") == [("latin-ext", "Ł"), ("latin", "ód"), ("latin-ext", "ź")]
    assert font_runs("Zäme 5 €") == [("latin", "Zäme 5 €")]
    assert font_runs("Ağustos") == [("latin", "A"), ("latin-ext", "ğ"), ("latin", "ustos")]
    assert font_runs("") == []


def test_a_combining_mark_stays_with_the_character_before_it():
    # U+0308 is in both ranges: alone it would go to latin, but it belongs to the Ł.
    assert font_runs("aŁ̈b") == [("latin", "a"), ("latin-ext", "Ł̈"), ("latin", "b")]
    assert font_runs("q̈") == [("latin", "q̈")]


# ---- The layout (§8.5) ----

TITLE_200 = (
    "Grosser Familiennachmittag im Gemeinschaftszentrum mit Basteln, Spielen, Geschichten, "
    "Kuchenbuffet, Kinderschminken und einem Konzert der Musikschule für alle Kinder, Eltern "
    "und Grosseltern am Seeufer"
)
PLACE_100 = (
    "Gemeinschaftszentrum Sonnenberg, Saal im ersten Stock, Eingang über den Hof bei der alten Bibliothek"
)
STEMS = ["figtree", "nunito", "literata", "atkinson-hyperlegible-next"]


def at(year, month, day, hour, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=timezone.get_current_timezone())


def session_texts(**overrides):
    values = {"starts_at": at(2027, 3, 6, 14), "ends_at": at(2027, 3, 6, 16, 30)}
    values.update(overrides)
    return texts_for(make_session(**values))


def worst_case_session(settings):
    settings.LANGUAGE_CODE = "de"
    settings.SITE_URL = "https://anmeldung.elternverein-sonnenberg.example"
    assert len(TITLE_200) == 200 and len(PLACE_100) == 100
    # The longest German weekday and month.
    return make_session(
        title=TITLE_200, place=PLACE_100, is_example=True,
        starts_at=at(2027, 9, 30, 10), ends_at=at(2027, 9, 30, 11, 30),
    )


def worst_case_texts(settings):
    return texts_for(worst_case_session(settings))


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
def test_worst_case_ends_above_the_sign_up_block(settings, stem):
    texts = worst_case_texts(settings)
    assert texts.when == "Donnerstag, 30. September 2027 · 10:00–11:30"
    assert texts.example == "Beispiel: Dieser Anlass findet nicht statt."
    lay = layout(texts, stem)
    assert lay.bottom <= BOTTOM_LIMIT
    assert lay.example_box[3] == lay.bottom
    assert 1 <= len(lay.title_lines) <= 3
    assert lay.title_lines[-1].endswith("…")
    assert lay.title_size >= 56
    for line in lay.title_lines:
        assert text_width(line, stem, lay.title_size, 800) <= TITLE_WIDTH
    assert lay.place_line.endswith("…") and lay.place_line.startswith("Gemeinschaftszentrum Sonnenberg")
    assert text_width(lay.place_line, stem, 38, 500) <= CONTENT_WIDTH
    assert lay.when_line == texts.when


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
def test_a_short_title_gets_the_first_layout(settings, stem):
    settings.LANGUAGE_CODE = "en"
    lay = layout(session_texts(title="Play afternoon"), stem)
    assert (lay.picture_height, lay.title_size) == (600, 76)
    assert lay.title_lines == ("Play afternoon",)
    assert lay.bottom <= BOTTOM_LIMIT


@pytest.mark.django_db
def test_the_tile_sits_under_the_picture_and_the_facts_under_the_taller_of_tile_and_title(settings):
    settings.LANGUAGE_CODE = "en"
    short = layout(session_texts(title="Play afternoon"), "figtree")
    assert short.tile == (64, 600 + 64, 64 + 176, 600 + 64 + 196)
    assert short.facts_top == short.tile[3] + 40
    title = "Forest afternoon with a campfire, stories and songs for everyone"
    tall = layout(session_texts(title=title), "figtree")
    assert len(tall.title_lines) == 3
    assert tall.title_bottom > tall.tile[3]
    assert tall.facts_top == tall.title_bottom + 40
    assert tall.example_box is None and tall.bottom <= BOTTOM_LIMIT


@pytest.mark.django_db
def test_a_title_keeps_its_size_up_to_three_lines_then_shrinks(settings):
    settings.LANGUAGE_CODE = "en"
    two = layout(session_texts(title="Forest afternoon with campfire"), "figtree")
    assert two.title_size == 76 and len(two.title_lines) == 2
    # Four lines at 76 px: the title shrinks one step and keeps every word.
    title = "Forest afternoon with a campfire, stories, songs and sausages"
    longer = layout(session_texts(title=title), "figtree")
    assert (longer.title_size, len(longer.title_lines)) == (68, 3)
    assert " ".join(longer.title_lines) == title


@pytest.mark.django_db
def test_two_line_titles_are_balanced(settings):
    settings.LANGUAGE_CODE = "en"
    lay = layout(session_texts(title="Forest afternoon with the campfire"), "figtree")
    assert len(lay.title_lines) == 2
    widths = [text_width(line, "figtree", lay.title_size, 800) for line in lay.title_lines]
    assert min(widths) / max(widths) > 0.6, lay.title_lines


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
def test_a_word_wider_than_the_title_is_hyphenated_between_syllables(settings, stem):
    settings.LANGUAGE_CODE = "de"
    lay = layout(session_texts(title="Weihnachtsbastelnachmittag"), stem)
    assert len(lay.title_lines) >= 2
    assert all(line.endswith("-") for line in lay.title_lines[:-1])
    assert "".join(line.removesuffix("-") for line in lay.title_lines) == "Weihnachtsbastelnachmittag"
    for line in lay.title_lines:
        assert text_width(line, stem, lay.title_size, 800) <= TITLE_WIDTH
    # Weih-nachts-bas-tel-nach-mit-tag
    syllables = ("Weihnachts-", "Weihnachtsbas-", "Weihnachtsbastel-", "Weihnachtsbastelnach-")
    assert lay.title_lines[0] in syllables


@pytest.mark.django_db
def test_hyphenated_words_break_after_their_hyphen(settings):
    settings.LANGUAGE_CODE = "de"
    lay = layout(session_texts(title="Sonntagmorgen-Eltern-Kind-Turnen"), "figtree")
    assert lay.title_lines[0].endswith("-")
    assert "".join(lay.title_lines) == "Sonntagmorgen-Eltern-Kind-Turnen"


@pytest.mark.django_db
def test_the_link_breaks_only_before_s(settings):
    settings.LANGUAGE_CODE = "de"
    settings.SITE_URL = "https://club.example"
    short = layout(session_texts(), "figtree")
    assert len(short.link_lines) == 1 and short.link_lines[0].startswith("club.example/s/")
    settings.SITE_URL = "https://anmeldung.elternverein-sonnenberg-am-see.example"
    texts = session_texts()
    lay = layout(texts, "figtree")
    assert lay.link_lines == (
        "anmeldung.elternverein-sonnenberg-am-see.example", texts.link.removeprefix(lay.link_lines[0])
    )
    assert lay.link_lines[1].startswith("/s/")
    for line in lay.link_lines:
        assert text_width(line, "figtree", lay.link_size, 500) <= SIGN_UP_WIDTH


@pytest.mark.django_db
def test_when_nothing_fits_the_smallest_picture_takes_a_two_line_title(settings, monkeypatch):
    texts = worst_case_texts(settings)
    monkeypatch.setattr(share_picture, "BOTTOM_LIMIT", 880)
    lay = layout(texts, "figtree")
    assert (lay.picture_height, lay.title_size) == (440, 56)
    assert len(lay.title_lines) == 2 and lay.title_lines[-1].endswith("…")


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
def test_an_example_session_takes_the_middle_picture_height(settings, stem):
    # Under 600 px the example notice ends below the limit even after a one-line title;
    # under 520 px it fits, the 200-character worst case included.
    settings.LANGUAGE_CODE = "en"
    short = layout(session_texts(title="Play afternoon", is_example=True), stem)
    assert (short.picture_height, short.title_size) == (520, 76)
    assert short.tile[1] == 520 + 64
    worst = layout(worst_case_texts(settings), stem)
    assert (worst.picture_height, worst.title_size) == (520, 56)


@pytest.mark.django_db
def test_the_smallest_picture_height_is_the_next_step(settings, monkeypatch):
    # At the real limit every session fits under 520 px (an example under three lines
    # of 56 px ends near y 1006): the last step is for a tighter limit.
    settings.LANGUAGE_CODE = "en"
    monkeypatch.setattr(share_picture, "BOTTOM_LIMIT", 960)
    lay = layout(session_texts(title="Play afternoon", is_example=True), "figtree")
    assert (lay.picture_height, lay.title_size) == (440, 76)
    assert lay.tile[1] == 440 + 64


# ---- Drawing (§8.1–8.4, §8.8) ----

def set_look(**fields):
    appearance = Appearance.objects.get_or_create(pk=1)[0]
    for name, value in fields.items():
        setattr(appearance, name, value)
    appearance.save()
    cache.clear()
    return appearance


def opened(png):
    image = Image.open(io.BytesIO(png))
    assert image.format == "PNG"
    return image.convert("RGB")


def close(pixel, colour, tolerance=8):
    expected = ImageColor.getrgb(colour) if isinstance(colour, str) else colour
    return all(abs(a - b) <= tolerance for a, b in zip(pixel, expected))


def two_colour_jpeg(top="#d62828", bottom="#1d4ed8", size=(1200, 1200)):
    image = Image.new("RGB", size, top)
    image.paste(ImageColor.getrgb(bottom), (0, size[1] // 2, size[0], size[1]))
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=95)
    return out.getvalue()


PLATE_SPOT = (58, 80)  # inside the club plate, left of the name, for every corner setting
PICTURE_SPOT = (900, 300)  # in the picture, clear of the plate


@pytest.mark.django_db
def test_picture_is_a_1080_by_1350_png():
    png = share_picture_png(make_session())
    assert png.startswith(PNG_MAGIC)
    assert opened(png).size == (1080, 1350)


@pytest.mark.django_db
def test_session_picture_fills_the_top_with_the_club_name_on_a_plate():
    set_look(club_name="Elternverein Sonnenberg")
    session = make_session()
    make_picture(session)  # #2a9d8f
    with_cover(process(jpeg_bytes((1600, 600), colour="#e76f51")))
    image = opened(share_picture_png(session))
    assert close(image.getpixel(PICTURE_SPOT), "#2a9d8f")
    assert image.getpixel(PLATE_SPOT) == ImageColor.getrgb(current_theme().light.card)


@pytest.mark.django_db
def test_without_a_session_picture_the_cover_fills_the_top():
    set_look(club_name="Elternverein Sonnenberg")
    with_cover(process(jpeg_bytes((1600, 600), colour="#e76f51")))
    image = opened(share_picture_png(make_session()))
    assert close(image.getpixel(PICTURE_SPOT), "#e76f51")
    assert image.getpixel(PLATE_SPOT) == ImageColor.getrgb(current_theme().light.card)


@pytest.mark.django_db
def test_without_any_picture_the_top_is_a_block_in_the_club_colour():
    set_look(accent="#7b2cbf", club_name="Elternverein Sonnenberg")
    image = opened(share_picture_png(make_session()))
    accent = ImageColor.getrgb(current_theme().light.accent)
    assert image.getpixel((300, 30)) == accent
    assert image.getpixel((540, 560)) == accent
    assert image.getpixel(PLATE_SPOT) == accent  # no plate: the name is in the block


DAMAGE = ["text", "truncated", "png", "bomb"]


def damaged(kind):
    """Stored picture bytes that cannot be drawn."""
    if kind == "bomb":
        # Its header claims 225 megapixels, over twice Pillow's limit: opening it raises
        # DecompressionBombError, which is not an OSError.
        return jpeg_claiming(15000, 15000)
    if kind == "png":  # the stored renditions are JPEGs: nothing else is read
        out = io.BytesIO()
        Image.new("RGB", (1600, 900), "#2a9d8f").save(out, format="PNG")
        return out.getvalue()
    if kind == "truncated":
        large = process(jpeg_bytes((1600, 900))).large
        return large[: len(large) // 2]
    return b"not a picture at all"


def damage_session_picture(session, data):
    make_picture(session)
    SessionPicture.objects.filter(session=session).update(large=data)


def damage_cover(data):
    Appearance.objects.filter(pk=1).update(cover_large=data)
    cache.clear()


def assert_cover_with_plate(image):
    assert close(image.getpixel(PICTURE_SPOT), "#e76f51")
    assert image.getpixel(PLATE_SPOT) == ImageColor.getrgb(current_theme().light.card)


def assert_club_colour_block(image):
    accent = ImageColor.getrgb(current_theme().light.accent)
    assert image.getpixel((300, 30)) == accent
    assert image.getpixel(PLATE_SPOT) == accent


@pytest.mark.django_db
@pytest.mark.parametrize("kind", DAMAGE)
def test_a_damaged_session_picture_gives_way_to_the_cover(kind):
    set_look(club_name="Elternverein Sonnenberg")
    session = make_session()
    damage_session_picture(session, damaged(kind))
    with_cover(process(jpeg_bytes((1600, 600), colour="#e76f51")))
    assert_cover_with_plate(opened(share_picture_png(session)))


@pytest.mark.django_db
@pytest.mark.parametrize("kind", DAMAGE)
@pytest.mark.parametrize("cover", ["no cover", "damaged cover"])
def test_a_damaged_session_picture_with_nothing_after_it_gives_the_club_colour(kind, cover):
    set_look(accent="#7b2cbf", club_name="Elternverein Sonnenberg")
    session = make_session()
    damage_session_picture(session, damaged(kind))
    if cover == "damaged cover":
        with_cover(process(jpeg_bytes((1600, 600), colour="#e76f51")))
        damage_cover(damaged(kind))
    assert_club_colour_block(opened(share_picture_png(session)))


@pytest.mark.django_db
@pytest.mark.parametrize("kind", DAMAGE)
def test_a_damaged_cover_gives_the_club_colour(kind):
    set_look(accent="#7b2cbf", club_name="Elternverein Sonnenberg")
    with_cover(process(jpeg_bytes((1600, 600), colour="#e76f51")))
    damage_cover(damaged(kind))
    assert_club_colour_block(opened(share_picture_png(make_session())))


@pytest.mark.django_db
@pytest.mark.filterwarnings("error::PIL.Image.DecompressionBombWarning")
def test_a_bomb_warning_raised_as_an_error_gives_way_too():
    # Between Pillow's limit and twice it, Pillow only warns. Where warnings are errors,
    # as here, the warning arrives as an exception.
    set_look(club_name="Elternverein Sonnenberg")
    session = make_session()
    damage_session_picture(session, jpeg_claiming(12000, 11000))
    with_cover(process(jpeg_bytes((1600, 600), colour="#e76f51")))
    assert_cover_with_plate(opened(share_picture_png(session)))


@pytest.mark.django_db
@pytest.mark.parametrize("focus,spot,colour", [
    ("top", (900, 500), "#d62828"),
    ("middle", (900, 100), "#d62828"),
    ("middle", (900, 500), "#1d4ed8"),
    ("bottom", (900, 100), "#1d4ed8"),
])
def test_the_focus_picks_the_part_of_the_picture_that_stays(focus, spot, colour):
    session = make_session()
    save_picture(session, process(two_colour_jpeg()), focus=focus)
    assert close(opened(share_picture_png(session)).getpixel(spot), colour, tolerance=24)


@pytest.mark.django_db
@pytest.mark.parametrize("focus,spot,colour", [
    ("top", (900, 500), "#d62828"),
    ("bottom", (900, 100), "#1d4ed8"),
])
def test_the_cover_focus_picks_the_part_of_the_cover_that_stays(focus, spot, colour):
    with_cover(process(two_colour_jpeg()), cover_focus=focus)
    assert close(opened(share_picture_png(make_session())).getpixel(spot), colour, tolerance=24)


@pytest.mark.django_db
@pytest.mark.parametrize("corners", ["square", "soft", "round"])
def test_the_date_tile_is_in_the_club_colour(settings, corners):
    settings.LANGUAGE_CODE = "en"
    set_look(accent="#c2410c", corners=corners)
    session = make_session(title="Play afternoon")
    lay = layout(texts_for(session), "figtree")
    image = opened(share_picture_png(session))
    accent = ImageColor.getrgb(current_theme().light.accent)
    left, top, right, bottom = lay.tile
    assert image.getpixel((left + 10, (top + bottom) // 2)) == accent
    assert image.getpixel((right - 10, (top + bottom) // 2)) == accent
    assert image.getpixel((left - 10, (top + bottom) // 2)) == ImageColor.getrgb(current_theme().light.bg)


@pytest.mark.django_db
def test_the_qr_code_at_the_bottom_right_is_the_session_link(settings):
    settings.SITE_URL = "https://club.example"
    session = make_session()
    image = opened(share_picture_png(session)).convert("L")
    link = session_url(session)
    code = qr_image(link, QR_SIZE).convert("L")
    modules = qr_modules(link)
    scale = QR_SIZE // (modules + 2 * QUIET_ZONE)
    offset = (QR_SIZE - modules * scale) // 2
    near, far = offset - 2 * scale, QR_SIZE - offset + 2 * scale  # the code and some of its quiet zone
    inner = (near, near, far, far)
    drawn = image.crop((QR_X, QR_Y, QR_X + QR_SIZE, QR_Y + QR_SIZE))
    assert ImageChops.difference(drawn.crop(inner), code.crop(inner)).getbbox() is None
    assert QR_X + QR_SIZE == 1080 - 64 and QR_Y + QR_SIZE == 1350 - 64
    assert drawn.getpixel((offset + scale // 2, offset + scale // 2)) == 0  # a finder pattern's corner


@pytest.mark.django_db
@pytest.mark.parametrize("background", ["plain", "tinted"])
def test_the_canvas_is_the_light_background_whatever_the_dark_mode(background):
    set_look(accent="#1d4ed8", background=background, dark_mode="auto")
    image = opened(share_picture_png(make_session()))
    light = current_theme().light
    assert image.getpixel((1075, 1345)) == ImageColor.getrgb(light.bg)
    assert image.getpixel((540, 1340)) == ImageColor.getrgb(light.bg)


@pytest.mark.django_db
@pytest.mark.parametrize("font,stem", [
    ("standard", "figtree"),  # each device's own letters: the server stands in with Figtree
    ("modern", "figtree"),
    ("rounded", "nunito"),
    ("classic", "literata"),
    ("legible", "atkinson-hyperlegible-next"),
    ("gone", "figtree"),  # a value from a newer version
])
def test_every_font_choice_draws_in_its_own_font(monkeypatch, font, stem):
    Appearance.objects.get_or_create(pk=1)
    Appearance.objects.filter(pk=1).update(font=font)
    cache.clear()
    calls = []
    real = share_picture._font

    def spy(*args):
        calls.append(args)
        return real(*args)

    monkeypatch.setattr(share_picture, "_font", spy)
    png = share_picture_png(make_session(title="Łódź und Zürich"))
    assert opened(png).size == (1080, 1350)
    assert {call[0] for call in calls} == {stem}
    assert {call[1] for call in calls} == {"latin", "latin-ext"}
    # Every font object has its weight set (the files' default is their lightest).
    assert {call[3] for call in calls} >= {500, 800}


@pytest.mark.django_db
def test_fonts_are_cached_with_their_weight():
    share_picture._font.cache_clear()
    bold = share_picture._font("figtree", "latin", 40, 800)
    assert share_picture._font("figtree", "latin", 40, 800) is bold
    assert share_picture._font("figtree", "latin", 40, 500) is not bold
    light = ImageFont.truetype(str(share_picture.FONT_DIR / "figtree-latin-wght-normal.woff2"), 40)
    assert bold.getlength("Sonnenberg") > light.getlength("Sonnenberg")


@pytest.mark.django_db
def test_an_emoji_title_draws_without_the_emoji(settings):
    settings.LANGUAGE_CODE = "en"
    session = make_session(title="Laternenumzug 🏮 im Park", place="Park 🌳")
    assert texts_for(session).title == "Laternenumzug im Park"
    assert texts_for(session).place == "Park"
    assert opened(share_picture_png(session)).size == (1080, 1350)


@pytest.mark.django_db
@pytest.mark.parametrize("language,when,tile", [
    ("de", "Samstag, 6. März 2027 · 14:00–16:30", ("SA", "6", "Mär")),
    ("en", "Saturday, March 6, 2027 · 14:00–16:30", ("SAT", "6", "Mar")),
])
def test_dates_are_in_the_installation_language(settings, language, when, tile):
    settings.LANGUAGE_CODE = language
    texts = session_texts()
    assert texts.when == when
    assert (texts.weekday, texts.day, texts.month) == tile
    assert texts.sign_up == {"de": "Jetzt anmelden", "en": "Sign up now"}[language]


@pytest.mark.django_db
def test_example_and_long_sessions_draw(settings):
    png = share_picture_png(make_session(
        title=TITLE_200, place=PLACE_100, is_example=True,
        starts_at=at(2027, 9, 30, 10), ends_at=at(2027, 9, 30, 11, 30),
    ))
    assert opened(png).size == (1080, 1350)


def lowest_ink(image, background, top, bottom):
    """The lowest row in [top, bottom) with a pixel between the side margins that is
    not the background; None if there is none."""
    band = image.crop((PAD, top, WIDTH - PAD, bottom))
    box = ImageChops.difference(band, Image.new("RGB", band.size, background)).getbbox()
    return None if box is None else top + box[3] - 1


FONT_STEMS = [
    ("modern", "figtree"), ("rounded", "nunito"), ("classic", "literata"),
    ("legible", "atkinson-hyperlegible-next"),
]
# Three lines at 76 px in every font. Under the 600 px picture they end too low in Nunito
# and Atkinson (and three at 68 px in Literata) only by the place line's descenders.
THREE_LINES = "Forest afternoon with a campfire, stories and songs"


@pytest.mark.django_db
@pytest.mark.parametrize("font,stem", FONT_STEMS)
@pytest.mark.parametrize("case", ["worst case", "three-line title"])
def test_nothing_above_the_sign_up_block_is_drawn_below_the_limit(settings, font, stem, case):
    """The drawn pixels, not the layout's own sums: between the margins, nothing above
    the QR code (the top of the sign-up block) is lower than y 1030."""
    set_look(font=font)
    if case == "worst case":
        session = worst_case_session(settings)
    else:
        settings.LANGUAGE_CODE = "en"
        session = make_session(title=THREE_LINES, place="Playground by the big gate, Greystone Park")
    lay = layout(texts_for(session), stem)
    if case == "three-line title":
        assert len(lay.title_lines) == 3
    image = opened(share_picture_png(session))
    lowest = lowest_ink(image, ImageColor.getrgb(current_theme().light.bg), lay.picture_height, QR_Y)
    assert lowest is not None and lowest <= BOTTOM_LIMIT
    assert lowest < lay.bottom  # the layout's bottom holds everything drawn


@pytest.mark.django_db
def test_the_picture_ends_where_the_layout_says(settings):
    settings.LANGUAGE_CODE = "en"
    session = make_session(title="Play afternoon", is_example=True)
    make_picture(session)  # #2a9d8f
    image = opened(share_picture_png(session))
    assert close(image.getpixel((900, 519)), "#2a9d8f")
    assert image.getpixel((900, 520)) == ImageColor.getrgb(current_theme().light.bg)


@pytest.mark.django_db
def test_drawing_reads_only_the_large_pictures():
    session = make_session()
    make_picture(session)
    with_cover(process(jpeg_bytes((1600, 600))))
    with CaptureQueriesContext(connection) as queries:
        share_picture_png(session)
    selects = [query["sql"].split(" FROM ")[0] for query in queries if query["sql"].startswith("SELECT")]
    for column in ('"small"', '"cover_small"', '"logo"'):
        assert not any(column in select for select in selects)
    assert sum('"large"' in select for select in selects) == 1
    # Not the cover's: the session's own picture is enough.
    assert not any('"cover_large"' in select for select in selects)


@pytest.mark.django_db
def test_the_title_shrinks_before_the_picture_does(settings):
    # Three lines at 76 px end too low under a 600 px picture; two at 68 px do not.
    settings.LANGUAGE_CODE = "de"
    lay = layout(session_texts(title="Laternenumzug im Park mit Łódź-Gästen"), "figtree")
    assert (lay.picture_height, lay.title_size) == (600, 68)
    assert lay.title_lines == ("Laternenumzug im", "Park mit Łódź-Gästen")


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
def test_title_lines_leave_room_for_capital_umlauts_under_descenders(settings, stem):
    settings.LANGUAGE_CODE = "de"
    lay = layout(session_texts(title="Elternabend: Informationen zum Übertritt in die Oberstufe"), stem)
    assert len(lay.title_lines) >= 2
    font = share_picture._font(stem, "latin", lay.title_size, 800)
    descender = font.getbbox("gjpqy", anchor="ls")[3]
    umlaut = -font.getbbox("ÜÖÄ", anchor="ls")[1]
    gaps = [after - before for before, after in zip(lay.title_baselines, lay.title_baselines[1:])]
    assert all(gap - descender - umlaut >= 2 for gap in gaps)


@pytest.mark.django_db
@pytest.mark.parametrize("title", ["Play afternoon", "Forest afternoon with campfire"])
def test_a_title_shorter_than_the_tile_is_centred_beside_it(settings, title):
    settings.LANGUAGE_CODE = "en"
    lay = layout(session_texts(title=title), "figtree")
    cap = -share_picture._font("figtree", "latin", lay.title_size, 800).getbbox("H", anchor="ls")[1]
    top, bottom = lay.title_baselines[0] - cap, lay.title_baselines[-1]
    middle = (lay.tile[1] + lay.tile[3]) / 2
    assert abs((top + bottom) / 2 - middle) <= 1
    assert lay.facts_top == lay.tile[3] + 40


@pytest.mark.django_db
def test_a_light_club_colour_tile_has_its_edge(settings):
    settings.LANGUAGE_CODE = "en"
    set_look(accent="#f4d35e")
    light = current_theme().light
    assert light.edge != light.accent
    session = make_session(title="Summer picnic")
    lay = layout(texts_for(session), "figtree")
    image = opened(share_picture_png(session))
    left, top, right, bottom = lay.tile
    assert image.getpixel((left + 1, (top + bottom) // 2)) == ImageColor.getrgb(light.edge)
    assert image.getpixel((left + 10, (top + bottom) // 2)) == ImageColor.getrgb(light.accent)


@pytest.mark.django_db
@pytest.mark.parametrize("accent", ["#7b2cbf", "#f4d35e"])
def test_sign_up_now_is_in_the_clubs_link_colour(settings, accent):
    settings.LANGUAGE_CODE = "en"
    set_look(accent=accent)
    light = current_theme().light
    image = opened(share_picture_png(make_session()))
    words = image.crop((64, QR_Y, QR_X - 40, QR_Y + QR_SIZE))
    colours = {colour for _count, colour in words.getcolors(maxcolors=100_000)}
    assert ImageColor.getrgb(light.link) in colours
    assert ImageColor.getrgb(light.muted) in colours  # the link under it


# ---- The organiser URL (§8.11, §8.14) ----

def picture_url(session):
    return reverse("admin:signups_session_share_picture", args=[session.pk])


def test_url():
    assert reverse("admin:signups_session_share_picture", args=[7]) == "/admin/signups/session/7/share.png"


@pytest.mark.django_db
def test_organiser_gets_the_png_with_its_headers(admin_client, settings):
    settings.LANGUAGE_CODE = "de"
    set_look(club_name="Elternverein Sonnenberg")
    session = make_session()
    r = admin_client.get(picture_url(session), HTTP_ACCEPT_LANGUAGE="en")
    assert r.status_code == 200
    assert r["Content-Type"] == "image/png"
    assert r.content.startswith(PNG_MAGIC) and opened(r.content).size == (1080, 1350)
    assert r["Content-Disposition"] == f'inline; filename="elternverein-sonnenberg-{session.public_id}.png"'
    assert "no-store" in r["Cache-Control"]
    assert r["Content-Language"] == "de"  # the installation's language, not the organiser's browser's
    assert r["X-Content-Type-Options"] == "nosniff"


@pytest.mark.django_db
def test_the_drawn_texts_are_in_the_installation_language_not_the_browsers(admin_client, settings, monkeypatch):
    """Ruling 122 at the view: an organiser whose browser asks for English still gets
    the picture in the installation's language."""
    settings.LANGUAGE_CODE = "de"
    drawn = []
    real = share_picture.layout
    monkeypatch.setattr(share_picture, "layout",
                        lambda texts, stem, heading_stem: drawn.append(texts) or real(texts, stem, heading_stem))
    session = make_session(starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    assert admin_client.get(picture_url(session), HTTP_ACCEPT_LANGUAGE="en").status_code == 200
    [texts] = drawn
    assert texts.when == "Samstag, 6. März 2027 · 14:00–16:30"
    assert (texts.weekday, texts.month, texts.sign_up) == ("SA", "Mär", "Jetzt anmelden")


@pytest.mark.django_db
@pytest.mark.parametrize("club,start", [
    ("Łódź Kinderclub", "odz-kinderclub-"),
    ("🏮", "session-"),
    ("  ", "verein-"),  # empty: the installation's CLUB_NAME
])
def test_download_name_is_ascii(settings, club, start):
    settings.CLUB_NAME = "Verein"
    Appearance.objects.get_or_create(pk=1)
    Appearance.objects.filter(pk=1).update(club_name=club)
    cache.clear()
    session = make_session()
    name = share_picture_name(session)
    assert name == f"{start}{session.public_id}.png"
    assert name.isascii()


@pytest.mark.django_db
def test_a_cancelled_session_has_no_share_picture(admin_client):
    session = make_session(cancelled_at=timezone.now())
    assert admin_client.get(picture_url(session)).status_code == 404


@pytest.mark.django_db
def test_the_picture_is_drawn_again_on_every_request(admin_client):
    session = make_session(title="First title")
    first = admin_client.get(picture_url(session)).content
    session.title = "Second title"
    session.save()
    assert admin_client.get(picture_url(session)).content != first


# ---- The share panel (§4.3, §8.12) ----

SHARE_SCRIPT = Path(__file__).resolve().parent.parent / "signups/static/signups/admin-share.js"
SHARE_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "signups/templates/admin/signups/session/_share.html"
)
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def change_page(client, session, **kwargs):
    url = reverse("admin:signups_session_change", args=[session.pk])
    return client.get(url, **EN, **kwargs).content.decode()


def tag(body, pattern):
    found = re.findall(pattern, body)
    assert len(found) == 1, found
    return found[0]


@pytest.mark.django_db
def test_share_panel_has_a_picture_row(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    set_look(club_name="Elternverein Sonnenberg")
    session = make_session(title='Fun "games" & more')
    body = change_page(admin_client, session)
    url = picture_url(session)
    name = f"elternverein-sonnenberg-{session.public_id}.png"
    assert '<span class="share-label">Picture</span>' in body
    preview = tag(body, r"<img[^>]*share-preview[^>]*>")
    for part in (
        f'src="{url}"', 'width="216"', 'height="270"', 'loading="lazy"', 'alt="Preview of the share picture"',
    ):
        assert part in preview
    button = tag(body, r"<button[^>]*data-share-file[^>]*>")
    assert f'data-share-file="{url}"' in button
    assert 'data-title="Fun &quot;games&quot; &amp; more"' in button
    assert "hidden" in button and "data-copy" not in button
    assert re.search(r"<button[^>]*data-share-file[^>]*>Share picture</button>", body)
    download = tag(body, r'<a[^>]*download="[^"]*"[^>]*>Download picture \(PNG\)</a>')
    assert f'href="{url}"' in download and f'download="{name}"' in download
    assert 'id="share-picture-download"' in download
    assert 'data-download="share-picture-download"' in button
    # Between the message and the print row.
    marks = ('id="share-text"', "share-preview", "Poster (A4) with QR code")
    order = [body.index(mark) for mark in marks]
    assert order == sorted(order)


@pytest.mark.django_db
def test_cancelled_session_has_no_picture_row(admin_client):
    body = change_page(admin_client, make_session(cancelled_at=timezone.now()))
    assert "share.png" not in body
    assert "data-share-file" not in body
    assert "Download picture" not in body


@pytest.mark.django_db
def test_a_failed_save_shares_the_saved_title(admin_client):
    from tests.test_admin import session_post

    session = make_session(title="Saved title")
    r = admin_client.post(
        reverse("admin:signups_session_change", args=[session.pk]),
        session_post(session, title="Typed title", max_people=0), **EN,
    )
    assert r.status_code == 200 and "errornote" in r.content.decode()
    button = tag(r.content.decode(), r"<button[^>]*data-share-file[^>]*>")
    assert 'data-title="Saved title"' in button


def test_share_template_and_script_hold_no_web_addresses():
    for path in (SHARE_TEMPLATE, SHARE_SCRIPT):
        assert "http" not in path.read_text(encoding="utf-8")


def test_share_script_offers_the_file_before_the_clipboard_check():
    script = SHARE_SCRIPT.read_text(encoding="utf-8")
    share = script.index("[data-share-file]")
    assert share < script.index("if (!navigator.clipboard) return;")
    assert "navigator.canShare" in script and "window.File" in script
    assert 'new File([""], "x.png", {type: "image/png"})' in script
    assert "navigator.share(" in script and "files: [file]" in script
    assert '"AbortError"' in script
    assert ".click()" in script  # other errors fall back to the download link
    # ES5, like the rest of the file.
    assert "?." not in script and "=>" not in script
    assert not re.search(r"\b(let|const|class)\s", script)
    # The live region is found before the early return, so the share code can use it.
    assert script.index('var status = document.querySelector(".share-status");') < share


def test_the_picture_is_shared_with_the_message_as_its_text():
    """Ruling 161: the WhatsApp message goes along as the text, so the link arrives
    tappable beside the picture (a QR code cannot be scanned on the phone showing it);
    where the browser cannot share both, the picture goes alone."""
    script = SHARE_SCRIPT.read_text(encoding="utf-8")
    assert 'document.getElementById("share-text")' in script
    assert "text: message ? message.value : \"\"" in script
    assert "navigator.canShare(withText)" in script
    share = script.index("navigator.share(data)")
    assert script.index("navigator.canShare(withText)") < share


# ---- Shortening with "…" (final review) ----

def short(limit):
    return lambda text: len(text) <= limit


def test_a_whole_last_word_that_fits_is_kept():
    """When the whole rest fits with "…", nothing is cut back to an earlier word."""
    assert share_picture._with_ellipsis("Sommerfest am See", short(30)) == "Sommerfest am See…"
    assert share_picture._with_ellipsis("Grillabend Bbq", short(20)) == "Grillabend Bbq…"


def test_a_cut_inside_a_word_still_goes_back_to_the_word_before():
    assert share_picture._with_ellipsis("Grillabend Sonnenberg", short(14)) == "Grillabend…"


def test_a_cut_at_a_space_keeps_the_word_before_it():
    assert share_picture._with_ellipsis("Grillabend am Weiher", short(14)) == "Grillabend am…"
