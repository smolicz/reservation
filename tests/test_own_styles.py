"""Round 34: your own styles (Rulings 388-407; the builder check, §6, binds)."""
import hashlib
import importlib
import re
from datetime import datetime, timedelta, timezone as dt_timezone
from html import unescape
from io import StringIO
from pathlib import Path

import pytest
from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance, staff_client
from tests.test_earlier_looks import labels, row_buttons
from tests.test_look_thumb import picture
from tests.test_reach_the_club import CONTACT, give_a_cover
from theming import models as theming_models
from theming.admin import earlier_looks_for_row
from theming.forms import AppearanceForm
from theming.history import LOOK
from theming.models import Appearance, EarlierLook, SavedStyle, style_key
from theming.thumbs import look_thumb

pytestmark = pytest.mark.django_db
BASE = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
        "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
        "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
        "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}
NOW = datetime(2026, 12, 16, 6, 12, tzinfo=dt_timezone.utc)


@pytest.fixture(autouse=True)
def _english():
    with translation.override("en"):
        yield


@pytest.fixture(autouse=True)
def _appearance():
    """The one row the editor edits."""
    Appearance.load()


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
    # Round 41 adds the card style to the look in its own migration (0018), round 42 the motion (0019),
    # round 61 the edge (0025), round 84 the buttons (0032).
    round_32 = [name for name in LOOK if name not in ("card_style", "motion", "edge", "buttons", "heading_style")]
    assert [name for name, _field in operation.fields] == ["id", *round_32, "name", "name_key", "saved_at"]


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


# --- the form (Rulings 389-391, 398, 399, 403; plan task 2) ---------------------------------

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
    # Tick boxes in one group named by the label (Ruling 524).
    assert remove.widget.__class__.__name__ == "NamedBoxes"
    assert remove.widget.__class__.__mro__[1].__name__ == "CheckboxSelectMultiple"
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

YOURS = ("Your styles", {"fields": ["look_code", "apply_code", "save_style_as"]})
YOURS_WITH_TICKS = ("Your styles", {"fields": ["look_code", "apply_code", "save_style_as", "remove_styles",
                                                "plan_style", "plan_from", "plan_until"]})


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
    assert [name for name, _options in fieldsets] == [  # round 36: the first five sections; round 38 the notice
        "Your club", "Notice", "Colours", "Letters", "Shapes and header", "Home page",
        "Cover picture", "Contact", "Your styles"]


def test_viewers_see_neither_field_nor_a_style_name(client):
    make_styles("Summer", "Hidden name")
    viewer = staff_client(client, "view_appearance")
    fieldsets = fieldsets_of(viewer)
    assert fieldsets[-2:] == [CONTACT, ("Your styles", {"fields": ["look_code"]})]  # round 52 (Ruling 875)
    fields = [name for _title, options in fieldsets for name in options["fields"]]
    assert "save_style_as" not in fields and "remove_styles" not in fields
    html = editor(viewer)
    assert "Hidden name" not in html and "save_style_as" not in html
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


# --- the row (Rulings 392, 395, 400, 407; plan task 4) --------------------------------------

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "theming/templates/admin/theming/appearance/change_form.html"
# appearance-admin.js as it was before this round (commit e381daf): Ruling 400 leaves it alone.
# Round 38 sends the notice's text to the previews (Ruling 507), so the pin is that file now.
SCRIPT_SHA256 = "de536ed65a8d6248fed70680d7e517d7e6863bed1be990c3e6b034ef5ac05f35"  # re-pinned by Ruling 4960a (4370a, 4241, Rulings 3938, 3052a, 3052d, 3022, 2652, 2365, 2725, 2750b before)


def presets_section(html):
    return html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]


def style_row(html):
    """The buttons of the Your styles row."""
    section = presets_section(html)
    start = section.index('<h3 id="appearance-styles-heading">')
    end = section.index("Recently used") if "Recently used" in section else len(section)
    return re.findall(r"<button[^>]*>.*?</button>", section[start:end], re.S)


def test_no_row_without_styles(admin_client):
    html = editor(admin_client)
    assert "appearance-styles-heading" not in html
    assert "Ready-made styles" in html


def test_no_row_for_viewers(client):
    make_styles("Winter")  # not "Summer": round 38's notice help names a summer break
    html = editor(staff_client(client, "view_appearance"))
    assert "appearance-styles-heading" not in html and "Winter" not in html


def test_the_row_comes_after_the_ready_made_styles_and_before_recently_used(admin_client):
    make_styles("Summer")
    EarlierLook.objects.create(**{**BASE, "accent": "#a23b72"}, used_until=timezone.now())
    section = presets_section(editor(admin_client))
    ready_made = section.index("Ready-made styles")
    yours = section.index('<h3 id="appearance-styles-heading">Your styles</h3>')
    recently = section.index("Recently used")
    assert ready_made < section.rindex('data-header="colour">', 0, yours) < yours < recently
    assert ('<div class="appearance-preset-row" aria-labelledby="appearance-styles-heading" role="group">'
            in section[yours:recently])


