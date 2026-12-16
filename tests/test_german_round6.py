"""German for round 6: the cover picture in the theme editor."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from tests.test_appearance_admin import CHANGE_URL, form_data
from tests.test_cover_admin import with_cover
from tests.factories import jpeg_bytes
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"


def page(admin_client):
    Appearance.load()
    return admin_client.get(CHANGE_URL, **DE).content.decode()


def test_cover_fieldset_in_german(admin_client):
    html = page(admin_client)
    assert ">Titelbild</h2>" in html
    assert "Das Bild erscheint auf der Startseite." in html  # Ruling 1447
    assert "Wählen Sie ein Bild ohne erkennbare Kinder oder fragen Sie zuerst die Eltern." in html
    assert "Bildausschnitt" in html


def test_cover_previews_and_remove_in_german(admin_client):
    with_cover()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    for caption in ("Auf breiten Bildschirmen", "Auf dem Handy"):
        assert f"<figcaption>{caption}</figcaption>" in html
    assert "Startseite öffnen" in html
    assert "Titelbild entfernen" in html


def upload(data):
    return SimpleUploadedFile("titelbild.jpg", data, content_type="image/jpeg")


def test_cover_and_remove_together_is_a_german_error(admin_client):
    with_cover()
    data = form_data(cover_upload=upload(jpeg_bytes((1600, 600))), remove_cover="on")
    r = admin_client.post(CHANGE_URL, data, **DE)
    assert r.status_code == 200
    assert "Wählen Sie ein neues Titelbild oder entfernen Sie es, nicht beides." in r.content.decode()


def test_a_picture_error_on_the_cover_is_german(admin_client):
    page(admin_client)
    r = admin_client.post(CHANGE_URL, form_data(cover_upload=upload(b"kein Bild")), **DE)
    assert r.status_code == 200
    assert "Wählen Sie ein Bild im Format JPEG, PNG oder WebP." in r.content.decode()
    assert Appearance.objects.get(pk=1).cover_width == 0
