"""Round 52: a look to pass on (Rulings 860-879; §4 binds)."""
import pytest

from theming.look_code import look_code, read_look_code
from theming.models import LOOK, Appearance, normalise_look

DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto", "edge": "straight", "buttons": "filled", "heading_style": "standard"}
# Re-pinned by Ruling 1726 (round 61): look2/, the edge last; by Ruling 3926 (round 84): look3/, the buttons last;
# by Ruling 4338 (round 88): look4/, the headings' style last.
DEFAULT_CODE = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"
# The same look as round 52 wrote it: read with the straight edge (Ruling 1708), filled buttons and
# standard headings.
LOOK1_CODE = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
# The same look as round 61 wrote it: read with filled buttons (Ruling 3926) and standard headings.
LOOK2_CODE = "look2/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
# The same look as round 84 wrote it: read with standard headings (Ruling 4338).
LOOK3_CODE = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
# Every value other than the default's.
OTHER = {"accent": "#e4572e", "second_colour": "#2e86ab", "background": "tinted", "font": "classic",
         "heading_font": "modern", "corners": "round", "card_style": "bold", "motion": "rise",
         "header": "colour", "pattern": "confetti", "layout": "cards", "text_size": "larger",
         "dark_mode": "on", "edge": "wave", "buttons": "bold", "heading_style": "capitals"}
OTHER_CODE = ("look4/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on/wave/bold/"
              "capitals")


# --- the code (Rulings 860, 862, 872; plan task 1) ---------------------------------------------

def test_the_default_look_is_the_spec_example():
    assert look_code(DEFAULT) == DEFAULT_CODE
    assert look_code({name: getattr(Appearance(), name) for name in LOOK}) == DEFAULT_CODE


def test_a_look_with_every_other_value():
    assert look_code(OTHER) == OTHER_CODE


@pytest.mark.parametrize("look", [DEFAULT, OTHER])
def test_the_round_trip(look):
    assert read_look_code(look_code(look)) == normalise_look(look)


@pytest.mark.parametrize("name", [name for name in LOOK if name not in ("accent", "second_colour")])
def test_the_round_trip_for_every_choice(name):
    """Each value the editor offers, one field at a time, with the others at the default."""
    for value in Appearance._meta.get_field(name).choices:
        look = {**DEFAULT, name: value[0]}
        assert read_look_code(look_code(look)) == normalise_look(look)


def test_the_colours_are_written_lower_case_without_the_hash():
    code = look_code({**DEFAULT, "accent": "#ABCDEF", "second_colour": " #F2B705 "})
    assert code.startswith("look4/abcdef/f2b705/")


def test_a_three_digit_colour_is_written_with_six():
    """normalise_look first: a stored #abc is the colour #aabbcc."""
    assert look_code({**DEFAULT, "accent": "#abc"}).startswith("look4/aabbcc/-/")


def test_the_heading_font_equal_to_the_text_font_is_written_same():
    code = look_code({**DEFAULT, "font": "classic", "heading_font": "classic"})
    assert code.split("/")[4:6] == ["classic", "same"]


def test_the_values_are_the_stored_ones_in_every_language():
    from django.utils import translation

    with translation.override("de"):
        assert look_code(OTHER) == OTHER_CODE


@pytest.mark.parametrize("change", [
    {"pattern": "stripes"},  # test_own_styles builds such a row
    {"accent": "red;x"},
    {"accent": ""},
    {"second_colour": "red"},
    {"font": "comic"},
    {"heading_font": "comic"},
    {"dark_mode": ""},
    {"edge": "zigzag"},
    {"buttons": "glossy"},
    {"heading_style": "shouting"},
])
def test_a_look_this_version_cannot_write_has_no_code(change):
    """Ruling 872: a code its own reader would refuse is never shown."""
    assert look_code({**DEFAULT, **change}) == ""


@pytest.mark.django_db
def test_a_stored_row_with_an_unknown_pattern_has_no_code():
    from theming.models import SavedStyle

    style = SavedStyle.objects.create(name="Odd", **{**DEFAULT, "pattern": "stripes"})
    assert look_code({name: getattr(style, name) for name in LOOK}) == ""


