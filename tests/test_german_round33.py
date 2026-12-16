"""German for round 33 (a calendar for one category)."""
import re
from html import unescape

import pytest
from django.core.cache import cache

from signups.models import Category
from tests.factories import make_session

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def test_the_category_card_in_german(client):
    toddlers = Category.objects.create(name="Kleinkinder")
    school = Category.objects.create(name="Schulkinder")
    make_session(title="Turnen").categories.add(toddlers)
    make_session(title="Ausflug").categories.add(school)
    html = client.get(f"/?category={toddlers.slug}", **DE).content.decode()
    card = unescape(re.search(r'<section class="card subscribe".*?</section>', html, re.S).group(0))
    assert ("Abonnieren Sie die Anlässe «Kleinkinder»: Neue Anlässe und Änderungen erscheinen "
            "von selbst in Ihrem Kalender.") in card
    assert '<p class="hint">Oder alle Anlässe:' in card
    assert ">In Ihrer Kalender-App</a>" in card and ">Google Kalender</a>" in card
