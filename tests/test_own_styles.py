"""Round 34: your own styles (Rulings 388-407; the builder check, §6, binds)."""
import importlib
from datetime import datetime, timedelta, timezone as dt_timezone
from io import StringIO

import pytest
from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.utils import timezone, translation

from theming import models as theming_models
from theming.history import LOOK
from theming.models import EarlierLook, SavedStyle, style_key

pytestmark = pytest.mark.django_db
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "header": "light", "pattern": "none",
        "layout": "list", "text_size": "standard", "dark_mode": "auto"}
NOW = datetime(2026, 12, 16, 6, 12, tzinfo=dt_timezone.utc)


@pytest.fixture(autouse=True)
def _english():
    with translation.override("en"):
        yield


@pytest.fixture(autouse=True)
def _appearance():
    """The one row the editor edits."""
    theming_models.Appearance.load()


def look_of(row) -> dict:
    return {name: getattr(row, name) for name in LOOK}


def names() -> list[str]:
    return list(SavedStyle.objects.values_list("name", flat=True))


# --- the model (Rulings 388, 402, 405; plan task 1) ------------------------------------------

def test_the_key_is_the_name_collapsed_and_case_folded():
    assert style_key("  Christmas \t  Market ") == "christmas market"
    assert style_key("SUMMER") == style_key("summer") == "summer"
    # Case-folding can lengthen a name (Ruling 402): these two are one style.
    assert style_key("Straße") == style_key("STRASSE") == "strasse"


def test_saving_sets_the_key_from_the_name():
    style = SavedStyle.objects.create(name="Summer  Look", **BASE)
    assert style.name_key == "summer look"
    style.name = "Winter"
    style.save()
    assert SavedStyle.objects.get().name_key == "winter"


def test_the_key_is_unique():
    SavedStyle.objects.create(name="Summer", **BASE)
    with pytest.raises(IntegrityError), transaction.atomic():
        SavedStyle.objects.create(name="SUMMER", **BASE)


def test_the_fields():
    name, key = SavedStyle._meta.get_field("name"), SavedStyle._meta.get_field("name_key")
    assert (name.max_length, name.blank) == (40, False)
    assert (key.max_length, key.unique, key.editable) == (120, True, False)
    saved_at = SavedStyle._meta.get_field("saved_at")
    assert saved_at.auto_now_add and not saved_at.auto_now


def test_the_look_fields_are_those_of_an_earlier_look_without_choices():
    for field in LOOK:
        mine, theirs = SavedStyle._meta.get_field(field), EarlierLook._meta.get_field(field)
        assert type(mine) is type(theirs), field
        assert (mine.max_length, mine.default, mine.blank) == (theirs.max_length, theirs.default, theirs.blank), field
        assert not mine.choices, field


def test_the_defaults_are_the_default_look():
    assert look_of(SavedStyle.objects.create(name="Plain")) == BASE


def test_a_value_a_later_version_drops_still_loads():
    SavedStyle.objects.create(name="Old", **{**BASE, "font": "comic", "pattern": "stripes"})
    assert (SavedStyle.objects.get().font, SavedStyle.objects.get().pattern) == ("comic", "stripes")


def test_the_order_is_oldest_first(monkeypatch):
    for minutes, name in ((0, "First"), (5, "Second"), (2, "Between")):
        monkeypatch.setattr(timezone, "now", lambda minutes=minutes: NOW + timedelta(minutes=minutes))
        SavedStyle.objects.create(name=name)
    assert names() == ["First", "Between", "Second"]


def test_equal_times_go_by_id():
    assert SavedStyle._meta.ordering == ["saved_at", "id"]
    for pk in (9, 3, 5):
        SavedStyle.objects.create(pk=pk, name=f"Style {pk}")
    SavedStyle.objects.update(saved_at=NOW)
    assert names() == ["Style 3", "Style 5", "Style 9"]


def test_saving_normalises_the_look():
    style = SavedStyle.objects.create(
        name="Loud", **{**BASE, "accent": "#ABC", "second_colour": " #E07A2E ",
                        "font": "classic", "heading_font": "classic"})
    style.refresh_from_db()
    assert (style.accent, style.second_colour, style.heading_font) == ("#aabbcc", "#e07a2e", "same")
    assert SavedStyle.objects.create(name="Blank", second_colour="  ").second_colour == ""


def test_a_value_that_is_not_a_colour_is_kept_as_it_is():
    style = SavedStyle.objects.create(name="Odd", **{**BASE, "accent": "red;x", "second_colour": "nope"})
    style.refresh_from_db()
    assert (style.accent, style.second_colour) == ("red;x", "nope")