# --- reading a code (Rulings 861, 872, 873) ---------------------------------------------------

ACCEPTED = [
    DEFAULT_CODE,
    f"  {DEFAULT_CODE}  ",
    DEFAULT_CODE.replace("/", " / "),
    DEFAULT_CODE.replace("/", "/\n"),  # a mail program's line breaks
    DEFAULT_CODE[:40] + "\r\n\t" + DEFAULT_CODE[40:],
    f'"{DEFAULT_CODE}"',
    f"'{DEFAULT_CODE}'",
    f"«{DEFAULT_CODE}»",
    f"“{DEFAULT_CODE}”",
    f"‘{DEFAULT_CODE}’",
    f"„{DEFAULT_CODE}“",
    f"‚{DEFAULT_CODE}‘",
    DEFAULT_CODE.upper(),
    DEFAULT_CODE.replace("1f6f5c", "#1F6F5C"),
    f"{DEFAULT_CODE}.",
    f"{DEFAULT_CODE},",
    f"{DEFAULT_CODE};",
    f"«{DEFAULT_CODE}».",
    "\ufeff" + DEFAULT_CODE.replace("/", "/\u200b"),  # a messenger's invisible characters
    DEFAULT_CODE.replace("/", "/\u00a0"),
    LOOK1_CODE,  # round 52's code, with the straight edge (Ruling 1708) and filled buttons
    f"«{LOOK1_CODE.upper()}».",
    LOOK2_CODE,  # round 61's code, with filled buttons (Ruling 3926)
    f"«{LOOK2_CODE.upper()}».",
    LOOK3_CODE,  # round 84's code, with standard headings (Ruling 4338)
    f"«{LOOK3_CODE.upper()}».",
]


@pytest.mark.parametrize("text", ACCEPTED)
def test_each_accepted_wrapping(text):
    assert read_look_code(text) == DEFAULT


def test_a_hash_before_the_second_colour_too():
    code = OTHER_CODE.replace("/e4572e/2e86ab/", "/#e4572e/#2E86AB/")
    assert read_look_code(code) == OTHER


def test_the_colours_come_back_with_their_hash():
    look = read_look_code(OTHER_CODE)
    assert (look["accent"], look["second_colour"]) == ("#e4572e", "#2e86ab")
    assert list(look) == list(LOOK)


def test_a_hand_written_heading_font_equal_to_the_text_font_reads_as_same():
    code = DEFAULT_CODE.replace("/standard/same/", "/classic/classic/")
    look = read_look_code(code)
    assert (look["font"], look["heading_font"]) == ("classic", "same")


FIFTEEN = DEFAULT_CODE.rsplit("/", 1)[0]


