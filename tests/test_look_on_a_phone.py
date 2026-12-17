"""Round 54: the look on a phone (Rulings 1001-1013; the builder check, 1021-1030, binds)."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.core import signing
from django.utils import timezone, translation

from tests.test_look_code import DEFAULT_CODE, OTHER, OTHER_CODE
from theming.look_code import read_look_code
from theming.look_preview import (
    COOKIE, LOOK_PREVIEW_HOURS, SALT, NotAPreview, Preview, PreviewEnded, ends_at, make_token,
    read_token, seconds_left, when_words,
)

ZURICH = ZoneInfo("Europe/Zurich")
MADE = datetime(2026, 12, 16, 14, 30, 12, 345678, tzinfo=ZURICH)


def at(monkeypatch, moment):
    monkeypatch.setattr(timezone, "now", lambda: moment)


# --- the token (Rulings 1002, 1024; plan task 1) ------------------------------------------------

def test_the_names():
    assert (LOOK_PREVIEW_HOURS, COOKIE, SALT) == (48, "look_preview", "theming.look-preview")


def test_the_round_trip(monkeypatch):
    at(monkeypatch, MADE)
    token, until = make_token(OTHER_CODE)
    assert until == int(MADE.timestamp()) + 48 * 60 * 60  # whole seconds since 1970
    preview = read_token(token)
    assert preview == Preview(OTHER_CODE, read_look_code(OTHER_CODE), until)
    assert preview.look == OTHER


def test_the_token_holds_the_code_and_its_end_signed_with_the_salt(monkeypatch):
    at(monkeypatch, MADE)
    token, until = make_token(DEFAULT_CODE)
    assert signing.loads(token, salt=SALT) == {"c": DEFAULT_CODE, "u": until}
    assert "/" not in token  # one part of the address


def test_now_may_be_given():
    token, until = make_token(DEFAULT_CODE, now=MADE)
    assert until == int(MADE.timestamp()) + 48 * 60 * 60
    assert read_token(token, now=MADE + timedelta(hours=47)).until == until
    with pytest.raises(PreviewEnded):
        read_token(token, now=MADE + timedelta(hours=49))


def changed(token: str, index: int) -> str:
    char = token[index]
    return token[:index] + ("A" if char != "A" else "B") + token[index + 1:]


@pytest.mark.parametrize("index", [0, 20, -30, -1])
def test_a_changed_character_is_not_a_preview(monkeypatch, index):
    at(monkeypatch, MADE)
    token, _until = make_token(OTHER_CODE)
    with pytest.raises(NotAPreview):
        read_token(changed(token, index))


def test_another_salt_is_not_a_preview(monkeypatch):
    at(monkeypatch, MADE)
    _token, until = make_token(OTHER_CODE)
    token = signing.dumps({"c": OTHER_CODE, "u": until}, salt="signups.something-else")
    with pytest.raises(NotAPreview):
        read_token(token)


@pytest.mark.parametrize("payload", [
    OTHER_CODE, ["look1", 1], None, 7, {}, {"c": OTHER_CODE}, {"u": 1897600000},
    {"c": OTHER_CODE, "u": "1897600000"}, {"c": OTHER_CODE, "u": 1897600000.5},
    {"c": OTHER_CODE, "u": True}, {"c": 1, "u": 1897600000},
    {"c": OTHER_CODE, "u": 1897600000, "x": 1},
])
def test_a_payload_of_the_wrong_shape_is_not_a_preview(monkeypatch, payload):
    at(monkeypatch, MADE)
    with pytest.raises(NotAPreview):
        read_token(signing.dumps(payload, salt=SALT))


@pytest.mark.parametrize("code", [
    "look5/" + OTHER_CODE[6:], OTHER_CODE.replace("confetti", "stripes"), "", "look1/",  # look5: Ruling 4338 (look4: 3926)
    OTHER_CODE.replace("e4572e", "e45"),
])
def test_a_code_this_version_does_not_read_is_not_a_preview(monkeypatch, code):
    at(monkeypatch, MADE)
    until = int(MADE.timestamp()) + 3600
    with pytest.raises(NotAPreview):
        read_token(signing.dumps({"c": code, "u": until}, salt=SALT))


def test_an_ended_link_has_ended_whatever_its_code(monkeypatch):
    """Ruling 1040b: the end is checked before the code, so an old link says it has ended."""
    at(monkeypatch, MADE)
    token = signing.dumps({"c": "look2/" + OTHER_CODE[6:], "u": int(MADE.timestamp()) - 1}, salt=SALT)
    with pytest.raises(PreviewEnded):
        read_token(token)


def test_rubbish_is_not_a_preview():
    for token in ("", "end", "abc:def", "a:b:c", "é:é:é"):
        with pytest.raises(NotAPreview):
            read_token(token)


def test_it_lasts_48_hours_by_the_clock_of_django(monkeypatch):
    at(monkeypatch, MADE)
    token, until = make_token(OTHER_CODE)
    at(monkeypatch, MADE + timedelta(hours=47, minutes=59))
    assert read_token(token).until == until
    assert 59 < seconds_left(until) <= 60  # the end is in whole seconds
    at(monkeypatch, MADE + timedelta(hours=48, seconds=1))
    with pytest.raises(PreviewEnded):
        read_token(token)
    assert seconds_left(until) <= 0


def test_the_end_is_an_aware_moment(monkeypatch):
    at(monkeypatch, MADE)
    _token, until = make_token(OTHER_CODE)
    end = ends_at(until)
    assert end.tzinfo is not None
    assert end == MADE.replace(microsecond=0) + timedelta(hours=48)


def test_the_words_of_the_end_in_german_and_english():
    """Ruling 1028: the day, DATE_FORMAT and H:i, joined by ", ", in the club's time zone."""
    until = int(datetime(2026, 12, 18, 14, 30, tzinfo=ZURICH).timestamp())
    with translation.override("de"):
        assert when_words(until) == "Fr, 18. Dezember 2026, 14:30"
    with translation.override("en"):
        assert when_words(until) == "Fri, Dec. 18, 2026, 14:30"
    preview = Preview(OTHER_CODE, read_look_code(OTHER_CODE), until)
    with translation.override("en"):
        assert preview.when == "Fri, Dec. 18, 2026, 14:30"


