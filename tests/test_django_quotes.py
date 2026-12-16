"""Django's admin messages in the club's quotes: «…», as everywhere else in the app, not
Django's German „…“ (Ruling 894, docs/superpowers/specs/2026-12-16-plain-words-design.md §6)."""
import gettext
from pathlib import Path

import django
import pytest
from django.utils import translation

ADMIN_DE = Path(django.__file__).parent / "contrib/admin/locale/de/LC_MESSAGES/django.mo"


def django_admin_quoted():
    """The admin msgids whose German in Django's own catalogue has „ or “."""
    with ADMIN_DE.open("rb") as mo:
        catalogue = gettext.GNUTranslations(mo)._catalog
    return sorted(
        msgid for msgid, german in catalogue.items()
        if isinstance(msgid, str) and msgid and isinstance(german, str) and ("„" in german or "“" in german)
    )


def test_django_has_such_messages():
    assert len(django_admin_quoted()) >= 15  # the check below is not empty


@pytest.mark.parametrize("msgid", django_admin_quoted())
def test_each_admin_message_uses_the_clubs_quotes(msgid):
    with translation.override("de"):
        german = translation.gettext(msgid)
    assert german != msgid
    assert "„" not in german and "“" not in german, german


def test_the_common_ones_read_well():
    with translation.override("de"):
        assert translation.gettext("The {name} “{obj}” was changed successfully.") == (
            "{name} «{obj}» wurde erfolgreich geändert.")
        assert translation.gettext("Added “%(object)s”.") == "«%(object)s» hinzugefügt."
        assert translation.gettext("Breadcrumbs") == "Navigationspfad"


@pytest.mark.django_db
def test_the_breadcrumbs_are_named_in_german(admin_client):
    html = admin_client.get("/admin/signups/session/", HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert '<nav aria-label="Navigationspfad">' in html
