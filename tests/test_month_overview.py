"""Round 53: a month at a glance (Rulings 900-923; §4 binds)."""
import importlib
import re
from html import unescape
from io import StringIO
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance
from theming.admin import preview_appearance
from theming.forms import AppearanceForm
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.theme import Theme, current_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
LABEL = "Show a month overview"
HELP = "Above the list, a small calendar for each month with sessions. A day with a session leads to it."
PREVIEW_URL = "/admin/theming/appearance/preview/"
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"
DEFAULT_CODE = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"


# --- the setting (Rulings 900, 915; plan task 1) -----------------------------------------------

def test_the_field_is_a_tick_that_starts_off():
    field = Appearance._meta.get_field("month_overview")
    assert field.get_internal_type() == "BooleanField" and field.default is False
    with translation.override("en"):
        assert str(field.verbose_name) == LABEL
        assert str(field.help_text) == HELP
    assert Appearance.load().month_overview is False


def test_the_field_follows_the_look_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("month_overview") == names.index("dark_mode") + 1


def test_the_migration_adds_the_one_field():
    migration = importlib.import_module("theming.migrations.0022_month_overview").Migration
    assert migration.dependencies == [("theming", "0021_plannedlook")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "month_overview")
    assert operation.field.default is False
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_it_is_not_part_of_the_look():
    """A page setting, like the notice (Ruling 900): no stored look keeps it."""
    assert "month_overview" not in LOOK
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "month_overview" not in [field.name for field in model._meta.get_fields()]


def test_the_theme_carries_it_after_the_motion():
    names = list(Theme.__dataclass_fields__)
    assert names[names.index("motion") + 1] == "month_overview"
    assert Theme.__dataclass_fields__["month_overview"].default is False
    assert theme_from(Appearance()).month_overview is False
    assert theme_from(Appearance(month_overview=True)).month_overview is True
    assert current_theme().month_overview is False
    set_appearance(month_overview=True)
    assert current_theme().month_overview is True


def test_a_planned_look_keeps_the_clubs_own_choice():
    """A plan changes only the look (Ruling 810): the overview stays as the club set it."""
    set_appearance(month_overview=True)
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards")
    theme = current_theme()
    assert theme.layout == "cards" and theme.month_overview is True


# --- the editor (Ruling 915) -------------------------------------------------------------------

def editor(client):
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_the_form_has_it_right_after_the_look():
    fields = AppearanceForm.Meta.fields
    assert tuple(fields[:len(LOOK)]) == LOOK
    assert fields[len(LOOK)] == "month_overview"


def test_the_home_page_section_has_it_after_the_layout(admin_client):
    Appearance.load()
    html = editor(admin_client)
    rows = re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)
    assert rows[rows.index("layout") + 1] == "month_overview"
    tick = re.search(r'<input type="checkbox" name="month_overview"[^>]*>', html).group(0)
    assert "checked" not in tick
    assert f'<label class="vCheckboxLabel" for="id_month_overview">{LABEL}</label>' in html
    assert HELP in html


def test_the_editor_saves_the_tick_without_an_earlier_look(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(month_overview="on")).status_code == 302
    assert Appearance.objects.get().month_overview is True
    assert not EarlierLook.objects.exists()  # not a change of look
    assert admin_client.post(CHANGE_URL, form_data()).status_code == 302
    assert Appearance.objects.get().month_overview is False
    assert not EarlierLook.objects.exists()


def test_a_saved_style_does_not_carry_it(admin_client):
    Appearance.load()
    data = form_data(month_overview="on", save_style_as="Summer", layout="cards")
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "month_overview")
    # Its button sets the look's fields only: the tick stays as it is.
    html = editor(admin_client)
    assert "data-month_overview" not in html and "data-layout=\"cards\"" in html


def test_a_pasted_code_leaves_the_tick_alone(admin_client):
    set_appearance(month_overview=True)
    other = "look1/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on"
    data = form_data(apply_code=other, month_overview="on")
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    appearance = Appearance.objects.get()
    assert appearance.layout == "cards" and appearance.month_overview is True


@pytest.mark.parametrize("tick", [False, True])
def test_the_look_code_is_the_same_with_the_overview_on_or_off(admin_client, tick):
    set_appearance(month_overview=tick)
    code = re.search(r'<input type="text" class="look-code" value="([^"]+)"', editor(admin_client)).group(1)
    assert code == DEFAULT_CODE


# --- the preview (Ruling 915) ------------------------------------------------------------------

def test_the_preview_follows_the_parameter():
    assert preview_appearance({}).month_overview is False
    assert preview_appearance({"month_overview": "1"}).month_overview is True
    set_appearance(month_overview=True)
    assert preview_appearance({}).month_overview is True  # the saved tick
    assert preview_appearance({"month_overview": "0"}).month_overview is False
    for odd in ("", "on", "true", "2"):
        assert preview_appearance({"month_overview": odd}).month_overview is True, odd
    assert Appearance.objects.get().month_overview is True  # nothing saved


def preview_sources(html):
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(PREVIEW_URL + "?")]
    emails = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(EMAIL_PREVIEW_URL + "?")]
    assert len(pages) == 2 and len(emails) == 1
    return pages, emails[0]


@pytest.mark.parametrize("tick, sent", [(False, "0"), (True, "1")])
def test_the_previews_open_with_the_saved_tick(admin_client, tick, sent):
    set_appearance(month_overview=tick)
    pages, email = preview_sources(editor(admin_client))
    assert all(query["month_overview"] == [sent] for query in pages)
    assert "month_overview" not in email


def test_after_a_failed_save_the_previews_open_with_the_typed_tick(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(month_overview="on", accent="nonsense"), **EN)
    assert response.status_code == 200
    pages, _email = preview_sources(response.content.decode())
    assert all(query["month_overview"] == ["1"] for query in pages)
    assert Appearance.objects.get().month_overview is False


def test_the_script_sends_the_tick_and_follows_it_at_once():
    script = SCRIPT.read_text(encoding="utf-8")
    assert "const month = form.elements.month_overview; // not a look (Ruling 900)" in script
    # Always 1 or 0, to the two page previews only, as the logo's tick (Ruling 915).
    pages_only = script[script.index('if (!frame.hasAttribute("data-fit-height")) {\n      params.set("page"'):]
    pages_only = pages_only[:pages_only.index("\n    }\n")]
    assert '\n      params.set("month_overview", month.checked ? "1" : "0");' in pages_only
    assert script.count('"month_overview"') == 1
    assert '\n  month.addEventListener("change", reloadPreviews);\n' in script
    # Not a look: styles, earlier looks and ready-made styles leave it.
    assert 'const looks = [...names, "heading_font", "card_style", "motion", "pattern", "layout", "text_size", "dark_mode"];' in script
    assert len(SCRIPT.read_bytes()) <= 15600  # Ruling 915