def test_the_words_are_in_the_clubs_time_zone_in_summer_too():
    until = int(datetime(2027, 7, 1, 9, 5, tzinfo=ZURICH).timestamp())
    with translation.override("de"):
        assert when_words(until) == "Do, 1. Juli 2027, 09:05"


# --- wearing it (Rulings 1004-1007, 1021-1023, 1027; plan task 2) -------------------------------

import re  # noqa: E402
from html import unescape  # noqa: E402

from django.core import mail  # noqa: E402
from django.http import HttpResponse  # noqa: E402
from django.test import Client, RequestFactory  # noqa: E402
from django.urls import reverse  # noqa: E402

from signups.middleware import LookPreview  # noqa: E402
from signups.models import Signup  # noqa: E402
from tests.factories import make_session, make_signup  # noqa: E402
from tests.test_appearance_admin import EN, PREVIEW_URL, set_appearance  # noqa: E402
from tests.test_look_code import DEFAULT  # noqa: E402
from tests.test_look_for_a_season import today_plan  # noqa: E402
from theming.icons import icons_version  # noqa: E402
from theming.look_code import look_code  # noqa: E402
from theming.models import LOOK, Appearance  # noqa: E402
from theming.theme import current_theme, own_theme, theme_from  # noqa: E402

SAVED = {**DEFAULT, "accent": "#a23b72"}
# Follows the device, so the light colours are on screen; another font, so the CSS shows it.
SEEN = {**DEFAULT, "accent": "#e4572e", "font": "modern", "corners": "round"}
SEEN_CODE = look_code(SEEN)
BAND = "Preview of a look that is not saved. Only in this browser, until Fri, Dec. 18, 2026, 14:30."


def accent_of(look) -> str:
    return theme_from(Appearance(**look)).light.accent


def own():
    return set_appearance(**SAVED, club_name="Sonnenberg", notice_text="Bring a hat")


def wear(client, code=SEEN_CODE) -> int:
    """Gives ``client`` the cookie a link would set, and returns its end."""
    token, until = make_token(code)
    client.cookies[COOKIE] = token
    return until


def style_of(html) -> str:
    [style] = re.findall(r"<style>(.*?)</style>", html, re.S)
    return style


def band_of(html) -> str:
    found = re.findall(r'<div class="look-preview-band" style="--col:64rem">.*?</div>', html, re.S)  # Ruling 3424
    return found[0] if found else ""


def text(html) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


@pytest.mark.django_db
def test_the_home_page_wears_the_preview(client):
    own()
    wear(client)
    html = client.get("/", **EN).content.decode()
    style = style_of(html)
    assert f"--accent:{accent_of(SEEN)};" in style
    assert f"--accent:{accent_of(SAVED)};" not in style
    assert '"Figtree"' in style and "--radius:18px;" in style
    assert "Sonnenberg" in html and "Bring a hat" in html  # the name and the notice stay the saved ones


@pytest.mark.django_db
def test_a_session_page_wears_it(client):
    own()
    session = make_session()
    wear(client)
    html = client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()
    assert f"--accent:{accent_of(SEEN)};" in style_of(html)
    assert f"--accent:{accent_of(SAVED)};" not in style_of(html)


@pytest.mark.django_db
def test_without_the_cookie_the_page_is_the_saved_look(client):
    own()
    wear(Client())  # another browser
    html = client.get("/", **EN).content.decode()
    assert f"--accent:{accent_of(SAVED)};" in style_of(html)
    assert "look-preview-band" not in html


