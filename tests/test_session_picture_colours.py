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
DEFAULT_CODE = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"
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
from xml.etree import ElementTree  # noqa: E402

from theming.palette import Palette, oklab_mix  # noqa: E402
from theming.theme import Theme, current_theme, picture_filters, picture_tint_of, preview_theme, theme_from  # noqa: E402

GREY = (0.2126, 0.7152, 0.0722)  # CSS grayscale(1)
LUMINOSITY = (0.3, 0.59, 0.11)  # the compositing spec's Lum(), which the color blend uses
REGION = {"x": "0", "y": "0", "width": "1", "height": "1", "color-interpolation-filters": "sRGB"}


def filters(svg: str) -> dict:
    """{filter id: its steps in order}, read from the hidden SVG."""
    return {element.get("id"): list(element) for element in ElementTree.fromstring(svg)}


def matrix(step) -> list:
    """A feColorMatrix step's 4×5 matrix as rows of floats."""
    assert step.tag == "feColorMatrix" and step.get("type") == "matrix", step.tag
    numbers = [float(value) for value in step.get("values").split(" ")]
    assert len(numbers) == 20
    return [numbers[row * 5:row * 5 + 5] for row in range(4)]


def matrices(svg: str) -> dict:
    """{filter id: its feColorMatrix steps, each as a 4×5 matrix}."""
    return {name: [matrix(step) for step in steps] for name, steps in filters(svg).items()}


def apply(matrix, rgb):
    """One matrix on an sRGB colour (channels 0-1), clamped as the browser clamps each step."""
    return tuple(min(1.0, max(0.0, sum(row[i] * rgb[i] for i in range(3)) + row[4])) for row in matrix[:3])


def through(steps, rgb):
    """The matrices one after the other, as the filter runs them."""
    for step in steps:
        rgb = apply(step, rgb)
    return rgb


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
    site.css dims first on dark pages. The blend as the compositing spec writes it: the club
    colour's hue and saturation at the picture's luminosity (SetLum), brought back into the gamut
    towards that luminosity (ClipColor), so that white stays white and black black."""
    def lum(colour):
        return sum(w * c for w, c in zip(LUMINOSITY, colour))

    rgb = [dim * c for c in rgb]
    blend = [a + lum(rgb) - lum(accent) for a in accent]
    level, low, high = lum(blend), min(blend), max(blend)
    if low < 0:
        blend = [level + (c - level) * level / (level - low) for c in blend]
    if high > 1:
        blend = [level + (c - level) * (1 - level) / (high - level) for c in blend]
    return tuple(0.65 * c + 0.35 * b for c, b in zip(rgb, blend))


def look(**fields) -> Theme:
    return theme_from(Appearance(**fields))


def as_the_cover(theme: Theme, tint: str, dark: bool, rgb) -> tuple:
    """What tint.css's cover makes of a colour (channels 0-1) in ``theme``'s colours, on a light or
    a dark page: the models above, in the mode's own club colour and second colour."""
    palette = theme.dark if dark else theme.light
    if tint == "soft":
        return cover_soft(rgb, channels(palette.accent), 0.85 if dark else 1.0)
    deep = lab_mix(palette.accent, "#000000", 0.45 if dark else 0.65)
    pale = lab_mix(palette.second, "#cfccc6" if dark else "#ffffff", 0.10 if dark else 0.25)
    return cover_duotone(rgb, deep, pale, 0.7 if dark else 1.0)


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
    assert svg.endswith("</filter></svg>") and svg.count("<filter ") == 2
    assert list(filters(svg)) == ["pic-tint", "pic-tint-dark"]
    for element in ElementTree.fromstring(svg):
        assert element.tag == "filter" and element.attrib == {"id": element.get("id"), **REGION}
    assert svg.count('color-interpolation-filters="sRGB"') == 2
    assert "display:none" not in svg and "\n" not in svg
    # Ruling 4251d: under 900 (Ruling 4250a's 600 moved): the soft tint's blend is 758 bytes, the
    # duotone in two steps 774 to 788.
    assert len(svg) < 900
    for step in ElementTree.fromstring(svg).iter("feColorMatrix"):
        assert matrix(step)[3] == [0, 0, 0, 1, 0]  # the alpha as it is


def test_the_numbers_have_at_most_four_decimals():
    for tint in ("soft", "duo"):
        svg = look(session_tint=tint, accent="#d52b1e").picture_filters
        numbers = [value for element in ElementTree.fromstring(svg).iter()
                   for name in ("values", "slope", "flood-opacity") for value in element.get(name, "").split()]
        assert numbers
        for value in numbers:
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
def test_the_duotone_is_the_covers_in_two_steps(accent, second):
    """Rulings 4222, 4251b: the grey at contrast 1.1, clamped as the cover's contrast() clamps it,
    then the cover's two colours, in the palette's own colours of each mode (the second colour,
    else the club colour); also at the ends, black, white and the saturated colours."""
    theme = look(session_tint="duo", accent=accent, second_colour=second)
    found = matrices(theme.picture_filters)
    assert (theme.light.second == theme.light.accent) is (not second)
    for name, dark in (("pic-tint", False), ("pic-tint-dark", True)):
        assert len(found[name]) == 2
        for rgb in ((0.8, 0.2, 0.2), (0.2, 0.3, 0.9), (0.5, 0.5, 0.5), (0.9, 0.85, 0.7), (0.1, 0.2, 0.1),
                    (0, 0, 0), (1, 1, 1), (0.02, 0.02, 0.02), (0.98, 0.98, 0.98), (1, 0, 0), (0, 0, 1), (1, 1, 0)):
            assert through(found[name], rgb) == pytest.approx(as_the_cover(theme, "duo", dark, rgb), abs=0.6 / 255), (
                name, rgb)


@pytest.mark.parametrize("accent", ["#1f6f5c", "#d52b1e", "#1f4e8c", "#f2c500"])
def test_the_soft_tint_is_the_covers_blend(accent):
    """Ruling 4251a: the filter paints what tint.css's soft cover paints, the mode's club colour at
    .35 as a `color` blend over the picture, the browser's own blend (one matrix could not clip as
    it does); on dark pages over the picture dimmed to .85 first, the layer not; the picture's alpha
    cuts the colour off. The pixels against the cover's: in Chromium, below."""
    theme = look(session_tint="soft", accent=accent)
    found = filters(theme.picture_filters)
    assert [step.tag for step in found["pic-tint"]] == ["feFlood", "feBlend", "feComposite"]
    assert [step.tag for step in found["pic-tint-dark"]] == ["feComponentTransfer", "feFlood", "feBlend", "feComposite"]
    dimming, *dark = found["pic-tint-dark"]
    assert dimming.attrib == {"in": "SourceGraphic", "result": "dim"}
    assert [(step.tag, step.attrib) for step in dimming] == [
        (f"feFunc{c}", {"type": "linear", "slope": "0.85"}) for c in "RGB"]
    for (flood, blend, cut), palette, picture in ((found["pic-tint"], theme.light, "SourceGraphic"),
                                                  (dark, theme.dark, "dim")):
        assert flood.attrib == {"flood-color": palette.accent, "flood-opacity": "0.35"}
        assert blend.attrib == {"in2": picture, "mode": "color"}  # over the picture, the flood just before
        assert cut.attrib == {"in2": "SourceAlpha", "operator": "in"}