REFUSED = [
    "",
    "   ",
    DEFAULT_CODE.removeprefix("look4/"),  # no prefix
    DEFAULT_CODE.replace("look4/", "look5/"),  # a later version's (Rulings 1726, 3926, 4338)
    DEFAULT_CODE.replace("look4/", "look/"),
    DEFAULT_CODE.replace("look4/", "look4"),
    FIFTEEN,  # fifteen values after look4/
    DEFAULT_CODE + "/auto",  # seventeen values
    LOOK3_CODE + "/standard",  # sixteen values after look3/
    LOOK3_CODE.rsplit("/", 1)[0],  # fourteen values after look3/
    LOOK2_CODE + "/filled",  # fifteen values after look2/
    LOOK2_CODE.rsplit("/", 1)[0],  # thirteen values after look2/
    LOOK1_CODE + "/straight",  # fourteen values after look1/
    LOOK1_CODE.rsplit("/", 1)[0],  # twelve values after look1/
    DEFAULT_CODE.replace("/straight/", "/zigzag/"),  # an edge this version does not offer
    DEFAULT_CODE.replace("/filled", "/glossy"),  # a button style this version does not offer
    DEFAULT_CODE.replace("/filled/standard", "/filled/shouting"),  # a headings' style it does not offer
    DEFAULT_CODE + "/",
    DEFAULT_CODE.replace("1f6f5c", "abc"),  # three digits: normalize_hex's, not a code's
    DEFAULT_CODE.replace("1f6f5c", "1f6f5"),
    DEFAULT_CODE.replace("1f6f5c", "1f6f5cc"),
    DEFAULT_CODE.replace("1f6f5c", "zzzzzz"),
    DEFAULT_CODE.replace("1f6f5c", "##1f6f5c"),
    DEFAULT_CODE.replace("1f6f5c", "-"),  # no club colour
    DEFAULT_CODE.replace("1f6f5c", ""),
    DEFAULT_CODE.replace("/-/", "//"),
    DEFAULT_CODE.replace("/-/", "/red/"),
    DEFAULT_CODE.replace("/none/list/", "/stripes/list/"),  # a choice this version does not offer
    DEFAULT_CODE.replace("/plain/", "/Tinted-ish/"),
    DEFAULT_CODE.replace("/standard/same/", "/standard/comic/"),
    DEFAULT_CODE.replace("/auto", "/sometimes"),
    DEFAULT_CODE.replace("/plain/", "/Plain background/"),  # a label is not a value
    "look1/" + "/".join(["-"] * 13),
    "look2/" + "/".join(["-"] * 14),
    "look3/" + "/".join(["-"] * 15),
    "look4/" + "/".join(["-"] * 16),
    "https://example.org/look1/1f6f5c",
    "https://example.org/look2/1f6f5c",
    "https://example.org/look3/1f6f5c",
    "https://example.org/look4/1f6f5c",
]


@pytest.mark.parametrize("text", REFUSED)
def test_each_refusal(text):
    with pytest.raises(ValueError):
        read_look_code(text)


def test_a_refusal_never_leaks_the_text():
    """Not a message for people: the form says the one sentence (Ruling 861)."""
    with pytest.raises(ValueError) as caught:
        read_look_code("<script>")
    assert "<script>" not in str(caught.value)


def test_the_choices_are_the_models():
    """Ruling 862: one list of values, the model's; a new choice is read and written at once."""
    from theming import look_code as module

    for name in LOOK:
        if name in ("accent", "second_colour"):
            continue
        assert list(module.CHOICES[name]) == [value for value, _label in Appearance._meta.get_field(name).choices]


# --- the editor (Rulings 863, 866-868, 875-877; plan task 2) -----------------------------------

import re  # noqa: E402
from html import unescape  # noqa: E402
from html.parser import HTMLParser  # noqa: E402

from django.contrib.admin.models import LogEntry  # noqa: E402
from django.http import QueryDict  # noqa: E402
from django.utils import timezone, translation  # noqa: E402

from tests.test_appearance_admin import ADJUSTED, CHANGE_URL, EN, form_data, set_appearance, staff_client  # noqa: E402
from theming.forms import AppearanceForm  # noqa: E402
from theming.models import EarlierLook, PlannedLook, SavedStyle  # noqa: E402

HELP = ("With this code another club – or you on another site – can take over this look. "
        "It holds only colours and shapes, no names and no pictures.")
APPLY_HELP = "Paste a code to take over its look. It is kept only when you save."
UNREADABLE = "The site cannot read this code. Please paste the whole code."
WORDS = {"data-copy": "Copy", "data-copied": "Copied", "data-select": "Select the text and copy it",
         "data-unsaved": "Not saved yet.", "data-taken": "Look taken over. Save to keep it.",
         "data-error": UNREADABLE}


class Inputs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        if tag == "input":
            self.found.append(dict(attrs))


def inputs(html) -> list[dict]:
    parser = Inputs()
    parser.feed(html)
    return parser.found


def code_inputs(html) -> list[dict]:
    return [attrs for attrs in inputs(html) if "look-code" in (attrs.get("class") or "").split()]


def page(client) -> str:
    Appearance.load()
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def shown_code(client) -> str:
    [field] = code_inputs(page(client))
    return field["value"]


