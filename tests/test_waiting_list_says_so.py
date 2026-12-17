"""Round 89, the waiting list says so: a sign-up that will land on the waiting list says so
everywhere the family looks before the click (Rulings 4401-4442, 4460a-)."""
import re
from datetime import timedelta
from hashlib import sha1
from pathlib import Path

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
# The session page's chip partial since Ruling 4561a, with its indentation; the clock icon until
# round 90, then the words.
FULL_CHIP = ('<p class="centred">\n        <span class="chip chip-wait">'
             '<svg')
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
    (4, 0, 3, 2, None),  # bigger than the whole session: refused (Ruling 5103)
    (None, 2, 5, 5, ""),  # no maximum
])
def test_the_form_adds_the_partys_size_when_it_would_wait(client, max_people, taken, adults, children, query):
    session = make_session(max_people=max_people)
    if taken:
        make_signup(session, adults=taken - 1, children=1)
    if query is None:
        response = client.post(reverse("session_detail", args=[session.public_id]),
                               {**FORM, "adults": adults, "children": children}, **EN)
        assert response.status_code == 200 and "Please enter at most 4 people." in response.content.decode()
        assert not Signup.objects.filter(email="anna@example.ch").exists()
        return
    response = post(client, session, adults=adults, children=children)
    assert response.url == sent_url(session, query)
    assert Signup.objects.get(email="anna@example.ch").status == Signup.Status.PENDING


def test_with_an_answer_the_flag_comes_after_it(client):
    session = full_session(question="Allergies?")
    assert post(client, session, answer="Nuts").url == sent_url(session, "?answered=1&wait=2")
    assert "Nuts" not in post(client, session, answer="Nuts").url


def test_the_redirect_is_the_same_for_a_known_address_an_unknown_one_and_the_honeypot(client):
    """Confirmed, pending, cancelled, new or caught: one address, so it tells nothing (Ruling 4461f)."""
    session = full_session()
    make_signup(session, email="anna@example.ch", status=Signup.Status.CONFIRMED, adults=1, children=0)
    make_signup(session, email="pia@example.ch", status=Signup.Status.PENDING, adults=1, children=0)
    make_signup(session, email="cleo@example.ch", status=Signup.Status.CANCELLED, adults=1, children=0,
                cancelled_at=timezone.now())
    again = post(client, session)
    pending = post(client, session, email="pia@example.ch")
    cancelled = post(client, session, email="cleo@example.ch")
    new = post(client, session, email="bea@example.ch")
    caught = post(client, session, email="bot@example.ch", website="https://spam.example")
    assert again.url == pending.url == cancelled.url == new.url == caught.url == sent_url(session, "?wait=2")
    assert not Signup.objects.filter(email="bot@example.ch").exists()


# --- the sent page (Rulings 4402, 4423, 4424, 4442) --------------------------------------------

def full_date(start) -> str:
    """A date chip's full date for screen readers (Ruling 1903)."""
    from django.utils.formats import date_format

    return f'<span class="vh">, {date_format(start, "l")}, {date_format(start, "DATE_FORMAT")}</span>'


def date_line(session) -> str:
    """The short date as on a date chip and in the subject (Ruling 4442), with the chip's full
    date for screen readers (Ruling 4461c), then the times."""
    from signups.templatetags.daywords import chip_date, time_range

    start = timezone.localtime(session.starts_at)
    return (f'<p class="hint centred">{chip_date(start)}{full_date(start)} ·&nbsp;'
            f'{time_range(session.starts_at, session.ends_at)}</p>')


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


def test_the_date_line_has_the_year_when_it_is_a_year_or_more_away(client):
    # Round 91 (Ruling 4603): the chip's year only on or after the same day next year.
    start = timezone.localtime(timezone.now()).replace(month=1, day=4, hour=10, minute=0, second=0, microsecond=0)
    start = start.replace(year=start.year + 2)
    session = make_session(starts_at=start, ends_at=start + timedelta(hours=2))
    html = get(client, sent_url(session))
    assert f"{start.year}{full_date(start)} ·&nbsp;10:00" in html and date_line(session) in html
    soon = timezone.localtime(timezone.now() + timedelta(days=300)).replace(hour=10, minute=0, second=0, microsecond=0)
    session = make_session(starts_at=soon, ends_at=soon + timedelta(hours=2))
    html = get(client, sent_url(session))
    assert f"{soon.year}{full_date(soon)}" not in html and date_line(session) in html


