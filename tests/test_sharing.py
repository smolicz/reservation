import re
import urllib.parse
from datetime import datetime, timezone as dt_timezone

import pytest
from django.urls import reverse
from django.utils.html import escape
from django.utils import timezone

from signups.links import session_url
from signups.sharing import share_text, whatsapp_url
from tests.factories import make_session

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def fixed_session(**overrides):
    tz = timezone.get_current_timezone()
    starts = datetime(2027, 3, 6, 14, 0, tzinfo=tz)
    ends = datetime(2027, 3, 6, 16, 30, tzinfo=tz)
    return make_session(starts_at=starts, ends_at=ends, **overrides)


@pytest.mark.django_db
def test_share_text_exact_in_english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.SITE_URL = "https://club.example"
    s = fixed_session()
    assert share_text(s) == (
        "*Play afternoon*\n"
        "Saturday, March 6, 2027, 14:00–16:30\n"
        "Community hall\n"
        f"Sign up: https://club.example/s/{s.public_id}/"
    )


@pytest.mark.django_db
def test_share_text_strips_asterisks_and_collapses_whitespace(settings):
    settings.LANGUAGE_CODE = "en"
    s = fixed_session(title="  *Big*\n *fun*  day ", place="Hall\r\n  B\n")
    lines = share_text(s).split("\n")
    assert lines[0] == "*Big fun day*"
    assert lines[2] == "Hall B"
    assert len(lines) == 4
    assert lines[3].endswith(session_url(s))


def test_whatsapp_url_encodes_and_round_trips():
    text = "a b&c#d?e\nf *g* ü 😀"
    url = whatsapp_url(text)
    assert url.startswith("https://wa.me/?text=")
    encoded = url.removeprefix("https://wa.me/?text=")
    for raw in (" ", "&", "#", "?", "\n"):
        assert raw not in encoded
    assert "%20" in encoded and "%26" in encoded and "%23" in encoded and "%0A" in encoded
    assert urllib.parse.unquote(encoded) == text


def change_url(s):
    return reverse("admin:signups_session_change", args=[s.pk])


def element(body, element_id):
    return re.search(rf"<[^>]*\bid=\"{element_id}\"[^>]*>", body).group(0)


@pytest.mark.django_db
def test_change_page_has_share_panel(admin_client, settings):
    settings.LANGUAGE_CODE = "en"
    settings.SITE_URL = "https://club.example"
    s = fixed_session(title="<b>&")
    body = admin_client.get(change_url(s), **EN).content.decode()
    assert f"https://club.example/s/{s.public_id}/" in body
    assert "*&lt;b&gt;&amp;*" in body
    assert whatsapp_url(share_text(s)).replace("&", "&amp;") in body
    assert 'data-copy="share-link"' in body and 'data-copy="share-text"' in body
    for button in re.findall(r"<button[^>]*data-copy[^>]*>", body):
        assert "hidden" in button
    assert "admin-share.js" in body
    for element_id in ("share-link", "share-text"):
        assert "name=" not in element(body, element_id)


@pytest.mark.django_db
def test_cancelled_session_shows_sentence_not_panel(admin_client):
    s = make_session(cancelled_at=timezone.now())
    body = admin_client.get(change_url(s), **EN).content.decode()
    assert "This session is cancelled; there is nothing to share." in body
    assert 'id="share-link"' not in body


@pytest.mark.django_db
def test_the_cancelled_door_notice_button_has_a_line_of_its_own(admin_client):
    """At 390 px the button wrapped inside the small help line and ran over the heading
    below; in its own paragraph, as an inline-block, it never splits."""
    s = make_session(cancelled_at=timezone.now())
    body = admin_client.get(change_url(s), **EN).content.decode()
    poster = reverse("admin:signups_session_poster", args=[s.pk])
    assert ('<p class="help">This session is cancelled; there is nothing to share.</p>\n'
            f'<p class="share-door"><a class="button" href="{poster}">') in body
    assert ".share-door .button { display: inline-block;" in body


@pytest.mark.django_db
def test_add_page_has_no_panel(admin_client):
    body = admin_client.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert 'id="share-link"' not in body
    assert "there is nothing to share" not in body
    # Where the panel will be, a note says when it comes (spec: "Available after saving.").
    assert "The link, the WhatsApp message and the poster are ready once the session is saved." in body


@pytest.mark.django_db
def test_posting_the_change_form_still_saves(admin_client):
    from tests.test_admin import session_post

    s = make_session()
    r = admin_client.post(change_url(s), session_post(s, title="Renamed"))
    assert r.status_code == 302
    s.refresh_from_db()
    assert s.title == "Renamed"


@pytest.mark.django_db
def test_share_text_title_of_only_asterisks_has_no_empty_bold(settings):
    settings.LANGUAGE_CODE = "en"
    first = share_text(fixed_session(title="***")).split("\n")[0]
    assert first != "**" and first.strip()


@pytest.mark.django_db
@pytest.mark.parametrize("title", ["Kinderfest 🎈 & Spiele", "Lange Veranstaltung " * 10])
def test_admin_panel_handles_emoji_and_long_titles(admin_client, settings, title):
    settings.LANGUAGE_CODE = "en"
    s = fixed_session(title=title)
    body = admin_client.get(
        reverse("admin:signups_session_change", args=[s.pk]), HTTP_ACCEPT_LANGUAGE="en"
    ).content.decode()
    text = body.split('id="share-text"', 1)[1].split("</textarea>", 1)[0]
    assert escape(" ".join(title.split())) in text