@pytest.mark.django_db
def test_every_families_page_wears_it_with_the_band_before_the_header(client):
    own()
    session = make_session()
    signup = make_signup(session)
    pending = make_signup(session, status=Signup.Status.PENDING)
    wear(client)
    strict = Client(enforce_csrf_checks=True)
    wear(strict)
    pages = {
        "home": client.get("/", **EN),
        "session": client.get(reverse("session_detail", args=[session.public_id]), **EN),
        "sent": client.get(reverse("signup_sent", args=[session.public_id]), **EN),
        "confirm result": client.get(reverse("confirm", args=[pending.token]), **EN),
        "manage": client.get(reverse("manage", args=[signup.token]), **EN),
        "privacy": client.get(reverse("privacy"), **EN),
        "not found": client.get("/s/nope/", **EN),
        "expired form": strict.post(reverse("session_detail", args=[session.public_id]),
                                    {"name": "Anna", "email": "anna@example.ch", "adults": "1"}, **EN),
    }
    assert {name: r.status_code for name, r in pages.items()} == {
        **{name: 200 for name in pages}, "not found": 404, "expired form": 403}
    for name, response in pages.items():
        html = response.content.decode()
        assert f"--accent:{accent_of(SEEN)};" in style_of(html), name
        assert re.search(r'<body><div class="look-preview-band" style="--col:64rem">', html), name
        assert html.index("look-preview-band") < html.index('<header class="site-header'), name
        assert "no-store" in response["Cache-Control"], name


@pytest.mark.django_db
def test_the_band_says_what_it_is_until_when_and_how_to_end_it(client, monkeypatch):
    at(monkeypatch, MADE)
    own()
    wear(client)
    band = band_of(client.get("/", **EN).content.decode())
    assert text(band) == f"{BAND} End preview"
    assert re.fullmatch(
        r'<div class="look-preview-band" style="--col:64rem"><p>[^<]+ <a href="/look/end/">End preview</a></p></div>',
        band)


@pytest.mark.django_db
def test_the_band_is_no_landmark_and_says_nothing_to_screen_readers(client):
    own()
    wear(client)
    band = band_of(client.get("/", **EN).content.decode())
    assert "role=" not in band and "aria-" not in band and "inert" not in band


@pytest.mark.django_db
def test_the_bands_styles_are_in_the_pages_own_style(client):
    """Ruling 1027: appended to theme_css; no <style> in <body>, and site.css stays as it is."""
    own()
    wear(client)
    html = client.get("/", **EN).content.decode()
    style = style_of(html)
    assert style.startswith(theme_from(Appearance(**SEEN)).page_css)
    band_css = style[len(theme_from(Appearance(**SEEN)).page_css):]
    assert band_css.startswith(".look-preview-band{")
    assert "background:#1b1b1b" in band_css and "color:#fff" in band_css
    assert "1px solid #5c5c5c" in band_css
    assert "min-height:44px" in band_css
    # The link: a 44 px target from its padding, its line as tall as the others (Ruling 1040d).
    assert "padding-block:calc(22px - .75em);margin-block:calc(.75em - 22px)" in band_css
    # Ruling 1044: the focus shows on the words only, white behind them, so the tall target's
    # ring never covers the line above.
    assert (".look-preview-band a:focus-visible{outline:2px solid transparent;background:#fff;"
            "background-clip:content-box;color:#1b1b1b}") in band_css
    assert "var(--accent" not in band_css and "var(--link" not in band_css  # the same in every look
    assert "sticky" not in band_css and "fixed" not in band_css
    assert "<style" not in html[html.index("<body"):]


@pytest.mark.django_db
def test_without_a_preview_the_page_has_no_band_and_no_band_styles(client):
    own()
    html = client.get("/", **EN).content.decode()
    assert "look-preview-band" not in html
    assert style_of(html) == current_theme().page_css
    assert "<body>\n" in html


@pytest.mark.django_db
def test_the_organiser_area_never_wears_it(admin_client):
    own()
    wear(admin_client)
    for url in ("/admin/", "/admin/theming/appearance/1/change/"):
        html = admin_client.get(url, **EN).content.decode()
        assert own_theme().admin_css in html, url
        assert "look-preview-band" not in html, url
    preview = admin_client.get(PREVIEW_URL + "?accent=%23123456&mode=light", **EN).content.decode()
    assert "look-preview-band" not in preview
    assert f"--accent:{accent_of({**DEFAULT, 'accent': '#123456'})};" in preview
    assert f"--accent:{accent_of(SEEN)};" not in preview


@pytest.mark.django_db
def test_the_cached_appearance_is_never_changed(client, monkeypatch):
    own()
    cached = Appearance.load()
    before = {name: getattr(cached, name) for name in LOOK}
    monkeypatch.setattr(Appearance, "load", classmethod(lambda cls: cached))
    wear(client)
    assert f"--accent:{accent_of(SEEN)};" in style_of(client.get("/", **EN).content.decode())
    assert {name: getattr(cached, name) for name in LOOK} == before
    assert not hasattr(cached, "plan_stamp")


