"""Round 87: the session pictures in the club's colours (Rulings 4201-4210; the builder check,
4221-4237, binds; the main session's 4240-4247; 4250a- in §4)."""
import importlib
import re
from io import StringIO
from pathlib import Path

import pytest
from django import forms
from django.core.management import call_command
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance, staff_client
from theming.forms import OPTIONAL_FIELDS, AppearanceForm
from theming.look_code import look_code
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
LABEL = "Colours of the session pictures"
HELP = ("Drawn by the browser: the files stay as they are. Link previews, emails, the poster and the "
        "programme show the pictures as taken.")
CHOICES = [("none", "As taken"), ("soft", "Soft tint"), ("duo", "Club colours")]
TINTS = ("none", "soft", "duo")
DEFAULT_CODE = "look3/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled"
OTHER_CODE = "look2/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on/wave"


def stored() -> Appearance:
    return Appearance.objects.get(pk=1)


# --- the field (Rulings 4201, 4230; plan task 1) -------------------------------------------------

def test_the_field_reuses_the_covers_three_choices_and_starts_as_taken():
    field = Appearance._meta.get_field("session_tint")
    assert field.get_internal_type() == "CharField" and field.max_length == 10
    assert field.default == "none" == Appearance.CoverTint.NONE
    with translation.override("en"):
        assert [(value, str(label)) for value, label in field.choices] == CHOICES
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
    assert Appearance.load().session_tint == "none"


def test_the_field_follows_the_welcome_style_in_the_model():
    """Ruling 4230: after welcome_style, which round 71 pins right after the cover's tint."""
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("session_tint") == names.index("welcome_style") + 1
    assert names.index("welcome_style") == names.index("cover_tint") + 1


def test_the_migration_adds_the_one_field_after_round_85():
    migration = importlib.import_module("theming.migrations.0034_session_tint").Migration
    assert migration.dependencies == [("theming", "0033_header_second")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "session_tint")
    assert (operation.field.default, operation.field.max_length) == ("none", 10)
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)
    assert operation.field.choices == CHOICES


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


# --- the form: a select saved like the cover's tint (Ruling 4232) --------------------------------

def test_the_form_declares_it_like_the_welcome_style():
    field = AppearanceForm.declared_fields["session_tint"]
    assert type(field) is forms.ChoiceField and type(field.widget) is forms.Select
    assert field.required is False  # empty means unchanged
    assert list(field.choices) == list(Appearance.CoverTint.choices)
    with translation.override("en"):
        assert (str(field.label), str(field.help_text)) == (LABEL, HELP)
    assert "session_tint" not in AppearanceForm.Meta.fields and "session_tint" not in OPTIONAL_FIELDS
    declared = list(AppearanceForm.declared_fields)
    assert declared.index("session_tint") == declared.index("welcome_style") + 1
    assert AppearanceForm(instance=set_appearance(session_tint="duo"))["session_tint"].initial == "duo"


@pytest.mark.parametrize("tint", TINTS)
def test_the_editor_saves_the_tint(admin_client, tint):
    set_appearance(session_tint="soft" if tint != "soft" else "duo")
    assert admin_client.post(CHANGE_URL, form_data(session_tint=tint)).status_code == 302
    assert stored().session_tint == tint


def test_a_post_without_the_tint_keeps_the_stored_one(admin_client):
    set_appearance(session_tint="duo", cover_tint="soft")
    assert admin_client.post(CHANGE_URL, form_data(club_name="Renamed")).status_code == 302
    assert (stored().club_name, stored().session_tint, stored().cover_tint) == ("Renamed", "duo", "soft")
    assert admin_client.post(CHANGE_URL, form_data(session_tint="")).status_code == 302
    assert stored().session_tint == "duo"


def test_the_two_tints_are_saved_apart(admin_client):
    """Ruling 4201: the session pictures' own choice, next to the cover's, not the same one."""
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(session_tint="duo", cover_tint="soft")).status_code == 302
    assert (stored().session_tint, stored().cover_tint) == ("duo", "soft")
    assert admin_client.post(CHANGE_URL, form_data(session_tint="none")).status_code == 302
    assert (stored().session_tint, stored().cover_tint) == ("none", "soft")


