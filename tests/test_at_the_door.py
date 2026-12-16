"""At the door: ticking the families who arrive, on the attendance list (round 46).

Rulings 671-684 (§3) and 685-700 (§5) of docs/superpowers/specs/2026-12-16-at-the-door-design.md.
"""
import importlib
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from signups.admin import SignupAdmin, SignupInline
from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_admin import EN, change_url, session_post
from tests.test_stale_admin_pages import fresh
from tests.test_waiting_admin import row, signup_post, signup_url, table

pytestmark = pytest.mark.django_db
TICK = timezone.now().replace(microsecond=0) - timedelta(minutes=5)


# ---- task 1: the field and its guards (Rulings 671, 685-688) ----

def test_the_field_is_a_time_nobody_types():
    field = Signup._meta.get_field("arrived_at")
    assert field.null and field.blank and not field.editable
    with translation.override("en"):
        assert str(field.verbose_name) == "arrived at"
    assert make_signup(make_session()).arrived_at is None


def test_the_migration_is_0015_and_follows_0014():
    migration = importlib.import_module("signups.migrations.0015_signup_arrived_at").Migration
    assert migration.dependencies == [("signups", "0014_session_cancel_reason")]
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


@pytest.fixture
def ticked_behind_the_page(monkeypatch):
    """A tick at the door lands after the page loaded the sign-up and before it saves."""
    from signups import admin as signup_admin

    original = signup_admin._prepare_for_save

    def tick_then_prepare(signup, is_new):
        if not is_new:
            Signup.objects.filter(pk=signup.pk).update(arrived_at=TICK)
        return original(signup, is_new)

    monkeypatch.setattr(signup_admin, "_prepare_for_save", tick_then_prepare)


def test_a_session_page_save_keeps_a_tick_made_meanwhile(admin_client, ticked_behind_the_page):
    s = make_session()
    a = make_signup(s)
    data = session_post(s)
    data.update(table(row(0, a, name="Renamed")))
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    assert fresh(a).name == "Renamed" and fresh(a).arrived_at == TICK


def test_a_signup_page_save_keeps_a_tick_made_meanwhile(admin_client, ticked_behind_the_page):
    a = make_signup(make_session())
    r = admin_client.post(signup_url(a), signup_post(a, name="Renamed"), **EN)
    assert r.status_code == 302
    assert fresh(a).name == "Renamed" and fresh(a).arrived_at == TICK


def test_the_signup_page_shows_the_tick_read_only_next_to_no_show(admin_client):
    a = make_signup(make_session(), arrived_at=TICK)
    page = admin_client.get(signup_url(a), **EN).content.decode()
    assert "Arrived at" in page and 'name="arrived_at"' not in page
    assert page.index('name="no_show"') < page.index("Arrived at")
    assert SignupAdmin.fields.index("arrived_at") == SignupAdmin.fields.index("no_show") + 1
    assert "arrived_at" in SignupAdmin.readonly_fields
    # The form page only (Ruling 687): not in the list, not in the session page's table.
    assert "arrived_at" not in SignupAdmin.list_display
    assert "arrived_at" not in SignupInline.fields
    r = admin_client.post(signup_url(a), signup_post(a, name="Renamed"), **EN)
    assert r.status_code == 302
    assert fresh(a).arrived_at == TICK


def test_moving_a_signup_to_another_session_clears_its_tick(admin_client):
    """Ruling 700a: the tick was for the old session's door."""
    a = make_signup(make_session(), arrived_at=TICK)
    elsewhere = make_session(title="Elsewhere")
    r = admin_client.post(signup_url(a), signup_post(a, session=elsewhere.pk), **EN)
    assert r.status_code == 302
    assert fresh(a).session_id == elsewhere.pk and fresh(a).arrived_at is None