def look_code_row(html) -> str:
    start = html.index('<div class="form-row field-look_code">')
    return html[start:html.index('<div class="form-row', start + 1)]


def stored() -> dict:
    return Appearance.objects.filter(pk=1).values(*LOOK).get()


def styles_section(response) -> list[str]:
    with translation.override("en"):
        [fields] = [list(options["fields"]) for name, options in response.context["adminform"].fieldsets
                    if str(name) == "Your styles"]
    return fields


@pytest.mark.django_db
def test_the_editor_shows_the_code_of_the_saved_look(admin_client):
    set_appearance(**OTHER)
    [field] = code_inputs(page(admin_client))
    assert field["value"] == OTHER_CODE
    assert field["type"] == "text" and "readonly" in field
    assert "name" not in field  # nothing is posted (Ruling 875)
    assert field["data-look-fields"] == " ".join(LOOK)
    assert {name: field[name] for name in WORDS} == WORDS
    assert field["aria-label"] == "Code of this look"
    assert field["aria-describedby"] == "look-code-help"


@pytest.mark.django_db
def test_the_label_and_the_help(admin_client):
    row = look_code_row(page(admin_client))
    assert re.search(r"<label>Code of this look:</label>", row)
    found = re.search(r'<p class="help look-code-help" id="look-code-help">(.*?)</p>', row, re.S)
    assert unescape(found.group(1)) == HELP


@pytest.mark.django_db
def test_the_code_is_read_fresh_from_the_row_not_the_cache(admin_client):
    Appearance.load()  # cached
    Appearance.objects.filter(pk=1).update(accent="#e4572e")
    assert shown_code(admin_client).startswith("look4/e4572e/")


@pytest.mark.django_db
def test_a_viewer_sees_the_code_alone_under_your_styles(client):
    set_appearance(**OTHER)
    SavedStyle.objects.create(name="Winter", **DEFAULT)
    viewer = staff_client(client, "view_appearance")
    response = viewer.get(CHANGE_URL, **EN)
    assert styles_section(response) == ["look_code"]
    html = response.content.decode()
    [field] = code_inputs(html)
    assert field["value"] == OTHER_CODE and "name" not in field
    assert 'name="apply_code"' not in html and "Winter" not in html


@pytest.mark.django_db
def test_an_editor_gets_the_code_first_then_the_paste_field(admin_client):
    Appearance.load()
    response = admin_client.get(CHANGE_URL, **EN)
    assert styles_section(response) == ["look_code", "apply_code", "save_style_as"]
    SavedStyle.objects.create(name="Winter", **DEFAULT)
    response = admin_client.get(CHANGE_URL, **EN)
    assert styles_section(response)[:5] == ["look_code", "apply_code", "save_style_as", "remove_styles",
                                            "plan_style"]


@pytest.mark.django_db
def test_the_paste_field(admin_client):
    html = page(admin_client)
    [field] = [attrs for attrs in inputs(html) if attrs.get("name") == "apply_code"]
    assert field["type"] == "text" and field["maxlength"] == "400" and "required" not in field
    assert "value" not in field  # never pre-filled
    assert re.search(r'<label[^>]*for="id_apply_code"[^>]*>Paste a code:</label>', html)
    found = re.search(r'<div class="help" id="id_apply_code_helptext">\s*<div>(.*?)</div>', html, re.S)
    assert unescape(found.group(1)) == APPLY_HELP
    assert html.index('class="look-code"') < html.index('name="apply_code"') < html.index('name="save_style_as"')


@pytest.mark.django_db
@pytest.mark.parametrize("change", [{"pattern": "stripes"}, {"accent": "red;x"}])
def test_a_saved_look_without_a_code_shows_a_dash(admin_client, change):
    """Ruling 872: a row written from code can hold what this version cannot write."""
    Appearance.load()
    Appearance.objects.filter(pk=1).update(**change)
    html = page(admin_client)
    assert code_inputs(html) == []
    row = look_code_row(html)
    assert re.search(r'<div class="readonly">\s*–\s*</div>', row)


# --- pasting a code and saving (Rulings 866-868, 876) ------------------------------------------

