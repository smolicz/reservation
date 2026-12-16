"""German for round 15 (on the home screen): the icon preview row on the appearance page."""
import pytest
from django.core.cache import cache

from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
CHANGE_URL = "/admin/theming/appearance/1/change/"


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def test_home_screen_row_in_german(admin_client):
    Appearance.load().save()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert "Auf dem Startbildschirm" in html
    assert (
        "So erscheint der Verein, wenn Mitglieder die Seite auf dem Handy zum "
        "Startbildschirm hinzufügen. Gezeigt wird das gespeicherte Erscheinungsbild."
    ) in html
    assert "On the home screen" not in html


def test_too_large_logo_in_german():
    """Ruling 213 in German."""
    import io

    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.utils import translation
    from PIL import Image

    from theming.forms import AppearanceForm

    buffer = io.BytesIO()
    Image.new("RGB", (5000, 10), "#123456").save(buffer, "PNG")
    with translation.override("de"):
        form = AppearanceForm(files={"logo_upload": SimpleUploadedFile("l.png", buffer.getvalue())})
        assert not form.is_valid()
        assert form.errors["logo_upload"] == [
            "Dieses Logo ist zu gross: höchstens 4096 × 4096 Pixel. Bitte speichern Sie es kleiner."
        ]
