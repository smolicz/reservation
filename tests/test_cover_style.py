"""Round 58: a cover that fits (Rulings 1401-1412, 1421-1438; §5 binds; 1440a-)."""
import importlib
import re
from io import StringIO

import pytest
from django import forms
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone, translation

from signups.pictures import process
from tests.factories import jpeg_bytes
from tests.test_appearance_admin import CHANGE_URL, PNG, form_data, set_appearance, staff_client
from theming.forms import OPTIONAL_FIELDS, AppearanceForm
from theming.look_code import look_code
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.theme import Cover, current_theme, preview_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "How the picture sits"
HELP = "On a phone, “Beside the welcome text” puts the picture above the text."
CHOICES = [("band", "Band across the page"), ("tall", "Large picture"), ("beside", "Beside the welcome text")]
DEFAULT_CODE = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"


def with_cover(**fields) -> Appearance:
    appearance = Appearance.objects.defer("logo", "cover_large", "cover_small").get_or_create(pk=1)[0]
    appearance.set_cover(process(jpeg_bytes((1600, 600))))
    for name, value in fields.items():
        setattr(appearance, name, value)
    appearance.save()
    cache.clear()
    return appearance


def stored() -> Appearance:
    return Appearance.objects.get(pk=1)


def upload():
    return SimpleUploadedFile("cover.jpg", jpeg_bytes((1600, 600)), content_type="image/jpeg")


# --- the field (Rulings 1401, 1421; plan task 1) ------------------------------------------------

def test_the_field_is_a_choice_of_three_that_starts_as_the_band():
    field = Appearance._meta.get_field("cover_style")
    assert field.get_internal_type() == "CharField" and field.max_length == 8
    assert field.default == "band" == Appearance.CoverStyle.BAND
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert [(value, str(label)) for value, label in Appearance.CoverStyle.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
    assert Appearance.load().cover_style == "band"


def test_the_field_follows_the_focus_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("cover_style") == names.index("cover_focus") + 1


def test_the_migration_adds_the_one_field():
    migration = importlib.import_module("theming.migrations.0023_cover_style").Migration
    assert migration.dependencies == [("theming", "0022_month_overview")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "cover_style")
    assert (operation.field.default, operation.field.max_length) == ("band", 8)
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)
    assert operation.field.choices == CHOICES


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


# --- the form: a select saved like the focus (Ruling 1421) ---------------------------------------

def test_the_form_declares_it_like_the_focus():
    field = AppearanceForm.declared_fields["cover_style"]
    assert type(field) is forms.ChoiceField and type(field.widget) is forms.Select
    assert field.required is False  # empty means unchanged
    assert list(field.choices) == list(Appearance.CoverStyle.choices)
    with translation.override("en"):
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
    assert "cover_style" not in AppearanceForm.Meta.fields
    assert "cover_style" not in OPTIONAL_FIELDS
    assert AppearanceForm(instance=with_cover(cover_style="tall"))["cover_style"].initial == "tall"


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_the_editor_saves_the_style(admin_client, style):
    with_cover(cover_style="tall" if style != "tall" else "band")
    before = bytes(stored().cover_large)
    assert admin_client.post(CHANGE_URL, form_data(cover_style=style)).status_code == 302
    after = stored()
    assert (after.cover_style, bytes(after.cover_large)) == (style, before)


def test_a_post_without_the_style_keeps_the_stored_one(admin_client):
    with_cover(cover_style="beside", cover_focus="top")
    assert admin_client.post(CHANGE_URL, form_data(club_name="Renamed")).status_code == 302
    after = stored()
    assert (after.club_name, after.cover_style, after.cover_focus) == ("Renamed", "beside", "top")
    assert admin_client.post(CHANGE_URL, form_data(cover_style="")).status_code == 302
    assert stored().cover_style == "beside"


def test_an_upload_with_a_style_uses_it_and_one_without_keeps_it(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload(), cover_style="tall")).status_code == 302
    assert (stored().cover_style, bool(stored().cover_width)) == ("tall", True)
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload())).status_code == 302
    assert stored().cover_style == "tall"


def test_a_style_is_kept_without_a_cover_and_after_removing_it(admin_client):
    """Ruling 1422: editors choose it with no cover yet; a stored style does nothing then."""
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(cover_style="beside")).status_code == 302
    assert stored().cover_style == "beside" and current_theme().cover is None
    with_cover()
    assert admin_client.post(CHANGE_URL, form_data(remove_cover="on")).status_code == 302
    assert (stored().cover_width, stored().cover_style) == (0, "beside")


def test_an_unknown_style_is_refused_and_changes_nothing(admin_client):
    with_cover(cover_style="tall")
    response = admin_client.post(CHANGE_URL, form_data(cover_style="sideways", club_name="After"), **EN)
    assert response.status_code == 200
    assert "Select a valid choice. sideways is not one of the available choices." in response.content.decode()
    assert (stored().cover_style, stored().club_name) == ("tall", "")