def post(client, **changes):
    return client.post(CHANGE_URL, form_data(**changes), **EN)


@pytest.mark.django_db
def test_a_readable_code_replaces_the_posted_look(admin_client):
    Appearance.load()
    response = post(admin_client, apply_code=f"«{OTHER_CODE}».", accent="#000000", font="rounded")
    assert response.status_code == 302
    assert stored() == OTHER


@pytest.mark.django_db
def test_without_a_second_colour_in_the_post_the_codes_none_is_saved(admin_client):
    set_appearance(second_colour="#2e86ab")
    data = form_data(apply_code=DEFAULT_CODE)
    del data["second_colour"]
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    assert stored() == DEFAULT


@pytest.mark.django_db
def test_without_a_second_colour_in_the_post_the_codes_colour_is_saved(admin_client):
    Appearance.load()
    data = form_data(apply_code=OTHER_CODE)
    del data["second_colour"]
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    assert stored() == OTHER


@pytest.mark.django_db
def test_a_bad_posted_colour_gives_way_to_the_codes(admin_client):
    Appearance.load()
    assert post(admin_client, apply_code=OTHER_CODE, accent="nonsense", pattern="stripes").status_code == 302
    assert stored() == OTHER


@pytest.mark.django_db
@pytest.mark.parametrize("text", [
    "look5/" + OTHER_CODE.removeprefix("look4/"),
    OTHER_CODE.rsplit("/", 1)[0],
    OTHER_CODE.replace("e4572e", "abc"),
    OTHER_CODE.replace("/confetti/", "/stripes/"),
    "Hello",
    "\u200b",
])
def test_an_unreadable_code_is_refused_and_nothing_is_saved(admin_client, text):
    set_appearance(club_name="Sonnenberg")
    before = EarlierLook.objects.count()
    response = post(admin_client, apply_code=text, accent="#e4572e", club_name="Other")
    assert response.status_code == 200
    form = response.context["adminform"].form
    assert form.errors["apply_code"] == [UNREADABLE]
    assert form.errors.as_data()["apply_code"][0].code == "unreadable"
    assert list(form.errors) == ["apply_code"]
    assert stored() == DEFAULT and Appearance.objects.get().club_name == "Sonnenberg"
    assert EarlierLook.objects.count() == before
    html = response.content.decode()
    assert UNREADABLE in html


@pytest.mark.django_db
def test_an_empty_or_blank_field_is_no_code(admin_client):
    Appearance.load()
    assert post(admin_client, apply_code="", accent="#e4572e").status_code == 302
    assert stored()["accent"] == "#e4572e"
    assert post(admin_client, apply_code="  \n ", accent="#2e86ab").status_code == 302
    assert stored()["accent"] == "#2e86ab"


def wrapped(length: int) -> str:
    """OTHER_CODE with spaces inside it, ``length`` characters in all."""
    head, tail = OTHER_CODE.split("/", 1)
    return head + "/" + " " * (length - len(OTHER_CODE)) + tail


@pytest.mark.django_db
def test_a_code_longer_than_400_characters_is_refused(admin_client):
    """The limit counts the wrapping too (Ruling 879), as the field counts it: without the
    spaces around the text, which the field strips."""
    Appearance.load()
    assert len(wrapped(401)) == 401
    response = post(admin_client, apply_code=wrapped(401))
    assert response.status_code == 200
    assert response.context["adminform"].form.errors.as_data()["apply_code"][0].code == "max_length"
    assert stored() == DEFAULT
    assert post(admin_client, apply_code=f"   {wrapped(400)}   ").status_code == 302
    assert stored() == OTHER


@pytest.mark.django_db
def test_after_a_failed_save_the_code_is_still_the_saved_looks(admin_client):
    """Ruling 875: obj carries the typed (or pasted) values; the code shown never does."""
    set_appearance(**OTHER)
    response = post(admin_client, apply_code=DEFAULT_CODE, links="javascript:alert(1)")
    assert response.status_code == 200
    html = response.content.decode()
    [field] = code_inputs(html)
    assert field["value"] == OTHER_CODE
    # The form shows the pasted look, ready to save again.
    form = response.context["adminform"].form
    assert {name: form[name].value() for name in LOOK} == DEFAULT


