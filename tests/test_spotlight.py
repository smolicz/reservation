"""Round 37: a session in the spotlight (Rulings 454-480)."""
import importlib
from io import StringIO

import pytest
from django.contrib.auth.models import Permission, User
from django.core.management import call_command
from django.urls import reverse
from django.utils import translation

from signups.models import Category, Session
from tests.factories import make_session
from tests.test_admin import change_url, session_post

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
HELP = "The next session ticked like this appears large at the top of the home page, above the list."
BOX = 'name="spotlight"'


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


def staff(client, *codenames):
    user = User.objects.create_user("organiser", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    client.force_login(user)
    return client


# --- the field (Ruling 454) ------------------------------------------------------------

def test_the_field_is_off_by_default_with_its_words():
    field = Session._meta.get_field("spotlight")
    assert field.default is False
    with translation.override("en"):
        assert str(field.verbose_name) == "show in the spotlight"
        assert str(field.help_text) == HELP
    assert make_session().spotlight is False


def test_the_migration_only_adds_the_field():
    migration = importlib.import_module("signups.migrations.0013_session_spotlight").Migration
    assert migration.dependencies == [("signups", "0012_category_colour")]
    assert [(op.__class__.__name__, op.model_name, op.name) for op in migration.operations] == [
        ("AddField", "session", "spotlight"),
    ]
    assert migration.operations[0].field.default is False


def test_models_need_no_further_migration():
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


# --- the session form (Ruling 467) -----------------------------------------------------

def test_the_tick_follows_the_categories_and_the_new_category_box(admin_client):
    Category.objects.create(name="Toddlers")
    session = make_session()
    for url in (reverse("admin:signups_session_add"), change_url(session)):
        body = admin_client.get(url, **EN).content.decode()
        assert (body.index('name="categories"') < body.index('name="new_category"')
                < body.index(BOX) < body.index('name="starts_at_0"'))
        assert '<label class="vCheckboxLabel" for="id_spotlight">Show in the spotlight</label>' in body
        assert HELP in body


def test_without_the_new_category_box_the_tick_follows_the_categories(client):
    Category.objects.create(name="Toddlers")
    session = make_session()
    organiser = staff(client, "view_session", "change_session")
    body = organiser.get(change_url(session), **EN).content.decode()
    assert 'name="new_category"' not in body
    assert body.index('name="categories"') < body.index(BOX) < body.index('name="starts_at_0"')


def test_the_form_saves_the_tick_and_takes_it_off_again(admin_client):
    session = make_session()
    assert admin_client.post(change_url(session), session_post(session, spotlight="on"), **EN).status_code == 302
    session.refresh_from_db()
    assert session.spotlight is True
    assert admin_client.post(change_url(session), session_post(session), **EN).status_code == 302
    session.refresh_from_db()
    assert session.spotlight is False


def test_the_session_list_filters_by_the_tick_without_a_new_column(admin_client):
    make_session(title="Summer party", spotlight=True)
    make_session(title="Weekly gym")
    url = reverse("admin:signups_session_changelist")
    body = admin_client.get(url, **EN).content.decode()
    assert "By show in the spotlight" in body
    assert "?spotlight__exact=1" in body and "?spotlight__exact=0" in body
    assert "column-spotlight" not in body
    ticked = admin_client.get(url, {"spotlight__exact": "1"}, **EN).content.decode()
    assert "Summer party" in ticked and "Weekly gym" not in ticked
    unticked = admin_client.get(url, {"spotlight__exact": "0"}, **EN).content.decode()
    assert "Weekly gym" in unticked and "Summer party" not in unticked


# --- a copy starts without it (Rulings 465, 467) -----------------------------------------

def test_a_copy_starts_with_the_tick_off(admin_client):
    source = make_session(title="Summer party", spotlight=True)
    response = admin_client.get(f"{reverse('admin:signups_session_add')}?copy_from={source.pk}", **EN)
    assert response.status_code == 200
    form = response.context["adminform"].form
    assert form.initial["title"] == "Summer party"  # it is a copy
    assert "spotlight" not in form.initial
    body = response.content.decode()
    box = body[body.index(BOX) - 80: body.index(BOX) + 80]
    assert "checked" not in box
