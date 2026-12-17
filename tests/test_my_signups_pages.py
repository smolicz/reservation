"""Round 56, «My sign-ups»: the pages (Rulings 1201-1203, 1216, 1219-1223, 1240h-1240k)."""
import logging
import re
from datetime import timedelta
from html import unescape
from unittest import mock

import pytest
from django.core import mail
from django.core.cache import cache
from django.test import Client
from django.urls import resolve, reverse
from django.utils import timezone

from modules.notifications import NotificationError
from signups import ratelimit
from signups.mine import address_key
from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_club_notice import member_pages
from tests.test_reach_the_club import ADDRESS, LINKS, footer_line, set_appearance

pytestmark = pytest.mark.django_db

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ANNA = "anna@example.ch"
SENT_WORDS = ("If this address has sign-ups for sessions still to come, the email is on its way. It can take a "
              "few minutes; look in the spam folder too.")
PAGE_WORDS = ("Type the email address you signed up with. We send you one email with all your sign-ups for "
              "sessions still to come, each with its link to change or deregister it.")


def text(html):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def page(client, path="/my/", **extra):
    response = client.get(path, **{**EN, **extra})
    assert response.status_code == 200
    return response.content.decode()


def send(client, email=ANNA, website="", device="203.0.113.5", **extra):
    return client.post("/my/", {"email": email, "website": website}, REMOTE_ADDR=device, **{**EN, **extra})


def anna_coming(**values):
    return make_signup(make_session(), email=ANNA, **values)


def anna_past():
    now = timezone.now()
    return make_signup(make_session(starts_at=now - timedelta(days=3), ends_at=now - timedelta(days=3, hours=-2)),
                       email=ANNA)


def without_tokens(html):
    """The page with the language form's CSRF token blanked: it differs on every request."""
    return re.sub(r'name="csrfmiddlewaretoken" value="[^"]*"', 'name="csrfmiddlewaretoken" value=""', html)


def the_answer(response):
    """What a family sees after sending: the redirect and the page it leads to."""
    return response.status_code, response["Location"], response.content


SAME = (303, "/my/sent/", b"")


# --- the addresses (Rulings 1201, 1223) --------------------------------------------------------

def test_the_two_addresses_are_the_same_in_every_language(client):
    assert reverse("my_signups") == "/my/" and reverse("my_sent") == "/my/sent/"
    assert resolve("/my/").url_name == "my_signups" and resolve("/my/sent/").url_name == "my_sent"
    for language in ("de", "en"):
        assert client.get("/my/", HTTP_ACCEPT_LANGUAGE=language).status_code == 200
        assert client.get("/my/sent/", HTTP_ACCEPT_LANGUAGE=language).status_code == 200


def test_only_get_head_and_post_on_the_page_and_get_and_head_on_the_answer(client):
    assert client.head("/my/").status_code == 200 and client.head("/my/sent/").status_code == 200
    assert client.put("/my/").status_code == 405
    assert client.post("/my/sent/").status_code == 405


# --- the page (Rulings 1202, 1219) -------------------------------------------------------------

def test_the_page_has_its_heading_sentence_field_honeypot_and_button(client):
    set_appearance(club_name="Verein Nord")
    html = page(client)
    main = re.search(r"<main>(.*)</main>", html, re.S).group(1)
    assert "<title>My sign-ups – Verein Nord</title>" in html
    assert "<h1>My sign-ups</h1>" in main
    assert f'<p id="email-help">{PAGE_WORDS}</p>' in main
    form = re.search(r'<form class="card" method="post" novalidate>(.*?)</form>', main, re.S).group(1)
    assert 'name="csrfmiddlewaretoken"' in form
    field = re.search(r"<input [^>]*name=\"email\"[^>]*>", form).group(0)
    for attribute in ('type="email"', 'autocomplete="email"', 'required', 'maxlength="254"', 'id="id_email"',
                      'aria-describedby="email-help mail-hint"', 'data-hint="Did you mean {address}?"'):
        assert attribute in field, attribute
    assert '<label for="id_email">Email</label>' in form
    assert '<p class="mail-hint" id="mail-hint"><span role="status"></span></p>' in form
    honeypot = re.search(r'<div class="hp" aria-hidden="true">(.*?)</div>', form, re.S).group(1)
    assert '<label for="id_website">Website</label>' in honeypot
    assert 'tabindex="-1"' in honeypot and 'autocomplete="off"' in honeypot
    assert form.rstrip().endswith('<button type="submit">Send me my sign-ups</button>')
    assert main.index("<h1>") < main.index('id="email-help"') < main.index("<form")


