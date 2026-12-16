"""German for round 29 (ready-made styles with two colours and two fonts)."""
import re

import pytest
from django.core.cache import cache
from django.utils import timezone

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN, row_buttons
from tests.test_look_thumb import PICTURE
from theming.models import EarlierLook
from theming.presets import PRESETS

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def editor(client):
    return client.get(CHANGE_URL, **DE).content.decode()


def test_the_new_styles_in_german(admin_client):
    set_appearance()
    html = editor(admin_client)
    # Each name after its button's picture (round 69, Ruling 2524).
    names = re.findall(r'class="appearance-preset"[^>]*>\s*' + PICTURE.pattern + r'(.*?)\s*</button>', html, re.S)
    assert names[-3:] == ["Alpen", "Wiese", "Hafen"]


def test_an_earlier_look_named_after_a_new_style_in_german(admin_client):
    alpine = next(preset for preset in PRESETS if preset["key"] == "alpine")
    look = {name: alpine[name] for name in MODERN if name in alpine}
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, **look}, used_until=timezone.now())
    (button,) = row_buttons(editor(admin_client).replace("Zuletzt verwendet", "Recently used"))
    assert 'class="appearance-preset-label">Alpen' in button
