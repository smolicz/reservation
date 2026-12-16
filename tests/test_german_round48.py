"""German for round 48, lists that fit: the column headings, the people cell, the
family cell's missing address and the badges in the organiser's two lists."""
import pytest
from django.utils import translation

from tests.test_lists_that_fit import (
    DE, SIGNUPS, families, headings, link, listing, people, programme, row_of,
)

pytestmark = pytest.mark.django_db


def test_the_headings_are_german(admin_client):
    families()
    sessions = dict(headings(listing(admin_client, headers=DE)))
    assert sessions["places_column"] == "Plätze"
    signups = dict(headings(listing(admin_client, SIGNUPS, headers=DE)))
    assert signups["family_column"] == "Familie" and signups["people_column"] == "Personen"


def test_the_people_cell_is_german(admin_client):
    made = families()
    html = listing(admin_client, SIGNUPS, headers=DE)
    assert row_of(html, made.anna)["people_column"] == people("2 Erwachsene", "1 Kind")
    assert row_of(html, made.ben)["people_column"] == people("1 erwachsene Person")
    assert row_of(html, made.cleo)["people_column"] == people("2 Kinder")


def test_a_family_without_an_address_and_by_hand_in_german(admin_client):
    made = families()
    html = listing(admin_client, SIGNUPS, headers=DE)
    assert row_of(html, made.ben)["family_column"] == link(
        made.ben, 'Ben Roth <span class="gl-sub"><i>keine E-Mail-Adresse</i></span>')
    assert row_of(html, made.ben)["status_column"].endswith('<span class="gl-badge">von Hand erfasst</span>')


def test_the_spotlight_badge_is_german(admin_client):
    made = programme()
    cell = row_of(listing(admin_client, headers=DE), made.spotlit)["session_column"]
    assert cell.endswith('<span class="gl-badge">Im Rampenlicht</span></a>')


def test_the_people_words_in_german():
    from signups.organiser import people_words

    with translation.override("de"):
        assert people_words(1, 0) == people("1 erwachsene Person")
        assert people_words(3, 1) == people("3 Erwachsene", "1 Kind")
        assert people_words(0, 4) == people("4 Kinder")
