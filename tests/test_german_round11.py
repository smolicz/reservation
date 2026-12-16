"""German for round 11 (friendly edges): the not-found, expired-form and server-error pages."""
import pytest
from django.template.loader import get_template
from django.test import Client
from django.utils import translation

from tests.factories import make_session

DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"


@pytest.mark.django_db
def test_not_found_in_german(client):
    html = client.get("/s/nope/", **DE).content.decode()
    assert "<title>Seite nicht gefunden – " in html
    assert '<h1 class="centred">Diese Seite gibt es nicht</h1>' in html
    assert "Vielleicht ist der Link unvollständig, oder der Anlass wurde entfernt." in html
    assert "Kommende Anlässe ansehen" in html


@pytest.mark.django_db
def test_expired_form_in_german():
    session = make_session()
    response = Client(enforce_csrf_checks=True).post(
        f"/s/{session.public_id}/", {"name": "x"}, **DE
    )
    html = response.content.decode()
    assert response.status_code == 403
    assert '<h1 class="centred">Das Formular ist abgelaufen</h1>' in html
    assert (
        "Das passiert, wenn eine Seite lange offen bleibt oder Ihr Browser Cookies für diese "
        "Website blockiert. Öffnen Sie die Seite nochmals und senden Sie das Formular erneut."
    ) in html
    assert "Seite nochmals öffnen" in html


def test_server_error_in_german():
    with translation.override("de"):
        html = get_template("500.html").render()
    assert '<html lang="de" data-mode="light">' in html
    assert "Etwas ist schiefgelaufen" in html
    assert "Bitte versuchen Sie es in ein paar Minuten nochmals." in html
    assert "Zur Startseite" in html
