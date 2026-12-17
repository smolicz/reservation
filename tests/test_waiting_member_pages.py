"""The waiting list on the member pages: session page, confirmation link, member's page, home."""
from datetime import timedelta
from unittest import mock

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from modules.payments import PaymentProvider
from signups import services
from signups.models import Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=1, website="")
AUTOMATIC = "automatically and we email you"
BY_HAND = "the club will contact you"


class OnlinePayments(PaymentProvider):
    """Takes payment online, so a freed place is never given away by itself."""

    moves_up_waiting_list = False

    def checkout_url(self, signup, return_url):
        return "https://pay.example/checkout"


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


def get(client, path):
    return client.get(path, **EN).content.decode()


def full_session(**overrides):
    s = make_session(max_people=2, **overrides)
    make_signup(s, adults=1, children=1)
    return s


def confirm_url(signup):
    return reverse("confirm", args=[signup.token])


def manage_url(signup):
    return reverse("manage", args=[signup.token])


def status_of(signup) -> str:
    return Signup.objects.get(pk=signup.pk).status


def test_full_session_page_offers_the_waiting_list(client):
    s = full_session()
    html = get(client, reverse("session_detail", args=[s.public_id]))
    assert "Put your name on the waiting list" in html and AUTOMATIC in html
    # Inside the card, under its heading (Ruling 4432).
    card = html.index('<section class="card" id="signup"')
    assert card < html.index("Put your name on the waiting list") < html.index("<form", card)
    assert 'name="email"' in html and "Join the waiting list" in html
    assert '<h2 id="signup-heading">Waiting list</h2>' in html
    assert "place left" not in html and "places left" not in html
    assert "steppers.js" in html
    assert "data-share" not in html and "Tell others" not in html


def test_open_session_page_keeps_its_heading_and_share_line(client):
    s = make_session(max_people=10)
    html = get(client, reverse("session_detail", args=[s.public_id]))
    assert '<h2 id="signup-heading">Sign up</h2>' in html and "Join the waiting list" not in html
    assert "Tell others" in html and "places left" in html


def test_full_session_page_promises_nothing_the_module_cannot_keep(client, settings):
    settings.PAYMENT_BACKEND = "tests.test_waiting_member_pages.OnlinePayments"
    s = full_session()
    html = get(client, reverse("session_detail", args=[s.public_id]))
    assert BY_HAND in html and AUTOMATIC not in html


def test_full_session_form_posts_a_signup(client):
    s = full_session()
    r = client.post(reverse("session_detail", args=[s.public_id]), FORM, **EN)
    # The party of two would wait: the sent page is told so (Ruling 4422).
    assert r.status_code == 302 and r.url == reverse("signup_sent", args=[s.public_id]) + "?wait=2"
    assert Signup.objects.get(email="anna@example.ch").status == Signup.Status.PENDING


def test_confirmation_link_for_a_party_that_does_not_fit_waits(client):
    s = full_session()
    first = make_signup(s, status=Signup.Status.PENDING, adults=1, children=1)
    second = make_signup(s, status=Signup.Status.PENDING, adults=1, children=0)
    html = get(client, confirm_url(first))
    assert 'data-outcome="waiting"' in html and "You are on the waiting list" in html
    assert "number 1" in html and AUTOMATIC in html
    assert "Change or leave the waiting list" in html and manage_url(first) in html
    assert "Add to calendar" not in html and "1 adult ·\u00a01 child" in html
    assert "number 2" in get(client, confirm_url(second))
    first.refresh_from_db()
    assert first.status == Signup.Status.WAITING and s.headcount() == (1, 1)


def test_second_click_on_the_link_keeps_the_number(client):
    s = full_session()
    su = make_signup(s, status=Signup.Status.PENDING)
    get(client, confirm_url(su))
    assert "number 1" in get(client, confirm_url(su))


