"""German for the sample data, the sharing tools and the HTML emails."""
from datetime import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from signups import demo, messages
from signups.models import Session
from signups.sharing import share_text
from tests.test_email_html import Tags, fixed_signup, preheader_of

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
MONDAY = datetime(2027, 1, 4, 8, 0)  # the gym example is then on Saturday, 9 January


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"  # the default, stated so these tests do not depend on it
    settings.TIME_ZONE = "Europe/Zurich"  # the golden dates and times are Swiss
    settings.SITE_URL = "https://club.example"


def examples():
    demo.create_examples(timezone.make_aware(MONDAY))
    return {s.title: s for s in Session.objects.all()}


def test_sample_data_is_german():
    made = examples()
    assert set(made) == {
        "Eltern-Kind-Turnen", "Waldnachmittag mit Feuerstelle", "Laternen basteln",
        "Spielplatztreff", "Kinderflohmarkt",
    }
    assert {s.place for s in made.values()} == {
        "Turnhalle Schulhaus Sonnenberg", "Waldhütte am Weiher", "Familienzentrum, Bastelraum",
        "Spielplatz Lindenhof", "Pausenplatz Schulhaus Sonnenberg",
    }
    assert {s.fee_text for s in made.values()} == {
        "CHF 5 pro Familie, bar vor Ort", "Gratis", "CHF 3 pro Kind für Material", "",
    }
    assert not any("ß" in s.title + s.place + s.description for s in made.values())


def test_whatsapp_text_in_german():
    gym = examples()["Eltern-Kind-Turnen"]
    assert share_text(gym) == (
        "*Eltern-Kind-Turnen*\n"
        "Samstag, 9. Januar 2027, 10:00–11:30\n"
        "Turnhalle Schulhaus Sonnenberg\n"
        f"Anmelden: https://club.example/s/{gym.public_id}/"
    )


def test_share_panel_in_german(admin_client):
    gym = examples()["Eltern-Kind-Turnen"]
    page = admin_client.get(
        reverse("admin:signups_session_change", args=[gym.pk]), **DE
    ).content.decode()
    for german in (
        "Teilen", "Link kopieren", "Nachricht für WhatsApp", "Text kopieren",
        "In WhatsApp öffnen", "Plakat (A4) mit QR-Code", "QR-Code (PNG)", "Kopiert",
        "Dies ist ein Beispielanlass.",
    ):
        assert german in page
    assert "Copy link" not in page and "Open in WhatsApp" not in page


def test_poster_in_german(admin_client):
    made = examples()
    poster = admin_client.get(
        reverse("admin:signups_session_poster", args=[made["Eltern-Kind-Turnen"].pk]), **DE
    ).content.decode()
    assert "Jetzt anmelden" in poster and "Sign up now" not in poster
    assert 'aria-label="QR-Code: Link zur Anmeldung"' in poster
    cancelled = admin_client.get(
        reverse("admin:signups_session_poster", args=[made["Kinderflohmarkt"].pk]), **DE
    ).content.decode()
    assert "Abgesagt" in cancelled and "Cancelled" not in cancelled


def test_member_page_example_notice_and_share_button_in_german(client):
    # Built from the real clock: the share button shows only while sign-up is open.
    demo.create_examples()
    gym = Session.objects.get(title="Eltern-Kind-Turnen")
    page = client.get(reverse("session_detail", args=[gym.public_id]), **DE).content.decode()
    assert "Dies ist ein Beispiel." in page
    assert "Weitersagen" in page and 'data-done="Link kopiert"' in page
    assert "Beispiel" in client.get("/", **DE).content.decode()


def test_confirm_email_in_german():
    html = messages.build_message(messages.CONFIRM, fixed_signup()).html
    [button] = Tags(html).buttons()
    assert button["text"].strip() == "Anmeldung bestätigen"
    assert "Sie erhalten diese E-Mail, weil diese Adresse" in html


@pytest.mark.parametrize("kind", [messages.MANAGE_LINK, messages.SESSION_CHANGED])
def test_manage_button_in_german(kind):
    [button] = Tags(messages.build_message(kind, fixed_signup()).html).buttons()
    assert button["text"].strip() == "Meine Anmeldung verwalten"


def test_changed_email_preview_line_in_german():
    html = messages.build_message(messages.SESSION_CHANGED, fixed_signup()).html
    assert preheader_of(html) == "Neue Angaben: Samstag, 6. März 2027, 14:00–16:00 · Community hall"
