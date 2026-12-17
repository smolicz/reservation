"""German for round 95, a font of your own («Eine eigene Schrift»): Ruling 5037's words, Swiss «ss»,
formal «Sie», «» quotes. The catalogue is written by the main session (Ruling 5043); until then these
tests fail as expected."""
import re
from html import unescape

import pytest
from django.contrib.messages import get_messages
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, form_data
from tests.test_look_on_one_sheet import URL as SHEET_URL
from tests.test_own_font import NO_UMLAUTS, TTF, font_upload, store_font
from theming.models import Appearance, EarlierLook

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
OWN = "Eigene Schrift"
HELP = ("Nur für die Überschriften. WOFF2, WOFF, TTF oder OTF, höchstens 400 KB. Laden Sie nur eine Schrift "
        "hoch, deren Lizenz die Verwendung auf einer Website erlaubt.")
TOO_LARGE = "Die Schrift darf höchstens 400 KB gross sein. Eine WOFF2-Datei derselben Schrift ist meist viel kleiner."
NOT_A_FONT = "Bitte wählen Sie eine Schriftdatei: WOFF2, WOFF, TTF oder OTF."
MISSING = "In dieser Schrift fehlen diese Zeichen: Ä Ö Ü ä ö ü"
NO_FONT = ("Es ist keine eigene Schrift gespeichert. Die Überschriften erscheinen deshalb in der Schrift des "
           "Textes.")
EARLIER = "Überschriften: Eigene Schrift"
SHEET_NOTE = "Vom Verein hochgeladen. Ob sie auch für Drucksachen verwendet werden darf, hängt von ihrer Lizenz ab."
SAMPLE = "Spielnachmittag für Jung und Alt"


def words(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def errors(response) -> list[str]:
    return [str(error) for error in response.context["adminform"].form.errors.get("heading_font_upload", [])]


def test_no_sharp_s_and_formal_you():
    for text in (OWN, HELP, TOO_LARGE, NOT_A_FONT, MISSING, NO_FONT, EARLIER, SHEET_NOTE):
        assert "ß" not in text and " du " not in f" {text.lower()} "


def test_the_choice_and_the_editors_words_in_german(admin_client):
    with translation.override("de"):
        assert str(Appearance.HeadingFont.OWN.label) == OWN
    store_font()
    text = words(admin_client.get(CHANGE_URL, **DE).content.decode())
    assert f"Aktuelle Schrift: Probe Sans {SAMPLE}" in text
    assert f"{OWN}: " in text and HELP in text and "Eigene Schrift entfernen" in text


@pytest.mark.parametrize("data, message", [(bytes(400 * 1024 + 1), TOO_LARGE), (b"\x89PNG\r\n\x1a\n" + bytes(64), NOT_A_FONT),
                                           (NO_UMLAUTS, MISSING)])
def test_the_upload_says_what_is_wrong_in_german(admin_client, data, message):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(heading_font_upload=font_upload(data)), **DE)
    assert errors(response) == [message]


def test_own_without_a_file_says_so_in_german(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(heading_font="own"), **DE)
    assert response.status_code == 302
    assert NO_FONT in [str(message) for message in get_messages(response.wsgi_request)]


def test_an_earlier_look_is_named_in_german(admin_client):
    from theming.admin import _HEADING_FONT_LABELS

    with translation.override("de"):
        assert str(_HEADING_FONT_LABELS["own"]) == EARLIER
    appearance = store_font(heading_font="same", font="modern", header="colour")
    EarlierLook.objects.create(**{name: getattr(appearance, name) for name in ("font", "accent", "header")},
                               heading_font="own", used_until=timezone.now())
    assert EARLIER in words(admin_client.get(CHANGE_URL, **DE).content.decode())


def test_the_sheet_in_german(admin_client):
    store_font(TTF, heading_font="own", font="modern")
    text = words(admin_client.get(SHEET_URL, **DE).content.decode())
    assert f"Überschriften: Probe Sans ({OWN}) {SAMPLE} {SHEET_NOTE}" in text


# Ruling 5061b, after the catalogue was written: a new msgid the main session translates.
NONE_UPLOADED = "Eigene Schrift (keine hochgeladen)"


def test_the_hidden_choice_without_a_file_says_so_in_german(admin_client):
    assert "ß" not in NONE_UPLOADED
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    # A card since round 94 (Ruling 4943): hidden without a file, its words those of the option.
    from tests.test_choice_cards import cards_of

    assert cards_of(html, "heading_font")[0][-1] == ("own", NONE_UPLOADED)
    assert re.search(r'<label class="look-choice" hidden><input type="radio" name="heading_font" value="own"', html)
    store_font()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert cards_of(html, "heading_font")[0][-1] == ("own", OWN)
    assert re.search(r'<label class="look-choice"><input type="radio" name="heading_font" value="own"', html)
