"""Round 60, the code review: no filtering by answer, answers kept to the end of the session's
day, a move taking the answer to the same question only, nothing written to a cancelled
sign-up, and the sent page saying where an answer is changed (Rulings 1662-1666)."""
from urllib.parse import urlencode

import pytest
from django.urls import reverse

from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
QUESTION = "Allergies, or anything we should know?"
SECRET = "Nuss allergy, carries an EpiPen"


# ---- no filtering by answer (Rulings 1650n, 1662) ----

def signups_list(admin_client, **query):
    return admin_client.get(f"{reverse('admin:signups_signup_changelist')}?{urlencode(query)}", **EN)


@pytest.mark.parametrize("lookup", ["answer__icontains", "answer", "answer__regex", "answer__isnull"])
def test_the_signups_list_refuses_a_filter_by_answer(admin_client, lookup):
    make_signup(make_session(question=QUESTION), name="Anna", answer=SECRET)
    assert signups_list(admin_client, **{lookup: "Nuss"}).status_code == 400


def test_the_signups_list_and_its_filters_still_work(admin_client):
    s = make_session(question=QUESTION)
    make_signup(s, name="Anna", email="anna@example.ch", answer=SECRET)
    for query in (
        {}, {"status__exact": "confirmed"}, {"late_cancel__exact": "0"}, {"no_show__exact": "0"},
        {"manual__exact": "0"}, {"session__id__exact": s.pk}, {"q": "Anna"}, {"q": "anna@example"},
        {"o": "1"},
    ):
        response = signups_list(admin_client, **query)
        assert response.status_code == 200, query
        assert "Anna" in response.content.decode(), query
    # The search looks in the name and the email only (Ruling 1650n).
    assert "Anna" not in signups_list(admin_client, q="Nuss").content.decode()


def test_the_sessions_list_refuses_a_filter_through_to_the_answers(admin_client):
    make_signup(make_session(question=QUESTION), answer=SECRET)
    url = reverse("admin:signups_session_changelist")
    assert admin_client.get(f"{url}?signups__answer__icontains=Nuss", **EN).status_code == 400
