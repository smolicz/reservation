"""Round 25: picture cards on the home page (Rulings 239-245, §8)."""
import importlib
import re
from datetime import timedelta
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from tests.test_earlier_looks import MODERN, labels, page, row_buttons
from tests.test_first_steps import card, progress, save_appearance
from theming.forms import AppearanceForm
from theming.history import LOOK, record_earlier_look
from theming.models import Appearance, EarlierLook
from theming.presets import PRESETS
from theming.theme import theme_from

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
HELP = ("Picture cards show each session's picture large, in up to three columns on wide screens. "
        "Best when most sessions have a picture.")
OLD = {"accent": "#1f6f5c", "background": "plain", "font": "standard", "corners": "soft",
       "header": "light", "pattern": "none", "layout": "cards", "dark_mode": "auto"}


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


# --- the choice (§8.1, §8.2) -------------------------------------------------

def test_layout_field_defaults_to_list_and_offers_two_choices():
    field = Appearance._meta.get_field("layout")
    assert field.default == "list" and field.max_length == 10
    assert Appearance.load().layout == "list"
    assert Appearance.Layout.values == ["list", "cards"]
    with translation.override("en"):
        assert [str(label) for label in Appearance.Layout.labels] == ["List", "Picture cards"]
        assert str(field.verbose_name) == "Layout of the home page"
        assert str(field.help_text) == HELP
    names = [field.name for field in Appearance._meta.fields]
    assert names[names.index("pattern") + 1] == "layout"
    # History keeps any value: no choices, so a value a later version drops still loads.
    earlier = EarlierLook._meta.get_field("layout")
    assert earlier.default == "list" and not earlier.choices and earlier.max_length == 10


def test_migration_only_adds_the_two_fields():
    migration = importlib.import_module("theming.migrations.0009_layout").Migration
    assert migration.dependencies == [("theming", "0008_alter_appearance_pattern")]
    assert [(op.__class__.__name__, op.model_name, op.name) for op in migration.operations] == [
        ("AddField", "appearance", "layout"), ("AddField", "earlierlook", "layout"),
    ]
    appearance, earlier = (op.field for op in migration.operations)
    assert appearance.default == "list" and appearance.choices == [
        ("list", "List"), ("cards", "Picture cards"),
    ]
    assert earlier.default == "list" and not earlier.choices


def test_models_need_no_further_migration():
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


def test_layout_is_part_of_the_look_after_pattern():
    assert LOOK == ("accent", "background", "font", "corners", "header", "pattern", "layout",
                    "dark_mode")
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


@pytest.mark.parametrize("stored,expected", [
    ("list", "list"), ("cards", "cards"), ("grid", "list"), ("", "list"), ('" onload="', "list"),
])
def test_the_theme_takes_only_a_known_layout(stored, expected):
    """It ends up in a class name, so only a value the model offers."""
    Appearance.load()
    Appearance.objects.update(layout=stored)  # written outside the form
    assert theme_from(Appearance.objects.get()).layout == expected


def test_earlier_look_keeps_and_labels_layout(admin_client):
    now = timezone.now()
    record_earlier_look(OLD, {**OLD, "layout": "list"}, now)
    assert EarlierLook.objects.get().layout == "cards"
    EarlierLook.objects.all().delete()
    # A change of layout alone, saved in the editor, keeps the old look.
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(layout="cards")).status_code == 302
    assert Appearance.objects.get().layout == "cards"
    assert list(EarlierLook.objects.values_list("layout", flat=True)) == ["list"]
    EarlierLook.objects.all().delete()
    # Labelled only where layouts differ, after the pattern and before dark mode.
    set_appearance(**MODERN)  # a list
    EarlierLook.objects.create(**{**MODERN, "layout": "cards", "pattern": "dots", "dark_mode": "off"},
                               used_until=now)
    EarlierLook.objects.create(**{**MODERN, "layout": "list", "corners": "round"},
                               used_until=now - timedelta(hours=1))
    assert labels(admin_client) == [
        "Modern · Club-colour header · Soft corners · Dots · Picture cards · Always light",
        "Modern · Club-colour header · Round corners · No pattern · List · Dark mode follows the device",
    ]
    first, second = row_buttons(page(admin_client))
    assert 'data-layout="cards"' in first and 'data-layout="list"' in second


def test_an_unknown_layout_in_history_is_shown_as_stored(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "layout": "masonry"}, used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · masonry"]
    (button,) = row_buttons(page(admin_client))
    assert 'data-layout="masonry"' in button  # the script sets only a value the select offers


def test_first_steps_look_step_counts_layout(admin_client):
    save_appearance(layout="cards")
    assert progress(card(admin_client)) == ("1", "3")


def test_editor_shows_layout_select_after_pattern_with_help(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    names = re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)
    start = names.index("pattern")
    assert names[start:start + 3] == ["pattern", "layout", "dark_mode"]
    select = re.search(r'<select name="layout"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == [
        ("list", "List"), ("cards", "Picture cards"),
    ]
    assert '<option value="list" selected>' in select
    assert ">Layout of the home page:</label>" in html
    assert HELP in html


def test_the_editor_saves_a_layout_and_refuses_an_unknown_one(admin_client):
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(layout="cards")).status_code == 302
    assert Appearance.objects.get().layout == "cards"
    response = admin_client.post(CHANGE_URL, form_data(layout="masonry"), **EN)
    assert response.status_code == 200 and "Select a valid choice." in response.content.decode()
    assert Appearance.objects.get().layout == "cards"


def test_script_sends_layout_and_presets_leave_it(admin_client):
    script = SCRIPT.read_text()
    assert 'const names = ["accent", "background", "font", "corners", "header"];' in script
    assert 'const looks = [...names, "pattern", "layout", "dark_mode"];' in script
    # Ready-made styles carry no layout, so a click keeps the chosen one (as with the pattern).
    assert all("layout" not in preset for preset in PRESETS)
    set_appearance(layout="cards")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    ready_made = html[html.index('id="appearance-presets"'):html.index("</section>")]
    assert ready_made.count("data-header=") == len(PRESETS) and "data-layout" not in ready_made
    # The previews open with the saved layout.
    sources = re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)
    assert sum("layout=cards" in src for src in sources) == 3
