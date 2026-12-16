"""An organiser page loaded before a change never undoes it (Ruling 50).

The session page's sign-up table and the sign-up's own page carry, hidden, the
values they were loaded with. A row the organiser did not touch is not written;
a row or sign-up that changed since the page was loaded is refused.
"""
from html.parser import HTMLParser

import pytest
from django.core import mail
from django.urls import reverse

from signups import services
from signups.models import Session, Signup
from tests.factories import make_session, make_signup
from tests.test_admin import EN, change_url, session_post
from tests.test_waiting_admin import row, signup_post, signup_url, table

pytestmark = pytest.mark.django_db
CONFIRMED, WAITING, CANCELLED = (
    Signup.Status.CONFIRMED, Signup.Status.WAITING, Signup.Status.CANCELLED,
)
CHANGED_MEANWHILE = (
    "This sign-up was changed meanwhile, by the family or by the waiting list. "
    "Reload the page to see the change."
)


def fresh(signup) -> Signup:
    return Signup.objects.get(pk=signup.pk)


def busy_session():
    """A full session (max 4): two confirmed parties of 2 and a waiting party of 2."""
    s = make_session(max_people=4, description="old")
    leaving = make_signup(s, adults=1, children=1)
    other = make_signup(s, adults=1, children=1)
    waiting = make_signup(s, status=WAITING, adults=1, children=1)
    return s, leaving, other, waiting


def deregister_meanwhile(leaving, waiting):
    """The family deregisters while the organiser's page is open; the waiting family moves up."""
    services.cancel_signup(fresh(leaving))
    assert fresh(leaving).status == CANCELLED and fresh(waiting).status == CONFIRMED
    assert [m.to for m in mail.outbox] == [[waiting.email]]  # "You have a place"
    mail.outbox.clear()


def row_errors(response) -> list[list[str]]:
    """The errors shown on each row of the sign-up table."""
    [inline] = response.context["inline_admin_formsets"]
    return [list(form.non_field_errors()) for form in inline.formset.forms]


# ---- the session page ----

def test_a_stale_session_page_undoes_neither_the_deregistration_nor_the_move_up(admin_client):
    s, leaving, other, waiting = busy_session()
    stale = session_post(s, max_people=4, description="typo fixed")
    stale.update(table(row(0, leaving), row(1, other), row(2, waiting)))
    deregister_meanwhile(leaving, waiting)
    r = admin_client.post(change_url(s), stale, **EN)
    assert r.status_code == 302
    assert fresh(leaving).status == CANCELLED
    assert fresh(waiting).status == CONFIRMED and fresh(waiting).waiting_since is None
    assert Session.objects.get(pk=s.pk).description == "typo fixed"
    assert mail.outbox == []


def test_a_stale_session_page_still_saves_the_row_the_organiser_edited(admin_client):
    s, leaving, other, waiting = busy_session()
    stale = session_post(s, max_people=4)
    stale.update(table(row(0, leaving), row(1, other, name="Other, spelt right"), row(2, waiting)))
    deregister_meanwhile(leaving, waiting)
    r = admin_client.post(change_url(s), stale, **EN)
    assert r.status_code == 302
    assert fresh(other).name == "Other, spelt right"
    assert fresh(leaving).status == CANCELLED and fresh(waiting).status == CONFIRMED


def test_editing_a_row_that_changed_meanwhile_is_refused_and_saves_nothing(admin_client):
    s, leaving, other, waiting = busy_session()
    stale = session_post(s, max_people=4, description="new")
    stale.update(table(row(0, leaving), row(1, other, name="Edited"), row(2, waiting, children=0)))
    deregister_meanwhile(leaving, waiting)
    r = admin_client.post(change_url(s), stale, **EN)
    assert r.status_code == 200
    assert row_errors(r) == [[], [], [CHANGED_MEANWHILE]]
    assert r.content.decode().count(CHANGED_MEANWHILE) == 1
    assert fresh(waiting).status == CONFIRMED and fresh(waiting).children == 1
    assert fresh(other).name != "Edited" and fresh(leaving).status == CANCELLED
    assert Session.objects.get(pk=s.pk).description == "old"
    assert mail.outbox == []


def test_deleting_a_row_that_changed_meanwhile_is_refused(admin_client):
    s, leaving, other, waiting = busy_session()
    stale = session_post(s, max_people=4)
    stale.update(table(row(0, leaving), row(1, other), row(2, waiting, DELETE="on")))
    deregister_meanwhile(leaving, waiting)
    r = admin_client.post(change_url(s), stale, **EN)
    assert r.status_code == 200 and row_errors(r)[2] == [CHANGED_MEANWHILE]
    assert fresh(waiting).status == CONFIRMED


