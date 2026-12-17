"""German for round 93, the preview shows what you change («Die Vorschau zeigt, was Sie ändern»):
Ruling 4834's two strings, Swiss «ss», formal «Sie», «» quotes. The catalogue is written by the
main session; until then these tests fail as expected."""
import re
from datetime import timedelta

import pytest
from django.utils import timezone, translation
from django.utils.translation import npgettext, pgettext

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN
from theming.models import EarlierLook

pytestmark = [pytest.mark.django_db, pytest.mark.xfail(reason="German written by the main session", strict=False)]
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def test_the_two_strings_in_german():
    with translation.override("de"):
        assert pgettext("earlier look", "Font: %(font)s") % {"font": "Klassisch"} == "Schrift: Klassisch"
        assert npgettext("earlier look", "and %(count)s more setting", "and %(count)s more settings", 1) \
            % {"count": 1} == "und 1 weitere Einstellung"
        assert npgettext("earlier look", "and %(count)s more setting", "and %(count)s more settings", 2) \
            % {"count": 2} == "und 2 weitere Einstellungen"


def test_recently_used_in_german(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    four = {**MODERN, "header": "light", "background": "tinted", "font": "classic", "corners": "round"}
    EarlierLook.objects.create(**four, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "font": "classic"}, used_until=now - timedelta(hours=1))
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    found = re.findall(r'class="appearance-preset-label">(.*?)\s*<(?:span|small)', html, re.S)
    assert found == ["Kopfzeile hell · Hintergrund leicht getönt · Schrift: Klassisch · und 1 weitere Einstellung",
                     "Schrift: Klassisch"]
