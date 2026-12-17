"""German for round 4: the picture section of the session form and its messages."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from signups.models import SessionPicture
from tests.factories import jpeg_bytes, make_picture, make_session
from tests.test_admin import change_url, session_post

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"


def page(admin_client, session):
    return admin_client.get(change_url(session), **DE).content.decode()


def test_picture_section_in_german(admin_client):
    html = page(admin_client, make_session())
    assert ">Bild</h2>" in html
    assert "Beschreibung des Bildes" in html and "Bildausschnitt" in html
    assert "Das Bild wird verkleinert und seine Standortdaten werden entfernt." in html
    assert "Wählen Sie ein Bild ohne erkennbare Kinder oder fragen Sie zuerst die Eltern." in html
    assert "Welcher Teil sichtbar bleibt, wenn das Bild zugeschnitten wird." in html
    assert "Für Menschen, die das Bild nicht sehen können." in html
    for value, label in (("top", "Oben"), ("middle", "Mitte"), ("bottom", "Unten")):
        assert f'value="{value}"' in html and f">{label}</option>" in html


def test_previews_and_remove_in_german(admin_client):
    session = make_session()
    make_picture(session)
    html = page(admin_client, session)
    for caption in ("Auf der Seite des Anlasses", "In der Liste auf grösseren Bildschirmen"):
        assert f"<figcaption>{caption}</figcaption>" in html
    assert "In der Liste auf dem Handy" not in html  # round 91: no picture there (Ruling 4632)
    assert "Bild entfernen" in html
    assert ">Vorschau" in html


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"not a picture", "Wählen Sie ein Bild im Format JPEG, PNG oder WebP."),
        (jpeg_bytes((300, 200)), "Das Bild ist zu klein. Es muss mindestens 480 × 270 Pixel gross sein."),
    ],
)
def test_picture_errors_in_german(admin_client, data, message):
    session = make_session()
    upload = SimpleUploadedFile("bild.jpg", data, content_type="image/jpeg")
    r = admin_client.post(change_url(session), session_post(session, picture_upload=upload), **DE)
    assert r.status_code == 200
    assert message in r.content.decode()
    assert not SessionPicture.objects.filter(session=session).exists()


def test_too_large_file_in_german(admin_client, monkeypatch):
    monkeypatch.setattr("signups.pictures.MAX_UPLOAD_BYTES", 10)
    session = make_session()
    upload = SimpleUploadedFile("bild.jpg", jpeg_bytes(), content_type="image/jpeg")
    r = admin_client.post(change_url(session), session_post(session, picture_upload=upload), **DE)
    assert "Das Bild darf höchstens 20 MB gross sein." in r.content.decode()