@pytest.mark.django_db
def test_a_plan_is_set_aside_and_the_icons_keep_the_familys_version(client):
    own()
    today_plan()
    families = current_theme()
    assert families.light.accent != accent_of(SAVED)  # the plan's colour
    wear(client)
    html = client.get("/", **EN).content.decode()
    style = style_of(html)
    assert f"--accent:{accent_of(SEEN)};" in style
    assert f"--accent:{families.light.accent};" not in style
    assert f'apple-touch-icon.png?v={icons_version(families)}"' in html
    assert f"/favicon.svg?v={families.version}" in html


@pytest.mark.django_db
def test_the_mode_and_the_colour_bar_follow_the_preview(client):
    own()
    wear(client, look_code({**SEEN, "dark_mode": "on", "motion": "fade"}))
    html = client.get("/", **EN).content.decode()
    assert '<html lang="en" data-mode="dark" data-motion="fade">' in html
    dark = theme_from(Appearance(**{**SEEN, "dark_mode": "on"}))
    assert f'<meta name="theme-color" content="{dark.theme_color_dark}">' in html


@pytest.mark.django_db
def test_an_email_sent_during_a_preview_wears_the_saved_look(client):
    own()
    session = make_session()
    wear(client)
    data = {"name": "Anna", "email": "anna@example.ch", "adults": "1", "children": "0", "website": ""}
    assert client.post(reverse("session_detail", args=[session.public_id]), data, **EN).status_code == 302
    (message,) = mail.outbox
    [(html, _type)] = message.alternatives
    saved = current_theme().light
    assert f"background:{saved.accent}" in html
    assert accent_of(SEEN) not in html


@pytest.mark.django_db
def test_the_pictures_keep_the_saved_look(client):
    own()
    wear(client)
    svg = client.get("/favicon.svg")
    assert current_theme().light.accent in svg.content.decode()
    assert svg["Cache-Control"] == "public, max-age=3600"
    assert "Cookie" not in svg.get("Vary", "")
    manifest = client.get("/manifest.webmanifest")
    assert manifest["Cache-Control"] == "no-cache"
    assert accent_of(SEEN) not in manifest.content.decode()


@pytest.mark.django_db
def test_a_preview_page_is_kept_by_no_cache(client):
    own()
    wear(client)
    response = client.get("/", **EN)
    assert set(response["Cache-Control"].split(", ")) == {"private", "no-store"}
    assert "Cookie" in response["Vary"]


@pytest.mark.django_db
def test_a_normal_page_keeps_its_headers(client):
    own()
    response = client.get("/", **EN)
    assert "Cache-Control" not in response
    assert COOKIE not in response.cookies


def finish(request, worn=False, content_type="text/html; charset=utf-8"):
    """The middleware around a view that answers an empty page and says whether it wore a
    preview, as the context processor does."""
    def view(request):
        if worn:
            request.look_preview_worn = True
        return HttpResponse("", content_type=content_type)
    return LookPreview(view)(request)


@pytest.mark.django_db
def test_the_middleware_reads_the_cookie_and_finishes_the_response():
    factory = RequestFactory()
    token, until = make_token(SEEN_CODE)
    request = factory.get("/", HTTP_COOKIE=f"{COOKIE}={token}")
    response = finish(request, worn=True)
    assert request.look_preview == Preview(SEEN_CODE, read_look_code(SEEN_CODE), until)
    assert set(response["Cache-Control"].split(", ")) == {"private", "no-store"}
    assert response["Vary"] == "Cookie"
    assert COOKIE not in response.cookies
    plain = factory.get("/")
    response = finish(plain)
    assert plain.look_preview is None
    assert "Cache-Control" not in response and "Vary" not in response


@pytest.mark.django_db
def test_a_response_that_did_not_wear_it_keeps_its_headers():
    """A redirect, a picture or a feed draws no page in the look (Ruling 1023)."""
    token, _until = make_token(SEEN_CODE)
    request = RequestFactory().get("/", HTTP_COOKIE=f"{COOKIE}={token}")
    response = finish(request)
    assert "Cache-Control" not in response and "Vary" not in response
    request = RequestFactory().get("/favicon.svg", HTTP_COOKIE=f"{COOKIE}={token}")
    response = finish(request, worn=True, content_type="image/svg+xml")
    assert "Cache-Control" not in response and "Vary" not in response


def deleted(response) -> bool:
    cookie = response.cookies.get(COOKIE)
    return (cookie is not None and cookie.value == "" and cookie["max-age"] == 0
            and cookie["path"] == "/" and cookie["samesite"] == "Lax")


@pytest.mark.django_db
@pytest.mark.parametrize("spoil", ["changed", "ended", "unreadable"])
def test_a_bad_cookie_is_deleted_and_the_page_is_the_saved_look(client, monkeypatch, spoil):
    own()
    at(monkeypatch, MADE)
    if spoil == "changed":
        token, _until = make_token(SEEN_CODE)
        client.cookies[COOKIE] = changed(token, 30)
    elif spoil == "ended":
        wear(client)
        at(monkeypatch, MADE + timedelta(hours=48, seconds=1))
    else:
        client.cookies[COOKIE] = signing.dumps({"c": "look2/x", "u": int(MADE.timestamp()) + 60}, salt=SALT)
    response = client.get("/", **EN)
    html = response.content.decode()
    assert f"--accent:{accent_of(SAVED)};" in style_of(html)
    assert "look-preview-band" not in html
    assert deleted(response)
    # Ruling 1040c: a response that deletes the cookie is this browser's alone.
    assert set(response["Cache-Control"].split(", ")) == {"private", "no-store"}


