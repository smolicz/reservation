"""German for round 56 (all my sign-ups: the page, the answer, the email, the footer and the
privacy sentence) and round 57 (try a new look: the editor's box), Rulings 1241 and 1341."""
import re
from html import unescape

import pytest
from django.core import mail
from django.core.cache import cache
from django.utils import translation

from signups import messages
from tests.test_appearance_admin import CHANGE_URL
from tests.test_my_signups_email import three_signups
from tests.test_my_signups_pages import ANNA, anna_coming
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


@pytest.fixture(autouse=True)
def fresh_limits():
    cache.clear()
    yield
    cache.clear()


def test_the_page_and_the_footer_are_german(client):
    page = text(client.get("/my/", **DE).content.decode())
    assert "Meine Anmeldungen" in page
    assert ("Geben Sie die E-Mail-Adresse ein, mit der Sie sich angemeldet haben. Wir schicken Ihnen "
            "eine E-Mail mit allen Anmeldungen für kommende Anlässe, jede mit ihrem Link zum Ändern "
            "oder Abmelden.") in page
    assert "Anmeldungen zuschicken" in page
    home = text(client.get("/", **DE).content.decode())
    assert "Meine Anmeldungen Datenschutz" in home


def test_the_answer_is_german(client):
    response = client.post("/my/", {"email": ANNA, "website": ""}, REMOTE_ADDR="203.0.113.9", **DE)
    assert response.status_code == 303
    page = text(client.get(response["Location"], **DE).content.decode())
    assert ("Wenn es für diese Adresse Anmeldungen für kommende Anlässe gibt, ist die E-Mail "
            "unterwegs. Das kann einige Minuten dauern – schauen Sie auch im Spam-Ordner nach.") in page


def test_the_email_is_german(settings):
    settings.CLUB_NAME = "Familienverein"
    settings.SITE_URL = "https://club.example"
    signups = three_signups()
    message = messages.build_my_signups(signups, 2, "de")
    assert message.subject == "Ihre Anmeldungen bei Familienverein"
    for words in ("Guten Tag", "Noch nicht bestätigt", "2 weitere Anmeldungen sind hier nicht aufgeführt."):
        assert words in message.body, words
        assert words in unescape(message.html), words
    # The why line is the HTML part's only, as in the other emails (Ruling 1240d).
    assert ("Sie erhalten diese E-Mail, weil jemand auf der Website von Familienverein die "
            "Anmeldungen dieser Adresse angefordert hat.") in unescape(message.html)
    one = messages.build_my_signups(signups[:1], 1, "de")
    assert "1 weitere Anmeldung ist hier nicht aufgeführt." in one.body


def test_a_known_address_gets_the_german_email(client):
    anna_coming()
    client.post("/my/", {"email": ANNA, "website": ""}, REMOTE_ADDR="203.0.113.10", **DE)
    [sent] = mail.outbox
    assert sent.subject.startswith("Ihre Anmeldungen bei ")


def test_the_privacy_sentence_is_german(client):
    page = text(client.get("/privacy/", **DE).content.decode())
    assert ("Bei «Meine Anmeldungen» bewahren wir ebenfalls die Adresse des Geräts und eine "
            "codierte Form der eingegebenen E-Mail-Adresse bis zu einer Stunde auf, um Missbrauch "
            "zu begrenzen. Die E-Mail mit den Anmeldungen geht nur an die eingegebene Adresse, und nur, "
            "wenn es Anmeldungen gibt.") in page


def test_the_new_look_box_is_german(admin_client):
    Appearance.load()
    html = unescape(admin_client.get(CHANGE_URL, **DE).content.decode())
    assert ">Neues Erscheinungsbild ausprobieren</h2>" in html
    assert ">Neues Erscheinungsbild ausprobieren</button>" in html
    assert ("Mischt Farben, Schriften, Formen und Kopfzeile neu. Schriftgrösse, dunkler Modus, Bewegung "
            "beim Scrollen und Startseite bleiben, wie sie sind. Gespeichert wird erst mit «Speichern».") in html
    assert ">Zurück</button>" in html
    assert "Behalten:" in html
    assert "Ein neues Erscheinungsbild ist in der Vorschau. Mit «Speichern» behalten." in html
    assert "Das vorherige Erscheinungsbild ist zurück." in html
    assert "Nichts mehr zu mischen: Entfernen Sie ein Häkchen." in html


def test_back_is_its_own_word_and_leaves_the_longer_ones_alone():
    """Ruling 1341: «Back» alone is «Zurück»; «Back to the session» keeps its own German."""
    with translation.override("de"):
        assert translation.gettext("Back") == "Zurück"
        assert translation.gettext("Back to the session") != "Zurück"
