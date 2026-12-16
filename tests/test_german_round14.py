"""German for round 14 (pictures for sharing): the poster toggle and the share panel row."""
import pytest
from django.core.cache import cache
from django.urls import reverse

from signups.models import SessionPicture
from tests.factories import make_session

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def _with_picture(session):
    SessionPicture.objects.create(
        session=session, large=b"x", small=b"x", width=1600, height=900,
        small_width=640, small_height=360,
    )
    return session


def test_poster_toggle_in_german(admin_client):
    session = _with_picture(make_session())
    url = reverse("admin:signups_session_poster", args=[session.pk])
    assert ">Ohne Bild drucken</a>" in admin_client.get(url, **DE).content.decode()
    assert ">Mit Bild drucken</a>" in admin_client.get(url + "?picture=0", **DE).content.decode()


def test_share_picture_row_in_german(admin_client):
    session = make_session()
    html = admin_client.get(
        reverse("admin:signups_session_change", args=[session.pk]), **DE
    ).content.decode()
    assert 'alt="Vorschau des Bildes zum Teilen"' in html
    assert ">Bild teilen</button>" in html
    assert ">Bild herunterladen (PNG)</a>" in html
