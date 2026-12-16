"""Round 67: a paper feel (Rulings 2301-2309; the builder check, 2321-2326, binds where they
differ; the implementer's own, 2350a onwards)."""
import importlib
import re
from dataclasses import replace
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


# --- the palettes on paper (Rulings 2305, 2322) -----------------------------------------------

from collections import Counter  # noqa: E402
from itertools import product  # noqa: E402

from tests.test_soft_glow import COLOURS, GLOW_COLOURS, GRID, NEEDS  # noqa: E402
from theming.palette import (  # noqa: E402
    BLACK, DARK_BG, LIGHT_BG, TEXT_MIN, UI_MIN, WHITE, _luminance, build_palettes, contrast, mix, step_until,
)

# (towards, alpha) of the light palette, then the dark one's: the grain's specks and their most.
GRAIN = ((BLACK, PAPER_ALPHA[0]), (WHITE, PAPER_ALPHA[1]))


def extreme(palette, towards, alpha) -> str:
    """The grain's strongest pixel: the specks' colour over the page at ``alpha``."""
    return mix(towards, palette.bg, alpha)


def short_of_the_grain(palette, towards, alpha) -> list:
    """Every colour on the page that falls short of its ratio against the cards, the page or the
    grain's strongest pixel, or whose luminance lies between the page's and that pixel's (then the
    two would not bound it). As round 59's short_of_the_box, with the grain for the glow's box."""
    strongest = extreme(palette, towards, alpha)
    low, high = sorted((_luminance(palette.bg), _luminance(strongest)))
    short = []
    for name, minimum in NEEDS.items():
        colour = getattr(palette, name)
        if min(contrast(colour, background) for background in (palette.card, palette.bg, strongest)) < minimum or (
                low < _luminance(colour) < high):
            short.append((name, colour))
    return short


@pytest.mark.parametrize("base, towards, alpha", [(LIGHT_BG, BLACK, PAPER_ALPHA[0]), (DARK_BG, WHITE, PAPER_ALPHA[1])])
def test_every_pixel_of_the_grain_lies_between_the_page_and_the_extreme(base, towards, alpha):
    """A browser draws a speck as the page with the specks' colour over it at the tile's alpha,
    8 bits wide; the tile's alpha never passes s + o, so every pixel lies between the page and
    mix(specks, page, alpha), and the two bound every pixel's luminance."""
    strongest = mix(towards, base, alpha)
    low, high = sorted((_luminance(base), _luminance(strongest)))
    for step in range(int(alpha * 255) + 1):
        pixel = mix(towards, base, step / 255)
        assert low <= _luminance(pixel) <= high, pixel


@pytest.mark.parametrize("accent, second", GLOW_COLOURS)
def test_every_colour_on_the_page_reads_on_the_grain(accent, second):
    for palette, plain, (towards, alpha) in zip(
        build_palettes(accent, second=second or None, paper=True), build_palettes(accent, second=second or None),
        GRAIN,
    ):
        assert palette.bg == plain.bg  # the plain page under the grain
        assert short_of_the_grain(palette, towards, alpha) == []
        # The rule each follows on a plain page, with the grain's strongest pixel as a background
        # too (Ruling 2322): the link from the club colour, the edges from theirs.
        backgrounds = [palette.card, palette.bg, extreme(palette, towards, alpha)]
        assert palette.link == step_until(accent, towards, backgrounds)
        assert palette.text == step_until(plain.text, towards, backgrounds)
        assert palette.muted == step_until(plain.muted, towards, backgrounds)
        assert palette.border == step_until(plain.border, towards, backgrounds, UI_MIN)
        assert palette.edge == step_until(plain.accent, towards, backgrounds, UI_MIN)
        assert palette.second_edge == step_until(plain.second, towards, backgrounds, UI_MIN)