def test_one_button_per_style_oldest_first_each_carrying_the_whole_look(admin_client):
    make_styles("Summer", accent="#e4572e", pattern="dots", layout="cards", text_size="larger",
                dark_mode="off", font="classic", heading_font="modern")
    make_styles("Winter")
    first, second = style_row(editor(admin_client))
    summer = {**BASE, "accent": "#e4572e", "pattern": "dots", "layout": "cards", "text_size": "larger",
              "dark_mode": "off", "font": "classic", "heading_font": "modern"}
    attributes = " ".join(f'data-{name}="{value}"' for name, value in summer.items())
    assert first.startswith(f'<button type="button" class="appearance-preset" {attributes}>')
    # The whole look's picture before the name, where the round dot was (round 69, Ruling 2524).
    assert picture(look_thumb(summer)) + '<span class="appearance-preset-label">Summer</span>' in first
    assert "--thumb-accent:#e4572e;" in first and "thumb-classic" not in first  # Modern headings
    assert "thumb-modern" in first
    # Fourteen since round 61's edge (Ruling 1725), fifteen since round 84's buttons (Ruling 3923.8),
    # sixteen since round 88's headings (Ruling 4342).
    assert first.count("data-") == 16 and "visually-hidden" not in first and "<small>" not in first
    assert '<span class="appearance-preset-label">Winter</span>' in second


def test_a_style_with_a_second_colour_shows_both_colours(admin_client):
    make_styles("Alpine-ish", accent="#1f4e8c", second_colour="#d52b1e")
    (button,) = style_row(editor(admin_client))
    assert 'data-second_colour="#d52b1e"' in button
    # Round 69: the club colour's bar and the second colour's dot (Ruling 2502).
    assert picture(look_thumb({**BASE, "accent": "#1f4e8c", "second_colour": "#d52b1e"})) in button
    assert "--thumb-accent:#1f4e8c;--thumb-second:#d52b1e;" in button
    assert '<span class="thumb-bar"></span><span class="thumb-dot"></span>' in button


def test_the_buttons_give_the_colours_and_heading_font_as_the_pages_show_them(admin_client):
    make_styles("Shouty")
    SavedStyle.objects.update(accent="#ABCDEF", second_colour="#E07A2E", heading_font="standard")
    (button,) = style_row(editor(admin_client))
    assert 'data-accent="#ABCDEF"' in button  # as stored: the script accepts six digits in any case
    assert 'data-second_colour="#e07a2e"' in button and 'data-heading_font="same"' in button
    # The picture too (round 69): drawn from the colours as the pages show them.
    assert picture(look_thumb({**BASE, "accent": "#abcdef", "second_colour": "#e07a2e"})) in button
    assert "--thumb-second:#e07a2e;" in button and "ABCDEF" not in button.split("<span", 1)[1]


def test_names_and_stored_values_are_escaped_or_left_out(admin_client):
    make_styles('<b>"&')
    SavedStyle.objects.update(accent="red;x", second_colour='"><i>', font="<u>")
    html = editor(admin_client)
    (button,) = style_row(html)
    assert '<span class="appearance-preset-label">&lt;b&gt;&quot;&amp;</span>' in button
    # Not a colour: the picture is the default colour's, as the pages show it (round 69,
    # Ruling 2522), with no second colour and the standard letters.
    assert picture(look_thumb(BASE)) in button
    assert 'data-accent="red;x"' in button and "background:red" not in html
    assert 'data-second_colour=""' in button  # not a colour: none, as the pages show it
    assert 'data-font="&lt;u&gt;"' in button
    assert "<b>" not in presets_section(html) and "<i>" not in html and "<u>" not in presets_section(html)


def test_a_value_this_version_does_not_offer_keeps_its_button(admin_client):
    make_styles("Old", pattern="stripes", font="comic")
    (button,) = style_row(editor(admin_client))
    assert 'data-pattern="stripes"' in button and 'data-font="comic"' in button


def test_the_script_is_byte_for_byte_as_before_this_round():
    script = (ROOT / "theming/static/theming/appearance-admin.js").read_bytes()
    assert len(script) == 17556 and hashlib.sha256(script).hexdigest() == SCRIPT_SHA256  # Ruling 4960a (4370a, 4241, Rulings 3938, 3052a, 3052d, 3022, 2652, 2365, 2725, 2750b before)
    # One handler serves every button in the section, the new row's too.
    assert b'presets.querySelectorAll("button[data-accent]")' in script


