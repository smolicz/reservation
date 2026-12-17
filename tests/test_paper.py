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
    assert labels(admin_client) == ["Paper background"]  # Ruling 4810 (round 93)


def test_the_look_code_writes_and_reads_paper():
    from tests.test_look_code import DEFAULT
    look = {**DEFAULT, "background": "paper"}
    code = look_code(look)
    assert code == "look4/1f6f5c/-/paper/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"  # look3/: Ruling 3926; look4/: Ruling 4338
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
    BLACK, DARK_BG, LIGHT_BG, TEXT_MIN, UI_MIN, WHITE, _luminance, build_palettes, contrast, lift_until, mix,
    step_until,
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
    """The arithmetic the contrast check rests on: every alpha up to s + o mixes the page
    towards the specks no further than the extreme, so the page and the extreme bound every
    pixel's luminance. That a browser never draws past the extreme is measured, not tested
    here (Ruling 2364): Chromium's darkest pixel #d3d1cd and lightest #303436 against the
    limits #cecdc8 and #34383a, at device scales 1 to 3."""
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
        # too (Ruling 2322): the link from the club colour, the edges from theirs. On a dark page
        # the link is lifted in the club's hue and chroma (Ruling 4701), and a second colour's edge in
        # its own (Ruling 4761b).
        backgrounds = [palette.card, palette.bg, extreme(palette, towards, alpha)]
        reach = lift_until(accent, backgrounds) if towards == WHITE else step_until(accent, towards, backgrounds)
        assert palette.link == reach
        assert palette.text == step_until(plain.text, towards, backgrounds)
        assert palette.muted == step_until(plain.muted, towards, backgrounds)
        assert palette.border == step_until(plain.border, towards, backgrounds, UI_MIN)
        assert palette.edge == step_until(plain.accent, towards, backgrounds, UI_MIN)
        if towards == WHITE and second:
            assert palette.second_edge == lift_until(plain.second, backgrounds, UI_MIN)
        else:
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
    assert dark == replace(plain_dark, link="#63ae98")  # #7daba0 before Ruling 4701
    light, dark = build_palettes("#1f4e8c", second="#d52b1e", paper=True)
    plain_light, plain_dark = build_palettes("#1f4e8c", second="#d52b1e")
    assert light == replace(plain_light, muted="#4d595f", border="#6a7478")
    # #8ba3c3 before 4701; the red second colour's edge lifted in its hue, #dd5146 before 4761b.
    assert dark == replace(plain_dark, link="#70a2e6", second_edge="#ea4232")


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


# --- the CSS (Rulings 2304, 2306, 2309, 2321, 2325) -------------------------------------------

import hashlib  # noqa: E402

from tests.test_appearance_admin import PREVIEW_URL  # noqa: E402
from tests.test_card_style import LOOKS, all_css  # noqa: E402
from theming.theme import GLOW_CSS, PAPER_CSS, Theme, _colours, current_theme, theme_from  # noqa: E402

PAPER_RULE = "html body{background:var(--grain) 0 0/200px 200px,var(--bg)}"
COMFORT_RULE = "@media (prefers-contrast: more), (forced-colors: active), print{html body{background:var(--bg)}}"
LIGHT_TILE, DARK_TILE = static("theming/textures/paper.svg"), static("theming/textures/paper-dark.svg")
# Alpine on paper: a second colour, the club-colour header and two fonts.
ALPINE = {"accent": "#1f4e8c", "second_colour": "#d52b1e", "font": "modern", "heading_font": "classic",
          "header": "colour", "background": "paper"}