def test_an_earlier_look_and_a_style_share_one_helper(monkeypatch):
    # Ruling 399: one helper normalises both, not a fourth copy.
    seen = []
    real = theming_models.normalise_look

    def spy(values):
        seen.append(dict(values))
        return real(values)

    monkeypatch.setattr(theming_models, "normalise_look", spy)
    SavedStyle.objects.create(name="Mine", **{**BASE, "accent": "#ABCDEF"})
    EarlierLook.objects.create(**{**BASE, "accent": "#ABCDEF"}, used_until=NOW)
    assert [values["accent"] for values in seen] == ["#ABCDEF", "#ABCDEF"]
    assert EarlierLook.objects.get().accent == SavedStyle.objects.get().accent == "#abcdef"
    # The earlier look keeps a blank second colour as none, as the history does.
    assert EarlierLook.objects.create(**{**BASE, "second_colour": "  "}, used_until=NOW).second_colour == ""


def test_the_style_is_named_by_its_name():
    assert str(SavedStyle(name="Christmas market")) == "Christmas market"


def test_the_model_is_not_in_the_admin():
    assert SavedStyle not in admin.site._registry


def test_the_migration_follows_round_32():
    migration = importlib.import_module("theming.migrations.0015_savedstyle").Migration
    assert migration.dependencies == [("theming", "0014_contact")]
    (operation,) = migration.operations
    assert operation.name == "SavedStyle"
    assert [name for name, _field in operation.fields] == ["id", *LOOK, "name", "name_key", "saved_at"]


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


# --- the form (Rulings 389-391, 398, 399, 403; plan task 2) ---------------------------------

from tests.test_appearance_admin import form_data  # noqa: E402
from theming.forms import AppearanceForm  # noqa: E402
from theming.models import Appearance  # noqa: E402

SIX = ["Summer", "Winter", "Spring", "Autumn", "Christmas market", "Sports day"]
FULL = "You already have six styles. Remove one to save another."
HELP = ("Give it a name, such as “Summer” or “Christmas market”. It is saved with the look when "
        "you save this page and appears under “Your styles” at the top. Saving a name you "
        "already used replaces that style. Up to six.")


def make_styles(*style_names, **look):
    """Saved styles in this order, a minute apart, a day ago."""
    start = timezone.now() - timedelta(days=1)
    for minutes, name in enumerate(style_names):
        style = SavedStyle.objects.create(name=name, **{**BASE, **look})
        SavedStyle.objects.filter(pk=style.pk).update(saved_at=start + timedelta(minutes=minutes))


def pks(*style_names):
    return [str(SavedStyle.objects.get(name=name).pk) for name in style_names]


def bound(**changes):
    return AppearanceForm(data=form_data(**changes), instance=Appearance.load())


def submit(**changes):
    """Validate and save the form as the admin does, then save the styles."""
    form = bound(**changes)
    assert form.is_valid(), form.errors
    appearance = form.save()
    return form.save_styles(appearance)


def style_errors(**changes):
    form = bound(**changes)
    assert not form.is_valid()
    return form.errors.get("save_style_as", [])


def test_the_two_fields_are_declared_with_their_labels_and_help():
    form = AppearanceForm()
    name, remove = form.fields["save_style_as"], form.fields["remove_styles"]
    assert (str(name.label), str(name.help_text), name.required) == ("Save this look as a style", HELP, False)
    assert (str(remove.label), remove.required) == ("Remove styles", False)
    assert remove.widget.__class__.__name__ == "CheckboxSelectMultiple"
    assert "save_style_as" not in AppearanceForm.Meta.fields  # not part of the appearance


def test_the_tick_boxes_are_the_styles_of_the_moment_by_name():
    form = AppearanceForm()
    assert list(form.fields["remove_styles"].choices) == []
    make_styles("Summer", "<b>Winter</b>")
    choices = [(str(value), label) for value, label in AppearanceForm().fields["remove_styles"].choices]
    assert choices == list(zip(pks("Summer", "<b>Winter</b>"), ["Summer", "<b>Winter</b>"]))


def test_a_new_name_stores_the_look_as_saved():
    saved = submit(accent="#ABC", second_colour="E07A2E", font="classic", heading_font="classic",
                   pattern="dots", layout="cards", text_size="larger", dark_mode="off",
                   save_style_as="  Summer   look ")
    assert saved == ("Summer look", [])
    style = SavedStyle.objects.get()
    assert (style.name, style.name_key) == ("Summer look", "summer look")
    assert look_of(style) == {**BASE, "accent": "#aabbcc", "second_colour": "#e07a2e", "font": "classic",
                              "heading_font": "same", "pattern": "dots", "layout": "cards",
                              "text_size": "larger", "dark_mode": "off"}
    assert look_of(style) == look_of(Appearance.objects.get())


