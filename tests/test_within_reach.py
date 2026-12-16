"""Round 44: within reach (Rulings 627-638, 717-732; §4 wins where they differ)."""
import re
from pathlib import Path

import pytest

from tests.test_design import css_rule

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
SITE_CSS = ROOT / "signups/static/signups/site.css"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def site_css():
    return SITE_CSS.read_text(encoding="utf-8")


# --- room in site.css, and the small CSS fixes (Rulings 717-720) ---------------------------

def test_site_css_keeps_its_cap():
    """Ruling 717: the cap does not move; comments made the room."""
    assert SITE_CSS.stat().st_size <= 20200


def test_the_header_comment_still_says_what_the_file_is():
    head = site_css()[:site_css().index("*/")]
    assert head.startswith("/* Member pages.")
    assert "theming.theme" in head and "data-mode" in head and "light" in head


def test_a_chip_never_hyphenates():
    """Ruling 720: a chip wraps at its spaces, never inside a word (the body hyphenates)."""
    chip = re.search(r"\n\.chip \{(.*?)\}", site_css(), re.S).group(1)
    assert "-webkit-hyphens: manual;" in chip
    assert re.search(r"(?<!-)hyphens: manual;", chip)


def test_a_category_separator_ends_a_line_and_never_starts_one():
    """Ruling 719: the dot follows the previous label, so the space after it is the break."""
    css = site_css()
    rule = css_rule(css, ".category-label:not(:last-child)::after")
    assert 'content: "·"; content: "·" / "";' in rule  # screen readers skip it
    assert "padding: 0 .15em 0 .4em;" in rule  # mirrored: the space now follows the dot
    assert not re.search(r"\.category-label[^{,]*::before", css)
    assert ".category-label + .category-label" not in css


def test_the_way_on_is_a_real_target_everywhere():
    """Ruling 718: no .more-sessions prefix, so the cancelled and over pages' link grows too."""
    css = site_css()
    assert "margin-top: 1rem;" in css_rule(css, ".way-on")
    link = css_rule(css, ".way-on a")
    assert "display: inline-block;" in link and "padding-block: .6rem;" in link
    assert ".more-sessions .way-on" not in css
