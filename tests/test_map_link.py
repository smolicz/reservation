"""The optional map link and the "Open map" link on pages and in emails."""
import re
import warnings
from html import escape

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone, translation

from signups import messages
from signups.models import Session
from tests.factories import make_session, make_signup
from tests.test_admin import change_url, session_post
from tests.test_email_html import english, fixed_signup  # noqa: F401

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
PLACE = "Turnhalle Schulhaus & Café Müller"
SEARCH = (
    "https://www.google.com/maps/search/?api=1"
    "&query=Turnhalle%20Schulhaus%20%26%20Caf%C3%A9%20M%C3%BCller"
)
PIN = "https://maps.app.goo.gl/abc?x=1&y=2"
HELP = (
    "Optional. A link to the exact meeting point, for example a pin you shared from your "
    "map app. Without it, “Open map” searches for the place on Google Maps."
)


# --- the model --------------------------------------------------------------------

def test_search_url_is_pinned():
    assert make_session(place=PLACE).map_href == SEARCH


def test_organiser_link_wins():
    assert make_session(place=PLACE, map_link=PIN).map_href == PIN


def test_example_without_link_has_none_and_with_link_keeps_it():
    assert make_session(is_example=True).map_href == ""
    assert make_session(is_example=True, map_link=PIN).map_href == PIN


@pytest.mark.parametrize("stored", ["javascript:alert(1)", "data:text/html,x", " https://x.example/"])
def test_a_stored_link_with_another_scheme_is_never_used(client, stored):
    # Written past the form's validation, as a shell or a fixture could.
    session = make_session(place=PLACE)
    Session.objects.filter(pk=session.pk).update(map_link=stored)
    session.refresh_from_db()
    assert session.map_href == SEARCH
    html = client.get(f"/s/{session.public_id}/", **EN).content.decode()
    assert f'href="{escape(stored)}"' not in html
    assert f'href="{escape(SEARCH)}" rel="noreferrer"' in html


def test_cancelled_session_has_none_even_with_a_link():
    s = make_session(map_link=PIN, cancelled_at=timezone.now())
    assert s.map_href == ""


def test_field_help_text_and_label():
    field = Session._meta.get_field("map_link")
    assert field.max_length == 500 and field.blank
    with translation.override("en"):
        assert str(field.help_text) == HELP
        assert str(field.verbose_name) == "map link"


# --- the admin --------------------------------------------------------------------

def test_admin_saves_the_link(admin_client):
    s = make_session()
    r = admin_client.post(change_url(s), session_post(s, map_link=PIN))
    assert r.status_code == 302
    s.refresh_from_db()
    assert s.map_link == PIN


def test_admin_scheme_less_paste_becomes_https(admin_client):
    s = make_session()
    admin_client.post(change_url(s), session_post(s, map_link="maps.app.goo.gl/x"))
    s.refresh_from_db()
    assert s.map_link == "https://maps.app.goo.gl/x"


@pytest.mark.parametrize("bad", ["javascript:alert(1)", "ftp://x.example/"])
def test_admin_rejects_other_schemes(admin_client, bad):
    s = make_session()
    r = admin_client.post(change_url(s), session_post(s, map_link=bad))
    assert r.status_code == 200
    s.refresh_from_db()
    assert s.map_link == ""


def test_admin_field_sits_after_place(admin_client):
    s = make_session()
    body = admin_client.get(change_url(s), **EN).content.decode()
    assert body.index('name="place"') < body.index('name="map_link"') < body.index('name="starts_at_0"')
    assert "Map link" in body


def test_building_the_admin_form_emits_no_django60_warning(admin_client):
    from django.utils.deprecation import RemovedInDjango60Warning

    s = make_session()
    with warnings.catch_warnings():
        warnings.simplefilter("error", RemovedInDjango60Warning)
        assert admin_client.get(change_url(s)).status_code == 200


def test_changing_only_the_map_link_sends_no_email(admin_client):
    s = make_session()
    make_signup(s)
    r = admin_client.post(change_url(s), session_post(s, map_link=PIN))
    assert r.status_code == 302 and mail.outbox == []


DROPPED = "The place changed, so the map link to the old meeting point was removed."


def test_a_new_place_drops_the_old_pin(admin_client):
    # Ruling 135: rain moves the session to the gym; the forest pin must not survive.
    s = make_session(map_link=PIN)
    make_signup(s)
    r = admin_client.post(
        change_url(s), session_post(s, place="Turnhalle", map_link=PIN), follow=True, **EN
    )
    s.refresh_from_db()
    assert s.map_link == ""
    assert DROPPED in r.content.decode()
    [email] = mail.outbox
    assert "maps.app.goo.gl" not in email.body
    assert "query=Turnhalle" in email.body


def test_a_new_place_with_a_new_pin_keeps_the_new_pin(admin_client):
    s = make_session(map_link=PIN)
    new = "https://maps.app.goo.gl/new"
    r = admin_client.post(
        change_url(s), session_post(s, place="Turnhalle", map_link=new), follow=True, **EN
    )
    s.refresh_from_db()
    assert s.map_link == new and DROPPED not in r.content.decode()