@pytest.mark.django_db
def test_the_band_ends_the_preview(client):
    """«End preview» (Ruling 1008): a GET that deletes the cookie and goes home."""
    own()
    wear(client)
    response = client.get("/look/end/", **EN)
    assert response.status_code == 303
    assert response["Location"] == "/"
    assert deleted(response)
    assert set(response["Cache-Control"].split(", ")) == {"private", "no-store"}
    html = client.get("/", **EN).content.decode()
    assert f"--accent:{accent_of(SAVED)};" in style_of(html)
    assert "look-preview-band" not in html


# --- the families' two addresses (Rulings 1003, 1008, 1030; plan task 3) ------------------------

from django.urls import resolve  # noqa: E402

from theming.look_preview import preview_link  # noqa: E402

ENDED = "This preview has ended."
ENDED_TEXT = "A preview link lasts two days. Ask the club for a new one, or see the site as it is."


def link_path(code=SEEN_CODE) -> tuple[str, int]:
    token, until = make_token(code)
    return reverse("look_preview", args=[token]), until


def test_the_link_is_the_site_address_and_the_token(settings):
    settings.SITE_URL = "https://club.example.ch"
    token, _until = make_token(SEEN_CODE)
    assert preview_link(token) == f"https://club.example.ch/look/{token}/"


def test_the_end_comes_first_so_no_token_can_stand_for_it():
    assert reverse("look_preview", args=["end"]) == "/look/end/"
    assert resolve("/look/end/").url_name == "look_end"
    token, _until = make_token(SEEN_CODE)
    assert resolve(f"/look/{token}/").url_name == "look_preview"


@pytest.mark.django_db
def test_a_good_link_sets_the_cookie_and_goes_home(client, monkeypatch):
    own()
    at(monkeypatch, MADE)
    path, until = link_path()
    at(monkeypatch, MADE + timedelta(hours=1))
    response = client.get(path, **EN)
    assert response.status_code == 303
    assert response["Location"] == "/"
    cookie = response.cookies[COOKIE]
    assert cookie.value == path.split("/")[2]
    assert cookie["httponly"] is True and cookie["samesite"] == "Lax" and cookie["path"] == "/"
    assert not cookie["secure"]  # only on a secure request
    assert cookie["max-age"] == 47 * 60 * 60 == until - int((MADE + timedelta(hours=1)).timestamp())
    assert set(response["Cache-Control"].split(", ")) == {"private", "no-store"}
    html = client.get("/", **EN).content.decode()
    assert f"--accent:{accent_of(SEEN)};" in style_of(html)
    assert band_of(html)


@pytest.mark.django_db
def test_on_a_secure_request_the_cookie_is_secure(client):
    own()
    path, _until = link_path()
    response = client.get(path, secure=True, **EN)
    assert response.status_code == 303
    assert response.cookies[COOKIE]["secure"] is True


@pytest.mark.django_db
def test_an_https_site_makes_the_cookie_secure_even_behind_a_plain_proxy(client, settings):
    """Ruling 1045: like the session and CSRF cookies, Secure when the site's address is
    https, also when the request reaches Django as plain http (a proxy without TRUST_PROXY)."""
    own()
    settings.SESSION_COOKIE_SECURE = True
    path, _until = link_path()
    response = client.get(path, **EN)
    assert response.status_code == 303
    assert response.cookies[COOKIE]["secure"] is True


@pytest.mark.django_db
def test_the_cookie_lasts_what_the_link_has_left(client, monkeypatch):
    own()
    at(monkeypatch, MADE)
    path, _until = link_path()
    at(monkeypatch, MADE + timedelta(hours=47, minutes=59))
    assert client.get(path).cookies[COOKIE]["max-age"] == 60  # rounded up, never 0 for a live link


@pytest.mark.django_db
@pytest.mark.parametrize("query", ["", "?next=https://elsewhere.example/", "?next=/privacy/",
                                   "?url=//elsewhere.example"])
def test_the_link_always_goes_to_the_home_page(client, query):
    own()
    path, _until = link_path()
    response = client.get(path + query, HTTP_REFERER="https://elsewhere.example/", **EN)
    assert response.status_code == 303 and response["Location"] == "/"


@pytest.mark.django_db
def test_a_new_link_replaces_an_ended_cookie(client, monkeypatch):
    own()
    at(monkeypatch, MADE)
    wear(client, DEFAULT_CODE)
    at(monkeypatch, MADE + timedelta(hours=49))
    path, _until = link_path()
    response = client.get(path)
    assert response.status_code == 303
    assert response.cookies[COOKIE].value == path.split("/")[2]
    assert f"--accent:{accent_of(SEEN)};" in style_of(client.get("/", **EN).content.decode())