@pytest.mark.django_db
def test_the_paste_field_is_empty_after_a_save(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, {**form_data(apply_code=OTHER_CODE), "_continue": "1"},
                                 follow=True, **EN)
    assert response.status_code == 200 and stored() == OTHER
    [field] = [attrs for attrs in inputs(response.content.decode()) if attrs.get("name") == "apply_code"]
    assert "value" not in field
    [shown] = code_inputs(response.content.decode())
    assert shown["value"] == OTHER_CODE


@pytest.mark.django_db
def test_the_replaced_look_is_kept_as_an_earlier_look(admin_client):
    Appearance.load()
    assert post(admin_client, apply_code=OTHER_CODE).status_code == 302
    [earlier] = EarlierLook.objects.all()
    assert {name: getattr(earlier, name) for name in LOOK} == DEFAULT
    # The same code again, with the form's other look: nothing changes, nothing is recorded.
    assert post(admin_client, apply_code=OTHER_CODE).status_code == 302
    assert EarlierLook.objects.count() == 1 and stored() == OTHER


@pytest.mark.django_db
def test_the_code_of_the_saved_look_records_nothing(admin_client):
    Appearance.load()
    assert post(admin_client, apply_code=DEFAULT_CODE, accent="#e4572e").status_code == 302
    assert EarlierLook.objects.count() == 0 and stored() == DEFAULT


@pytest.mark.django_db
def test_nothing_outside_the_look_changes(admin_client):
    """Ruling 868: no name, logo, cover, welcome, notice, contact, links, styles or plans."""
    from tests.test_appearance_admin import PNG

    rest = {"club_name": "Sonnenberg", "welcome_text": "Willkommen", "notice_text": "Pause",
            "contact_email": "verein@example.org", "links": "https://verein.example", "logo_alone": True}
    set_appearance(**rest, logo=PNG, logo_type="image/png")
    SavedStyle.objects.create(name="Winter", **DEFAULT)
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, **DEFAULT)
    columns = [field.attname for field in Appearance._meta.concrete_fields
               if field.name not in LOOK and field.name != "updated_at"]

    def others():
        row = Appearance.objects.values(*columns).get()
        return row, list(SavedStyle.objects.values()), list(PlannedLook.objects.values())

    before = others()
    data = form_data(apply_code=OTHER_CODE, **{**rest, "logo_alone": "on", "celebrate": "on"})  # as the page sends them
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    assert stored() == OTHER
    assert others() == before


@pytest.mark.django_db
def test_a_pasted_look_is_no_style_unless_named(admin_client):
    Appearance.load()
    assert post(admin_client, apply_code=OTHER_CODE).status_code == 302
    assert stored() == OTHER and SavedStyle.objects.count() == 0
    assert post(admin_client, apply_code=DEFAULT_CODE, save_style_as="Back").status_code == 302
    [style] = SavedStyle.objects.all()
    assert (style.name, {name: getattr(style, name) for name in LOOK}) == ("Back", DEFAULT)


@pytest.mark.django_db
def test_the_made_darker_message_follows_the_codes_accent(admin_client):
    Appearance.load()
    light = DEFAULT_CODE.replace("1f6f5c", "f2b705")
    response = admin_client.post(CHANGE_URL, form_data(apply_code=light), follow=True, **EN)
    assert stored()["accent"] == "#f2b705"
    assert ADJUSTED in response.content.decode()


@pytest.mark.django_db
def test_the_change_log_names_the_pasted_fields(admin_client):
    Appearance.load()
    assert post(admin_client, apply_code=OTHER_CODE).status_code == 302
    entry = LogEntry.objects.get()
    with translation.override("en"):
        message = entry.get_change_message()
    assert "Club colour" in message and "Pattern" in message


# --- the form on its own (Ruling 876) ----------------------------------------------------------

