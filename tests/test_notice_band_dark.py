"""Round 82: on a dark page under the club-colour header the notice band is the cards' colour, so
the header and its edge stand out from it (Ruling 3702; the builder's 3750c, 3750d). Under the
light header, whose dark band is the cards' colour itself, the notice band keeps site.css's tint of
the club colour, as before the round (Ruling 3752a)."""
import json
import re
import subprocess
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from django.utils import timezone

from tests.test_appearance_admin import EN, PREVIEW_URL, set_appearance
from tests.test_dark_mode_choice import inline_css
from tests.test_organisers_pages_tidy import VISIT, needs_chromium, site
from theming.models import Appearance
from theming.palette import DARK_BG, DARK_CARD, build_palettes, contrast, dark_header
from theming.theme import NOTICE_DARK_CSS, PLATE_CSS, current_theme, theme_from

ROOT = Path(__file__).resolve().parent.parent
RULE = ":root .notice-band{background:var(--card)}"
DARK = "@media (prefers-color-scheme: dark){"
# Looks with the club-colour header, the only one the rule is for (Ruling 3752a), that reach every
# part of the theme's CSS: the header's edge, a second colour, the glow, paper, the larger text, two
# fonts and a dark logo's plate.
LOOKS = {
    "colour": {"header": "colour"},
    "rust-wave": {"accent": "#b5452b", "header": "colour", "edge": "wave"},
    "blue-tinted": {"accent": "#2a5bd7", "header": "colour", "edge": "curve", "background": "tinted"},
    "alpine-glow": {"accent": "#1f4e8c", "second_colour": "#d52b1e", "font": "modern",
                    "heading_font": "classic", "header": "colour", "background": "glow"},
    "berry-paper": {"accent": "#a23b72", "header": "colour", "edge": "slant", "background": "paper",
                    "text_size": "larger", "card_style": "bold"},
    "plate": {"accent": "#2e7d32", "header": "colour", "logo_type": "image/png", "logo_dark_plate": True},
    # Round 85: the second colour's band is a coloured header too (Ruling 4040).
    "second-gold-wave": {"accent": "#1f4e8c", "second_colour": "#f2b705", "header": "second", "edge": "wave"},
    "second-navy-glow": {"accent": "#f2b705", "second_colour": "#1f4e8c", "header": "second",
                         "background": "glow", "pattern": "dots"},
}
# The light header, the default style, in looks that reach the same parts (a stored edge and a
# pattern too): its dark band is the cards' colour, so there the rule made the notice band a second
# row of the header. Without it the band is site.css's tint of the club colour, as before the round.
LIGHT_LOOKS = {
    "light": {},
    "light-rust-tinted": {"accent": "#b5452b", "background": "tinted", "pattern": "dots", "edge": "wave"},
    "light-alpine-glow": {"accent": "#1f4e8c", "second_colour": "#d52b1e", "font": "modern",
                          "heading_font": "classic", "background": "glow"},
    "light-berry-paper": {"accent": "#a23b72", "background": "paper", "text_size": "larger",
                          "card_style": "bold"},
    "light-plate": {"accent": "#2e7d32", "logo_type": "image/png", "logo_dark_plate": True},
}


def with_notice(look, **more):
    return theme_from(Appearance(**look, notice_text="Sommerpause", **more))


def without(theme):
    return replace(theme, notice="")


def written(theme) -> list[str]:
    """Every CSS the theme writes."""
    return [str(css) for css in [theme.css, theme.page_css] + [
        theme.css_for_mode(mode, only=only, text=text)
        for mode in ("light", "dark") for only in (False, True) for text in (False, True)]]


def test_the_rule():
    assert NOTICE_DARK_CSS == RULE


@pytest.mark.parametrize("name", LOOKS)
def test_with_a_notice_the_dark_block_ends_with_the_rule(name):
    """In ``css``, last in the dark block, after the plate: nothing else moves."""
    theme = with_notice(LOOKS[name])
    assert theme.notice == "Sommerpause"
    before = str(without(theme).css)
    head = before[:len(before) - len(theme.font_faces) - 1]
    assert head.endswith(theme._plate) and before.endswith("}" + theme.font_faces)
    assert str(theme.css) == head + RULE + "}" + theme.font_faces
    assert str(theme.css).count("notice-band") == 1
    assert str(theme.css).index(RULE) > str(theme.css).index(DARK)
    assert (PLATE_CSS in str(theme.css)) == (name == "plate")