@pytest.mark.django_db
def test_an_ended_link_says_so_in_the_saved_look(client, monkeypatch):
    own()
    at(monkeypatch, MADE)
    path, _until = link_path()
    at(monkeypatch, MADE + timedelta(hours=48, seconds=1))
    response = client.get(path, **EN)
    assert response.status_code == 410
    html = response.content.decode()
    assert f"--accent:{accent_of(SAVED)};" in style_of(html)
    assert "look-preview-band" not in html
    assert re.search(r'<h1 class="centred">This preview has ended\.</h1>', html)
    assert f"<p class=\"centred\">{ENDED_TEXT}</p>" in html
    assert '<a class="button" href="/">To the home page</a>' in html
    assert "<title>This preview has ended. – Sonnenberg</title>" in html
    assert COOKIE not in response.cookies  # no cookie was set, and none is set now
    assert set(response["Cache-Control"].split(", ")) == {"private", "no-store"}


@pytest.mark.django_db
def test_an_ended_link_removes_an_old_cookie_and_is_not_worn(client, monkeypatch):
    """Ruling 1003: it sets no cookie and removes an old one; the page is in the saved look even
    while the old cookie is still good."""
    own()
    at(monkeypatch, MADE)
    path, _until = link_path(DEFAULT_CODE)
    at(monkeypatch, MADE + timedelta(hours=48, seconds=1))
    wear(client)  # a good preview, opened later
    response = client.get(path, **EN)
    assert response.status_code == 410
    html = response.content.decode()
    assert f"--accent:{accent_of(SAVED)};" in style_of(html)
    assert f"--accent:{accent_of(SEEN)};" not in style_of(html)
    assert "look-preview-band" not in html
    assert deleted(response)


@pytest.mark.django_db
@pytest.mark.parametrize("token", ["nope", "a:b:c", "changed", "unreadable"])
def test_a_link_that_is_not_one_is_not_found(client, token):
    own()
    if token == "changed":
        token = changed(make_token(SEEN_CODE)[0], 30)
    elif token == "unreadable":
        token = signing.dumps({"c": "look2/x", "u": int(timezone.now().timestamp()) + 60}, salt=SALT)
    response = client.get(reverse("look_preview", args=[token]), **EN)
    assert response.status_code == 404
    assert "This page does not exist" in response.content.decode()
    assert COOKIE not in response.cookies


@pytest.mark.django_db
def test_opening_a_link_needs_no_login_and_writes_nothing(client, django_assert_max_num_queries):
    own()
    Appearance.load()
    path, _until = link_path()
    with django_assert_max_num_queries(0):
        assert client.get(path).status_code == 303


@pytest.mark.django_db
def test_the_end_works_without_a_cookie_and_only_by_get(client):
    response = client.get("/look/end/")
    assert response.status_code == 303 and response["Location"] == "/"
    assert deleted(response)
    assert client.post("/look/end/").status_code == 405


@pytest.mark.django_db
def test_the_links_address_is_the_same_in_every_language(client):
    own()
    path, _until = link_path()
    assert client.get(path, HTTP_ACCEPT_LANGUAGE="de").status_code == 303
    assert client.get(path, HTTP_ACCEPT_LANGUAGE="en").status_code == 303


# --- the phone page and the editor's link (Rulings 1010-1012, 1025, 1026; plan task 4) ----------

import json  # noqa: E402
import subprocess  # noqa: E402
from urllib.parse import quote, unquote  # noqa: E402

from signups.qr import qr_svg  # noqa: E402
from tests.test_appearance_admin import CHANGE_URL, staff_client  # noqa: E402
from tests.test_look_code import SCRIPT, look_code_row, needs_node  # noqa: E402

PHONE_URL = "/admin/theming/appearance/phone/"
SCAN = ("Scan the code with your phone's camera. The site opens in this look, in that browser only, "
        "until Fri, Dec. 18, 2026, 14:30. Everyone else keeps seeing the saved look.")
SAVED_ONES = "The name, the welcome text, the notice, the logo and the cover picture are the saved ones."
UNREADABLE = "The site cannot read this code. Please paste the whole code."


def phone(client, code=SEEN_CODE, **extra):
    query = "" if code is None else "?code=" + quote(code, safe="")
    return client.get(PHONE_URL + query, **EN, **extra)


def link_on(html) -> str:
    return unescape(re.search(r'<a class="look-phone-link" href="([^"]+)">', html).group(1))


def test_the_phone_page_has_its_own_address():
    assert reverse("admin:theming_appearance_phone") == PHONE_URL


@pytest.mark.django_db
def test_anonymous_users_go_to_the_login(client):
    response = phone(client)
    assert response.status_code == 302
    assert response["Location"].startswith("/admin/login/")


@pytest.mark.django_db
def test_staff_without_the_appearance_may_not(client):
    assert phone(staff_client(client)).status_code == 403


@pytest.mark.django_db
def test_a_viewer_may_and_so_may_an_editor(client, admin_client):
    assert phone(staff_client(client, "view_appearance")).status_code == 200
    assert phone(admin_client).status_code == 200