def test_a_fresh_session_page_saves_the_organisers_changes(admin_client):
    s, leaving, other, waiting = busy_session()
    data = session_post(s, max_people=4)
    data.update(
        table(row(0, leaving, status=CANCELLED), row(1, other, name="Renamed"), row(2, waiting))
    )
    r = admin_client.post(change_url(s), data, **EN)
    assert r.status_code == 302
    assert fresh(leaving).status == CANCELLED and fresh(other).name == "Renamed"
    assert fresh(waiting).status == CONFIRMED


# ---- the sign-up's own page ----

def test_a_stale_signup_page_is_refused_and_saves_nothing(admin_client):
    s, leaving, other, waiting = busy_session()
    stale = signup_post(waiting, name="Typo fixed")  # the page shows "on the waiting list"
    deregister_meanwhile(leaving, waiting)
    r = admin_client.post(signup_url(waiting), stale, **EN)
    assert r.status_code == 200
    assert list(r.context["adminform"].form.non_field_errors()) == [CHANGED_MEANWHILE]
    assert fresh(waiting).status == CONFIRMED and fresh(waiting).name == waiting.name


def test_a_stale_signup_page_is_refused_even_when_nothing_was_edited(admin_client):
    s, leaving, other, waiting = busy_session()
    stale = signup_post(leaving)  # opened while the family still had its place
    deregister_meanwhile(leaving, waiting)
    r = admin_client.post(signup_url(leaving), stale, **EN)
    assert r.status_code == 200 and CHANGED_MEANWHILE in r.content.decode()
    assert fresh(leaving).status == CANCELLED


def test_a_fresh_signup_page_saves(admin_client):
    s, leaving, other, waiting = busy_session()
    r = admin_client.post(signup_url(other), signup_post(other, name="Renamed", children=2), **EN)
    assert r.status_code == 302
    assert (fresh(other).name, fresh(other).children) == ("Renamed", 2)


# ---- the pages as Django renders them ----

class FormReader(HTMLParser):
    """What a browser posts from the form with this id: every box, hidden ones too."""

    def __init__(self, form_id):
        super().__init__()
        self.form_id, self.inside, self.data = form_id, False, {}
        self.select = self.textarea = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self.inside = a.get("id") == self.form_id
        elif not self.inside:
            return
        elif tag == "input" and "name" in a:
            kind = a.get("type", "text")
            if kind in ("checkbox", "radio") and "checked" not in a or kind in ("file", "submit"):
                return
            # A box without a value attribute posts "" (only a checkbox or radio defaults to "on").
            self.data[a["name"]] = a.get("value", "on" if kind in ("checkbox", "radio") else "")
        elif tag == "select":
            self.select = a.get("name")
        elif tag == "option" and self.select and "selected" in a:
            self.data[self.select] = a.get("value", "")
        elif tag == "textarea" and "name" in a:
            self.textarea = a["name"]
            self.data[self.textarea] = ""

    def handle_endtag(self, tag):
        if tag == "form":
            self.inside = False
        elif tag == "select":
            self.select = None
        elif tag == "textarea":
            self.textarea = None

    def handle_data(self, data):
        if self.textarea:  # a browser drops the newline right after <textarea>
            so_far = self.data[self.textarea]
            self.data[self.textarea] = so_far + (data if so_far else data.removeprefix("\n"))


def page_form(admin_client, url, form_id) -> dict:
    reader = FormReader(form_id)
    reader.feed(admin_client.get(url, **EN).content.decode())
    return reader.data


def test_the_session_page_carries_what_it_was_loaded_with(admin_client):
    s, leaving, other, waiting = busy_session()
    stale = page_form(admin_client, change_url(s), "session_form")
    assert stale["initial-signups-2-status"] == WAITING
    deregister_meanwhile(leaving, waiting)
    r = admin_client.post(change_url(s), stale, **EN)
    assert r.status_code == 302
    assert fresh(leaving).status == CANCELLED and fresh(waiting).status == CONFIRMED


def test_the_real_pages_save_an_edit(admin_client):
    s, leaving, other, waiting = busy_session()
    data = page_form(admin_client, change_url(s), "session_form")
    data["signups-1-name"] = "Renamed on the session page"
    assert admin_client.post(change_url(s), data, **EN).status_code == 302
    assert fresh(other).name == "Renamed on the session page"
    data = page_form(admin_client, signup_url(other), "signup_form")
    data["name"] = "Renamed on its own page"
    assert admin_client.post(signup_url(other), data, **EN).status_code == 302
    assert fresh(other).name == "Renamed on its own page"
    assert fresh(leaving).status == CONFIRMED and fresh(waiting).status == WAITING
