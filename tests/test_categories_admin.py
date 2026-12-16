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


LINK = '<a href="{}" target="_blank" rel="noopener">Edit categories (opens in a new tab)</a>'
NEW_BOX = 'name="new_category"'


def test_session_form_shows_checkboxes_and_edit_link_by_permission(client, admin_client):
    family = Category.objects.create(name="Whole family", order=2)
    toddlers = Category.objects.create(name="Toddlers", order=1)
    link = LINK.format(list_url())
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
    assert f'type="checkbox" name="categories" value="{toddlers.pk}"' in body
    assert link not in body and NEW_BOX not in body

    # Ruling 292: the box for a new one with add permission, the link with view or change.
    user = User.objects.get(username="organiser")
    user.user_permissions.add(Permission.objects.get(codename="add_category"))
    body = organiser.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert NEW_BOX in body and link not in body
    for codename in ("view_category", "change_category"):
        user.user_permissions.set(Permission.objects.filter(
            codename__in=["add_session", "change_session", "view_session", codename]
        ))
        body = organiser.get(reverse("admin:signups_session_add"), **EN).content.decode()
        assert link in body and NEW_BOX not in body


def test_category_boxes_are_a_group_named_by_their_label(admin_client):
    """Ruling 300: one group named by the field's label; no description pointing nowhere."""
    Category.objects.create(name="Toddlers")
    Category.objects.create(name="Parents")
    body = admin_client.get(reverse("admin:signups_session_add"), **EN).content.decode()
    assert '<label id="id_categories_label">Categories:</label>' in body
    group = re.search(r'<div id="id_categories"([^>]*)>(.*?)</div>\s*</div>', body, re.S)
    assert ' role="group"' in group.group(1) and ' aria-labelledby="id_categories_label"' in group.group(1)
    assert group.group(2).count('type="checkbox"') == 2
    ids = set(re.findall(r'\sid="([^"]+)"', body))
    described = re.findall(r'aria-describedby="([^"]+)"', body)
    assert described  # the other boxes keep theirs
    assert [ref for value in described for ref in value.split() if ref not in ids] == []
    assert 'aria-describedby="id_new_category_helptext"' in body


def test_session_form_shows_the_new_category_box_under_the_checkboxes(admin_client):
    session = make_session()
    Category.objects.create(name="Toddlers")
    for url in (reverse("admin:signups_session_add"), reverse("admin:signups_session_change", args=[session.pk])):
        body = admin_client.get(url, **EN).content.decode()
        assert body.index('name="categories"') < body.index(NEW_BOX) < body.index('name="starts_at_0"')
        assert '<label for="id_new_category">New category:</label>' in body
        assert "Added and ticked when you save. If a category of that name exists, that one is ticked." in body


def test_view_only_session_page_has_no_new_category_box(client):
    session = make_session()
    viewer = staff(client, "view_session", "add_category")
    body = viewer.get(reverse("admin:signups_session_change", args=[session.pk]), **EN).content.decode()
    assert NEW_BOX not in body and "New category" not in body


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


# ---- A new category from the session form (Ruling 292) ----

def add_post(**changes):
    """The add form's values for a session "Brand new", without saving one."""
    from tests.test_admin import session_post

    start = timezone.now().replace(microsecond=0) + timedelta(days=7)
    unsaved = Session(title="Brand new", place="Hall", starts_at=start, ends_at=start + timedelta(hours=2))
    return session_post(unsaved, **changes)


def test_new_category_is_made_and_ticked_on_add_and_change(admin_client):
    from tests.test_admin import change_url, session_post

    toddlers = Category.objects.create(name="Toddlers", order=1)
    response = admin_client.post(
        reverse("admin:signups_session_add"),
        add_post(categories=[toddlers.pk], new_category="  Babys   und  Eltern "), **EN,
    )
    assert response.status_code == 302
    session = Session.objects.get(title="Brand new")
    babies = Category.objects.get(name="Babys und Eltern")
    assert (babies.slug, babies.order, babies.is_example) == ("babys-und-eltern", 0, False)
    assert set(session.categories.all()) == {toddlers, babies}

    response = admin_client.post(change_url(session), session_post(session, new_category="Draussen"), **EN)
    assert response.status_code == 302
    # The boxes say what is ticked (none were sent), and the new one is ticked too.
    assert [c.name for c in session.categories.all()] == ["Draussen"]
    assert Category.objects.count() == 3


def test_new_category_takes_one_of_the_same_name(admin_client):
    older = Category.objects.create(name="Ältere Kinder", order=3)
    response = admin_client.post(
        reverse("admin:signups_session_add"), add_post(new_category=" ältere  KINDER"), **EN
    )
    assert response.status_code == 302
    assert list(Category.objects.all()) == [older]
    assert list(Session.objects.get(title="Brand new").categories.all()) == [older]
    older.refresh_from_db()
    assert older.name == "Ältere Kinder" and older.order == 3


def test_new_category_ticked_already_is_ticked_once(admin_client):
    toddlers = Category.objects.create(name="Toddlers")
    response = admin_client.post(
        reverse("admin:signups_session_add"),
        add_post(categories=[toddlers.pk], new_category="toddlers"), **EN,
    )
    assert response.status_code == 302
    assert list(Session.objects.get(title="Brand new").categories.all()) == [toddlers]


