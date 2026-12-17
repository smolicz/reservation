"""German for round 92's review, the look sheet names the phone's bar (Ruling 4761e): one sentence,
Swiss «ss», formal «Sie», «» quotes. The catalogue is written by the main session; until then these
tests fail as expected."""
from datetime import timedelta

import pytest
from django.utils import timezone, translation

from tests.test_appearance_admin import set_appearance
from tests.test_look_on_one_sheet import BAR, URL, WORST, on_sheet, with_logo, words
from tests.test_organisers_pages_tidy import needs_chromium
from theming.models import Appearance, PlannedLook
from theming.theme import theme_from

pytestmark = [pytest.mark.django_db, pytest.mark.xfail(reason="German written by the main session", strict=False)]
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
GERMAN = "Auf dem Handy ist die Schaltfläche zum Anmelden unten am Bildschirm immer gefüllt."


def test_the_bar_line_in_german():
    with translation.override("de"):
        assert translation.gettext(BAR) == GERMAN
    assert "ß" not in GERMAN


def test_the_sheet_names_the_bar_in_german(admin_client):
    set_appearance(accent="#e4572e", buttons="tinted")
    light = theme_from(Appearance.objects.defer("logo").get(pk=1)).light
    html = admin_client.get(URL, **DE).content.decode()
    assert (f'<dd class="bar">{GERMAN} <span class="chip" style="background:{light.accent}"></span>'
            f"<code>{light.accent.upper()}</code>, Text darauf <code>{light.on_accent.upper()}</code></dd>") in html


@needs_chromium
def test_the_german_worst_case_with_the_bar_on_one_a4_page(admin_client):
    """Ruling 4144's worst case (outlined buttons, dark mode always on) with the bar's line under the
    dark buttons, in German: still one A4 page."""
    with_logo(logo_alone=False, **WORST)
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winterzauber am Sonnenberg", starts_on=today,
                               ends_on=today + timedelta(days=20), accent="#1f4e8c")
    assert GERMAN in words(admin_client.get(URL, **DE).content.decode())
    [found] = on_sheet(admin_client, [{"url": URL, "width": 1280, "print": True}], DE)
    assert found["pages"] == 1
