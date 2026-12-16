"""Round 36: the Appearance editor in sections (Rulings 420-453; §6 binds)."""
import re
from collections import Counter

import pytest
from django.utils import translation

from tests.test_appearance_admin import CHANGE_URL, PNG, set_appearance, staff_client
from tests.test_own_styles import make_styles
from tests.test_reach_the_club import give_a_cover
from theming.admin import AppearanceAdmin
from theming.forms import AppearanceForm
from theming.history import LOOK

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
READ_ONLY = set(AppearanceAdmin.readonly_fields)
FORM_ONLY = set(AppearanceForm.declared_fields)  # the uploads, the ticks, the focus, the styles

COLOURS = ("Colours", ["accent", "second_colour", "background", "dark_mode"])
LETTERS = ("Letters", ["font", "heading_font", "text_size"])
SHAPES = ("Shapes and header", ["corners", "header", "pattern"])
HOME = ("Home page", ["layout"])
CONTACT = ("Contact", ["contact_email", "links"])


def editor(client):
    set_appearance()  # the one row the page edits
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response


def sections(response):
    with translation.override("en"):
        return [(str(name), list(options["fields"])) for name, options in response.context["adminform"].fieldsets]


def flat(fieldsets):
    return [name for _name, fields in fieldsets for name in fields]


def with_a_logo():
    set_appearance(logo=PNG, logo_type="image/png")


# --- the sections, per state (Rulings 420, 423, 448, 451) -------------------------------------

def test_an_editor_without_logo_cover_or_styles(admin_client):
    assert sections(editor(admin_client)) == [
        ("Your club", ["club_name", "logo_upload", "logo_alone", "home_screen_icons", "welcome_text"]),
        COLOURS, LETTERS, SHAPES, HOME,
        ("Cover picture", ["cover_upload", "cover_focus"]),
        CONTACT,
        ("Your styles", ["save_style_as"]),
    ]


def test_an_editor_with_logo_cover_and_styles(admin_client):
    with_a_logo()
    give_a_cover()
    make_styles("Summer")
    assert sections(editor(admin_client)) == [
        ("Your club", ["club_name", "current_logo", "logo_upload", "remove_logo", "logo_alone",
                       "home_screen_icons", "welcome_text"]),
        COLOURS, LETTERS, SHAPES, HOME,
        ("Cover picture", ["cover_previews", "cover_upload", "cover_focus", "remove_cover"]),
        CONTACT,
        ("Your styles", ["save_style_as", "remove_styles"]),
    ]


def test_a_viewer_without_logo_or_cover(client):
    make_styles("Summer")
    response = editor(staff_client(client, "view_appearance"))
    assert sections(response) == [
        ("Your club", ["club_name", "logo_alone", "home_screen_icons", "welcome_text"]),
        COLOURS, LETTERS, SHAPES, HOME, CONTACT,
    ]


def test_a_viewer_with_logo_and_cover(client):
    with_a_logo()
    give_a_cover()
    make_styles("Summer")
    response = editor(staff_client(client, "view_appearance"))
    assert sections(response) == [
        ("Your club", ["club_name", "current_logo", "logo_alone", "home_screen_icons", "welcome_text"]),
        COLOURS, LETTERS, SHAPES, HOME,
        ("Cover picture", ["cover_previews"]),
        CONTACT,
    ]


@pytest.mark.parametrize("logo, cover, styles", [(False, False, False), (True, True, True),
                                                 (True, False, True), (False, True, False)])
def test_every_form_field_is_in_exactly_one_place(admin_client, logo, cover, styles):
    """The form always has the three remove fields; a section shows each only when there is
    something to remove (as before this round)."""
    if logo:
        with_a_logo()
    if cover:
        give_a_cover()
    if styles:
        make_styles("Summer")
    response = editor(admin_client)
    names = flat(sections(response))
    assert [name for name, count in Counter(names).items() if count > 1] == []
    form = response.context["adminform"].form
    assert set(names) - READ_ONLY <= set(form.fields)
    unshown = {"remove_logo": not logo, "remove_cover": not cover, "remove_styles": not styles}
    assert set(form.fields) - set(names) == {name for name, left_out in unshown.items() if left_out}
    assert set(LOOK) <= set(names)


@pytest.mark.parametrize("logo, cover", [(False, False), (True, True)])
def test_a_viewer_never_gets_a_form_only_name(client, logo, cover):
    if logo:
        with_a_logo()
    if cover:
        give_a_cover()
    make_styles("Summer")
    names = flat(sections(editor(staff_client(client, "view_appearance"))))
    assert not FORM_ONLY & set(names)
    assert len(names) == len(set(names))


def test_the_form_follows_the_sections_and_meta_keeps_the_look_first(admin_client):
    """Ruling 450: the admin builds the form from the fieldsets."""
    with_a_logo()
    give_a_cover()
    make_styles("Summer")
    response = editor(admin_client)
    form = response.context["adminform"].form
    assert list(form.fields) == [name for name in flat(sections(response)) if name not in READ_ONLY]
    assert tuple(AppearanceForm.Meta.fields[:len(LOOK)]) == LOOK


def test_the_page_names_its_fields_in_the_new_order(admin_client):
    html = editor(admin_client).content.decode()
    names = re.findall(r'<(?:select|input|textarea)[^>]*\bname="(\w+)"', html)
    fields = [name for name in names if name not in ("csrfmiddlewaretoken", "_save", "_continue")]
    assert fields == [
        "club_name", "logo_upload", "logo_alone", "welcome_text",
        "accent", "second_colour", "background", "dark_mode",
        "font", "heading_font", "text_size",
        "corners", "header", "pattern",
        "layout",
        "cover_upload", "cover_focus",
        "contact_email", "links",
        "save_style_as",
    ]


# --- the headings (Rulings 421, 447, 449) ------------------------------------------------------

HEADING = re.compile(r'<fieldset class="module aligned ?" aria-labelledby="(fieldset-0-\d+-heading)">\s*'
                     r'<h2 id="([\w-]+)" class="fieldset-heading">([^<]*)</h2>')


def test_each_section_is_a_labelled_fieldset_with_a_heading(admin_client):
    html = editor(admin_client).content.decode()
    found = HEADING.findall(html)
    assert [title for _label, _id, title in found] == [
        "Your club", "Colours", "Letters", "Shapes and header", "Home page", "Cover picture",
        "Contact", "Your styles",
    ]
    assert all(label == heading for label, heading, _title in found)
    assert html.count("<fieldset") == len(found)  # the first one too: no section without a heading


def test_no_section_has_a_description(admin_client):
    with_a_logo()
    give_a_cover()
    make_styles("Summer")
    response = editor(admin_client)
    assert all("description" not in options for _name, options in response.context["adminform"].fieldsets)
    assert '<div class="description">' not in response.content.decode()


def test_a_viewer_sees_the_same_headings_less_the_empty_ones(client):
    html = editor(staff_client(client, "view_appearance")).content.decode()
    assert [title for _label, _id, title in HEADING.findall(html)] == [
        "Your club", "Colours", "Letters", "Shapes and header", "Home page", "Contact",
    ]
