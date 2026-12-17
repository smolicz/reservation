"""German for round 74, what the tour found: the dates of a session are «Termine», as a
calendar says them, never «Daten» (Ruling 2907); and a note opens with the club as the one
who writes, which reads right with any club name (Ruling 2908). Formal, with Swiss «ss»."""
import pytest
from django.utils import translation
from django.utils.translation import gettext, npgettext

TERMINE = {
    "Other dates": "Weitere Termine",
    "More dates": "Weitere Termine",
    "Show the dates": "Termine anzeigen",
    "Dates": "Termine",
    "These dates are already there.": "Diese Termine gibt es schon.",
    "This session was changed in the meantime. Check the dates again.":
        "Dieser Anlass wurde inzwischen geändert. Bitte die Termine noch einmal prüfen.",
}


@pytest.mark.parametrize("english, german", TERMINE.items())
def test_dates_of_sessions_are_termine(english, german):
    with translation.override("de"):
        assert gettext(english) == german


@pytest.mark.parametrize("count", [1, 2, 51])
def test_every_date_chip_says_termine(count):
    with translation.override("de"):
        chip = npgettext("date chip", "All %(count)s dates", "All %(count)s dates", count) % {"count": count}
    assert chip == f"Alle {count} Termine"


def test_a_note_names_the_club_as_the_one_who_writes():
    with translation.override("de"):
        line = gettext("A note from %(club)s about «%(title)s»:") % {
            "club": "Familienverein Sonnenberg", "title": "Laternen basteln"}
    assert line == "Familienverein Sonnenberg schreibt Ihnen zu «Laternen basteln»:"


def test_no_session_date_is_daten_any_more():
    """Every German msgstr that speaks of a session's dates; «Daten» stays only for data
    («Standortdaten», «abhängigen Daten», «Datenschutz»)."""
    from pathlib import Path

    po = (Path(__file__).resolve().parent.parent / "locale/de/LC_MESSAGES/django.po").read_text("utf-8")
    for line in po.splitlines():
        if line.startswith(("msgstr", '"')) and "Daten" in line:
            assert any(word in line for word in ("Standortdaten", "abhängigen Daten", "abhängiger Daten", "Datenschutz")), line
