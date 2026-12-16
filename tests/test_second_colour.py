"""Round 27: a second colour for the date tiles and the chosen category (Rulings 279-290, §8)."""
import importlib
from dataclasses import fields
from itertools import product

import pytest
from django.core.exceptions import ValidationError
from django.utils import translation

from theming.models import Appearance, EarlierLook
from theming.palette import (
    BLACK, INK, TEXT_MIN, UI_MIN, WHITE, build_palettes, contrast, mix, step_until,
)

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
HELP = ("Optional. Used sparingly: for the date of each session and the chosen category. "
        "Buttons and links stay in the club colour.")
INVALID = "Enter a colour as six hex digits, for example #1f6f5c."
# §4: light, dark, very pale, very dark, pure yellow, pure blue, and two that neither
# text colour reaches 4.5:1 on (white is the better one on the first, ink on the second).
SAMPLES = ["#a8d8ea", "#2b1b4b", "#fff3b0", "#101010", "#ffff00", "#0000ff", "#e07a2e",
           "#777777", "#cc5500"]
CLUB = ["#1f6f5c", "#f2b705", "#a23b72"]


def set_appearance(**values):
    appearance = Appearance.load()
    for key, value in values.items():
        setattr(appearance, key, value)
    appearance.save()
    return appearance


# --- the field (Ruling 279) -------------------------------------------------------

def test_the_field_is_optional_and_blank_by_default():
    field = Appearance._meta.get_field("second_colour")
    assert (field.max_length, field.blank, field.default) == (7, True, "")
    with translation.override("en"):
        assert str(field.verbose_name) == "Second colour (optional)"
        assert str(field.help_text) == HELP
    assert Appearance.load().second_colour == ""


@pytest.mark.parametrize("raw,saved", [
    ("#E07A2E", "#e07a2e"), ("e07a2e", "#e07a2e"), ("#ABC", "#aabbcc"), (" #e07a2e ", "#e07a2e"),
    ("", ""), ("  ", ""),
])
def test_save_normalises_and_blank_means_none(raw, saved):
    set_appearance(second_colour=raw)
    assert Appearance.objects.get().second_colour == saved


def test_save_refuses_an_invalid_colour_with_the_club_colour_message():
    Appearance.load()
    with pytest.raises(ValidationError) as error:
        set_appearance(second_colour="orange")
    with translation.override("en"):
        assert error.value.message_dict == {"second_colour": [INVALID]}
    assert Appearance.objects.get().second_colour == ""


def test_full_clean_refuses_an_invalid_colour_and_takes_a_blank_one():
    with pytest.raises(ValidationError) as error:
        Appearance(second_colour="#12345").full_clean()
    with translation.override("en"):
        assert error.value.message_dict["second_colour"] == [INVALID]
    Appearance(second_colour="").full_clean()  # no error


def test_an_earlier_look_keeps_a_second_colour_normalised():
    from django.utils import timezone

    field = EarlierLook._meta.get_field("second_colour")
    assert (field.max_length, field.default) == (7, "")
    entry = EarlierLook.objects.create(second_colour="#E07A2E", used_until=timezone.now())
    assert entry.second_colour == "#e07a2e"
    assert EarlierLook.objects.create(used_until=timezone.now()).second_colour == ""
    # History is not the place to refuse a value: kept as it is.
    assert EarlierLook.objects.create(second_colour="x;y", used_until=timezone.now()).second_colour == "x;y"


def test_the_migration_follows_the_layout():
    migration = importlib.import_module("theming.migrations.0010_second_colour").Migration
    assert migration.dependencies == [("theming", "0009_layout")]
    added = {(op.model_name, op.name) for op in migration.operations}
    assert added == {("appearance", "second_colour"), ("earlierlook", "second_colour")}
    assert all(op.field.default == "" for op in migration.operations)


# --- the palette (§8.10) ------------------------------------------------------------

def test_the_palette_fields_come_last_with_defaults():
    names = [field.name for field in fields(build_palettes("#1f6f5c")[0])]
    assert names[-3:] == ["second", "on_second", "second_edge"]


