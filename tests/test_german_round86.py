"""German for round 86, the look on one sheet: the page's title, the editor's link, the intro,
the colours' roles and notes, the contrast grid's words, the fonts, the logo, the shapes and the
Copy buttons' names (Rulings 4132, 4145, 4148); and the German worst case on one A4 page (4144)."""
import re

import pytest
from django.utils import timezone, translation
from django.utils.formats import date_format

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_look_on_one_sheet import URL, WORST, codes, on_sheet, with_logo, words
from tests.test_organisers_pages_tidy import needs_chromium

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}

TITLE = "Ihr Erscheinungsbild auf einem Blatt"
LINK = "Erscheinungsbild auf einem Blatt"
GERMAN = {
    # The page and the link (4132).
    "Your look on one sheet": TITLE,
    "Look on one sheet": LINK,
    "The saved look of %(club)s as of %(date)s. For flyers, posters and pictures made elsewhere.":
        "Das gespeicherte Erscheinungsbild von %(club)s, Stand %(date)s. "
        "Für Flyer, Plakate und Bilder, die anderswo entstehen.",
    "Changes you have not saved are not on this sheet.":
        "Änderungen, die Sie noch nicht gespeichert haben, stehen nicht auf diesem Blatt.",
    "Until %(date)s the site shows the style “%(name)s”. This sheet shows your own look.":
        "Bis zum %(date)s zeigt die Website die Vorlage «%(name)s». Dieses Blatt zeigt Ihr eigenes Erscheinungsbild.",
    # The sections.
    "On the pages and on paper": "Auf den Seiten und auf Papier",
    "On dark screens": "Auf dunklen Bildschirmen",
    "On paper and in emails": "Auf Papier und in E-Mails",
    "On the pages": "Auf den Seiten",
    "Text on colour": "Text auf Farbe",
    "Fonts": "Schriften",
    "Logo and icon": "Logo und Symbol",
    "Shapes": "Formen",
    # The roles.
    "Club colour as chosen": "Vereinsfarbe, wie gewählt",
    "Links and words in the club colour": "Links und Wörter in der Vereinsfarbe",
    "Outlines": "Umrandungen",
    "Outline": "Umrandung",
    "Page background": "Seitenhintergrund",
    "Text": "Text",
    "Quiet text": "Zurückhaltender Text",
    "Lines and borders": "Linien und Rahmen",
    "Glow, left": "Leuchten links",
    "Glow, right": "Leuchten rechts",
    "Text on it": "Text darauf",
    "With a fine paper grain.": "Mit feiner Papierstruktur.",
    # Why a colour differs.
    "Made darker so the text on it stays readable.": "Dunkler gemacht, damit der Text darauf gut lesbar bleibt.",
    "Made lighter so the text on it stays readable.": "Heller gemacht, damit der Text darauf gut lesbar bleibt.",
    "Made darker so it stays readable as text on the page.":
        "Dunkler gemacht, damit sie als Text auf der Seite gut lesbar bleibt.",
    "Made lighter for dark pages.": "Für dunkle Seiten aufgehellt.",
    "The pages draw this colour as chosen.": "Die Seiten zeigen diese Farbe, wie sie gewählt wurde.",
    # Print shops (4124).
    "Print shops convert these colours with their own profile. Give them the HEX code and ask for a test print.":
        "Druckereien rechnen diese Farben mit ihrem eigenen Profil um. "
        "Geben Sie ihnen den HEX-Code und bitten Sie um einen Probedruck.",
    # The grid (4125, 4145).
    "Contrast of text on colour, from 1 to 21. 4.5 and more reads well.":
        "Kontrast von Text auf Farbe, von 1 bis 21. Ab 4,5 gut lesbar.",
    "good": "gut",
    "large text only": "nur für grosse Schrift",
    "too weak": "zu schwach",
    "used on your pages": "auf Ihren Seiten verwendet",
    "Large text is 24 px or 19 px bold and up.": "Grosse Schrift ist ab 24 px oder 19 px fett.",
    "Page text": "Seitentext",
    "Club-colour text": "Text in Vereinsfarbe",
    "White": "Weiss",
    "Dark": "Dunkel",
    # The fonts.
    "Text and headings": "Text und Überschriften",
    "Headings": "Überschriften",
    "Where to get it:": "Bezugsquelle:",
    "Licence: SIL Open Font Licence 1.1": "Lizenz: SIL Open Font License 1.1",
    "The device's own font. Nothing to install.": "Die Schrift des jeweiligen Geräts. Nichts zu installieren.",
    "For print, a similar plain font such as Arial.": "Für den Druck eine ähnlich schlichte Schrift wie Arial.",
    "Games afternoon for young and old": "Spielnachmittag für Jung und Alt",
    "Heading": "Überschrift",
    "Subheading": "Zwischenüberschrift",
    "%(size)s px, bold (%(phone)s px on phones)": "%(size)s px, fett (%(phone)s px auf Handys)",
    "%(size)s px, bold": "%(size)s px, fett",
    # The logo and the icons.
    "Download the logo (%(format)s, %(size)s)": "Logo herunterladen (%(format)s, %(size)s)",
    "On the page": "Auf der Seite",
    "On the club colour": "Auf der Vereinsfarbe",
    "On the second colour": "Auf der zweiten Farbe",
    "On a dark page": "Auf einer dunklen Seite",
    "The logo sits on a white plate here, as on the pages.": "Das Logo steht hier auf einer weissen Fläche, wie auf den Seiten.",
    "No logo uploaded yet.": "Noch kein Logo hochgeladen.",
    "Home-screen icon, 512 px": "Symbol für den Startbildschirm, 512 px",
    "iPhone, 180 px": "iPhone, 180 px",
    "As the site shows it today.": "So zeigt es die Website heute.",
    # The shapes.
    "%(corners)s: cards %(card)s, buttons %(button)s": "%(corners)s: Karten %(card)s, Schaltflächen %(button)s",
    "fully round": "ganz rund",
    # Copy, for screen readers (4130).
    "Copy %(code)s (%(role)s)": "%(code)s kopieren (%(role)s)",
}


