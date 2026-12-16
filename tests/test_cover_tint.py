"""Round 62: a cover in the club's colours (Rulings 1801-1812; the builder check, 1821-1833,
binds; 1850a- in §4)."""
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
from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance, staff_client
from theming.forms import OPTIONAL_FIELDS, AppearanceForm
from theming.look_code import look_code
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.theme import Cover, cover_tint_of, current_theme, preview_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "Colours of the picture"
HELP = "Drawn by the browser: the file stays as it is, and link previews show it as taken."
CHOICES = [("none", "As taken"), ("soft", "Soft tint"), ("duo", "Club colours")]
TINTS = ("none", "soft", "duo")
DEFAULT_CODE = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"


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


# --- the field (Rulings 1801, 1809; plan task 1) -------------------------------------------------

def test_the_field_is_a_choice_of_three_that_starts_as_taken():
    field = Appearance._meta.get_field("cover_tint")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "none" == Appearance.CoverTint.NONE
    assert Appearance.CoverTint.values == list(TINTS)
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert [(value, str(label)) for value, label in Appearance.CoverTint.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
    assert Appearance.load().cover_tint == "none"


def test_the_field_follows_how_the_picture_sits_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("cover_tint") == names.index("cover_style") + 1


def test_the_migration_adds_the_one_field_after_round_61():
    migration = importlib.import_module("theming.migrations.0026_cover_tint").Migration
    assert migration.dependencies == [("theming", "0025_edge")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "cover_tint")
    assert (operation.field.default, operation.field.max_length) == ("none", 10)
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)
    assert operation.field.choices == CHOICES


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


# --- the form: a select saved like how the picture sits (Ruling 1809) ----------------------------

def test_the_form_declares_it_like_how_the_picture_sits():
    field = AppearanceForm.declared_fields["cover_tint"]
    assert type(field) is forms.ChoiceField and type(field.widget) is forms.Select
    assert field.required is False  # empty means unchanged
    assert list(field.choices) == list(Appearance.CoverTint.choices)
    with translation.override("en"):
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
    assert "cover_tint" not in AppearanceForm.Meta.fields
    assert "cover_tint" not in OPTIONAL_FIELDS
    declared = list(AppearanceForm.declared_fields)
    assert declared.index("cover_tint") == declared.index("cover_style") + 1
    assert AppearanceForm(instance=with_cover(cover_tint="duo"))["cover_tint"].initial == "duo"


@pytest.mark.parametrize("tint", TINTS)
def test_the_editor_saves_the_tint_and_leaves_the_file_alone(admin_client, tint):
    with_cover(cover_tint="soft" if tint != "soft" else "duo")
    before = (bytes(stored().cover_large), bytes(stored().cover_small))
    assert admin_client.post(CHANGE_URL, form_data(cover_tint=tint)).status_code == 302
    after = stored()
    assert (after.cover_tint, (bytes(after.cover_large), bytes(after.cover_small))) == (tint, before)


def test_a_post_without_the_tint_keeps_the_stored_one(admin_client):
    with_cover(cover_tint="duo", cover_style="tall", cover_focus="top")
    assert admin_client.post(CHANGE_URL, form_data(club_name="Renamed")).status_code == 302
    after = stored()
    assert (after.club_name, after.cover_tint, after.cover_style, after.cover_focus) == (
        "Renamed", "duo", "tall", "top")
    assert admin_client.post(CHANGE_URL, form_data(cover_tint="")).status_code == 302
    assert stored().cover_tint == "duo"


def test_the_tint_and_the_style_are_saved_together(admin_client):
    with_cover()
    assert admin_client.post(CHANGE_URL, form_data(cover_tint="soft", cover_style="beside")).status_code == 302
    assert (stored().cover_tint, stored().cover_style) == ("soft", "beside")


def test_replacing_the_cover_keeps_the_tint_and_an_upload_can_set_it(admin_client):
    """Ruling 1809: the tint belongs to any cover, like how it sits."""
    with_cover(cover_tint="duo")
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload())).status_code == 302
    assert (stored().cover_tint, bool(stored().cover_width)) == ("duo", True)
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload(), cover_tint="soft")).status_code == 302
    assert stored().cover_tint == "soft"