def test_an_unknown_tint_is_refused_and_changes_nothing(admin_client):
    set_appearance(session_tint="soft")
    response = admin_client.post(CHANGE_URL, form_data(session_tint="sepia", club_name="After"), **EN)
    assert response.status_code == 200
    assert "Select a valid choice. sepia is not one of the available choices." in response.content.decode()
    assert (stored().session_tint, stored().club_name) == ("soft", "")


# --- not part of the look (Rulings 4201, 4207, 4230) ---------------------------------------------

def test_it_is_not_part_of_the_look():
    assert "session_tint" not in LOOK
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "session_tint" not in [field.name for field in model._meta.get_fields()]


def test_the_look_scripts_do_not_name_it():
    """«Try a new look» and the look code leave it alone (Ruling 4207)."""
    for name in ("look-mix.js", "look-code.js"):
        script = (ROOT / "theming/static/theming" / name).read_text(encoding="utf-8")
        assert "session_tint" not in script and "pic-" not in script, name


@pytest.mark.parametrize("tint", TINTS)
def test_the_look_code_is_the_same_for_every_tint(admin_client, tint):
    set_appearance(session_tint=tint)
    assert look_code({name: getattr(stored(), name) for name in LOOK}) == DEFAULT_CODE
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert re.search(r'<input type="text" class="look-code" value="([^"]+)"', html).group(1) == DEFAULT_CODE


def test_a_new_tint_records_no_earlier_look_and_no_look_carries_it(admin_client):
    set_appearance()
    assert admin_client.post(CHANGE_URL, form_data(session_tint="duo")).status_code == 302
    assert not EarlierLook.objects.exists()  # not a change of look
    assert admin_client.post(CHANGE_URL, form_data(save_style_as="Sommer", layout="cards")).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "session_tint")
    assert stored().session_tint == "duo"
    assert admin_client.post(CHANGE_URL, form_data(apply_code=OTHER_CODE)).status_code == 302
    assert (stored().layout, stored().edge, stored().session_tint) == ("cards", "wave", "duo")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "data-session_tint" not in html


# --- in «Home page», after the month overview (Ruling 4233) --------------------------------------

def rows(html):
    return re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)


def test_the_editor_shows_it_after_the_month_overview(admin_client):
    set_appearance(session_tint="soft")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    found = rows(html)
    assert found[found.index("month_overview") + 1] == "session_tint"
    assert found[found.index("session_tint") + 1] == "cover_upload"  # the next section's first
    select = re.search(r'<select name="session_tint"[^>]*>(.*?)</select>', html, re.S)
    assert 'id="id_session_tint"' in select.group(0)
    options = re.findall(r'<option value="(\w+)"( selected)?>([^<]*)</option>', select.group(1))
    assert options == [("none", "", "As taken"), ("soft", " selected", "Soft tint"), ("duo", "", "Club colours")]
    assert re.search(r'<label[^>]*for="id_session_tint"[^>]*>Colours of the session pictures:</label>', html)
    assert '<div class="help" id="id_session_tint_helptext">' in html
    assert HELP in html


def test_a_viewer_sees_it_read_only(client):
    set_appearance(session_tint="duo")
    html = staff_client(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert 'name="session_tint"' not in html
    row = html[html.index("field-session_tint"):]
    row = row[:row.index('<div class="form-row')] if '<div class="form-row' in row else row
    assert LABEL in row and "Club colours" in row


# --- the filters (Rulings 4222, 4223, 4228; plan task 2) -----------------------------------------

import math  # noqa: E402

from theming.palette import Palette, oklab_mix  # noqa: E402
from theming.theme import Theme, current_theme, picture_filters, picture_tint_of, preview_theme, theme_from  # noqa: E402

GREY = (0.2126, 0.7152, 0.0722)  # CSS grayscale(1)
LUMINOSITY = (0.3, 0.59, 0.11)  # the compositing spec's Lum(), which the color blend uses
FILTER = re.compile(
    r'<filter id="(pic-tint(?:-dark)?)" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">'
    r'<feColorMatrix type="matrix" values="([^"]+)"/></filter>')


def matrices(svg: str) -> dict:
    """{filter id: its 4×5 matrix as rows of floats}."""
    found = {}
    for name, values in FILTER.findall(svg):
        numbers = [float(value) for value in values.split(" ")]
        assert len(numbers) == 20, name
        found[name] = [numbers[row * 5:row * 5 + 5] for row in range(4)]
    return found


def apply(matrix, rgb):
    """The matrix on an sRGB colour (channels 0-1), clamped as the browser clamps."""
    return tuple(min(1.0, max(0.0, sum(row[i] * rgb[i] for i in range(3)) + row[4])) for row in matrix[:3])


def channels(colour: str) -> tuple:
    return tuple(int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))


