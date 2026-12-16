"""Round 54 in German: the band, the ended page, the phone page and the editor's link
(Rulings 1041, 1043)."""
import re
from datetime import timedelta
from html import unescape

import pytest
from django.urls import reverse

from tests.test_look_on_a_phone import MADE, PHONE_URL, SEEN_CODE, at, own, wear
from theming.look_preview import make_token

DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


@pytest.mark.django_db
def test_the_band_is_german_and_short(client):
    """Ruling 1041: the shorter German fits two lines on a 390 px phone (Ruling 1040g)."""
    own()
    wear(client)
    page = text(client.get(reverse("home"), **DE).content.decode())
    assert re.search(
        r"Vorschau, nicht gespeichert\. Nur in diesem Browser, bis \w\w, \d+\. \w+ 2026, \d\d:\d\d\."
        r" Vorschau beenden", page)


@pytest.mark.django_db
def test_an_ended_link_says_so_in_german(client, monkeypatch):
    own()
    at(monkeypatch, MADE)
    token, _ = make_token(SEEN_CODE)
    at(monkeypatch, MADE + timedelta(hours=48, seconds=1))
    response = client.get(reverse("look_preview", args=[token]), **DE)
    assert response.status_code == 410
    page = text(response.content.decode())
    assert "Diese Vorschau ist abgelaufen." in page
    assert ("Ein Vorschau-Link gilt zwei Tage. Bitten Sie den Verein um einen neuen, oder sehen "
            "Sie sich die Website an, wie sie ist.") in page
    assert "Zur Startseite" in page


@pytest.mark.django_db
def test_the_phone_page_is_german(admin_client):
    own()
    html = admin_client.get(PHONE_URL + "?code=" + SEEN_CODE, **DE).content.decode()
    page = text(html)
    assert "Scannen Sie den Code mit der Kamera Ihres Handys." in page
    assert "Die Website öffnet sich in diesem Erscheinungsbild, nur in jenem Browser, bis" in page
    assert "Alle anderen sehen weiterhin das gespeicherte Erscheinungsbild." in page
    assert "Name, Begrüssungstext, Hinweis, Logo und Titelbild sind die gespeicherten." in page
    assert "Zurück zum Erscheinungsbild" in page
    assert 'aria-label="QR-Code: Link zur Vorschau"' in html or "QR-Code: Link zur Vorschau" in html


@pytest.mark.django_db
def test_the_editors_link_is_german(admin_client):
    own()
    html = admin_client.get(reverse("admin:theming_appearance_change", args=[1]), **DE).content.decode()
    page = text(html)
    assert "Auf dem Handy ansehen" in page
    assert "(öffnet in einem neuen Tab)" in page


@pytest.mark.django_db
def test_the_privacy_page_names_the_preview_cookie(client):
    """Ruling 1043: a third, technical cookie, only after opening a preview link."""
    english = text(client.get(reverse("privacy"), HTTP_ACCEPT_LANGUAGE="en").content.decode())
    assert ("Only when you open a preview link from the club does a third cookie show you a look "
            "that is not saved yet: in that browser only, for two days at most.") in english
    german = text(client.get(reverse("privacy"), **DE).content.decode())
    assert ("Nur wenn Sie einen Vorschau-Link des Vereins öffnen, zeigt Ihnen ein drittes Cookie ein "
            "noch nicht gespeichertes Erscheinungsbild: nur in diesem Browser und höchstens zwei "
            "Tage lang.") in german