@pytest.mark.django_db
def test_the_form_takes_over_the_code_from_an_immutable_post():
    instance = Appearance.load()
    data = QueryDict(mutable=True)
    data.update(form_data(apply_code=OTHER_CODE, accent="nonsense"))
    data._mutable = False
    form = AppearanceForm(data=data, instance=instance)
    assert {name: form.data[name] for name in LOOK} == OTHER
    assert form.is_valid(), form.errors
    assert form.cleaned_data["apply_code"] == ""
    assert {"accent", "second_colour", "pattern"} <= set(form.changed_data)
    assert data["accent"] == "nonsense"  # the request's own data is left alone


@pytest.mark.django_db
def test_an_unreadable_code_leaves_the_data_alone():
    instance = Appearance.load()
    data = form_data(apply_code="look1/nothing", accent="#e4572e")
    form = AppearanceForm(data=data, instance=instance)
    assert form.data["accent"] == "#e4572e"
    assert not form.is_valid() and form.errors["apply_code"] == [UNREADABLE]


@pytest.mark.django_db
def test_an_unbound_form_has_an_empty_paste_field():
    form = AppearanceForm(instance=Appearance.load())
    assert form["apply_code"].value() is None
    assert form.fields["apply_code"].required is False and form.fields["apply_code"].max_length == 400


# --- the script (Rulings 864, 865, 874, 878, 879; plan task 3) ---------------------------------

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

from theming import look_code as module  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/look-code.js"
TAG = '<script src="/static/theming/look-code.js" defer></script>'
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")


def test_the_script_is_small():
    assert 0 < SCRIPT.stat().st_size <= 3950  # Ruling 4922 (radio groups, 3940 bytes); Ruling 878; Ruling 1012 (the phone link); Ruling 3027 («Copied» goes); Ruling 3926 (look3/); Ruling 4338 (look4/: kept)


@pytest.mark.django_db
def test_the_tag_is_on_the_appearance_editor_for_editors_and_viewers(admin_client, client):
    html = page(admin_client)
    assert html.count(TAG) == 1
    assert TAG in html[:html.index("</head>")]  # extrahead, deferred
    assert page(staff_client(client, "view_appearance")).count(TAG) == 1


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/admin/", "/admin/signups/session/add/", "/admin/signups/session/",
                                 "/admin/auth/user/"])
def test_the_tag_is_nowhere_else(admin_client, url):
    response = admin_client.get(url, **EN)
    assert response.status_code == 200
    assert "look-code.js" not in response.content.decode()


@pytest.mark.django_db
def test_the_first_tag_naming_the_editors_script_is_still_its_own(admin_client):
    """Ruling 878: three tests pick the first tag that contains appearance-admin.js."""
    tags = re.findall(r"<script[^>]*>", page(admin_client))
    [mine] = [tag for tag in tags if "look-code.js" in tag]
    assert "appearance-admin.js" not in mine
    first = next(tag for tag in tags if "appearance-admin.js" in tag)
    assert "data-picker-label" in first
    assert tags.index(first) < tags.index(mine)


def literals(text):
    return re.findall(r'"((?:[^"\\]|\\.)*)"', text)


def test_the_script_holds_no_words_of_its_own():
    """Its words come from the page (§3). Every string is a name (a tag, an event, a class, an
    attribute, a field) or holds no letter; there are no single-quoted or template strings."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert "'" not in text and "`" not in text
    found = literals(text)
    assert found
    for literal in found:
        assert literal == "use strict" or re.fullmatch(r"[A-Za-z][\w./-]*", literal) \
            or not re.search(r"[A-Za-z]", literal), literal


def test_the_script_reads_the_words_the_page_gives_it():
    text = SCRIPT.read_text(encoding="utf-8")
    for key in ("lookFields", "copy", "copied", "select", "unsaved", "taken", "error"):
        assert f"words.{key}" in text, key
    assert "innerHTML" not in text and "outerHTML" not in text and "insertAdjacentHTML" not in text
    assert "textContent" in text
    assert "navigator.clipboard?.writeText(input.value)" in text  # no clipboard: the fallback


def test_the_script_fills_beside_the_page_script_and_finds_fields_by_name():
    """Ruling 874: it never clicks or makes a style button; Ruling 878: it finds the fields by
    name, never by the page script's order."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert ".click()" not in text and "appearance-preset" not in text
    assert "form.elements[name]" in text
    assert "dispatchEvent(new Event(" in text


