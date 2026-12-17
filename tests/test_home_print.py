"""Round 74: the home page on paper leaves out the category chips and the spotlight's button (Ruling 2929)."""
import re
from pathlib import Path

import pytest

from signups.models import Category
from tests.factories import make_session
from tests.test_spotlight import home

pytestmark = pytest.mark.django_db
SHEET = Path(__file__).resolve().parent.parent / "signups/static/signups/home-print.css"
LINK = '<link rel="stylesheet" href="/static/signups/home-print.css" media="print">'


def test_the_sheet_stays_within_its_cap():
    assert 0 < SHEET.stat().st_size <= 150


def test_the_sheet_hides_the_chips_and_the_spotlights_button():
    rules = re.sub(r"/\*.*?\*/", "", SHEET.read_text(encoding="utf-8"), flags=re.S)
    assert rules.strip() == ".category-row,.spotlight .button{display:none}"


def test_a_spotlight_links_the_sheet_for_print(client):
    make_session(title="Summer party", spotlight=True)
    make_session(title="Play afternoon")
    page = home(client)
    assert page.count(LINK) == 1
    assert page.index(LINK) < page.index("</head>")


def test_a_category_row_links_the_sheet_for_print(client):
    for name in ("Outdoors", "Crafts"):
        make_session(title=name).categories.add(Category.objects.create(name=name))
    page = home(client)
    assert '<nav class="category-row"' in page
    assert page.count(LINK) == 1


def test_without_either_the_page_does_not_load_it(client):
    make_session(title="Play afternoon")
    page = home(client)
    assert 'class="category-row"' not in page and 'class="spotlight' not in page
    assert "home-print.css" not in page