def test_the_typo_hint_is_loaded_and_the_form_stores_nothing(client):
    """Ruling 1219: address.js gives round 26's hint; without data-session it keeps nothing."""
    html = page(client)
    assert re.search(r'<script src="/static/signups/address\.js[^"]*" defer></script>', html)
    assert "data-session" not in html and "data-sent-to" not in html


def test_the_same_field_as_the_sign_up_form(client):
    session_page = page(client, reverse("session_detail", args=[make_session().public_id]))
    signup_field = re.search(r"<input [^>]*name=\"email\"[^>]*>", session_page).group(0)
    my_field = re.search(r"<input [^>]*name=\"email\"[^>]*>", page(client)).group(0)
    assert my_field == signup_field


def test_the_page_is_german_where_the_catalogue_has_the_words(client):
    html = page(client, HTTP_ACCEPT_LANGUAGE="de")
    assert '<label for="id_email">E-Mail</label>' in html
    assert '<html lang="de"' in html


# --- an invalid address (Ruling 1220) ----------------------------------------------------------

@pytest.mark.parametrize("typed, error", [
    ("anna@", "Enter a valid email address."),
    ("", "Please enter your email address."),
])
def test_an_invalid_address_shows_the_forms_error(client, typed, error):
    anna_coming()
    response = send(client, email=typed)
    html = response.content.decode()
    assert response.status_code == 200
    assert f'<ul class="errorlist" id="id_email_error"><li>{error}</li></ul>' in html
    field = re.search(r"<input [^>]*name=\"email\"[^>]*>", html).group(0)
    assert 'aria-invalid="true"' in field
    assert 'aria-describedby="id_email_error email-help mail-hint"' in field
    assert " autofocus" in field  # Ruling 1240j: back with an error, the field has the focus
    assert "<title>Error: My sign-ups" in html
    assert html.index('id="mail-hint"') < html.index('id="id_email_error"')
    assert mail.outbox == []


def test_without_an_error_the_field_has_no_autofocus(client):
    assert "autofocus" not in page(client)


# --- the answer: always the same (Rulings 1203, 1204, 1220, 1221) ------------------------------

def test_a_known_address_with_sessions_to_come_gets_the_email(client):
    signup = anna_coming()
    response = send(client, email="  Anna@Example.CH ")
    assert the_answer(response) == SAME
    [email] = mail.outbox
    assert email.to == [ANNA] and email.subject == "Your sign-ups at Verein"
    assert f"/m/{signup.token}/" in email.body


@pytest.mark.parametrize("case", ["unknown", "past only", "cancelled only", "honeypot"])
def test_every_other_case_gives_the_same_answer_and_no_email(client, case):
    if case == "past only":
        anna_past()
    elif case == "cancelled only":
        anna_coming(status=Signup.Status.CANCELLED, cancelled_at=timezone.now())
    elif case == "honeypot":
        anna_coming()
    response = send(client, website="https://spam.example" if case == "honeypot" else "")
    assert the_answer(response) == SAME
    assert mail.outbox == []


def test_the_device_limit_comes_first_and_answers_the_same(client):
    anna_coming()
    for n in range(10):
        assert send(client, email=f"other{n}@example.ch").status_code == 303
    assert the_answer(send(client)) == SAME  # over the limit: no email
    assert the_answer(send(client, email="not an address")) == SAME  # not even the form's error
    assert mail.outbox == []
    assert the_answer(send(client, device="203.0.113.9")) == SAME and len(mail.outbox) == 1