@pytest.mark.django_db
def test_the_page_shows_the_qr_of_the_whole_link(admin_client, settings):
    settings.SITE_URL = "https://club.example.ch"
    html = phone(admin_client).content.decode()
    link = link_on(html)
    assert link.startswith("https://club.example.ch/look/") and link.endswith("/")
    assert read_token(link.split("/")[4]).code == SEEN_CODE
    found = re.search(r'<div class="qr-box" role="img" aria-label="([^"]+)">(<svg [^>]*class="qr".*?</svg>)</div>',
                      html, re.S)
    assert found.group(1) == "QR code: link to the preview"
    assert found.group(2) == str(qr_svg(link))  # black on white, with its quiet zone
    assert f'<p><a class="look-phone-link" href="{link}">{link}</a></p>' in html


@pytest.mark.django_db
def test_the_link_never_uses_the_host_the_organiser_came_by(admin_client, settings):
    settings.SITE_URL = "https://club.example.ch"
    html = phone(admin_client, HTTP_HOST="intern.example.net").content.decode()
    assert link_on(html).startswith("https://club.example.ch/look/")
    assert "intern.example.net" not in html


@pytest.mark.django_db
def test_the_page_says_until_when_and_what_stays_saved(admin_client, monkeypatch):
    at(monkeypatch, MADE)
    response = phone(admin_client)
    html = response.content.decode()
    assert re.search(r"<h1>See it on a phone</h1>", html)
    assert f"<p>{SCAN}</p>" in unescape(html)
    assert f"<p>{SAVED_ONES}</p>" in html
    assert read_token(link_on(html).split("/")[4]).until == int(MADE.timestamp()) + 48 * 60 * 60
    back = re.search(r'<a href="([^"]+)">Back to the appearance</a>', html)
    assert back.group(1) == CHANGE_URL


@pytest.mark.django_db
def test_the_code_is_read_forgivingly_and_written_again(admin_client):
    wrapped = f"  «{SEEN_CODE.upper()}».​ "
    html = phone(admin_client, wrapped).content.decode()
    assert read_token(link_on(html).split("/")[4]).code == SEEN_CODE
    same = look_code({**SEEN, "font": "classic", "heading_font": "classic"})
    hand_written = same.replace("/classic/same/", "/classic/classic/")
    assert read_token(link_on(phone(admin_client, hand_written).content.decode()).split("/")[4]).code == same


@pytest.mark.django_db
def test_the_breadcrumbs(admin_client):
    html = phone(admin_client).content.decode()
    crumbs = re.search(r'<div class="breadcrumbs">(.*?)</div>', html, re.S).group(1)
    assert text(crumbs) == "Home › Website › Appearance › See it on a phone"
    assert '<a href="/admin/theming/appearance/">Appearance</a>' in crumbs


@pytest.mark.django_db
def test_no_cache_keeps_the_page(admin_client):
    cache_control = set(phone(admin_client)["Cache-Control"].split(", "))
    assert {"private", "no-store"} <= cache_control


@pytest.mark.django_db
# look5/ and a look4/ code without its headings: re-pinned by Ruling 4338 (look4/ and look3/ by Ruling 3926,
# look3/ and look2/ by Ruling 1726).
@pytest.mark.parametrize("code", [None, "", "look5/" + SEEN_CODE[6:], SEEN_CODE.rsplit("/", 1)[0], "hello"])
def test_a_code_it_cannot_read_is_a_400_with_round_52s_sentence(admin_client, code):
    response = phone(admin_client, code)
    assert response.status_code == 400
    html = response.content.decode()
    assert f'<p class="errornote">{UNREADABLE}</p>' in html
    assert "<h1>See it on a phone</h1>" in html
    assert 'class="qr-box"' not in html and 'class="look-phone-link"' not in html and "/look/" not in html
    assert "Back to the appearance" in html
    assert "no-store" in response["Cache-Control"]


@pytest.mark.django_db
def test_the_page_makes_no_cookie_and_stores_nothing(admin_client):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    Appearance.load()  # the row, as every site has it
    with CaptureQueriesContext(connection) as queries:
        response = phone(admin_client)
    assert COOKIE not in response.cookies
    writes = [q["sql"] for q in queries.captured_queries
              if q["sql"].split()[0].upper() in ("INSERT", "UPDATE", "DELETE")]
    assert [sql for sql in writes if "django_session" not in sql] == []


# The editor's link (Rulings 1011, 1026).

def editor(client) -> str:
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


PHONE_LINK = re.compile(
    r'<a class="look-phone" href="([^"]+)" data-base="([^"]+)" target="_blank" rel="noopener" '
    r'aria-describedby="look-phone-new-tab">See it on a phone</a>'
    r'<span id="look-phone-new-tab" class="visually-hidden">\(opens in a new tab\)</span>')