def test_the_same_place_keeps_the_pin(admin_client):
    s = make_session(map_link=PIN)
    r = admin_client.post(
        change_url(s), session_post(s, title="Other title", map_link=PIN), follow=True, **EN
    )
    s.refresh_from_db()
    assert s.map_link == PIN and DROPPED not in r.content.decode()


def test_a_new_place_without_a_pin_says_nothing(admin_client):
    s = make_session()
    r = admin_client.post(
        change_url(s), session_post(s, place="Turnhalle"), follow=True, **EN
    )
    assert r.status_code == 200 and DROPPED not in r.content.decode()


# --- pages ------------------------------------------------------------------------

def test_session_page_shows_the_link_with_escaped_ampersand(client):
    s = make_session(place=PLACE)
    body = client.get(reverse("session_detail", args=[s.public_id]), **EN).content.decode()
    href = SEARCH.replace("&", "&amp;")
    # Ruling 274: the link is its own line under the place, in the place's span.
    assert (
        f"<span>{PLACE.replace('&', '&amp;')} "
        f'<a class="map-link" href="{href}" rel="noreferrer">Open map</a></span>'
    ) in body


@pytest.mark.parametrize("page", ["session_detail", "confirm", "manage"])
def test_no_dot_before_the_map_link(client, page):
    s = make_session(place=PLACE)
    arg = s.public_id if page == "session_detail" else make_signup(s).token
    body = client.get(reverse(page, args=[arg]), **EN).content.decode()
    where = re.search(r'<dt class="vh">Where</dt><dd>.*?</dd>', body, re.S).group(0)
    assert '<a class="map-link"' in where
    assert "·" not in where


def test_map_link_line_is_a_block_with_a_24px_target():
    from pathlib import Path

    css = (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text()
    rule = re.search(r"^\.facts \.map-link \{([^}]*)\}", css, re.M).group(1)
    assert "display: block" in rule
    assert "min-block-size: 1.5rem" in rule
    assert "width: fit-content" in rule  # the space beside it is no link (Ruling 305)


def test_session_page_uses_the_organisers_link(client):
    s = make_session(map_link=PIN)
    body = client.get(reverse("session_detail", args=[s.public_id]), **EN).content.decode()
    assert 'href="https://maps.app.goo.gl/abc?x=1&amp;y=2"' in body
    assert "google.com/maps" not in body


def test_manage_page_shows_the_link(client):
    s = make_session()
    signup = make_signup(s)
    body = client.get(reverse("manage", args=[signup.token]), **EN).content.decode()
    assert "Open map" in body


def test_cancelled_session_page_has_no_link(client):
    s = make_session(map_link=PIN, cancelled_at=timezone.now())
    body = client.get(reverse("session_detail", args=[s.public_id]), **EN).content.decode()
    assert "Open map" not in body


def test_example_session_without_link_has_none(client):
    s = make_session(is_example=True)
    body = client.get(reverse("session_detail", args=[s.public_id]), **EN).content.decode()
    assert "Open map" not in body


# --- emails -----------------------------------------------------------------------

@pytest.mark.parametrize(
    "kind",
    [messages.CONFIRM, messages.REMINDER, messages.MOVED_UP, messages.MANAGE_LINK,
     messages.SESSION_CHANGED],
)
def test_emails_carry_the_link_in_both_parts(english, kind):
    signup = fixed_signup()
    Session.objects.filter(pk=signup.session.pk).update(place=PLACE)
    signup.refresh_from_db()
    message = messages.build_message(kind, signup)
    assert f"Where: {PLACE}\nMap: {SEARCH}\n" in message.body
    href = SEARCH.replace("&", "&amp;")
    assert re.search(
        rf'<a href="{re.escape(href)}"[^>]*rel="noreferrer"[^>]*>Open map</a>', message.html
    )
    assert "underline" in re.search(r"<a href=[^>]*>Open map", message.html).group(0)


def test_cancellation_email_has_no_link(english):
    signup = fixed_signup()
    Session.objects.filter(pk=signup.session.pk).update(
        map_link=PIN, cancelled_at=timezone.now()
    )
    signup.refresh_from_db()
    message = messages.build_message(messages.SESSION_CANCELLED, signup)
    assert "Map:" not in message.body and "Open map" not in message.html


def test_editor_email_preview_shows_the_link(admin_client):
    r = admin_client.get("/admin/theming/appearance/preview/email/", **EN)
    html = r.content.decode()
    assert "Open map" in html or "Karte öffnen" in html
    assert "google.com/maps/search" in html


# --- privacy ----------------------------------------------------------------------

def test_privacy_page_says_what_the_google_links_do(client):
    body = client.get(reverse("privacy"), **EN).content.decode()
    assert (
        "These pages load nothing from other servers. The links to Google Maps and "
        "Google Calendar lead to Google; Google only learns of your visit when you open one."
    ) in body


def test_a_place_never_leaves_one_word_alone_on_its_last_line():
    """"Kirchgemeindehaus, Saal / 2" in the narrow cards: pretty wrapping takes "Saal" down too."""
    from pathlib import Path

    from tests.test_design import css_rule
    css = (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text(encoding="utf-8")
    assert "text-wrap: pretty" in css_rule(css, ".facts dd")
