"""Round 50, plain words: Swiss German in the organiser area (Rulings 797-807, 820-830)."""
import gettext as gnu_gettext
import re
from html import unescape
from pathlib import Path

import django
import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext, pgettext

from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DJANGO = Path(django.__file__).parent
ADMIN_MO = DJANGO / "contrib/admin/locale/de/LC_MESSAGES/django.mo"
ADMIN_JS_MO = DJANGO / "contrib/admin/locale/de/LC_MESSAGES/djangojs.mo"
# Ruling 799, 825: the catalogues whose German may reach a page here.
SWEPT = [
    DJANGO / "conf/locale/de/LC_MESSAGES/django.mo",
    ADMIN_MO,
    DJANGO / "contrib/auth/locale/de/LC_MESSAGES/django.mo",
]
PO = Path(__file__).resolve().parent.parent / "locale/de/LC_MESSAGES/django.po"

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


# Ruling 799, 802, 825: no «ß».


def with_sharp_s(path):
    """Django's msgids whose German in this catalogue has «ß»."""
    return sorted(
        (msgid for msgid, german in catalogue(path).items() if "ß" in german),
        key=str,
    )


def test_every_djangos_german_with_sharp_s_is_ours_with_ss():
    found = [msgid for path in SWEPT for msgid in with_sharp_s(path)]
    assert len(found) >= 9  # Ruling 825 names nine; a Django without them would make this empty
    with translation.override("de"):
        for msgid in found:
            assert isinstance(msgid, str), msgid  # a plural would need ngettext here
            if "\x04" in msgid:
                german = pgettext(*msgid.split("\x04"))
            else:
                german = gettext(msgid)
            assert "ß" not in german, msgid
            assert german != msgid, msgid  # still German


def test_the_swiss_german_is_djangos_with_ss():
    with translation.override("de"):
        assert gettext("Close") == "Schliessen"
        assert gettext("Ensure this value is greater than or equal to %(limit_value)s.") == (
            "Dieser Wert muss grösser oder gleich %(limit_value)s sein."
        )
        assert gettext("Date out of range") == "Datum ausserhalb des zulässigen Bereichs"
        assert gettext("Belarusian") == "Weissrussisch"


def test_djangos_javascript_german_has_no_sharp_s():
    # Nothing of ours overrides it (Ruling 802); a Django that adds a «ß» fails here.
    assert with_sharp_s(ADMIN_JS_MO) == []


def test_our_catalogue_has_no_sharp_s():
    assert "ß" not in PO.read_text(encoding="utf-8")


def test_a_view_only_change_page_says_schliessen(client):
    session = make_session()
    staff(client, "view_session")
    html = page(client, reverse("admin:signups_session_change", args=[session.pk]))
    assert re.search(r'<a href="[^"]*" class="closelink">Schliessen</a>', html)
    assert "ß" not in html
    assert_none_replaced(html, "view only")


def test_the_login_error_in_swiss_german(client):
    html = client.post(
        reverse("admin:login"), {"username": "nobody", "password": "wrong"}, **DE
    ).content.decode()
    assert "Gross-/Kleinschreibung" in html and "ß" not in html


def test_the_german_organiser_pages_have_no_sharp_s(admin_client):
    session = make_session()
    make_signup(session)
    for url in [
        reverse("admin:index"),
        reverse("admin:signups_session_changelist"),
        reverse("admin:signups_session_change", args=[session.pk]),
        reverse("admin:signups_session_history", args=[session.pk]),
        reverse("admin:signups_signup_changelist"),
        reverse("admin:signups_signup_add"),
    ]:
        assert "ß" not in page(admin_client, url), url


# Ruling 800, 826: the app is called «Programm».


def app_caption(html):
    """The signups app's name in an app list (the index's or the sidebar's)."""
    found = re.findall(
        r'<div class="app-signups module[^"]*">\s*<table>\s*<caption>\s*'
        r'<a href="/admin/signups/" class="section" title="[^"]*">([^<]+)</a>',
        html,
    )
    return found


def breadcrumbs(html):
    crumbs = re.search(r'<div class="breadcrumbs">(.*?)</div>', html, re.S).group(1)
    return re.findall(r"<a href=\"[^\"]+\">([^<]+)</a>", crumbs)


