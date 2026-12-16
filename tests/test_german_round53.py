"""German for round 53, a month at a glance: the editor's tick and its help, the box's heading,
a day's link words and the cut line; and the plans' new refusal (Ruling 970)."""
import re
from datetime import date
from html import unescape

import pytest
from django.utils import translation

from tests.factories import make_session
from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_look_for_a_season import a_style, day, on_the_13th, plan_errors  # noqa: F401
from tests.test_month_overview import BOX, at, zurich  # noqa: F401
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


def test_the_editors_tick_is_german(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert '<label class="vCheckboxLabel" for="id_month_overview">Monatsübersicht zeigen</label>' in html
    assert ("Über der Liste ein kleiner Kalender für jeden Monat mit Anlässen. "
            "Ein Tag mit einem Anlass führt zu ihm.") in unescape(html)


def test_the_box_is_german(client, zurich, settings):
    set_appearance(month_overview=True)
    # Distinct titles: dates of a kind would share a card (round 63, Ruling 1950m).
    for month, title in ((3, "Kinderturnen"), (4, "Singen"), (5, "Basteln"), (6, "Waldtag")):
        make_session(title=title, starts_at=at(month, 10))
    html = client.get("/", **DE).content.decode()
    found = BOX.search(html).group(0)
    assert '<h2 class="vh" id="month-overview-heading">Monatsübersicht</h2>' in found
    assert '<p class="hint">Weitere Monate finden Sie in der Liste unten.</p>' in found
    # A day's link: its number, then the date and the titles after a colon.
    label = re.search(r'10 <span class="vh">(.*?)</span>', found).group(1)
    assert unescape(label) == "Sonntag, 10. März: Kinderturnen"


def test_a_last_day_too_far_ahead_is_refused_in_german(on_the_13th):
    style = a_style()
    with translation.override("de"):
        from theming.forms import AppearanceForm
        from tests.test_look_for_a_season import plan_data
        form = AppearanceForm(data=plan_data(style, day(20), date(2030, 1, 1)), instance=Appearance.load())
        assert not form.is_valid()
        assert [str(error) for error in form.errors["plan_until"]] == [
            "Der letzte Tag darf höchstens zwei Jahre in der Zukunft liegen."]
