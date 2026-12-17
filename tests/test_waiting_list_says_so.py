"""Round 89, the waiting list says so: a sign-up that will land on the waiting list says so
everywhere the family looks before the click (Rulings 4401-4442, 4460a-)."""
import re
from datetime import timedelta
from hashlib import sha1

import pytest
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from modules.payments import PaymentProvider
from signups import services
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=1, website="")
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
NEXT = re.compile(r'name="next" value="[^"]*"')  # the language form's way back: the page's own address
FULL_CHIP = ('<p class="centred"><span class="chip chip-wait">'
             '<svg')  # the clock icon until round 90, then the words
FULL_WORDS = "Full, waiting list open"
STEP_TWO = "Tap the link in it. Your sign-up counts once you have opened that link."
STEP_TWO_AUTOMATIC = ("Tap the link in it to join the waiting list. If a place becomes free, you get it "
                      "automatically and we email you.")
STEP_TWO_BY_HAND = "Tap the link in it to join the waiting list. If a place becomes free, the club will contact you."
ALREADY = "Already signed up? Then the link in the email takes you to your sign-up."
ANSWERED = "Already signed up? Then your earlier answer stays; you can change it with the link in the email."


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


class OnlinePayments(PaymentProvider):
    """Takes payment online, so a freed place is never given away by itself."""

    moves_up_waiting_list = False

    def checkout_url(self, signup, return_url):
        return "https://pay.example/checkout"


def full_session(**overrides):
    """Two places, both taken."""
    session = make_session(max_people=2, **overrides)
    make_signup(session, adults=1, children=1)
    return session


def post(client, session, **changes):
    response = client.post(reverse("session_detail", args=[session.public_id]), {**FORM, **changes}, **EN)
    assert response.status_code == 302, response.content.decode()[:500]
    return response


def sent_url(session, query=""):
    return reverse("signup_sent", args=[session.public_id]) + query


def get(client, path) -> str:
    response = client.get(path, **EN)
    assert response.status_code == 200
    html = CSRF.sub('name="csrfmiddlewaretoken" value=""', response.content.decode())
    return NEXT.sub('name="next" value=""', html)


def blob_id(text: str) -> str:
    data = text.encode("utf-8")
    return sha1(b"blob %d\0" % len(data) + data).hexdigest()


def with_old_templates(templates, old: dict):
    """The project's template settings, the given templates of before this round served first."""
    engine = {**templates[0], "APP_DIRS": False}
    engine["OPTIONS"] = {**engine["OPTIONS"], "loaders": [
        ("django.template.loaders.locmem.Loader", old),
        "django.template.loaders.app_directories.Loader",
    ]}
    return [engine]


# --- the flag (Rulings 4401, 4422) -------------------------------------------------------------

def test_party_would_wait_is_would_waits_rule_for_a_party_not_yet_signed_up():
    unlimited = make_session()
    assert services.party_would_wait(unlimited, 40) is False
    session = make_session(max_people=4)
    make_signup(session, adults=2, children=0)
    assert services.party_would_wait(session, 2) is False  # fits the two left
    assert services.party_would_wait(session, 3) is True  # fits the session, not the places left
    assert services.party_would_wait(session, 4) is True
    assert services.party_would_wait(session, 5) is False  # could never get in: never waits
    assert services.party_would_wait(session, 0) is False
    own = make_signup(session, status=Signup.Status.CONFIRMED, adults=1, children=1)  # now full
    assert services.party_would_wait(session, 1) is True
    assert services.party_would_wait(session, 2, exclude=own) is False  # its own places count as free
    assert services.would_wait(own) is False


@pytest.mark.parametrize("max_people, taken, adults, children, query", [
    (2, 2, 1, 1, "?wait=2"),  # full
    (4, 2, 2, 1, "?wait=3"),  # places left, but too few for this party
    (4, 2, 1, 1, ""),  # fits
    (4, 0, 3, 2, ""),  # bigger than the whole session: never waits
    (None, 2, 5, 5, ""),  # no maximum
])
def test_the_form_adds_the_partys_size_when_it_would_wait(client, max_people, taken, adults, children, query):
    session = make_session(max_people=max_people)
    if taken:
        make_signup(session, adults=taken - 1, children=1)
    response = post(client, session, adults=adults, children=children)
    assert response.url == sent_url(session, query)
    assert Signup.objects.get(email="anna@example.ch").status == Signup.Status.PENDING


def test_with_an_answer_the_flag_comes_after_it(client):
    session = full_session(question="Allergies?")
    assert post(client, session, answer="Nuts").url == sent_url(session, "?answered=1&wait=2")
    assert "Nuts" not in post(client, session, answer="Nuts").url