@pytest.mark.django_db
def test_the_editor_links_to_the_phone_page_with_the_saved_code(admin_client):
    set_appearance(**OTHER)
    row = look_code_row(editor(admin_client))
    found = PHONE_LINK.search(row)
    href, base = unescape(found.group(1)), unescape(found.group(2))
    assert base == PHONE_URL + "?code="
    assert href == base + quote(OTHER_CODE, safe="")
    assert unquote(href.split("?code=")[1]) == OTHER_CODE
    # After the row's </div> and before the help, so round 52's patterns still match.
    assert row.index('<span role="status"></span></div>') < found.start() < row.index('<p class="help look-code-help"')


@pytest.mark.django_db
def test_a_viewer_gets_the_link_too(client):
    set_appearance(**OTHER)
    found = PHONE_LINK.search(editor(staff_client(client, "view_appearance")))  # the code's row is the last
    assert unquote(unescape(found.group(1)).split("?code=")[1]) == OTHER_CODE


@pytest.mark.django_db
def test_no_link_without_a_code(admin_client):
    Appearance.load()
    Appearance.objects.filter(pk=1).update(pattern="stripes")
    row = look_code_row(editor(admin_client))
    assert "look-phone" not in row and "See it on a phone" not in row


@pytest.mark.django_db
def test_the_editors_link_opens_the_phone_page_for_its_code(admin_client):
    set_appearance(**OTHER)
    href = unescape(PHONE_LINK.search(editor(admin_client)).group(1))
    html = admin_client.get(href, **EN).content.decode()
    assert read_token(link_on(html).split("/")[4]).code == OTHER_CODE


def test_the_scripts_cap_is_3950_bytes():
    assert 0 < SCRIPT.stat().st_size <= 3950  # Ruling 4922 for radio groups; 3900 by Ruling 3926 for look3/, kept for look4/ (Ruling 4338); 3800 by 3027, 3700 by 1012


FAKE_DOM = r"""
const vm = require("vm"), fs = require("fs");
const [script, start, steps] = process.argv.slice(1).map((a, i) => i ? JSON.parse(a) : a);
const timers = [];
const flush = () => { while (timers.length) timers.shift()(); };
// A node and the siblings after it, as far as the script looks.
const node = (extra = {}) => ({
  textContent: "", dataset: {}, next: null, setAttribute() {}, dispatchEvent() {},
  after(other) { other.next = this.next; this.next = other; other.parentNode = this.parentNode; },
  get nextElementSibling() { return this.next; }, ...extra,
});
const elements = {};
for (const [name, value] of Object.entries(start.look)) {
  elements[name] = node({ value, options: start.choices[name]?.map((v) => ({ value: v })) });
}
elements.apply_code = node({ value: "" });
elements.apply_code.after(node());
const form = { elements };
const row = node();
const input = node({ form, value: start.code, defaultValue: start.code, parentNode: row, select() {},
  dataset: { lookFields: Object.keys(start.look).join(" "), copy: "C", copied: "D", select: "S",
             unsaved: "U", taken: "T", error: "E" } });
input.after(node());
const link = node({ href: start.base + encodeURIComponent(start.code), dataset: { base: start.base } });
const document = {
  querySelector: (s) => ({ "input.look-code": input, "a.look-phone": link })[s] || null,
  createElement: () => node(),
};
vm.runInNewContext(fs.readFileSync(script, "utf8"), {
  document, setTimeout: (f, _ms, ...a) => timers.push(() => f(...a)), Event: class {}, navigator: {},
});
flush();
const seen = [[link.href, input.value]];
for (const [name, value] of steps) {
  elements[name].value = value;
  form.oninput();
  flush();
  seen.push([link.href, input.value]);
}
console.log(JSON.stringify(seen));
"""


def follow_in_node(look, steps):
    """look-code.js in node with a small fake page: the code's field, the fields, the link. The
    link's address and the shown code at the start and after each change."""
    from theming import look_code as module

    start = {"look": look, "code": look_code(look), "base": PHONE_URL + "?code=",
             "choices": {name: list(values) for name, values in module.CHOICES.items()}}
    out = subprocess.run(["node", "-e", FAKE_DOM, str(SCRIPT), json.dumps(start), json.dumps(steps)],
                         capture_output=True, text=True, check=True, timeout=30)
    return [(unquote(href.split("?code=")[1]), shown) for href, shown in json.loads(out.stdout)]


@needs_node
def test_the_editors_link_follows_the_fields():
    """Ruling 1026: after a change the link carries the code shown; a code the script cannot
    write leaves it at the last good one (Ruling 1011)."""
    seen = follow_in_node(DEFAULT, [("accent", "#E4572E"), ("font", "classic"), ("accent", "#e45"),
                                    ("accent", "red"), ("accent", "#2e86ab")])
    first = DEFAULT_CODE
    orange = look_code({**DEFAULT, "accent": "#e4572e"})
    classic = look_code({**DEFAULT, "accent": "#e4572e", "font": "classic"})
    blue = look_code({**DEFAULT, "accent": "#2e86ab", "font": "classic"})
    assert seen == [(first, first), (orange, orange), (classic, classic), (classic, "–"), (classic, "–"),
                    (blue, blue)]
