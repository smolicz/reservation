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


# --- the confirmation email (Rulings 4403, 4404, 4425, 4426) -----------------------------------

from signups import messages  # noqa: E402
from signups.models import Session  # noqa: E402
from signups.templatetags.daywords import chip_date  # noqa: E402

FULL_LINE = "The session is full at the moment. When you confirm, you are put on the waiting list."
LEAD_IN = "Please confirm your sign-up by opening this link:"

# The confirmation email's three templates as they were before this round (commit bea9c12),
# so the email of a party that fits can be compared with them, byte for byte (Ruling 4426).
OLD_SUBJECT = """{% load i18n %}{% autoescape off %}{% blocktranslate with title=session.title %}Please confirm your sign-up: {{ title }}{% endblocktranslate %}{% endautoescape %}
"""
OLD_BODY_HTML = """{% extends "signups/email/base.html" %}{% load i18n %}
{% block content %}
<p style="margin:0 0 16px;">{% blocktranslate with name=signup.name %}Hello {{ name }},{% endblocktranslate %}</p>
<p style="margin:0;">{% translate "Please confirm your sign-up by opening this link:" %}</p>
{% translate "Confirm sign-up" as label %}{% include "signups/email/_button.html" with href=urls.confirm label=label %}{% if full_now %}
<p style="margin:0 0 16px;">{% translate "The session is full at the moment. When you confirm, you are put on the waiting list." %}</p>{% endif %}
{% include "signups/email/_facts.html" with party=True %}
<p style="margin:0 0 16px;">{% translate "If your plans change, deregister or change the numbers here:" %}<br>
<a href="{{ urls.manage }}" style="color:{{ palette.link }};text-decoration:underline;">{% translate "Change or deregister" %}</a></p>
{% if session.cutoff_hours %}<p style="margin:0 0 16px;">{% blocktranslate with hours=session.cutoff_hours %}Please note: deregistering less than {{ hours }} hours before the start, or not turning up, is recorded.{% endblocktranslate %}</p>{% endif %}
<p style="margin:0;">{% translate "If you did not sign up, you can ignore this email." %}</p>
{% endblock %}
"""
OLD_BODY_TEXT = """{% load i18n %}{% autoescape off %}{% blocktranslate with name=signup.name %}Hello {{ name }},{% endblocktranslate %}

{% translate "Please confirm your sign-up by opening this link:" %}
{{ urls.confirm }}{% if full_now %}

{% translate "The session is full at the moment. When you confirm, you are put on the waiting list." %}{% endif %}

{% include "signups/email/_session.txt" %}
{% translate "Your sign-up" %}: {% include "signups/_people.html" %}

{% translate "If your plans change, deregister or change the numbers here:" %}
{{ urls.manage }}

{% if session.cutoff_hours %}{% blocktranslate with hours=session.cutoff_hours %}Please note: deregistering less than {{ hours }} hours before the start, or not turning up, is recorded.{% endblocktranslate %}

{% endif %}{% translate "If you did not sign up, you can ignore this email." %}

{% include "signups/email/_questions.txt" %}{{ club_name }}{% endautoescape %}
"""
OLD_EMAIL = {
    "signups/email/confirm_subject.txt": OLD_SUBJECT,
    "signups/email/confirm_body.html": OLD_BODY_HTML,
    "signups/email/confirm_body.txt": OLD_BODY_TEXT,
}


def test_the_old_email_templates_are_the_ones_before_this_round():
    assert blob_id(OLD_SUBJECT) == "4af562c51b1765f80bb07acd6d7ad18e887acc8d"
    assert blob_id(OLD_BODY_HTML) == "663056309e27f502bf1f6b0669fb03ad1f0551e4"
    assert blob_id(OLD_BODY_TEXT) == "edbbc345e6baa1283d1a967329addb845b70f477"


def confirmation(signup):
    return messages.build_message(messages.CONFIRM, signup)


def old_confirmation(settings, signup):
    with override_settings(TEMPLATES=with_old_templates(settings.TEMPLATES, OLD_EMAIL)):
        return confirmation(signup)


def parties():
    """A session with two of four places taken, and a pending party of each kind."""
    session = make_session(max_people=4)
    make_signup(session, adults=2, children=0)
    return {
        "fits": make_signup(session, status=Signup.Status.PENDING, adults=1, children=1),
        "waits": make_signup(session, status=Signup.Status.PENDING, adults=2, children=1),
        "too big": make_signup(session, status=Signup.Status.PENDING, adults=3, children=2),
        "unlimited": make_signup(make_session(title="Forest morning"), status=Signup.Status.PENDING,
                                 adults=5, children=5),
    }


BUTTON = re.compile(r'<a href="([^"]+)" style="display:inline-block;[^"]*">([^<]+)</a>')


