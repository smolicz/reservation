"""Ruling 893: the organiser's lists stay tables down to 34rem, and an address breaks
after its «@», not inside a word (docs/superpowers/specs/2026-12-16-lists-that-fit-design.md §6)."""
import pytest

from tests.factories import make_session, make_signup
from tests.test_lists_that_fit import SIGNUPS, link, listing, row_of, sheet

pytestmark = pytest.mark.django_db


def test_the_rows_stack_only_below_34rem():
    css = sheet()
    assert "@container (max-width:34rem){" in css
    assert "40rem" not in css


def test_an_address_may_break_after_its_at(admin_client):
    s = make_signup(make_session(), name="Anna Meier", email="anna.meier@example.org")
    cell = row_of(listing(admin_client, SIGNUPS), s)["family_column"]
    assert cell == link(s, 'Anna Meier <span class="gl-sub">anna.meier@<wbr>example.org</span>')


def test_both_halves_of_an_address_are_escaped(admin_client):
    s = make_signup(make_session(), name="Anna", email="<b>@<i>.ch")
    cell = row_of(listing(admin_client, SIGNUPS), s)["family_column"]
    assert cell == link(s, 'Anna <span class="gl-sub">&lt;b&gt;@<wbr>&lt;i&gt;.ch</span>')
