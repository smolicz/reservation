"""Round 81: the German of the small things (Ruling 3604). The email field's message for an address
that is not valid is Django's msgid, which our catalogue says in a Sie sentence, as every other
message; the German is written by the main session after the round. The counts in the emails
reuse signups/_people.html's msgids and «Your sign-up», German already."""
import pytest
from django.utils import translation
from django.utils.translation import gettext

from tests.factories import make_session

pytestmark = pytest.mark.xfail(reason="German written by the main session", strict=False)
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
SIE = "Bitte geben Sie eine gültige E-Mail-Adresse ein."


def test_the_message_in_german():
    with translation.override("de"):
        assert gettext("Enter a valid email address.") == SIE


@pytest.mark.django_db
def test_a_failed_sign_up_says_it_in_a_sie_sentence(client):
    session = make_session()
    data = {"name": "Anna", "email": "abc", "adults": "1", "children": "0", "website": ""}
    html = client.post(f"/s/{session.public_id}/", data, **DE).content.decode()
    assert html.count(SIE) == 2  # under the field and in the summary
    assert "Bitte gültige E-Mail-Adresse eingeben." not in html  # Django's own


@pytest.mark.django_db
def test_my_sign_ups_says_it_too(client):
    html = client.post("/my/", {"email": "abc", "website": ""}, **DE).content.decode()
    assert SIE in html