@pytest.mark.parametrize("kind", ["fits", "too big", "unlimited"])
def test_the_email_of_a_party_that_does_not_wait_is_byte_for_byte_as_before(settings, kind):
    signup = parties()[kind]
    new, old = confirmation(signup), old_confirmation(settings, signup)
    assert (new.subject, new.body, new.html) == (old.subject, old.body, old.html)
    assert new.subject == f"Please confirm your sign-up: {signup.session.title}"
    assert BUTTON.findall(new.html) == [(f"{settings.SITE_URL}/c/{signup.token}/", "Confirm sign-up")]
    assert FULL_LINE not in new.body and FULL_LINE not in new.html


def test_the_email_of_a_party_that_would_wait_says_so_first(settings):
    signup = parties()["waits"]
    message = confirmation(signup)
    link = f"{settings.SITE_URL}/c/{signup.token}/"
    assert message.subject == "Waiting list – please confirm your sign-up: Play afternoon"
    assert f"<title>{message.subject}</title>" in message.html
    # The HTML part: the sentence, the lead-in, then the button, named as the form's button.
    html = message.html
    assert html.count(FULL_LINE) == 1 and html.count(LEAD_IN) == 1
    assert html.index("Hello ") < html.index(FULL_LINE) < html.index(LEAD_IN) < html.index(link)
    assert BUTTON.findall(html) == [(link, "Join the waiting list")]
    assert f'<p style="margin:0 0 16px;">{FULL_LINE}</p>\n<p style="margin:0;">{LEAD_IN}</p>\n<table' in html
    assert "Confirm sign-up" not in html
    # The text part, in the same order.
    body = message.body
    assert body.startswith(f"Hello {signup.name},\n\n{FULL_LINE}\n\n{LEAD_IN}\n{link}\n\nPlay afternoon\n")
    assert body.count(FULL_LINE) == 1 and body.count(link) == 1


def test_apart_from_the_subject_the_sentence_and_the_button_the_waiting_email_is_as_before(settings):
    signup = parties()["waits"]
    new, old = confirmation(signup), old_confirmation(settings, signup)
    assert old.subject == "Please confirm your sign-up: Play afternoon"
    sentence = f'<p style="margin:0 0 16px;">{FULL_LINE}</p>'
    back = (new.html.replace(new.subject, old.subject)
            .replace(sentence + "\n", "", 1)
            .replace(">Join the waiting list</a>", ">Confirm sign-up</a>", 1)
            .replace("</table>\n\n", "</table>\n\n" + sentence + "\n", 1))  # under the button, as before
    assert back == old.html
    assert new.body.replace(f"{FULL_LINE}\n\n", "", 1) == old.body.replace(f"\n\n{FULL_LINE}", "", 1)


def twin(session, **overrides):
    """Another session with the same title, a week later unless told otherwise."""
    starts_at = overrides.pop("starts_at", session.starts_at + timedelta(days=7))
    values = {"title": session.title, "starts_at": starts_at, "ends_at": starts_at + timedelta(hours=2)}
    return make_session(**{**values, **overrides})


def short_date(session) -> str:
    return chip_date(timezone.localtime(session.starts_at))


def test_with_a_coming_twin_the_subject_names_the_date(settings):
    signup = parties()["fits"]
    session = signup.session
    twin(session)
    subject = f"Please confirm your sign-up: Play afternoon, {short_date(session)}"
    message = confirmation(signup)
    assert message.subject == subject and f"<title>{subject}</title>" in message.html
    assert re.fullmatch(r"Please confirm your sign-up: Play afternoon, [A-Z][a-z]{2} \d{1,2} [A-Z][a-z]{2}( \d{4})?",
                        message.subject)
    old = old_confirmation(settings, signup)
    assert message.body == old.body  # the date is in the subject only
    assert message.html.replace(subject, old.subject) == old.html


def test_a_waiting_party_with_a_twin_gets_both(settings):
    signup = parties()["waits"]
    twin(signup.session, starts_at=timezone.now() + timedelta(days=30))
    assert confirmation(signup).subject == (
        f"Waiting list – please confirm your sign-up: Play afternoon, {short_date(signup.session)}")


def test_a_twin_under_way_still_counts():
    signup = parties()["fits"]
    start = timezone.now() - timedelta(hours=1)
    twin(signup.session, starts_at=start)
    assert confirmation(signup).subject.endswith(f", {short_date(signup.session)}")


@pytest.mark.parametrize("kind", ["over", "called off", "other title", "none"])
def test_without_a_coming_twin_the_subject_is_as_before(kind):
    signup = parties()["fits"]
    session = signup.session
    if kind == "over":
        twin(session, starts_at=timezone.now() - timedelta(days=3))
    elif kind == "called off":
        twin(session, cancelled_at=timezone.now())
    elif kind == "other title":
        twin(session, title="Play afternoon!")
        twin(session, title="play afternoon")
    assert confirmation(signup).subject == "Please confirm your sign-up: Play afternoon"
    twin(session)  # the same, with a coming twin
    assert confirmation(signup).subject == f"Please confirm your sign-up: Play afternoon, {short_date(session)}"