def test_screen_readers_hear_the_date_chips_full_date(client):
    """The short date alone reads as «Thu 24 Dec»: the line adds the date chip's own hidden full
    date, so a screen reader hears what it hears on a chip (Rulings 1903, 4461c)."""
    from django.template.loader import render_to_string
    from django.utils import translation

    start = timezone.localtime(timezone.now() + timedelta(days=3)).replace(hour=14, minute=0, second=0, microsecond=0)
    session = make_session(starts_at=start, ends_at=start + timedelta(hours=3))
    with translation.override("en"):
        chip = render_to_string("signups/_date_chip.html", {"other": session, "left": None})
    hidden = re.search(r'<span class="vh">[^<]*</span>', chip).group(0)
    assert hidden == full_date(start) and f", {start:%A}, " in hidden
    line = re.search(r'<p class="hint centred">.*?</p>', get(client, sent_url(session))).group(0)
    assert line.count('class="vh"') == 1 and line.index(hidden) < line.index("·&nbsp;14:00")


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
    waits = get(client, sent_url(session, "?wait=3"))  # room, but too little: the real chip (Ruling 4561a)
    assert STEP_TWO_AUTOMATIC in waits and "2 places left" in waits and FULL_WORDS not in waits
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
    chip = re.search(r'<p class="centred">\n        <span class="chip chip-wait">.*?</span>\n        </p>\n', new,
                     re.S).group(0)  # the session page's chip partial (Ruling 4561a)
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
# parties()' session has 2 places left: a party of 3 hears it has too few, not that it is full (Ruling 4561g).
TOO_FEW_LINE = ("Not enough places are left for your party at the moment. When you confirm, you are put on "
                "the waiting list.")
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
    for line in (FULL_LINE, TOO_FEW_LINE):
        assert line not in new.body and line not in new.html


def test_the_email_of_a_party_that_would_wait_says_so_first(settings):
    signup = parties()["waits"]
    message = confirmation(signup)
    link = f"{settings.SITE_URL}/c/{signup.token}/"
    assert message.subject == "Waiting list – please confirm your sign-up: Play afternoon"
    assert f"<title>{message.subject}</title>" in message.html
    # The HTML part: the sentence, the lead-in, then the button, named as the form's button.
    html = message.html
    assert html.count(TOO_FEW_LINE) == 1 and html.count(LEAD_IN) == 1 and FULL_LINE not in html
    assert html.index("Hello ") < html.index(TOO_FEW_LINE) < html.index(LEAD_IN) < html.index(link)
    assert BUTTON.findall(html) == [(link, "Join the waiting list")]
    assert f'<p style="margin:0 0 16px;">{TOO_FEW_LINE}</p>\n<p style="margin:0;">{LEAD_IN}</p>\n<table' in html
    assert "Confirm sign-up" not in html
    # The text part, in the same order.
    body = message.body
    assert body.startswith(f"Hello {signup.name},\n\n{TOO_FEW_LINE}\n\n{LEAD_IN}\n{link}\n\nPlay afternoon\n")
    assert body.count(TOO_FEW_LINE) == 1 and body.count(link) == 1 and FULL_LINE not in body


def test_apart_from_the_subject_the_sentence_and_the_button_the_waiting_email_is_as_before(settings):
    signup = parties()["waits"]
    new, old = confirmation(signup), old_confirmation(settings, signup)
    assert old.subject == "Please confirm your sign-up: Play afternoon"
    # The old templates said «full» under the button for every party that would wait; with 2
    # places left the context's full_now is false now (Ruling 4561g), so they say nothing.
    assert FULL_LINE not in old.html and FULL_LINE not in old.body
    sentence = f'<p style="margin:0 0 16px;">{TOO_FEW_LINE}</p>'
    back = (new.html.replace(new.subject, old.subject)
            .replace(sentence + "\n", "", 1)
            .replace(">Join the waiting list</a>", ">Confirm sign-up</a>", 1))
    assert back == old.html
    assert new.body.replace(f"{TOO_FEW_LINE}\n\n", "", 1) == old.body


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


@pytest.mark.parametrize("kind", ["over", "called off", "example", "other title", "none"])
def test_without_a_coming_twin_the_subject_is_as_before(kind):
    signup = parties()["fits"]
    session = signup.session
    if kind == "over":
        twin(session, starts_at=timezone.now() - timedelta(days=3))
    elif kind == "called off":
        twin(session, cancelled_at=timezone.now())
    elif kind == "example":  # left out as every «coming» query leaves examples out (Ruling 4461e)
        twin(session, is_example=True)
    elif kind == "other title":
        twin(session, title="Play afternoon!")
        twin(session, title="play afternoon")
    assert confirmation(signup).subject == "Please confirm your sign-up: Play afternoon"
    twin(session)  # the same, with a coming twin
    assert confirmation(signup).subject == f"Please confirm your sign-up: Play afternoon, {short_date(session)}"