def test_a_new_style_keeps_the_sample_flag_and_records_no_earlier_look(admin_client):
    """Ruling 1440a: the style is how any cover sits, not a choice about this picture."""
    with_cover(cover_is_sample=True)
    assert admin_client.post(CHANGE_URL, form_data(cover_style="tall")).status_code == 302
    assert (stored().cover_style, stored().cover_is_sample) == ("tall", True)
    assert not EarlierLook.objects.exists()  # not a change of look


# --- shown like the focus (Ruling 1422) ----------------------------------------------------------

def rows(html):
    return re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)


@pytest.mark.parametrize("cover", [False, True])
def test_the_editor_shows_it_right_after_the_focus(admin_client, cover):
    if cover:
        with_cover(cover_style="beside")
    else:
        set_appearance(cover_style="beside")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    found = rows(html)
    assert found[found.index("cover_focus") + 1] == "cover_style"
    select = re.search(r'<select name="cover_style"[^>]*>(.*?)</select>', html, re.S)
    assert 'id="id_cover_style"' in select.group(0)
    options = re.findall(r'<option value="(\w+)"( selected)?>([^<]*)</option>', select.group(1))
    assert options == [("band", "", "Band across the page"), ("tall", "", "Large picture"),
                       ("beside", " selected", "Beside the welcome text")]
    assert re.search(r'<label[^>]*for="id_cover_style"[^>]*>How the picture sits:</label>', html)
    assert '<div class="help" id="id_cover_style_helptext">' in html
    assert "On a phone, “Beside the welcome text” puts the picture above the text." in html


def test_a_viewer_sees_no_style_field(client):
    with_cover(cover_style="tall")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert "cover_style" not in html and LABEL not in html


# --- not in the look (Rulings 1402, 1434) --------------------------------------------------------

def test_it_is_not_part_of_the_look():
    assert "cover_style" not in LOOK
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "cover_style" not in [field.name for field in model._meta.get_fields()]


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_the_look_code_is_the_same_for_every_style(admin_client, style):
    with_cover(cover_style=style)
    assert look_code({name: getattr(stored(), name) for name in LOOK}) == DEFAULT_CODE
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert re.search(r'<input type="text" class="look-code" value="([^"]+)"', html).group(1) == DEFAULT_CODE


def test_a_pasted_code_leaves_the_style_alone(admin_client):
    with_cover(cover_style="beside")
    other = "look1/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on"
    assert admin_client.post(CHANGE_URL, form_data(apply_code=other)).status_code == 302
    assert (stored().layout, stored().cover_style) == ("cards", "beside")


def test_a_saved_style_neither_carries_nor_changes_it(admin_client):
    with_cover(cover_style="tall")
    data = form_data(save_style_as="Summer", layout="cards")
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "cover_style")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "data-cover_style" not in html
    assert stored().cover_style == "tall"


def test_a_planned_look_leaves_it_as_saved():
    with_cover(cover_style="beside", welcome_text="Hello")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards", accent="#aa3300")
    theme = current_theme()
    assert theme.layout == "cards" and theme.cover.style == "beside"


def test_a_preview_of_a_look_leaves_it_as_saved():
    with_cover(cover_style="tall")
    look = {name: getattr(stored(), name) for name in LOOK} | {"layout": "cards"}
    assert preview_theme(look).cover.style == "tall"


# --- the theme carries the effective style (Rulings 1423, 1430) ----------------------------------

def test_the_cover_carries_the_style_after_the_focus():
    names = list(Cover.__dataclass_fields__)
    assert names[names.index("focus") + 1] == "style"
    assert Cover.__dataclass_fields__["style"].default == "band"
    # The positional call of the editor's preview keeps working.
    assert Cover("a", "b", 640, 240, 640, 240, "center").style == "band"


def theme_with(**fields):
    appearance = Appearance(cover_width=1600, cover_height=600, cover_small_width=640, cover_small_height=240)
    for name, value in fields.items():
        setattr(appearance, name, value)
    return theme_from(appearance)


@pytest.mark.parametrize("fields, effective", [
    ({}, "band"),
    ({"cover_style": "band", "welcome_text": "Hello"}, "band"),
    ({"cover_style": "tall", "welcome_text": "Hello"}, "tall"),
    ({"cover_style": "tall"}, "tall"),  # the tall picture alone (Ruling 1430)
    ({"cover_style": "beside", "welcome_text": "Hello"}, "beside"),
    ({"cover_style": "beside", "logo_type": "image/png"}, "beside"),  # a logo with a cover is a card
    ({"cover_style": "beside"}, "band"),  # no card: nothing to sit beside
    ({"cover_style": "beside", "logo_alone": True}, "band"),
    ({"cover_style": "sideways", "welcome_text": "Hello"}, "band"),  # a row written outside the form
    ({"cover_style": "", "welcome_text": "Hello"}, "band"),
])
def test_the_effective_style(fields, effective):
    assert theme_with(**fields).cover.style == effective


def test_no_cover_no_style():
    assert theme_from(Appearance(cover_style="tall", welcome_text="Hello")).cover is None


def test_the_saved_style_reaches_the_families_theme():
    with_cover(cover_style="tall")
    assert current_theme().cover.style == "tall"
    set_appearance(cover_style="beside", logo=PNG, logo_type="image/png")
    assert current_theme().cover.style == "beside"