def test_party_bigger_than_the_session_is_not_put_on_the_list(client):
    """Its link opens its own page, which says how many places there are (Ruling 5103)."""
    s = make_session(max_people=2)
    su = make_signup(s, status=Signup.Status.PENDING, adults=2, children=1)
    response = client.get(confirm_url(su), **EN)
    assert response.status_code == 302 and response.url == manage_url(su)
    su.refresh_from_db()
    assert su.status == Signup.Status.PENDING


def test_waiting_member_is_confirmed_when_a_place_is_free(client):
    s = make_session(max_people=2)
    su = make_signup(s, status=Signup.Status.WAITING)
    html = get(client, confirm_url(su))
    assert 'data-outcome="confirmed"' in html
    su.refresh_from_db()
    assert su.status == Signup.Status.CONFIRMED and su.waiting_since is None


def test_with_an_online_module_a_free_place_goes_through_checkout(client, settings):
    settings.PAYMENT_BACKEND = "tests.test_waiting_member_pages.OnlinePayments"
    s = make_session(max_people=2)
    waiting = make_signup(s, status=Signup.Status.WAITING)
    r = client.get(confirm_url(waiting), **EN)
    assert r.status_code == 302 and r.url == "https://pay.example/checkout"
    waiting.refresh_from_db()
    assert waiting.status == Signup.Status.WAITING


def test_with_an_online_module_a_full_session_waits_without_checkout(client, settings):
    settings.PAYMENT_BACKEND = "tests.test_waiting_member_pages.OnlinePayments"
    s = full_session()
    su = make_signup(s, status=Signup.Status.PENDING)
    r = client.get(confirm_url(su), **EN)
    html = r.content.decode()
    assert r.status_code == 200 and 'data-outcome="waiting"' in html
    assert BY_HAND in html and AUTOMATIC not in html
    assert BY_HAND in get(client, manage_url(su))


def test_manage_page_of_a_waiting_signup(client):
    s = full_session()
    make_signup(s, status=Signup.Status.WAITING)
    su = make_signup(s, status=Signup.Status.WAITING, adults=1, children=0)
    html = get(client, manage_url(su))
    assert "chip status-waiting" in html and "On the waiting list" in html
    assert "number 2" in html and AUTOMATIC in html
    assert "<h2>Change the numbers</h2>" in html
    assert "<h2>Leave the waiting list</h2>" in html
    assert 'name="action" value="cancel"' in html and "Leave the waiting list</button>" in html
    assert "data-late-warning" not in html
    assert "Add to calendar" not in html and "Deregistered" not in html


def test_leaving_the_waiting_list(client):
    s = full_session()
    su = make_signup(s, status=Signup.Status.WAITING)
    r = client.post(manage_url(su), {"action": "cancel", "confirm": "1"}, **EN)
    assert r.status_code == 302
    su.refresh_from_db()
    assert su.status == Signup.Status.CANCELLED and su.waiting_since is None and not su.late_cancel
    assert "Sign up again" in get(client, manage_url(su))


def test_changing_the_numbers_while_waiting(client):
    s = full_session()
    su = make_signup(s, status=Signup.Status.WAITING, adults=1, children=1)
    client.post(manage_url(su), {"action": "update", "adults": 1, "children": 0}, **EN)
    su.refresh_from_db()
    assert su.status == Signup.Status.WAITING and su.party_size == 1


def test_sign_up_again_when_full_shows_the_waiting_state_and_notice(client):
    s = full_session()
    su = make_signup(s, status=Signup.Status.CANCELLED, confirmed_at=timezone.now())  # had a place
    r = client.post(manage_url(su), {"action": "rejoin"}, **EN)
    assert r.status_code == 302 and r.url == manage_url(su) + "?waiting=1"
    html = get(client, r.url)
    assert "There are not enough places left, so you are on the waiting list." in html
    assert "On the waiting list" in html and "number 1" in html


def test_sign_up_again_with_room_is_confirmed_without_notice(client):
    s = make_session(max_people=5)
    su = make_signup(s, status=Signup.Status.CANCELLED, confirmed_at=timezone.now())  # had a place
    r = client.post(manage_url(su), {"action": "rejoin"}, **EN)
    assert r.url == manage_url(su)
    assert Signup.objects.get(pk=su.pk).status == Signup.Status.CONFIRMED
    assert "waiting list" not in get(client, r.url)