@pytest.mark.parametrize("name", LOOKS)
@pytest.mark.parametrize("only", [False, True])
@pytest.mark.parametrize("text", [False, True])
def test_the_dark_mode_has_it_after_the_plate_and_the_light_mode_never(name, only, text):
    theme = with_notice(LOOKS[name])
    dark = str(without(theme).css_for_mode("dark", only=only, text=text))
    root_ends = dark.index("}") + 1  # the variables hold no braces
    plate = theme._plate
    assert dark[root_ends:].startswith(plate)
    at = root_ends + len(plate)
    assert str(theme.css_for_mode("dark", only=only, text=text)) == dark[:at] + RULE + dark[at:]
    light = theme.css_for_mode("light", only=only, text=text)
    assert light == without(theme).css_for_mode("light", only=only, text=text)
    assert "notice-band" not in light


@pytest.mark.parametrize("name", {**LOOKS, **LIGHT_LOOKS})
def test_without_a_notice_no_css_has_it(name):
    """Byte for byte as before: test_card_style's and test_paper's hashes pin the looks without
    a notice; here, every CSS the theme writes."""
    for dark_mode in ("auto", "off", "on"):
        theme = theme_from(Appearance(**{**LOOKS, **LIGHT_LOOKS}[name], dark_mode=dark_mode))
        assert theme.notice == "" and theme._notice == ""
        assert not any("notice-band" in css for css in written(theme))


@pytest.mark.parametrize("name", LIGHT_LOOKS)
@pytest.mark.parametrize("dark_mode", ["auto", "off", "on"])
def test_with_the_light_header_a_notice_changes_no_css(name, dark_mode):
    """Ruling 3752a: the light header's dark band is the cards' colour, so the notice band keeps
    site.css's tint of the club colour, as before round 82: every CSS the theme writes is byte for
    byte the one without a notice."""
    theme = with_notice(LIGHT_LOOKS[name], dark_mode=dark_mode)
    assert (theme.notice, theme.header, theme.dark.header) == ("Sommerpause", "light", DARK_CARD)
    assert theme._notice == ""
    assert written(theme) == written(theme_from(Appearance(**LIGHT_LOOKS[name], dark_mode=dark_mode)))
    assert not any("notice-band" in css for css in written(theme))


@pytest.mark.parametrize("header, has", [("light", False), ("colour", True)])
def test_the_rule_follows_the_header(header, has):
    """Ruling 3752a: the same club colour and notice under each header style."""
    look = {"accent": "#b5452b", "header": header}
    theme = with_notice(look)
    assert (theme.dark.header == DARK_CARD) == (not has)
    assert (RULE in str(theme.css)) == has
    assert (RULE in str(theme.css_for_mode("dark", only=True, text=True))) == has
    assert (RULE in str(with_notice(look, dark_mode="on").page_css)) == has


@pytest.mark.parametrize("second", ["#1f4e8c", ""])
def test_the_rule_follows_the_second_colours_header(second):
    """Ruling 4040: the band in the second colour, or the club colour's when there is none
    (Ruling 4022), takes the rule; the light header with a second colour does not."""
    theme = with_notice({"accent": "#b5452b", "second_colour": second, "header": "second"})
    assert theme.dark.header != DARK_CARD
    assert RULE in str(theme.css)
    assert RULE in str(theme.css_for_mode("dark", only=True, text=True))
    assert RULE not in str(with_notice({"accent": "#b5452b", "second_colour": "#1f4e8c"}).css)


def test_a_notice_past_its_last_day_takes_the_rule_with_it():
    """Ruling 3750d: the notice is decided per call (Ruling 506), and the rule with it, so it goes
    at midnight with the band; nothing is left behind until the next save."""
    yesterday = timezone.localdate() - timedelta(days=1)
    theme = with_notice({"header": "colour"}, notice_until=yesterday)
    assert theme.notice == "" and "notice-band" not in str(theme.css)
    today = with_notice({"header": "colour"}, notice_until=timezone.localdate())
    assert RULE in str(today.css)


