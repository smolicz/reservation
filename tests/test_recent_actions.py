"""«Zuletzt bearbeitet» on the start page: one line per thing, its newest change
(Ruling 895, docs/superpowers/specs/2026-12-16-lists-that-fit-design.md §6)."""
import re

import pytest
from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.test.utils import CaptureQueriesContext

from signups.models import Category, Session
from tests.factories import make_session

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def log(user, obj, flag, repr_=None):
    LogEntry.objects.create(
        user=user, content_type=ContentType.objects.get_for_model(obj), object_id=str(obj.pk),
        object_repr=repr_ or str(obj), action_flag=flag,
    )


def recent(html):
    """The lines of «My actions»: (class, text) in the page's order."""
    module = html.split('id="recent-actions-module"', 1)[1].split("</ul>", 1)[0]
    return [
        (cls.strip(), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip())
        for cls, body in re.findall(r'<li class="([^"]*)">(.*?)</li>', module, re.S)
    ]


def test_each_thing_once_with_its_newest_change(admin_client, admin_user):
    waldtag = make_session(title="Waldtag")
    basteln = make_session(title="Basteln")
    log(admin_user, waldtag, ADDITION, "Waldtag")
    log(admin_user, waldtag, CHANGE, "Waldtag")
    log(admin_user, basteln, CHANGE, "Basteln")
    log(admin_user, waldtag, CHANGE, "Waldtag am See")  # renamed: the newest name shows
    lines = recent(admin_client.get("/admin/", **EN).content.decode())
    assert lines == [
        ("changelink", "Changed: Waldtag am See Session"),
        ("changelink", "Changed: Basteln Session"),
    ]


def test_a_deleted_thing_shows_as_deleted_without_a_link(admin_client, admin_user):
    category = Category.objects.create(name="Draussen")
    log(admin_user, category, ADDITION)
    log(admin_user, category, DELETION)
    html = admin_client.get("/admin/", **EN).content.decode()
    assert recent(html) == [("deletelink", "Deleted: Draussen Category")]
    assert f"/admin/signups/category/{category.pk}/change/" not in html.split('id="recent-actions-module"')[1]


def test_ten_things_at_most_and_only_ones_own(admin_client, admin_user, django_user_model):
    other = django_user_model.objects.create_user("other", is_staff=True)
    sessions = [make_session(title=f"S{n}") for n in range(12)]
    for s in sessions:
        log(admin_user, s, CHANGE)
        log(admin_user, s, CHANGE)
    log(other, make_session(title="Not mine"), CHANGE)
    lines = recent(admin_client.get("/admin/", **EN).content.decode())
    assert [text.split(": ", 1)[1].split(" ")[0] for _, text in lines] == [f"S{n}" for n in range(11, 1, -1)]


def test_the_list_costs_one_query():
    from signups.templatetags.recent import recent_objects
    from django.contrib.auth.models import User

    user = User.objects.create_user("organiser", is_staff=True)
    for n in range(4):
        log(user, make_session(title=f"S{n}"), CHANGE)
    with CaptureQueriesContext(connection) as queries:
        entries = recent_objects(user)
        names = [entry.content_type.name for entry in entries]
    assert len(names) == 4 and len(queries) == 1


def test_nothing_yet_reads_as_before(admin_client):
    html = admin_client.get("/admin/", **EN).content.decode()
    assert "<h3>My actions</h3>" in html and "<p>None available</p>" in html
    assert Session.objects.count() == 0