@pytest.mark.parametrize("english", GERMAN)
def test_each_word_is_german(english):
    with translation.override("de"):
        assert translation.gettext(english) == GERMAN[english]
    assert "ß" not in GERMAN[english]  # Swiss German


# Round 86's review (Rulings 4151a-4151h): the new words, waiting for the main session's catalogue.
# With Larger, the standard sizes are the note (4151a; «Larger»'s note is gone); the dark colours'
# Copy buttons name their section (4151h).
GERMAN_REVIEW = {
    "With the text size “Standard”: heading %(heading)s px, subheading %(subheading)s px, text %(text)s px.":
        "Mit der Schriftgrösse «Standard»: Überschrift %(heading)s px, Zwischenüberschrift %(subheading)s px, "
        "Text %(text)s px.",
    # A Copy button among the dark colours, for screen readers (4151h).
    "Copy %(code)s (%(role)s, dark screens)": "%(code)s kopieren (%(role)s, dunkle Bildschirme)",
}


@pytest.mark.xfail(reason="German written by the main session", strict=False)
@pytest.mark.parametrize("english", GERMAN_REVIEW)
def test_each_new_word_is_german(english):
    with translation.override("de"):
        assert translation.gettext(english) == GERMAN_REVIEW[english]
    assert "ß" not in GERMAN_REVIEW[english]  # Swiss German


def test_the_editor_links_the_sheet_in_german(admin_client):
    set_appearance()
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    assert re.search(rf'<a href="{URL}" target="_blank" rel="noopener" aria-describedby="look-sheet-new-tab">{LINK}</a>', html)


def test_the_sheet_in_german(admin_client):
    set_appearance(club_name="Spielgruppe Sonnenberg", accent="#f2c400", header="colour", dark_mode="auto")
    html = admin_client.get(URL, **DE).content.decode()
    text = words(html)
    assert '<html lang="de">' in html and f"<h1>{TITLE}</h1>" in html
    with translation.override("de"):
        today = date_format(timezone.localdate(), "DATE_FORMAT")
    assert f"Das gespeicherte Erscheinungsbild von Spielgruppe Sonnenberg, Stand {today}." in text
    for german in ("Farben", "Auf den Seiten und auf Papier", "Auf dunklen Bildschirmen", "Text auf Farbe",
                   "Ab 4,5 gut lesbar.", "Weiss", "zu schwach", "Schriften", "Logo und Symbol", "Formen",
                   "Dunkler gemacht, damit sie als Text auf der Seite gut lesbar bleibt."):
        assert german in text, german
    assert re.search(r'<span class="ratio">1,6</span>', html)  # white on the yellow (4145)
    assert f'aria-label="{codes(html)["chosen"]} kopieren (Vereinsfarbe, wie gewählt)"' in html
    assert "ß" not in text


@needs_chromium
def test_the_german_worst_case_on_one_a4_page(admin_client):
    with_logo(logo_alone=False, **WORST)
    from datetime import timedelta

    from theming.models import PlannedLook
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winterzauber am Sonnenberg", starts_on=today,
                               ends_on=today + timedelta(days=20), accent="#1f4e8c")
    [found] = on_sheet(admin_client, [{"url": URL, "width": 1280, "print": True}], DE)
    assert found["pages"] == 1
