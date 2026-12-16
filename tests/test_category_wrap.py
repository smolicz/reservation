"""Category labels wrap on a phone (the round 29/30/33 review, Ruling 440): a space between
the labels gives the line a place to break, and the fact lines may shrink below their
longest word."""
import re
from pathlib import Path

import pytest
from django.core.cache import cache
from django.urls import reverse

from signups.models import Category
from tests.factories import make_session
from tests.test_design import css_rule

pytestmark = pytest.mark.django_db
CSS = (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


def three_categories():
    cats = [Category.objects.create(name=name, order=n) for n, name in enumerate(
        ["Whole family", "Outdoors", "Children", "Parents"])]
    session = make_session(title="Forest afternoon")
    session.categories.add(*cats)
    return session


def label_runs(html):
    return re.findall(r'<span class="categories" role="list">(.*?)</span>(?:</span>|</dd>)', html, re.S)


def test_labels_have_a_space_between_them_on_the_home_page(client):
    three_categories()
    (run,) = label_runs(client.get(reverse("home")).content.decode())
    assert re.findall(r"</span>(\s*)<span class=\"category-label\"", run) == [" ", " ", " "]  # 3 and +1
    assert run.startswith('<span class="category-label"')  # nothing before the first


def test_labels_have_a_space_between_them_on_the_session_page(client):
    session = three_categories()
    html = client.get(reverse("session_detail", args=[session.public_id])).content.decode()
    (run,) = label_runs(html)
    assert re.findall(r"</span>(\s*)<span class=\"category-label\"", run) == [" ", " ", " "]


def test_one_label_is_as_before(client):
    session = make_session(title="Solo")
    session.categories.add(Category.objects.create(name="Toddlers"))
    make_session(title="Other").categories.add(Category.objects.create(name="Parents"))
    html = client.get(reverse("home")).content.decode()
    assert ('<span class="categories" role="list"><span class="category-label" role="listitem">Toddlers'
            '</span></span>') in html


def test_the_separator_keeps_its_spacing_after_the_space():
    rule = css_rule(CSS, ".category-label + .category-label::before")
    assert 'content: "·"; content: "·" / "";' in rule
    assert "padding: 0 .4em 0 .15em" in rule  # the space before it makes up the rest


def test_fact_lines_may_shrink_below_their_longest_word():
    assert "grid-template-columns: minmax(0, 1fr)" in css_rule(CSS, ".facts dl")
    assert "min-width: 0" in css_rule(CSS, ".facts dd > span, .meta > span")
    assert len(CSS.encode()) <= 19800  # the shared budget (see test_member_pictures)
