"""Friendly 404, expired-form (CSRF) and 500 pages (round 11, Rulings 92 and 93)."""
import re
from html import unescape
from pathlib import Path

import pytest
from django.template.loader import get_template
from django.test import Client
from django.utils import translation

from tests.factories import make_session

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
SITE_CSS = Path(__file__).resolve().parent.parent / "signups/static/signups/site.css"


NEXT_INPUT = re.compile(r'<input type="hidden" name="next"[^>]*>')


def text_of(response) -> str:
    return unescape(response.content.decode())


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/s/nope/", "/nope/"])
def test_not_found_is_friendly(client, path):
    response = client.get(path, **EN)
    body = text_of(response)
    assert response.status_code == 404
    assert '<h1 class="centred">This page does not exist</h1>' in body
    assert '<p class="centred">The link may be incomplete, or the session was removed.</p>' in body
    assert re.search(r'<a class="button" href="/">\s*See upcoming sessions\s*</a>', body)
    assert "<title>Page not found – Verein</title>" in body
    assert 'class="brand"' in body and "Verein" in body
    assert "hero hero-mail" in body
    assert "No Session matches" not in body
    assert path not in NEXT_INPUT.sub("", body)  # only the language form's return address
    assert 'content="noindex"' in body


@pytest.mark.django_db
def test_not_found_for_removed_session_does_not_leak_the_model(client):
    session = make_session()
    session_path = f"/s/{session.public_id}/"
    session.delete()
    body = text_of(client.get(session_path, **EN))
    assert "This page does not exist" in body
    assert "Session" not in body.split("<main")[1].split("</main>")[0]
    assert session.public_id not in NEXT_INPUT.sub("", body)


@pytest.mark.django_db
def test_not_found_in_german(client):
    body = text_of(client.get("/nope/", HTTP_ACCEPT_LANGUAGE="de"))
    assert '<html lang="de"' in body


@pytest.mark.django_db
def test_unknown_admin_url_is_friendly_and_does_not_crash(admin_client):
    response = admin_client.get("/admin/nothing-here/nothing/", **EN)
    assert response.status_code == 404
    assert "This page does not exist" in text_of(response)


@pytest.mark.django_db
def test_signup_post_without_token_gives_the_expired_form_page():
    session = make_session()
    path = f"/s/{session.public_id}/"
    client = Client(enforce_csrf_checks=True)
    response = client.post(
        path,
        {"name": "Zebulon Quixote", "email": "zq@example.org", "adults": "1", "children": "0"},
        **EN,
    )
    body = text_of(response)
    assert response.status_code == 403
    assert '<h1 class="centred">The form has expired</h1>' in body
    assert (
        "This happens when a page stays open for a long time, or when your browser "
        "blocks cookies for this site. Open the page again and send the form once more."
    ) in body
    assert re.search(rf'<a class="button" href="{re.escape(path)}">\s*Open the page again\s*</a>', body)
    assert "hero hero-wait" in body
    assert "Zebulon" not in body and "zq@example.org" not in body
    assert "CSRF" not in body
    assert 'content="noindex"' in body
    assert "Verein" in body


@pytest.mark.django_db
def test_expired_form_keeps_the_query_string_in_the_link():
    session = make_session()
    client = Client(enforce_csrf_checks=True)
    response = client.post(f"/s/{session.public_id}/?x=1&y=2", {"name": "A"}, **EN)
    assert response.status_code == 403
    assert f'href="/s/{session.public_id}/?x=1&amp;y=2"' in response.content.decode()


@pytest.mark.django_db
def test_language_form_without_token_leads_back_to_the_page():
    client = Client(enforce_csrf_checks=True)
    response = client.post("/i18n/setlang/", {"language": "en", "next": "/privacy/"}, **EN)
    html = response.content.decode()
    assert response.status_code == 403
    assert '<a class="button" href="/privacy/">' in html
    # Switching language from this page lands there too, not on /i18n/setlang/.
    assert 'name="next" value="/privacy/"' in NEXT_INPUT.search(html).group()


@pytest.mark.django_db
@pytest.mark.parametrize("target", ["https://evil.example/", "//evil.example/", ""])
def test_language_form_with_a_foreign_or_missing_next_leads_home(target):
    client = Client(enforce_csrf_checks=True)
    response = client.post("/i18n/setlang/", {"language": "en", "next": target}, **EN)
    assert response.status_code == 403
    assert '<a class="button" href="/">' in response.content.decode()


@pytest.mark.django_db
def test_why_the_language_address_is_never_offered(client):
    # Opened with its own address as Referer, as a browser would send it from
    # the expired-form page, Django's language view sends the browser back to
    # itself: a loop.
    response = client.get("/i18n/setlang/", HTTP_REFERER="http://testserver/i18n/setlang/")
    assert response.status_code == 302
    assert response["Location"] == "http://testserver/i18n/setlang/"


@pytest.mark.django_db
def test_admin_logout_without_token_leads_to_the_admin_start(admin_user):
    client = Client(enforce_csrf_checks=True)
    client.force_login(admin_user)
    response = client.post("/admin/logout/", **EN)
    assert response.status_code == 403
    assert '<a class="button" href="/admin/">' in response.content.decode()


@pytest.mark.django_db
def test_csrf_view_ignores_the_reason(rf):
    from signups.views import csrf_failure

    request = rf.get("/x/")
    response = csrf_failure(request, reason="Origin checking failed - evil.example.")
    assert response.status_code == 403
    assert b"evil.example" not in response.content
    assert b"Origin" not in response.content


def test_settings_point_to_the_view():
    from django.conf import settings

    assert settings.CSRF_FAILURE_VIEW == "signups.views.csrf_failure"


# --- 500: a standalone document, no request, no database -----------------


def render_500() -> str:
    with translation.override("en"):
        return unescape(get_template("500.html").render())


def test_500_template_renders_without_request_or_database():
    html = render_500()
    assert '<h1 class="centred">Something went wrong</h1>' in html
    assert "Please try again in a few minutes." in html
    assert re.search(r'<a [^>]*href="/"[^>]*>\s*To the home page\s*</a>', html)
    assert "signups/site.css" in html
    assert '<html lang="en"' in html
    assert 'content="noindex"' in html
    assert "{%" not in html and "{{" not in html


def test_500_defines_every_custom_property_site_css_needs():
    css = SITE_CSS.read_text()
    used = set(re.findall(r"var\((--[\w-]+)\)", css))  # no comma: no fallback
    declared_in_css = set(re.findall(r"(--[\w-]+)\s*:", css))
    style = re.search(r"<style>(.*?)</style>", render_500(), re.S).group(1)
    assert style.strip().startswith(":root{")
    defined = set(re.findall(r"(--[\w-]+)\s*:", style))
    needed = used - declared_in_css - {"--fill"}  # --fill is set inline on each bar, per element
    assert {"--bg", "--card", "--text", "--muted", "--border", "--accent", "--on-accent",
            "--accent-edge", "--link", "--font", "--radius", "--radius-button"} <= needed
    assert needed <= defined, sorted(needed - defined)


def test_500_does_not_extend_the_base_or_use_url_tags():
    source = (Path(__file__).resolve().parent.parent / "signups/templates/500.html").read_text()
    assert "extends" not in source
    assert "{% url" not in source


def test_500_is_light_even_on_dark_devices():
    # The site's own "Always light" switch: no dark colour tokens, no
    # "light dark" colour scheme from site.css.
    assert '<html lang="en" data-mode="light">' in render_500()
