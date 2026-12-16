"""A session ends after it starts (Ruling 309)."""
from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone, translation

from signups.models import Session
from tests.factories import make_session
from tests.test_admin import change_url, session_post
from tests.test_copy_session import copy_post, copy_url

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
MESSAGE = "The end must be after the start."
START = (timezone.now() + timedelta(days=7)).replace(microsecond=0)


def errors(response):
    assert response.status_code == 200
    return response.context["adminform"].form.errors


# --- the model --------------------------------------------------------------------

@pytest.mark.parametrize("end", [START - timedelta(hours=1), START])
def test_an_end_at_or_before_the_start_is_refused_on_the_end(end):
    session = Session(title="Play afternoon", place="Community hall", starts_at=START, ends_at=end)
    with translation.override("en"), pytest.raises(ValidationError) as refused:
        session.full_clean()
    assert refused.value.message_dict == {"ends_at": [MESSAGE]}


def test_an_end_after_the_start_is_fine():
    Session(title="Play afternoon", place="Community hall", starts_at=START,
            ends_at=START + timedelta(minutes=1)).full_clean()


def test_a_missing_time_is_left_to_its_own_field():
    session = Session(title="Play afternoon", place="Community hall", starts_at=None, ends_at=START)
    with pytest.raises(ValidationError) as refused:
        session.full_clean()
    assert list(refused.value.message_dict) == ["starts_at"]


def test_sessions_made_in_code_are_not_checked():
    session = make_session(starts_at=START, ends_at=START)
    assert Session.objects.filter(pk=session.pk).exists()


# --- the admin forms ----------------------------------------------------------------

def before(start, **hours):
    """The form's end fields, `hours` before `start`."""
    end = timezone.localtime(start - timedelta(**hours))
    return {"ends_at_0": end.date(), "ends_at_1": end.time()}


def test_the_add_form_shows_the_error_and_creates_nothing(admin_client):
    new = Session(title="Brand new", place="Community hall", starts_at=START, ends_at=START + timedelta(hours=2))
    r = admin_client.post(reverse("admin:signups_session_add"), session_post(new, **before(START, hours=1)), **EN)
    assert errors(r) == {"ends_at": [MESSAGE]}
    assert MESSAGE in r.content.decode()
    assert not Session.objects.exists()


def test_the_change_form_keeps_the_session_as_it_was(admin_client):
    s = make_session(starts_at=START)
    r = admin_client.post(change_url(s), session_post(s, title="Moved", **before(START, minutes=30)), **EN)
    assert errors(r) == {"ends_at": [MESSAGE]}
    s.refresh_from_db()
    assert (s.title, s.ends_at) == ("Play afternoon", START + timedelta(hours=2))


def test_the_copy_form_checks_it_too(admin_client):
    source = make_session(starts_at=START)
    data = copy_post(source)
    data |= {"ends_at_0": data["starts_at_0"], "ends_at_1": data["starts_at_1"]}  # ends as it starts
    r = admin_client.post(copy_url(source), data, **EN)
    assert errors(r) == {"ends_at": [MESSAGE]}
    assert Session.objects.get() == source
