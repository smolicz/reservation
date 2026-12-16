"""Round 23 (Ruling 208, §8.3, §8.4): the three pattern tiles."""
import re
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree

import pytest
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.test import Client

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "theming/static/theming/patterns"
SITE_CSS = ROOT / "signups/static/signups/site.css"
SVG = "{http://www.w3.org/2000/svg}"
KINDS = ("dots", "waves", "confetti")
SHAPES = {"circle", "ellipse", "rect", "path", "line", "polyline", "polygon", "g"}
COLOUR_ATTRIBUTES = ("fill", "stroke", "color", "stop-color")


def tile(kind):
    return ElementTree.parse(FOLDER / f"{kind}.svg").getroot()


def size(root):
    return int(root.get("width")), int(root.get("height"))


def test_there_are_exactly_three_tiles():
    assert sorted(p.name for p in FOLDER.iterdir()) == ["confetti.svg", "dots.svg", "waves.svg"]


@pytest.mark.parametrize("kind", KINDS)
def test_a_tile_is_a_small_svg_with_its_size(kind):
    root = tile(kind)
    assert root.tag == SVG + "svg"
    width, height = size(root)
    assert 24 <= width <= 48 and 24 <= height <= 48
    assert root.get("viewBox") == f"0 0 {width} {height}"


@pytest.mark.parametrize("kind", KINDS)
def test_a_tile_holds_only_plain_shapes(kind):
    root = tile(kind)
    shapes = 0
    for element in root.iter():
        assert element.tag.startswith(SVG), element.tag
        name = element.tag[len(SVG):]
        if element is not root:
            assert name in SHAPES, name  # no script, image, use, style, a, foreignObject
            shapes += name != "g"
        for attribute in element.attrib:
            local = attribute.rsplit("}", 1)[-1].lower()
            assert local not in {"style", "href", "src", "class"}, (name, attribute)
            assert not local.startswith("on"), (name, attribute)
    assert shapes >= 2
    assert "<!DOCTYPE" not in (FOLDER / f"{kind}.svg").read_text() and "<!ENTITY" not in (
        FOLDER / f"{kind}.svg").read_text()


@pytest.mark.parametrize("kind", KINDS)
def test_a_tile_is_one_colour_on_transparent(kind):
    root = tile(kind)
    width, height = size(root)
    colours = {
        element.get(attribute).lower()
        for element in root.iter() for attribute in COLOUR_ATTRIBUTES if element.get(attribute)
    } - {"none"}
    assert colours == {"#000"}
    for element in root.iter(SVG + "rect"):
        covers = (float(element.get("width", 0)) >= width and float(element.get("height", 0)) >= height)
        assert not covers, "no background: the mask uses the shapes' alpha"
    assert all(element.get("opacity") is None and element.get("fill-opacity") is None
               for element in root.iter())


@pytest.mark.parametrize("kind", KINDS)
def test_the_mask_size_is_the_tile_size(kind):
    width, height = size(tile(kind))
    css = SITE_CSS.read_text(encoding="utf-8")
    rule = re.search(r"\.site-header-pattern-" + kind + r"::before \{([^{}]*)\}", css).group(1)
    assert f"-webkit-mask-size: {width}px {height}px, 100% 100%;" in rule
    assert f" mask-size: {width}px {height}px, 100% 100%;" in rule


@pytest.mark.parametrize("kind", KINDS)
def test_the_style_sheet_finds_the_tile_beside_the_static_files(kind):
    """The style sheet is served at /static/signups/site.css: its mask URLs must resolve
    to the tile's static URL from there."""
    assert finders.find(f"theming/patterns/{kind}.svg")
    css = SITE_CSS.read_text(encoding="utf-8")
    rule = re.search(r"\.site-header-pattern-" + kind + r"::before \{([^{}]*)\}", css).group(1)
    urls = set(re.findall(r'url\("([^"]+)"\)', rule))
    assert len(urls) == 1
    assert urljoin(static("signups/site.css"), urls.pop()) == static(f"theming/patterns/{kind}.svg")


@pytest.mark.parametrize("kind", KINDS)
def test_whitenoise_serves_the_tiles_as_svg(settings, kind):
    # A fresh client builds the middleware again with finders, so no collectstatic is needed.
    settings.WHITENOISE_USE_FINDERS = True
    settings.WHITENOISE_AUTOREFRESH = True
    response = Client().get(static(f"theming/patterns/{kind}.svg"))
    assert response.status_code == 200
    assert response["Content-Type"].startswith("image/svg+xml")
    assert b"".join(response.streaming_content) == (FOLDER / f"{kind}.svg").read_bytes()
