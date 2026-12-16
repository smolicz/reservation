"""German for round 26 (the right address, a session that has taken place)."""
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


def get(client, name, *args):
    return client.get(reverse(name, args=args), **DE).content.decode()


def test_mail_hint_in_german(client):
    html = get(client, "session_detail", make_session().public_id)
    assert 'data-hint="Meinten Sie {address}?"' in html


def test_sent_page_in_german(client):
    s = make_session()
    html = get(client, "signup_sent", s.public_id)
    assert 'data-sent-to="Die E-Mail ging an {address}."' in html
    assert "Nicht Ihre Adresse?" in html
    assert f'#fix-address">Mit der richtigen Adresse nochmals anmelden</a>' in html


def test_privacy_in_german(client):
    html = get(client, "privacy")
    assert ("Nach der Anmeldung behält Ihr Browser, was Sie ins Formular eingegeben haben, nur in "
            "diesem Tab. So kann die nächste Seite Ihre Adresse zeigen, und Sie können sie "
            "korrigieren. Diese Angaben werden nirgendwohin gesendet.") in html  # Ruling 308


def test_over_in_german(client):
    start = timezone.now() - timedelta(days=2)
    html = get(client, "session_detail", make_session(starts_at=start, ends_at=start + timedelta(hours=2)).public_id)
    assert "Dieser Anlass hat stattgefunden." in html
    assert ">Kommende Anlässe ansehen</a>" in html


def test_end_after_start_in_german():
    """Ruling 309."""
    from django.core.exceptions import ValidationError
    from django.utils import translation

    session = make_session()
    session.ends_at = session.starts_at
    with translation.override("de"), pytest.raises(ValidationError) as error:
        session.full_clean()
    assert error.value.message_dict["ends_at"] == ["Das Ende muss nach dem Beginn liegen."]