def test_a_long_name_may_wrap_and_a_button_never_overflows():
    template = TEMPLATE.read_text()
    assert ".appearance-preset-label{text-align:start;overflow-wrap:anywhere}" in template
    rule = re.search(r"\.appearance-preset\{([^}]*)\}", template).group(1)
    assert rule.endswith(";max-inline-size:100%")
    # The editor's own styles, not the members' stylesheet.
    assert "appearance-preset" not in (ROOT / "signups/static/signups/site.css").read_text()


# --- earlier looks named after a style (Rulings 393, 404; plan task 5) ----------------------

MODERN = {**BASE, "accent": "#a23b72", "font": "modern", "header": "colour"}  # no ready-made style


def earlier(*looks):
    """Earlier looks, newest first."""
    now = timezone.now()
    for hours, look in enumerate(looks):
        EarlierLook.objects.create(**look, used_until=now - timedelta(hours=hours))


def test_an_earlier_look_equal_to_a_style_carries_its_name_alone(admin_client):
    set_appearance(**MODERN)
    summer = {**BASE, "accent": "#e4572e", "pattern": "dots", "layout": "cards", "dark_mode": "off"}
    make_styles("Summer", **summer)
    earlier(summer, {**MODERN, "corners": "round"})
    # Pattern, layout and dark mode differ from the saved look, yet nothing follows the name: the
    # style sets them. The other names only its own difference (Ruling 4810, round 93).
    assert labels(admin_client) == ["Summer", "Round corners"]
    first, _second = row_buttons(editor(admin_client))
    assert '<span class="visually-hidden">, colour #E4572E</span>' in first  # as every earlier look
    for name, value in summer.items():
        assert f'data-{name}="{value}"' in first


def test_one_field_apart_is_not_the_style(admin_client):
    set_appearance(**MODERN)
    make_styles("Summer", **{**BASE, "accent": "#e4572e"})
    earlier({**BASE, "accent": "#e4572e", "text_size": "larger"})
    assert labels(admin_client) == ["Light header · Font: Standard · and 1 more setting"]  # Rulings 4810, 4863


def test_a_style_comes_before_a_ready_made_style_of_the_same_look(admin_client):
    set_appearance(**MODERN)
    make_styles("Our forest")  # BASE is Forest exactly
    earlier(BASE, {**BASE, "dark_mode": "off"})
    assert labels(admin_client) == ["Our forest", "Forest · Always light"]


def test_the_first_style_in_place_names_it(admin_client):
    set_appearance(**MODERN)
    make_styles("Older", "Newer", accent="#e4572e")
    earlier({**BASE, "accent": "#e4572e"})
    assert labels(admin_client) == ["Older"]


def test_the_look_is_compared_normalised(admin_client):
    set_appearance(**MODERN)
    make_styles("Shouty", font="classic")
    # Written outside save(): capitals, the second colour padded, the text font spelt out.
    SavedStyle.objects.update(accent="#E4572E", second_colour=" #D52B1E", heading_font="classic")
    earlier({**BASE, "accent": "#e4572e", "second_colour": "#d52b1e", "font": "classic"})
    EarlierLook.objects.update(accent="#E4572E")
    assert labels(admin_client) == ["Shouty"]


def test_an_earlier_look_without_a_valid_colour_is_not_compared(admin_client):
    set_appearance(**MODERN)
    make_styles("Odd")
    SavedStyle.objects.update(accent="red;x")
    earlier({**BASE, "accent": "red;x"})
    assert labels(admin_client) == ["Light header · Font: Standard"]  # Ruling 4810


def test_the_name_is_escaped_in_the_row(admin_client):
    set_appearance(**MODERN)
    make_styles('<b>"&', accent="#e4572e")
    earlier({**BASE, "accent": "#e4572e"})
    (button,) = row_buttons(editor(admin_client))
    assert '<span class="appearance-preset-label">&lt;b&gt;&quot;&amp;<span class="visually-hidden">' in button


def test_the_styles_are_read_once_per_page(admin_client):
    make_styles("Summer", "Winter", accent="#e4572e")
    earlier(*({**BASE, "accent": f"#00000{number}"} for number in range(6)))
    current = {**MODERN}
    with CaptureQueriesContext(connection) as queries:
        earlier_looks_for_row(current)
    assert sum('"theming_savedstyle"' in query["sql"] for query in queries.captured_queries) == 1
    styles = list(SavedStyle.objects.all())
    with CaptureQueriesContext(connection) as queries:
        rows = earlier_looks_for_row(current, styles)
    assert not any('"theming_savedstyle"' in query["sql"] for query in queries.captured_queries)
    assert len(rows) == 6
    # The page reads them once for the row and the earlier looks, once more for the tick boxes.
    with CaptureQueriesContext(connection) as queries:
        editor(admin_client)
    reads = [query["sql"] for query in queries.captured_queries if '"theming_savedstyle"."name"' in query["sql"]]
    assert len(reads) == 2, reads