def test_the_cover_models_keep_white_and_black():
    """The models the Chromium tests compare the pictures with (Ruling 4251c): ClipColor keeps a
    white and a black picture white and black under the soft tint, whatever the club colour, and
    the duotone's grey is clamped as contrast() clamps it."""
    for accent in ("#1f6f5c", "#f2c500", "#1b2a5e", "#b4462b"):
        assert cover_soft((1, 1, 1), channels(accent)) == pytest.approx((1, 1, 1))
        for dim in (1.0, 0.85):  # dimmed, white is a light grey, which takes the tint
            assert cover_soft((0, 0, 0), channels(accent), dim) == pytest.approx((0, 0, 0))
    deep, pale = (0.1, 0.2, 0.3), (0.9, 0.8, 0.7)
    assert cover_duotone((1, 1, 1), deep, pale) == pytest.approx(cover_duotone((0.96, 0.96, 0.96), deep, pale))
    assert cover_duotone((0, 0, 0), deep, pale) == pytest.approx(deep)


def test_the_filters_for_the_default_colours():
    """Pinned once, so a change of formula is seen: the club colour #1f6f5c with the second
    colour #e8a33d, light and dark, both tints."""
    duo = matrices(look(session_tint="duo", accent="#1f6f5c", second_colour="#e8a33d").picture_filters)
    soft = look(session_tint="soft", accent="#1f6f5c", second_colour="#e8a33d").picture_filters
    theme = look(accent="#1f6f5c", second_colour="#e8a33d")
    modes = (("pic-tint", theme.light, 0.65, "#ffffff", 0.25, 1.0),
             ("pic-tint-dark", theme.dark, 0.45, "#cfccc6", 0.1, 0.7))
    for name, palette, deep_share, ground, pale_share, dim in modes:
        grey, colours = duo[name]
        assert grey[:3] == [[0.2339, 0.7867, 0.0794, 0, -0.05]] * 3  # contrast(1.1) of grayscale(1)
        assert [1.1 * w for w in GREY] == pytest.approx(grey[0][:3], abs=5e-5)
        deep, pale = lab_mix(palette.accent, "#000000", deep_share), lab_mix(palette.second, ground, pale_share)
        for c in range(3):
            assert colours[c] == pytest.approx([dim * (1 - deep[c]) * pale[c], 0, 0, 0, dim * deep[c]], abs=5e-5)
    assert (theme.light.accent, theme.dark.accent) == ("#1f6f5c", "#499580")  # #599486 before Ruling 4701 (4729)
    region = 'x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB"'
    blend = ('<feFlood flood-color="{}" flood-opacity="0.35"/><feBlend in2="{}" mode="color"/>'
             '<feComposite in2="SourceAlpha" operator="in"/>')
    assert soft == (
        '<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">'
        f'<filter id="pic-tint" {region}>{blend.format("#1f6f5c", "SourceGraphic")}</filter>'
        f'<filter id="pic-tint-dark" {region}><feComponentTransfer in="SourceGraphic" result="dim">'
        + "".join(f'<feFunc{c} type="linear" slope="0.85"/>' for c in "RGB") +
        f'</feComponentTransfer>{blend.format("#499580", "dim")}</filter></svg>')


def test_red_and_blue_end_up_close_in_club_colours():
    """Rulings 4210, 4222: a red and a blue photo of the same lightness come out nearly the same."""
    from theming.palette import colour_distance

    def hexed(rgb):
        return "#%02x%02x%02x" % tuple(round(255 * c) for c in rgb)

    red, blue = (0.85, 0.25, 0.2), (0.25, 0.4, 0.95)
    found = matrices(look(session_tint="duo", accent="#1f6f5c", second_colour="#e8a33d").picture_filters)
    for name in found:
        assert colour_distance(hexed(through(found[name], red)), hexed(through(found[name], blue))) < 0.03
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


# --- the pages: As taken byte for byte, the SVG and the sheet only where pictures are (Rulings
# 4202, 4209, 4223, 4225, 4234; plan task 3) ------------------------------------------------------

from datetime import timedelta  # noqa: E402
from unittest import mock  # noqa: E402

from django.core.cache import cache  # noqa: E402
from django.template import engines  # noqa: E402
from django.templatetags.static import static  # noqa: E402
from django.urls import reverse  # noqa: E402

from signups import views  # noqa: E402
from signups.models import Session  # noqa: E402
from signups.pictures import process, save_picture  # noqa: E402
from tests.factories import jpeg_bytes, make_session, make_signup  # noqa: E402

TEMPLATES = ROOT / "signups/templates/signups"
SHEET_PATH = ROOT / "signups/static/signups/pic-colours.css"
SHEET = f'<link rel="stylesheet" href="{static("signups/pic-colours.css")}">'
SVG_TAG = "{{ theme.picture_filters|safe }}"
HOME_LINK = ("{% if theme.picture_filters %}<link rel=\"stylesheet\" href=\"{% static 'signups/pic-colours.css' %}\">"
             "{% endif %}")
PAGE_LINK = ("{% if picture and theme.picture_filters %}<link rel=\"stylesheet\" "
             "href=\"{% static 'signups/pic-colours.css' %}\">{% endif %}")
# Exactly what this round adds to each template, every piece on a line that was there before.
ADDITIONS = {
    "home.html": (HOME_LINK, SVG_TAG),
    "session_detail.html": (PAGE_LINK, SVG_TAG),
}
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
SVG_START = '<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">'