def lab_mix(a: str, b: str, share: float) -> tuple:
    """CSS's color-mix(in oklab, a share, b), written out again here from Ottosson's matrices."""
    def to_lab(colour):
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels(colour)]
        lms = [sum(m * c for m, c in zip(row, linear)) ** (1 / 3) for row in (
            (0.4122214708, 0.5363325363, 0.0514459929), (0.2119034982, 0.6806995451, 0.1073969566),
            (0.0883024619, 0.2817188376, 0.6299787005))]
        return [sum(m * c for m, c in zip(row, lms)) for row in (
            (0.2104542553, 0.7936177850, -0.0040720468), (1.9779984951, -2.4285922050, 0.4505937099),
            (0.0259040371, 0.7827717662, -0.8086757660))]
    lab = [x * share + y * (1 - share) for x, y in zip(to_lab(a), to_lab(b))]
    lms = [sum(m * c for m, c in zip(row, lab)) ** 3 for row in (
        (1, 0.3963377774, 0.2158037573), (1, -0.1055613458, -0.0638541728), (1, -0.0894841775, -1.2914855480))]
    linear = [sum(m * c for m, c in zip(row, lms)) for row in (
        (4.0767416621, -3.3077115913, 0.2309699292), (-1.2684380046, 2.6097574011, -0.3413193965),
        (-0.0041960863, -0.7034186147, 1.7076147010))]
    return tuple(12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
                 for c in (min(1.0, max(0.0, c)) for c in linear))


def cover_duotone(rgb, deep, pale, dim=1.0):
    """tint.css's .cover-duo, step by step: the picture grey and at contrast 1.1, multiplied on the
    pale ground, the deep layer screened over it, the whole dimmed on dark pages."""
    grey = sum(w * c for w, c in zip(GREY, rgb))
    grey = min(1.0, max(0.0, 1.1 * grey - 0.05))
    out = []
    for d, p in zip(deep, pale):
        multiplied = p * grey
        out.append(dim * (1 - (1 - d) * (1 - multiplied)))
    return tuple(out)


def cover_soft(rgb, accent, dim=1.0):
    """tint.css's .cover-soft: the club colour as a `color` blend at .35 over the picture, which
    site.css dims first on dark pages. No ClipColor: the colours below stay in the gamut."""
    rgb = [dim * c for c in rgb]
    lum = sum(w * c for w, c in zip(LUMINOSITY, rgb))
    shift = lum - sum(w * c for w, c in zip(LUMINOSITY, accent))
    return tuple(0.65 * c + 0.35 * (a + shift) for c, a in zip(rgb, accent))


def look(**fields) -> Theme:
    return theme_from(Appearance(**fields))


@pytest.mark.parametrize("stored_tint, effective", [
    ("none", "none"), ("soft", "soft"), ("duo", "duo"),
    ("sepia", "none"), ("", "none"), ("DUO", "none"), (" duo", "none"),  # a row written outside the form
])
def test_the_tint_the_pages_draw(stored_tint, effective):
    assert picture_tint_of(Appearance(session_tint=stored_tint)) == effective
    assert bool(look(session_tint=stored_tint).picture_filters) is (effective != "none")


def test_as_taken_the_theme_has_no_filters():
    assert Theme.__dataclass_fields__["picture_filters"].default == ""
    assert look().picture_filters == "" == look(session_tint="none", cover_tint="duo").picture_filters
    assert current_theme().picture_filters == ""
    assert picture_filters(look().light, look().dark, "none") == ""


