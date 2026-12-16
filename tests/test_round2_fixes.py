"""Fixes from the round 2 final review: share panel, poster, emails and the copy announcement."""
import re
from pathlib import Path

import pytest
from django.urls import reverse
from django.utils import timezone

from signups import messages
from signups.models import Session
from tests.factories import make_session
from tests.test_admin import change_url, session_post
from tests.test_email_html import english, fixed_signup, html_of, preheader_of, set_appearance  # noqa: F401
from theming.palette import contrast
from theming.theme import current_theme

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
STATIC = Path(__file__).resolve().parent.parent / "signups/static/signups"


def test_failed_save_shares_the_saved_details_not_the_typed_ones(admin_client):
    s = make_session(title="Saved title", place="Saved hall")
    r = admin_client.post(
        change_url(s), session_post(s, title="Unsaved title", place="Typed hall", max_people=0), **EN,
    )
    assert r.status_code == 200 and "errornote" in r.content.decode()
    body = r.content.decode()
    share = body[body.index('id="share-text"'):body.index("</textarea>", body.index('id="share-text"'))]
    assert "*Saved title*" in share and "Saved hall" in share
    assert "Unsaved title" not in share and "Typed hall" not in share
    whatsapp = re.search(r'href="(https://wa\.me/[^"]+)"', body).group(1)
    assert "Unsaved" not in whatsapp and "Saved%20title" in whatsapp
    assert Session.objects.get(pk=s.pk).title == "Saved title"


def test_organiser_copy_is_announced_again_after_a_second_copy():
    script = (STATIC / "admin-share.js").read_text()
    # Same pattern as the member script: empty the live region, then fill it a moment later.
    assert 'status.textContent = "";' in script
    assert re.search(r"setTimeout\(function \(\) \{ status\.textContent = text; \}, 50\)", script)
    assert "status.textContent = button.dataset" not in script


def test_cancellation_notice_link_looks_like_a_button(admin_client):
    s = make_session(cancelled_at=timezone.now())
    body = admin_client.get(change_url(s), **EN).content.decode()
    poster = reverse("admin:signups_session_poster", args=[s.pk])
    assert re.search(rf'<a class="button" href="{re.escape(poster)}">Cancellation notice for the door \(A4\)</a>', body)


def test_poster_toolbar_is_a_named_navigation_landmark(admin_client, settings):
    settings.LANGUAGE_CODE = "en"  # the poster prints in the club's language
    s = make_session()
    body = admin_client.get(reverse("admin:signups_session_poster", args=[s.pk]), **EN).content.decode()
    toolbar = re.search(r'<nav class="toolbar" aria-label="([^"]+)">(.*?)</nav>', body, re.S)
    assert toolbar and toolbar.group(1) == "Poster"
    assert "Back to the session" in toolbar.group(2)
    assert '<div class="toolbar">' not in body


@pytest.mark.parametrize("lang,text", [
    ("en", "Example: this session does not take place."),
    ("de", "Beispiel: Dieser Anlass findet nicht statt."),
])
def test_example_poster_says_so(admin_client, settings, lang, text):
    settings.LANGUAGE_CODE = lang  # the poster prints in the club's language
    example = make_session(is_example=True)
    real = make_session(title="Real one")
    url = lambda s: reverse("admin:signups_session_poster", args=[s.pk])  # noqa: E731
    page = admin_client.get(url(example)).content.decode()
    assert f'<p class="example">{text}</p>' in page
    assert 'class="example"' not in admin_client.get(url(real)).content.decode()


def test_example_line_is_printed_in_ink_not_left_to_colour(admin_client):
    page = admin_client.get(
        reverse("admin:signups_session_poster", args=[make_session(is_example=True).pk]), **EN,
    ).content.decode()
    rule = re.search(r"\.example \{([^}]*)\}", page).group(1)
    assert "border" in rule  # framed, so it survives a black-and-white printer


def test_email_stripe_uses_the_visible_edge_colour(english):  # noqa: F811
    set_appearance(accent="#f8c8dc")
    light = current_theme().light
    html = html_of(messages.CONFIRM)
    assert contrast(light.accent, light.card) < 3  # the raw colour would vanish
    assert f"border-top:4px solid {light.edge};" in html
    assert f"border-top:4px solid {light.accent};" not in html


def test_preview_line_is_followed_by_invisible_filler(english):  # noqa: F811
    html = html_of(messages.CONFIRM)
    end = html.index("</div>", html.index('<div style="display:none;'))
    filler_div = html[end + len("</div>"):html.index("</div>", end + 6) + 6].strip()
    assert filler_div.startswith('<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;"')
    assert filler_div.count("&#847;&zwnj;&nbsp;") >= 30
    # The preview text itself is unchanged and the filler adds no visible words.
    assert preheader_of(html) == "Saturday, March 6, 2027, 14:00–16:00 · Community hall"
    assert re.sub(r"&#847;|&zwnj;|&nbsp;|<[^>]+>", "", filler_div) == ""