def test_the_same_name_in_other_capitals_replaces_it_in_its_place():
    make_styles("Summer", "Winter")
    before = SavedStyle.objects.get(name="Summer")
    submit(accent="#a23b72", save_style_as="SUMMER")
    assert names() == ["SUMMER", "Winter"]
    style = SavedStyle.objects.get(name="SUMMER")
    assert (style.pk, style.saved_at) == (before.pk, before.saved_at)
    assert style.accent == "#a23b72"
    assert SavedStyle.objects.count() == 2


@pytest.mark.parametrize("blank", ["", "   ", "\t \n"])
def test_a_blank_name_saves_no_style_and_raises_no_error(blank):
    assert submit(save_style_as=blank) == ("", [])
    assert SavedStyle.objects.count() == 0


def test_inner_spaces_are_collapsed_before_the_length_is_checked():
    collapses_to_40 = "a" * 20 + "     " + "b" * 19
    assert len(collapses_to_40) == 44 and len(" ".join(collapses_to_40.split())) == 40
    assert submit(save_style_as=collapses_to_40)[0] == "a" * 20 + " " + "b" * 19
    assert style_errors(save_style_as="c" * 41) == [
        "Ensure this value has at most 40 characters (it has 41)."]
    assert SavedStyle.objects.count() == 1


def test_a_seventh_new_name_is_refused_on_the_field():
    make_styles(*SIX)
    assert style_errors(save_style_as="Seventh") == [FULL]
    assert names() == SIX


def test_replacing_a_name_is_allowed_with_six():
    make_styles(*SIX)
    submit(accent="#445566", save_style_as="  christmas  MARKET ")
    assert names() == [*SIX[:4], "christmas MARKET", SIX[5]]


def test_removing_and_saving_in_one_submit_counts_the_removal_first():
    make_styles(*SIX)
    assert submit(remove_styles=pks("Winter"), save_style_as="Seventh") == ("Seventh", ["Winter"])
    assert names() == [name for name in SIX if name != "Winter"] + ["Seventh"]


def test_ticking_a_style_and_typing_its_name_saves_it_anew_in_last_place():
    make_styles("Summer", "Winter", "Spring")
    submit(accent="#445566", remove_styles=pks("Summer"), save_style_as="summer")
    assert names() == ["Winter", "Spring", "summer"]
    assert SavedStyle.objects.get(name="summer").accent == "#445566"


def test_tick_and_retype_counts_as_new_but_the_removal_makes_room():
    make_styles(*SIX)
    submit(remove_styles=pks("Summer"), save_style_as="Summer")
    assert names() == [*SIX[1:], "Summer"]


def test_removing_alone():
    make_styles("Summer", "Winter", "Spring")
    assert submit(remove_styles=pks("Summer", "Spring")) == ("", ["Summer", "Spring"])
    assert names() == ["Winter"]


def test_removing_never_changes_the_look():
    make_styles("Loud", accent="#cc00ff", font="classic")
    submit(remove_styles=pks("Loud"))
    assert look_of(Appearance.objects.get()) == BASE


def test_a_refused_form_saves_and_removes_nothing():
    make_styles(*SIX)
    form = bound(remove_styles=pks("Summer"), save_style_as="New", accent="nonsense")
    assert not form.is_valid() and "accent" in form.errors
    assert names() == SIX


# --- the admin (Rulings 394, 401, 405, 406; plan task 3) ------------------------------------

import re  # noqa: E402
from html import unescape  # noqa: E402

from tests.test_appearance_admin import CHANGE_URL, EN, set_appearance, staff_client  # noqa: E402
from tests.test_reach_the_club import CONTACT, give_a_cover  # noqa: E402

YOURS = ("Your styles", {"fields": ["save_style_as"]})
YOURS_WITH_TICKS = ("Your styles", {"fields": ["save_style_as", "remove_styles"]})


def fieldsets_of(client):
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return [(str(name) if name else None, options) for name, options in response.context["adminform"].fieldsets]


def editor(client):
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def saved_messages(response):
    return [unescape(text) for text in re.findall(r'<li class="success">(.*?)</li>', response.content.decode())]


def test_the_section_comes_last_for_editors_with_the_name_alone(admin_client):
    fieldsets = fieldsets_of(admin_client)
    assert fieldsets[-2:] == [CONTACT, YOURS]


def test_the_tick_boxes_come_once_there_is_a_style(admin_client):
    make_styles("Summer")
    assert fieldsets_of(admin_client)[-1] == YOURS_WITH_TICKS
    give_a_cover()
    fieldsets = fieldsets_of(admin_client)
    assert [name for name, _options in fieldsets] == [None, "Cover picture", "Contact", "Your styles"]