def test_the_date_has_the_year_when_it_is_a_year_or_more_away():
    # Round 91 (Ruling 4603): the chip's year only on or after the same day next year.
    start = timezone.localtime(timezone.now()).replace(month=1, day=1, hour=10, minute=0, second=0, microsecond=0)
    start = start.replace(year=start.year + 2)
    session = make_session(starts_at=start, ends_at=start + timedelta(hours=2))
    twin(session)
    signup = make_signup(session, status=Signup.Status.PENDING)
    subject = confirmation(signup).subject
    assert subject.endswith(f" {start.year}") and subject.endswith(short_date(session))
    assert subject == f"Please confirm your sign-up: Play afternoon, {start:%a} {start.day} {start:%b} {start.year}"
    soon = timezone.localtime(timezone.now() + timedelta(days=300)).replace(hour=10, minute=0, second=0, microsecond=0)
    session = make_session(title="Forest day", starts_at=soon, ends_at=soon + timedelta(hours=2))
    twin(session)
    subject = confirmation(make_signup(session, status=Signup.Status.PENDING)).subject
    assert subject == f"Please confirm your sign-up: Forest day, {soon:%a} {soon.day} {soon:%b}"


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


def translators_comments(msgid: str) -> list[str]:
    """The «Translators:» comments makemessages gives ``msgid``: the comment that ends on the line
    just before the one holding it, in the Python files, and in the templates as templatize turns
    them into Python (a template comment then ends the line before, Ruling 4460c)."""
    from pathlib import Path

    from django.utils.translation import templatize

    root = Path(__file__).resolve().parent.parent
    found = []
    for path in sorted(p for app in ("signups", "theming", "modules") for p in (root / app).rglob("*")):
        if path.suffix not in (".py", ".html", ".txt") or msgid not in path.read_text(encoding="utf-8"):
            continue
        text = path.read_text(encoding="utf-8")
        lines = (text if path.suffix == ".py" else templatize(text, origin=str(path))).splitlines()
        for i, line in enumerate(lines):
            if f'"{msgid}"' not in line and f"'{msgid}'" not in line:
                continue
            above, j = [], i - 1
            while j >= 0 and lines[j].lstrip().startswith("#"):
                above.insert(0, lines[j].strip())
                j -= 1
            if not above and "#" in lines[i - 1]:
                above = [lines[i - 1][lines[i - 1].index("#"):]]
            if "Translators:" in " ".join(above):
                found.append(f"{path.relative_to(root)}: {' '.join(above)}")
    return found


def test_the_waiting_state_keeps_one_translators_comment():
    """messages.py's, which names both places the state shows (Ruling 4461f): a second comment
    for the same words, from the manage page, made the .po entry carry two."""
    found = translators_comments(WAIT_STATE)
    assert len(found) == 1, found
    assert found[0].startswith("signups/messages.py: # Translators: in the «My sign-ups» email and on the page to "
                               "change a sign-up"), found
    assert translators_comments("Your sign-up counts once you have confirmed it.") == [
        "signups/templates/signups/manage.html: # Translators: on the page to change a sign-up not confirmed yet, "
        "above the button that confirms it."]  # a template's comment is seen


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


def test_the_flag_changes_no_state(client):
    session = full_session()
    pending = make_signup(session, status=Signup.Status.PENDING)
    before = list(Signup.objects.order_by("pk").values_list("pk", "status", "adults", "children", "token"))
    for query in ("?wait=2", "?wait=1", "?answered=1&wait=2", "?wait=999"):
        client.get(sent_url(session, query), **EN)
        client.head(sent_url(session, query), **EN)
    assert list(Signup.objects.order_by("pk").values_list("pk", "status", "adults", "children", "token")) == before
    assert len(mail.outbox) == 0 and pending.token not in get(client, sent_url(session, "?wait=2"))


# --- the manage page (Rulings 4405, 4406, 4427-4430, 4436) ---------------------------------------

from django.test import Client  # noqa: E402

from modules.identity import EmailLinkIdentity, IdentityBackend  # noqa: E402

# The site sheet's .way-on gives the space above the button; no empty paragraph (Ruling 4461b).
CONFIRM_BUTTON = re.compile(r'<form class="way-on" method="post" action="(/m/[^"]+/)"><input type="hidden" '
                            r'name="csrfmiddlewaretoken" value="[^"]*"><button type="submit" name="action" '
                            r'value="confirm">([^<]+)</button></form>')
COUNTS = "Your sign-up counts once you have confirmed it."
NOT_YET = "Not confirmed yet. Please open the confirmation link in the email we sent you."
CALENDAR = "Add to calendar"


class MemberList(IdentityBackend):
    """A backend of its own, which does not say that the manage address proves the sign-up."""

    def start(self, signup):
        pass

    def resolve(self, token):
        return Signup.objects.filter(token=token).first()


def manage_url(signup):
    return reverse("manage", args=[signup.token])


def manage_page(client, signup) -> str:
    return get(client, manage_url(signup))


def status_of(signup):
    return Signup.objects.get(pk=signup.pk).status


def pending_that_fits():
    return make_signup(make_session(max_people=10), status=Signup.Status.PENDING)


def pending_that_waits():
    return make_signup(full_session(), status=Signup.Status.PENDING, adults=1, children=0)


def test_the_backends_say_whether_the_manage_address_confirms():
    assert IdentityBackend.manage_link_confirms is False
    assert EmailLinkIdentity.manage_link_confirms is True
    assert getattr(MemberList(), "manage_link_confirms", False) is False


