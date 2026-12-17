"""German for round 85, a header in the second colour: the header's third choice, the note under
it, the edge's help, an earlier look's label, the pattern's note and the look check's tip (Ruling
4035). The German is written by the main session; until then these tests are expected to fail."""
import re
from datetime import datetime
from html import unescape
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN
from theming.admin import _HEADER_LABELS
from theming.look_check import look_check
from theming.models import Appearance, EarlierLook

pytestmark = [pytest.mark.django_db,
              pytest.mark.xfail(reason="German written by the main session", strict=False)]
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
HEADERS = [("light", "Hell"), ("colour", "Vereinsfarbe"), ("second", "Zweite Farbe")]
NOTE = "Wählen Sie zuerst eine zweite Farbe."
EDGE_HELP = "Sichtbar bei der Kopfzeile in Vereinsfarbe oder zweiter Farbe."
LABEL = "Kopfzeile in zweiter Farbe"
PATTERN_NOTE = "Mit dieser zweiten Farbe wäre das Muster kaum zu sehen; es wird deshalb weggelassen."
TIP = ("Die Kopfzeile in der zweiten Farbe hebt sich kaum von der Seite ab. Wählen Sie eine kräftigere "
       "zweite Farbe oder eine andere Kopfzeile.")


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_header_its_third_choice_and_its_note_are_german(admin_client):
    set_appearance(header="second", second_colour="")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    select = re.search(r'<select name="header"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]+)</option>', select) == HEADERS
    assert f'<p class="appearance-header-note">{NOTE}</p>' in html


def test_the_edges_help_is_german(admin_client):
    set_appearance(header="second", second_colour="#1f4e8c", edge="wave")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert EDGE_HELP in text(html)


def test_the_models_words_are_german_too():
    with translation.override("de"):
        assert [(value, str(label)) for value, label in Appearance._meta.get_field("header").choices] == HEADERS
        assert str(Appearance._meta.get_field("edge").help_text) == EDGE_HELP


def test_the_earlier_look_label_is_german(admin_client):
    with translation.override("de"):
        assert str(_HEADER_LABELS["second"]) == LABEL
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "header": "second", "second_colour": "#e07a2e"},
                               used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert LABEL in text(html[html.index('id="appearance-presets"'):])


def test_the_patterns_note_names_the_second_colour_in_german(admin_client):
    set_appearance(accent="#1f6f5c", header="second", second_colour="#ff0000", pattern="dots")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert f'<p class="appearance-pattern-note">{PATTERN_NOTE}</p>' in html


def test_the_tip_is_german():
    now = datetime(2026, 12, 17, 10, 0, tzinfo=ZoneInfo("Europe/Zurich"))
    look = Appearance(contact_email="club@example.ch", header="second", second_colour="#fff3b0")
    with translation.override("de"):
        [tip] = look_check(look, now)
    assert (tip.key, tip.text) == ("header_second_pale", TIP)
    assert tip.links == (("Zweite Farbe (optional)", "#id_second_colour"), ("Kopfzeile", "#id_header"))