@pytest.mark.parametrize("dark_mode, count", [("auto", 1), ("on", 1), ("off", 0)])
def test_the_page_css_has_it_on_dark_pages_and_not_in_its_print_block(dark_mode, count):
    """Once with «auto» (in the dark media block) and with «always dark», never with «always
    light»; never in page_css's block for paper. Always dark's rule stands outside any media, so
    it applies on paper too, where site.css hides the band (Rulings 3752f, 3752h)."""
    theme = with_notice(LOOKS["rust-wave"], dark_mode=dark_mode)
    page = str(theme.page_css)
    assert page.count(RULE) == count
    assert RULE not in page[page.index("@media print"):]
    site = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    paper = site[site.index("@media print {"):]
    assert re.search(r"\n  [^{}\n]*\.notice-band[^{}\n]* \{ display: none; \}", paper[:paper.index("\n}\n")])


def test_it_beats_site_css_whatever_the_order():
    """(0,2,0) over site.css's `.notice-band` (0,1,0), the only rule of site.css and edge.css that
    colours the band (Ruling 3702). site.css's bytes are pinned by its SHA-256 in
    test_month_overview, not here (Ruling 3752f)."""
    site = (ROOT / "signups/static/signups/site.css").read_text(encoding="utf-8")
    edge = (ROOT / "signups/static/signups/edge.css").read_text(encoding="utf-8")
    sheets = re.sub(r"/\*.*?\*/", "", site + edge, flags=re.S)
    coloured = [m.group(1).strip() for m in re.finditer(r"([^{}]*)\{[^{}]*background[^{}]*\}", sheets)
                if "notice-band" in m.group(1)]
    assert coloured == [".notice-band"]
    assert "background: color-mix(in srgb, var(--accent) 12%, var(--card));" in site


@pytest.mark.parametrize("accent", ["#b5452b", "#2a5bd7"])
@pytest.mark.parametrize("tinted", [False, True])
def test_the_header_stands_out_from_the_band(accent, tinted):
    """Ruling 3750c: with the 0.45 cap (Ruling 3701a) rust and blue stand 2.0:1 from the band,
    not the prototype's 2.6:1, which had no cap; before this round they stood 1.0:1 from it."""
    _light, dark = build_palettes(accent, tinted, coloured_header=True)
    assert dark.card == DARK_CARD
    assert contrast(dark.header, dark.card) >= 2.0


# --- the pages ---------------------------------------------------------------------------------

@pytest.mark.django_db
@pytest.mark.parametrize("dark_mode, has", [("auto", True), ("on", True), ("off", False)])
def test_the_home_page(client, dark_mode, has):
    set_appearance(notice_text="Sommerpause", header="colour", edge="wave", accent="#b5452b",
                   dark_mode=dark_mode)
    html = client.get("/", **EN).content.decode()
    assert 'class="notice-band"' in html
    assert (RULE in inline_css(html)) == has
    assert inline_css(html) == current_theme().page_css


@pytest.mark.django_db
@pytest.mark.parametrize("dark_mode", ["auto", "on"])
def test_the_home_page_with_the_light_header(client, dark_mode):
    """Ruling 3752a: the band is on the page, the rule is not."""
    set_appearance(notice_text="Sommerpause", header="light", accent="#b5452b", dark_mode=dark_mode)
    html = client.get("/", **EN).content.decode()
    assert 'class="notice-band"' in html and "notice-band" not in inline_css(html)
    assert inline_css(html) == current_theme().page_css


@pytest.mark.django_db
def test_the_home_page_without_a_notice(client):
    set_appearance(header="colour", edge="wave", accent="#b5452b", dark_mode="on")
    html = client.get("/", **EN).content.decode()
    assert 'class="notice-band"' not in html and "notice-band" not in inline_css(html)


@pytest.mark.django_db
@pytest.mark.parametrize("page", ["", "page=session&"])
def test_the_editors_dark_preview_has_it_and_the_light_one_not(admin_client, page):
    set_appearance(notice_text="Sommerpause", header="colour", edge="wave")
    dark = admin_client.get(f"{PREVIEW_URL}?{page}mode=dark", **EN).content.decode()
    light = admin_client.get(f"{PREVIEW_URL}?{page}mode=light", **EN).content.decode()
    assert RULE in inline_css(dark) and "notice-band" not in inline_css(light)


