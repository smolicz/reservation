"""Round 78: the German of the tips for your page (Ruling 3333). The new sentences are written by
the main session after the round; until then their tests are expected to fail. The link labels
and the ended notice reuse msgids that are translated already."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest
from django.utils import translation
from django.utils.translation import gettext, ngettext

from theming.look_check import look_check
from theming.models import Appearance

WAITING = pytest.mark.xfail(reason="German written by the main session", strict=False)
NOW = datetime(2026, 12, 17, 10, 0, tzinfo=ZoneInfo("Europe/Zurich"))

NEW = {
    "Tips for your page": "Tipps für Ihre Seite",
    "About the saved look.": "Zum gespeicherten Erscheinungsbild.",
    "Families cannot write to the club: there is no contact address. With one, every email says “%(line)s”":
        "Familien können dem Verein nicht schreiben: Es gibt keine Kontaktadresse. Mit einer Adresse steht in "
        "jeder E-Mail «%(line)s»",
    "The cover picture is %(width)s pixels wide, so it looks soft on a laptop. A landscape picture at least "
    "1600 pixels wide stays sharp.":
        "Das Titelbild ist %(width)s Pixel breit und wirkt deshalb auf einem Laptop unscharf. Ein Bild im "
        "Querformat mit mindestens 1600 Pixel Breite bleibt scharf.",
    "The logo is %(height)s pixels high, so it looks soft on sharp screens. Use one at least %(need)s "
    "pixels high.":
        "Das Logo ist %(height)s Pixel hoch und wirkt deshalb auf scharfen Bildschirmen unscharf. Verwenden Sie "
        "eines mit mindestens %(need)s Pixel Höhe.",
    "The second colour is close to the club colour, so it hardly shows. Pick one that stands apart, or "
    "leave it empty.":
        "Die zweite Farbe liegt nahe an der Vereinsfarbe und fällt deshalb kaum auf. Wählen Sie eine, die sich "
        "abhebt, oder lassen Sie das Feld leer.",
    "The welcome text is %(count)s characters long; on a phone the sessions start further down. Two or "
    "three sentences read best.":
        "Der Begrüssungstext ist %(count)s Zeichen lang; auf dem Handy beginnen die Anlässe dadurch weiter "
        "unten. Zwei oder drei Sätze lesen sich am besten.",
}
CARDS = (
    "%(count)s coming session has no picture, so its card shows a coloured panel. Add a picture, or "
    "choose the list.",
    "%(count)s of the %(total)s coming sessions have no picture, so their cards show a coloured panel. "
    "Add pictures, or choose the list.",
)


@WAITING
@pytest.mark.parametrize("english, german", NEW.items())
def test_each_new_sentence_in_german(english, german):
    with translation.override("de"):
        assert gettext(english) == german


@WAITING
@pytest.mark.parametrize("count, german", [
    (1, "1 kommender Anlass hat kein Bild, deshalb zeigt seine Karte eine farbige Fläche. Fügen Sie ein Bild "
        "hinzu oder zeigen Sie die Startseite als Liste."),
    (3, "3 der 4 kommenden Anlässe haben kein Bild, deshalb zeigen ihre Karten eine farbige Fläche. Fügen Sie "
        "Bilder hinzu oder zeigen Sie die Startseite als Liste."),
])
def test_the_cards_tip_in_both_forms(count, german):
    with translation.override("de"):
        assert ngettext(*CARDS, count) % {"count": count, "total": 4} == german


@WAITING
def test_the_contact_tip_quotes_the_emails_own_line_in_swiss_quotes():
    with translation.override("de"):
        [tip] = look_check(Appearance(), NOW)
    assert tip.text == ("Familien können dem Verein nicht schreiben: Es gibt keine Kontaktadresse. Mit einer "
                        "Adresse steht in jeder E-Mail «Fragen? Antworten Sie einfach auf diese E-Mail.»")


@pytest.mark.django_db
def test_the_links_and_the_ended_notice_are_german_already():
    """The labels are the fields' own and the notice's sentence the editor's (Rulings 3324, 3331)."""
    look = Appearance(
        contact_email="", cover_width=800, cover_height=300, logo_type="image/png", logo_height=40,
        accent="#2a6f4e", second_colour="#2e7553", welcome_text="x" * 500,
        notice_text="Sommerpause", notice_until=date(2026, 12, 16),
    )
    with translation.override("de"):
        tips = look_check(look, NOW)
    labels = [label for tip in tips for label, _href in tip.links]
    assert labels == ["E-Mail für Fragen", "Titelbild", "Logo", "Zweite Farbe (optional)", "Begrüssungstext",
                      "Anzeigen bis"]
    assert tips[-1].text == "Dieser Hinweis ist am 16. Dezember 2026 abgelaufen und wird nicht mehr angezeigt."


@pytest.mark.django_db
def test_the_sessions_list_is_named_anlaesse():
    from tests.factories import make_session

    make_session()
    with translation.override("de"):
        [tip] = [tip for tip in look_check(Appearance(contact_email="a@b.ch", layout="cards"), datetime.now(
            ZoneInfo("Europe/Zurich"))) if tip.key == "cards"]
    assert [label for label, _href in tip.links] == ["Anlässe", "Darstellung der Startseite"]