def test_removing_the_cover_keeps_the_tint_for_the_next_one(admin_client):
    with_cover(cover_tint="soft")
    assert admin_client.post(CHANGE_URL, form_data(remove_cover="on")).status_code == 302
    assert (stored().cover_width, stored().cover_tint) == (0, "soft")
    assert current_theme().cover is None
    assert admin_client.post(CHANGE_URL, form_data(cover_upload=upload())).status_code == 302
    assert current_theme().cover.tint == "soft"


def test_a_tint_can_be_chosen_before_there_is_a_cover(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(cover_tint="duo")).status_code == 302
    assert stored().cover_tint == "duo" and current_theme().cover is None


def test_an_unknown_tint_is_refused_and_changes_nothing(admin_client):
    with_cover(cover_tint="soft")
    response = admin_client.post(CHANGE_URL, form_data(cover_tint="sepia", club_name="After"), **EN)
    assert response.status_code == 200
    assert "Select a valid choice. sepia is not one of the available choices." in response.content.decode()
    assert (stored().cover_tint, stored().club_name) == ("soft", "")


def test_a_new_tint_keeps_the_sample_flag_and_records_no_earlier_look(admin_client):
    """Ruling 1809, as Ruling 1440a: the tint is how any cover is drawn, not a new picture."""
    with_cover(cover_is_sample=True)
    assert admin_client.post(CHANGE_URL, form_data(cover_tint="duo")).status_code == 302
    assert (stored().cover_tint, stored().cover_is_sample) == ("duo", True)
    assert not EarlierLook.objects.exists()  # not a change of look


# --- shown right after how the picture sits (Rulings 1801, 1826) ---------------------------------

def rows(html):
    return re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)


@pytest.mark.parametrize("cover", [False, True])
def test_the_editor_shows_it_right_after_how_the_picture_sits(admin_client, cover):
    if cover:
        with_cover(cover_tint="soft")
    else:
        set_appearance(cover_tint="soft")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    found = rows(html)
    assert found[found.index("cover_style") + 1] == "cover_tint"
    assert found[found.index("cover_tint") + 1] == ("remove_cover" if cover else "contact_email")
    select = re.search(r'<select name="cover_tint"[^>]*>(.*?)</select>', html, re.S)
    assert 'id="id_cover_tint"' in select.group(0)
    options = re.findall(r'<option value="(\w+)"( selected)?>([^<]*)</option>', select.group(1))
    assert options == [("none", "", "As taken"), ("soft", " selected", "Soft tint"), ("duo", "", "Club colours")]
    assert re.search(r'<label[^>]*for="id_cover_tint"[^>]*>Colours of the picture:</label>', html)
    assert '<div class="help" id="id_cover_tint_helptext">' in html
    assert HELP in html


def test_a_viewer_sees_no_tint_field(client):
    with_cover(cover_tint="duo")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="cover_tint"' not in html and "field-cover_tint" not in html and LABEL not in html


# --- not part of a look (Rulings 1802, 1809, as 1434) --------------------------------------------

def test_it_is_not_part_of_the_look():
    assert "cover_tint" not in LOOK and len(LOOK) == 14
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "cover_tint" not in [field.name for field in model._meta.get_fields()]


@pytest.mark.parametrize("tint", TINTS)
def test_the_look_code_is_the_same_for_every_tint(admin_client, tint):
    with_cover(cover_tint=tint)
    assert look_code({name: getattr(stored(), name) for name in LOOK}) == DEFAULT_CODE
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert re.search(r'<input type="text" class="look-code" value="([^"]+)"', html).group(1) == DEFAULT_CODE


def test_a_pasted_code_leaves_the_tint_alone(admin_client):
    with_cover(cover_tint="duo")
    other = "look2/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on/wave"
    assert admin_client.post(CHANGE_URL, form_data(apply_code=other)).status_code == 302
    assert (stored().layout, stored().edge, stored().cover_tint) == ("cards", "wave", "duo")


def test_a_saved_style_neither_carries_nor_changes_it(admin_client):
    with_cover(cover_tint="soft")
    assert admin_client.post(CHANGE_URL, form_data(save_style_as="Summer", layout="cards")).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "cover_tint")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "data-cover_tint" not in html
    assert stored().cover_tint == "soft"


