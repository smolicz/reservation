"""Round 84: a style for the buttons (Rulings 3901-3912; the builder check, 3921-3942, binds;
3950a- in §4)."""
import importlib
import re
from datetime import timedelta
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import record_earlier_look
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.plans import make_plan

ROOT = Path(__file__).resolve().parent.parent
LABEL = "Buttons"
HELP = "How the main buttons look on the families' pages."  # Ruling 3932: pinned, full stop included
CHOICES = [("filled", "Filled"), ("tinted", "Tinted"), ("outlined", "Outlined"), ("bold", "Bold")]
STYLES = ("tinted", "outlined", "bold")
# The default look, fifteen values (Ruling 3926).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled"}


# --- the field (Rulings 3901, 3921, 3923, 3931, 3932, 3935; plan task 1) -----------------------

def test_the_field_is_a_choice_of_four_that_starts_filled():
    field = Appearance._meta.get_field("buttons")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "filled" == Appearance.ButtonStyle.FILLED
    assert Appearance.ButtonStyle.values == ["filled", "tinted", "outlined", "bold"]
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)


def test_the_words_have_the_rulings_msgids_and_contexts():
    """Ruling 3932: «Tinted» has its own context (the page background's «Tinted» is another
    thing); «Outlined» and «Bold» are the cards' words, each with a Translators comment."""
    source = (ROOT / "theming/models.py").read_text(encoding="utf-8")
    block = source[source.index("class ButtonStyle"):source.index("class Layout")]
    assert 'FILLED = "filled", _("Filled")' in block
    assert 'TINTED = "tinted", pgettext_lazy("button style", "Tinted")' in block
    assert 'OUTLINED = "outlined", _("Outlined")' in block
    assert 'BOLD = "bold", _("Bold")' in block
    assert block.count("# Translators:") == 4
    assert 'f"' not in block and "f'" not in block  # gettext in an f-string is lost to makemessages
    assert '_("Buttons")' in source and f'_("{HELP}")' in source


def test_the_field_follows_the_edge_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("buttons") == names.index("edge") + 1


def test_the_buttons_are_the_fifteenth_value_of_a_look():
    assert len(LOOK) == 15 and LOOK[-1] == "buttons"
    assert LOOK[:14] == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                         "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode",
                         "edge")


def test_the_stored_looks_keep_it_without_choices():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("buttons")
        assert (field.max_length, field.choices, field.default) == (10, None, "filled"), model


def test_the_form_has_it_right_after_the_edge():
    """Ruling 3923.3: ten tests assert fields[:len(LOOK)] == LOOK."""
    fields = AppearanceForm.Meta.fields
    assert fields.index("buttons") == fields.index("edge") + 1
    assert fields.index("month_overview") == fields.index("buttons") + 1
    assert tuple(fields[:len(LOOK)]) == LOOK