# sha256 of all_css() for test_card_style's five looks with each of the three earlier backgrounds,
# and of their organiser area's CSS, taken before this round by a script and pasted in. Berry's
# and alpine's six re-pinned for Ruling 3701 (round 82): a diff of all_css() before and after shows
# only the dark --header and --pattern of their club-colour header changed; the organiser area's
# are as before. Default's, berry's and alpine's nine and three re-pinned for Ruling 4701 (round 92,
# Ruling 4760c): a diff of all_css() shows only the dark --accent, --accent-edge and --link moved
# (and default's light-header --pattern, a tone of the link); of the organiser area's, only the
# dark --link-fg, --link-selected-fg and the four --button-*bg, which step from and are the dark link.
BEFORE = {
    "default-plain": "ebde79a87d041c9a66e937c6a76769d120b6613075e1fd105df42aa43745c291",
    "default-tinted": "ffd602a0012bc79c7444666dd5490817a790688f1b3aca67fa41440f29afae24",
    "default-glow": "d66ddace07dc5903244ed28a258f29972c3f151769428cec6f0ee3e894357f46",
    "berry-plain": "92ec058583a7a8fe083a84fb8b088975c0fb74683e427fa224db3c8a4f6cc85b",
    "berry-tinted": "0cda8b23c80f07d50b8021c1cc37a691d44ffffd808aad94de89a38e0a7ca799",
    "berry-glow": "78c2b73003055610c72dc1f85e835cb63be1088f26bac9e1242925ed6b1e25e9",
    "alpine-plain": "81c8a632607ca2193f3de605aa6f580d4ca227aa67882ff0bef02d4c9699d030",
    "alpine-tinted": "f50b0b27d84be3a573a17e677aa9972d9c40854e3c76e33d86348b07a97c118f",
    "alpine-glow": "d9fa82dcfcdb6ed4e12e8cd8206ec408d0c4a24fc206fa9bc2ba5dc2f4ce8fb9",
    "sunny-plain": "bc648ba2b8dc183e61d83e71a3ff23691d8f0a8769273766ed4deb7e848d36de",
    "sunny-tinted": "84f2660e57c5a61e3355928bd7d2adc3e10dbcbf89e288f815f48899c27846e6",
    "sunny-glow": "9315fff502cb45b8b167552b7d45edf1066d71931dce0b22ca2126e341d8c1af",
    "black-plain": "facd733c80672f5c38290ee894605e9a912f53fd0f5388236c2e741c9de224e6",
    "black-tinted": "03609fe9f9f329a5f1f7af99490bb0f1c771e190ee062c8518148f1080e1af49",
    "black-glow": "8e9c3125bec15d698afb817b1bf55f0bba6a85a9d07b10ac9645a7b7362c6258",
}
ADMIN_BEFORE = {
    "default": "f74b6f3f02b3c4adc23a79430305798e54c2140f37b4ac1f188c3b433887f4dd",
    "berry": "03c8fe7057be5f5e13a243c6467d11166bf19439ffd6216bb4642f8819cd8aa1",
    "alpine": "7325f7b1a2bc6ca39452a24027812e238cc76bacfb7849d32920d8bd2a91ff6e",
    "sunny": "6421d7b1cd15376cc0d3d21330fd30d85596164d101a2417c345c74cb6861fc4",
    "black": "ffd2819f8837c6bd4ae4b9adf66ea7fae9296e03f83dfcd97a3bc100ceb823b9",
}


def grain(url: str) -> str:
    return f"--grain:url({url});"


def admin_css(look: dict) -> str:
    return "\n".join(str(theme_from(Appearance(**look, dark_mode=mode)).admin_css) for mode in ("auto", "off", "on"))


@pytest.mark.parametrize("key", list(BEFORE))
def test_plain_tinted_and_glow_css_are_byte_for_byte_as_before(key):
    name, background = key.rsplit("-", 1)
    css = all_css({**LOOKS[name], "background": background})
    assert hashlib.sha256(css.encode()).hexdigest() == BEFORE[key]
    assert "--grain" not in css and "textures/" not in css


DANGER_RULE = "html body .danger{background:var(--bg)}"


def test_the_paper_css_is_the_rule_then_the_comfort_rule():
    assert PAPER_CSS == PAPER_RULE + DANGER_RULE + COMFORT_RULE
    assert GLOW_CSS.endswith(COMFORT_RULE)  # the glow's own, shared
    # Ruling 2309: the tile scrolls with the page, nothing blends or filters, nothing is fixed.
    assert not re.search(r"fixed|blend|filter|attachment|position:", PAPER_CSS)


