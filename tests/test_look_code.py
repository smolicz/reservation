"""Round 52: a look to pass on (Rulings 860-879; §4 binds)."""
import pytest

from theming.look_code import look_code, read_look_code
from theming.models import LOOK, Appearance, normalise_look

DEFAULT = {"accent": "#1f6f5c", "second_colour": "", "background": "plain", "font": "standard",
           "heading_font": "same", "corners": "soft", "card_style": "soft", "motion": "none",
           "header": "light", "pattern": "none", "layout": "list", "text_size": "standard",
           "dark_mode": "auto"}
DEFAULT_CODE = "look1/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto"
# Every value other than the default's.
OTHER = {"accent": "#e4572e", "second_colour": "#2e86ab", "background": "tinted", "font": "classic",
         "heading_font": "modern", "corners": "round", "card_style": "bold", "motion": "rise",
         "header": "colour", "pattern": "confetti", "layout": "cards", "text_size": "larger",
         "dark_mode": "on"}
OTHER_CODE = "look1/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on"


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
    assert code.startswith("look1/abcdef/f2b705/")


def test_a_three_digit_colour_is_written_with_six():
    """normalise_look first: a stored #abc is the colour #aabbcc."""
    assert look_code({**DEFAULT, "accent": "#abc"}).startswith("look1/aabbcc/-/")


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

@pytest.mark.parametrize("text", [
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
    "﻿" + DEFAULT_CODE.replace("/", "/​"),  # a messenger's invisible characters
    DEFAULT_CODE.replace("/", "/ "),
])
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


TWELVE = DEFAULT_CODE.rsplit("/", 1)[0]


@pytest.mark.parametrize("text", [
    "",
    "   ",
    DEFAULT_CODE.removeprefix("look1/"),  # no prefix
    DEFAULT_CODE.replace("look1/", "look2/"),  # a later version's
    DEFAULT_CODE.replace("look1/", "look/"),
    DEFAULT_CODE.replace("look1/", "look1"),
    TWELVE,  # twelve values
    DEFAULT_CODE + "/auto",  # fourteen values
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
    "https://example.org/look1/1f6f5c",
])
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
