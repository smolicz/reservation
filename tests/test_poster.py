"""The printable poster and the QR code download in the organiser area."""
import io
import re
import struct
from datetime import datetime
from pathlib import Path

import pytest
import segno
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import SafeString
from django.utils.text import Truncator

from signups.links import session_url
from signups.poster import short_description
from signups.qr import qr_modules, qr_png, qr_svg
from tests.factories import make_picture, make_session
from theming.palette import contrast
from theming.theme import current_theme

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
POSTER_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "signups/templates/admin/signups/poster.html"
)


def poster_url(s):
    return reverse("admin:signups_session_poster", args=[s.pk])


def qr_url(s):
    return reverse("admin:signups_session_qr", args=[s.pk])


def share_picture_url(s):
    return reverse("admin:signups_session_share_picture", args=[s.pk])


def fixed_session(**overrides):
    tz = timezone.get_current_timezone()
    starts = datetime(2027, 3, 6, 14, 0, tzinfo=tz)
    ends = datetime(2027, 3, 6, 16, 30, tzinfo=tz)
    return make_session(starts_at=starts, ends_at=ends, **overrides)


def staff(client, *codenames):
    user = User.objects.create_user("staffer", password="x", is_staff=True)
    for codename in codenames:
        user.user_permissions.add(
            Permission.objects.get(codename=codename, content_type__app_label="signups")
        )
    client.force_login(user)
    return client


def expected_qr(data):
    """M is the floor; segno may raise it when the size stays the same."""
    return segno.make(data, error="m", micro=False)


def link_paragraph(html):
    return re.search(r'<p class="link"[^>]*>(.*?)</p>', html).group(0)


# ---- URLs and permissions ----

def test_urls():
    assert reverse("admin:signups_session_poster", args=[7]) == "/admin/signups/session/7/poster/"
    assert reverse("admin:signups_session_qr", args=[7]) == "/admin/signups/session/7/qr.png"


@pytest.mark.parametrize("url", [poster_url, qr_url, share_picture_url])
def test_anonymous_redirects_to_admin_login(client, url):
    r = client.get(url(make_session()))
    assert r.status_code == 302
    assert r["Location"].startswith(reverse("admin:login"))


@pytest.mark.parametrize("url", [poster_url, qr_url, share_picture_url])
def test_staff_without_session_permission_gets_403(client, url):
    assert staff(client).get(url(make_session())).status_code == 403


@pytest.mark.parametrize("url", [poster_url, qr_url, share_picture_url])
@pytest.mark.parametrize("codename", ["view_session", "change_session"])
def test_view_or_change_permission_is_enough(client, url, codename):
    assert staff(client, codename).get(url(make_session())).status_code == 200


@pytest.mark.parametrize("name", [
    "admin:signups_session_poster", "admin:signups_session_qr", "admin:signups_session_share_picture",
])
def test_unknown_session_404(admin_client, name):
    assert admin_client.get(reverse(name, args=[99999])).status_code == 404


# ---- The poster ----

