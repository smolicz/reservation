import csv
import io

import pytest
from django.urls import reverse
from django.utils import timezone

from signups import services
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db


def test_rows():
    s = make_session(title="Play")
    make_signup(s, name="Late", status=Signup.Status.CANCELLED, late_cancel=True)
    make_signup(s, name="Absent", no_show=True)
    make_signup(s, name="Fine")
    make_signup(make_session(cancelled_at=timezone.now()), name="Ignored", no_show=True)
    rows = services.penalty_rows(s.tenant)
    assert sorted((r.name, r.kind) for r in rows) == [("Absent", "no_show"), ("Late", "late")]
    assert rows[0].session_title == "Play"


def test_page_and_csv(admin_client):
    make_signup(make_session(title="Play"), name="Absent", email="a@example.ch", no_show=True)
    u = reverse("admin:signups_penalties")
    assert "Absent" in admin_client.get(u).content.decode()
    r = admin_client.get(u + "?format=csv")
    assert r["Content-Type"].startswith("text/csv")
    assert "penalties.csv" in r["Content-Disposition"]
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig")), delimiter=";"))
    assert rows[0] == ["name", "email", "session", "date", "kind"]
    assert rows[1][0] == "Absent" and rows[1][4] == "no_show"


def test_csv_cells_cannot_run_as_formulas(admin_client):
    make_signup(make_session(), name="=SUM(A1)", no_show=True)
    r = admin_client.get(reverse("admin:signups_penalties") + "?format=csv")
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig")), delimiter=";"))
    assert rows[1][0] == "'=SUM(A1)"


def test_session_list_links_to_the_penalty_list(admin_client):
    body = admin_client.get(reverse("admin:signups_session_changelist")).content.decode()
    assert reverse("admin:signups_penalties") in body


def test_staff_only(client):
    assert client.get(reverse("admin:signups_penalties")).status_code == 302
