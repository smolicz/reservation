"""Round 67: a paper feel (Rulings 2301-2309; the builder check, 2321-2326, binds where they
differ; the implementer's own, 2350a onwards)."""
import importlib
import re
from pathlib import Path

import pytest
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.admin import _DIFFERENCES
from theming.look_code import look_code, read_look_code
from theming.models import Appearance, EarlierLook, PlannedLook, SavedStyle

ROOT = Path(__file__).resolve().parent.parent

# --- the choice, the migration and the earlier looks' words (Rulings 2301, 2307, 2323) ----------


def test_paper_is_the_fourth_background():
    field = Appearance._meta.get_field("background")
    assert Appearance.Background.PAPER == "paper"
    assert Appearance.Background.values == ["plain", "tinted", "glow", "paper"]
    assert (field.max_length, field.default) == (10, "plain")
    with translation.override("en"):
        assert str(Appearance.Background.PAPER.label) == "Paper"


def test_the_choice_carries_a_note_for_translators():
    source = (ROOT / "theming/models.py").read_text(encoding="utf-8")
    block = source[source.index("class Background("):source.index("class Font(")]
    note = "# Translators: a choice of page background: the plain page colour with a fine grain, like paper."
    assert block.count("# Translators:") == 2  # the glow's and paper's
    assert block.index(note) < block.index('PAPER = "paper"')
    assert block.index('GLOW = "glow"') < block.index(note)


def test_the_stored_looks_keep_it_as_they_keep_any_value():
    for model in (EarlierLook, SavedStyle, PlannedLook):
        field = model._meta.get_field("background")
        assert (field.max_length, field.choices) == (10, None)


def test_the_migration_changes_only_the_choices():
    migration = importlib.import_module("theming.migrations.0027_background_paper").Migration
    assert migration.dependencies == [("theming", "0026_cover_tint")]
    [operation] = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AlterField", "appearance", "background")
    assert operation.field.choices == [
        ("plain", "Plain"), ("tinted", "Tinted"), ("glow", "Soft glow"), ("paper", "Paper")]
    assert (operation.field.default, operation.field.max_length) == ("plain", 10)
    assert operation.field.verbose_name == "Background"


@pytest.mark.django_db
def test_the_editor_offers_and_saves_it(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    select = re.search(r'<select name="background".*?</select>', html, re.S).group(0)
    assert re.findall(r'<option value="(\w+)"[^>]*>([^<]*)</option>', select)[-1] == ("paper", "Paper")
    response = admin_client.post(CHANGE_URL, form_data(background="paper"), **EN)
    assert response.status_code == 302
    assert Appearance.objects.get().background == "paper"


def test_an_earlier_look_names_paper():
    source = (ROOT / "theming/admin.py").read_text(encoding="utf-8")
    line = source.index('"paper": pgettext_lazy("earlier look", "Paper background")')
    note = source.rindex("# Translators:", 0, line)
    assert "a fine grain" in source[note:line] and source.count("\n", note, line) == 1
    with translation.override("en"):
        assert str(_DIFFERENCES["background"]["paper"]) == "Paper background"
    assert list(_DIFFERENCES["background"]) == ["plain", "tinted", "glow", "paper"]


@pytest.mark.django_db
def test_an_earlier_look_on_paper_says_so(admin_client):
    from tests.test_earlier_looks import MODERN, labels
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "background": "paper"}, used_until=timezone.now())
    assert labels(admin_client) == ["Modern · Club-colour header · Paper background"]


def test_the_look_code_writes_and_reads_paper():
    from tests.test_look_code import DEFAULT
    look = {**DEFAULT, "background": "paper"}
    code = look_code(look)
    assert code == "look2/1f6f5c/-/paper/standard/same/soft/soft/none/light/none/list/standard/auto/straight"
    assert read_look_code(code) == look


# --- the tiles (Rulings 2302, 2303, 2326) -----------------------------------------------------

from xml.etree import ElementTree  # noqa: E402

from django.templatetags.static import static  # noqa: E402
from django.test import Client  # noqa: E402

from theming.palette import PAPER_ALPHA  # noqa: E402

