"""German for the fixes of the code review of rounds 42-45 (Ruling 882)."""
import re

import pytest

from tests.test_tell_families import a_session_with_families, change_url, note_of

pytestmark = pytest.mark.django_db


def test_the_note_says_in_german_what_it_cannot_count(admin_client):
    s = a_session_with_families()
    note = note_of(admin_client.get(change_url(s)).content.decode())
    block = re.search(r'<div class="change-note"([^>]*)>', note).group(1)
    assert 'data-not-counted="Änderungen an den Anmeldungen unten sind hier nicht mitgezählt."' in block
