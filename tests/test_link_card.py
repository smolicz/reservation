"""The link card: a 1200 × 630 JPEG preview of a session for chat apps (Rulings 178–183)."""
import io
import random
import re
import threading
import time
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from django.core.cache import cache
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from PIL import Image, ImageColor, ImageDraw, JpegImagePlugin

from signups import link_card, share_picture
from signups.models import Session
from signups.pictures import CARD_RENDERER, card_url, card_version, process
from signups.share_picture import _cropped, _tile, _title_options, cover_bytes, text_width, texts_for
from tests.factories import jpeg_bytes, make_picture, make_session, make_signup
from tests.test_cover import with_cover
from theming.models import CACHE_KEY, Appearance
from theming.palette import build_palettes, contrast
from theming.theme import current_theme

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
JPEG_MAGIC = b"\xff\xd8\xff"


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


def card_of(session, theme=None):
    """The card's JPEG bytes as the view draws them: the cover read first (Ruling 260)."""
    theme = theme or current_theme()
    return link_card.draw(session, theme, link_card.cover_for(theme))


def picture_of(session, theme=None):
    """The card before encoding, with the cover as the view reads it."""
    theme = theme or current_theme()
    return link_card.picture(session, theme, link_card.cover_for(theme))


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


# ---- The card's version and address (§8.6) ----

def at(year, month, day, hour, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=timezone.get_current_timezone())


def set_look(**fields):
    appearance = Appearance.objects.get_or_create(pk=1)[0]
    for name, value in fields.items():
        setattr(appearance, name, value)
    appearance.save()
    cache.clear()
    return appearance


def version_now(session):
    return card_version(Session.objects.get(pk=session.pk), current_theme())


def card_path(session, version=None):
    return reverse("session_card", args=[session.public_id, version or version_now(session)])


def change_session(**fields):
    def change(session):
        Session.objects.filter(pk=session.pk).update(**fields)
    return change


def save_appearance(_session):
    Appearance.load().save()


def other_language(_session):
    from django.conf import settings
    settings.LANGUAGE_CODE = "en" if settings.LANGUAGE_CODE == "de" else "de"