@pytest.mark.parametrize("headers, name, home, plural", [
    (DE, "Programm", "Start", "Anmeldungen"),
    (EN, "Programme", "Home", "Sign-ups"),
])
def test_the_app_name(admin_client, headers, name, home, plural):
    assert app_caption(page(admin_client, reverse("admin:index"), headers)) == [name]
    signups = page(admin_client, reverse("admin:signups_signup_changelist"), headers)
    assert app_caption(signups) == [name]  # the sidebar
    assert breadcrumbs(signups) == [home, name]
    crumbs = re.search(r'<div class="breadcrumbs">(.*?)</div>', signups, re.S).group(1)
    assert unescape(text(crumbs)) == (
        f"{home} › {name} › {plural}"
    )


@pytest.mark.parametrize("headers, name", [(DE, "Programm"), (EN, "Programme")])
def test_the_year_breadcrumb(admin_client, headers, name):
    html = page(admin_client, "/admin/signups/session/year/", headers)
    assert breadcrumbs(html)[1] == name


def test_sign_ups_is_still_the_list():
    with translation.override("de"):
        from signups.models import Signup

        assert str(Signup._meta.verbose_name_plural) == "Anmeldungen"
        assert gettext("Programme") == "Programm"


# Ruling 801, 820: a family's numbers, in plain words.

NUMBER = {
    "de": "Bitte eine Zahl von 0 bis 20 eingeben.",
    "en": "Please enter a number from 0 to 20.",
}
WRONG = ["-1", "21", "x"]


def headers_for(language):
    return {"HTTP_ACCEPT_LANGUAGE": language}


def field_error(name, message):
    return f'<ul class="errorlist" id="id_{name}_error"><li>{message}</li></ul>'


@pytest.mark.parametrize("language", ["de", "en"])
@pytest.mark.parametrize("field", ["adults", "children"])
@pytest.mark.parametrize("wrong", WRONG)
def test_a_wrong_number_on_the_sign_up_form(client, language, field, wrong):
    s = make_session()
    data = {"name": "Anna", "email": "anna@example.ch", "adults": 1, "children": 1, "website": ""}
    response = client.post(
        reverse("session_detail", args=[s.public_id]), {**data, field: wrong}, **headers_for(language)
    )
    assert response.status_code == 200
    html = response.content.decode()
    message = NUMBER[language]
    assert f'<li><a href="#id_{field}">{message}</a></li>' in html  # the summary
    assert field_error(field, message) in html
    assert html.count(message) == 2
    assert "%(" not in html


@pytest.mark.parametrize("language", ["de", "en"])
@pytest.mark.parametrize("field", ["adults", "children"])
@pytest.mark.parametrize("wrong", WRONG)
def test_a_wrong_number_on_the_manage_page(client, language, field, wrong):
    su = make_signup(make_session(), adults=1, children=1)
    data = {"action": "update", "adults": 1, "children": 1, field: wrong}
    response = client.post(reverse("manage", args=[su.token]), data, **headers_for(language))
    assert response.status_code == 200
    html = response.content.decode()
    assert field_error(field, NUMBER[language]) in html
    assert "%(" not in html
    su.refresh_from_db()
    assert (su.adults, su.children) == (1, 1)


def test_both_wrong_lists_both(client):
    s = make_session()
    data = {"name": "Anna", "email": "anna@example.ch", "adults": -1, "children": 21, "website": ""}
    html = client.post(reverse("session_detail", args=[s.public_id]), data, **DE).content.decode()
    links = re.findall(r'<li><a href="#(id_\w+)">(.*?)</a></li>', html)
    assert links == [("id_adults", NUMBER["de"]), ("id_children", NUMBER["de"])]


def test_the_limits_still_count(client):
    s = make_session()
    data = {"name": "Anna", "email": "anna@example.ch", "adults": 20, "children": 0, "website": ""}
    response = client.post(reverse("session_detail", args=[s.public_id]), data, **DE)
    assert response.status_code == 302
    su = make_signup(make_session(), adults=1, children=1)
    data = {"action": "update", "adults": 0, "children": 20}
    response = client.post(reverse("manage", args=[su.token]), data, **DE)
    assert response.status_code == 302
    su.refresh_from_db()
    assert (su.adults, su.children) == (0, 20)


def test_the_message_follows_the_language_it_is_shown_in():
    from signups.forms import NumbersForm

    for language in ("de", "en"):
        with translation.override(language):
            form = NumbersForm({"adults": "x", "children": "-1"})
            assert form.errors == {"adults": [NUMBER[language]], "children": [NUMBER[language]]}