@pytest.mark.parametrize("tinted,coloured_header", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("accent", CLUB)
def test_without_a_second_colour_it_equals_the_club_colour(accent, tinted, coloured_header):
    for palette in build_palettes(accent, tinted, coloured_header):
        assert (palette.second, palette.on_second, palette.second_edge) == (
            palette.accent, palette.on_accent, palette.edge)
    assert build_palettes(accent, tinted, coloured_header, second="") == build_palettes(
        accent, tinted, coloured_header)


@pytest.mark.parametrize("tinted,coloured_header", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("accent", CLUB)
@pytest.mark.parametrize("second", SAMPLES)
def test_the_second_colour_keeps_its_contrast(second, accent, tinted, coloured_header):
    for palette in build_palettes(accent, tinted, coloured_header, second=second):
        assert palette.on_second in (WHITE, INK)
        assert contrast(palette.on_second, palette.second) >= TEXT_MIN
        # The tile's edge stands out from the page and the cards (it may be the colour itself).
        assert contrast(palette.second_edge, palette.bg) >= UI_MIN
        assert contrast(palette.second_edge, palette.card) >= UI_MIN


@pytest.mark.parametrize("tinted,coloured_header", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("second", SAMPLES)
def test_the_backgrounds_and_the_club_colour_ignore_the_second(second, tinted, coloured_header):
    plain = build_palettes("#1f6f5c", tinted, coloured_header)
    with_second = build_palettes("#1f6f5c", tinted, coloured_header, second=second)
    keep = [f.name for f in fields(plain[0]) if f.name not in ("second", "on_second", "second_edge")]
    for before, after in zip(plain, with_second):
        assert {n: getattr(before, n) for n in keep} == {n: getattr(after, n) for n in keep}


@pytest.mark.parametrize("second", ["#e07a2e", "#a8d8ea", "#2b1b4b", "#fff3b0", "#101010",
                                    "#ffff00", "#0000ff"])
def test_a_readable_colour_is_kept_in_both_palettes(second):
    """Text reaches 4.5:1 on it: no change, and dark mode does not lighten it."""
    for palette in build_palettes("#1f6f5c", second=second.upper()):
        assert palette.second == second
        better = WHITE if contrast(WHITE, second) >= contrast(INK, second) else INK
        assert palette.on_second == better


def test_the_text_is_whichever_of_white_and_ink_reads_better():
    light, dark = build_palettes("#1f6f5c", second="#e07a2e")
    assert light.on_second == dark.on_second == INK  # 6.4:1, white only 3:1
    light, dark = build_palettes("#1f6f5c", second="#0000ff")
    assert light.on_second == dark.on_second == WHITE


@pytest.mark.parametrize("second,text,towards", [("#777777", WHITE, BLACK), ("#cc5500", INK, WHITE)])
def test_a_colour_neither_text_reads_on_is_nudged_away_from_its_text(second, text, towards):
    for palette in build_palettes("#1f6f5c", second=second):
        assert palette.on_second == text
        assert palette.second == step_until(second, towards, [text])
        steps = [mix(towards, second, 0.02 * k) for k in range(51)]
        index = steps.index(palette.second)
        assert index >= 1 and contrast(text, steps[index - 1]) < TEXT_MIN


def test_the_edge_follows_the_club_colour_rule():
    light, dark = build_palettes("#1f6f5c", tinted=True, second="#fff3b0")
    assert light.second_edge == step_until("#fff3b0", BLACK, [light.card, light.bg], UI_MIN)
    assert light.second_edge != "#fff3b0"
    assert dark.second_edge == "#fff3b0"  # a pale colour stands out on a dark page
    light, dark = build_palettes("#1f6f5c", second="#101010")
    assert light.second_edge == "#101010"
    assert dark.second_edge == step_until("#101010", WHITE, [dark.card, dark.bg], UI_MIN)
    assert dark.second_edge != "#101010"


def test_the_adjusted_note_stays_about_the_club_colour():
    assert build_palettes("#1f6f5c", second="#fff3b0")[0].adjusted is False
    assert build_palettes("#f2b705", second="#0000ff")[0].adjusted is True