@pytest.mark.django_db
@pytest.mark.parametrize("change", [
    change_session(title="Another title"),
    change_session(starts_at=at(2027, 3, 6, 13)),
    change_session(ends_at=at(2027, 3, 6, 17)),
    change_session(place="Another place"),
    change_session(is_example=True),
    save_appearance,
    other_language,
], ids=["title", "start", "end", "place", "example", "appearance save", "language"])
def test_the_version_changes_with_what_the_card_shows(settings, change):
    settings.LANGUAGE_CODE = "de"
    session = make_session(starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    before = version_now(session)
    change(session)
    cache.clear()
    assert version_now(session) != before


@pytest.mark.django_db
@pytest.mark.parametrize("change", [
    change_session(description="A new description"),
    change_session(max_people=12),
    change_session(fee_text="CHF 5"),
    lambda session: make_signup(session),
], ids=["description", "capacity", "fee", "sign-up"])
def test_the_version_stays_when_the_card_does_not_change(change):
    session = make_session()
    before = version_now(session)
    change(session)
    cache.clear()
    assert version_now(session) == before


@pytest.mark.django_db
def test_the_version_is_twelve_hex_digits_and_the_url_carries_it():
    session = make_session()
    theme = current_theme()
    version = card_version(session, theme)
    assert re.fullmatch(r"[0-9a-f]{12}", version)
    assert card_url(session, theme) == f"/s/{session.public_id}/card-{version}.jpg"


@pytest.mark.django_db
def test_a_new_cover_gives_a_new_version():
    session = make_session()
    before = version_now(session)
    with_cover(process(jpeg_bytes((1600, 600))))
    assert version_now(session) != before


@pytest.mark.django_db
def test_the_version_covers_the_club_name_the_card_draws(settings):
    """A blank club name draws the installation's CLUB_NAME: changing that setting
    changes the card, so it changes the version too."""
    set_look(club_name="")
    session = make_session()
    settings.CLUB_NAME = "Verein am See"
    blank = version_now(session)
    settings.CLUB_NAME = "Verein am Berg"
    assert version_now(session) != blank
    set_look(club_name="Elternverein Sonnenberg")
    named = version_now(session)
    settings.CLUB_NAME = "Verein im Tal"  # not drawn: the club has its own name
    assert version_now(session) == named


# ---- The view: headers, cache, 404 (§8.7, §8.8, §8.11) ----

@pytest.fixture
def counted(monkeypatch):
    """A counting stub of the draw."""
    calls = []

    def draw(session, theme, cover):
        calls.append(session.pk)
        time.sleep(0.05)  # long enough for a burst to arrive while it draws
        return JPEG_MAGIC + b"card of %d" % len(calls)

    monkeypatch.setattr(link_card, "draw", draw)
    return calls


@pytest.mark.django_db
def test_the_current_version_is_kept_for_good_with_its_etag(client, settings):
    settings.LANGUAGE_CODE = "de"
    session = make_session()
    version = version_now(session)
    r = client.get(card_path(session), **EN)
    assert r.status_code == 200
    assert r["Content-Type"] == "image/jpeg"
    assert r.content.startswith(JPEG_MAGIC)
    assert r["Cache-Control"] == "public, max-age=31536000, immutable"
    assert r["ETag"] == f'"{version}"'
    assert r["X-Content-Type-Options"] == "nosniff"
    assert r["Content-Security-Policy"] == "default-src 'none'"
    assert r["Content-Language"] == "de"
    assert not r.has_header("Vary")
    assert not r.has_header("Content-Disposition")


@pytest.mark.django_db
@pytest.mark.parametrize("header", ['"{v}"', 'W/"{v}"', '"other", "{v}"', "*"])
def test_a_matching_etag_gets_304(client, counted, header):
    session = make_session()
    version = version_now(session)
    r = client.get(card_path(session), HTTP_IF_NONE_MATCH=header.format(v=version), **EN)
    assert r.status_code == 304
    assert r.content == b""
    assert r["ETag"] == f'"{version}"'
    assert r["Cache-Control"] == "public, max-age=31536000, immutable"
    assert counted == []  # nothing drawn


@pytest.mark.django_db
def test_another_etag_gets_the_card(client, counted):
    session = make_session()
    r = client.get(card_path(session), HTTP_IF_NONE_MATCH='"000000000000"', **EN)
    assert r.status_code == 200 and r.content.startswith(JPEG_MAGIC)


@pytest.mark.django_db
def test_an_old_version_gets_the_current_card_for_five_minutes(client, settings):
    settings.LANGUAGE_CODE = "de"
    session = make_session(title="Old title")
    old = version_now(session)
    Session.objects.filter(pk=session.pk).update(title="New title")
    current = client.get(card_path(session), **EN)
    r = client.get(card_path(session, old), HTTP_IF_NONE_MATCH=f'"{old}"', **EN)
    assert r.status_code == 200
    assert r.content == current.content
    assert r["Cache-Control"] == "public, max-age=300"
    assert not r.has_header("ETag")
    assert r["Content-Language"] == "de"
    assert r["X-Content-Type-Options"] == "nosniff"
    assert not r.has_header("Vary")


@pytest.mark.django_db
def test_head_and_no_post(client, counted):
    session = make_session()
    assert client.head(card_path(session)).status_code == 200
    assert client.post(card_path(session)).status_code == 405


@pytest.mark.django_db
def test_two_requests_draw_once(client, counted):
    session = make_session()
    first = client.get(card_path(session), **EN)
    second = client.get(card_path(session), **EN)
    assert counted == [session.pk]
    assert first.content == second.content
    assert cache.get(f"link-card:{session.public_id}:{version_now(session)}") == first.content


@pytest.mark.django_db
def test_an_old_version_shares_the_cached_current_card(client, counted):
    session = make_session()
    client.get(card_path(session), **EN)
    client.get(card_path(session, "0123456789ab"), **EN)
    assert len(counted) == 1


@pytest.mark.django_db
def test_a_changed_session_draws_again(client, counted):
    session = make_session()
    client.get(card_path(session), **EN)
    Session.objects.filter(pk=session.pk).update(title="New title")
    client.get(card_path(session), **EN)
    assert len(counted) == 2


@pytest.mark.django_db
def test_card_bytes_are_kept_a_day_per_session_and_version(counted, monkeypatch):
    session = make_session()
    theme = current_theme()
    kept = []
    real_set = cache.set
    monkeypatch.setattr(cache, "set", lambda key, value, timeout: kept.append((key, timeout)) or
                        real_set(key, value, timeout))
    first = link_card.card_bytes(session, theme, "0123456789ab")
    assert link_card.card_bytes(session, theme, "0123456789ab") == first
    assert counted == [session.pk]
    assert kept == [(f"link-card:{session.public_id}:0123456789ab", 24 * 60 * 60)]
    link_card.card_bytes(session, theme, "ba9876543210")
    assert counted == [session.pk, session.pk]


@pytest.mark.django_db(transaction=True)
def test_eight_threads_on_a_fresh_version_draw_once(counted):
    session = make_session()
    current_theme()  # the appearance row exists before the burst
    path = card_path(session)
    start = threading.Barrier(8)
    results = [None] * 8

    def fetch(index):
        try:
            start.wait(timeout=5)
            response = Client().get(path, **EN)
            results[index] = (response.status_code, response.content)
        finally:
            connection.close()

    threads = [threading.Thread(target=fetch, args=(index,)) for index in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert counted == [session.pk]
    assert {result for result in results} == {(200, JPEG_MAGIC + b"card of 1")}


@pytest.mark.django_db
def test_the_draw_gets_the_theme_the_version_was_computed_from(client, monkeypatch):
    """One look per request: the card drawn under a version is the look that version names."""
    from signups import views

    session = make_session()
    path = card_path(session)
    given, drawn = [], []

    def theme_once():
        given.append(current_theme())
        return given[-1]

    monkeypatch.setattr(views, "current_theme", theme_once)
    monkeypatch.setattr(link_card, "draw", lambda session, theme, cover: drawn.append(theme) or JPEG_MAGIC)
    assert client.get(path, **EN).status_code == 200
    assert len(given) == 1 and len(drawn) == 1
    assert drawn[0] is given[0]


@pytest.mark.django_db
def test_the_drawing_reads_the_look_from_the_given_theme(settings, monkeypatch):
    """Palette, fonts, club name and cover focus come from the theme passed in, not from
    the appearance as it is by the time the card is drawn."""
    settings.LANGUAGE_CODE = "en"
    tall = process(two_colour_jpeg(size=(600, 1800)))  # red over blue, taller than the panel
    with_cover(tall, cover_focus="bottom", font="modern", club_name="Saved name", accent="#1d4ed8")
    session = make_session(title="Play afternoon")
    saved = current_theme()
    theme = replace(
        saved, light=build_palettes("#7b2cbf")[0], font="classic", heading_font="legible",
        club_name="Given name", cover=replace(saved.cover, focus="top"),
    )
    seen = []
    real = link_card.card_layout
    monkeypatch.setattr(link_card, "card_layout",
                        lambda texts, stem, cover, heading_stem: seen.append((texts, stem, heading_stem))
                        or real(texts, stem, cover, heading_stem))
    image = picture_of(session, theme)
    [(texts, stem, heading_stem)] = seen
    assert (texts.club, stem, heading_stem) == ("Given name", "literata", "atkinson-hyperlegible-next")
    assert close(image.getpixel((975, 315)), "#d62828", tolerance=24)  # the top of the cover
    lay = real(texts, stem, True)
    left, top, right, bottom = lay.tile
    assert image.getpixel((left + 10, (top + bottom) // 2)) == ImageColor.getrgb(theme.light.accent)
    assert image.getpixel((5, 5)) == ImageColor.getrgb(theme.light.bg)


class QueriesInside:
    """Stands in for the drawing lock and keeps the queries run while it is held. The
    cached appearance expires as the lock is taken: the worst moment for it."""

    def __init__(self):
        self.lock = threading.Lock()
        self.held = 0
        self.queries = []

    def __enter__(self):
        self.lock.acquire()
        self.held += 1
        cache.delete(CACHE_KEY)
        self.capture = CaptureQueriesContext(connection)
        self.capture.__enter__()

    def __exit__(self, *exc):
        self.capture.__exit__(*exc)
        self.queries += [query["sql"] for query in self.capture.captured_queries]
        self.lock.release()


@pytest.mark.django_db
def test_no_query_runs_inside_the_drawing_lock(client, settings, monkeypatch, drawn_texts):
    """The cover's bytes and the club name are read before the lock (Ruling 260): a
    burst of fetches waits for one draw, not for the database."""
    settings.LANGUAGE_CODE = "en"
    with_cover(process(two_colour_jpeg()), club_name="Elternverein Sonnenberg")  # red over blue
    session = make_session(title="Play afternoon")
    lock = QueriesInside()
    monkeypatch.setattr(link_card, "_lock", lock)
    r = client.get(card_path(session), **EN)
    assert r.status_code == 200
    assert lock.held == 1
    assert lock.queries == []
    [texts] = drawn_texts
    assert texts.club == "Elternverein Sonnenberg"  # from the theme the version was computed from
    assert close(opened(r.content).convert("RGB").getpixel((975, 100)), "#d62828", tolerance=24)


@pytest.mark.django_db
def test_the_cover_is_read_before_the_lock_and_passed_to_the_draw(monkeypatch):
    processed = process(two_colour_jpeg())
    with_cover(processed)
    session = make_session()
    given = []
    monkeypatch.setattr(link_card, "draw", lambda session, theme, cover: given.append(cover) or JPEG_MAGIC)
    link_card.card_bytes(session, current_theme(), "0123456789ab")
    assert given == [processed.large]
    with_cover(None)  # no cover: nothing to read
    link_card.card_bytes(session, current_theme(), "ba9876543210")
    assert given == [processed.large, None]


@pytest.mark.django_db
def test_unknown_and_cancelled_sessions_give_404(client, counted):
    assert client.get("/s/nosuchid/card-0123456789ab.jpg", **EN).status_code == 404
    cancelled = make_session(cancelled_at=timezone.now())
    assert client.get(card_path(cancelled), **EN).status_code == 404
    assert counted == []


@pytest.mark.django_db
def test_past_sessions_and_sessions_with_a_picture_are_served(client):
    past = make_session(starts_at=timezone.now() - timedelta(days=30))
    pictured = make_session()
    make_picture(pictured)
    for session in (past, pictured):
        r = client.get(card_path(session), **EN)
        assert r.status_code == 200 and r.content.startswith(JPEG_MAGIC)


# ---- What the card says (§8.2, §8.8, §8.9, Ruling 183) ----

@pytest.fixture
def drawn_texts(monkeypatch):
    """The texts each draw lays out."""
    seen = []
    real = link_card.card_layout

    def spy(texts, stem, cover, heading_stem=None):
        seen.append(texts)
        return real(texts, stem, cover, heading_stem)

    monkeypatch.setattr(link_card, "card_layout", spy)
    return seen


@pytest.mark.django_db
def test_the_card_is_in_the_installation_language_not_the_browsers(client, settings, drawn_texts):
    settings.LANGUAGE_CODE = "de"
    session = make_session(place="Gemeinschaftszentrum", is_example=True,
                           starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    assert client.get(card_path(session), **EN).status_code == 200
    [texts] = drawn_texts
    assert (texts.weekday, texts.day, texts.month) == ("SA", "6", "Mär")
    assert (texts.hours, texts.place) == ("14:00–16:30", "Gemeinschaftszentrum")
    assert texts.time == "14:00–16:30 · Gemeinschaftszentrum"
    assert texts.example == "Beispiel"


@pytest.mark.django_db
@pytest.mark.parametrize("language,tile,example", [("en", ("SAT", "6", "Mar"), "Example"),
                                                   ("de", ("SA", "6", "Mär"), "Beispiel")])
def test_card_texts(settings, language, tile, example):
    settings.LANGUAGE_CODE = language
    set_look(club_name="Elternverein Sonnenberg 🎈")
    session = make_session(title="Basteln 🎨 im Park", place="Park ‼", is_example=True,
                           starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    texts = link_card.card_texts(session, "figtree", current_theme())
    assert texts.club == "Elternverein Sonnenberg"
    assert texts.title == "Basteln im Park"
    assert (texts.hours, texts.place) == ("14:00–16:30", "Park !!")
    assert texts.time == "14:00–16:30 · Park !!"
    assert (texts.weekday, texts.day, texts.month) == tile
    assert texts.example == example


@pytest.mark.django_db
@pytest.mark.parametrize("place", ["", "🌳"])
def test_no_dot_without_a_place(settings, place):
    settings.LANGUAGE_CODE = "de"
    session = make_session(place=place, starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    texts = link_card.card_texts(session, "figtree", current_theme())
    assert (texts.hours, texts.place) == ("14:00–16:30", "")
    assert texts.time == "14:00–16:30"
    assert texts.example == ""


@pytest.mark.django_db
def test_nothing_private_is_passed_to_the_draw(client, drawn_texts):
    # A fixed 09:30 start on a day that is not the 17th: the draw's own hours and day must not
    # hold "17" by chance, as 15:00–17:00 or the 17th did (Ruling 640).
    day = timezone.localdate() + timedelta(days=7)
    day += timedelta(days=day.day == 17)
    starts_at = timezone.make_aware(datetime(day.year, day.month, day.day, 9, 30))
    session = make_session(
        title="Play afternoon", place="Community hall", description="Secret description words",
        fee_text="CHF 17 per child", max_people=93, starts_at=starts_at,
    )
    make_signup(session, name="Anna Muster", email="anna@example.ch")
    assert client.get(card_path(session), **EN).status_code == 200
    [texts] = drawn_texts
    every = " ".join(str(value) for value in vars(texts).values())
    for private in ("Secret", "description", "CHF", "17", "93", "Anna", "anna@", "/s/", "example.ch"):
        assert private not in every
    assert set(vars(texts)) == {"club", "title", "hours", "place", "weekday", "day", "month", "example"}


# ---- The layout (§8.3, §8.9) ----

STEMS = ["figtree", "nunito", "literata", "atkinson-hyperlegible-next"]
FONTS = [("modern", "figtree"), ("rounded", "nunito"), ("classic", "literata"),
         ("legible", "atkinson-hyperlegible-next")]
LONG = (
    "Weihnachtsbastelnachmittagsveranstaltung für Familien ‼ mit Kinderschminken 🎄, Ƈ Kuchen und Musik!!!"
)
VERY_LONG_PLACE = "Gemeinschaftszentrum Sonnenberg, Saal im ersten Stock, Eingang hinter dem Spielplatz"


def texts_of(session, stem="figtree"):
    return link_card.card_texts(session, stem, current_theme())


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
@pytest.mark.parametrize("cover", [True, False])
def test_the_tallest_stack_fits(settings, stem, cover):
    """Every title option fits: three lines at the largest size, the place on its own
    line and the badge."""
    settings.LANGUAGE_CODE = "de"
    texts = texts_of(make_session(is_example=True, place=VERY_LONG_PLACE), stem)
    lay = link_card._arrange(texts, stem, cover, link_card.TITLE_SIZES[0], ["Hg", "Äg", "Üg"])
    assert lay.example_line == "Beispiel"
    assert lay.place_line and lay.time_baseline < lay.place_baseline < lay.example_box[1]
    assert link_card.PAD <= lay.top and lay.bottom <= link_card.HEIGHT - link_card.PAD
    assert abs((lay.top + lay.bottom) / 2 - link_card.HEIGHT / 2) <= 1  # centred


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
@pytest.mark.parametrize("cover", [True, False])
def test_a_long_title_takes_three_lines_and_ends_in_an_ellipsis(settings, stem, cover):
    settings.LANGUAGE_CODE = "de"
    assert len(LONG) == 100
    texts = texts_of(make_session(title=LONG, place="Gemeinschaftszentrum Sonnenberg, Saal im ersten Stock"), stem)
    lay = link_card.card_layout(texts, stem, cover)
    width = 450 if cover else 766
    assert lay.title_x == (260 if cover else 378)
    assert lay.title_size in link_card.TITLE_SIZES
    assert len(lay.title_lines) == 3 and lay.title_lines[-1].endswith("…")
    for line in lay.title_lines:
        assert text_width(line, stem, lay.title_size, 800) <= width
    column = 654 if cover else 766
    # The place on its own line, which alone is shortened (Ruling 259).
    assert lay.time_line == texts.hours
    assert lay.place_line.endswith("…") and lay.place_line.startswith("Gemeinschaftszentrum Sonnenberg")
    assert text_width(lay.place_line, stem, 34, 500) <= column
    assert link_card.PAD <= lay.top and lay.bottom <= link_card.HEIGHT - link_card.PAD


SWISS_PLACES = ["Turnhalle Schulhaus Sonnenberg", "Familienzentrum, Bastelraum", "Gemeinschaftsraum, 1. Stock"]


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
@pytest.mark.parametrize("cover", [True, False])
@pytest.mark.parametrize("place", SWISS_PLACES)
def test_ordinary_places_show_whole(settings, stem, cover, place):
    """"time · place" on one line when it fits; else the place on its own line under the
    time, whole (Ruling 259)."""
    settings.LANGUAGE_CODE = "de"
    texts = texts_of(make_session(place=place, starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30)), stem)
    lay = link_card.card_layout(texts, stem, cover)
    column = 654 if cover else 766
    if text_width(texts.time, stem, 34, 500) <= column:
        assert (lay.time_line, lay.place_line) == ("14:00–16:30 · " + place, "")
    else:
        assert (lay.time_line, lay.place_line) == ("14:00–16:30", place)
        assert lay.place_baseline > lay.time_baseline
    if cover:  # beside the cover the column is narrow: these never fit with the time
        assert lay.place_line == place


@pytest.mark.django_db
@pytest.mark.parametrize("cover", [True, False])
def test_a_place_that_fits_with_the_time_shares_its_line(settings, cover):
    settings.LANGUAGE_CODE = "de"
    texts = texts_of(make_session(place="Waldhütte", starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30)))
    lay = link_card.card_layout(texts, "figtree", cover)
    assert (lay.time_line, lay.place_line, lay.place_baseline) == ("14:00–16:30 · Waldhütte", "", 0)


@pytest.mark.django_db
@pytest.mark.parametrize("cover", [True, False])
def test_the_place_line_is_drawn_muted_under_the_time(settings, cover):
    settings.LANGUAGE_CODE = "de"
    if cover:
        with_cover(process(two_colour_jpeg()))
    session = make_session(title="Spielnachmittag", place=VERY_LONG_PLACE)
    light = current_theme().light
    lay = link_card.card_layout(texts_of(session), "figtree", cover)
    assert lay.place_line
    image = picture_of(session)
    right = 710 if cover else 1144

    def inks(baseline):
        band = image.crop((lay.text_x, baseline - 24, right, baseline))
        return {colour for _count, colour in band.getcolors(maxcolors=100_000)}

    time_inks, place_inks = inks(lay.time_baseline), inks(lay.place_baseline)
    assert ImageColor.getrgb(light.text) in time_inks and ImageColor.getrgb(light.muted) not in time_inks
    assert ImageColor.getrgb(light.muted) in place_inks and ImageColor.getrgb(light.text) not in place_inks


def test_the_new_place_line_comes_with_a_new_renderer():
    """Cards cached under the old drawing are not reused (§8.6)."""
    assert CARD_RENDERER >= 2


def test_an_end_on_another_day_comes_with_a_new_renderer():
    """The card names the day of an end on a later day (Ruling 2927) and writes an end at
    midnight as 24:00 (Ruling 2952c); the server's cache and the chat apps fetch it anew
    (Ruling 2952b)."""
    assert CARD_RENDERER >= 3


@pytest.mark.django_db
def test_a_short_title_keeps_the_largest_size_and_sits_beside_the_tile(settings):
    settings.LANGUAGE_CODE = "en"
    texts = texts_of(make_session(title="Play afternoon"))
    lay = link_card.card_layout(texts, "figtree", True)
    assert (lay.title_size, lay.title_lines) == (64, ("Play afternoon",))
    left, top, right, bottom = lay.tile
    assert (left, right - left, bottom - top) == (56, 176, 196)
    assert lay.title_x == right + 28
    cap = -share_picture._font("figtree", "latin", 64, 800).getbbox("H", anchor="ls")[1]
    middle = (lay.title_baselines[0] - cap + lay.title_baselines[-1]) / 2
    assert abs(middle - (top + bottom) / 2) <= 1  # in the tile's middle, as on the poster


@pytest.mark.django_db
def test_without_a_cover_the_tile_is_centred_in_the_block(settings):
    settings.LANGUAGE_CODE = "en"
    lay = link_card.card_layout(texts_of(make_session()), "figtree", False)
    left, top, right, bottom = lay.tile
    assert ((left + right) / 2, (top + bottom) / 2) == (165, 315)
    assert lay.text_x == lay.title_x == 378


@pytest.mark.django_db
def test_a_badge_that_does_not_fit_is_dropped_and_the_title_kept(settings, monkeypatch):
    settings.LANGUAGE_CODE = "en"
    texts = texts_of(make_session(is_example=True, title="Forest afternoon with campfire and songs"))
    with_badge = link_card.card_layout(texts, "figtree", True)
    assert with_badge.example_line == "Example" and with_badge.example_box is not None
    monkeypatch.setattr(link_card, "EXAMPLE_SIZE", 300)
    without = link_card.card_layout(texts, "figtree", True)
    assert without.example_line == "" and without.example_box is None
    assert (without.title_size, without.title_lines) == (with_badge.title_size, with_badge.title_lines)


@pytest.mark.django_db
def test_an_empty_title_and_club_still_draw(settings):
    settings.LANGUAGE_CODE = "en"
    set_look(club_name="🎈")
    session = make_session(title="🎉🎉", place="🌳")
    texts = texts_of(session)
    assert (texts.club, texts.title) == ("", "")
    for cover in (True, False):
        lay = link_card.card_layout(texts, "figtree", cover)
        assert lay.title_lines == () and lay.club_line == ""
    assert Image.open(io.BytesIO(card_of(session))).size == (1200, 630)


# ---- The image (§8.4, §8.5, §8.10) ----

def opened(data):
    image = Image.open(io.BytesIO(data))
    assert image.format == "JPEG"
    return image


def noise_cover():
    """A cover as busy as a picture gets: every pixel random."""
    noise = random.Random(20).randbytes(1600 * 1200 * 3)
    out = io.BytesIO()
    Image.frombytes("RGB", (1600, 1200), noise).save(out, format="JPEG", quality=95)
    return process(out.getvalue())


@pytest.mark.django_db
@pytest.mark.parametrize("font,stem", FONTS)
def test_worst_case_is_a_small_baseline_jpeg(settings, font, stem):
    settings.LANGUAGE_CODE = "de"
    with_cover(noise_cover())
    set_look(font=font, club_name="Elternverein Sonnenberg-Gemeinschaftszentrum am See")
    session = make_session(title=LONG, place="Gemeinschaftszentrum Sonnenberg, Saal im ersten Stock",
                           is_example=True, starts_at=at(2027, 9, 30, 10), ends_at=at(2027, 9, 30, 11, 30))
    data = card_of(session)
    assert data.startswith(JPEG_MAGIC)
    assert len(data) <= 300_000
    image = opened(data)
    assert image.size == (1200, 630) and image.mode == "RGB"
    assert not image.info.get("progressive") and not image.info.get("progression")
    assert "icc_profile" not in image.info
    assert JpegImagePlugin.get_sampling(image) == 0  # 4:4:4: no chroma subsampling


@pytest.mark.django_db
def test_jpeg_settings(monkeypatch):
    saved = []
    real = Image.Image.save

    def spy(image, fp, format=None, **params):
        saved.append((image.mode, dict(image.info), format, params))
        return real(image, fp, format=format, **params)

    monkeypatch.setattr(Image.Image, "save", spy)
    card_of(make_session())
    [(mode, info, fmt, params)] = saved
    assert (mode, fmt) == ("RGB", "JPEG")
    assert params == {"quality": 88, "subsampling": 0, "optimize": True}
    assert "icc_profile" not in info and "exif" not in info


@pytest.mark.django_db
def test_too_many_bytes_lower_the_quality_then_drop_the_cover(monkeypatch):
    with_cover(process(two_colour_jpeg()))
    session = make_session()
    tried = []
    real = link_card._jpeg

    def spy(image, quality):
        data = real(image, quality)
        tried.append((quality, close(image.getpixel((1000, 100)), "#d62828", tolerance=24)))
        return data

    monkeypatch.setattr(link_card, "_jpeg", spy)
    # Fits at 76: 88 and 82 were too big.
    sizes = {quality: len(real(picture_of(session), quality)) for quality in (88, 82, 76)}
    monkeypatch.setattr(link_card, "MAX_BYTES", sizes[76])
    tried.clear()
    assert len(card_of(session)) == sizes[76]
    assert tried == [(88, True), (82, True), (76, True)]
    # Too big at 70: the layout without the cover.
    monkeypatch.setattr(link_card, "MAX_BYTES", 1000)
    tried.clear()
    image = opened(card_of(session)).convert("RGB")
    assert [quality for quality, _cover in tried] == [88, 82, 76, 70, 88, 82, 76, 70]
    assert [cover for _quality, cover in tried] == [True] * 4 + [False] * 4
    accent = current_theme().light.accent
    assert close(image.getpixel((20, 315)), accent, tolerance=12)  # the block


@pytest.mark.django_db
@pytest.mark.parametrize("corners", ["square", "soft", "round"])
def test_with_a_cover_the_panel_fills_the_right_and_the_tile_is_in_the_club_colour(settings, corners):
    settings.LANGUAGE_CODE = "en"
    set_look(accent="#c2410c", corners=corners)
    with_cover(process(two_colour_jpeg()))  # red over blue
    session = make_session(title="Play afternoon")
    light = current_theme().light
    image = picture_of(session)
    assert image.size == (1200, 630)
    for y in (5, 100, 250):
        assert image.getpixel((749, y)) == ImageColor.getrgb(light.bg)
        assert close(image.getpixel((750, y)), "#d62828", tolerance=24)
        assert close(image.getpixel((1199, y)), "#d62828", tolerance=24)
    for y in (400, 625):
        assert image.getpixel((749, y)) == ImageColor.getrgb(light.bg)
        assert close(image.getpixel((750, y)), "#1d4ed8", tolerance=24)
    lay = link_card.card_layout(texts_of(session), "figtree", True)
    left, top, right, bottom = lay.tile
    for x in (left + 10, right - 10):
        assert image.getpixel((x, (top + bottom) // 2)) == ImageColor.getrgb(light.accent)
    assert image.getpixel((left - 10, (top + bottom) // 2)) == ImageColor.getrgb(light.bg)
    # And through the JPEG, clear of the 8-pixel blocks the edge runs through.
    drawn = opened(card_of(session)).convert("RGB")
    assert close(drawn.getpixel((743, 100)), light.bg, tolerance=6)
    assert close(drawn.getpixel((752, 100)), "#d62828", tolerance=24)
    assert close(drawn.getpixel((left + 10, (top + bottom) // 2)), light.accent, tolerance=6)


@pytest.mark.django_db
@pytest.mark.parametrize("accent", ["#c2410c", "#f4d35e"])
def test_without_a_cover_the_block_holds_a_light_tile(settings, accent):
    settings.LANGUAGE_CODE = "en"
    set_look(accent=accent)
    session = make_session(title="Play afternoon")
    light = current_theme().light
    image = picture_of(session)
    for y in (5, 315, 625):  # clear of the rings
        assert image.getpixel((20, y)) == ImageColor.getrgb(light.accent)
    for y in (200, 315, 625):
        assert image.getpixel((329, y)) == ImageColor.getrgb(light.accent)
        assert image.getpixel((330, y)) == ImageColor.getrgb(light.bg)
    lay = link_card.card_layout(texts_of(session), "figtree", False)
    left, top, right, bottom = lay.tile
    for x in (left + 10, right - 10):
        assert image.getpixel((x, (top + bottom) // 2)) == ImageColor.getrgb(light.bg)
    assert image.getpixel((left - 10, (top + bottom) // 2)) == ImageColor.getrgb(light.accent)
    tile = image.crop((left + 3, top + 3, right - 3, bottom - 3))
    colours = {colour for _count, colour in tile.getcolors(maxcolors=100_000)}
    assert ImageColor.getrgb(light.link) in colours  # the date, readable on the light tile
    if accent == "#c2410c":
        assert light.link == light.accent  # a dark club colour: the date in the club colour itself
    # Soft rings, as on the poster: a lighter tint of the club colour in the block.
    block = {colour for _count, colour in image.crop((0, 0, 330, 630)).getcolors(maxcolors=100_000)}
    assert len(block) > 2


def as_hex(pixel):
    return "#%02x%02x%02x" % pixel


@pytest.mark.django_db
@pytest.mark.parametrize("accent", ["#f4e9a8", "#f4d35e", "#a7f3d0"])
def test_a_light_tile_on_a_pale_block_gets_a_wide_outline_that_stands_out(settings, accent):
    """The light tile and a pale block are almost the same colour: the tile's outline
    then has 3:1 against the block and is twice as wide, so a small preview shows it."""
    settings.LANGUAGE_CODE = "en"
    set_look(accent=accent)
    light = current_theme().light
    assert contrast(light.bg, light.accent) < 3
    session = make_session(title="Play afternoon")
    image = picture_of(session)
    left, top, right, bottom = link_card.card_layout(texts_of(session), "figtree", False).tile
    middle = (top + bottom) // 2
    frame = image.getpixel((left, middle))
    assert contrast(as_hex(frame), light.accent) >= 3
    for x in (left - 3, left + 2, right + 2, right - 3):  # 6 px: 3 outside the tile, 3 inside
        assert image.getpixel((x, middle)) == frame
    assert image.getpixel((left - 4, middle)) == ImageColor.getrgb(light.accent)
    assert image.getpixel((left + 3, middle)) == ImageColor.getrgb(light.bg)
    assert image.getpixel(((left + right) // 2, top - 3)) == frame
    assert image.getpixel(((left + right) // 2, bottom + 2)) == frame


@pytest.mark.django_db
@pytest.mark.parametrize("accent", ["#c2410c", "#1f6f5c", "#1d4ed8"])
def test_a_light_tile_on_a_strong_block_needs_no_wider_outline(settings, accent):
    settings.LANGUAGE_CODE = "en"
    set_look(accent=accent)
    light = current_theme().light
    assert contrast(light.bg, light.accent) >= 3
    session = make_session(title="Play afternoon")
    image = picture_of(session)
    left, top, right, bottom = link_card.card_layout(texts_of(session), "figtree", False).tile
    middle = (top + bottom) // 2
    assert image.getpixel((left - 1, middle)) == ImageColor.getrgb(light.accent)
    assert image.getpixel((left + 3, middle)) == ImageColor.getrgb(light.bg)


@pytest.mark.django_db
@pytest.mark.parametrize("cover", [True, False])
def test_the_card_is_light_whatever_the_dark_mode(cover):
    if cover:
        with_cover(process(two_colour_jpeg()))
    session = make_session()
    set_look(accent="#1d4ed8", dark_mode="auto")
    auto = card_of(session)
    set_look(dark_mode="off")
    assert card_of(session) == auto
    assert close(opened(auto).convert("RGB").getpixel((700, 620)), current_theme().light.bg, tolerance=3)


@pytest.mark.django_db
def test_an_example_card_shows_the_framed_badge(settings):
    settings.LANGUAGE_CODE = "en"
    session = make_session(is_example=True)
    lay = link_card.card_layout(texts_of(session), "figtree", False)
    left, top, right, bottom = lay.example_box
    assert lay.time_baseline < top and left == lay.text_x
    image = picture_of(session)
    light = current_theme().light
    middle = (top + bottom) // 2
    assert image.getpixel((left + 1, middle)) == ImageColor.getrgb(light.text)  # the frame
    assert image.getpixel((left + 5, middle)) == ImageColor.getrgb(light.bg)  # inside it
    assert image.getpixel((left - 3, middle)) == ImageColor.getrgb(light.bg)


@pytest.mark.django_db
@pytest.mark.parametrize("font,stem", FONTS)
def test_every_font_draws_in_its_own_file(monkeypatch, font, stem):
    set_look(font=font)
    calls = []
    real = share_picture._font

    def spy(*args):
        calls.append(args)
        return real(*args)

    monkeypatch.setattr(share_picture, "_font", spy)
    card_of(make_session(title="Łódź und Zürich"))
    assert {call[0] for call in calls} == {stem}


# ---- The head tags (§8.12, §8.13) ----

def meta_tags(html, key):
    """Every content of the meta tag with this property or name, unescaped."""
    import html as htmllib
    found = re.findall(r'<meta (?:property|name)="%s" content="([^"]*)">' % re.escape(key), html)
    return [htmllib.unescape(value) for value in found]


def head_of(client, session):
    response = client.get(reverse("session_detail", args=[session.public_id]), **EN)
    assert response.status_code == 200
    return response.content.decode().split("</head>")[0]


@pytest.mark.django_db
@pytest.mark.parametrize("language,alt", [
    ("de", "Laternenumzug – Samstag, 6. März 2027, 14:00–16:30, Community hall"),
    ("en", "Laternenumzug – Saturday, March 6, 2027, 14:00–16:30, Community hall"),
])
def test_a_session_without_a_picture_previews_as_the_card(client, settings, language, alt):
    settings.LANGUAGE_CODE = language  # the card's language, whatever the browser asks for
    settings.SITE_URL = "https://club.example"
    with_cover(process(jpeg_bytes((1600, 600))))
    Appearance.objects.filter(pk=1).update(logo=b"\x89PNG\r\n\x1a\n" + b"0" * 10, logo_type="image/png")
    cache.clear()
    session = make_session(title="Laternenumzug", starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    head = head_of(client, session)
    path = card_url(session, current_theme())
    assert meta_tags(head, "og:image") == ["https://club.example" + path]
    assert meta_tags(head, "og:image:width") == ["1200"]
    assert meta_tags(head, "og:image:height") == ["630"]
    assert meta_tags(head, "og:image:type") == ["image/jpeg"]
    assert meta_tags(head, "og:image:alt") == [alt]
    assert meta_tags(head, "twitter:card") == ["summary_large_image"]
    assert "og:image:secure_url" not in head
    assert "/brand/cover/" not in head.split('property="og:image"')[1].split(">")[0]
    # The address the page names is the current card, kept for good.
    r = client.get(path, **EN)
    assert r.status_code == 200 and r["Cache-Control"] == "public, max-age=31536000, immutable"


@pytest.mark.django_db
@pytest.mark.parametrize("place,example,alt", [
    ("Gemeinschaftszentrum", False, "Laternenumzug – Saturday, March 6, 2027, 14:00–16:30, Gemeinschaftszentrum"),
    ("", False, "Laternenumzug – Saturday, March 6, 2027, 14:00–16:30"),
    ("Gemeinschaftszentrum", True,
     "Example: Laternenumzug – Saturday, March 6, 2027, 14:00–16:30, Gemeinschaftszentrum"),
    ("", True, "Example: Laternenumzug – Saturday, March 6, 2027, 14:00–16:30"),
], ids=["place", "no place", "example", "example without a place"])
def test_the_alt_text_says_what_the_card_shows(client, settings, place, example, alt):
    """The place, and "Example:" first for an example session; no comma without a place
    (Ruling 261)."""
    settings.LANGUAGE_CODE = "en"
    session = make_session(title="Laternenumzug", place=place, is_example=example,
                           starts_at=at(2027, 3, 6, 14), ends_at=at(2027, 3, 6, 16, 30))
    assert meta_tags(head_of(client, session), "og:image:alt") == [alt]


@pytest.mark.django_db
def test_the_alt_text_is_escaped_not_cleaned(client):
    session = make_session(title='Fest "Zäme" <b>🎈</b> & Co')
    head = head_of(client, session)
    [alt] = meta_tags(head, "og:image:alt")
    assert alt.startswith('Fest "Zäme" <b>🎈</b> & Co – ')
    assert "<b>" not in head


@pytest.mark.django_db
def test_a_session_with_a_picture_keeps_it(client, settings):
    settings.SITE_URL = "https://club.example"
    session = make_session()
    picture = make_picture(session, description="A tower")
    head = head_of(client, session)
    [image] = meta_tags(head, "og:image")
    assert f"/s/{session.public_id}/picture/small.jpg?v=" in image
    assert meta_tags(head, "og:image:width") == [str(picture.small_width)]
    assert meta_tags(head, "og:image:alt") == ["A tower"]
    assert "card-" not in head and meta_tags(head, "og:image:type") == []


@pytest.mark.django_db
def test_a_cancelled_session_keeps_the_cover_then_the_logo(client, settings):
    settings.SITE_URL = "https://club.example"
    session = make_session(cancelled_at=timezone.now())
    assert meta_tags(head_of(client, session), "og:image") == []
    Appearance.objects.update_or_create(pk=1, defaults={"logo": b"\x89PNG\r\n\x1a\n" + b"0" * 10,
                                                        "logo_type": "image/png"})
    cache.clear()
    [logo] = meta_tags(head_of(client, session), "og:image")
    assert logo.startswith("https://club.example/brand/logo?v=")
    with_cover(process(jpeg_bytes((1600, 600))))
    head = head_of(client, session)
    [cover] = meta_tags(head, "og:image")
    assert cover.startswith("https://club.example/brand/cover/small.jpg?v=")
    assert "card-" not in head and meta_tags(head, "og:image:type") == []


@pytest.mark.django_db
def test_the_card_is_only_in_the_context_for_a_session_without_a_picture(client):
    plain, pictured, cancelled = make_session(), make_session(), make_session(cancelled_at=timezone.now())
    emoji = make_session(title="🎉🎈")
    make_picture(pictured)
    for session, has_card in ((plain, True), (pictured, False), (cancelled, False), (emoji, False)):
        response = client.get(reverse("session_detail", args=[session.public_id]), **EN)
        assert ("card_url" in response.context) is has_card
        assert ("card_alt" in response.context) is has_card


# ---- No card without its title (Ruling 258) ----

@pytest.mark.django_db
@pytest.mark.parametrize("title,shown", [
    ("Play afternoon", True),
    ("Łódź und Zürich", True),
    ("Basteln 🎨 im Park ‼", True),
    ("Sommerfest 2027", True),
    ("Зустріч / Meeting", True),  # half of the letters
    ("Ab Жж", True),
    ("A Жж", False),  # one of three
    ("Ƈ Жж", False),
    ("Зустріч українських родин", False),
    ("لقاء العائلات", False),
    ("🎉🎈", False),
    ("🎉 ‼ 🎈", False),
])
def test_the_card_needs_half_of_the_titles_letters(title, shown):
    assert link_card.card_can_show(make_session(title=title), current_theme()) is shown


@pytest.mark.django_db
@pytest.mark.parametrize("font", ["standard", "modern", "rounded", "classic", "legible"])
def test_every_font_decides_with_its_own_letters(font):
    set_look(font=font)
    assert link_card.card_can_show(make_session(title="Łódź und Zürich"), current_theme())
    assert not link_card.card_can_show(make_session(title="Зустріч українських родин"), current_theme())


@pytest.mark.django_db
@pytest.mark.parametrize("title", ["Зустріч українських родин", "لقاء العائلات", "🎉🎈"])
def test_a_title_the_card_cannot_draw_previews_as_the_cover_then_the_logo(client, settings, title):
    """The card would show an empty title column: the page keeps the cover or the logo,
    as a cancelled session does (Ruling 258)."""
    settings.SITE_URL = "https://club.example"
    session = make_session(title=title)
    head = head_of(client, session)
    assert meta_tags(head, "og:image") == [] and "card-" not in head
    Appearance.objects.update_or_create(pk=1, defaults={"logo": b"\x89PNG\r\n\x1a\n" + b"0" * 10,
                                                        "logo_type": "image/png"})
    cache.clear()
    [logo] = meta_tags(head_of(client, session), "og:image")
    assert logo.startswith("https://club.example/brand/logo?v=")
    with_cover(process(jpeg_bytes((1600, 600))))
    head = head_of(client, session)
    [cover] = meta_tags(head, "og:image")
    assert cover.startswith("https://club.example/brand/cover/small.jpg?v=")
    assert "card-" not in head and meta_tags(head, "og:image:type") == []
    # The card itself is still served (§8.8): only the page decides which image it names.
    assert client.get(card_path(session), **EN).status_code == 200


@pytest.mark.django_db
def test_the_home_page_keeps_its_preview(client):
    with_cover(process(jpeg_bytes((1600, 600))))
    make_session()
    html = client.get("/", **EN).content.decode()
    [image] = meta_tags(html, "og:image")
    assert "/brand/cover/small.jpg?v=" in image and "card-" not in html
