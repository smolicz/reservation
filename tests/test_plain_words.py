"""Round 50, plain words: Swiss German in the organiser area (Rulings 797-807, 820-830)."""
import gettext as gnu_gettext
import re
from pathlib import Path

import django
import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext

from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DJANGO = Path(django.__file__).parent
ADMIN_MO = DJANGO / "contrib/admin/locale/de/LC_MESSAGES/django.mo"

# Ruling 798 and 824: Django's msgid, Django's German, ours.
SAME_WORD = {
    "Save and add another": ("Sichern und neu hinzufügen", "Speichern und neu hinzufügen"),
    "Save and continue editing": ("Sichern und weiter bearbeiten", "Speichern und weiter bearbeiten"),
    "Save as new": ("Als neu sichern", "Als neu speichern"),
    "Save and view": ("Sichern und ansehen", "Speichern und ansehen"),
    "History": ("Geschichte", "Verlauf"),
    "Change history: %s": ("Änderungsgeschichte: %s", "Verlauf: %s"),
    "Select %s to change": ("%s zur Änderung auswählen", "%s auswählen"),
    "Select %s to view": ("%s zum Ansehen auswählen", "%s auswählen"),
    "Recent actions": ("Neueste Aktionen", "Zuletzt bearbeitet"),
    "My actions": ("Meine Aktionen", "Von Ihnen"),
    "This object doesn’t have a change history. It probably wasn’t added via this admin site.": (
        "Dieses Objekt hat keine Änderungsgeschichte. Es wurde möglicherweise nicht über "
        "diese Verwaltungsseiten angelegt.",
        "Zu diesem Eintrag gibt es keinen Verlauf. Er wurde wohl nicht hier im "
        "Verwaltungsbereich erfasst.",
    ),
}

# Django's words that must not show on a German page (Rulings 805, 827): «Sichern» as a
# word of its own (never inside «Speichern»), and the rest wherever they stand.
REPLACED = [
    re.compile(r"\b[Ss]ichern\b"),
    re.compile(r"[Gg]eschichte"),
    re.compile("zur Änderung auswählen"),
    re.compile("zum Ansehen auswählen"),
    re.compile("Neueste Aktionen"),
    re.compile("Meine Aktionen"),
]


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"


def catalogue(path):
    with open(path, "rb") as f:
        return gnu_gettext.GNUTranslations(f)._catalog


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def staff(client, *codenames):
    user = User.objects.create_user("helper", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    client.force_login(user)
    return client


def page(client, url, headers=DE):
    response = client.get(url, **headers)
    assert response.status_code == 200, url
    return response.content.decode()


def assert_none_replaced(html, url):
    for word in REPLACED:
        assert not word.search(html), (word.pattern, url)


# Ruling 798, 824: Django's words, in the project catalogue.


def test_the_reworded_msgids_are_djangos_own():
    admin = catalogue(ADMIN_MO)
    for msgid, (djangos, ours) in SAME_WORD.items():
        assert admin[msgid] == djangos, msgid
        assert djangos != ours


def test_our_german_wins_over_djangos():
    with translation.override("de"):
        for msgid, (_, ours) in SAME_WORD.items():
            assert gettext(msgid) == ours, msgid


def test_the_english_stays_djangos():
    with translation.override("en"):
        for msgid in SAME_WORD:
            assert gettext(msgid) == msgid


def test_the_german_pages_show_none_of_djangos_words(admin_client):
    session = make_session()
    make_signup(session)
    urls = [
        reverse("admin:index"),
        reverse("admin:signups_session_changelist"),
        reverse("admin:signups_session_change", args=[session.pk]),
        reverse("admin:signups_session_history", args=[session.pk]),
        reverse("admin:signups_signup_changelist"),
        reverse("admin:signups_signup_add"),
    ]
    for url in urls:
        assert_none_replaced(page(admin_client, url), url)


def test_the_index_box_in_german(admin_client):
    words = text(page(admin_client, reverse("admin:index")))
    assert "Zuletzt bearbeitet" in words and "Von Ihnen" in words


def test_the_sessions_list_title_in_german(admin_client):
    html = page(admin_client, reverse("admin:signups_session_changelist"))
    assert "<h1>Anlass auswählen</h1>" in html


def test_the_change_page_in_german(admin_client):
    session = make_session()
    html = page(admin_client, reverse("admin:signups_session_change", args=[session.pk]))
    assert 'value="Speichern"' in html
    assert 'value="Speichern und neu hinzufügen"' in html
    assert 'value="Speichern und weiter bearbeiten"' in html
    history = reverse("admin:signups_session_history", args=[session.pk])
    assert re.search(rf'<a href="{re.escape(history)}" class="historylink">Verlauf</a>', html)


def test_the_history_page_of_a_session_made_in_code(admin_client):
    session = make_session(title="Waldnachmittag")
    html = page(admin_client, reverse("admin:signups_session_history", args=[session.pk]))
    assert "<h1>Verlauf: Waldnachmittag (" in html
    assert (
        "Zu diesem Eintrag gibt es keinen Verlauf. Er wurde wohl nicht hier im "
        "Verwaltungsbereich erfasst."
    ) in text(html)


def test_save_and_view_for_someone_who_may_add_but_not_change(client):
    staff(client, "add_signup", "view_signup", "view_session")
    html = page(client, reverse("admin:signups_signup_add"))
    assert 'value="Speichern und ansehen"' in html
    assert_none_replaced(html, "add")


def test_the_english_pages_keep_djangos_words(admin_client):
    session = make_session()
    html = page(admin_client, reverse("admin:signups_session_change", args=[session.pk]), EN)
    assert 'value="Save and add another"' in html and 'value="Save and continue editing"' in html
    assert ">History</a>" in html
    assert "<h1>Select session to change</h1>" in page(
        admin_client, reverse("admin:signups_session_changelist"), EN
    )