def test_the_red_button_stands_on_the_plain_page():
    """Ruling 2361: «Deregister» is outlined, its text in site.css's fixed red, drawn on the page
    itself (not a card). On paper the red reads 6.3:1 on the page but only 4.3:1 on the grain's
    strongest pixel, short of 4.5:1. The button keeps the plain page colour under it, (0,1,2)
    against site.css's `.danger` (0,1,0); its hover, a class more, still wins."""
    site = (Path(__file__).parent.parent / "signups/static/signups/site.css").read_text(encoding="utf-8")
    bad = re.search(r"--bad: (#[0-9a-f]{6});", site).group(1)
    extreme = mix(BLACK, LIGHT_BG, PAPER_ALPHA[0])
    assert contrast(bad, LIGHT_BG) >= 4.5 > contrast(bad, extreme)
    assert DANGER_RULE in PAPER_CSS


def test_the_theme_says_whether_the_page_has_grain():
    assert Theme.__dataclass_fields__["grain"].default is False
    for background, grain_ in (("plain", False), ("tinted", False), ("glow", False), ("paper", True),
                               ("linen", False)):
        theme = theme_from(Appearance(background=background))
        assert theme.grain is grain_
        assert theme.glow is (background == "glow")


def test_theme_from_builds_the_paper_palettes():
    theme = theme_from(Appearance(**ALPINE))
    assert (theme.light, theme.dark) == build_palettes("#1f4e8c", False, True, "#d52b1e", paper=True)
    assert theme.admin_palettes == build_palettes("#1f4e8c", False, True, "#d52b1e")


def test_the_variable_is_declared_with_paper_only():
    light, dark = build_palettes("#1f6f5c", paper=True)
    assert _colours(light, paper=True) == _colours(light) + grain(LIGHT_TILE)
    assert _colours(dark, second=True, paper=True) == _colours(dark, second=True) + grain(DARK_TILE)
    assert "--grain" not in _colours(light) + _colours(dark, second=True, glow=True)
    assert LIGHT_TILE.endswith("theming/textures/paper.svg") and DARK_TILE.endswith("theming/textures/paper-dark.svg")


def test_follow_the_device_carries_both_tiles_and_paper():
    theme = theme_from(Appearance(**ALPINE))
    css = str(theme.page_css)
    assert css.count(PAPER_CSS) == 1 and "radial-gradient" not in css
    root, rest = css.split("}", 1)
    assert grain(LIGHT_TILE) in root and grain(DARK_TILE) not in root
    dark_block = re.search(r"@media \(prefers-color-scheme: dark\)\{:root\{(.*?)\}\}", rest).group(1)
    assert grain(DARK_TILE) in dark_block and grain(LIGHT_TILE) not in dark_block
    printed = re.search(r"@media print\{:root\{color-scheme:light;(.*?)\}\}", rest).group(1)
    assert grain(LIGHT_TILE) in printed
    # The comfort rule comes after the paper's, so the plain page wins where both apply.
    assert css.index(PAPER_RULE) < css.index(COMFORT_RULE)
    # Without the two tiles and the rule, it is the plain look's CSS in paper's colours.
    plain = replace(theme_from(Appearance(**{**ALPINE, "background": "plain"})), light=theme.light, dark=theme.dark)
    for written, before in ((theme.css, plain.css), (theme.page_css, plain.page_css)):
        without = str(written).replace(grain(LIGHT_TILE), "").replace(grain(DARK_TILE), "").replace(PAPER_CSS, "")
        assert without == str(before)


@pytest.mark.parametrize("dark_mode, mode, tile", [("off", "light", LIGHT_TILE), ("on", "dark", DARK_TILE)])
def test_always_light_and_always_dark_carry_their_tile(dark_mode, mode, tile):
    theme = theme_from(Appearance(**ALPINE, dark_mode=dark_mode))
    css = str(theme.page_css)
    assert css == theme.css_for_mode(mode, only=True, text=True) + (
        f"@media print{{:root{{color-scheme:light;{_colours(theme.light, True, paper=True)}}}}}")
    assert css.startswith(f":root{{color-scheme:only {mode};")
    assert grain(tile) in css.split("}", 1)[0]
    assert css.count(PAPER_CSS) == 1
    assert css.count("--grain:") == 2  # the screen's tile, then paper's own on paper