@pytest.mark.parametrize("red", range(0, 256, 17))
def test_every_colour_of_the_17_step_grid_reads_on_the_grain(red):
    """The 4096 colours of round 59's 17-step grid as the club colour, light and dark."""
    for green, blue in product(range(0, 256, 17), repeat=2):
        accent = "#%02x%02x%02x" % (red, green, blue)
        for palette, (towards, alpha) in zip(build_palettes(accent, paper=True), GRAIN):
            assert short_of_the_grain(palette, towards, alpha) == [], accent


def test_the_rest_of_the_palette_is_the_plain_ones():
    """The page, the cards, the buttons, the header and its pattern and the second colour keep
    their colours: all but the page are opaque and above the grain, and the page is under it."""
    kept = ("bg", "card", "accent", "on_accent", "header", "on_header", "pattern", "second", "on_second",
            "glow_a", "glow_b")
    for (accent, second), header in product(GLOW_COLOURS, (False, True)):
        for paper, plain in zip(build_palettes(accent, False, header, second or None, paper=True),
                                build_palettes(accent, False, header, second or None)):
            assert {name: getattr(paper, name) for name in kept} == {name: getattr(plain, name) for name in kept}


def test_adjusted_keeps_its_meaning_with_the_papers_link():
    for accent, second in GLOW_COLOURS:
        light, dark = build_palettes(accent, second=second or None, paper=True)
        assert light.adjusted == (light.accent != accent or light.link != accent)
        assert dark.adjusted == (dark.link != accent)


def test_the_default_colour_on_paper():
    """Ruling 2322 as measured: the light muted text, border and link one shade darker; in dark
    only the link moves, and Alpine's second colour's edge."""
    light, dark = build_palettes("#1f6f5c", paper=True)
    plain_light, plain_dark = build_palettes("#1f6f5c")
    assert (extreme(light, BLACK, PAPER_ALPHA[0]), extreme(dark, WHITE, PAPER_ALPHA[1])) == ("#cecdc8", "#34383a")
    assert light == replace(plain_light, muted="#4d595f", border="#6a7478", link="#1b6251", adjusted=True)
    assert dark == replace(plain_dark, link="#7daba0")
    light, dark = build_palettes("#1f4e8c", second="#d52b1e", paper=True)
    plain_light, plain_dark = build_palettes("#1f4e8c", second="#d52b1e")
    assert light == replace(plain_light, muted="#4d595f", border="#6a7478")
    assert dark == replace(plain_dark, link="#8ba3c3", second_edge="#dd5146")


def test_how_many_grid_colours_change():
    """Ruling 2305's count against plain, over round 59's grid of 216 club colours: the light
    muted text and border in all of them (Ruling 2322), the text in none."""
    changed = Counter()
    for accent in GRID:
        for scheme, paper, plain in zip(("light", "dark"), build_palettes(accent, paper=True), build_palettes(accent)):
            for name in NEEDS:
                changed[scheme, name] += getattr(paper, name) != getattr(plain, name)
    assert len(GRID) == 216
    assert dict(changed) == {
        ("light", "text"): 0, ("light", "muted"): 216, ("light", "link"): 176,
        ("light", "border"): 216, ("light", "edge"): 143, ("light", "second_edge"): 143,
        ("dark", "text"): 0, ("dark", "muted"): 0, ("dark", "link"): 129,
        ("dark", "border"): 0, ("dark", "edge"): 0, ("dark", "second_edge"): 0,
    }


def test_without_paper_the_palettes_are_as_before():
    """Plain, tinted and glow: paper=False is the default and changes nothing (the pins of
    test_soft_glow hold them byte for byte)."""
    for (accent, second), tinted, header in product(COLOURS + [(accent, "") for accent in GRID],
                                                    (False, True), (False, True)):
        assert build_palettes(accent, tinted, header, second or None, paper=False) == build_palettes(
            accent, tinted, header, second or None)
    for accent, second in COLOURS:
        assert build_palettes(accent, second=second or None, glow=True, paper=False) == build_palettes(
            accent, second=second or None, glow=True)