TEXTURES = ROOT / "theming/static/theming/textures"
SVG = "{http://www.w3.org/2000/svg}"
# The file of each scheme, its specks' colour (black on light pages, white on dark ones) and the
# most a speck may cover (Ruling 2303).
TILES = {"paper.svg": (0, PAPER_ALPHA[0]), "paper-dark.svg": (1, PAPER_ALPHA[1])}
ELEMENTS = {"svg", "filter", "feTurbulence", "feColorMatrix", "rect"}


def tile(name):
    return ElementTree.parse(TEXTURES / name).getroot()


def matrix(name) -> list[float]:
    """The colour matrix's twenty numbers, read with a plain regex (Ruling 2326)."""
    text = (TEXTURES / name).read_text(encoding="utf-8")
    [values] = re.findall(r'<feColorMatrix values="([-0-9. ]+)"/>', text)
    return [float(number) for number in values.split()]


def test_there_are_exactly_two_tiles():
    assert sorted(path.name for path in TEXTURES.iterdir()) == ["paper-dark.svg", "paper.svg"]


def test_the_two_numbers_live_once():
    assert PAPER_ALPHA == (0.165, 0.143)


@pytest.mark.parametrize("name", TILES)
def test_a_tile_is_small_and_holds_nothing_but_the_filter(name):
    data = (TEXTURES / name).read_bytes()
    assert len(data) <= 1200
    text = data.decode("utf-8")
    assert "<!DOCTYPE" not in text and "<!ENTITY" not in text and "&" not in text
    root = tile(name)
    assert root.tag == SVG + "svg" and (root.get("width"), root.get("height")) == ("200", "200")
    for element in root.iter():
        assert element.tag.startswith(SVG) and element.tag[len(SVG):] in ELEMENTS, element.tag
        for attribute in element.attrib:
            local = attribute.rsplit("}", 1)[-1].lower()
            assert local not in {"style", "href", "src", "class", "opacity"}, attribute
            assert not local.startswith("on"), attribute


@pytest.mark.parametrize("name", TILES)
def test_a_tile_is_stitched_fractal_noise_over_the_whole_tile(name):
    root = tile(name)
    [filter_] = root.iter(SVG + "filter")
    assert {key: filter_.get(key) for key in ("x", "y", "width", "height")} == {
        "x": "0", "y": "0", "width": "100%", "height": "100%"}  # no margin around the tile
    assert [child.tag[len(SVG):] for child in filter_] == ["feTurbulence", "feColorMatrix"]
    turbulence = filter_[0]
    assert dict(turbulence.attrib) == {"type": "fractalNoise", "baseFrequency": "0.85", "numOctaves": "3",
                                       "stitchTiles": "stitch"}
    [rect] = root.iter(SVG + "rect")
    assert (rect.get("width"), rect.get("height")) == ("100%", "100%")
    assert rect.get("filter") == f"url(#{filter_.get('id')})"


@pytest.mark.parametrize("name", TILES)
def test_the_specks_are_black_or_white_and_cover_at_most_alpha(name):
    colour, alpha = TILES[name]
    values = matrix(name)
    assert len(values) == 20
    rows = [values[i:i + 5] for i in range(0, 20, 5)]
    assert rows[:3] == [[0, 0, 0, 0, colour]] * 3  # every speck one colour, whatever the noise
    s, zero_g, zero_b, zero_a, o = rows[3]
    assert (zero_g, zero_b, zero_a) == (0, 0, 0)
    # alpha = s × R + o: nothing below R = 0.45, then stretched up to s + o at R = 1.
    assert s > 0 and o < 0 and -o / s == pytest.approx(0.45)
    assert s + o == pytest.approx(alpha, abs=1e-9)


def test_the_tried_numbers():
    """Ruling 2303 as tried: light s 0.3, o -0.135; dark s 0.26, o -0.117."""
    assert [matrix(name)[15::4] for name in TILES] == [[0.3, -0.135], [0.26, -0.117]]


@pytest.mark.parametrize("name", TILES)
def test_whitenoise_serves_the_tiles_as_svg(settings, name):
    settings.WHITENOISE_USE_FINDERS = True
    settings.WHITENOISE_AUTOREFRESH = True
    response = Client().get(static(f"theming/textures/{name}"))
    assert response.status_code == 200
    assert response["Content-Type"].startswith("image/svg+xml")
    assert b"".join(response.streaming_content) == (TEXTURES / name).read_bytes()