@pytest.mark.parametrize("tint", ["soft", "duo"])
def test_a_tint_gives_one_hidden_svg_with_both_filters(tint):
    svg = look(session_tint=tint).picture_filters
    assert svg.startswith('<svg width="0" height="0" style="position:absolute" aria-hidden="true" '
                          'focusable="false"><filter id="pic-tint" ')
    assert svg.endswith("</filter></svg>") and svg.count("<filter ") == 2 and svg.count("<feColorMatrix ") == 2
    assert list(matrices(svg)) == ["pic-tint", "pic-tint-dark"]
    assert svg.count('color-interpolation-filters="sRGB"') == 2
    assert "display:none" not in svg and "\n" not in svg
    assert len(svg) < 600  # about 520 bytes (Ruling 4222)
    for matrix in matrices(svg).values():
        assert matrix[3] == [0, 0, 0, 1, 0]  # the alpha as it is


def test_the_numbers_have_at_most_four_decimals():
    for tint in ("soft", "duo"):
        for _name, values in FILTER.findall(look(session_tint=tint, accent="#d52b1e").picture_filters):
            for value in values.split(" "):
                assert re.fullmatch(r"-?\d+(\.\d{1,4})?", value) and value not in ("-0", "0.0", "1.0"), value


def test_oklab_mix_as_written_out():
    for a, b, share in (("#1f6f5c", "#000000", 0.65), ("#e8a33d", "#ffffff", 0.25), ("#e8a33d", "#cfccc6", 0.1),
                        ("#d52b1e", "#000000", 0.45), ("#0000ff", "#ffffff", 0.5), ("#00ff00", "#000000", 0.9)):
        assert all(math.isclose(x, y, abs_tol=1e-9) for x, y in zip(oklab_mix(a, b, share), lab_mix(a, b, share)))
    assert oklab_mix("#1f6f5c", "#000000", 1) == pytest.approx(channels("#1f6f5c"), abs=1e-6)
    assert oklab_mix("#1f6f5c", "#000000", 0) == pytest.approx((0, 0, 0), abs=1e-6)
    assert all(0 <= c <= 1 for c in oklab_mix("#0000ff", "#ffff00", 0.5))  # clamped


@pytest.mark.parametrize("accent, second", [("#1f6f5c", "#e8a33d"), ("#d52b1e", ""), ("#1f4e8c", "#f2b705"),
                                            ("#6a3d9a", "#ffffff")])
def test_the_duotone_is_the_covers_in_one_matrix(accent, second):
    """Ruling 4222: the cover's duotone is linear in the grey, so one matrix per mode reproduces it,
    in the palette's own colours of each mode (the second colour, else the club colour)."""
    theme = look(session_tint="duo", accent=accent, second_colour=second)
    found = matrices(theme.picture_filters)
    light, dark = theme.light, theme.dark
    assert (light.second == light.accent) is (not second)
    modes = (
        ("pic-tint", lab_mix(light.accent, "#000000", 0.65), lab_mix(light.second, "#ffffff", 0.25), 1.0),
        ("pic-tint-dark", lab_mix(dark.accent, "#000000", 0.45), lab_mix(dark.second, "#cfccc6", 0.10), 0.7),
    )
    for name, deep, pale, dim in modes:
        for rgb in ((0.8, 0.2, 0.2), (0.2, 0.3, 0.9), (0.5, 0.5, 0.5), (0.9, 0.85, 0.7), (0.1, 0.2, 0.1)):
            assert apply(found[name], rgb) == pytest.approx(cover_duotone(rgb, deep, pale, dim), abs=0.6 / 255), (
                name, rgb)


