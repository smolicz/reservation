"""German for round 39 (more sessions on the session page)."""
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from tests.factories import make_session

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def soon(days, title):
    starts = timezone.now() + timedelta(days=days)
    return make_session(title=title, starts_at=starts, ends_at=starts + timedelta(hours=2))


def test_the_section_in_german(client):
    own = soon(1, "Eigener Anlass")
    soon(2, "Anderer Anlass")
    html = client.get(reverse("session_detail", args=[own.public_id]), **DE).content.decode()
    assert '<h2 id="more-heading">Weitere Anlässe</h2>' in html
    assert f'<p class="way-on"><a href="{reverse("home")}">Alle Anlässe</a></p>' in html
