"""German for round 24 (categories)."""
import re

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import translation

from signups import demo
from signups.models import Category
from tests.factories import make_session

pytestmark = pytest.mark.django_db
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}


@pytest.fixture(autouse=True)
def _german(settings):
    settings.LANGUAGE_CODE = "de"
    cache.clear()


def home(client, query=""):
    return client.get("/" + query, **DE).content.decode()


def two_categories():
    small = Category.objects.create(name="Kleinkinder", order=1)
    school = Category.objects.create(name="Schulkinder", order=2)
    make_session(title="Turnen").categories.add(small)
    make_session(title="Laternen").categories.add(school)
    return small, school


def test_row_in_german(client):
    two_categories()
    html = home(client)
    assert '<nav class="category-row" aria-label="Kategorien">' in html
    assert re.search(r'aria-current="page"><span>.*?</svg>Alle</span>', html, re.S)


def test_empty_category_in_german(client):
    two_categories()
    Category.objects.create(name="Babys", order=3)
    html = home(client, "?category=babys")
    assert "In dieser Kategorie sind gerade keine Anlässe geplant." in html
    assert '<a href="/">Alle Anlässe anzeigen</a>' in html


def test_more_labels_in_german(client):
    session = make_session(title="Viele")
    for order, name in enumerate(["A", "B", "C", "D", "E"]):
        session.categories.add(Category.objects.create(name=name, order=order))
    make_session(title="Andere").categories.add(Category.objects.create(name="F", order=9))
    assert '<span class="vh">2 weitere</span>' in home(client)


def test_admin_in_german(admin_client):
    form = admin_client.get(reverse("admin:signups_session_add"), **DE).content.decode()
    assert (f'<a href="{reverse("admin:signups_category_changelist")}" target="_blank" rel="noopener">'
            "Kategorien bearbeiten (öffnet in einem neuen Tab)</a>") in form
    assert '<label for="id_new_category">Neue Kategorie:</label>' in form
    assert ("Wird beim Speichern hinzugefügt und angekreuzt. Gibt es schon eine Kategorie mit diesem "
            "Namen, wird diese angekreuzt.") in form
    Category.objects.create(name="Kleinkinder")
    listing = admin_client.get(reverse("admin:signups_category_changelist"), **DE).content.decode()
    assert "Kommende Anlässe" in listing and "Reihenfolge" in listing
    add = admin_client.get(reverse("admin:signups_category_add"), **DE).content.decode()
    assert "Kleinere Zahlen kommen zuerst." in add
    taken = admin_client.post(reverse("admin:signups_category_add"), {"name": "Kleinkinder", "order": 0}, **DE)
    assert "Eine Kategorie mit diesem Namen gibt es schon." in taken.content.decode()


def test_demo_categories_in_german():
    with translation.override("de"):
        demo.create_examples()
    names = list(Category.objects.order_by("order").values_list("name", flat=True))
    assert names == ["Kleinkinder", "Schulkinder", "Ganze Familie"]


def test_delete_page_in_german(admin_client):
    small, school = Category.objects.create(name="Kleinkinder"), Category.objects.create(name="Schulkinder")
    make_session(title="Turnen").categories.add(small, school)
    make_session(title="Laternen").categories.add(school)
    page = admin_client.get(reverse("admin:signups_category_delete", args=[small.pk]), **DE).content.decode()
    assert "Sie wird von 1 Anlass entfernt; der Anlass bleibt." in page
    page = admin_client.get(reverse("admin:signups_category_delete", args=[school.pk]), **DE).content.decode()
    assert "Sie wird von 2 Anlässen entfernt; die Anlässe bleiben." in page


def test_remove_examples_in_german(admin_client):
    with translation.override("de"):
        demo.create_examples()
    page = admin_client.get(reverse("admin:signups_session_remove_examples"), **DE).content.decode()
    assert "Beispiel-Kategorien, die kein Anlass verwendet, werden ebenfalls entfernt." in page
