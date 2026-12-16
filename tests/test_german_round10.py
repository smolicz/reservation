"""German for round 10 (dark mode choice): the field, its choices, its help and the preview note."""
import pytest
from django.core.cache import cache
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from theming.models import Appearance

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def page(client):
    return client.get(CHANGE_URL, **DE).content.decode()


def test_the_choices_and_help_in_german(admin_client):
    set_appearance()
    html = page(admin_client)
    assert "Dunkler Modus" in html
    assert '<option value="auto" selected>Wie das Gerät</option>' in html
    assert '<option value="off">Immer hell</option>' in html
    # Round 40 changed the help's msgid (Ruling 528); until its German is done, the expected
    # text is read through gettext rather than pinned.
    with translation.override("de"):
        assert str(Appearance._meta.get_field("dark_mode").help_text) in html


def test_the_preview_note_in_german(admin_client):
    set_appearance(dark_mode="off")
    html = page(admin_client)
    assert (
        "<p>Der dunkle Modus ist aus: Auch Geräte im dunklen Modus erhalten die helle Seite.</p>"
    ) in html