def test_a_pending_sign_up_that_fits_can_be_confirmed_here(client):
    signup = pending_that_fits()
    html = manage_page(client, signup)
    assert '<span class="chip status-pending">' in html and "Waiting for confirmation" in html
    assert html.count(COUNTS) == 1 and NOT_YET not in html
    assert CONFIRM_BUTTON.findall(html) == [(manage_url(signup), "Confirm sign-up")]
    status_end = html.index("</div>", html.index('<div class="status">'))
    assert html.index(COUNTS) < status_end < html.index('value="confirm"') < html.index('id="numbers"')
    form = html[html.index('<form class="way-on"'):html.index("</form>", status_end)]
    assert "<p" not in form and "</p>" not in form  # an empty paragraph is no space (Ruling 4461b)
    assert CALENDAR in html  # a pending sign-up that fits keeps it (Ruling 4429)


def test_a_pending_sign_up_that_would_wait_says_waiting_list(client):
    signup = pending_that_waits()
    html = manage_page(client, signup)
    assert '<span class="chip status-waiting"><svg' in html and html.count("Waiting list · not confirmed yet") == 1
    assert "Waiting for confirmation" not in html and 'class="chip status-pending"' not in html
    assert html.count(FULL_LINE) == 1 and COUNTS not in html and NOT_YET not in html
    assert CONFIRM_BUTTON.findall(html) == [(manage_url(signup), "Join the waiting list")]
    assert html.index(FULL_LINE) < html.index('value="confirm"')
    assert CALENDAR not in html  # no place yet (Ruling 4429)


def test_the_confirm_button_answers_with_a_303_to_the_one_confirmation_path(client):
    signup = pending_that_fits()
    response = client.post(manage_url(signup), {"action": "confirm"}, **EN)
    assert response.status_code == 303 and response["Location"] == reverse("confirm", args=[signup.token])
    assert status_of(signup) == Signup.Status.PENDING  # the manage view itself changes nothing
    page = client.post(manage_url(signup), {"action": "confirm"}, follow=True, **EN)
    assert page.redirect_chain == [(reverse("confirm", args=[signup.token]), 303)]
    assert 'data-outcome="confirmed"' in page.content.decode() and status_of(signup) == Signup.Status.CONFIRMED
    again = client.post(manage_url(signup), {"action": "confirm"}, **EN)  # a second click: back to the page
    assert again.status_code == 302 and again.url == manage_url(signup)


def test_confirming_here_when_full_puts_the_party_on_the_waiting_list(client):
    signup = pending_that_waits()
    page = client.post(manage_url(signup), {"action": "confirm"}, follow=True, **EN)
    assert page.redirect_chain == [(reverse("confirm", args=[signup.token]), 303)]
    assert 'data-outcome="waiting"' in page.content.decode() and status_of(signup) == Signup.Status.WAITING


def test_a_session_that_filled_up_since_the_page_was_drawn_puts_the_party_on_the_waiting_list(client):
    signup = pending_that_fits()
    assert "Confirm sign-up" in manage_page(client, signup)
    make_signup(signup.session, adults=5, children=4)  # one place left, the party is two
    page = client.post(manage_url(signup), {"action": "confirm"}, follow=True, **EN)
    assert 'data-outcome="waiting"' in page.content.decode() and status_of(signup) == Signup.Status.WAITING


@pytest.mark.parametrize("method", ["get", "head"])
def test_get_and_head_never_confirm(client, method):
    for signup in (pending_that_fits(), pending_that_waits()):
        for query in ("?action=confirm", "?action=confirm&confirm=1", ""):
            response = getattr(client, method)(manage_url(signup) + query, **EN)
            assert response.status_code == 200
            assert status_of(signup) == Signup.Status.PENDING
    assert 'value="confirm"' in manage_page(client, signup)  # the button is there, as a form


def test_a_post_without_the_csrf_token_is_refused(client):
    signup = pending_that_fits()
    strict = Client(enforce_csrf_checks=True)
    response = strict.post(manage_url(signup), {"action": "confirm"}, **EN)
    assert response.status_code == 403
    assert status_of(signup) == Signup.Status.PENDING
    # With the page's own token the same post goes on (the cookie and the field from one GET).
    page = strict.get(manage_url(signup), **EN).content.decode()
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page).group(1)
    response = strict.post(manage_url(signup), {"action": "confirm", "csrfmiddlewaretoken": token}, **EN)
    assert response.status_code == 303


def test_the_manage_page_holds_no_confirmation_address(client):
    for signup in (pending_that_fits(), pending_that_waits()):
        html = client.get(manage_url(signup), **EN).content.decode()
        assert 'value="confirm"' in html
        assert "/c/" not in html and reverse("confirm", args=[signup.token]) not in html


