"""Round 88: headings with character (Rulings 4301-4310; the builder check, 4321-4352, binds;
the main session's 4360-4366; 4370a- in §4)."""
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
LABEL = "Headings"
HELP = "How page titles and session names look on the families' pages."  # Ruling 4348: pinned, full stop included
CHOICES = [("standard", "Standard"), ("large", "Large"), ("capitals", "Capitals")]
STYLES = ("large", "capitals")
# The default look, sixteen values (Ruling 4338).
DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}


# --- the field (Rulings 4301, 4336, 4339, 4340, 4348; plan task 1) -----------------------------

def test_the_field_is_a_choice_of_three_that_starts_standard():
    field = Appearance._meta.get_field("heading_style")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "standard" == Appearance.HeadingStyle.STANDARD
    assert Appearance.HeadingStyle.values == ["standard", "large", "capitals"]
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)


def test_the_words_have_the_rulings_msgids():
    """Ruling 4348: «Standard» is the existing msgid; «Large» and «Capitals» are new, each with a
    Translators comment; the label is round 86's «Headings»."""
    source = (ROOT / "theming/models.py").read_text(encoding="utf-8")
    block = source[source.index("class HeadingStyle"):source.index("class Layout")]
    assert 'STANDARD = "standard", _("Standard")' in block
    assert 'LARGE = "large", _("Large")' in block
    assert 'CAPITALS = "capitals", _("Capitals")' in block
    assert "# Translators: a style for the headings: larger and heavier." in block
    assert "# Translators: a style for the headings: capital letters." in block
    assert 'f"' not in block and "f'" not in block  # gettext in an f-string is lost to makemessages
    field = source[source.index("    heading_style = models.CharField("):]
    field = field[:field.index("\n    )\n")]
    assert '_("Headings")' in field and f'_("{HELP}")' in field and "# Translators:" in field


def test_the_field_follows_the_buttons_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("heading_style") == names.index("buttons") + 1


def test_the_heading_style_is_the_sixteenth_value_of_a_look():
    assert len(LOOK) == 16 and LOOK[-1] == "heading_style"
    assert LOOK[:15] == ("accent", "second_colour", "background", "font", "heading_font", "corners",
                         "card_style", "motion", "header", "pattern", "layout", "text_size", "dark_mode",
                         "edge", "buttons")


def test_the_stored_looks_keep_it_without_choices():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("heading_style")
        assert (field.max_length, field.choices, field.default) == (10, None, "standard"), model


def test_the_form_has_it_right_after_the_buttons():
    fields = AppearanceForm.Meta.fields
    assert fields.index("heading_style") == fields.index("buttons") + 1
    assert fields.index("month_overview") == fields.index("heading_style") + 1
    assert tuple(fields[:len(LOOK)]) == LOOK


def test_the_migration_adds_the_field_to_the_four_models():
    """Ruling 4340: the next free number after round 87's 0034_session_tint (Ruling 4364)."""
    migration = importlib.import_module("theming.migrations.0035_heading_style").Migration
    assert migration.dependencies == [("theming", "0034_session_tint")]
    operations = migration.operations
    assert [(type(op).__name__, op.model_name, op.name) for op in operations] == [
        ("AddField", "appearance", "heading_style"), ("AddField", "earlierlook", "heading_style"),
        ("AddField", "plannedlook", "heading_style"), ("AddField", "savedstyle", "heading_style")]
    appearance = operations[0].field
    assert (appearance.default, appearance.max_length) == ("standard", 10)
    assert (appearance.verbose_name, appearance.help_text) == (LABEL, HELP)
    assert appearance.choices == CHOICES
    for operation in operations[1:]:
        assert (operation.field.default, operation.field.max_length, operation.field.choices) == (
            "standard", 10, None)


@pytest.mark.django_db
def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_read_as_standard():
    """Ruling 4339: the appearance, the earlier looks, the saved styles and the plans saved before
    this round have standard headings."""
    old = migrate([("theming", "0034_session_tint")])
    try:
        today = timezone.localdate()
        old.get_model("theming", "Appearance").objects.create(pk=1, header="colour", buttons="bold")
        old.get_model("theming", "EarlierLook").objects.create(buttons="bold", used_until=timezone.now())
        old.get_model("theming", "SavedStyle").objects.create(name="Winter", name_key="winter")
        old.get_model("theming", "PlannedLook").objects.create(name="Winter", starts_on=today, ends_on=today)
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
    assert Appearance.objects.get().heading_style == "standard"
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert list(model.objects.values_list("heading_style", flat=True)) == ["standard"], model