def test_the_address_limit_is_three_an_hour_whatever_the_device_or_spelling(client):
    anna_coming()
    for n, spelling in enumerate([ANNA, "ANNA@example.ch", " anna@Example.ch"]):
        assert the_answer(send(client, email=spelling, device=f"203.0.113.{n}")) == SAME
    assert len(mail.outbox) == 3
    assert the_answer(send(client, device="203.0.113.50")) == SAME
    assert len(mail.outbox) == 3
    make_signup(make_session(), email="bob@example.ch")
    send(client, email="bob@example.ch", device="203.0.113.51")
    assert len(mail.outbox) == 4  # another address counts on its own


def test_the_honeypot_does_not_use_up_the_address(client):
    """Ruling 1220's order: the honeypot comes before the address limit."""
    anna_coming()
    for _ in range(3):
        send(client, website="x")
    send(client)
    assert len(mail.outbox) == 1


def test_the_two_limits_and_their_windows(client):
    """Ruling 1221: 10 an hour per device (scope «my»), 3 an hour per address, its key an HMAC."""
    anna_coming()
    with mock.patch.object(ratelimit, "allow_key", wraps=ratelimit.allow_key) as allow_key:
        send(client)
    assert allow_key.call_args_list == [
        mock.call("ratelimit:my:203.0.113.5", 10, ratelimit.SIGNUP_WINDOW),
        mock.call(f"ratelimit:my-address:{address_key(ANNA)}", 3, ratelimit.SIGNUP_WINDOW),
    ]
    assert ratelimit.SIGNUP_WINDOW == 3600


def test_the_answer_page_is_the_same_whatever_was_sent_and_names_no_address(client):
    set_appearance(club_name="Verein Nord")
    anna_coming()
    before = page(client, "/my/sent/")
    client.post("/my/", {"email": ANNA, "website": ""}, **EN)
    after = client.get("/my/sent/", **EN)
    html = after.content.decode()
    assert without_tokens(html) == without_tokens(before)
    assert "anna" not in html.lower() and "example.ch" not in html
    main = re.search(r"<main>(.*)</main>", html, re.S).group(1)
    assert "<title>Check your email – My sign-ups – Verein Nord</title>" in html
    assert '<h1 class="centred">Check your email</h1>' in main
    assert SENT_WORDS in text(main)
    assert '<a class="button secondary" href="/">To the home page</a>' in main


def test_the_address_is_kept_nowhere(client):
    """Ruling 1203: not in the session, a cookie, the cache's keys or values, or the database."""
    anna_coming()
    response = send(client)
    assert "anna" not in str(response.cookies).lower()
    assert "anna" not in str(dict(client.session)).lower()
    keys = list(cache._cache)  # the local memory cache's own keys
    stored = {key: cache.get(key.split(":", 2)[-1]) for key in keys}
    assert stored and "anna" not in repr(stored).lower()
    assert Signup.objects.count() == 1


def test_the_logs_hold_no_address(client, caplog):
    anna_coming()
    with caplog.at_level(logging.DEBUG):
        send(client)
        send(client, email="unknown@example.ch")
        client.get("/my/sent/", **EN)
    assert "anna" not in caplog.text.lower() and "unknown@" not in caplog.text


def test_a_failed_send_still_answers_the_same_and_logs_no_address(client, caplog):
    """Ruling 1216: caught and logged without the address, nor the error's text that may name it."""
    anna_coming()
    failure = NotificationError(f"550 {ANNA}: mailbox unavailable")
    with mock.patch("modules.notifications.EmailNotifier.send", side_effect=failure), \
            caplog.at_level(logging.WARNING, logger="signups"):
        response = send(client)
    assert the_answer(response) == SAME
    assert "Could not send" in caplog.text
    assert "anna" not in caplog.text.lower()


def test_the_email_goes_through_the_notifier_to_the_first_sign_up(client):
    later = make_signup(make_session(starts_at=timezone.now() + timedelta(days=9)), email=ANNA)
    first = make_signup(make_session(starts_at=timezone.now() + timedelta(days=2)), email=ANNA)
    with mock.patch("signups.mine.get_notifier") as get_notifier:
        send(client)
    [(addressee, message)] = [call.args for call in get_notifier.return_value.send.call_args_list]
    assert addressee == first and message.kind == "my_signups"
    assert message.body.index(f"/m/{first.token}/") < message.body.index(f"/m/{later.token}/")


