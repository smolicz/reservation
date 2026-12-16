"""German for round 49, quick dates: the end's durations and their sentences, and whose time
it is. And Ruling 976: with the browser's own date box, the change note reads an English page
the way Django reads its date (no month-first slashes any more)."""
import re
from html import unescape

import pytest

from tests.factories import make_session
from tests.test_quick_dates import (
    DE, EN, a_session_with_a_family, change_url, description_of, html_of, value_of, when_box,
)
from tests.test_tell_families import needs_node, note_in_node

pytestmark = pytest.mark.django_db


def test_the_durations_are_german(admin_client):
    end = when_box(html_of(admin_client, change_url(make_session()), DE))
    assert '<span id="id_ends_at_duration_label">Dauer:</span>' in end
    buttons = re.findall(r'<button type="button" class="button" data-minutes="(\d+)">([^<]*)</button>', end)
    assert buttons == [("60", "1 Std."), ("90", "1½ Std."), ("120", "2 Std."), ("180", "3 Std.")]


def test_the_sentences_for_the_script_are_german(admin_client):
    end = when_box(html_of(admin_client, change_url(make_session()), DE))
    group = re.search(r'<div class="durations"[^>]*>', end).group(0)
    data = {key: unescape(value) for key, value in re.findall(r'data-(moved|set|first)="([^"]*)"', group)}
    assert data == {"moved": "Das Ende ist jetzt am {date}.", "set": "Ende: {date}, {time}",
                    "first": "Zuerst den Beginn eintragen."}


def test_whose_time_it_is_is_german(admin_client):
    html = html_of(admin_client, change_url(make_session()), DE).replace(
        'class="fieldset-heading">Wann</h2>', 'class="fieldset-heading">When</h2>')
    assert description_of(html) == "Alle Zeiten sind Ortszeit Zürich."


# --- Ruling 976 -------------------------------------------------------------------------------

def test_the_english_page_gives_the_note_an_iso_date(admin_client):
    s = a_session_with_a_family()
    html = html_of(admin_client, change_url(s), EN)
    box = re.search(r'<input[^>]*name="starts_at_0"[^>]*>', html).group(0)
    assert 'type="date"' in box
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", value_of(html, "starts_at_0"))
    saved = re.search(r'data-saved-date="([^"]*)"', html).group(1)
    assert saved == value_of(html, "starts_at_0")


@needs_node
def test_the_note_reads_iso_dates_as_django_does():
    """6 May 2027 saved; the box gives 2027-06-05 for 5 June. Before round 49 an English
    «06/05/2027» was June to Django and May to the script."""
    assert not note_in_node(saved=("2027-05-06", "09:00", "Hall A"), typed=("2027-06-05", "09:00", "Hall A"))["hidden"]
    assert note_in_node(saved=("2027-05-06", "09:00", "Hall A"), typed=("2027-05-06", "09:00", "Hall A"))["hidden"]