def test_the_date_has_the_year_when_it_is_another_years():
    start = timezone.localtime(timezone.now()).replace(month=1, day=1, hour=10, minute=0, second=0, microsecond=0)
    start = start.replace(year=start.year + 1)
    session = make_session(starts_at=start, ends_at=start + timedelta(hours=2))
    twin(session)
    signup = make_signup(session, status=Signup.Status.PENDING)
    subject = confirmation(signup).subject
    assert subject.endswith(f" {start.year}") and subject.endswith(short_date(session))
    assert subject == f"Please confirm your sign-up: Play afternoon, {start:%a} {start.day} {start:%b} {start.year}"


def test_the_subject_costs_one_exists_query():
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    signup = parties()["fits"]
    with CaptureQueriesContext(connection) as queries:
        confirmation(signup)
    twins = [q["sql"] for q in queries.captured_queries
             if 'FROM "signups_session"' in q["sql"] and '"title" =' in q["sql"]]
    assert len(twins) == 1 and "LIMIT 1" in twins[0].upper()


def test_only_the_confirmation_email_names_the_date():
    signup = parties()["fits"]
    twin(signup.session)
    for kind in (messages.MANAGE_LINK, messages.REMINDER, messages.SESSION_CHANGED):
        assert short_date(signup.session) not in messages.build_message(kind, signup).subject, kind


def test_the_editors_preview_without_the_title_given_falls_back_to_the_title():
    from theming.theme import current_theme

    signup = parties()["fits"]
    context = {"signup": signup, "session": signup.session, "urls": None, "club_name": "Club"}
    subject, _html = messages.render_html_email(messages.CONFIRM, context, current_theme(), None)
    assert subject == "Please confirm your sign-up: Play afternoon"


# --- «My sign-ups» (Rulings 4407, 4431) --------------------------------------------------------

WAIT_STATE = "Waiting list · not confirmed yet"


def my_signups_entries():
    """A place, a pending party that fits, one that would wait, one on a session without a
    maximum, and one on the waiting list, all of one address, by date."""
    address = "anna@example.ch"
    start = (timezone.now() + timedelta(days=3)).replace(microsecond=0)

    def on(day, title, max_people):
        at = start + timedelta(days=day)
        return make_session(title=title, starts_at=at, ends_at=at + timedelta(hours=2), max_people=max_people)

    full = on(1, "Forest morning", 2)
    make_signup(full, adults=1, children=0)
    roomy = on(2, "Gym hour", 10)
    gone = on(3, "Craft hour", 2)
    make_signup(gone, adults=2, children=0)
    return [
        make_signup(on(0, "Play afternoon", 4), email=address, status=Signup.Status.CONFIRMED),
        make_signup(full, email=address, status=Signup.Status.PENDING, adults=1, children=1),  # would wait
        make_signup(roomy, email=address, status=Signup.Status.PENDING),  # fits
        make_signup(on(2, "Open day", None), email=address, status=Signup.Status.PENDING),  # no maximum
        make_signup(gone, email=address, status=Signup.Status.WAITING, adults=1, children=0),
    ]


def test_my_signups_says_waiting_list_for_a_pending_sign_up_that_would_wait(settings):
    from tests.test_email_html import Tags

    entries = my_signups_entries()
    message = messages.build_my_signups(entries, 0, "en")
    play, waits, fits, open_day, waiting = entries
    urls = [f"{settings.SITE_URL}/{kind}/{signup.token}/" for kind, signup in
            (("m", play), ("c", waits), ("c", fits), ("c", open_day), ("m", waiting))]
    labels = ["Change or deregister", "Join the waiting list", "Confirm sign-up", "Confirm sign-up",
              "Change or leave the waiting list"]
    assert [(b["href"], b["text"].strip()) for b in Tags(message.html).buttons()] == list(zip(urls, labels))
    for part in (message.body, message.html):
        assert part.count(WAIT_STATE) == 1 and part.count("Not confirmed yet") == 2
        assert part.index("Forest morning") < part.index(WAIT_STATE) < part.index("Gym hour")
    assert f"{WAIT_STATE}\nJoin the waiting list: {urls[1]}\n" in message.body
    assert f"Not confirmed yet\nConfirm sign-up: {urls[2]}\n" in message.body
    assert "On the waiting list: 1\nChange or leave the waiting list" in message.body


def test_a_pending_entry_with_a_maximum_costs_one_sum():
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    play, waits, fits, open_day, waiting = my_signups_entries()
    messages.build_my_signups([play], 0, "en")  # the theme is read once and kept
    with CaptureQueriesContext(connection) as without:
        messages.build_my_signups([play, open_day], 0, "en")
    with CaptureQueriesContext(connection) as with_two:
        messages.build_my_signups([play, waits, fits, open_day], 0, "en")
    assert len(with_two) == len(without) + 2
    assert all("SUM" in q["sql"].upper() for q in with_two.captured_queries[-2:])