def test_the_migration_adds_the_field_to_the_four_models():
    migration = importlib.import_module("theming.migrations.0032_button_style").Migration
    assert migration.dependencies == [("theming", "0031_logo_height")]
    operations = migration.operations
    assert [(type(op).__name__, op.model_name, op.name) for op in operations] == [
        ("AddField", "appearance", "buttons"), ("AddField", "earlierlook", "buttons"),
        ("AddField", "plannedlook", "buttons"), ("AddField", "savedstyle", "buttons")]
    appearance = operations[0].field
    assert (appearance.default, appearance.max_length) == ("filled", 10)
    assert (appearance.verbose_name, appearance.help_text) == (LABEL, HELP)
    assert appearance.choices == CHOICES
    for operation in operations[1:]:
        assert (operation.field.default, operation.field.max_length, operation.field.choices) == (
            "filled", 10, None)


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_read_as_filled():
    """Ruling 3926: the appearance, the earlier looks, the saved styles and the plans saved before
    this round have filled buttons."""
    old = migrate([("theming", "0031_logo_height")])
    try:
        today = timezone.localdate()
        old.get_model("theming", "Appearance").objects.create(pk=1, header="colour", card_style="bold")
        old.get_model("theming", "EarlierLook").objects.create(card_style="bold", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Winter", name_key="winter")
        old.get_model("theming", "PlannedLook").objects.create(name="Winter", starts_on=today, ends_on=today)
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
    assert Appearance.objects.get().buttons == "filled"
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert list(model.objects.values_list("buttons", flat=True)) == ["filled"], model


@pytest.mark.django_db
def test_the_select_follows_the_cards_in_shapes_and_header(admin_client):
    """Ruling 3931: corners, cards, buttons, motion, …; the label and the help in the editor."""
    set_appearance()
    response = admin_client.get(CHANGE_URL, **EN)
    with translation.override("en"):
        sections = {str(name): list(options["fields"])
                    for name, options in response.context["adminform"].fieldsets}
    assert sections["Shapes and header"] == ["corners", "card_style", "buttons", "motion", "celebrate",
                                             "header", "pattern", "edge"]
    html = response.content.decode()
    select = re.search(r'<select name="buttons"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == CHOICES
    assert HELP in html


# --- the stored looks keep it (Rulings 3909, 3926) -----------------------------------------------

@pytest.mark.django_db
def test_the_editor_saves_the_buttons_and_a_style_keeps_them(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(buttons="outlined", save_style_as="Lines"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().buttons == "outlined"
    assert SavedStyle.objects.get().buttons == "outlined"
    # The replaced look, with its filled buttons, is an earlier look.
    assert list(EarlierLook.objects.values_list("buttons", flat=True)) == ["filled"]


@pytest.mark.django_db
def test_the_editor_refuses_an_unknown_style(admin_client):
    set_appearance(buttons="tinted")
    response = admin_client.post(CHANGE_URL, form_data(buttons="glossy"), **EN)
    assert response.status_code == 200
    assert "buttons" in response.context["adminform"].form.errors
    assert Appearance.objects.get().buttons == "tinted"


@pytest.mark.django_db
def test_a_plan_copies_the_styles_buttons():
    style = SavedStyle.objects.create(name="Bold", **{**DEFAULT, "card_style": "bold", "buttons": "bold"})
    today = timezone.localdate()
    plan = make_plan(style, today, today + timedelta(days=2))
    assert PlannedLook.objects.get(pk=plan.pk).buttons == "bold"


@pytest.mark.django_db
def test_an_earlier_look_keeps_the_buttons():
    record_earlier_look({**DEFAULT, "buttons": "tinted"}, {**DEFAULT, "buttons": "bold"}, timezone.now())
    assert list(EarlierLook.objects.values_list("buttons", flat=True)) == ["tinted"]


@pytest.mark.django_db
def test_an_unknown_stored_style_loads():
    """No choices on a stored look: a value a later version no longer offers still loads."""
    style = SavedStyle.objects.create(name="Odd", **{**DEFAULT, "buttons": "glossy"})
    assert SavedStyle.objects.get(pk=style.pk).buttons == "glossy"


@pytest.mark.django_db
def test_the_saved_style_and_earlier_look_buttons_carry_it(admin_client):
    """Ruling 3923.8: data-buttons after data-edge on a saved style's and an earlier look's
    button; the ready-made ones carry none, so pressing one leaves the buttons alone (3941.1)."""
    set_appearance(**{**DEFAULT, "accent": "#a23b72", "header": "colour", "font": "modern"})
    SavedStyle.objects.create(name="Getönt", **{**DEFAULT, "buttons": "tinted"})
    EarlierLook.objects.create(**{**DEFAULT, "buttons": "bold"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    start = html.index('id="appearance-presets"')
    section = html[start:html.index("</section>", start)]
    ready = section[:section.index('id="appearance-styles-heading"')]
    own = section[section.index('id="appearance-styles-heading"'):section.index('id="appearance-earlier-heading"')]
    earlier = section[section.index('id="appearance-earlier-heading"'):]
    assert ready.count('class="appearance-preset"') == 9 and "data-buttons" not in ready
    assert 'data-edge="straight" data-buttons="tinted">' in own
    assert 'data-edge="straight" data-buttons="bold">' in earlier


# --- the look code, version 3 (Ruling 3926; plan task 2) ----------------------------------------

from theming.look_code import look_code, read_look_code  # noqa: E402

# The default look in round 52's code, round 61's and this round's.
LOOK1 = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
LOOK2 = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
LOOK3 = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
BOLD = {**DEFAULT, "card_style": "bold", "buttons": "bold"}
BOLD_CODE = "look3/1f6f5c/-/plain/standard/same/soft/bold/none/light/none/list/standard/auto/straight/bold"


def test_codes_are_written_as_look3_with_the_buttons_last():
    assert look_code(DEFAULT) == LOOK3
    assert look_code(BOLD) == BOLD_CODE
    for style in ("filled", *STYLES):
        assert look_code({**DEFAULT, "buttons": style}).endswith(f"/auto/straight/{style}")


def test_an_unknown_style_has_no_code():
    assert look_code({**DEFAULT, "buttons": "glossy"}) == ""


@pytest.mark.parametrize("look", [DEFAULT, BOLD, {**DEFAULT, "buttons": "tinted"},
                                  {**DEFAULT, "header": "colour", "edge": "wave", "buttons": "outlined"}])
def test_look3_round_trips(look):
    assert read_look_code(look_code(look)) == look


def test_a_look2_code_is_read_with_filled_buttons():
    assert read_look_code(LOOK2) == DEFAULT
    assert read_look_code(f"«{LOOK2.upper()}».") == DEFAULT
    assert list(read_look_code(LOOK2)) == list(LOOK)
    wavy = LOOK2.replace("/light/", "/colour/").replace("/straight", "/wave")
    assert read_look_code(wavy) == {**DEFAULT, "header": "colour", "edge": "wave"}
    assert look_code(read_look_code(LOOK2)) == LOOK3  # written again as look3


def test_a_look1_code_is_read_straight_and_filled():
    assert read_look_code(LOOK1) == DEFAULT
    assert look_code(read_look_code(LOOK1)) == LOOK3


@pytest.mark.parametrize("text", [
    LOOK1 + "/straight",  # look1 with fourteen values
    LOOK1.rsplit("/", 1)[0],  # look1 with twelve
    LOOK2 + "/filled",  # look2 with fifteen
    LOOK2.rsplit("/", 1)[0],  # look2 with thirteen
    LOOK3.rsplit("/", 1)[0],  # look3 with fourteen
    LOOK3 + "/bold",  # look3 with sixteen
    LOOK3.replace("look3/", "look4/"),  # a later version's
    LOOK2.replace("look2/", "look4/"),
    LOOK3.replace("/filled", "/glossy"),
    LOOK3.replace("/filled", "/"),
    LOOK3.replace("look3/", "look0/"),
])
def test_a_wrong_count_or_a_later_version_is_refused(text):
    with pytest.raises(ValueError):
        read_look_code(text)


def test_the_count_message_names_all_three_versions():
    with pytest.raises(ValueError, match="fifteen values, or fewer after look1/ and look2/"):
        read_look_code(LOOK3 + "/bold")


@pytest.mark.django_db
def test_a_preview_link_made_before_still_opens_filled(client):
    """Ruling 3926: its signed code is look2/ (or look1/)."""
    from theming.look_preview import COOKIE, make_token, read_token

    set_appearance(buttons="bold", card_style="bold")
    for code in (LOOK2, LOOK1):
        token = make_token(code)[0]
        assert read_token(token).look == DEFAULT
        client.cookies[COOKIE] = token
        html = client.get("/", **EN).content.decode()
        assert "look-preview-band" in html and "data-buttons" not in html


def test_the_script_writes_and_reads_look3():
    """look-code.js as look_code.py (Ruling 3926), within its new cap."""
    script = ROOT / "theming/static/theming/look-code.js"
    text = script.read_text(encoding="utf-8")
    assert '"look3/" + names' in text and '"look2/"' not in text
    assert script.stat().st_size <= 3900  # Ruling 3926 raised the cap (3800 before)