@pytest.mark.django_db
@pytest.mark.parametrize("saved, shown", [("colour", "light"), ("light", "colour"), ("light", "light")])
def test_the_dark_preview_follows_the_header_it_shows(admin_client, saved, shown):
    """Ruling 3752a: a header chosen in the editor and not yet saved decides as a saved one."""
    set_appearance(notice_text="Sommerpause", header=saved)
    dark = admin_client.get(PREVIEW_URL, {"mode": "dark", "header": shown}, **EN).content.decode()
    assert (RULE in inline_css(dark)) == (shown == "colour")


# --- in Chromium (Ruling 3752a) ------------------------------------------------------------------

# Tidy's visits, on a device with the colour scheme each visit names (Playwright's own is light).
SCHEMED_VISIT = VISIT.replace("{ viewport: { width: visit.width, height: 900 } }",
                              "{ viewport: { width: visit.width, height: 900 }, colorScheme: visit.scheme }")


def in_chromium(sites, visits) -> list:
    """What each visit's `measure` found, in the visits' order, as tidy's in_chromium does, with
    each visit's `scheme`, "light" or "dark", as the device's."""
    assert SCHEMED_VISIT != VISIT and all(visit["scheme"] in ("light", "dark") for visit in visits)
    out = subprocess.run(["node", "-e", SCHEMED_VISIT], input=json.dumps({"sites": sites, "visits": visits}),
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


# The band's background, and the two it may be, drawn by the same browser from the page's colours.
BAND = r"""() => {
  const root = getComputedStyle(document.documentElement);
  const drawn = (background) => {
    const probe = document.body.appendChild(document.createElement("div"));
    probe.style.background = background;
    const found = getComputedStyle(probe).backgroundColor;
    probe.remove();
    return found;
  };
  const [accent, card] = ["--accent", "--card"].map((name) => root.getPropertyValue(name).trim());
  return { band: getComputedStyle(document.querySelector(".notice-band")).backgroundColor,
           card: drawn(card), tint: drawn(`color-mix(in srgb, ${accent} 12%, ${card})`),
           header: getComputedStyle(document.querySelector(".site-header")).backgroundColor };
}"""


@needs_chromium
@pytest.mark.django_db
def test_in_chromium_the_dark_band_follows_the_header(client):
    """Ruling 3752a, measured: on a dark page, a dark device's and «always dark» on a light one,
    the band under the club-colour header is the cards' colour; under the light header it is
    site.css's 12 % of the club colour in the cards' colour, as before round 82. Under the second
    colour's header, gold's dark band, the cards' colour too (Rulings 4040, 4051e)."""
    sites, visits, bands = {}, [], {}
    for header, edge, second in (("light", "straight", ""), ("colour", "wave", ""), ("second", "wave", "#f2b705")):
        for dark_mode, scheme in (("auto", "dark"), ("on", "light")):
            set_appearance(notice_text="Sommerpause", header=header, edge=edge, accent="#b5452b",
                           second_colour=second, dark_mode=dark_mode)
            sites[f"{header}-{dark_mode}"] = site(client, ["/"])
            visits.append({"site": f"{header}-{dark_mode}", "url": "/", "width": 1024, "scheme": scheme,
                           "measure": BAND})
            bands[f"{header}-{dark_mode}"] = current_theme().dark.header
    # Gold's band stays light since round 92 (Ruling 4702): dark_header's, not dark_band's.
    assert bands["second-on"] == dark_header("#f2b705", DARK_BG)[0] != bands["colour-on"]
    for visit, seen in zip(visits, in_chromium(sites, visits)):
        assert seen["card"] != seen["tint"], visit["site"]
        assert seen["band"] == (seen["tint"] if visit["site"].startswith("light") else seen["card"]), visit["site"]
        assert seen["header"] == "rgb({}, {}, {})".format(*bytes.fromhex(bands[visit["site"]][1:])), visit["site"]