def source(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


def without_this_round(name: str) -> str:
    text = source(name)
    for addition in ADDITIONS[name]:
        text = text.replace(addition, "")
    return text


def page(client, path="/") -> str:
    response = client.get(path, **EN)
    assert response.status_code == 200, path
    return response.content.decode()


def now_and_before(client, path="/"):
    """The page as served, and as the templates less this round's additions render it."""
    before = {}
    real = views.render

    def spy(request, template_name, context=None, *args, **kwargs):
        name = template_name.rsplit("/", 1)[-1]
        if name in ADDITIONS:
            before["html"] = engines["django"].from_string(without_this_round(name)).render(context, request)
        return real(request, template_name, context, *args, **kwargs)

    with mock.patch.object(views, "render", spy):
        now = page(client, path)
    return CSRF.sub("", now), CSRF.sub("", before["html"])


def head(html):
    return html[:html.index("</head>")]


def with_picture(session: Session, colour="#c82828") -> Session:
    save_picture(session, process(jpeg_bytes((1200, 800), colour=colour)))
    return session


def tinted(tint="none", **fields):
    set_appearance(session_tint=tint, **fields)
    cache.clear()


def test_the_templates_have_the_additions_once_each_on_lines_that_were_there():
    home = source("home.html")
    assert home.count(SVG_TAG) == 1 and home.count(HOME_LINK) == 1
    assert "{% block content %}" + SVG_TAG + "\n" in home  # on the block's own line
    scripts = home[home.index("{% block scripts %}"):]
    scripts = scripts[:scripts.index("{% endblock %}")]
    # After the welcome's sheet and spotlight.css, whose dark rule it outweighs; right before the
    # cover's tint, which stays the block's last (Ruling 4223).
    assert scripts.index("spotlight.css") < scripts.index("welcome.css") < scripts.index(HOME_LINK)
    assert scripts.endswith(HOME_LINK + '{% if theme.cover and theme.cover.tint != "none" %}'
                            "<link rel=\"stylesheet\" href=\"{% static 'signups/tint.css' %}\">{% endif %}")
    detail = source("session_detail.html")
    assert detail.count(SVG_TAG) == 1 and detail.count(PAGE_LINK) == 1
    assert "\n{% if picture %}" + SVG_TAG + '<img class="session-hero' in detail
    scripts = detail[detail.index("{% block scripts %}"):]
    assert scripts[:scripts.index("{% endblock %}")].endswith("{% endif %}" + PAGE_LINK)
    for name in ADDITIONS:
        assert without_this_round(name).count("\n") == source(name).count("\n"), name
    for name in ("_session_row.html", "_spotlight.html", "base.html"):  # untouched (Ruling 4223)
        assert "picture_filters" not in source(name) and "pic-tint" not in source(name) and "pic-colours" not in source(name), name


@pytest.mark.parametrize("layout", ["list", "cards"])
@pytest.mark.parametrize("fields", [
    {}, {"welcome_text": "Hello"}, {"cover_tint": "duo", "welcome_text": "Hello"},
    {"header": "colour", "edge": "wave", "motion": "rise", "month_overview": True},
    {"dark_mode": "on", "buttons": "bold"},
])
def test_as_taken_the_home_page_is_byte_for_byte_as_before(client, layout, fields):
    """Rulings 4209, 4234: with «As taken» every addition renders empty, pictures and all."""
    if fields.get("cover_tint"):
        from tests.test_cover_tint import with_cover

        with_cover(layout=layout, session_tint="none", **fields)
    else:
        tinted(layout=layout, **fields)
    with_picture(make_session(title="Soon", spotlight=True), "#c82828")
    with_picture(make_session(title="Later", starts_at=timezone.now() + timedelta(days=9)), "#2848c8")
    make_session(title="Bare", starts_at=timezone.now() + timedelta(days=10))
    now, before = now_and_before(client)
    assert now == before
    assert "session-thumb" in now and "spotlight-picture" in now
    assert "<svg width=\"0\"" not in now and "pic-colours" not in now and "pic-tint" not in now


@pytest.mark.parametrize("state", ["open", "cancelled", "no picture"])
def test_as_taken_the_session_page_is_byte_for_byte_as_before(client, state):
    session = make_session(title="Basteln")
    if state != "no picture":
        with_picture(session)
    if state == "cancelled":
        session.cancelled_at = timezone.now()
        session.save()
    tinted()
    now, before = now_and_before(client, reverse("session_detail", args=[session.public_id]))
    assert now == before
    assert ("session-hero" in now) is (state != "no picture")
    assert "pic-colours" not in now and "pic-tint" not in now


@pytest.mark.parametrize("tint", ["soft", "duo"])
@pytest.mark.parametrize("layout", ["list", "cards"])
def test_tinted_the_home_page_has_the_svg_and_the_sheet_once(client, tint, layout):
    tinted(tint, layout=layout)
    with_picture(make_session(title="Soon", spotlight=True))
    with_picture(make_session(title="Later", starts_at=timezone.now() + timedelta(days=9)))
    html = page(client)
    svg = current_theme().picture_filters
    assert html.count(svg) == 1 and html.count("<svg width=\"0\"") == 1
    # The first thing in the page's content, before the heading and the pictures.
    assert html.index("<main") < html.index(svg) < html.index("<h1") < html.index('class="spotlight-picture"')
    assert html.count(SHEET) == 1 and SHEET in head(html)
    assert 'class="session-thumb"' in html  # the pictures' own markup as before (Ruling 4223)
    assert "pic-tint" not in html.replace(svg, "")  # no class or attribute names it


@pytest.mark.parametrize("tint", ["soft", "duo"])
def test_tinted_the_home_page_without_pictures_still_has_them(client, tint):
    """Ruling 4223: on the home page whenever tinted (finding the pictures would cost more)."""
    tinted(tint)
    make_session(title="Bare")
    html = page(client)
    assert html.count(current_theme().picture_filters) == 1 and html.count(SHEET) == 1


def sheets(html):
    return re.findall(r'<link rel="stylesheet" href="[^"]*/signups/([\w-]+)\.css">', head(html))


def test_the_sheet_comes_before_the_covers_tint_and_after_the_rest_on_the_home_page(client):
    from tests.test_cover_tint import with_cover

    with_cover(cover_style="tall", cover_tint="duo", layout="cards", month_overview=True, motion="fade",
               welcome_text="Hi", header="colour", edge="curve", session_tint="duo")
    with_picture(make_session(title="Soon", spotlight=True))
    make_session(title="Later", starts_at=timezone.now() + timedelta(days=9))
    assert sheets(page(client)) == ["site", "status", "lines", "cards", "spotlight", "month", "cover", "welcome",
                                    "pic-colours", "tint", "edge", "motion"]
    set_appearance(cover_tint="none", welcome_text="", layout="list", month_overview=False, motion="none",
                   header="light")
    # Round 91: a list with sessions links the compact rows' sheet where cards.css goes (Ruling 4601).
    assert sheets(page(client)) == ["site", "status", "lines", "rows", "spotlight", "cover", "pic-colours"]


@pytest.mark.parametrize("tint", ["soft", "duo"])
def test_tinted_the_session_page_has_them_with_a_picture_only(client, tint):
    tinted(tint, header="colour", edge="wave", buttons="tinted", motion="rise")
    session = with_picture(make_session(title="Basteln"))
    html = page(client, reverse("session_detail", args=[session.public_id]))
    svg = current_theme().picture_filters
    assert html.count(svg) == 1 and html.count(SHEET) == 1
    assert html.index("<main") < html.index(svg + '<img class="session-hero"') < html.index("<h1")
    assert sheets(html)[-4:] == ["pic-colours", "edge", "buttons", "motion"]  # the scripts block's last
    bare = make_session(title="Ohne Bild")
    html = page(client, reverse("session_detail", args=[bare.public_id]))
    assert "pic-colours" not in html and "pic-tint" not in html and "<svg width=\"0\"" not in html


def test_a_cancelled_sessions_page_keeps_its_class(client):
    """Ruling 4205: the sheet leaves the cancelled hero to site.css's grey."""
    tinted("duo")
    session = with_picture(make_session(title="Abgesagt"))
    session.cancelled_at = timezone.now()
    session.save()
    html = page(client, reverse("session_detail", args=[session.public_id]))
    assert '<img class="session-hero is-cancelled"' in html


@pytest.mark.parametrize("tint", ["soft", "duo"])
def test_other_pages_never_have_them(client, tint):
    """Ruling 4202: only the pages with the session pictures; «More sessions» has none."""
    tinted(tint)
    session = with_picture(make_session(title="Basteln"))
    with_picture(make_session(title="Other", starts_at=timezone.now() + timedelta(days=9)))
    signup = make_signup(session)
    for path in ("/privacy/", "/my/", reverse("manage", args=[signup.token]),
                 reverse("signup_sent", args=[session.public_id]), reverse("confirm", args=[signup.token])):
        response = client.get(path, **EN)
        html = response.content.decode()
        assert "pic-colours" not in html and "pic-tint" not in html and "<svg width=\"0\"" not in html, path
    html = page(client, reverse("session_detail", args=[session.public_id]))
    more = html[html.index('class="more-sessions'):] if 'class="more-sessions' in html else ""
    assert "pic-tint" not in more and "session-thumb" not in html


def test_the_poster_and_the_programme_ignore_it(admin_client):
    tinted("duo")
    session = with_picture(make_session())
    for url in (f"/admin/signups/session/{session.pk}/poster/", "/admin/signups/session/programme/"):
        html = page(admin_client, url)
        assert "pic-colours" not in html and "pic-tint" not in html, url


def test_emails_the_manifest_the_pictures_and_the_files_ignore_it(client, settings):
    """Rulings 4202, 4203: the same bytes with and without the tint; the files stay as they are."""
    from signups import link_card, messages
    from signups.share_picture import cover_bytes, share_picture_png
    from tests.test_email_html import DEFAULT_NOTE, fixed_signup

    settings.LANGUAGE_CODE = "en"
    tinted(welcome_text="Hello")
    session = with_picture(make_session(title="Basteln"))
    bare = make_session(title="Ohne Bild", starts_at=timezone.now() + timedelta(days=3))
    signup = fixed_signup()

    def made():
        theme = current_theme()
        large = reverse("session_picture", args=[session.public_id, "large"])
        small = reverse("session_picture", args=[session.public_id, "small"])
        return (messages.build_message(messages.CONFIRM, signup, note=DEFAULT_NOTE).html,
                client.get("/manifest.webmanifest").content,
                share_picture_png(session), share_picture_png(bare), link_card.draw(bare, theme, cover_bytes()),
                b"".join(client.get(large).streaming_content) if client.get(large).streaming
                else client.get(large).content,
                b"".join(client.get(small).streaming_content) if client.get(small).streaming
                else client.get(small).content,
                CSRF.sub("", page(client, reverse("session_detail", args=[bare.public_id]))))

    taken = made()
    for tint in ("soft", "duo"):
        # Not saved through the model: the same updated_at, so the same versions in the URLs.
        Appearance.objects.filter(pk=1).update(session_tint=tint)
        cache.clear()
        assert current_theme().picture_filters
        assert made() == taken, tint


# --- pic-colours.css (Rulings 4224, 4228, 4229) ---------------------------------------------------

from tests.test_card_style import rules  # noqa: E402

SITE_CSS = ROOT / "signups/static/signups/site.css"
SPOTLIGHT_CSS = ROOT / "signups/static/signups/spotlight.css"
PICTURES = ":is(.session-thumb,.spotlight-picture,.session-hero:not(.is-cancelled))"
SCREEN = "@media screen"
DARK_DEVICE = "@media (prefers-color-scheme:dark)"
FORCED = "@media (forced-colors:active)"


def sheet() -> str:
    return SHEET_PATH.read_text(encoding="utf-8")


def specificity(selector: str) -> tuple:
    """(ids, classes, types) of one selector of the kinds these sheets use: :is() and :not()
    count as their most specific argument."""
    def of(part: str) -> tuple:
        total = [0, 0, 0]
        while part:
            if match := re.match(r":(?:is|not)\(((?:[^()]|\([^()]*\))*)\)", part):
                arguments = re.split(r",(?![^()]*\))", match.group(1))
                best = max(of(argument.strip()) for argument in arguments)
                total = [a + b for a, b in zip(total, best)]
            elif match := re.match(r"(?:\.[\w-]+|\[[^\]]+\]|:(?!is\(|not\()[\w-]+)", part):
                total[1] += 1
            elif match := re.match(r"#[\w-]+", part):
                total[0] += 1
            elif match := re.match(r"[a-z][\w-]*", part):
                total[2] += 1
            else:
                match = re.match(r"\s*[>+~]?\s*", part)
            part = part[match.end():]
        return tuple(total)
    return of(selector)


def test_the_specificity_helper():
    assert specificity(':root:not([data-mode="light"]) :is(.session-thumb, .session-hero)') == (0, 3, 0)
    assert specificity(":root " + PICTURES) == (0, 3, 0)
    assert specificity(":root[data-mode=dark] " + PICTURES) == (0, 4, 0)
    assert specificity(".cover img") == (0, 1, 1)


def test_the_sheet_within_its_cap_and_its_name():
    """Ruling 4224: at most 900 bytes; a name the cover's tests look for on other pages it is not."""
    assert 0 < SHEET_PATH.stat().st_size <= 900
    assert "tint.css" not in SHEET_PATH.name and "cover.css" not in SHEET_PATH.name


def test_every_rule_is_on_screen_and_names_the_three_pictures():
    found = rules(sheet())
    assert len(found) == 6 and all(context[0] == SCREEN for context, _s, _d in found)
    assert all(selector.endswith(" " + PICTURES) for _c, selector, _d in found)
    css = re.sub(r"/\*.*?\*/", "", sheet(), flags=re.S)
    assert css.count(":not(.is-cancelled)") == 6  # the cancelled hero keeps site.css's grey (Ruling 4205)
    assert "!important" not in css and "print" not in css and "z-index" not in css and "@supports" not in css
    assert not re.search(r"\b(?:left|right)\b", css)


def test_the_tint_light_and_dark():
    """Ruling 4228: the light filter at the root; the dark one where site.css dims the pictures,
    «always dark» and a dark device that is not «always light»."""
    found = [(context, selector, declarations) for context, selector, declarations in rules(sheet())]
    assert found[:3] == [
        ((SCREEN,), ":root " + PICTURES, [("filter", "url(#pic-tint)")]),
        ((SCREEN,), ":root[data-mode=dark] " + PICTURES, [("filter", "url(#pic-tint-dark)")]),
        ((SCREEN, DARK_DEVICE), ":root:not([data-mode=light]) " + PICTURES, [("filter", "url(#pic-tint-dark)")]),
    ]


def test_forced_colours_show_the_pictures_as_taken():
    """Ruling 4229: none on light pages, today's .85 on dark ones; after the tint's rules."""
    found = rules(sheet())[3:]
    assert found == [
        ((SCREEN, FORCED), ":root " + PICTURES, [("filter", "none")]),
        ((SCREEN, FORCED), ":root[data-mode=dark] " + PICTURES, [("filter", "brightness(.85)")]),
        ((SCREEN, FORCED, DARK_DEVICE), ":root:not([data-mode=light]) " + PICTURES, [("filter", "brightness(.85)")]),
    ]
    assert sheet().index(FORCED) > sheet().rindex("url(#pic-tint-dark)")


def test_the_dark_rules_outweigh_site_css_and_spotlight_css():
    """Ruling 4235 (5): a rule as plain as .session-thumb would lose to the dimming on dark pages.
    The light rule at their (0,3,0) and later in the page; the dark ones above it."""
    site = SITE_CSS.read_text(encoding="utf-8")
    spotlight = SPOTLIGHT_CSS.read_text(encoding="utf-8")
    dimming = [':root:not([data-mode="light"]) :is(.session-thumb, .session-hero)',
               ':root[data-mode="dark"] :is(.session-thumb, .session-hero)']
    for selector in dimming:
        assert selector + " { filter: brightness(.85); }" in site
    for selector in (':root:not([data-mode="light"]) .spotlight-picture', ':root[data-mode="dark"] .spotlight-picture'):
        assert selector + " { filter: brightness(.85); }" in spotlight
        dimming.append(selector)
    theirs = max(specificity(selector) for selector in dimming)
    assert theirs == (0, 3, 0)
    found = rules(sheet())
    assert specificity(found[0][1]) == theirs
    assert all(specificity(selector) > theirs for _c, selector, _d in found if selector.startswith(":root[")
               or selector.startswith(":root:not"))
    # The cancelled hero's grey: site.css's rules at (0,2,0) and (0,4,0), never matched by these.
    assert ".session-hero.is-cancelled { filter: grayscale(1); }" in site


# --- in Chromium (Rulings 4204, 4205, 4208, 4210, 4227-4229; plan task 4) -----------------------

import base64  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402

from tests.test_organisers_pages_tidy import needs_chromium, site  # noqa: E402
from tests.test_the_session_page import played  # noqa: E402

RED, BLUE = "#c82828", "#2848c8"
ACCENT, SECOND = "#1f6f5c", "#e8a33d"
# Each picture of the page, in the media asked for, with its pixels; once every picture has
# loaded (the lazy ones too) and been decoded.
SHOOT = r"""
await page.emulateMedia(MEDIA);
await page.evaluate(async () => {
  for (const img of document.images) img.loading = "eager";
  await Promise.all([...document.images].map((img) => img.decode().catch(() => null)));
});
await page.waitForTimeout(100);
const shots = [];
for (const handle of await page.$$(".session-thumb, .spotlight-picture, .session-hero")) {
  const info = await handle.evaluate((img) => ({ kind: img.className, src: img.getAttribute("src"),
    shown: getComputedStyle(img).display !== "none" && img.complete && img.naturalWidth > 0,
    filter: getComputedStyle(img).filter }));
  info.png = info.shown ? (await handle.screenshot()).toString("base64") : null;
  shots.push(info);
}
return shots;
"""


def shoot(media: dict) -> str:
    return SHOOT.replace("MEDIA", json.dumps(media))


def middle(png: str) -> tuple:
    """The mean colour of a picture's middle, 0-255 (away from the date tile on its edge)."""
    from PIL import Image

    image = Image.open(io.BytesIO(base64.b64decode(png))).convert("RGB")
    x, y = image.width // 2, image.height // 2
    pixels = [image.getpixel((x + dx, y + dy)) for dx in range(-4, 5) for dy in range(-4, 5)]
    return tuple(sum(p[i] for p in pixels) / len(pixels) for i in range(3))


def lab_distance(a, b) -> float:
    from theming.palette import colour_distance

    return colour_distance(*("#%02x%02x%02x" % tuple(round(c) for c in rgb) for rgb in (a, b)))


def close(a, b, within) -> bool:
    return all(abs(x - y) <= within for x, y in zip(a, b))


def picture_sites(client, sessions, extra_urls=()) -> dict:
    """The pages and their files, the pictures' two sizes added (the browser picks one)."""
    urls = ["/", *extra_urls]
    found = site(client, urls)
    for session in sessions:
        for size in ("small", "large"):
            url = reverse("session_picture", args=[session.public_id, size])
            found[url] = {"body": base64.b64encode(client.get(url).content).decode(), "type": "image/jpeg"}
    return found


def pictured_sessions():
    red = with_picture(make_session(title="Rot", spotlight=True), RED)
    blue = with_picture(make_session(title="Blau", starts_at=timezone.now() + timedelta(days=8)), BLUE)
    other = with_picture(make_session(title="Auch rot", starts_at=timezone.now() + timedelta(days=9)), RED)
    gone = with_picture(make_session(title="Abgesagt", starts_at=timezone.now() + timedelta(days=10)), RED)
    gone.cancelled_at = timezone.now()
    gone.save()
    return red, blue, other, gone


# (name, the stored dark mode, the device's scheme, forced colours, print)
CONDITIONS = [
    ("light", "auto", "light", False, False),
    ("dark device", "auto", "dark", False, False),
    ("always dark", "on", "light", False, False),
    ("always light on a dark device", "off", "dark", False, False),
    ("forced light", "auto", "light", True, False),
    ("forced dark", "auto", "dark", True, False),
    ("forced always dark", "on", "light", True, False),
    ("print", "auto", "light", False, True),
]


@needs_chromium
def test_in_chromium_the_pictures_take_the_tint_where_the_spec_says(client):
    """4236 c: every session picture of the home page and the session pages, as taken, soft and in
    club colours, in each condition; compared with the as-taken page in the same condition."""
    red, blue, other, gone = pictured_sessions()
    colour_of = {red.public_id: RED, blue.public_id: BLUE, other.public_id: RED, gone.public_id: RED}
    pages = [reverse("session_detail", args=[session.public_id]) for session in (red, blue, gone)]
    sites, visits = {}, []
    for tint in TINTS:
        for dark_mode in ("auto", "on", "off"):
            tinted(tint, accent=ACCENT, second_colour=SECOND, layout="cards", dark_mode=dark_mode)
            sites[tint, dark_mode] = picture_sites(client, (red, blue, other, gone), pages)
    for tint in TINTS:
        for name, dark_mode, scheme, forced, printed in CONDITIONS:
            media = {"colorScheme": scheme, "forcedColors": "active" if forced else "none",
                     "media": "print" if printed else "screen"}
            for url in ["/", *pages]:
                visits.append({"site": f"{tint} {dark_mode}", "url": url, "width": 1280, "height": 900,
                               "play": shoot(media), "key": (tint, name, url)})
    named = {f"{tint} {dark_mode}": files for (tint, dark_mode), files in sites.items()}
    seen = {}
    for visit, shots in zip(visits, played(named, [{k: v for k, v in visit.items() if k != "key"} for visit in visits])):
        for shot in shots:
            public_id = shot["src"].split("/")[2]
            kind = shot["kind"].split(" ")[0] + (" cancelled" if "is-cancelled" in shot["kind"] else "")
            seen[visit["key"] + (kind, public_id)] = (middle(shot["png"]) if shot["png"] else None, shot["filter"])

    def pixel(tint, condition, url, kind, session):
        return seen[(tint, condition, url, kind, session.public_id)][0]

    source = {colour: tuple(255 * c for c in channels(colour)) for colour in (RED, BLUE)}
    home = "/"
    # As taken: the files' own colours on light pages, the dimming of today on dark ones.
    for kind, session in (("spotlight-picture", red), ("session-thumb", blue), ("session-thumb", other)):
        assert close(pixel("none", "light", home, kind, session), source[colour_of[session.public_id]], 4)
    # On light pages: the cover's tint of the as-taken pixels (Ruling 4251c), in Club colours red
    # and blue nearly the same.
    theme = look(accent=ACCENT, second_colour=SECOND)
    for tint in ("soft", "duo"):
        for kind, session in (("spotlight-picture", red), ("session-thumb", blue), ("session-thumb", other)):
            drawn = [c / 255 for c in pixel("none", "light", home, kind, session)]
            expected = tuple(255 * c for c in as_the_cover(theme, tint, False, drawn))
            assert close(pixel(tint, "light", home, kind, session), expected, 3), (tint, kind)
    taken = lab_distance(pixel("none", "light", home, "session-thumb", blue),
                         pixel("none", "light", home, "session-thumb", other))
    soft = lab_distance(pixel("soft", "light", home, "session-thumb", blue),
                        pixel("soft", "light", home, "session-thumb", other))
    duo = lab_distance(pixel("duo", "light", home, "session-thumb", blue),
                       pixel("duo", "light", home, "session-thumb", other))
    assert duo < 0.03 < soft < taken, (duo, soft, taken)
    assert lab_distance(pixel("duo", "light", home, "spotlight-picture", red),
                        pixel("duo", "light", home, "session-thumb", blue)) < 0.03
    # Dark pages: a dark device and «always dark» take the cover's tint on dark pages (the duotone
    # dimmed to .7, the picture under the soft tint to .85); «always light» on a dark device keeps
    # the light one.
    for tint in ("soft", "duo"):
        for condition, dark in (("dark device", True), ("always dark", True), ("always light on a dark device", False)):
            for kind, session in (("spotlight-picture", red), ("session-thumb", blue), ("session-thumb", other)):
                drawn = [c / 255 for c in pixel("none", "light", home, kind, session)]
                expected = tuple(255 * c for c in as_the_cover(theme, tint, dark, drawn))
                assert close(pixel(tint, condition, home, kind, session), expected, 3), (tint, condition, kind)
    # Forced colours and print: exactly the as-taken page's pixels, dimmed as today on dark pages.
    for tint in ("soft", "duo"):
        for condition in ("forced light", "forced dark", "forced always dark", "print"):
            for url in [home, *pages]:
                for key, (found, _filter) in seen.items():
                    if key[:3] == (tint, condition, url):
                        taken_key = ("none",) + key[1:]
                        assert found == seen[taken_key][0], key
    dimmed = pixel("none", "forced dark", home, "session-thumb", blue)
    assert close(dimmed, tuple(0.85 * c for c in pixel("none", "light", home, "session-thumb", blue)), 3)
    page_of = dict(zip((red, blue, gone), pages))
    assert pixel("duo", "print", page_of[red], "session-hero", red) is not None  # the hero prints
    assert pixel("duo", "print", home, "session-thumb", blue) is None  # the thumbs never did
    # The cancelled hero stays grey, whatever the tint, light and dark.
    for tint in ("soft", "duo"):
        for condition in ("light", "dark device", "always dark"):
            found = pixel(tint, condition, page_of[gone], "session-hero cancelled", gone)
            assert found == pixel("none", condition, page_of[gone], "session-hero cancelled", gone)
            assert max(found) - min(found) < 2  # grey
    # A thumb and its hero wear the same colours, so the flight to the page has no jump (4227).
    for tint in ("soft", "duo"):
        for condition in ("light", "dark device"):
            assert close(pixel(tint, condition, home, "session-thumb", blue),
                         pixel(tint, condition, page_of[blue], "session-hero", blue), 3)


# From a card to its page (Ruling 476), the flight held in its middle: the picture's group, where
# it is then, and the window. From a real server: with Playwright's answered requests Chromium
# skips the page's view transition now and then.
FLY = r"""
await page.goto(base + "/");
await page.evaluate(async () => {
  for (const img of document.images) img.loading = "eager";
  await Promise.all([...document.images].map((img) => img.decode().catch(() => null)));
});
await page.addInitScript(() => {
  addEventListener("pagereveal", (event) => {
    if (!event.viewTransition) { window.flight = "none"; return; }
    event.viewTransition.ready.then(() => {
      for (const animation of document.getAnimations()) { animation.pause(); animation.currentTime = 125; }
      window.flight = "held";
    });
  });
});
const link = page.locator(`a.session-card[href="/s/${data.id}/"]`);
await link.scrollIntoViewIfNeeded();
await link.click();
await settle(() => window.flight !== undefined);
const group = await page.evaluate((id) => {
  const style = getComputedStyle(document.documentElement, `::view-transition-group(pic-${id})`);
  const at = new DOMMatrixReadOnly(style.transform);  // the group's top left in the window
  return { flight: window.flight, x: at.e, y: at.f, width: parseFloat(style.width), height: parseFloat(style.height) };
}, data.id);
group.png = (await page.screenshot()).toString("base64");
return group;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_in_chromium_the_flight_to_the_page_keeps_the_tint(live_server, admin_client):
    """Rulings 4227, 476: the card's picture flies to the session page tinted, never as taken."""
    from PIL import Image

    from tests.test_previews_follow_the_form import in_chromium

    blue = with_picture(make_session(title="Blau", starts_at=timezone.now() + timedelta(days=8)), BLUE)
    with_picture(make_session(title="Rot", starts_at=timezone.now() + timedelta(days=9)), RED)
    middles = {}
    for tint in ("none", "duo"):
        tinted(tint, accent=ACCENT, second_colour=SECOND, layout="cards")
        group = in_chromium(live_server, admin_client, FLY, id=blue.public_id)
        assert group["flight"] == "held" and group["width"] > 100 and group["height"] > 60, group
        image = Image.open(io.BytesIO(base64.b64decode(group["png"]))).convert("RGB")
        x, y = round(group["x"] + group["width"] / 2), round(group["y"] + group["height"] / 2)
        pixels = [image.getpixel((x + dx, y + dy)) for dx in range(-4, 5) for dy in range(-4, 5)]
        middles[tint] = tuple(sum(p[i] for p in pixels) / len(pixels) for i in range(3))
    theme = look(accent=ACCENT, second_colour=SECOND)
    expected = tuple(255 * c for c in as_the_cover(theme, "duo", False, [c / 255 for c in middles["none"]]))
    assert close(middles["duo"], expected, 6), (middles, expected)
    assert lab_distance(middles["duo"], middles["none"]) > 0.15


# Each mix as a square, side by side, drawn by the browser.
MIXES = r"""
await page.setContent(`<body style="margin:0;display:flex">${MIXES.map((mix) =>
  `<div style="width:10px;height:10px;background:color-mix(in oklab, ${mix[0]} ${mix[2] * 100}%, ${mix[1]})"></div>`
).join("")}</body>`);
return (await page.screenshot({ clip: { x: 0, y: 0, width: MIXES.length * 10, height: 10 } })).toString("base64");
"""


@needs_chromium
def test_in_chromium_oklab_mix_is_the_browsers_color_mix():
    """4236 b: the filters' colours are the ones tint.css has the browser mix, within 2/255."""
    from PIL import Image

    mixes = []
    for accent, second in (("#1f6f5c", "#e8a33d"), ("#d52b1e", ""), ("#1f4e8c", "#f2b705"), ("#6a3d9a", "#ffffff")):
        theme = look(accent=accent, second_colour=second)
        mixes += [(theme.light.accent, "#000000", 0.65), (theme.light.second, "#ffffff", 0.25),
                  (theme.dark.accent, "#000000", 0.45), (theme.dark.second, "#cfccc6", 0.1)]
    blank = {"/": {"body": base64.b64encode(b"<!doctype html><title>Mixes</title>").decode(), "type": "text/html"}}
    [png] = played({"blank": blank}, [{"site": "blank", "url": "/", "width": 800, "height": 100,
                                        "play": MIXES.replace("MIXES", json.dumps(mixes))}])
    image = Image.open(io.BytesIO(base64.b64decode(png))).convert("RGB")
    for index, (a, b, share) in enumerate(mixes):
        drawn = image.getpixel((index * 10 + 5, 5))
        assert close(drawn, tuple(255 * c for c in oklab_mix(a, b, share)), 2), (a, b, share, drawn)


# --- the pictures beside the cover (Ruling 4251c) -------------------------------------------------

# A lossless test card: every grey from 0 to 255, then black, white, the primaries and the
# secondaries, and the yellow and the navy club colours; 10 px patches, 32 to a row, drawn at their
# own size, so that each patch's centre is the file's colour.
PATCH, COLUMNS = 10, 32
PATCHES = ([(grey, grey, grey) for grey in range(256)] + [(0, 0, 0), (255, 255, 255)]
           + [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (0, 255, 255), (255, 0, 255)]
           + [(242, 197, 0), (27, 42, 94)])
# The default club colour, a light one, a dark one, and a club colour with a second colour.
AGAINST_THE_COVER = {"default": {}, "yellow": {"accent": "#f2c500"}, "navy": {"accent": "#1b2a5e"},
                     "two colours": {"accent": "#b4462b", "second_colour": "#2f5d8a"}}
# The cover and the hero side by side, once every picture is decoded.
BESIDE = r"""
await page.evaluate(async () => Promise.all([...document.images].map((img) => img.decode())));
await page.waitForTimeout(100);
const shots = {};
for (const [name, selector] of [["cover", ".cover"], ["hero", ".session-hero"]]) {
  shots[name] = (await page.locator(selector).screenshot()).toString("base64");
}
return shots;
"""


def card_png() -> bytes:
    from PIL import Image

    image = Image.new("RGB", (COLUMNS * PATCH, -(-len(PATCHES) // COLUMNS) * PATCH))
    for index, colour in enumerate(PATCHES):
        x, y = index % COLUMNS * PATCH, index // COLUMNS * PATCH
        image.paste(colour, (x, y, x + PATCH, y + PATCH))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def beside_the_cover(theme: Theme, tint: str, width: int, height: int) -> str:
    """The card as tint.css's cover and as a session's large picture, with the page's own CSS,
    site.css, pic-colours.css and tint.css in the home page's order, and the theme's filters."""
    sheets = "".join(f'<link rel="stylesheet" href="{static(f"signups/{name}")}">'
                     for name in ("site.css", "pic-colours.css", "tint.css"))
    size = (f"display:block;width:{width}px;height:{height}px;aspect-ratio:auto;object-fit:fill;"
            "border-radius:0;margin:0")
    return (f'<!doctype html><html data-mode="{theme.mode}"><head><style>{theme.page_css}</style>{sheets}'
            f"<style>body{{margin:0}}</style></head><body>{theme.picture_filters}"
            f'<div class="cover cover-{tint}" style="{size}"><img src="/card.png" alt=""></div>'
            f'<img class="session-hero" src="/card.png" alt="" style="{size}"></body></html>')


@needs_chromium
def test_in_chromium_the_pictures_match_the_cover_at_every_tone():
    """Ruling 4251c: the session picture is the cover's tint, also where the cover's own drawing
    clips (the `color` blend's ClipColor, the contrast's clamp): every patch's centre within 3/255
    of the cover's, for four looks, light and dark, both tints. The cover is the models' above
    within 3/255 too, at every patch, so the other tests may compare with them."""
    from django.contrib.staticfiles import finders
    from PIL import Image

    card = card_png()
    width, height = Image.open(io.BytesIO(card)).size
    files = {static(f"signups/{name}"): {"path": finders.find(f"signups/{name}"), "type": "text/css"}
             for name in ("site.css", "pic-colours.css", "tint.css")}
    files["/card.png"] = {"body": base64.b64encode(card).decode(), "type": "image/png"}
    sites, visits, themes = {}, [], {}
    for look_name, fields in AGAINST_THE_COVER.items():
        for dark_mode in ("off", "on"):
            for tint in ("soft", "duo"):
                theme = theme_from(Appearance(session_tint=tint, cover_tint=tint, dark_mode=dark_mode, **fields))
                case = f"{look_name} {theme.mode} {tint}"
                themes[case] = theme, tint
                page = beside_the_cover(theme, tint, width, height).encode()
                sites[case] = files | {"/": {"body": base64.b64encode(page).decode(), "type": "text/html"}}
                visits.append({"site": case, "url": "/", "width": width + 40, "height": 2 * height + 40,
                               "play": BESIDE})
    assert len(visits) == 16
    worst, failing, unlike_the_models = {}, [], []
    for visit, shots in zip(visits, played(sites, visits)):
        theme, tint = themes[visit["site"]]
        cover, hero = (Image.open(io.BytesIO(base64.b64decode(shots[name]))).convert("RGB")
                       for name in ("cover", "hero"))
        assert cover.size == hero.size == (width, height), visit["site"]
        found, tinted_at_all = [], 0
        for index, colour in enumerate(PATCHES):
            centre = (index % COLUMNS * PATCH + PATCH // 2, index // COLUMNS * PATCH + PATCH // 2)
            drawn, picture = cover.getpixel(centre), hero.getpixel(centre)
            found.append((max(abs(a - b) for a, b in zip(drawn, picture)), colour, drawn, picture))
            modelled = [255 * c for c in as_the_cover(theme, tint, theme.mode == "dark", [c / 255 for c in colour])]
            if not close(drawn, modelled, 3):
                unlike_the_models.append((visit["site"], colour, drawn, modelled))
            tinted_at_all = max(tinted_at_all, max(abs(a - b) for a, b in zip(drawn, colour)))
        assert tinted_at_all > 40, visit["site"]  # the cover is tinted: not a comparison of two plain cards
        worst[visit["site"]] = max(found)
        failing += [(visit["site"], *patch) for patch in found if patch[0] > 3]
    assert not failing, (len(failing), worst)
    assert not unlike_the_models, unlike_the_models[:5]


# --- the editor's previews (Rulings 4207, 4233, 4241, 4243; plan task 5) --------------------------

from html import unescape  # noqa: E402
from urllib.parse import parse_qs, urlsplit  # noqa: E402

from theming.admin import _CHOICES, preview_appearance  # noqa: E402

PREVIEW_URL = "/admin/theming/appearance/preview/"
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"


def test_the_preview_checks_it_against_the_three_values():
    assert _CHOICES["session_tint"] == ["none", "soft", "duo"]


def test_the_preview_follows_a_valid_parameter_and_keeps_the_saved_tint_otherwise():
    assert preview_appearance({}).session_tint == "none"
    set_appearance(session_tint="soft")
    assert preview_appearance({}).session_tint == "soft"  # the saved tint
    for tint in TINTS:
        assert preview_appearance({"session_tint": tint}).session_tint == tint
    for odd in ("", "sepia", "DUO", "duo "):
        assert preview_appearance({"session_tint": odd}).session_tint == "soft", odd
    assert preview_appearance({"cover_tint": "duo"}).session_tint == "soft"  # the cover's is its own
    assert stored().session_tint == "soft"  # nothing saved


def preview(client, url=PREVIEW_URL, **params):
    response = client.get(url, params, **EN)
    assert response.status_code == 200
    return response.content.decode()


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_the_home_preview_draws_the_chosen_tint(admin_client, mode):
    """Ruling 4207: the real first sessions, an example's picture among them, in the chosen colours."""
    set_appearance(layout="cards")  # saved as taken
    with_picture(make_session(title="Soon", is_example=True))
    html = preview(admin_client, mode=mode)
    assert "session-thumb" in html and "pic-colours" not in html and "pic-tint" not in html
    for tint in ("soft", "duo"):
        html = preview(admin_client, mode=mode, session_tint=tint)
        svg = theme_from(preview_appearance({"session_tint": tint})).picture_filters
        assert html.count(svg) == 1 and SHEET in head(html), tint
        assert f'<html lang="en" data-mode="{mode}"' in html
    set_appearance(session_tint="duo")
    assert SHEET in head(preview(admin_client, mode=mode))  # the saved tint without the parameter
    assert "pic-colours" not in preview(admin_client, mode=mode, session_tint="none")


def test_the_session_page_preview_has_no_picture_to_tint(admin_client):
    """Ruling 4243: its sample session has no picture, so nothing of this round shows there."""
    html = preview(admin_client, page="session", session_tint="duo")
    assert "session-hero" not in html and "pic-colours" not in html and "pic-tint" not in html


def test_the_email_preview_ignores_it(admin_client):
    set_appearance()
    plain = preview(admin_client, EMAIL_PREVIEW_URL)
    assert preview(admin_client, EMAIL_PREVIEW_URL, session_tint="duo") == plain
    assert "pic-" not in plain


def preview_sources(html):
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(PREVIEW_URL + "?")]
    emails = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(EMAIL_PREVIEW_URL + "?")]
    assert len(pages) == 2 and len(emails) == 1
    return pages, emails[0]


@pytest.mark.parametrize("tint", TINTS)
def test_the_previews_open_with_the_saved_tint(admin_client, tint):
    set_appearance(session_tint=tint)
    pages, email = preview_sources(admin_client.get(CHANGE_URL, **EN).content.decode())
    assert all(query["session_tint"] == [tint] for query in pages)
    assert "session_tint" not in email


def test_after_a_failed_save_the_previews_open_with_the_typed_tint(admin_client):
    set_appearance()
    response = admin_client.post(CHANGE_URL, form_data(session_tint="duo", accent="nonsense"), **EN)
    assert response.status_code == 200
    pages, _email = preview_sources(response.content.decode())
    assert all(query["session_tint"] == ["duo"] for query in pages)
    assert stored().session_tint == "none"


# The one name the script gains (Rulings 4233, 4241): sent with the cover's choices and the
# welcome's style, and a change reloads the previews as theirs does.
COVERS = ('\n  const covers = ["cover_style", "cover_tint", "welcome_style", "session_tint"].map((name) => '
          'form.elements[name]).filter(Boolean); // not looks (Rulings 1402, 1802, 2702)\n')


def test_the_script_sends_it_with_the_covers_choices():
    script = SCRIPT.read_text(encoding="utf-8")
    assert COVERS in script
    assert script.count("session_tint") == 1
    assert "for (const field of covers) {\n        params.set(field.name, field.value);" in script
    assert "for (const field of covers) {\n    field.addEventListener(\"change\", reloadPreviews);" in script


def test_the_script_within_its_new_cap():
    """Ruling 4241: raised from 17550 for the one name, 16 bytes."""
    assert len(SCRIPT.read_bytes()) == 17556 <= 17600  # round 94's radio groups, Ruling 4960a (round 88's name, 4370a)