def other_backend(settings):
    settings.IDENTITY_BACKEND = "tests.test_waiting_list_says_so.MemberList"


def online_payments(settings):
    settings.PAYMENT_BACKEND = "tests.test_waiting_list_says_so.OnlinePayments"


@pytest.mark.parametrize("case", ["other backend", "online payments", "started", "confirmed", "cancelled",
                                  "waiting"])
def test_no_button_and_no_effect_where_the_gate_fails(client, settings, case):
    if case == "other backend":
        other_backend(settings)
    elif case == "online payments":
        online_payments(settings)
    if case == "started":
        start = timezone.now() - timedelta(minutes=5)
        signup = make_signup(make_session(starts_at=start, ends_at=start + timedelta(hours=2)),
                             status=Signup.Status.PENDING)
    else:
        status = {"confirmed": Signup.Status.CONFIRMED, "cancelled": Signup.Status.CANCELLED,
                  "waiting": Signup.Status.WAITING}.get(case, Signup.Status.PENDING)
        signup = make_signup(make_session(max_people=10), status=status)
    before = status_of(signup)
    html = manage_page(client, signup)
    assert 'value="confirm"' not in html and COUNTS not in html
    if before == Signup.Status.PENDING:
        assert NOT_YET in html  # today's sentence
    response = client.post(manage_url(signup), {"action": "confirm"}, **EN)
    assert response.status_code in (200, 302)
    assert response.status_code == 200 or response.url == manage_url(signup)
    assert status_of(signup) == before


def test_a_party_bigger_than_the_whole_session_is_promised_nothing(client):
    """It can never be confirmed, the confirmation answers «full»: no button, and in place of today's
    sentence how many places the session has (Rulings 4461a, 5103)."""
    session = make_session(max_people=3)
    big = make_signup(session, status=Signup.Status.PENDING, adults=2, children=2)
    assert services.too_big(session, big.party_size)  # what the confirmation itself asks
    html = manage_page(client, big)
    assert 'value="confirm"' not in html and COUNTS not in html and NOT_YET not in html
    assert "This session has 3 places in all. Please enter at most 3 people." in html
    assert 'class="chip status-pending"' in html and "Waiting list ·" not in html
    response = client.post(manage_url(big), {"action": "confirm"}, **EN)
    assert response.status_code == 302 and response.url == manage_url(big)
    assert status_of(big) == Signup.Status.PENDING
    whole = make_signup(session, status=Signup.Status.PENDING, adults=2, children=1)  # the whole session fits
    assert CONFIRM_BUTTON.findall(manage_page(client, whole)) == [(manage_url(whole), "Confirm sign-up")]


@pytest.mark.parametrize("case", ["other backend", "online payments"])
def test_without_the_button_a_party_that_would_wait_still_reads_waiting_list(client, settings, case):
    (other_backend if case == "other backend" else online_payments)(settings)
    signup = pending_that_waits()
    html = manage_page(client, signup)
    assert "Waiting list · not confirmed yet" in html and 'value="confirm"' not in html
    assert html.index(FULL_LINE) < html.index(NOT_YET)  # the sentence, then today's


def test_a_subclass_that_keeps_the_built_in_attribute_gets_the_button(client, settings):
    settings.IDENTITY_BACKEND = "tests.test_waiting_list_says_so.TrustedMembers"
    assert 'value="confirm"' in manage_page(client, pending_that_fits())


class TrustedMembers(EmailLinkIdentity):
    pass


def test_no_confirm_form_while_the_question_before_deregistering_is_on_screen(client):
    signup = pending_that_fits()
    html = client.post(manage_url(signup), {"action": "cancel"}, **EN).content.decode()
    assert 'id="deregister-heading"' in html
    assert 'value="confirm"' not in html and NOT_YET in html


def test_a_pending_page_that_is_no_longer_editable_is_as_before(client):
    start = timezone.now() - timedelta(minutes=5)
    session = make_session(max_people=2, starts_at=start, ends_at=start + timedelta(hours=2))
    make_signup(session)
    signup = make_signup(session, status=Signup.Status.PENDING)
    html = manage_page(client, signup)
    assert 'class="chip status-pending"' in html and NOT_YET in html and "Waiting list ·" not in html