def test_a_planned_look_leaves_it_as_saved():
    with_cover(cover_tint="duo")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards", accent="#aa3300")
    theme = current_theme()
    assert theme.layout == "cards" and theme.cover.tint == "duo"


def test_a_preview_of_a_look_leaves_it_as_saved():
    with_cover(cover_tint="soft")
    look = {name: getattr(stored(), name) for name in LOOK} | {"layout": "cards", "edge": "wave"}
    assert preview_theme(look).cover.tint == "soft"


# --- the theme carries the tint (Rulings 1809, 1829) ---------------------------------------------

def test_the_cover_carries_the_tint_after_the_style():
    names = list(Cover.__dataclass_fields__)
    assert names[names.index("style") + 1] == "tint"
    assert Cover.__dataclass_fields__["tint"].default == "none"
    # The positional call of the editor's preview keeps working.
    assert Cover("a", "b", 640, 240, 640, 240, "center").tint == "none"


def theme_with(**fields):
    appearance = Appearance(cover_width=1600, cover_height=600, cover_small_width=640, cover_small_height=240)
    for name, value in fields.items():
        setattr(appearance, name, value)
    return theme_from(appearance)


@pytest.mark.parametrize("stored_tint, effective", [
    ("none", "none"), ("soft", "soft"), ("duo", "duo"),
    ("sepia", "none"), ("", "none"), ("DUO", "none"), (" duo", "none"),  # a row written outside the form
])
def test_the_tint_the_page_draws(stored_tint, effective):
    assert cover_tint_of(Appearance(cover_tint=stored_tint)) == effective
    assert theme_with(cover_tint=stored_tint).cover.tint == effective


@pytest.mark.parametrize("style", ["band", "tall", "beside"])
def test_every_style_keeps_its_tint(style):
    cover = theme_with(cover_tint="duo", cover_style=style, welcome_text="Hello").cover
    assert (cover.style, cover.tint) == (style, "duo")


def test_no_cover_no_tint():
    assert theme_from(Appearance(cover_tint="duo")).cover is None


def test_the_saved_tint_reaches_the_families_theme():
    with_cover(cover_tint="soft")
    assert current_theme().cover.tint == "soft"
    set_appearance(cover_tint="duo")
    assert current_theme().cover.tint == "duo"


# --- the editor's previews (Rulings 1807, 1826) --------------------------------------------------

from html import unescape  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402

from theming.admin import _CHOICES, BLANK, preview_appearance  # noqa: E402

PREVIEW_URL = "/admin/theming/appearance/preview/"
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"


def test_the_preview_checks_it_against_the_three_values():
    assert _CHOICES["cover_tint"] == ["none", "soft", "duo"]


def test_the_preview_follows_a_valid_parameter_and_keeps_the_saved_tint_otherwise():
    assert preview_appearance({}).cover_tint == "none"
    with_cover(cover_tint="soft")
    assert preview_appearance({}).cover_tint == "soft"  # the saved tint
    for tint in TINTS:
        assert preview_appearance({"cover_tint": tint}).cover_tint == tint
    for odd in ("", "sepia", "DUO", "duo "):
        assert preview_appearance({"cover_tint": odd}).cover_tint == "soft", odd
    assert stored().cover_tint == "soft"  # nothing saved


def preview_sources(html):
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(PREVIEW_URL + "?")]
    emails = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(EMAIL_PREVIEW_URL + "?")]
    assert len(pages) == 2 and len(emails) == 1
    return pages, emails[0]


@pytest.mark.parametrize("tint", TINTS)
def test_the_previews_open_with_the_saved_tint(admin_client, tint):
    with_cover(cover_tint=tint)
    pages, email = preview_sources(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert all(query["cover_tint"] == [tint] for query in pages)
    assert "cover_tint" not in email  # the email has no cover


def test_after_a_failed_save_the_previews_open_with_the_typed_tint(admin_client):
    with_cover()
    response = admin_client.post(CHANGE_URL, form_data(cover_tint="duo", accent="nonsense"), **EN)
    assert response.status_code == 200
    pages, _email = preview_sources(response.content.decode())
    assert all(query["cover_tint"] == ["duo"] for query in pages)
    assert stored().cover_tint == "none"
