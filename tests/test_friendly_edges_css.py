import re
from pathlib import Path

import pytest
from django.urls import reverse

from tests.factories import make_session

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "signups/static/signups/site.css").read_text()
BASE = (ROOT / "signups/templates/signups/base.html").read_text()
HOME = (ROOT / "signups/templates/signups/home.html").read_text()


def footer_markup():
    return re.search(r'<footer class="site-footer".*?</footer>', BASE, re.S).group(0)


def test_footer_has_no_text_separator_and_two_flex_items():
    footer = footer_markup()
    assert "·" not in footer
    # Round 32: the club's email and links, when set, sit between the two (Ruling 363 as amended).
    assert "<p><span>{{ club_name }}</span>{% if theme.contact_email %}" in footer
    # Re-pinned by Ruling 1222 (round 56): «My sign-ups» comes right before Privacy.
    assert ("{% endfor %} <a href=\"{% url 'my_signups' %}\">{% translate \"My sign-ups\" %}</a>"
            " <a href=\"{% url 'privacy' %}\">") in footer


def test_footer_paragraph_is_a_wrapping_flex_row_with_a_gap():
    rule = re.search(r"^\.site-footer p \{([^}]*)\}", CSS, re.M).group(1)
    assert "display: flex" in rule
    assert "flex-wrap: wrap" in rule
    assert re.search(r"gap: [^;]+;", rule)


@pytest.mark.django_db
def test_rendered_footer_has_no_dot(client):
    make_session()
    html = client.get(reverse("home")).content.decode()
    assert "·" not in re.search(r'<footer class="site-footer".*?</footer>', html, re.S).group(0)


def test_numbers_is_an_inline_size_container_and_narrow_rows_stack():
    line = re.search(r"^\.numbers \{[^\n]*$", CSS, re.M).group(0)
    assert "container-type: inline-size" in line
    after_label = CSS.split(".number label { margin: 0; }", 1)[1]
    assert "@container (max-width: 17.99em) { .number label { flex-basis: 100%; } }" in after_label


def dark_block():
    return re.search(r"@media screen and \(prefers-color-scheme: dark\) \{\n(.*?)\n\}\n", CSS, re.S).group(1)


@pytest.mark.parametrize(
    "prefix, where",
    [(':root:not([data-mode="light"])', "block"), (':root[data-mode="dark"]', "file")],
)
def test_dark_pictures_dim_alike_under_both_selectors(prefix, where):
    text = dark_block() if where == "block" else CSS
    assert f"{prefix} :is(.session-thumb, .session-hero) {{ filter: brightness(.85); }}" in text
    # The cancelled rule ends in `.session-hero.is-cancelled {`, so the first
    # `.session-hero {` (read by test_member_pictures) is still the plain one;
    # that test checks the prefix `filter: grayscale(1)`, which this keeps.
    assert f"{prefix} .session-hero.is-cancelled {{ filter: grayscale(1) brightness(.85); }}" in text


def test_cover_dark_lines_are_unchanged():
    assert ':root:not([data-mode="light"]) .cover img { filter: brightness(.85); }' in dark_block()
    assert ':root[data-mode="dark"] .cover img { filter: brightness(.85); }' in CSS


def test_first_session_hero_rule_is_still_the_plain_one():
    first = CSS.index(".session-hero {")
    assert CSS[CSS.rfind("\n", 0, first) + 1 :].startswith(".session-hero { display: block")


def test_both_calendar_links_carry_the_icon():
    links = re.findall(r'<a class="cal-link".*?</a>', HOME, re.S)
    assert len(links) == 4  # the club calendar's two, and a chosen category's two (round 33)
    assert all("<svg" in l or 'icons/calendar.svg' in l for l in links)


@pytest.mark.django_db
def test_rendered_subscribe_links_both_have_svg(client, settings):
    settings.SITE_URL = "https://club.example"
    make_session()
    html = client.get(reverse("home")).content.decode()
    links = re.findall(r'<a class="cal-link".*?</a>', html, re.S)
    assert len(links) == 2 and all("<svg" in l for l in links)


def test_site_css_stays_within_budget():
    assert len(CSS.encode()) <= 20200  # round 24 added the categories, round 26 the mail hint, round 24's review 500, round 26's review; 400 for the wrapping labels (Ruling 440), the contact (round 32) and the category dots (round 35); 400 for the notice (Ruling 514); 400 for the more sessions (Ruling 551), shared with printing always light (Ruling 545b)


def test_a_wrapped_footer_link_lines_up_with_the_club_name():
    # The link's padding would indent it 4 px when it wraps onto its own line.
    css = (Path(__file__).resolve().parent.parent / "signups/static/signups/site.css").read_text()
    assert ".site-footer p a { margin-inline-start: -.25rem; }" in css