@pytest.mark.parametrize("accent", ["#1f6f5c", "#d52b1e", "#1f4e8c"])
def test_the_soft_tint_is_the_covers_in_one_matrix(accent):
    """Ruling 4222: the colour blend at .35 is linear too while nothing clips; on dark pages the
    picture is dimmed to .85 first, as site.css dims the cover under its layer."""
    theme = look(session_tint="soft", accent=accent)
    found = matrices(theme.picture_filters)
    for name, palette, dim in (("pic-tint", theme.light, 1.0), ("pic-tint-dark", theme.dark, 0.85)):
        for rgb in ((0.8, 0.4, 0.35), (0.3, 0.45, 0.8), (0.5, 0.5, 0.5), (0.6, 0.7, 0.5)):
            assert apply(found[name], rgb) == pytest.approx(
                cover_soft(rgb, channels(palette.accent), dim), abs=0.6 / 255), (name, rgb)


def test_the_matrices_for_the_default_colours():
    """Pinned once, so a change of formula is seen: the club colour #1f6f5c with the second
    colour #e8a33d, light and dark, both tints."""
    duo = matrices(look(session_tint="duo", accent="#1f6f5c", second_colour="#e8a33d").picture_filters)
    soft = matrices(look(session_tint="soft", accent="#1f6f5c", second_colour="#e8a33d").picture_filters)
    theme = look(accent="#1f6f5c", second_colour="#e8a33d")
    deep, pale = lab_mix(theme.light.accent, "#000000", 0.65), lab_mix(theme.light.second, "#ffffff", 0.25)
    for c in range(3):
        k = 1.1 * (1 - deep[c]) * pale[c]
        assert duo["pic-tint"][c] == pytest.approx([k * GREY[0], k * GREY[1], k * GREY[2], 0,
                                                    deep[c] - 0.05 * (1 - deep[c]) * pale[c]], abs=5e-5)
    accent = channels(theme.light.accent)
    lum = sum(w * a for w, a in zip(LUMINOSITY, accent))
    for c in range(3):
        row = [0.65 * (i == c) + 0.35 * LUMINOSITY[i] for i in range(3)]
        assert soft["pic-tint"][c] == pytest.approx([*row, 0, 0.35 * (accent[c] - lum)], abs=5e-5)
        dark = channels(theme.dark.accent)
        offset = 0.35 * (dark[c] - sum(w * a for w, a in zip(LUMINOSITY, dark)))
        assert soft["pic-tint-dark"][c] == pytest.approx([0.85 * v for v in row] + [0, offset], abs=5e-5)


def test_red_and_blue_end_up_close_in_club_colours():
    """Rulings 4210, 4222: a red and a blue photo of the same lightness come out nearly the same."""
    from theming.palette import colour_distance

    def hexed(rgb):
        return "#%02x%02x%02x" % tuple(round(255 * c) for c in rgb)

    red, blue = (0.85, 0.25, 0.2), (0.25, 0.4, 0.95)
    found = matrices(look(session_tint="duo", accent="#1f6f5c", second_colour="#e8a33d").picture_filters)
    for name in found:
        assert colour_distance(hexed(apply(found[name], red)), hexed(apply(found[name], blue))) < 0.03
    assert colour_distance(hexed(red), hexed(blue)) > 0.2


def test_the_filters_follow_the_plan_and_the_previewed_look():
    set_appearance(session_tint="duo")
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards", accent="#aa3300")
    theme = current_theme()
    assert theme.layout == "cards"
    assert theme.picture_filters == picture_filters(theme.light, theme.dark, "duo")  # the plan's colours
    assert theme.picture_filters != look(session_tint="duo").picture_filters
    shown = {name: getattr(stored(), name) for name in LOOK} | {"accent": "#1f4e8c", "edge": "wave"}
    previewed = preview_theme(shown)
    assert previewed.picture_filters == picture_filters(previewed.light, previewed.dark, "duo")
    assert stored().session_tint == "duo"


def test_picture_filters_reads_only_the_palettes():
    """The SVG from the two palettes' accent and second colour alone."""
    plain = Palette(*(["#000000"] * 12), adjusted=False)
    a = Palette(**{**plain.__dict__, "accent": "#1f6f5c", "second": "#e8a33d"})
    b = Palette(**{**a.__dict__, "bg": "#ffffff", "text": "#123456", "header": "#ff0000"})
    for tint in ("soft", "duo"):
        assert picture_filters(a, a, tint) == picture_filters(b, b, tint)