def in_node(calls):
    """The script's make() and parse(), run by node: ("make", names, look, None) or
    ("parse", names, text, choices) each."""
    code = (
        "const {make, parse} = require(process.argv[1]);"
        "console.log(JSON.stringify(JSON.parse(process.argv[2]).map(([kind, names, value, choices]) =>"
        " kind === 'make' ? make(names, (name) => value[name])"
        " : parse(names, value, (name, part) => choices[name].includes(part)))));"
    )
    out = subprocess.run(["node", "-e", code, str(SCRIPT), json.dumps(calls)],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


NAMES = list(LOOK)
CHOICE_LISTS = {name: list(values) for name, values in module.CHOICES.items()}


@needs_node
def test_the_script_reads_what_python_reads():
    """The same looks, up to the heading font's spelling: the script fills the select with the
    code's own value, and both make() and the server write it as "same"."""
    texts = [*ACCEPTED, *REFUSED, OTHER_CODE, DEFAULT_CODE.replace("/standard/same/", "/classic/classic/")]
    got = in_node([("parse", NAMES, text, CHOICE_LISTS) for text in texts])
    for text, look in zip(texts, got):
        try:
            expected = read_look_code(text)
        except ValueError:
            expected = None
        assert (normalise_look(look) if look else look) == expected, text
        assert look is None or list(look) == NAMES


@needs_node
def test_the_script_checks_the_choices_it_is_given():
    """In the page, has() asks the select for the option (Ruling 874)."""
    without_confetti = {**CHOICE_LISTS, "pattern": ["none", "dots", "waves"]}
    assert in_node([("parse", NAMES, OTHER_CODE, without_confetti)]) == [None]


@needs_node
def test_the_script_writes_what_python_writes():
    looks = [DEFAULT, OTHER, {**DEFAULT, "font": "classic", "heading_font": "classic"},
             {**DEFAULT, "accent": " #ABCDEF ", "second_colour": "#F2B705"},
             {**DEFAULT, "accent": "red"}, {**DEFAULT, "accent": "#1f6f5"}, {**DEFAULT, "accent": ""},
             {**DEFAULT, "accent": "-"}, {**DEFAULT, "second_colour": "nope"}, {**DEFAULT, "second_colour": " "},
             {**DEFAULT, "pattern": ""}]
    looks += [{**DEFAULT, name: value} for name, values in CHOICE_LISTS.items() for value in values]
    got = in_node([("make", NAMES, look, None) for look in looks])
    assert got == [look_code(look) for look in looks]


@needs_node
def test_the_script_writes_no_code_for_a_three_digit_colour_while_it_is_typed():
    """A code's colour is six digits (Ruling 872). The server keeps #abc as #aabbcc on Save, and
    the code then shows; while the box holds three, the script shows «–» (Ruling 888)."""
    look = {**DEFAULT, "accent": "#abc"}
    assert in_node([("make", NAMES, look, None)]) == [""]
    assert look_code(look).startswith("look4/aabbcc/")


@pytest.mark.django_db
def test_the_live_regions_are_there_from_the_start(admin_client):
    """Ruling 889: the Copy status beside the code and the paste field's note, empty until the
    script says something; the script adds the button before the first and finds the second
    right after the paste box."""
    html = page(admin_client)
    assert re.search(r'<input type="text" class="look-code"[^>]*><span role="status"></span></div>', html)
    assert re.search(r'<input type="text" name="apply_code"[^>]*>'
                     r'<span class="help look-code-note" role="status"></span>', html)


@pytest.mark.django_db
def test_a_viewer_gets_the_copy_status_and_no_note(client):
    html = page(staff_client(client, "view_appearance"))
    assert '<span role="status"></span>' in html and 'class="help look-code-note"' not in html
