"""German for round 94, choices you can see («Auswahl, die man sieht»): Ruling 4933's strings, Swiss
«ss», formal «Sie», «» quotes. The cards' names are today's option words, so they need nothing new.
The «Feel» help says only what is true since Ruling 4961d; its German is written by the main session,
and until the catalogue has it, the tests that read it fail as expected."""
import re
from datetime import timedelta

import pytest
from django.utils import timezone, translation
from django.utils.translation import gettext, pgettext

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_earlier_looks import MODERN
from theming.models import EarlierLook
from theming.presets import FEEL_FIELDS, FEELS

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
# Ruling 4961d: the pages draw the pattern on a light header too, so the help names the edge alone.
HELP_EN = ("Corners, cards, buttons, the header's edge and pattern in one click. Each can still be changed on "
           "its own below. The edge shows with a coloured header.")
HELP = ("Ecken, Karten, Schaltflächen, Rand der Kopfzeile und Muster mit einem Klick. Jede Einstellung lässt "
        "sich unten weiterhin einzeln ändern. Der Rand zeigt sich bei farbiger Kopfzeile.")
NAMES = ["Ruhig", "Freundlich", "Verspielt", "Sportlich"]
NEW_GERMAN = pytest.mark.xfail(reason="German written by the main session", strict=False)


def test_the_strings_in_german():
    with translation.override("de"):
        assert pgettext("feel", "Feel") == "Wirkung"
        assert [str(feel["label"]) for feel in FEELS] == NAMES
        assert pgettext("feel", "As before") == "Wie vorher"
        assert pgettext("earlier look", "Feel: %(feel)s") % {"feel": "Verspielt"} == "Wirkung: Verspielt"
    assert "ß" not in HELP + "".join(NAMES)


@NEW_GERMAN
def test_the_help_in_german():
    with translation.override("de"):
        assert gettext(HELP_EN) == HELP


def feel_section(admin_client):
    set_appearance(**MODERN)
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    section = html[html.index('<section class="appearance-presets appearance-feel"'):]
    return section[:section.index("</section>")]


def test_the_feels_in_the_editor_in_german(admin_client):
    section = feel_section(admin_client)
    assert '<h2 id="appearance-feel-heading">Wirkung</h2>' in section
    assert re.findall(r"</span></span></span>(\w+)\n    </button>", section) == NAMES
    assert section.rstrip().endswith('hidden>Wie vorher</button>\n  </div>')


@NEW_GERMAN
def test_the_help_in_the_editor_in_german(admin_client):
    assert f'<p class="help" id="appearance-feel-help">{HELP}</p>' in feel_section(admin_client)


def test_recently_used_names_the_feel_in_german(admin_client):
    set_appearance(**MODERN)
    playful = {name: FEELS[2][name] for name in FEEL_FIELDS}
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, **playful}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, **playful, "background": "tinted"}, used_until=now - timedelta(hours=1))
    html = admin_client.get(CHANGE_URL, **DE).content.decode()
    start = html.index('id="appearance-presets"')
    found = re.findall(r'class="appearance-preset-label">(.*?)\s*<(?:span|small)',
                       html[start:html.index("</section>", start)], re.S)
    assert found == ["Wirkung: Verspielt", "Hintergrund leicht getönt · Wirkung: Verspielt"]