def test_viewers_see_neither_field_nor_a_style_name(client):
    make_styles("Summer", "Hidden name")
    viewer = staff_client(client, "view_appearance")
    fieldsets = fieldsets_of(viewer)
    assert fieldsets[-1] == CONTACT
    fields = [name for _title, options in fieldsets for name in options["fields"]]
    assert "save_style_as" not in fields and "remove_styles" not in fields
    html = editor(viewer)
    assert "Your styles" not in html and "Hidden name" not in html and "save_style_as" not in html
    assert viewer.post(CHANGE_URL, form_data(save_style_as="Mine")).status_code == 403
    assert names() == ["Summer", "Hidden name"]


def test_the_editor_shows_the_field_its_help_and_a_tick_box_per_style(admin_client):
    make_styles("Summer", '<b>"&')
    html = editor(admin_client)
    assert re.search(r"<h2[^>]*>Your styles</h2>", html)
    assert re.search(r'<label[^>]*for="id_save_style_as"[^>]*>Save this look as a style:</label>', html)
    found = re.search(r'<div class="help" id="id_save_style_as_helptext">\s*<div>(.*?)</div>', html, re.S)
    assert unescape(found.group(1)) == HELP
    boxes = re.findall(r'<input type="checkbox" name="remove_styles" value="(\d+)"[^>]*>\s*([^<]*)</label>',
                       html)
    assert boxes == list(zip(pks("Summer", '<b>"&'), ["Summer", "&lt;b&gt;&quot;&amp;"]))
    assert '<b>"&' not in html


def test_saving_a_style_through_the_editor(admin_client):
    Appearance.load()
    response = admin_client.post(
        CHANGE_URL, form_data(accent="#ABC", font="modern", heading_font="modern",
                              save_style_as="  Summer   look ", _continue="1"), follow=True, **EN)
    assert response.status_code == 200
    style = SavedStyle.objects.get()
    assert style.name == "Summer look"
    assert look_of(style) == {**BASE, "accent": "#aabbcc", "font": "modern"}
    assert "Style “Summer look” saved." in saved_messages(response)
    # The field is empty again (Ruling 389).
    box = re.search(r'<input type="text" name="save_style_as"[^>]*>', response.content.decode()).group(0)
    assert "value=" not in box


def test_one_message_per_style_removed_and_saved(admin_client):
    make_styles("Summer", "Winter", '<b>"&')
    response = admin_client.post(
        CHANGE_URL, form_data(remove_styles=pks("Winter", '<b>"&'), save_style_as="Summer"),
        follow=True, **EN)
    found = saved_messages(response)
    assert found[:3] == ["Style “Winter” removed.", 'Style “<b>"&” removed.', "Style “Summer” saved."]
    assert "&lt;b&gt;&quot;&amp;" in response.content.decode()
    assert names() == ["Summer"]


def test_no_style_message_without_a_style(admin_client):
    response = admin_client.post(CHANGE_URL, form_data(save_style_as="   "), follow=True, **EN)
    assert not any(text.startswith("Style ") for text in saved_messages(response))
    assert SavedStyle.objects.count() == 0


def test_the_limit_message_shows_on_the_field(admin_client):
    make_styles(*SIX)
    response = admin_client.post(CHANGE_URL, form_data(accent="#445566", save_style_as="Seventh"), **EN)
    assert response.status_code == 200
    html = response.content.decode()
    assert html.count(FULL) == 1
    assert re.search(r'<ul class="errorlist"[^>]*id="id_save_style_as_error"[^>]*>\s*<li>' + re.escape(FULL), html)
    assert Appearance.objects.get().accent == "#1f6f5c" and names() == SIX


def test_a_style_alone_is_not_a_change_of_look(admin_client):
    Appearance.load()
    admin_client.post(CHANGE_URL, form_data(save_style_as="Summer"))
    admin_client.post(CHANGE_URL, form_data(remove_styles=pks("Summer")))
    assert SavedStyle.objects.count() == 0
    assert EarlierLook.objects.count() == 0


def test_saving_a_style_with_a_new_look_records_the_old_look_once(admin_client):
    Appearance.load()
    admin_client.post(CHANGE_URL, form_data(accent="#a23b72", save_style_as="Berryish"))
    assert list(EarlierLook.objects.values_list("accent", flat=True)) == ["#1f6f5c"]
    assert SavedStyle.objects.get().accent == "#a23b72"


def test_a_style_does_not_count_for_the_first_steps(admin_client):
    make_styles("Loud", accent="#cc00ff")
    html = admin_client.get("/admin/", **EN).content.decode()
    assert re.search(r"(\d+) of (\d+) done", html).groups() == ("0", "3")


def test_the_page_gets_the_styles_in_order(admin_client):
    make_styles("Summer", "Winter")
    response = admin_client.get(CHANGE_URL, **EN)
    assert [style["name"] for style in response.context["saved_styles"]] == ["Summer", "Winter"]