@pytest.mark.django_db
def test_the_select_follows_the_font_for_headings_in_letters(admin_client):
    """Ruling 4342: font, heading font, headings, text size; the label and the help in the editor."""
    set_appearance()
    response = admin_client.get(CHANGE_URL, **EN)
    with translation.override("en"):
        sections = {str(name): list(options["fields"])
                    for name, options in response.context["adminform"].fieldsets}
    assert sections["Letters"] == ["font", "heading_font", "heading_style", "text_size"]
    html = response.content.decode()
    select = re.search(r'<select name="heading_style"[^>]*>(.*?)</select>', html, re.S).group(1)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select) == CHOICES
    assert '<label class="required" for="id_heading_style">Headings:</label>' in html
    assert HELP in html


@pytest.mark.django_db
def test_the_saved_style_and_earlier_look_buttons_carry_it(admin_client):
    """Ruling 4342: data-heading_style after data-buttons on a saved style's and an earlier look's
    button; the ready-made ones carry none, so pressing one leaves the headings alone (4341)."""
    set_appearance(**{**DEFAULT, "accent": "#a23b72", "header": "colour", "font": "modern"})
    SavedStyle.objects.create(name="Laut", **{**DEFAULT, "heading_style": "capitals"})
    EarlierLook.objects.create(**{**DEFAULT, "heading_style": "large"}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    start = html.index('id="appearance-presets"')
    section = html[start:html.index("</section>", start)]
    ready = section[:section.index('id="appearance-styles-heading"')]
    own = section[section.index('id="appearance-styles-heading"'):section.index('id="appearance-earlier-heading"')]
    earlier = section[section.index('id="appearance-earlier-heading"'):]
    assert ready.count('class="appearance-preset"') == 9 and "data-heading_style" not in ready
    assert 'data-buttons="filled" data-heading_style="capitals">' in own
    assert 'data-buttons="filled" data-heading_style="large">' in earlier


# --- the stored looks keep it (Ruling 4339) ------------------------------------------------------

@pytest.mark.django_db
def test_the_editor_saves_the_style_and_a_saved_style_keeps_it(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(heading_style="capitals", save_style_as="Loud"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().heading_style == "capitals"
    assert SavedStyle.objects.get().heading_style == "capitals"
    # The replaced look, with its standard headings, is an earlier look.
    assert list(EarlierLook.objects.values_list("heading_style", flat=True)) == ["standard"]


@pytest.mark.django_db
def test_the_editor_refuses_an_unknown_style(admin_client):
    set_appearance(heading_style="large")
    response = admin_client.post(CHANGE_URL, form_data(heading_style="shouting"), **EN)
    assert response.status_code == 200
    assert "heading_style" in response.context["adminform"].form.errors
    assert Appearance.objects.get().heading_style == "large"


@pytest.mark.django_db
def test_a_plan_copies_the_styles_headings():
    style = SavedStyle.objects.create(name="Loud", **{**DEFAULT, "heading_style": "capitals"})
    today = timezone.localdate()
    plan = make_plan(style, today, today + timedelta(days=2))
    assert PlannedLook.objects.get(pk=plan.pk).heading_style == "capitals"


@pytest.mark.django_db
def test_a_plan_wears_its_headings():
    from theming.theme import current_theme

    set_appearance(heading_style="large")
    style = SavedStyle.objects.create(name="Loud", **{**DEFAULT, "heading_style": "capitals"})
    today = timezone.localdate()
    make_plan(style, today, today + timedelta(days=2))
    assert current_theme().heading_style == "capitals"


@pytest.mark.django_db
def test_an_earlier_look_keeps_the_headings():
    record_earlier_look({**DEFAULT, "heading_style": "large"}, {**DEFAULT, "heading_style": "capitals"},
                        timezone.now())
    assert list(EarlierLook.objects.values_list("heading_style", flat=True)) == ["large"]


@pytest.mark.django_db
def test_an_unknown_stored_style_loads():
    """No choices on a stored look: a value a later version no longer offers still loads."""
    style = SavedStyle.objects.create(name="Odd", **{**DEFAULT, "heading_style": "shouting"})
    assert SavedStyle.objects.get(pk=style.pk).heading_style == "shouting"


# --- the look code, version 4 (Ruling 4338; plan task 1) ----------------------------------------

from theming.look_code import CHOICES as CHOICES_OF_THE_CODE  # noqa: E402
from theming.look_code import look_code, read_look_code  # noqa: E402

# The default look in round 52's code, round 61's, round 84's and this round's.
LOOK1 = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
LOOK2 = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
LOOK3 = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
LOOK4 = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"
LOUD = {**DEFAULT, "heading_style": "capitals", "buttons": "bold"}
LOUD_CODE = ("look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/bold/"
             "capitals")


def test_codes_are_written_as_look4_with_the_headings_last():
    assert look_code(DEFAULT) == LOOK4
    assert look_code(LOUD) == LOUD_CODE
    for style in ("standard", *STYLES):
        assert look_code({**DEFAULT, "heading_style": style}).endswith(f"/straight/filled/{style}")


def test_an_unknown_style_has_no_code():
    assert look_code({**DEFAULT, "heading_style": "shouting"}) == ""


@pytest.mark.parametrize("look", [DEFAULT, LOUD, {**DEFAULT, "heading_style": "large"},
                                  {**DEFAULT, "font": "classic", "heading_font": "rounded",
                                   "heading_style": "capitals"}])
def test_look4_round_trips(look):
    assert read_look_code(look_code(look)) == look


@pytest.mark.parametrize("old", [LOOK3, LOOK2, LOOK1])
def test_an_older_code_is_read_with_standard_headings(old):
    assert read_look_code(old) == DEFAULT
    assert read_look_code(f"«{old.upper()}».") == DEFAULT
    assert list(read_look_code(old)) == list(LOOK)
    assert look_code(read_look_code(old)) == LOOK4  # written again as look4


def test_a_look3_codes_buttons_stay_its_own():
    bold = LOOK3.replace("/filled", "/bold")
    assert read_look_code(bold) == {**DEFAULT, "buttons": "bold"}


@pytest.mark.parametrize("text", [
    LOOK3 + "/standard",  # look3 with sixteen
    LOOK3.rsplit("/", 1)[0],  # look3 with fourteen
    LOOK4.rsplit("/", 1)[0],  # look4 with fifteen
    LOOK4 + "/large",  # look4 with seventeen
    LOOK4.replace("look4/", "look5/"),  # a later version's
    LOOK3.replace("look3/", "look5/"),
    LOOK4.replace("/filled/standard", "/filled/shouting"),
    LOOK4.replace("/filled/standard", "/filled/"),
    LOOK4.replace("/filled/standard", "/filled/larger"),  # the text size's word
    LOOK4.replace("look4/", "look0/"),
])
def test_a_wrong_count_or_a_later_version_is_refused(text):
    with pytest.raises(ValueError):
        read_look_code(text)


def test_the_count_message_names_all_four_versions():
    with pytest.raises(ValueError, match="sixteen values, or fewer after look1/, look2/ and look3/"):
        read_look_code(LOOK4 + "/large")


@pytest.mark.django_db
def test_a_preview_link_made_before_still_opens_standard(client):
    """Ruling 4338: its signed code is look3/ (or look2/, look1/)."""
    from theming.look_preview import COOKIE, make_token, read_token

    set_appearance(heading_style="capitals")
    for code in (LOOK3, LOOK2, LOOK1):
        token = make_token(code)[0]
        assert read_token(token).look == DEFAULT
        client.cookies[COOKIE] = token
        html = client.get("/", **EN).content.decode()
        assert "look-preview-band" in html and "data-headings" not in html


SCRIPT = ROOT / "theming/static/theming/look-code.js"


def test_the_script_writes_and_reads_look4():
    """look-code.js as look_code.py (Ruling 4338), within its cap of 3900, which stays."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert '"look4/" + names' in text and '"look3/"' not in text
    assert "/^look([1234])$/" in text
    assert 'if (v < 4) parts.push("standard");' in text
    assert SCRIPT.stat().st_size <= 3900


from tests.test_look_code import needs_node  # noqa: E402


@needs_node
def test_the_script_reads_every_version_as_the_server_does():
    import json
    import subprocess

    names = list(LOOK)
    has = {name: list(choices) for name, choices in CHOICES_OF_THE_CODE.items()}
    program = (
        f"const {{ make, parse }} = require({json.dumps(str(SCRIPT))});"
        f"const names = {json.dumps(names)}, has = {json.dumps(has)};"
        "const ok = (n, v) => has[n].includes(v);"
        f"const codes = {json.dumps([LOOK1, LOOK2, LOOK3, LOOK4, LOUD_CODE, LOOK4.replace('look4/', 'look5/'), LOOK3 + '/standard'])};"
        "const read = codes.map((c) => parse(names, c, ok));"
        f"const look = {json.dumps(LOUD)};"
        "process.stdout.write(JSON.stringify({read, made: make(names, (n) => look[n])}));"
    )
    out = subprocess.run(["node", "-e", program], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout)
    assert found["read"][:4] == [DEFAULT] * 4
    assert found["read"][4] == LOUD
    assert found["read"][5:] == [None, None]
    assert found["made"] == LOUD_CODE