def test_would_wait_costs_one_query_and_only_on_a_pending_page(client, django_assert_max_num_queries):
    """A confirmed page runs no SUM; a pending one runs one query more, would_wait's SUM (Rulings
    4460f, 4461f)."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    session = make_session(max_people=2)
    confirmed = make_signup(session, adults=1, children=1)
    pending = make_signup(session, status=Signup.Status.PENDING, adults=1, children=0)
    manage_page(client, confirmed), manage_page(client, pending)  # what a first visit reads and keeps
    with CaptureQueriesContext(connection) as plain:
        manage_page(client, confirmed)
    assert not any("SUM" in q["sql"].upper() for q in plain.captured_queries)
    with django_assert_max_num_queries(len(plain) + 1) as queries:
        assert "Waiting list · not confirmed yet" in manage_page(client, pending)
    sums = [q["sql"] for q in queries.captured_queries if "SUM" in q["sql"].upper()]
    assert len(queries) == len(plain) + 1 and len(sums) == 1


# manage.html as it was before this round (commit bea9c12, unchanged by rounds 86-88, Ruling 4441).
OLD_MANAGE = """{% extends "signups/base.html" %}
{% load i18n static typography %}{# Translators: put before the page's title (followed by a space) while the page asks whether to deregister or leave the waiting list. #}
{% block title %}{% if confirming %}{% translate "Deregister?" %} {% elif numbers.errors or error %}{% translate "Error:" %} {% endif %}{% translate "Your sign-up" %} – {{ session.title }} – {{ club_name }}{% endblock %}
{% block scripts %}{% if answer_box or answer_text %}<link rel="stylesheet" href="{% static 'signups/answer.css' %}">
{% endif %}{% if editable %}<script src="{% static 'signups/steppers.js' %}" defer></script>
<script src="{% static 'signups/errors.js' %}" defer></script>{% endif %}{% endblock %}
{% block content %}
<h1>{% translate "Your sign-up" %}</h1>
{% if saved_people %}{# Translators: after changing the numbers of a sign-up. %(people)s is the new numbers, for example "2 adults · 1 child". #}
<p class="notice notice-ok" id="saved" role="status">{% include "signups/icons/check.svg" %}<span>{% blocktranslate with people=saved_people %}Saved: {{ people }}{% endblocktranslate %}</span></p>{% endif %}
<div class="card">
  <p class="title"><a href="{% url 'session_detail' session.public_id %}">{{ session.title|nobreak }}</a></p>
  {% include "signups/_session_facts.html" %}
  <div class="status">
    {% if signup.status == "confirmed" %}
    <span class="chip status-confirmed">{% include "signups/icons/check.svg" %}{% translate "Signed up" %}</span>
    <p>{{ signup.name }}</p>
    <p>{% include "signups/_people.html" %}</p>
    {% elif signup.status == "pending" %}
    <span class="chip status-pending">{% include "signups/icons/clock.svg" %}{% translate "Waiting for confirmation" %}</span>
    <p>{% translate "Not confirmed yet. Please open the confirmation link in the email we sent you." %}</p>
    {% elif signup.status == "waiting" %}
    <span class="chip status-waiting">{% include "signups/icons/clock.svg" %}{% translate "On the waiting list" %}</span>
    <p>{{ signup.name }}</p>
    <p>{% include "signups/_people.html" %}</p>
    <p>{% include "signups/_waiting_number.html" %}</p>
    {% else %}
    <span class="chip status-cancelled">{% include "signups/icons/circle-x.svg" %}{% translate "Deregistered" %}</span>
    <p>{% translate "You are deregistered from this session." %}</p>
    {% endif %}
  </div>{% if answer_text %}{# The page can no longer be changed: the answer as text (Ruling 1626). #}
  <dl class="answer-given"><dt>{{ session.question }}</dt><dd>{{ answer_text|linebreaksbr }}</dd></dl>{% endif %}
</div>
{% if not session.is_cancelled and signup.status != "cancelled" and signup.status != "waiting" %}<p><a class="button secondary" href="{% url 'session_calendar' session.public_id %}">{% include "signups/icons/calendar.svg" %}{% translate "Add to calendar" %}</a></p>{% endif %}

{% if session.is_cancelled %}
  {% include "signups/_cancel_reason.html" %}
{% endif %}
{% if joined_waiting_list %}<p class="notice" data-waiting-notice>{% include "signups/icons/clock.svg" %}<span>{% translate "There are not enough places left, so you are on the waiting list." %}</span></p>{% endif %}
{% if error and not error_at_numbers %}<p class="notice notice-bad" role="alert" data-error>{% include "signups/icons/alert.svg" %}<span>{{ error }}</span></p>{% endif %}

{% if editable %}
  {% if signup.status == "cancelled" %}
    <section id="rejoin">
    <h2>{% translate "Sign up again" %}</h2>
    {# To the path and its own fragment: after deregistering, the address ends in #deregister (Rulings 626n, 2921). #}
    <form class="card" method="post" action="{% url 'manage' signup.token %}#rejoin" novalidate>{% csrf_token %}
      {% include "signups/_manage_fields.html" %}
      <button type="submit" name="action" value="rejoin">{% translate "Sign up again" %}</button>
    </form>
    </section>
  {% else %}
    <section id="numbers">
    {# Translators: the heading above the numbers and the answer to the session's question, on the page to change a sign-up. #}
    <h2>{% if answer_box %}{% translate "Change your sign-up" %}{% else %}{% translate "Change the numbers" %}{% endif %}</h2>
    <form class="card" method="post" action="#numbers" novalidate>{% csrf_token %}
      {% include "signups/_manage_fields.html" %}
      <button type="submit" name="action" value="update" class="secondary">{% translate "Save" %}</button>
    </form>
    </section>

    {% if confirming %}
    {# The question before deregistering takes the section's place; steppers.js focuses its heading (Rulings 603, 604, 613, 617-619). #}
    <section class="card confirm-leave" id="deregister" aria-labelledby="deregister-heading">{% if signup.status == "waiting" %}{# Translators: the question before leaving the waiting list, as a heading. The session's title goes between the quotes. #}
      <h2 id="deregister-heading" tabindex="-1" data-focus>{% blocktranslate with session=session.title|nobreak %}Leave the waiting list for “{{ session }}”?{% endblocktranslate %}</h2>{% else %}{# Translators: the question before deregistering, as a heading. The session's title goes between the quotes. #}
      <h2 id="deregister-heading" tabindex="-1" data-focus>{% blocktranslate with session=session.title|nobreak %}Deregister from “{{ session }}”?{% endblocktranslate %}</h2>{% endif %}
      {% if late_warning %}<p class="notice notice-warn" data-late-warning>{% include "signups/icons/alert.svg" %}<span>{% blocktranslate with hours=session.cutoff_hours %}The session starts in less than {{ hours }} hours. You can still deregister, but it will be recorded as a late cancellation.{% endblocktranslate %}</span></p>{% endif %}
      <p>{% if signup.status == "waiting" %}{% translate "You lose your number on the waiting list." %}{% elif signup.status == "pending" %}{# Translators: under the question before deregistering a sign-up not confirmed yet: what deregistering will do. #}
        {% translate "Your sign-up is cancelled." %}{% elif places_go_on %}{% translate "Your places go to the next family on the waiting list. If you sign up again, you join the end of the waiting list." %}{% else %}{% translate "Your places become free for other families." %}{% endif %}</p>
      <form method="post" action="#deregister">{% csrf_token %}<input type="hidden" name="confirm" value="1">
        <p><button type="submit" name="action" value="cancel" class="danger">{% if signup.status == "waiting" %}{% translate "Yes, leave the waiting list" %}{% else %}{% translate "Yes, deregister" %}{% endif %}</button></p>
      </form>{# Translators: a link back that changes nothing, under the question before deregistering. #}
      <p><a class="button secondary" href="{% url 'manage' signup.token %}">{% if signup.status != "waiting" %}{% translate "Keep my sign-up" %}{% else %}{% translate "Stay on the waiting list" %}{% endif %}</a></p>
    </section>
    {% elif signup.status == "waiting" %}
    <section id="deregister">
    <h2>{% translate "Leave the waiting list" %}</h2>
    <form method="post" action="#deregister">{% csrf_token %}
      <button type="submit" name="action" value="cancel" class="danger">{% translate "Leave the waiting list" %}</button>
    </form>
    </section>
    {% else %}
    <section id="deregister">
    <h2>{% translate "Deregister" %}</h2>
    {% if late_warning %}
    <p class="notice notice-warn" data-late-warning>{% include "signups/icons/alert.svg" %}<span>{% blocktranslate with hours=session.cutoff_hours %}The session starts in less than {{ hours }} hours. You can still deregister, but it will be recorded as a late cancellation.{% endblocktranslate %}</span></p>
    {% endif %}
    <form method="post" action="#deregister">{% csrf_token %}
      <button type="submit" name="action" value="cancel" class="danger">{% translate "Deregister" %}</button>
    </form>
    </section>
    {% endif %}
  {% endif %}
{% elif not session.is_cancelled %}
  <p class="notice">{% include "signups/icons/clock.svg" %}<span>{% if signup.status == "waiting" %}{% translate "The session has started. No place became free for you." %}{% else %}{% translate "The session has started, so the sign-up can no longer be changed." %}{% endif %}</span></p>
{% endif %}
{% endblock %}
"""


def test_the_old_manage_template_is_the_one_before_this_round():
    assert blob_id(OLD_MANAGE) == "ab8c477d4cc8743c4ed22b62272a682b4a42fb89"


def old_manage_page(client, settings, signup, path=None) -> str:
    return old_page(client, settings, path or manage_url(signup), {"signups/manage.html": OLD_MANAGE})


ICONS = Path(__file__).resolve().parent.parent / "signups/templates/signups/icons"
# Round 90's icons on the manage page (Ruling 4504): the waiting list's chip and notice the
# numbered list, «Waiting for confirmation» the hourglass; the clock before.
ICONS_90 = (('<span class="chip status-waiting">', "list-numbered"), ('<span class="chip status-pending">', "hourglass"),
            ('<p class="notice" data-waiting-notice>', "list-numbered"))


def before_round_90(html: str) -> str:
    """The manage page as before round 90: each of those icons the clock again, so the comparisons
    still say that nothing else changed."""
    clock = (ICONS / "clock.svg").read_text(encoding="utf-8")
    for opening, name in ICONS_90:
        icon = (ICONS / f"{name}.svg").read_text(encoding="utf-8")
        assert html.count(opening) == html.count(opening + icon)
        html = html.replace(opening + icon, opening + clock)
    return html


@pytest.mark.parametrize("status", ["confirmed", "waiting", "cancelled"])
@pytest.mark.parametrize("full", [False, True])
def test_the_other_manage_pages_are_byte_for_byte_as_before(client, settings, status, full):
    session = full_session() if full else make_session(max_people=10)
    signup = make_signup(session, status=status, adults=1, children=0)
    assert before_round_90(manage_page(client, signup)) == old_manage_page(client, settings, signup)
    for query in ("?saved=1", "?waiting=1"):
        path = manage_url(signup) + query
        assert before_round_90(get(client, path)) == old_manage_page(client, settings, signup, path)


def test_a_pending_page_that_fits_gains_the_sentence_and_the_form_only(client, settings):
    signup = pending_that_fits()
    new, old = before_round_90(manage_page(client, signup)), old_manage_page(client, settings, signup)
    form = CONFIRM_BUTTON.search(new).group(0)
    assert new.count(form) == 1
    back = new.replace(f"\n  {form}", "", 1).replace(f"<p>{COUNTS}</p>", f"<p>{NOT_YET}</p>", 1)
    assert back == old


# --- the full session's card, the confirm page and the 404 (Rulings 4408-4410, 4432, 4433) ------

AUTOMATIC = ("This session is full. Put your name on the waiting list: if a place becomes free, you get it "
             "automatically and we email you.")
BY_HAND = "This session is full. Put your name on the waiting list: if a place becomes free, the club will contact you."


@pytest.mark.parametrize("payments, sentence", [(None, AUTOMATIC), ("online", BY_HAND)])
def test_a_full_session_explains_itself_inside_its_card(client, settings, payments, sentence):
    if payments:
        online_payments(settings)
    session = full_session()
    html = get(client, reverse("session_detail", args=[session.public_id]))
    assert html.count("This session is full.") == 1
    card = html[html.index('<section class="card" id="signup"'):]
    assert re.match(r'<section class="card" id="signup" aria-labelledby="signup-heading">\s*'
                    r'<h2 id="signup-heading">Waiting list</h2>\s*<p>' + re.escape(sentence) + r'</p>\s*'
                    r'<form method="post" action="#signup"', card), card[:600]
    before = html[html.index('<div class="before-signup">'):html.index('<section class="card" id="signup"')]
    assert "This session is full." not in before and 'class="notice"' not in before
    assert 'class="capacity"' in before  # the places taken stay above the card


def test_an_open_session_has_no_such_paragraph(client):
    session = make_session(max_people=10)
    html = get(client, reverse("session_detail", args=[session.public_id]))
    assert "This session is full." not in html
    # Round 90 (Ruling 4501): the grey hint is the home page's chip.
    assert re.search(r'<h2 id="signup-heading">Sign up</h2>\s*<p class="room-chip">\s*<span class="chip chip-free">'
                     r'<svg [^>]*>.*?</svg>10 places left</span>\s*</p>', html)


def confirm_page(client, signup) -> str:
    return get(client, reverse("confirm", args=[signup.token]))


def test_the_waiting_list_confirm_page_offers_other_sessions_first(client):
    signup = pending_that_waits()
    html = confirm_page(client, signup)
    assert 'data-outcome="waiting"' in html
    home = '<p><a class="button" href="/">See other sessions</a></p>'
    manage = f'<p><a class="button secondary" href="{manage_url(signup)}">Change or leave the waiting list</a></p>'
    hint = '<p class="hint">The same link is in the email we sent you.</p>'
    assert html.count(home) == 1 and html.count(manage) == 1 and html.count(hint) == 1
    assert html.index('<div class="card">') < html.index(home) < html.index(manage) < html.index(hint)
    assert f'<a class="button" href="{manage_url(signup)}">' not in html


def test_the_other_confirm_outcomes_keep_their_buttons(client):
    html = confirm_page(client, pending_that_fits())
    assert 'data-outcome="confirmed"' in html and "See other sessions" not in html
    assert '<a class="button secondary" href="/m/' in html and "Change or deregister" in html


def test_the_404_leads_back_to_a_sign_up(client):
    response = client.get("/m/no-such-token/", **EN)
    assert response.status_code == 404
    html = response.content.decode()
    main = html[html.index("<main"):html.index("</main>")]
    first = '<p class="centred"><a class="button" href="/">See upcoming sessions</a></p>'
    second = '<p class="centred"><a class="button secondary" href="/my/">My sign-ups</a></p>'
    assert main.count(first) == 1 and main.count(second) == 1
    assert main.index(first) < main.index(second)
    assert "no-such-token" not in NEXT.sub("", main)
    other = client.get("/nope/", **EN).content.decode()
    assert other[other.index("<main"):other.index("</main>")] == main  # the same for every 404
