"""German for round 88, headings with character: the editor's field, its three styles, its help,
the earlier looks' labels (Ruling 4348) and the look on one sheet's line and size steps (4347).
Formal Sie, Swiss «ss», no «ß»."""
import re
from html import unescape

import pytest
from django.utils import timezone, translation

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN
from tests.test_look_on_one_sheet import URL as SHEET_URL
from theming.admin import _DIFFERENCES
from theming.models import Appearance, EarlierLook

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
LABEL = "Überschriften"
HELP = "Wie Seitentitel und Namen der Anlässe auf den Seiten der Familien aussehen."
STYLES = [("standard", "Standard"), ("large", "Gross"), ("capitals", "Grossbuchstaben")]
LABELS = {"standard": "Normale Überschriften", "large": "Grosse Überschriften",
          "capitals": "Überschriften in Grossbuchstaben"}
# The sheet's size steps (Ruling 4347). The spec gives only «Überschriften: …»; these four are the
# builder's proposal after round 86's «%(size)s px, fett (%(phone)s px auf Handys)» (Ruling 4370g).
SIZES = {
    "large": "Überschrift: 45 px, extrafett (28 px auf Handys) · Zwischenüberschrift: 24 px, extrafett",
    "capitals": "Überschrift: 28 px, extrafett, in Grossbuchstaben (20 px auf Handys) · "
                "Zwischenüberschrift: 17 px, extrafett, in Grossbuchstaben",
}


def text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def test_the_field_its_styles_and_its_help_are_german(admin_client):
    set_appearance(heading_style="capitals")
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    # Cards since round 94 (Ruling 4932): their words, and the label names the group.
    from tests.test_choice_cards import cards_of

    assert cards_of(html, "heading_style") == (STYLES, "capitals")
    assert f'<label class="required" id="id_heading_style_label">{LABEL}:</label>' in html
    assert HELP in text(html)
    # Beside the font's own field, «Schrift für Überschriften».
    assert "Schrift für Überschriften" in text(html)


def test_the_models_words_are_german_too():
    with translation.override("de"):
        field = Appearance._meta.get_field("heading_style")
        assert (str(field.verbose_name), str(field.help_text)) == (LABEL, HELP)
        assert [(value, str(label)) for value, label in field.choices] == STYLES


def test_large_headings_are_not_the_larger_text():
    """«Large» is a new msgid, not the text size's «Larger» («Grösser»)."""
    with translation.override("de"):
        assert str(dict(Appearance.TextSize.choices)["larger"]) == "Grösser"
        assert str(dict(Appearance.HeadingStyle.choices)["large"]) == "Gross"


def test_the_earlier_look_labels_are_german():
    with translation.override("de"):
        assert {value: str(label) for value, label in _DIFFERENCES["heading_style"].items()} == LABELS


@pytest.mark.parametrize("style", ["large", "capitals"])
def test_an_earlier_look_names_its_headings_in_german(admin_client, style):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "heading_style": style}, used_until=timezone.now())
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert LABELS[style] in text(html[html.index('id="appearance-presets"'):])


@pytest.mark.parametrize(("style", "german"), STYLES)
def test_the_sheet_names_the_headings_in_german(admin_client, style, german):
    set_appearance(heading_style=style)
    html = admin_client.get(SHEET_URL, **DE).content.decode()
    sizes = text(re.search(r'<dl class="sizes">(.*?)</dl>', html, re.S).group(1))
    assert sizes.startswith(f"{LABEL}: {german} ")
    if style in SIZES:
        assert SIZES[style] in sizes.replace(" Überschrift:", " · Überschrift:").replace(
            " Zwischenüberschrift:", " · Zwischenüberschrift:")


# The ten msgids round 88 added (Rulings 4348, 4370g): (context, msgid). «Headings» and «Standard»
# were there before.
NEW_MSGIDS = [
    (None, "How page titles and session names look on the families' pages."),
    (None, "Large"),
    (None, "Capitals"),
    ("earlier look", "Standard headings"),
    ("earlier look", "Large headings"),
    ("earlier look", "Headings in capitals"),
    (None, "%(size)s px, extra bold (%(phone)s px on phones)"),
    (None, "%(size)s px, extra bold, in capitals (%(phone)s px on phones)"),
    (None, "%(size)s px, extra bold"),
    (None, "%(size)s px, extra bold, in capitals"),
]


def test_no_sharp_s():
    """Ruling 4371d: the ten new translations as the catalogue has them, Swiss «ss» throughout."""
    with translation.override("de"):
        german = [translation.pgettext(context, msgid) if context else translation.gettext(msgid)
                  for context, msgid in NEW_MSGIDS]
    assert len(set(german)) == len(NEW_MSGIDS)
    for (_context, msgid), words in zip(NEW_MSGIDS, german, strict=True):
        assert words != msgid, msgid  # translated
        assert "ß" not in words, (msgid, words)
