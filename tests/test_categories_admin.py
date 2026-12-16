"""Categories in the organiser area (Ruling 222 as amended by §8.10)."""
import re
from datetime import timedelta

import pytest
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from django.utils import timezone

from signups.models import Category, Session
from tests.factories import make_session

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def list_url():
    return reverse("admin:signups_category_changelist")


def staff(client, *codenames):
    user = User.objects.create_user("organiser", password="unused", is_staff=True)
    user.user_permissions.add(*Permission.objects.filter(codename__in=codenames))
    client.force_login(user)
    return client


def count_cell(body, category):
    row = re.search(rf'<tr[^>]*>(?:(?!</tr>).)*?{re.escape(category.name)}(.*?)</tr>', body, re.S).group(1)
    return re.search(r'<td class="field-coming_sessions">(.*?)</td>', row).group(1)


def test_admin_list_counts_coming_sessions_only(admin_client):
    toddlers, family = Category.objects.create(name="Toddlers"), Category.objects.create(name="Family")
    now = timezone.now()
    coming = make_session()
    under_way = make_session(starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1))
    past = make_session(starts_at=now - timedelta(days=2))
    cancelled = make_session(cancelled_at=now)
    for session in (coming, under_way, past, cancelled):
        session.categories.add(toddlers)
    past.categories.add(family)
    body = admin_client.get(list_url(), **EN).content.decode()
    assert "Coming sessions" in body
    assert count_cell(body, toddlers) == "2"
    assert count_cell(body, family) == "0"


def test_admin_order_editable_in_list(admin_client):
    category = Category.objects.create(name="Toddlers")
    body = admin_client.get(list_url(), **EN).content.decode()
    assert 'name="form-0-order"' in body and 'name="form-0-name"' not in body
    data = {
        "form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 1, "form-MIN_NUM_FORMS": 0,
        "form-MAX_NUM_FORMS": 1000, "form-0-id": category.pk, "form-0-order": 5, "_save": "Save",
    }
    assert admin_client.post(list_url(), data, **EN).status_code == 302
    category.refresh_from_db()
    assert category.order == 5 and category.name == "Toddlers"


def test_category_form_takes_a_name_and_an_order(admin_client):
    response = admin_client.post(
        reverse("admin:signups_category_add"), {"name": "Für Eltern", "order": 2}, **EN
    )
    assert response.status_code == 302
    category = Category.objects.get()
    assert (category.name, category.slug, category.order, category.is_example) == (
        "Für Eltern", "fur-eltern", 2, False,
    )


def test_category_form_names_a_taken_name_at_its_box(admin_client):
    Category.objects.create(name="Toddlers")
    response = admin_client.post(
        reverse("admin:signups_category_add"), {"name": "toddlers", "order": 0}, **EN
    )
    assert response.status_code == 200
    form = response.context["adminform"].form
    assert form.errors == {"name": ["A category with this name already exists."]}
    assert Category.objects.count() == 1
    response = admin_client.post(
        reverse("admin:signups_category_add"), {"name": " TODDLERS ", "order": 0}, **EN
    )
    assert response.context["adminform"].form.errors == {"name": ["A category with this name already exists."]}


def test_list_edits_the_order_of_a_kept_duplicate(admin_client):
    """A duplicate the name-key migration kept apart (Ruling 291) can still be ordered in
    the list, which has no name box to show an error at."""
    first = Category.objects.create(name="Ältere Kinder")
    kept = Category.objects.create(name="Kinder")
    Category.objects.filter(pk=kept.pk).update(name="ältere kinder", name_key=f"ältere kinder#{kept.pk}")
    data = {
        "form-TOTAL_FORMS": 2, "form-INITIAL_FORMS": 2, "form-MIN_NUM_FORMS": 0,
        "form-MAX_NUM_FORMS": 1000, "form-0-id": first.pk, "form-0-order": 0,
        "form-1-id": kept.pk, "form-1-order": 3, "_save": "Save",
    }
    assert admin_client.post(list_url(), data, **EN).status_code == 302
    kept.refresh_from_db()
    assert kept.order == 3 and kept.name_key == f"ältere kinder#{kept.pk}"


def test_session_form_shows_checkboxes_and_edit_link_by_permission(client, admin_client):
    family = Category.objects.create(name="Whole family", order=2)
    toddlers = Category.objects.create(name="Toddlers", order=1)
    link = f'<a href="{list_url()}">Edit categories</a>'
    body = admin_client.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert f'type="checkbox" name="categories" value="{toddlers.pk}"' in body
    assert body.index('name="map_link"') < body.index('name="categories"') < body.index('name="starts_at_0"')
    boxes = re.findall(r'name="categories" value="(\d+)"', body)
    assert boxes == [str(toddlers.pk), str(family.pk)]  # in category order
    assert link in body
    # Django's "+" opens a window that cannot tick a new box: not offered.
    assert 'id="add_id_categories"' not in body
    assert "Hold down" not in body

    organiser = staff(client, "add_session", "change_session", "view_session")
    body = organiser.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert f'type="checkbox" name="categories" value="{toddlers.pk}"' in body and link not in body

    user = User.objects.get(username="organiser")
    user.user_permissions.add(Permission.objects.get(codename="add_category"))
    body = organiser.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert link in body


def test_session_form_saves_the_ticked_categories(admin_client):
    from tests.test_admin import change_url, session_post

    toddlers, family = Category.objects.create(name="Toddlers"), Category.objects.create(name="Family")
    session = make_session()
    response = admin_client.post(change_url(session), session_post(session, categories=[family.pk]), **EN)
    assert response.status_code == 302
    assert list(session.categories.all()) == [family]
    admin_client.post(change_url(session), session_post(session), **EN)
    assert list(session.categories.all()) == []
    assert toddlers.sessions.count() == 0


def test_session_list_filters_by_category(admin_client):
    toddlers = Category.objects.create(name="Toddlers")
    make_session(title="Gym").categories.add(toddlers)
    make_session(title="Parents' evening")
    url = reverse("admin:signups_session_changelist")
    body = admin_client.get(url, **EN).content.decode()
    assert f"?categories__id__exact={toddlers.pk}" in body
    body = admin_client.get(url, {"categories__id__exact": toddlers.pk}, **EN).content.decode()
    assert "Gym" in body and "Parents&#x27; evening" not in body


def test_view_only_session_page_names_the_categories(client):
    session = make_session()
    session.categories.add(Category.objects.create(name="Toddlers"), Category.objects.create(name="Family"))
    viewer = staff(client, "view_session")
    body = viewer.get(reverse("admin:signups_session_change", args=[session.pk]), **EN).content.decode()
    assert "Family, Toddlers" in body
    assert Session.objects.count() == 1
