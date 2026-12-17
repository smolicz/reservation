"""Round 75: the previews follow the form (Rulings 3001-3008, 3021-3028, 2651-2655).

The headings' tests are in test_always_dark.py, beside the headings' own (Ruling 3021)."""
import re
from pathlib import Path

import pytest
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext

from tests.test_appearance_admin import PNG, PREVIEW_URL, set_appearance
from tests.test_cover_home import set_cover
from tests.test_preview_home import BLANK
from theming.admin import preview_appearance
from theming.models import Appearance

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
JPEG = b"\xff\xd8\xff\xe0old"


@pytest.fixture(autouse=True)
def _fresh(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


# --- a chosen logo in the previews (Rulings 3002, 3022; plan task 2) ---------------------------

def page_preview(client, **params):
    response = client.get(PREVIEW_URL, {"mode": "light", **params}, **EN)
    assert response.status_code == 200
    return response.content.decode()


def email_preview(client, **params):
    response = client.get(EMAIL_PREVIEW_URL, params, **EN)
    assert response.status_code == 200
    return response.content.decode()


def logo_places(html):
    """The addresses of the places the script fills with a chosen logo: the header's logo (marked
    for pointing at) and the welcome card's own picture."""
    header = re.findall(r'<img src="([^"]*)"[^>]*data-pick="logo"', html)
    welcome = re.findall(r'<section class="card welcome[^"]*"[^>]*>\s*<img src="([^"]*)" alt="">', html)
    return header, welcome


def email_logo(html):
    found = re.findall(r'<img src="([^"]*)" alt="([^"]*)" height="48"', html)
    return found[0] if found else None


@pytest.mark.django_db
def test_the_preview_stands_in_for_a_chosen_logo():
    """With a chosen file and no saved logo, a stand-in type, so every place a logo has is
    drawn; a saved logo keeps its own; `none` clears it; anything else is the saved logo."""
    assert preview_appearance({}).logo_type == ""
    assert preview_appearance({"logo": "new"}).logo_type
    assert preview_appearance({"logo": "none"}).logo_type == ""
    set_appearance(logo=JPEG, logo_type="image/jpeg")
    assert preview_appearance({"logo": "new"}).logo_type == "image/jpeg"
    assert preview_appearance({"logo": "none"}).logo_type == ""
    for odd in ("", "x", "NEW", "<b>"):
        assert preview_appearance({"logo": odd}).logo_type == "image/jpeg", odd
    assert Appearance.objects.get().logo_type == "image/jpeg"  # nothing saved


@pytest.mark.django_db
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_a_chosen_logo_is_drawn_with_no_logo_saved(admin_client, mode):
    set_appearance(club_name="FC Sonnenberg", welcome_text="Hello")
    assert logo_places(page_preview(admin_client, mode=mode)) == ([], [])
    assert logo_places(page_preview(admin_client, mode=mode, logo="new")) == ([BLANK], [BLANK])
    session = page_preview(admin_client, mode=mode, logo="new", page="session")
    assert logo_places(session) == ([BLANK], [])


@pytest.mark.django_db
def test_a_chosen_logo_takes_the_saved_logo_s_places(admin_client):
    """Ruling 3022: the transparent stand-in, never the saved logo, until the script puts the
    chosen file in."""
    set_appearance(welcome_text="Hello", logo=PNG, logo_type="image/png")
    saved, _welcome = logo_places(page_preview(admin_client))
    assert saved and saved[0].startswith("/brand/logo?v=")
    assert logo_places(page_preview(admin_client, logo="new")) == ([BLANK], [BLANK])
    assert "/brand/logo?v=" not in page_preview(admin_client, logo="new")


@pytest.mark.django_db
def test_a_chosen_logo_alone_in_the_header(admin_client):
    """«Logo only in the header» behaves as with a saved logo (Ruling 3022)."""
    set_appearance(club_name="FC Sonnenberg")
    html = page_preview(admin_client, logo="new", logo_alone="1")
    assert re.search(rf'<a class="brand brand-alone" href="/"><img src="{re.escape(BLANK)}" alt="FC Sonnenberg" '
                     r'height="56" data-pick="logo"', html)
    assert "<span" not in html[html.index('class="brand brand-alone"'):html.index("</a>", html.index("brand-alone"))]
    assert 'class="brand brand-alone"' not in page_preview(admin_client, logo_alone="1")  # no logo: the name


@pytest.mark.django_db
def test_a_chosen_logo_gives_the_welcome_card_with_a_cover(admin_client):
    """A logo with a cover and no text has a welcome card (Ruling 438), and the picture beside
    it can sit beside (Ruling 1430): with a chosen logo too."""
    set_cover(cover_style="beside")
    html = page_preview(admin_client)
    assert logo_places(html) == ([], []) and "welcome-beside" not in html
    html = page_preview(admin_client, logo="new")
    assert logo_places(html) == ([BLANK], [BLANK]) and "welcome welcome-beside" in html
    assert "welcome-beside" in page_preview(admin_client, logo="new", cover="new")


@pytest.mark.django_db
def test_remove_logo_hides_the_saved_logo(admin_client):
    set_appearance(club_name="FC Sonnenberg", welcome_text="Hello", logo=PNG, logo_type="image/png",
                   logo_alone=True)
    html = page_preview(admin_client, logo="none")
    assert logo_places(html) == ([], [])
    assert "brand-alone" not in html and "<span" in html[html.index('class="brand"'):]
    assert logo_places(page_preview(admin_client, logo="none", page="session")) == ([], [])
    assert Appearance.objects.get().logo_type == "image/png"  # nothing saved


@pytest.mark.django_db
def test_the_email_preview_shows_a_chosen_logo_too(admin_client):
    set_appearance(club_name="FC Sonnenberg")
    assert email_logo(email_preview(admin_client)) is None
    assert email_logo(email_preview(admin_client, logo="new")) == (BLANK, "FC Sonnenberg")
    set_appearance(logo=PNG, logo_type="image/png")
    saved = email_logo(email_preview(admin_client))
    assert saved[0].startswith("/brand/logo?v=")
    assert email_logo(email_preview(admin_client, logo="new")) == (BLANK, "FC Sonnenberg")
    assert email_logo(email_preview(admin_client, logo="x")) == saved
    removed = email_preview(admin_client, logo="none")
    assert email_logo(removed) is None and ">FC Sonnenberg</p>" in removed


@pytest.mark.django_db
def test_a_chosen_logo_reads_no_picture_bytes(admin_client):
    set_cover()
    Appearance.objects.update(logo=PNG, logo_type="image/png")
    for params in ({"logo": "new"}, {"logo": "none"}, {"logo": "new", "page": "session"}):
        cache.clear()
        with CaptureQueriesContext(connection) as queries:
            page_preview(admin_client, **params)
            email_preview(admin_client, **params)
        sql = " ".join(q["sql"] for q in queries.captured_queries)
        assert '"theming_appearance"."logo"' not in sql


# The script (Ruling 3022): read, as the repo's other script tests do; the builder check drives it
# in Chromium.

def script():
    return SCRIPT.read_text(encoding="utf-8")


def between(text, start, end):
    text = text[text.index(start):]
    return text[:text.index(end)]


def test_the_script_asks_every_preview_for_the_chosen_logo():
    """`logo=new` while a file is chosen, else `none` while «Remove logo» is ticked: for every
    frame, the email too, so before the page previews' own parameters."""
    text = script()
    assert "const removeLogo = form.elements.remove_logo;" in text
    head = between(text, "function previewUrl(frame) {", 'if (!frame.hasAttribute("data-fit-height")) {')
    assert ('    if (logoUrl || removeLogo?.checked) {\n'
            '      params.set("logo", logoUrl ? "new" : "none");\n'
            '    }\n') in head


def test_the_script_keeps_one_object_url_for_the_chosen_logo():
    """Made when a file is chosen, revoked when it changes; the swatches decode it too."""
    text = script()
    assert ("  const fresh = (input, old) => {\n"
            "    old && URL.revokeObjectURL(old);\n"
            "    return input.files[0] ? URL.createObjectURL(input.files[0]) : null;\n"
            "  };\n") in text
    handler = between(text, "upload.onchange = function () {", "\n  };")
    assert "logoUrl = fresh(upload, logoUrl);" in handler
    assert handler.index("reloadPreviews();") < handler.index("logoChosen();")
    assert "coverUrl = fresh(coverUpload, coverUrl);" in text  # the cover's, as before
    assert "picked(0, logoUrl || script.dataset.logoUrl, script.dataset.swatchesLabel)" in text
    assert text.count("URL.createObjectURL(") == 1 and text.count("URL.revokeObjectURL(") == 1
    assert "let logoUrl = null;" in text


def test_the_script_puts_the_chosen_logo_where_the_previews_drew_it():
    """On each load, into the header's logo and the welcome card's picture, or the email's one
    picture; only in a preview whose address asks for it (Ruling 3050b)."""
    text = script()
    load = between(text, 'frame.addEventListener("load", function () {', "\n    });")
    assert ("const put = (url, ask, places) => url && doc?.location.search.includes(ask) && "
            "doc.querySelectorAll(places).forEach((img) => (img.src = url));") in load
    assert 'put(logoUrl, "logo=new", frame.hasAttribute("data-fit-height") ? "img" : "[data-pick=logo],.welcome>img");' \
        in load
    assert 'put(coverUrl, "cover=new", ".cover img");' in load


def test_the_remove_tick_reloads_the_previews():
    text = script()
    assert 'removeLogo?.addEventListener("change", reloadPreviews);' in text
    # Restored after a failed save: the first previews still show the saved logo.
    assert "if (remove?.checked || removeLogo?.checked) {\n    reloadPreviews();\n  }" in text


@pytest.mark.django_db
def test_the_editor_s_marks_are_where_the_script_looks(admin_client):
    """The header's logo is marked in both its forms; the welcome card's picture is its own child."""
    set_appearance(welcome_text="Hello", logo=PNG, logo_type="image/png")
    for alone in ("0", "1"):
        header, welcome = logo_places(page_preview(admin_client, logo_alone=alone))
        assert len(header) == 1 and len(welcome) == 1, alone