@pytest.mark.parametrize("language, html_lang", [("en", "en"), ("de", "de")])
def test_the_email_is_in_the_pages_language(client, settings, language, html_lang):
    settings.LANGUAGE_CODE = "de"
    anna_coming()
    send(client, HTTP_ACCEPT_LANGUAGE=language)
    [email] = mail.outbox
    html = email.alternatives[0][0]
    assert f'<html lang="{html_lang}">' in html
    if language == "en":
        assert email.subject == "Your sign-ups at Verein" and "When:" in email.body
    else:
        assert "Wann:" in email.body


def test_csrf_is_checked(client):
    anna_coming()
    strict = Client(enforce_csrf_checks=True)
    assert strict.post("/my/", {"email": ANNA}, **EN).status_code == 403
    html = strict.get("/my/", **EN).content.decode()
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html).group(1)
    response = strict.post("/my/", {"email": ANNA, "csrfmiddlewaretoken": token}, **EN)
    assert the_answer(response) == SAME and len(mail.outbox) == 1


# --- the footer and the privacy page (Rulings 1201, 1222, 1240h) -------------------------------

MY_LINK = ' <a href="/my/">My sign-ups</a>'


def every_family_page(client):
    """round 38's list of the families' pages (the not-found and the expired form among them), and
    the two new ones."""
    return {**member_pages(client), "my": page(client), "my sent": page(client, "/my/sent/")}


def test_every_family_page_links_to_my_sign_ups_right_before_privacy(client):
    set_appearance(club_name="Verein Nord", contact_email=ADDRESS, links=LINKS)
    for name, html in every_family_page(client).items():
        line = footer_line(html)
        assert line.endswith(f'{MY_LINK} <a href="/privacy/">Privacy</a></p>'), name
        assert line.count("/my/") == 1, name


def test_the_footer_link_is_german_where_the_page_is(client):
    line = footer_line(page(client, "/", HTTP_ACCEPT_LANGUAGE="de"))
    assert '<a href="/my/">' in line and line.index('href="/my/"') < line.index('href="/privacy/"')


def test_the_privacy_page_says_what_my_sign_ups_keeps(client):
    """Ruling 1222: a new paragraph right after the device-address one, which stays as it is."""
    html = page(client, "/privacy/")
    device = ("<p>When you send the sign-up form, we keep the address of your device (IP address) for up to an "
              "hour to limit misuse of the form. Then it is forgotten.</p>")
    mine = ("<p>On “My sign-ups” we also keep the device address, and a coded form of the email address typed, "
            "for up to an hour, to limit misuse. The email with the sign-ups goes only to the address typed, and "
            "only if it has sign-ups.</p>")
    assert f"{device}\n{mine}\n" in html
    assert html.index(mine) < html.index("<h2>Why we store it</h2>")
    # Round 54's paragraph about the preview cookie stays where it is (Ruling 1043).
    assert html.index("<h2>Cookies and other servers</h2>") < html.index("a third cookie")


@pytest.mark.django_db
def test_each_entry_names_the_sign_up_in_both_parts(client):
    """Ruling 1245: a sign-up made by someone else under this address must not read as one's
    own; each entry names the sign-up as it was made."""
    anna_coming(name="Familie Huber")
    send(client)
    [email] = mail.outbox
    assert "Name: Familie Huber\nYour sign-up: " in email.body
    html = email.alternatives[0][0]
    # Each fact a label row above its value (Ruling 3603).
    assert re.search(r">Name</td></tr>\s*<tr><td[^>]*>Familie Huber</td></tr>\s*<tr><td[^>]*>Your sign-up</td>", html)


@pytest.mark.django_db
def test_the_name_is_escaped_in_the_html_part(client):
    anna_coming(name="<b>Huber</b>")
    send(client)
    [email] = mail.outbox
    assert "&lt;b&gt;Huber&lt;/b&gt;" in email.alternatives[0][0] and "<b>Huber</b>" in email.body