def test_the_redirect_is_the_same_for_a_known_address_an_unknown_one_and_the_honeypot(client):
    session = full_session()
    make_signup(session, email="anna@example.ch", status=Signup.Status.CONFIRMED, adults=1, children=0)
    again = post(client, session)
    new = post(client, session, email="bea@example.ch")
    caught = post(client, session, email="bot@example.ch", website="https://spam.example")
    assert again.url == new.url == caught.url == sent_url(session, "?wait=2")
    assert not Signup.objects.filter(email="bot@example.ch").exists()


# --- the sent page (Rulings 4402, 4423, 4424, 4442) --------------------------------------------

def date_line(session) -> str:
    """The short date as on a date chip and in the subject (Ruling 4442), then the times."""
    from signups.templatetags.daywords import chip_date, time_range

    start = timezone.localtime(session.starts_at)
    return f'<p class="hint centred">{chip_date(start)} ·&nbsp;{time_range(session.starts_at, session.ends_at)}</p>'


def test_every_sent_page_names_the_date_and_the_times_under_the_title(client):
    start = timezone.localtime(timezone.now() + timedelta(days=3)).replace(hour=14, minute=0, second=0, microsecond=0)
    session = make_session(starts_at=start, ends_at=start + timedelta(hours=3))
    html = get(client, sent_url(session))
    line = date_line(session)
    assert "14:00\u2060\u2013\u206017:00</p>" in line
    assert html.count(line) == 1
    assert re.search(r'<p class="title centred"><a href="[^"]+">Play afternoon</a></p>\n' + re.escape(line)
                     + r'\n\s*<div class="sent-to', html), html
    assert FULL_WORDS not in html and STEP_TWO in html and ALREADY not in html


def test_the_date_line_has_the_year_when_it_is_another_years(client):
    start = timezone.localtime(timezone.now()).replace(month=1, day=4, hour=10, minute=0, second=0, microsecond=0)
    start = start.replace(year=start.year + 1)
    session = make_session(starts_at=start, ends_at=start + timedelta(hours=2))
    html = get(client, sent_url(session))
    assert f"{start.year} ·&nbsp;10:00" in html and date_line(session) in html


def test_with_the_flag_the_page_says_waiting_list(client):
    session = full_session()
    html = get(client, sent_url(session, "?wait=2"))
    assert html.count(FULL_WORDS) == 1 and FULL_CHIP in html
    assert html.index(date_line(session)) < html.index(FULL_CHIP) < html.index('class="sent-to')
    assert STEP_TWO_AUTOMATIC in html and STEP_TWO not in html and STEP_TWO_BY_HAND not in html
    assert html.count(ALREADY) == 1 and ANSWERED not in html
    assert html.index('class="steps card"') < html.index(ALREADY) < html.index("Nothing there after a few minutes?")
    # Words only: the title, the links, the form and the address are the page's own.
    assert "<title>Check your email – Play afternoon – " in html
    plain = get(client, sent_url(session))
    links = re.compile(r'(?:href|action|data-session)="[^"]*"')
    assert links.findall(html) == links.findall(plain)


def test_with_the_flag_and_an_answer_the_answers_hint_is_the_one(client):
    session = full_session()
    html = get(client, sent_url(session, "?answered=1&wait=2"))
    assert FULL_WORDS in html and STEP_TWO_AUTOMATIC in html
    assert html.count(ANSWERED) == 1 and ALREADY not in html


def test_with_a_module_that_does_not_move_people_up_the_club_gets_in_touch(client, settings):
    settings.PAYMENT_BACKEND = "tests.test_waiting_list_says_so.OnlinePayments"
    session = full_session()
    html = get(client, sent_url(session, "?wait=1"))
    assert STEP_TWO_BY_HAND in html and STEP_TWO_AUTOMATIC not in html and FULL_WORDS in html


def started():
    start = timezone.now() - timedelta(minutes=5)
    session = make_session(max_people=2, starts_at=start, ends_at=start + timedelta(hours=2))
    make_signup(session)
    return session


def called_off():
    session = full_session()
    session.cancelled_at = timezone.now()
    session.save(update_fields=["cancelled_at"])
    return session


def with_room():
    session = make_session(max_people=10)
    make_signup(session)
    return session


@pytest.mark.parametrize("kind", ["unlimited", "started", "called off", "with room"])
def test_a_forged_flag_shows_the_normal_page(client, kind):
    session = {"unlimited": make_session, "started": started, "called off": called_off,
               "with room": with_room}[kind]()
    normal = get(client, sent_url(session))
    assert get(client, sent_url(session, "?wait=1")) == normal
    assert get(client, sent_url(session, "?answered=1&wait=2")) == get(client, sent_url(session, "?answered=1"))
    full = full_session()
    assert FULL_WORDS in get(client, sent_url(full, "?wait=1"))  # the same flag where it holds


