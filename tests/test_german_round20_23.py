"""German for round 20 (the link card's description) and round 23 (the header pattern)."""
import html as htmllib
import re
from datetime import datetime, timedelta, timezone as dt_timezone

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from tests.factories import make_session
from tests.test_appearance_admin import CHANGE_URL, set_appearance
from theming.models import EarlierLook

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
OLD = {"accent": "#1f6f5c", "background": "plain", "font": "modern", "corners": "soft",
       "header": "colour", "pattern": "none", "dark_mode": "auto"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    settings.TIME_ZONE = "Europe/Zurich"
    cache.clear()


def test_pattern_field_in_german(admin_client):
    set_appearance(pattern="none")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert ">Muster:</label>" in html or ">Muster</label>" in html
    for word in ("Kein Muster", "Punkte", "Wellen", "Konfetti"):  # the cards' words since round 94 (Ruling 4932)
        assert f'<span class="look-choice-name">{word}</span>' in html
    assert ("Ein dezentes Muster am Ende des Bands zuoberst, in einem Ton seiner eigenen Farbe. "
            "Zum Vereinsnamen hin wird es schwächer.") in html


def test_dropped_pattern_note_in_german(admin_client):
    set_appearance(accent="#cc00ff", header="colour", pattern="dots")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert "Mit dieser Vereinsfarbe wäre das Muster kaum zu sehen; es wird deshalb weggelassen." in html


def test_earlier_look_names_its_pattern_in_german(admin_client):
    set_appearance(accent="#1f6f5c", font="modern", corners="soft", header="colour", pattern="none")
    EarlierLook.objects.create(**{**OLD, "pattern": "dots"}, used_until=timezone.now() - timedelta(hours=1))
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert "Punktmuster" in html


def test_link_card_description_in_german(client):
    start = datetime(2027, 1, 14, 16, 30, tzinfo=dt_timezone.utc)  # Thursday, 17:30 in Zurich
    session = make_session(title="Laternenumzug", starts_at=start, ends_at=start + timedelta(hours=2),
                           place="Gemeinschaftsraum")
    html = client.get(reverse("session_detail", args=[session.public_id]), **DE).content.decode()
    [alt] = re.findall(r'<meta property="og:image:alt" content="([^"]*)">', html)
    assert htmllib.unescape(alt) == "Laternenumzug – Donnerstag, 14. Januar 2027, 17:30–19:30, Gemeinschaftsraum"


def test_example_link_card_description_in_german(client):
    start = datetime(2027, 1, 14, 16, 30, tzinfo=dt_timezone.utc)
    session = make_session(title="Laternenumzug", starts_at=start, ends_at=start + timedelta(hours=2),
                           place="Gemeinschaftsraum", is_example=True)
    html = client.get(reverse("session_detail", args=[session.public_id]), **DE).content.decode()
    [alt] = re.findall(r'<meta property="og:image:alt" content="([^"]*)">', html)
    assert htmllib.unescape(alt) == (
        "Beispiel: Laternenumzug – Donnerstag, 14. Januar 2027, 17:30–19:30, Gemeinschaftsraum")