def test_leaving_the_waiting_list_and_signing_up_again_goes_through_the_checkout(client, settings):
    settings.PAYMENT_BACKEND = "tests.test_waiting_member_pages.OnlinePayments"
    s = make_session(max_people=2)
    holder = make_signup(s, adults=1, children=1)
    su = make_signup(s, status=Signup.Status.WAITING, adults=1, children=1)
    client.post(manage_url(su), {"action": "cancel", "confirm": "1"}, **EN)  # "Leave the waiting list"
    services.cancel_signup(Signup.objects.get(pk=holder.pk))  # a place frees; nobody moves up
    r = client.post(manage_url(su), {"action": "rejoin"}, **EN)  # "Sign up again"
    assert r.status_code == 302 and r.url == confirm_url(su)
    assert status_of(su) == Signup.Status.PENDING
    r = client.get(r.url, **EN)
    assert r.status_code == 302 and r.url == "https://pay.example/checkout"
    assert status_of(su) == Signup.Status.PENDING


@pytest.mark.parametrize("full", [False, True])
def test_signing_up_again_without_a_place_before_goes_through_the_link(client, full):
    s = full_session() if full else make_session(max_people=5)
    su = make_signup(s, status=Signup.Status.CANCELLED)  # left before ever having a place
    r = client.post(manage_url(su), {"action": "rejoin"}, **EN)
    assert r.status_code == 302 and r.url == confirm_url(su)
    expected = Signup.Status.WAITING if full else Signup.Status.CONFIRMED
    assert f'data-outcome="{expected}"' in get(client, r.url)
    assert status_of(su) == expected


@pytest.mark.parametrize("backend, expected", [
    ("tests.test_waiting_member_pages.OnlinePayments", Signup.Status.WAITING),
    ("modules.payments.PayOnArrival", Signup.Status.CONFIRMED),
])
def test_a_place_freed_while_the_link_opens_is_not_given_unpaid(
    client, settings, backend, expected
):
    settings.PAYMENT_BACKEND = backend
    s = make_session(max_people=2)
    holder = make_signup(s, adults=1, children=1)
    su = make_signup(s, status=Signup.Status.PENDING, adults=1, children=1)
    real_fits_now = services.fits_now

    def place_frees_right_after(signup):
        fits = real_fits_now(signup)  # full: so no checkout
        services.cancel_signup(Signup.objects.get(pk=holder.pk))  # commits meanwhile
        return fits

    with mock.patch.object(services, "fits_now", place_frees_right_after):
        html = get(client, confirm_url(su))
    assert status_of(su) == expected
    assert f'data-outcome="{expected}"' in html


def test_waiting_notice_needs_a_waiting_signup(client):
    su = make_signup(make_session(max_people=5))
    html = get(client, manage_url(su) + "?waiting=1")
    assert "so you are on the waiting list" not in html


def test_started_session_says_no_place_became_free(client):
    s = make_session(
        max_people=2,
        starts_at=timezone.now() - timedelta(minutes=5),
        ends_at=timezone.now() + timedelta(hours=1),
    )
    su = make_signup(s, status=Signup.Status.WAITING)
    html = get(client, manage_url(su))
    assert "The session has started. No place became free for you." in html
    assert "can no longer be changed" not in html
    other = make_signup(s)
    assert "The session has started, so the sign-up can no longer be changed." in get(
        client, manage_url(other)
    )


def test_home_chip_of_a_full_session(client):
    full_session()
    html = get(client, "/")
    assert "Full, waiting list open" in html


def test_new_sections_have_real_headings(client):
    s = full_session()
    su = make_signup(s, status=Signup.Status.WAITING)
    assert "<h2" in get(client, reverse("session_detail", args=[s.public_id]))
    manage = get(client, manage_url(su))
    assert manage.count("<h2>") == 2