@pytest.mark.parametrize("wait", ["abc", "0", "99999", "1000", "-1", "1.5", "\u0662", "2 ", ""])
def test_a_flag_that_is_not_a_small_number_is_ignored(client, wait):
    session = full_session()
    normal = get(client, sent_url(session))
    assert get(client, sent_url(session) + "?" + "wait=" + wait) == normal
    assert FULL_WORDS in get(client, sent_url(session, "?wait=2"))


def test_a_party_that_fits_now_sees_the_normal_page(client):
    """A reload after someone left: confirming now gives a place, so the page says so."""
    session = make_session(max_people=4)
    make_signup(session, adults=1, children=1)
    assert FULL_WORDS in get(client, sent_url(session, "?wait=3"))
    assert get(client, sent_url(session, "?wait=2")) == get(client, sent_url(session))


def test_the_sent_page_reads_no_sign_up(client, django_assert_max_num_queries):
    session = full_session()
    with django_assert_max_num_queries(10) as queries:
        assert FULL_WORDS in client.get(sent_url(session, "?wait=2"), **EN).content.decode()
    assert not any("signups_signup" in q["sql"] and "SUM" not in q["sql"].upper() for q in queries.captured_queries)


# signup_sent.html as it was before this round (commit bea9c12, unchanged by rounds 86-88,
# Ruling 4441), kept so the page can be compared with it (Ruling 4412).
OLD_SENT = """{% extends "signups/base.html" %}
{% load i18n static typography %}
{% block title %}{% translate "Check your email" %} – {{ session.title }} – {{ club_name }}{% endblock %}
{% block scripts %}<script src="{% static 'signups/address.js' %}" defer></script>{% endblock %}
{% block content %}
<div class="hero hero-mail">{% include "signups/icons/mail.svg" %}</div>
<h1 class="centred">{% translate "Check your email" %}</h1>
<p class="title centred"><a href="{% url 'session_detail' session.public_id %}">{{ session.title|nobreak }}</a></p>
{# Shown by address.js, only in the tab where the address was just typed (Rulings 270-272). #}
<div class="sent-to centred" data-session="{{ session.public_id }}" hidden>
  {# Translators: on the "Check your email" page. Keep {address}: the address the email went to goes there, in bold. #}
  <p data-sent-to="{% translate "We sent the email to {address}." %}"></p>
  <p>{% translate "Not your address?" %} <a href="{% url 'session_detail' session.public_id %}#fix-address">{% translate "Sign up again with the right address" %}</a></p>
</div>
<ol class="steps card" role="list">
  <li>{% translate "Open the email we have just sent you." %}</li>
  <li>{% translate "Tap the link in it. Your sign-up counts once you have opened that link." %}</li>
</ol>
{% if answered %}{# Translators: on the "Check your email" page, when the form sent held an answer to the session's question. Shown to everyone who answered: a family already signed up keeps the answer it gave before and changes it on the page the email links to. #}
<p class="hint">{% translate "Already signed up? Then your earlier answer stays; you can change it with the link in the email." %}</p>
{% endif %}<p class="hint">{% translate "Nothing there after a few minutes? Check the spam folder, or sign up again." %}</p>
<p><a class="button secondary" href="{% url 'session_detail' session.public_id %}">{% translate "Back to the session" %}</a></p>
{% endblock %}
"""


def test_the_old_sent_template_is_the_one_before_this_round():
    assert blob_id(OLD_SENT) == "d6e0a4d39384c2431366baf01e275c5ef290a7c8"


def old_page(client, settings, path, old: dict) -> str:
    with override_settings(TEMPLATES=with_old_templates(settings.TEMPLATES, old)):
        return get(client, path)


@pytest.mark.parametrize("query", ["", "?answered=1"])
def test_without_the_flag_the_sent_page_gains_the_date_line_only(client, settings, query):
    session = full_session()
    new = get(client, sent_url(session, query))
    old = old_page(client, settings, sent_url(session, query), {"signups/signup_sent.html": OLD_SENT})
    line = date_line(session) + "\n"
    assert new.count(line) == 1
    assert new.replace(line, "", 1) == old


@pytest.mark.parametrize("query, hint", [("?wait=2", True), ("?answered=1&wait=2", False)])
def test_with_the_flag_the_sent_page_gains_the_chip_step_two_and_the_hint_only(client, settings, query, hint):
    session = full_session()
    new = get(client, sent_url(session, query))
    old = old_page(client, settings, sent_url(session, query), {"signups/signup_sent.html": OLD_SENT})
    chip = re.search(r'<p class="centred"><span class="chip chip-wait">.*?</span></p>\n', new, re.S).group(0)
    assert new.count(chip) == 1
    back = new.replace(date_line(session) + "\n", "", 1).replace(chip, "", 1).replace(STEP_TWO_AUTOMATIC, STEP_TWO, 1)
    if hint:
        back = back.replace(f'\n<p class="hint">{ALREADY}</p>\n', "", 1)  # as the answer's hint comes
    assert back == old
