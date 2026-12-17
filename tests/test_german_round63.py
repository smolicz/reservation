"""German for round 63, dates on one card: the chips' labels, their places, their date and
the session page's «Other dates» (Ruling 1960)."""
import re
from html import unescape

import pytest
from django.urls import reverse

from tests.factories import make_signup
from tests.test_dates_on_one_card import in_2030, weekly  # noqa: F401 (in_2030: a fixture, Ruling 2950i)

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def zurich(settings):
    settings.TIME_ZONE = "Europe/Zurich"


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def chips(html: str) -> list[str]:
    return [text(chip) for chip in re.findall(r'<a class="date-chip[^"]*"[^>]*>(.*?)</a>', html, re.S)]


def test_the_card_s_chips_are_german(client, in_2030):
    sessions = weekly(14, max_people=20)
    make_signup(sessions[1], adults=1, children=18)  # 1 left on Thursday 14 March
    html = client.get(reverse("home"), **DE).content.decode()
    assert '<p class="dates-label"' in html and ">Weitere Termine</p>" in html
    found = chips(html)
    assert found[0].startswith("Do 14.3. 1 frei , Donnerstag, 14. März 2030,")
    assert found[1].startswith("Do 21.3. 20 frei")
    assert found[-1] == "Alle 13 Termine" and len(found) == 3  # round 91 (Ruling 4604)


def test_all_dates_on_the_card_is_german_too(client):
    weekly(10, max_people=20)
    html = client.get(reverse("home"), **DE).content.decode()
    assert chips(html)[-1] == "Alle 9 Termine"


def test_the_session_page_s_other_dates_are_german(client, in_2030):
    sessions = weekly(14, max_people=20)
    html = client.get(reverse("session_detail", args=[sessions[0].public_id]), **DE).content.decode()
    assert re.search(r'<h2 class="dates-label"[^>]*>Weitere Termine</h2>', html)
    assert chips(html)[0].startswith("Do 14.3. 20 frei")


def test_all_dates_is_german(client):
    # Ruling 1966: the session page's disclosure under the four chips (Rulings 1963, 3423, 3452i).
    sessions = weekly(16, max_people=20)
    html = client.get(reverse("session_detail", args=[sessions[0].public_id]), **DE).content.decode()
    assert re.search(r'<summary class="date-chip" id="all-dates-[^"]+">Alle 15 Termine</summary>', html)