def test_poster_shows_escaped_facts_link_and_qr(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    settings.SITE_URL = "https://club.example"
    s = fixed_session(
        title="Fun <b>games</b> & more",
        place="Hall <i>B</i>",
        fee_text="CHF 5 <script>alert(1)</script>",
        description="Bring <em>socks</em>.",
    )
    r = admin_client.get(poster_url(s), **EN)
    assert r.status_code == 200
    html = r.content.decode()
    assert "Fun &lt;b&gt;games&lt;/b&gt; &amp; more" in html
    assert "Hall &lt;i&gt;B&lt;/i&gt;" in html
    assert "CHF 5 &lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "Bring &lt;em&gt;socks&lt;/em&gt;." in html
    for raw in ("<b>games", "<i>B", "<script>alert", "<em>socks"):
        assert raw not in html
    assert re.sub(r"<[^>]+>", "", link_paragraph(html)) == f"https://club.example/s/{s.public_id}/"
    assert re.search(r'<svg[^>]*class="qr"', html)
    assert 'class="qr-box" role="img" aria-label="QR code: link to sign up"' in html
    assert "Sign up now" in html
    assert 'class="date-tile"' in html
    assert "Cancelled" not in html


def test_poster_qr_encodes_exactly_the_session_link(admin_client, settings):
    settings.SITE_URL = "https://club.example"
    s = make_session()
    r = admin_client.get(poster_url(s), **EN)
    assert r.context["link"] == session_url(s)
    assert str(r.context["qr"]) == str(qr_svg(session_url(s)))
    assert str(r.context["qr"]) in r.content.decode()


def test_poster_is_standalone_and_light_only(admin_client):
    r = admin_client.get(poster_url(make_session()), **EN)
    html = r.content.decode()
    assert "site.css" not in html
    assert "admin/css" not in html
    assert "prefers-color-scheme" not in html
    assert r.context["theme_css"] == current_theme().css_for_mode("light")
    assert "color-scheme:light;" in html
    assert "@page" in html and "size: A4" in html


def test_poster_has_print_button_and_back_link(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session()
    html = admin_client.get(poster_url(s), **EN).content.decode()
    button = re.search(r"<button[^>]*data-print[^>]*>", html).group(0)
    assert "hidden" in button
    assert f'href="{reverse("admin:signups_session_change", args=[s.pk])}"' in html
    assert "Back to the session" in html


@pytest.mark.parametrize("language", ["en", "de"])
def test_poster_language_is_the_installation_language(admin_client, settings, language):
    settings.LANGUAGE_CODE = language
    r = admin_client.get(poster_url(make_session()), **EN)
    html = r.content.decode()
    assert f'<html lang="{language}"' in html
    assert r["Content-Language"] == language
    assert re.search(r'--qr-ratio:\d\.\d{4}"', html)  # a decimal point, never a comma


def test_description_is_shortened_at_a_word(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(description="Lots of fun\n\nfor everyone. " + "word " * 100)
    description = admin_client.get(poster_url(s), **EN).context["description"]
    assert description.startswith("Lots of fun for everyone. word")
    assert description.endswith(" word…")
    assert len(description) <= 300


def test_short_description_is_kept_whole(admin_client):
    s = make_session(description="  Bring\nsocks.  ")
    assert admin_client.get(poster_url(s), **EN).context["description"] == "Bring socks."


def test_cancelled_poster_has_stamp_and_no_qr(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(cancelled_at=timezone.now())
    r = admin_client.get(poster_url(s), **EN)
    assert r.status_code == 200
    assert r.context["qr"] is None
    html = r.content.decode()
    assert 'class="qr"' not in html
    assert 'class="qr-box"' not in html
    assert "Sign up now" not in html
    assert "Cancelled" in html
    assert "This session has been cancelled." in html


# ---- the toolbar speaks the organiser's language (Rulings 2903, 2924) ----

def toolbar_of(html):
    return re.search(r'<nav class="toolbar"[^>]*>.*?</nav>', html, re.S).group(0)


def test_the_toolbar_follows_the_page_and_the_sheet_the_installation(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(title="Gym")
    make_picture(s)
    r = admin_client.get(poster_url(s), HTTP_ACCEPT_LANGUAGE="de")
    html = r.content.decode()
    assert '<html lang="en"' in html and "Sign up now" in html and r["Content-Language"] == "en"
    nav = toolbar_of(html)
    assert nav.startswith('<nav class="toolbar" lang="de" aria-label="Plakat">')
    for german in ("Zurück zum Anlass", "Ohne Bild drucken", ">Drucken</button>"):
        assert german in nav, german
    assert "Back to the session" not in html and "Print" not in nav


def test_the_toolbar_has_no_lang_of_its_own_when_the_languages_agree(admin_client, settings):
    settings.LANGUAGE_CODE = "de"
    html = admin_client.get(poster_url(make_session()), HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert '<nav class="toolbar" aria-label="Plakat">' in html and " lang=\"de\" aria" not in html


# ---- the door notice of a called-off session (Rulings 2902, 2923) ----

def cancelled_section(html):
    return re.search(r'<section class="cancelled">(.*?)</section>', html, re.S).group(1)


def test_the_reason_is_printed_under_the_sentence(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(cancelled_at=timezone.now(), cancel_reason="The hall is <flooded> & closed.")
    section = cancelled_section(admin_client.get(poster_url(s), **EN).content.decode())
    assert re.search(
        r'<p>This session has been cancelled\.</p>\s*'
        r'<p class="reason">The hall is &lt;flooded&gt; &amp; closed\.</p>\s*$',
        section,
    )


def test_without_a_reason_only_the_sentence(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(cancelled_at=timezone.now())
    section = cancelled_section(admin_client.get(poster_url(s), **EN).content.decode())
    assert 'class="reason"' not in section and "This session has been cancelled." in section


def test_the_reason_is_not_bold_and_the_sentence_is():
    text = POSTER_TEMPLATE.read_text(encoding="utf-8")
    assert ".cancelled p:not(.stamp){margin:0;font-size:1.5rem;font-weight:700}" in text
    # «p.reason», not «.reason»: :not(.stamp) counts as a class, so the bold rule above outweighed
    # a bare class, as Chromium showed. After it, the same weight wins; 4mm under the sentence,
    # not the 10mm gap of the notice (Ruling 2950n).
    rule = ".cancelled p.reason{margin-top:-6mm;font-weight:400;overflow-wrap:anywhere}"
    assert rule in text and text.index(".cancelled p:not(.stamp){") < text.index(rule)
    assert ".cancelled p:last-child" not in text


def test_a_called_off_session_prints_no_description(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(cancelled_at=timezone.now(), description="Warme Kleider mitbringen!")
    r = admin_client.get(poster_url(s), **EN)
    assert r.context["description"] == "" and "Warme Kleider" not in r.content.decode()
    s = make_session(description="Warme Kleider mitbringen!")
    r = admin_client.get(poster_url(s), **EN)
    assert '<p class="description">Warme Kleider mitbringen!</p>' in r.content.decode()


def test_stamp_colour_reads_on_white():
    text = POSTER_TEMPLATE.read_text(encoding="utf-8")
    colour = re.search(r"--stamp:\s*(#[0-9a-f]{6})", text).group(1)
    assert contrast(colour, "#ffffff") >= 4.5


def test_poster_template_loads_nothing_from_other_servers():
    text = re.sub(r"\{\{.*?\}\}", "", POSTER_TEMPLATE.read_text(encoding="utf-8"))
    assert "http://" not in text and "https://" not in text


# ---- The QR code ----

def test_qr_png_download(admin_client, settings):
    settings.SITE_URL = "https://club.example"
    s = make_session()
    r = admin_client.get(qr_url(s))
    assert r.status_code == 200
    assert r["Content-Type"] == "image/png"
    assert r["Content-Disposition"] == f'attachment; filename="qr-{s.public_id}.png"'
    assert r.content.startswith(PNG_MAGIC)
    width, height = struct.unpack(">II", r.content[16:24])
    size = expected_qr(session_url(s)).symbol_size(scale=10, border=4)
    assert (width, height) == size


def test_qr_png_is_the_session_link_black_on_white(admin_client, settings):
    settings.SITE_URL = "https://club.example"
    s = make_session()
    expected = io.BytesIO()
    expected_qr(session_url(s)).save(
        expected, kind="png", scale=10, border=4, dark="#000", light="#fff"
    )
    assert admin_client.get(qr_url(s)).content == expected.getvalue()


def test_qr_png_works_for_a_cancelled_session(admin_client):
    s = make_session(cancelled_at=timezone.now())
    assert admin_client.get(qr_url(s)).content.startswith(PNG_MAGIC)


def test_qr_png_function():
    data = qr_png("https://club.example/s/abc/")
    assert isinstance(data, bytes) and data.startswith(PNG_MAGIC)


def test_qr_svg_is_safe_markup_without_text():
    data = 'https://club.example/s/<script>"Zebra"</script>/'
    svg = qr_svg(data)
    assert isinstance(svg, SafeString)
    assert svg.startswith("<svg") and 'class="qr"' in svg
    assert "<script" not in svg and "<title" not in svg and "<desc" not in svg
    assert "club.example" not in svg and "Zebra" not in svg
    side = expected_qr(data).symbol_size(scale=1, border=4)[0]
    assert f'viewBox="0 0 {side} {side}"' in svg
    assert 'stroke="#000"' in svg and 'fill="#fff"' in svg


@pytest.mark.parametrize("data", [
    "https://club.example/s/abc123/",  # segno raises this one to Q at the same size
    "http://localhost:8000/s/AbCdEfGh/",
    "https://anmeldung.elternverein-sonnenberg.example/s/AbCdEfGh/",
])
def test_qr_svg_matches_segno_with_error_correction_m_or_better(data):
    options = dict(scale=1, border=4, omitsize=True, dark="#000", light="#fff", svgclass="qr")
    assert expected_qr(data).error in {"M", "Q", "H"}
    assert str(qr_svg(data)) == expected_qr(data).svg_inline(**options)
    unboosted = segno.make(data, error="m", micro=False, boost_error=False)
    assert expected_qr(data).symbol_size() == unboosted.symbol_size()
    assert qr_modules(data) == expected_qr(data).symbol_size(scale=1, border=0)[0]


def test_qr_ratio_lets_css_size_the_visible_code(admin_client, settings):
    settings.SITE_URL = "https://club.example"
    s = make_session()
    r = admin_client.get(poster_url(s), **EN)
    modules = expected_qr(session_url(s)).symbol_size(scale=1, border=0)[0]
    ratio = f"{(modules + 8) / modules:.4f}"
    assert r.context["qr_ratio"] == ratio
    assert f'style="--qr-ratio:{ratio}"' in r.content.decode()
    template = POSTER_TEMPLATE.read_text(encoding="utf-8")
    # The visible code: 8 cm at most, 5 cm at least.
    assert "max-height: calc(8cm * var(--qr-ratio))" in template
    assert "min-height: calc(5cm * var(--qr-ratio))" in template


def test_link_under_the_qr_breaks_only_after_s(admin_client, settings):
    settings.SITE_URL = "https://club.example"
    s = make_session()
    link = session_url(s)
    paragraph = link_paragraph(admin_client.get(poster_url(s), **EN).content.decode())
    assert re.sub(r"<[^>]+>", "", paragraph) == link
    assert paragraph.count("<wbr>") == 1
    assert "/s/</span><wbr><span>" in paragraph
    assert f'style="--link-chars:{len(link)}"' in paragraph


def test_description_of_one_overlong_word_is_cut_inside_it(admin_client):
    word = "x" * 400
    s = make_session(description=word)
    description = admin_client.get(poster_url(s), **EN).context["description"]
    assert description == Truncator(word).chars(300)
    assert len(description) == 300 and description.startswith("xxx") and description.endswith("…")


def test_short_description_function():
    assert short_description("") == ""
    assert short_description(" a\n b ") == "a b"
    assert short_description("Hi " + "y" * 400) == "Hi…"
    assert short_description("z" * 301).endswith("…")


# ---- The share panel ----

def test_share_panel_links_to_poster_and_qr(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session()
    body = admin_client.get(
        reverse("admin:signups_session_change", args=[s.pk]), **EN
    ).content.decode()
    assert f'href="{poster_url(s)}"' in body
    assert f'href="{qr_url(s)}"' in body
    assert "Poster (A4) with QR code" in body
    assert "QR code (PNG)" in body


def test_cancelled_change_page_links_to_the_notice_only(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(cancelled_at=timezone.now())
    body = admin_client.get(
        reverse("admin:signups_session_change", args=[s.pk]), **EN
    ).content.decode()
    assert f'href="{poster_url(s)}"' in body
    assert "Cancellation notice for the door (A4)" in body
    assert f'href="{qr_url(s)}"' not in body