def test_the_previews_css_carries_the_rule_and_print_documents_do_not():
    """css_for_mode(text=True) is the editor's previews'; without text it is the poster's and the
    programme's, which have neither the rule nor the variable (Ruling 2325)."""
    theme = theme_from(Appearance(**ALPINE))
    for mode, tile in (("light", LIGHT_TILE), ("dark", DARK_TILE)):
        for only in (False, True):
            with_text = str(theme.css_for_mode(mode, only=only, text=True))
            assert with_text.count(PAPER_CSS) == 1 and grain(tile) in with_text
            without = str(theme.css_for_mode(mode, only=only))
            assert "--grain" not in without and "html body" not in without


@pytest.mark.django_db
@pytest.mark.parametrize("dark_mode", ["auto", "off", "on"])
def test_the_members_pages_wear_it(client, dark_mode):
    set_appearance(**ALPINE, dark_mode=dark_mode)
    for url in ("/", "/privacy/", "/my/"):
        style = re.search(r"<style>(.*?)</style>", client.get(url, **EN).content.decode(), re.S).group(1)
        assert style == current_theme().page_css
        assert style.count(PAPER_CSS) == 1


@pytest.mark.django_db
def test_the_editor_previews_show_it(admin_client):
    set_appearance()
    for mode, tile in (("light", LIGHT_TILE), ("dark", DARK_TILE)):
        for page in ("home", "session"):
            response = admin_client.get(PREVIEW_URL, {"background": "paper", "mode": mode, "page": page}, **EN)
            style = re.search(r"<style>(.*?)</style>", response.content.decode(), re.S).group(1)
            assert style == theme_from(Appearance(background="paper")).css_for_mode(mode, text=True)
            assert PAPER_CSS in style and grain(tile) in style


@pytest.mark.django_db
def test_a_previewed_look_on_a_phone_shows_it(client):
    from tests.test_look_code import DEFAULT
    from theming.look_preview import COOKIE, make_token
    set_appearance()
    client.cookies[COOKIE] = make_token(look_code({**DEFAULT, "background": "paper"}))[0]
    html = client.get("/", **EN).content.decode()
    assert PAPER_CSS in html and "look-preview-band" in html


@pytest.mark.django_db
def test_the_poster_and_the_programme_never_draw_it(admin_client):
    from tests.factories import make_session
    set_appearance(**ALPINE)
    session = make_session()
    for url in (f"/admin/signups/session/{session.pk}/poster/", "/admin/signups/session/programme/"):
        response = admin_client.get(url, **EN)
        assert response.status_code == 200
        assert "--grain" not in response.content.decode() and "textures/paper" not in response.content.decode()


@pytest.mark.django_db
def test_the_organiser_area_keeps_the_plain_colours(admin_client):
    """Ruling 2306: no grain, and the plain look's colours, though paper steps the families'."""
    for name, look in LOOKS.items():
        paper = {**look, "background": "paper"}
        assert hashlib.sha256(admin_css(paper).encode()).hexdigest() == ADMIN_BEFORE[name], name
        assert admin_css(paper) == admin_css({**look, "background": "plain"})
    assert theme_from(Appearance(background="paper")).light.link != theme_from(Appearance()).light.link
    set_appearance(background="paper")
    html = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "--grain" not in html and PAPER_RULE not in html


@pytest.mark.django_db
def test_emails_keep_the_plain_background(settings):
    from signups import messages
    from tests.test_email_html import DEFAULT_NOTE, fixed_signup
    settings.LANGUAGE_CODE = "en"
    set_appearance(**ALPINE)
    html = messages.build_message(messages.CONFIRM, fixed_signup(), note=DEFAULT_NOTE).html
    assert f"background:{current_theme().light.bg};" in html
    assert "--grain" not in html and "textures/" not in html


def test_no_picture_email_or_manifest_reads_the_grain():
    for path in ("signups/messages.py", "signups/link_card.py", "signups/share_picture.py",
                 "theming/icons.py", "theming/views.py", *map(str, (ROOT / "signups/templates/signups/email").glob("*"))):
        text = (ROOT / path).read_text()
        assert "grain" not in text and "paper.svg" not in text, path


@pytest.mark.django_db
def test_site_css_knows_nothing_of_it(client):
    """The rule is in the page's own CSS, before site.css; `html body` beats site.css's `body`."""
    set_appearance(**ALPINE)
    html = client.get("/", **EN).content.decode()
    assert html.index("<style>") < html.index("signups/site.css")
    site = (ROOT / "signups/static/signups/site.css").read_text()
    assert "grain" not in site and "textures" not in site