@pytest.mark.parametrize("typed,error", [
    ("x" * 41, "Ensure this value has at most 40 characters (it has 41)."),
    ("   ", "Enter a name, or leave this box empty."),
])
def test_invalid_new_category_is_an_error_at_its_box_and_keeps_the_rest(admin_client, typed, error):
    toddlers = Category.objects.create(name="Toddlers")
    response = admin_client.post(
        reverse("admin:signups_session_add"),
        add_post(categories=[toddlers.pk], new_category=typed, description="Bring shoes"), **EN,
    )
    assert response.status_code == 200
    assert response.context["adminform"].form.errors == {"new_category": [error]}
    body = response.content.decode()
    assert error in body
    assert 'value="Brand new"' in body and "Bring shoes</textarea>" in body
    assert re.search(rf'value="{toddlers.pk}"[^>]*checked', body)
    assert f'value="{typed}"' in body  # what was typed stays, to be corrected
    assert not Session.objects.exists() and list(Category.objects.all()) == [toddlers]


def test_new_category_is_not_made_when_the_form_has_other_errors(admin_client):
    response = admin_client.post(
        reverse("admin:signups_session_add"), add_post(title="", new_category="Babys"), **EN
    )
    assert response.status_code == 200
    assert "title" in response.context["adminform"].form.errors
    assert not Category.objects.exists()
    assert 'name="new_category" value="Babys"' in response.content.decode()


def test_new_category_needs_add_permission(client):
    from tests.test_admin import change_url, session_post

    session = make_session()
    organiser = staff(client, "change_session", "view_session", "view_category")
    response = organiser.post(change_url(session), session_post(session, new_category="Babys"), **EN)
    assert response.status_code == 302
    assert not Category.objects.exists() and not session.categories.exists()


# ---- Deleting a category in use (Ruling 293) ----

def delete_page(admin_client, category):
    response = admin_client.get(reverse("admin:signups_category_delete", args=[category.pk]), **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_deleting_a_category_says_its_sessions_stay(admin_client):
    toddlers, parents, babies = (Category.objects.create(name=name) for name in ("Toddlers", "Parents", "Babies"))
    for title in ("Gym", "Swim"):
        make_session(title=title).categories.add(toddlers)
    make_session(title="Talk").categories.add(parents)
    body = delete_page(admin_client, toddlers)
    assert "relationship" not in body and "Session_categories" not in body
    objects = body.split('id="deleted-objects"', 1)[1].split("</ul>\n", 1)[0]
    assert "It is removed from 2 sessions; the sessions stay." in objects
    assert "Toddlers</a>" in objects
    summary = re.findall(r"<li>(.*?)</li>", body.split("<h2>Summary</h2>", 1)[1].split("</ul>", 1)[0])
    assert summary == ["Categories: 1"]
    assert "It is removed from 1 session; the session stays." in delete_page(admin_client, parents)
    assert "It is removed from" not in delete_page(admin_client, babies)

    response = admin_client.post(reverse("admin:signups_category_delete", args=[toddlers.pk]), {"post": "yes"}, **EN)
    assert response.status_code == 302
    assert Session.objects.count() == 3 and not Category.objects.filter(pk=toddlers.pk).exists()


def test_deleting_several_categories_says_it_for_each(admin_client):
    toddlers, parents = Category.objects.create(name="Toddlers"), Category.objects.create(name="Parents")
    make_session(title="Gym").categories.add(toddlers, parents)
    make_session(title="Talk").categories.add(parents)
    response = admin_client.post(
        list_url(), {"action": "delete_selected", "_selected_action": [toddlers.pk, parents.pk]}, **EN
    )
    body = response.content.decode()
    assert response.status_code == 200 and "relationship" not in body
    toddlers_at = body.index("Toddlers</a>")
    parents_at = body.index("Parents</a>")
    one = body.index("It is removed from 1 session; the session stays.")
    two = body.index("It is removed from 2 sessions; the sessions stay.")
    # Each line sits under its own category: Toddlers has one session, Parents two.
    ordered = [tag for _at, tag in sorted([(toddlers_at, "T"), (parents_at, "P"), (one, "1"), (two, "2")])]
    assert ordered in (["T", "1", "P", "2"], ["P", "2", "T", "1"])


# ---- Remove examples (Ruling 299) ----

GO_TOO = "Example categories no session uses go too."


def remove_url():
    return reverse("admin:signups_session_remove_examples")


@pytest.fixture
def examples(settings):
    from signups import demo

    settings.LANGUAGE_CODE = "en"
    demo.create_examples()


def test_remove_examples_page_says_example_categories_go_too(admin_client, examples):
    assert GO_TOO in admin_client.get(remove_url(), **EN).content.decode()
    # Only while one would go: once real sessions use them all, it says nothing of them.
    real = make_session(title="Real")
    real.categories.add(*Category.objects.all())
    assert GO_TOO not in admin_client.get(remove_url(), **EN).content.decode()


def test_remove_examples_page_without_categories_says_nothing_of_them(admin_client):
    make_session(is_example=True)
    assert GO_TOO not in admin_client.get(remove_url(), **EN).content.decode()


def test_remove_examples_deletes_categories_only_with_their_delete_permission(client, examples):
    helper = staff(client, "view_session", "delete_session")
    assert GO_TOO not in helper.get(remove_url(), **EN).content.decode()
    assert helper.post(remove_url(), **EN).status_code == 302
    assert not Session.objects.exists()
    assert Category.objects.filter(is_example=True).count() == 3

    from signups import demo

    demo.create_examples()  # finds the three again
    assert Category.objects.count() == 3
    User.objects.get(username="organiser").user_permissions.add(Permission.objects.get(codename="delete_category"))
    assert GO_TOO in helper.get(remove_url(), **EN).content.decode()
    helper.post(remove_url(), **EN)
    assert not Category.objects.exists()
