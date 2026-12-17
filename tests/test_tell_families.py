"""Round 45: tell families with care (Rulings 658-670, as §6's Rulings 701-716 refine them)."""
import datetime as dt
import importlib
from datetime import timedelta
from io import StringIO
from unittest import mock

import pytest
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from signups import messages, services
from signups.admin import COPIED_FIELDS
from signups.models import Session, Signup
from tests.factories import make_session, make_signup
from tests.test_email_html import GOLDEN, fixed_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}

CONFIRMED = Signup.Status.CONFIRMED
WAITING = Signup.Status.WAITING
PENDING = Signup.Status.PENDING
CANCELLED = Signup.Status.CANCELLED


@pytest.fixture
def english(settings):
    settings.LANGUAGE_CODE = "en"
    settings.TIME_ZONE = "Europe/Zurich"
    settings.SITE_URL = "https://club.example"
    settings.CLUB_NAME = "Family Club"
    return settings


def recipients():
    return [m.to for m in mail.outbox]


# --- task 1: who is told (Rulings 658, 715) ---------------------------------------------

def test_attending_is_the_confirmed_and_waiting_signups_in_signup_order():
    s = make_session(max_people=2)
    anna = make_signup(s, name="Anna", adults=1, children=1)
    make_signup(s, name="Pending Pete", status=PENDING)
    waiting = make_signup(s, name="Waiting Wim", status=WAITING)
    make_signup(s, name="Gone Gina", status=CANCELLED, cancelled_at=timezone.now())
    by_hand = make_signup(s, name="Lina Roth", email="", manual=True)
    make_signup(make_session(), name="Other session")
    assert list(services.attending(s)) == [anna, waiting, by_hand]


@pytest.mark.parametrize("send", [services.session_changed, services.cancel_session])
def test_the_emails_go_to_exactly_the_attending_families_with_an_address(send):
    s = make_session(max_people=2)
    make_signup(s, adults=1, children=1)
    make_signup(s, status=WAITING)
    make_signup(s, status=PENDING)
    make_signup(s, status=CANCELLED, cancelled_at=timezone.now())
    make_signup(s, email="", manual=True)
    expected = [[signup.email] for signup in services.attending(s) if signup.email]
    assert len(expected) == 2
    assert send(s) == 0
    assert recipients() == expected


# --- task 1: when a session can still be called off (Ruling 702) ------------------------

def test_a_session_has_taken_place_once_it_has_ended():
    s = make_session()
    assert not s.has_taken_place()
    assert not s.has_taken_place(now=s.starts_at)
    assert not s.has_taken_place(now=s.starts_at + timedelta(minutes=5))  # a snow day, noticed late
    assert s.has_taken_place(now=s.ends_at)
    assert s.has_taken_place(now=s.ends_at + timedelta(seconds=1))


# --- task 1: the reason and the guarded update (Rulings 661, 703, 705) -----------------

def test_the_reason_field_is_not_editable_and_never_copied():
    from django.utils import translation

    field = Session._meta.get_field("cancel_reason")
    assert not field.editable and field.blank and field.max_length == 300
    with translation.override("en"):  # on its own too, not only after a test that set English (Ruling 884)
        assert str(field.verbose_name) == "reason for calling off"
    assert "cancel_reason" not in COPIED_FIELDS


def test_the_migration_is_0014_and_complete():
    migration = importlib.import_module("signups.migrations.0014_session_cancel_reason").Migration
    assert migration.dependencies == [("signups", "0013_session_spotlight")]
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


def test_the_reason_is_stored_tidied_before_any_email_is_built(monkeypatch):
    s = make_session()
    make_signup(s)
    make_signup(s)
    seen = []
    real = messages.build_message

    def build(kind, signup, **kwargs):
        stored = Session.objects.values("cancelled_at", "cancel_reason").get(pk=s.pk)
        seen.append((stored["cancelled_at"] is not None, stored["cancel_reason"], signup.session.cancel_reason))
        return real(kind, signup, **kwargs)

    monkeypatch.setattr(messages, "build_message", build)
    assert services.cancel_session(s, reason="  Because of\n the   snow. \t") == 0
    assert seen == [(True, "Because of the snow.", "Because of the snow.")] * 2
    s.refresh_from_db()
    assert s.is_cancelled and s.cancel_reason == "Because of the snow."
    assert all("Because of the snow." in m.body for m in mail.outbox)


def test_without_a_reason_the_reason_stays_empty():
    s = make_session()
    services.cancel_session(s)
    s.refresh_from_db()
    assert s.is_cancelled and s.cancel_reason == ""


def test_two_requests_calling_off_the_same_session_send_one_round_of_emails():
    s = make_session()
    make_signup(s)
    make_signup(s, status=WAITING)
    first, second = Session.objects.get(pk=s.pk), Session.objects.get(pk=s.pk)
    assert services.cancel_session(first, reason="Snow") == 0
    assert services.cancel_session(second, reason="Rain") == 0
    assert len(mail.outbox) == 2
    s.refresh_from_db()
    assert s.cancel_reason == "Snow"
    # The request that came second changed nothing, so its copy stays as it was: its
    # view can tell that another request called the session off.
    assert first.is_cancelled and not second.is_cancelled


def test_calling_off_still_returns_the_failed_sends_and_clears_the_marks():
    s = make_session()
    make_signup(s, late_cancel=True, no_show=True)
    make_signup(s, status=WAITING)
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        assert services.cancel_session(s, reason="Snow") == 2
    assert not s.signups.filter(late_cancel=True).exists()
    assert not s.signups.filter(no_show=True).exists()


# --- task 1: the reason in the email (Rulings 662, 704) ---------------------------------

REASON = "No forest afternoon: snow & <ice>."


def cancelled_signup(reason=""):
    signup = fixed_signup()
    Session.objects.filter(pk=signup.session_id).update(
        cancelled_at=dt.datetime.now(dt.UTC), cancel_reason=reason
    )
    signup.refresh_from_db()
    return signup


def test_the_text_email_has_the_reason_as_typed_before_you_need_do_nothing(english):
    message = messages.build_message(messages.SESSION_CANCELLED, cancelled_signup(REASON))
    subject, body = GOLDEN[messages.SESSION_CANCELLED]
    assert message.subject == subject
    assert message.body == body.replace(
        "\nYou do not need to do anything.\n", f"\n{REASON}\n\nYou do not need to do anything.\n"
    )
    assert REASON in message.body  # as typed: the text part is not escaped


def test_the_html_email_has_the_reason_as_one_escaped_paragraph(english):
    without = messages.build_message(messages.SESSION_CANCELLED, cancelled_signup()).html
    Session.objects.all().delete()
    html = messages.build_message(messages.SESSION_CANCELLED, cancelled_signup(REASON)).html
    paragraph = '<p style="margin:0 0 16px;">No forest afternoon: snow &amp; &lt;ice&gt;.</p>\n'
    assert html.count(paragraph) == 1 and "<ice>" not in html
    assert html.index("Unfortunately this session will not take place:") < html.index(paragraph)
    assert html.index(paragraph) < html.index("You do not need to do anything.")
    assert html.replace(paragraph, "") == without


def test_without_a_reason_the_cancelled_email_is_byte_for_byte_as_before(english):
    message = messages.build_message(messages.SESSION_CANCELLED, cancelled_signup())
    assert (message.subject, message.body) == GOLDEN[messages.SESSION_CANCELLED]
    # The HTML: test_heading_font's and test_reach_the_club's hashes pin it.


# --- task 2: helpers ----------------------------------------------------------------------

from html import unescape  # noqa: E402
import re  # noqa: E402

from django.contrib.auth.models import Permission, User  # noqa: E402
from django.contrib.messages import get_messages  # noqa: E402
from django.urls import reverse  # noqa: E402

CHANGELIST = "admin:signups_session_changelist"


def cancel_url(session):
    return reverse("admin:signups_session_cancel", args=[session.pk])


def change_url(session):
    return reverse("admin:signups_session_change", args=[session.pk])


def staff(client, *codenames):
    user = User.objects.create_user("organiser", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    client.force_login(user)
    return client


def messages_of(response):
    return [(m.level_tag, str(m)) for m in get_messages(response.wsgi_request)]


def texts_of(response):
    return [text for _level, text in messages_of(response)]


def main(response) -> str:
    html = response.content.decode()
    return html[html.index('<div id="content"'):html.index('<footer id="footer"')]


def a_session_with_families(**overrides):
    """Two families with an address (one waiting), two without, one unconfirmed, one gone."""
    s = make_session(title="Forest afternoon", max_people=2, **overrides)
    make_signup(s, name="Anna", email="anna@example.ch", adults=1, children=1)
    make_signup(s, name="Lina Roth", email="", manual=True)
    make_signup(s, name="Wim", email="wim@example.ch", status=WAITING)
    make_signup(s, name="Marco Keller", email="", manual=True, status=WAITING)
    make_signup(s, name="Pete", email="pete@example.ch", status=PENDING)
    make_signup(s, name="Gina", email="gina@example.ch", status=CANCELLED, cancelled_at=timezone.now())
    return s


# --- task 2: the cancel page, asking (Rulings 659, 702, 714, 716) ------------------------

def test_the_page_says_who_hears_and_who_must_be_told(admin_client):
    s = a_session_with_families()
    response = admin_client.get(cancel_url(s), **EN)
    assert response.status_code == 200
    page = main(response)
    assert "<h1>Call off</h1>" in page and "<h2>Forest afternoon</h2>" in page
    start, end = timezone.localtime(s.starts_at), timezone.localtime(s.ends_at)
    from django.utils.formats import date_format

    when = f'{date_format(start, "l")}, {date_format(start, "DATE_FORMAT")}, {start:%H:%M}–{end:%H:%M}'
    assert f"<p>{when}</p>" in page  # as the attendance list writes it
    assert "<p>2 families get an email.</p>" in page
    assert "<p>No email address – please tell them yourself:</p>" in page
    assert re.search(r"<ul class=\"cancel-without\">\s*<li>Lina Roth</li>\s*<li>Marco Keller</li>\s*</ul>", page)
    assert 'value="Yes, call off and tell 2 families"' in page
    assert f'<a href="{change_url(s)}" class="button cancel-link">Cancel</a>' in page
    assert "Pete" not in page and "Gina" not in page and mail.outbox == []
    assert not Session.objects.get(pk=s.pk).is_cancelled


def test_the_page_counts_one_family_and_nobody(admin_client):
    one = make_session()
    make_signup(one, name="Anna")
    page = main(admin_client.get(cancel_url(one), **EN))
    assert "<p>1 family gets an email.</p>" in page and 'value="Yes, call off and tell 1 family"' in page
    assert "please tell them yourself" not in page
    nobody = make_session()
    make_signup(nobody, status=PENDING)
    page = main(admin_client.get(cancel_url(nobody), **EN))
    assert "<p>Nobody is signed up. No email is sent.</p>" in page
    assert "get an email" not in page and 'value="Yes, call off"' in page


def test_families_without_any_address_get_no_email_and_the_plain_button(admin_client):
    s = make_session()
    make_signup(s, name="Lina Roth", email="", manual=True)
    page = main(admin_client.get(cancel_url(s), **EN))
    assert "<p>0 families get an email.</p>" in page and "<li>Lina Roth</li>" in page
    assert 'value="Yes, call off"' in page


def test_the_page_lists_every_name_without_an_address(admin_client):
    s = make_session()
    for n in range(25):
        make_signup(s, name=f"Family {n:02d}", email="", manual=True)
    page = main(admin_client.get(cancel_url(s), **EN))
    assert all(f"<li>Family {n:02d}</li>" in page for n in range(25)) and "more" not in page


def test_the_page_has_the_reason_box_labelled_with_its_help(admin_client):
    page = main(admin_client.get(cancel_url(make_session()), **EN))
    assert '<label for="id_reason">Reason (optional)</label>' in page
    box = re.search(r"<textarea [^>]*>", page).group(0)
    assert 'name="reason"' in box and 'rows="3"' in box and 'maxlength="300"' in box
    assert 'aria-describedby="id_reason_helptext"' in box
    assert '<div class="help" id="id_reason_helptext">' in page
    assert "Appears in the email and on the session’s page" in unescape(page)


def test_the_breadcrumb_names_the_session_by_its_title(admin_client):
    s = make_session(title="Forest <b>afternoon</b>")
    html = admin_client.get(cancel_url(s), **EN).content.decode()
    crumbs = html[html.index('<div class="breadcrumbs">'):]
    crumbs = crumbs[:crumbs.index("</div>")]
    assert f'<a href="{change_url(s)}">Forest &lt;b&gt;afternoon&lt;/b&gt;</a>' in crumbs
    assert crumbs.rstrip().endswith("&rsaquo; Call off")
    assert crumbs.index(reverse(CHANGELIST)) < crumbs.index(change_url(s))


def test_the_buttons_are_large_enough_and_pressed_once(admin_client):
    html = admin_client.get(cancel_url(make_session()), **EN).content.decode()
    [style] = [css for css in re.findall(r"<style>(.*?)</style>", html, re.S) if ".cancel-actions" in css]
    rule = re.search(r'\.cancel-page \.cancel-actions input\[type="submit"\], '
                     r"\.cancel-page \.cancel-actions \.cancel-link \{([^}]*)\}", style).group(1)
    assert "min-block-size: 44px;" in rule and "height: auto;" in rule
    [script] = [js for js in re.findall(r"<script>(.*?)</script>", html, re.S) if "cancel-form" in js]
    assert '"submit"' in script and ".disabled = " in script and "preventDefault" in script
    assert "setTimeout" in script and "pageshow" in script


def test_a_session_under_way_can_still_be_called_off(admin_client):
    s = make_session(starts_at=timezone.now() - timedelta(minutes=5))
    assert admin_client.get(cancel_url(s), **EN).status_code == 200


@pytest.mark.parametrize("state, words", [
    ("cancelled", "This session is already called off."),
    ("over", "This session has already taken place."),
])
@pytest.mark.parametrize("method", ["get", "post"])
def test_a_session_called_off_or_over_goes_back_to_its_page(admin_client, state, words, method):
    now = timezone.now()
    if state == "cancelled":
        s = make_session(cancelled_at=now - timedelta(hours=1))
    else:
        s = make_session(starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1))
    make_signup(s)
    response = getattr(admin_client, method)(cancel_url(s), {"reason": "x"} if method == "post" else {}, **EN)
    assert response.status_code == 302 and response["Location"] == change_url(s)
    assert messages_of(response) == [("info", words)]
    s.refresh_from_db()
    assert s.cancel_reason == "" and mail.outbox == []
    assert (s.is_cancelled) == (state == "cancelled")


def test_get_and_head_never_call_off(admin_client):
    s = a_session_with_families()
    for method in ("get", "head"):
        assert getattr(admin_client, method)(cancel_url(s), {"reason": "Snow"}, **EN).status_code == 200
    assert not Session.objects.get(pk=s.pk).is_cancelled and mail.outbox == []


def test_an_unknown_session_is_a_404(admin_client):
    assert admin_client.get(reverse("admin:signups_session_cancel", args=[999999]), **EN).status_code == 404


def test_the_page_needs_the_change_permission(client):
    s = a_session_with_families()
    viewer = staff(client, "view_session")
    assert viewer.get(cancel_url(s), **EN).status_code == 403
    assert viewer.post(cancel_url(s), {"reason": "Snow"}, **EN).status_code == 403
    assert not Session.objects.get(pk=s.pk).is_cancelled and mail.outbox == []


def test_change_permission_alone_is_enough(client):
    s = a_session_with_families()
    organiser = staff(client, "change_session")
    assert organiser.get(cancel_url(s), **EN).status_code == 200
    assert organiser.post(cancel_url(s), {"reason": "Snow"}, **EN).status_code == 302
    assert Session.objects.get(pk=s.pk).is_cancelled


# --- task 2: the cancel page, calling off and the report (Rulings 663, 703, 714) ---------

def test_yes_calls_off_with_the_reason_and_reports(admin_client):
    s = a_session_with_families()
    response = admin_client.post(cancel_url(s), {"reason": "  Because of\r\n the <snow>  "}, **EN)
    assert response.status_code == 302 and response["Location"] == change_url(s)
    s.refresh_from_db()
    assert s.is_cancelled and s.cancel_reason == "Because of the <snow>"
    assert recipients() == [["anna@example.ch"], ["wim@example.ch"]]
    for message in mail.outbox:
        assert "Because of the <snow>" in message.body
        html = message.alternatives[0][0]
        assert "Because of the &lt;snow&gt;" in html and "<snow>" not in html
    assert messages_of(response) == [
        ("success", "Called off. 2 families were told by email."),
        ("warning", "No email address, please tell them yourself: Lina Roth, Marco Keller."),
    ]


def test_the_report_for_one_family(admin_client):
    one = make_session()
    make_signup(one)
    assert texts_of(admin_client.post(cancel_url(one), {"reason": ""}, **EN)) == [
        "Called off. 1 family was told by email."
    ]


def test_the_report_for_nobody(admin_client):
    nobody = make_session()
    make_signup(nobody, status=PENDING)
    assert texts_of(admin_client.post(cancel_url(nobody), {"reason": ""}, **EN)) == ["Called off."]
    assert Session.objects.get(pk=nobody.pk).is_cancelled and mail.outbox == []


def test_failed_sends_are_counted_apart_and_not_named(admin_client):
    s = a_session_with_families()
    with mock.patch("modules.notifications.send_mail", side_effect=[1, OSError("down")]):
        response = admin_client.post(cancel_url(s), {"reason": ""}, **EN)
    assert texts_of(response) == [
        "Called off. 1 family was told by email.",
        "No email address, please tell them yourself: Lina Roth, Marco Keller.",
        "1 email could not be sent. Please tell that person yourself.",
    ]


def test_the_report_caps_the_names_as_the_note_does(admin_client):
    s = make_session()
    for n in range(22):
        make_signup(s, name=f"Family {n:02d}", email="", manual=True)
    [_called_off, names] = texts_of(admin_client.post(cancel_url(s), {"reason": ""}, **EN))
    assert names.endswith("Family 18, Family 19 and 2 more.")


def test_a_reason_that_is_too_long_shows_an_error_and_calls_nothing_off(admin_client):
    s = a_session_with_families()
    response = admin_client.post(cancel_url(s), {"reason": "x" * 301}, **EN)
    assert response.status_code == 200
    page = main(response)
    assert "Ensure this value has at most 300 characters (it has 301)." in page
    assert 'aria-invalid="true"' in page
    assert not Session.objects.get(pk=s.pk).is_cancelled and mail.outbox == []


def test_spaces_are_tidied_before_the_length_is_checked(admin_client):
    s = make_session()
    reason = "  " + "snowy \r\n" * 50  # 400 characters typed, 299 once tidied
    assert len(reason) > 300 and len(services.normalise_reason(reason)) == 299
    assert admin_client.post(cancel_url(s), {"reason": reason}, **EN).status_code == 302
    s.refresh_from_db()
    assert s.cancel_reason == " ".join(["snowy"] * 50)


def test_another_request_calling_off_first_is_said_and_sends_nothing(admin_client, monkeypatch):
    s = a_session_with_families()
    real = services.cancel_session

    def first_one_wins(session, now=None, *, reason=""):
        real(Session.objects.get(pk=session.pk), reason="The other request")
        mail.outbox.clear()
        return real(session, now, reason=reason)

    monkeypatch.setattr(services, "cancel_session", first_one_wins)
    response = admin_client.post(cancel_url(s), {"reason": "Mine"}, **EN)
    assert response["Location"] == change_url(s)
    assert messages_of(response) == [("info", "This session is already called off.")]
    assert mail.outbox == [] and Session.objects.get(pk=s.pk).cancel_reason == "The other request"


# --- task 2: the button on the session page (Rulings 660, 701, 709) ----------------------

def object_tools(response) -> str:
    html = response.content.decode()
    tools = html[html.index('<ul class="object-tools">'):]
    return tools[:tools.index("</ul>")]


def call_off_link(session):
    return f'<a class="cancel-session" href="{cancel_url(session)}">Call off session …</a>'


def test_the_session_page_offers_calling_off_last_in_red(admin_client):
    s = make_session()
    response = admin_client.get(change_url(s), **EN)
    tools = object_tools(response)
    assert f"<li>{call_off_link(s)}</li>" in tools
    assert tools.index("History") < tools.index("Call off session")
    html = response.content.decode()
    assert (".object-tools a.cancel-session:link, .object-tools a.cancel-session:visited "
            "{ background: var(--delete-button-bg); }") in html
    assert (".object-tools a.cancel-session:focus, .object-tools a.cancel-session:hover "
            "{ background: var(--delete-button-hover-bg); }") in html


def test_a_session_under_way_offers_it_too(admin_client):
    s = make_session(starts_at=timezone.now() - timedelta(minutes=5))
    assert call_off_link(s) in admin_client.get(change_url(s), **EN).content.decode()


def test_no_button_once_called_off_or_over_or_without_the_permission(admin_client, client):
    now = timezone.now()
    cancelled = make_session(cancelled_at=now)
    over = make_session(starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1))
    for s in (cancelled, over):
        assert "Call off session" not in admin_client.get(change_url(s), **EN).content.decode()
    assert "Call off session" not in admin_client.get(reverse("admin:signups_session_add"), **EN).content.decode()
    upcoming = make_session()
    viewer = staff(client, "view_session")
    assert "Call off session" not in viewer.get(change_url(upcoming), **EN).content.decode()


# --- task 2: the reason, read-only on the session page (Rulings 661, 705) -----------------

def test_the_reason_shows_read_only_once_called_off(admin_client):
    s = make_session(cancelled_at=timezone.now(), cancel_reason="Snow & <ice>")
    page = main(admin_client.get(change_url(s), **EN))
    assert "Reason: " in page and "Snow &amp; &lt;ice&gt;" in page  # in the card (Ruling 932)
    assert 'name="cancel_reason"' not in page
    assert page.index("Called off on") < page.index("Reason: ")


def test_an_empty_reason_shows_as_empty_and_none_before_calling_off(admin_client):
    called_off = make_session(cancelled_at=timezone.now())
    assert "Called off on" in main(admin_client.get(change_url(called_off), **EN))
    upcoming = make_session()
    assert "Called off on" not in main(admin_client.get(change_url(upcoming), **EN))


def test_a_save_never_changes_the_reason(admin_client):
    from tests.test_admin import session_post

    s = make_session(cancelled_at=timezone.now(), cancel_reason="Snow")
    response = admin_client.post(change_url(s), session_post(s, description="new", cancel_reason="Rain"))
    assert response.status_code == 302
    s.refresh_from_db()
    assert s.description == "new" and s.cancel_reason == "Snow"


# --- task 2: the list action asks too (Rulings 664, 701, 713) ------------------------------

def action(client, sessions, **extra):
    data = {"action": "cancel_sessions", "_selected_action": [s.pk for s in sessions], **extra}
    return client.post(reverse(CHANGELIST), data, **EN)


def test_a_view_only_user_is_not_offered_the_action_and_cannot_post_it(client):
    s = a_session_with_families()
    viewer = staff(client, "view_session")
    html = viewer.get(reverse(CHANGELIST), **EN).content.decode()
    assert "cancel_sessions" not in html
    action(viewer, [s], post="yes", reason="Snow")
    action(viewer, [s], index=0)
    assert not Session.objects.get(pk=s.pk).is_cancelled and mail.outbox == []


def test_the_first_post_asks_and_calls_nothing_off(admin_client):
    now = timezone.now()
    first = a_session_with_families()
    second = make_session(title="Craft morning", starts_at=now + timedelta(days=3))
    make_signup(second, name="Anna", email="anna@example.ch")
    done = make_session(title="Old one", cancelled_at=now)
    over = make_session(title="Last week", starts_at=now - timedelta(days=7), ends_at=now - timedelta(days=7) + timedelta(hours=2))
    response = action(admin_client, [first, second, done, over])
    assert response.status_code == 200 and mail.outbox == []
    assert not Session.objects.filter(pk__in=[first.pk, second.pk], cancelled_at__isnull=False).exists()
    page = main(response)
    assert "<h1>Call off</h1>" in page
    # In date order, each with its count and the names without an address.
    assert page.index("<h2>Craft morning</h2>") < page.index("<h2>Forest afternoon</h2>")
    assert page.count("<p>1 family gets an email.</p>") == 1 and page.count("<p>2 families get an email.</p>") == 1
    assert "<li>Lina Roth</li>" in page and "<li>Marco Keller</li>" in page
    # A family in two sessions counts twice (Ruling 713).
    assert 'value="Yes, call off and tell 3 families"' in page
    not_changed = page[page.index("<p>Not changed:</p>"):]
    assert "Old one" in not_changed and "Last week" in not_changed
    assert "<h2>Old one</h2>" not in page and "<h2>Last week</h2>" not in page
    # It posts back to the changelist exactly as Django's delete-selected does.
    form = page[page.index('<form method="post" class="cancel-form"'):]
    form = form[:form.index("</form>")]
    assert "action=" not in form.split(">", 1)[0]
    assert "csrfmiddlewaretoken" in form
    assert sorted(re.findall(r'name="_selected_action" value="(\d+)"', form)) == sorted([str(first.pk), str(second.pk)])
    assert form.count('name="action"') == 1 and '<input type="hidden" name="action" value="cancel_sessions">' in form
    assert '<input type="hidden" name="post" value="yes">' in form and 'name="index"' not in form
    assert 'name="reason"' in form
    assert f'<a href="{reverse(CHANGELIST)}" class="button cancel-link">Cancel</a>' in page


def test_the_breadcrumb_of_the_several_sessions_page(admin_client):
    html = action(admin_client, [make_session(), make_session()]).content.decode()
    crumbs = html[html.index('<div class="breadcrumbs">'):]
    crumbs = crumbs[:crumbs.index("</div>")]
    assert reverse(CHANGELIST) in crumbs and crumbs.rstrip().endswith("&rsaquo; Call off")
    assert "/change/" not in crumbs


def test_yes_calls_off_what_still_can_be_and_reports_once(admin_client):
    now = timezone.now()
    first = a_session_with_families()
    second = make_session(title="Craft morning")
    make_signup(second, email="anna@example.ch")
    third = make_session(title="Called off meanwhile")
    make_signup(third, email="third@example.ch")
    Session.objects.filter(pk=third.pk).update(cancelled_at=now, cancel_reason="Earlier")
    response = action(admin_client, [first, second, third], post="yes", reason=" Snow  everywhere ")
    assert response.status_code == 302
    assert Session.objects.get(pk=first.pk).cancel_reason == "Snow everywhere"
    assert Session.objects.get(pk=second.pk).cancel_reason == "Snow everywhere"
    assert Session.objects.get(pk=third.pk).cancel_reason == "Earlier"
    assert sorted(recipients()) == [["anna@example.ch"], ["anna@example.ch"], ["wim@example.ch"]]
    assert all("Snow everywhere" in m.body for m in mail.outbox)
    assert messages_of(response) == [
        ("success", "2 sessions called off. 3 families were told by email."),
        ("warning", "No email address, please tell them yourself: Lina Roth, Marco Keller."),
    ]


def test_one_session_and_nobody_to_tell(admin_client):
    s = make_session()
    assert texts_of(action(admin_client, [s], post="yes", reason="")) == ["1 session called off."]


def test_a_reason_too_long_on_the_list_page_asks_again(admin_client):
    s = make_session()
    response = action(admin_client, [s], post="yes", reason="x" * 301)
    assert response.status_code == 200 and "at most 300 characters" in main(response)
    assert not Session.objects.get(pk=s.pk).is_cancelled


@pytest.mark.parametrize("post", [{}, {"post": "yes"}])
def test_nothing_that_can_be_called_off_gives_the_message_and_no_page(admin_client, post):
    now = timezone.now()
    done = make_session(cancelled_at=now)
    over = make_session(starts_at=now - timedelta(days=2), ends_at=now - timedelta(days=2) + timedelta(hours=1))
    response = action(admin_client, [done, over], **post)
    assert response.status_code == 302
    assert messages_of(response) == [("warning", "None of the selected sessions can be called off.")]
    assert mail.outbox == []


# --- task 3: the reason where families see it (Rulings 662, 706) ----------------------------

from html.parser import HTMLParser  # noqa: E402



def detail(client, session) -> str:
    return client.get(reverse("session_detail", args=[session.public_id]), **EN).content.decode()


def manage(client, signup) -> str:
    return client.get(reverse("manage", args=[signup.token]), **EN).content.decode()


def notice_of(html) -> str:
    """The cancelled notice, from its <div> to the </div> that closes it."""
    start = html.index('<div class="notice notice-bad">')
    depth, at = 0, start
    for tag in re.finditer(r"<(/?)div\b[^>]*>", html[start:]):
        depth += -1 if tag.group(1) else 1
        if depth == 0:
            at = start + tag.end()
            break
    return html[start:at]


class NoParagraphInParagraph(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open_p, self.nested = 0, False

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.nested |= self.open_p > 0
            self.open_p += 1

    def handle_endtag(self, tag):
        if tag == "p":
            self.open_p -= 1


def called_off(reason=""):
    s = make_session(title="Forest afternoon", cancelled_at=timezone.now(), cancel_reason=reason)
    return s, make_signup(s, name="Anna")


@pytest.mark.parametrize("page", ["detail", "manage"])
def test_the_reason_stands_in_the_cancelled_notice_after_its_sentence(client, page):
    s, signup = called_off("Snow & <ice> on the paths.")
    html = detail(client, s) if page == "detail" else manage(client, signup)
    notice = notice_of(html)
    assert re.fullmatch(
        r'<div class="notice notice-bad"><svg .*?</svg><div class="status">'
        r"<p>This session has been cancelled\.</p>"
        r'<p class="cancel-reason">Snow &amp; &lt;ice&gt; on the paths\.</p></div></div>',
        notice, re.S,
    ), notice
    assert html.count("cancel-reason") == 1 and "<ice>" not in html
    parser = NoParagraphInParagraph()
    parser.feed(notice)
    assert not parser.nested


@pytest.mark.parametrize("page", ["detail", "manage"])
def test_without_a_reason_the_notice_reads_as_before(client, page):
    s, signup = called_off()
    html = detail(client, s) if page == "detail" else manage(client, signup)
    assert re.fullmatch(
        r'<div class="notice notice-bad"><svg .*?</svg><div class="status">'
        r"<p>This session has been cancelled\.</p></div></div>",
        notice_of(html), re.S,
    )
    assert "cancel-reason" not in html and html.count("This session has been cancelled.") == 1


def test_the_session_page_shows_the_notice_once_under_the_heading(client):
    s, _signup = called_off("Snow.")
    html = detail(client, s)
    assert html.index("</h1>") < html.index('<div class="notice notice-bad">') < html.index('class="facts"')


def test_the_manage_page_keeps_the_notice_after_the_card(client):
    s, signup = called_off("Snow.")
    html = manage(client, signup)
    assert html.index('<div class="card">') < html.index('<div class="notice notice-bad">')
    # The card's own status block stays the first `status` on the page.
    assert html.index('<div class="status">') < html.index('<div class="notice notice-bad">')


def test_the_door_poster_carries_the_reason(admin_client):
    # Ruling 706 left the reason off the door notice; Ruling 2902 (round 74) puts it under the
    # notice's sentence, as every page that says «called off» does (Ruling 2950m).
    s, _signup = called_off("Snow on the paths.")
    html = admin_client.get(reverse("admin:signups_session_poster", args=[s.pk]), **EN).content.decode()
    assert '<p class="reason">Snow on the paths.</p>' in html


# --- task 4: the change note (Rulings 665-668, 707-712) ------------------------------------

from pathlib import Path  # noqa: E402

from django.contrib.admin.models import LogEntry  # noqa: E402

from tests.test_admin import session_post  # noqa: E402

SCRIPT = Path(__file__).resolve().parent.parent / "signups/static/signups/admin-change-note.js"
SCRIPT_TAG = '<script src="/static/signups/admin-change-note.js" defer></script>'
CORRECTION = "on"


def save(client, session, **changes):
    return client.post(change_url(session), session_post(session, **changes), **EN)


def note_of(html) -> str:
    start = html.index('<div role="status" class="change-note-region">')
    return html[start:html.index("<!-- end of the change note -->", start)]


def input_value(html, name) -> str:
    tag = re.search(rf'<input [^>]*name="{name}"[^>]*>', html).group(0)
    return unescape(re.search(r'value="([^"]*)"', tag).group(1))


def test_unticked_a_new_place_emails_as_today_then_reports_after_djangos_message(admin_client):
    s = a_session_with_families(place="Hall A")
    make_signup(s, name="Late Lou", status=CANCELLED, cancelled_at=timezone.now(), late_cancel=True)
    response = save(admin_client, s, place="Hall B", max_people=2)
    assert response.status_code == 302
    assert recipients() == [["anna@example.ch"], ["wim@example.ch"]]
    assert all("Hall B" in m.body for m in mail.outbox)
    assert not Signup.objects.filter(late_cancel=True).exists()
    found = messages_of(response)
    assert found[0][0] == "success" and "was changed successfully" in found[0][1]
    assert found[1:] == [
        ("success", "The new time or place was sent to 2 families by email."),
        ("warning", "No email address, please tell them yourself: Lina Roth, Marco Keller."),
    ]


def test_one_family_told_and_failed_sends_follow_djangos_message(admin_client):
    s = make_session(place="Hall A")
    make_signup(s, name="Anna")
    make_signup(s, name="Bea")
    with mock.patch("modules.notifications.send_mail", side_effect=[1, OSError("down")]):
        response = save(admin_client, s, place="Hall B")
    found = texts_of(response)
    assert "was changed successfully" in found[0]
    assert found[1:] == [
        "The new time or place was sent to 1 family by email.",
        "1 email could not be sent. Please tell that person yourself.",
    ]


def test_ticked_nobody_is_told_the_marks_stay_and_moving_up_and_reminders_run(admin_client, english):
    s = make_session(place="Hall A", max_people=2)
    anna = make_signup(s, name="Anna", email="anna@example.ch", adults=1, children=1,
                       reminded_at=timezone.now())
    make_signup(s, name="Lou", status=CANCELLED, cancelled_at=timezone.now(), late_cancel=True)
    wim = make_signup(s, name="Wim", email="wim@example.ch", status=WAITING, adults=1, children=0)
    later = s.starts_at + timedelta(hours=1)
    response = save(admin_client, s, place="Hall B", max_people=3, just_a_correction=CORRECTION,
                    starts_at_0=timezone.localtime(later).date(), starts_at_1=timezone.localtime(later).time(),
                    ends_at_0=timezone.localtime(later + timedelta(hours=2)).date(),
                    ends_at_1=timezone.localtime(later + timedelta(hours=2)).time())
    assert response.status_code == 302
    s.refresh_from_db()
    assert s.place == "Hall B" and s.starts_at == later
    # Only Wim's moved-up email: no change email to anyone.
    assert recipients() == [["wim@example.ch"]] and "Hall A" not in mail.outbox[0].subject
    assert mail.outbox[0].subject.startswith("You have a place")
    assert Signup.objects.get(name="Lou").late_cancel
    assert Signup.objects.get(pk=wim.pk).status == CONFIRMED
    # The reminder follows the new time, exactly as today.
    assert Signup.objects.get(pk=anna.pk).reminded_at is None
    found = messages_of(response)
    assert found[0] == ("info", "Moved up from the waiting list: Wim.")  # where it was
    assert found[1][0] == "success" and "was changed successfully" in found[1][1]
    assert found[2:] == [("info", "The families were not told (only a correction).")]


def test_the_box_is_ignored_without_a_change_of_time_or_place(admin_client):
    s = a_session_with_families()
    response = save(admin_client, s, description="Bring boots.", max_people=2, just_a_correction=CORRECTION)
    assert response.status_code == 302 and mail.outbox == []
    found = texts_of(response)
    assert len(found) == 1 and "was changed successfully" in found[0]


def test_the_box_is_ignored_once_called_off(admin_client):
    s = a_session_with_families(place="Hall A", cancelled_at=timezone.now())
    response = save(admin_client, s, place="Hall B", max_people=2, just_a_correction=CORRECTION)
    assert response.status_code == 302 and mail.outbox == []
    assert len(texts_of(response)) == 1


def test_the_box_never_reaches_the_history(admin_client):
    s = make_session(place="Hall A")
    make_signup(s)
    as_loaded = {"picture_focus": "middle", "just_a_correction": CORRECTION}
    save(admin_client, s, place="Hall B", **as_loaded)
    save(admin_client, Session.objects.get(pk=s.pk), **as_loaded)
    first, second = LogEntry.objects.order_by("pk")
    with translation_en():
        assert first.get_change_message() == "Changed Place."
        assert second.get_change_message() == "No fields changed."


def translation_en():
    from django.utils import translation

    return translation.override("en")


def test_the_note_is_there_hidden_with_the_count_the_names_and_the_box(admin_client):
    s = a_session_with_families(place="Hall <A>")
    html = admin_client.get(change_url(s), **EN).content.decode()
    note = note_of(html)
    block = re.search(r'<div class="change-note"([^>]*)>', note).group(1)
    assert " hidden" in block
    assert "<p>When you save, 2 families get an email about the new time or place.</p>" in note
    assert "<p>No email address – please tell them yourself:</p>" in note
    assert re.search(r"<li>Lina Roth</li>\s*<li>Marco Keller</li>", note)
    box = re.search(r'<input [^>]*name="just_a_correction"[^>]*>', note).group(0)
    assert 'type="checkbox"' in box and 'id="id_just_a_correction"' in box and "checked" not in box
    assert '<label for="id_just_a_correction" class="vCheckboxLabel">Only a correction – send no email</label>' in note
    assert note.count('role="status"') == 1  # one live region, the permanent wrapper


@pytest.mark.parametrize("language", ["en", "de"])
def test_the_saved_values_are_written_as_the_boxes_show_them(admin_client, language):
    s = a_session_with_families(place='Hall "A" & co')
    html = admin_client.get(change_url(s), HTTP_ACCEPT_LANGUAGE=language).content.decode()
    attrs = dict(re.findall(r'data-saved-(date|time|place)="([^"]*)"', note_of(html)))
    assert unescape(attrs["date"]) == input_value(html, "starts_at_0")
    assert unescape(attrs["time"]) == input_value(html, "starts_at_1")
    assert unescape(attrs["place"]) == input_value(html, "place") == 'Hall "A" & co'


def test_the_note_sits_just_above_the_save_row(admin_client):
    s = a_session_with_families()
    html = admin_client.get(change_url(s), **EN).content.decode()
    note = html.index('<div role="status" class="change-note-region">')
    assert html.index('id="signups-group"') < note < html.rindex('<div class="submit-row">')
    assert html.index("<!-- end of the change note -->") < html.rindex('<div class="submit-row">')


def test_the_note_style_keeps_hidden_hidden(admin_client):
    html = admin_client.get(change_url(a_session_with_families()), **EN).content.decode()
    assert ".change-note[hidden] { display: none !important; }" in html


def test_after_a_failed_save_the_note_shows_and_keeps_the_saved_values(admin_client):
    s = a_session_with_families(place="Hall A")
    start = timezone.localtime(s.starts_at)
    response = save(admin_client, s, place="Hall B", max_people=2, just_a_correction=CORRECTION,
                    ends_at_0=start.date(), ends_at_1=start.time())  # the end before the start
    assert response.status_code == 200 and mail.outbox == []
    html = response.content.decode()
    note = note_of(html)
    block = re.search(r'<div class="change-note"([^>]*)>', note).group(1)
    assert " hidden" not in block and 'data-saved-place="Hall A"' in block
    assert input_value(html, "place") == "Hall B"
    assert "checked" in re.search(r'<input [^>]*name="just_a_correction"[^>]*>', note).group(0)


def test_after_a_failed_save_without_a_new_time_or_place_the_note_stays_hidden(admin_client):
    s = a_session_with_families()
    start = timezone.localtime(s.starts_at)
    response = save(admin_client, s, max_people=2, ends_at_0=start.date(), ends_at_1=start.time())
    assert response.status_code == 200
    assert " hidden" in re.search(r'<div class="change-note"([^>]*)>', note_of(response.content.decode())).group(1)


def test_no_note_without_families_or_once_called_off_or_on_the_add_page(admin_client):
    nobody = make_session()
    make_signup(nobody, status=PENDING)
    make_signup(nobody, status=CANCELLED, cancelled_at=timezone.now())
    off = a_session_with_families(cancelled_at=timezone.now())
    pages = [change_url(nobody), change_url(off), reverse("admin:signups_session_add")]
    for url in pages:
        html = admin_client.get(url, **EN).content.decode()
        assert "change-note" not in html and "just_a_correction" not in html, url
        assert "admin-change-note.js" not in html, url


def test_a_family_without_an_address_alone_still_gets_the_note(admin_client):
    s = make_session()
    make_signup(s, name="Lina Roth", email="", manual=True)
    note = note_of(admin_client.get(change_url(s), **EN).content.decode())
    assert "<p>When you save, 0 families get an email about the new time or place.</p>" in note
    assert "<li>Lina Roth</li>" in note


def test_a_viewer_gets_no_note_and_no_box(client):
    s = a_session_with_families()
    html = staff(client, "view_session").get(change_url(s), **EN).content.decode()
    assert "change-note" not in html and "just_a_correction" not in html and "admin-change-note.js" not in html


def test_the_box_is_not_on_the_add_form():
    from signups.admin import SessionAdminForm

    form_class = type("Form", (SessionAdminForm,), {"can_correct": True})
    assert "just_a_correction" not in form_class().fields
    assert "just_a_correction" in form_class(instance=make_session()).fields
    viewer_class = type("Form", (SessionAdminForm,), {"can_correct": False})
    assert "just_a_correction" not in viewer_class(instance=make_session()).fields


# --- task 4: the script (Rulings 668, 707) ----------------------------------------------------

def test_the_script_is_small_and_has_no_dependencies():
    script = SCRIPT.read_text()
    assert len(SCRIPT.read_bytes()) <= 1500
    assert "django.jQuery" not in script and "import " not in script and "require(" not in script


def test_the_script_watches_the_three_boxes_and_every_way_they_change():
    script = SCRIPT.read_text()
    for name in ("id_starts_at_0", "id_starts_at_1", "id_place", "savedDate", "savedTime", "savedPlace"):
        assert name in script, name
    for event in ("input", "change", "focusin", "focusout", "click"):
        assert f'"{event}"' in script, event
    assert "setTimeout(" in script and "hidden" in script


def test_the_script_loads_only_on_the_change_page_with_the_note(admin_client):
    s = a_session_with_families()
    html = admin_client.get(change_url(s), **EN).content.decode()
    assert html.count(SCRIPT_TAG) == 1
    head = html[:html.index("</head>")]
    assert SCRIPT_TAG in head
    for box in ("id_starts_at_0", "id_starts_at_1", "id_place"):
        assert f'id="{box}"' in html, box
    for url in (reverse(CHANGELIST), reverse("admin:signups_session_add")):
        assert "admin-change-note.js" not in admin_client.get(url, **EN).content.decode()


def test_a_correction_still_warns_of_a_moved_up_email_that_failed(admin_client):
    s = make_session(place="Hall A", max_people=2)
    make_signup(s, adults=1, children=1)
    make_signup(s, status=WAITING, adults=1, children=0)
    with mock.patch("modules.notifications.send_mail", side_effect=OSError("down")):
        response = save(admin_client, s, place="Hall B", max_people=3, just_a_correction=CORRECTION)
    assert texts_of(response)[-2:] == [
        "The families were not told (only a correction).",
        "1 email could not be sent. Please tell that person yourself.",
    ]


# --- the code review (Rulings 880-885) ------------------------------------------------------

@pytest.fixture
def called_off_behind_the_page(monkeypatch):
    """Another organiser calls the session off after this page read it and before it saves."""
    from signups.admin import SessionAdminForm

    original = SessionAdminForm.clean

    def call_off_then_clean(form):
        if form.instance.pk:
            services.cancel_session(Session.objects.get(pk=form.instance.pk), reason="Snow on the paths.")
        return original(form)

    monkeypatch.setattr(SessionAdminForm, "clean", call_off_then_clean)


def test_a_save_from_before_a_call_off_leaves_it_called_off_with_its_reason(
    admin_client, called_off_behind_the_page
):
    """Ruling 880: the page's copy is live and stale; its Save writes everything else."""
    s = a_session_with_families(place="Hall A")
    response = save(admin_client, s, place="Hall B", description="Bring boots.", max_people=2)
    assert response.status_code == 302
    s.refresh_from_db()
    assert s.is_cancelled and s.cancel_reason == "Snow on the paths."
    assert s.place == "Hall B" and s.description == "Bring boots."  # nothing the organiser did is lost


def test_a_session_called_off_meanwhile_gets_no_changed_email_and_nobody_moves_up(
    admin_client, called_off_behind_the_page, english
):
    s = a_session_with_families(place="Hall A")
    response = save(admin_client, s, place="Hall B")  # no maximum: the waiting would move up
    assert response.status_code == 302
    # Only the other request's emails: one each to the families with an address.
    assert recipients() == [["anna@example.ch"], ["wim@example.ch"]]
    assert all(m.subject.startswith("Cancelled:") for m in mail.outbox), [m.subject for m in mail.outbox]
    assert Signup.objects.filter(status=WAITING).count() == 2
    found = texts_of(response)
    assert len(found) == 1 and "was changed successfully" in found[0]


def test_a_save_writes_every_column_but_the_call_off_and_an_add_writes_all(admin_client, monkeypatch):
    s = make_session()
    seen = []
    real = Session.save

    def spy(self, *args, **kwargs):
        seen.append(kwargs.get("update_fields"))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Session, "save", spy)
    assert save(admin_client, s, description="Bring boots.").status_code == 302
    columns = {f.name for f in Session._meta.concrete_fields if not f.primary_key}
    assert [set(fields) for fields in seen] == [columns - {"cancelled_at", "cancel_reason"}]
    seen.clear()
    response = admin_client.post(reverse("admin:signups_session_add"), session_post(s, title="New one"), **EN)
    assert response.status_code == 302 and seen == [None]


def test_the_call_off_email_carries_the_place_a_save_stored_meanwhile(admin_client, monkeypatch):
    s = make_session(place="Hall A")
    make_signup(s, email="anna@example.ch")
    real = services.cancel_session

    def saved_meanwhile(session, now=None, *, reason=""):
        # The cancel page has read the session; a Save lands before the call-off claims it.
        Session.objects.filter(pk=session.pk).update(place="Hall B")
        return real(session, now, reason=reason)

    monkeypatch.setattr(services, "cancel_session", saved_meanwhile)
    assert admin_client.post(cancel_url(s), {"reason": ""}, **EN).status_code == 302
    [email] = mail.outbox
    html = email.alternatives[0][0]
    assert "Hall B" in email.body and "Hall B" in html
    assert "Hall A" not in email.body and "Hall A" not in html


PIN = "https://maps.app.goo.gl/abc123"
PIN_DROPPED = "The place changed, so the map link to the old meeting point was removed."


def test_only_a_correction_keeps_the_map_pin_and_says_nothing_of_it(admin_client):
    """Ruling 881: a typo fixed in the place is not a new meeting point (Ruling 666)."""
    s = make_session(place="Comunity hall", map_link=PIN)
    make_signup(s, name="Anna")
    response = save(admin_client, s, place="Community hall", map_link=PIN, just_a_correction=CORRECTION)
    assert response.status_code == 302 and mail.outbox == []
    s.refresh_from_db()
    assert s.place == "Community hall" and s.map_link == PIN
    assert PIN_DROPPED not in " ".join(texts_of(response))


def test_unticked_a_new_place_still_drops_the_pin(admin_client):
    """Ruling 135 stands."""
    s = make_session(place="Forest", map_link=PIN)
    make_signup(s, name="Anna")
    response = save(admin_client, s, place="Gym", map_link=PIN)
    s.refresh_from_db()
    assert s.map_link == "" and any(text.startswith(PIN_DROPPED) for text in texts_of(response))


# Ruling 882: the note counts the families as they are saved now.

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

NOT_COUNTED = "Changes to the sign-ups below are not counted here."
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")

# The script on the session page, in node: a stand-in for the few parts of the page it
# touches. The note's first child is the count's paragraph; `added` lists what the script
# put after it. Each event goes to a box in the sign-ups table or to the place box.
CHANGE_NOTE_PAGE = r"""
const [saved, typed, events] = process.argv.slice(2).map(JSON.parse);
const listeners = {}, timers = [], added = [];
const on = prefix => (type, fn) => (listeners[prefix + type] = listeners[prefix + type] || []).push(fn);
const boxes = {};
for (const id of ["id_starts_at_0", "id_starts_at_1", "id_place"]) boxes[id] = { id, value: typed[id] };
for (const box of Object.values(boxes)) box.closest = () => null;
const inGroup = { id: "id_signups-0-name", closest: selector => (selector === "#signups-group" ? {} : null) };
const note = { hidden: true, dataset: saved, firstElementChild: { tagName: "P", after: node => added.push(node) } };
global.document = {
  querySelector: selector => (selector === ".change-note" ? note : null),
  getElementById: id => boxes[id] || null,
  addEventListener: on(""),
  createElement: tag => ({ tagName: tag.toUpperCase(), textContent: "" }),
};
global.addEventListener = on("window:");
global.setTimeout = fn => timers.push(fn);
require(process.argv[1]);
for (const [type, where] of events) {
  (listeners[type] || []).forEach(fn => fn({ type, target: where === "signups" ? inGroup : boxes.id_place }));
  timers.splice(0).forEach(fn => fn());
}
console.log(JSON.stringify({ hidden: note.hidden, added: added.map(node => [node.tagName, node.textContent]) }));
"""


def note_in_node(saved=("16.12.2026", "14:00:00", "Hall A"), typed=None, events=()):
    """The note after the script ran on the stand-in page and the events were played."""
    date, time, place = saved
    typed = typed or saved
    data = {"savedDate": date, "savedTime": time, "savedPlace": place, "notCounted": NOT_COUNTED}
    boxes = dict(zip(("id_starts_at_0", "id_starts_at_1", "id_place"), typed))
    out = subprocess.run(
        ["node", "-e", CHANGE_NOTE_PAGE, str(SCRIPT), json.dumps(data), json.dumps(boxes),
         json.dumps([list(event) for event in events])],
        capture_output=True, text=True, check=True, timeout=30,
    )
    return json.loads(out.stdout)


def test_the_note_carries_what_it_cannot_count(admin_client):
    s = a_session_with_families()
    note = note_of(admin_client.get(change_url(s), **EN).content.decode())
    block = re.search(r'<div class="change-note"([^>]*)>', note).group(1)
    assert f'data-not-counted="{NOT_COUNTED}"' in block
    assert block.index("data-saved-place") < block.index("data-not-counted")
    assert NOT_COUNTED not in note.replace(block, "")  # the script says it, only when it applies


@needs_node
@pytest.mark.parametrize("events", [
    [("input", "signups")],
    [("change", "signups")],
    [("click", "signups"), ("input", "signups"), ("change", "signups"), ("input", "signups")],
])
def test_a_change_in_the_signups_table_adds_the_sentence_once_after_the_count(events):
    assert note_in_node(events=events)["added"] == [["P", NOT_COUNTED]]


@needs_node
@pytest.mark.parametrize("events", [
    [],
    [("input", "place"), ("change", "place")],
    [("click", "signups"), ("focusin", "signups"), ("focusout", "signups")],
])
def test_nothing_else_adds_it(events):
    assert note_in_node(events=events)["added"] == []


def test_the_report_counts_the_families_as_the_same_save_left_them(admin_client):
    s = make_session(place="Hall A")
    anna = make_signup(s, name="Anna", email="anna@example.ch")
    make_signup(s, name="Bea", email="bea@example.ch")
    from tests.test_waiting_admin import row, table

    data = session_post(s, place="Hall B")
    data.update(table(row(0, anna, status=CANCELLED)))
    response = admin_client.post(change_url(s), data, **EN)
    assert response.status_code == 302
    assert recipients() == [["bea@example.ch"]]
    assert "The new time or place was sent to 1 family by email." in texts_of(response)


# Ruling 883: the script and the server agree on "changed".

@needs_node
@pytest.mark.parametrize("saved, typed", [
    ("16.12.2026", "16.12.2026"),
    ("16.12.2026", " 16.12.2026 "),
    ("06.01.2027", "6.1.2027"),
    ("16.12.2026", "16.12.26"),  # a two-digit year is 20yy, as Django's %y reads it
    ("2026-12-16", "2026-12-16"),
    ("2026-01-06", "2026-1-6"),
    ("16.12.2026", "2026-12-16"),  # a four-digit first group is the year: native date inputs
    ("2026-12-16", "16.12.2026"),
])
def test_the_same_date_written_another_way_is_no_change(saved, typed):
    assert note_in_node(saved=(saved, "14:00:00", "Hall A"), typed=(typed, "14:00:00", "Hall A"))["hidden"]


@needs_node
@pytest.mark.parametrize("saved, typed", [
    ("16.12.2026", "17.12.2026"),
    ("16.12.2026", "16.11.2026"),
    ("16.12.2026", "16.12.2027"),
    ("16.12.2026", "16.12.25"),
    ("2026-12-16", "2026-12-17"),
    ("16.12.2026", "2026-16-12"),
    ("16.12.2026", ""),
    ("16.12.2026", "16.12."),
    ("16.12.2026", "tomorrow"),
])
def test_another_date_shows_the_note(saved, typed):
    assert not note_in_node(saved=(saved, "14:00:00", "Hall A"), typed=(typed, "14:00:00", "Hall A"))["hidden"]


@needs_node
@pytest.mark.parametrize("saved, typed", [
    ("14:00:00", "14:00"),
    ("14:00:00", " 14:00:00 "),
    ("09:00:00", "9:00"),
    ("09:00:00", "09:00:00"),
    ("09:05:00", "9:5"),
    ("14:30:15", "14:30:15"),
])
def test_the_same_time_written_another_way_is_no_change(saved, typed):
    assert note_in_node(saved=("16.12.2026", saved, "Hall A"), typed=("16.12.2026", typed, "Hall A"))["hidden"]


@needs_node
@pytest.mark.parametrize("saved, typed", [
    ("14:00:00", "14:30"),
    ("14:00:00", "15:00"),
    ("14:00:00", "14:00:30"),
    ("14:00:00", "14:00:00.5"),  # Django reads the fraction: another time
    ("14:00:00", "14"),
    ("14:00:00", ""),
])
def test_another_time_shows_the_note(saved, typed):
    assert not note_in_node(saved=("16.12.2026", saved, "Hall A"), typed=("16.12.2026", typed, "Hall A"))["hidden"]


@needs_node
def test_the_place_is_compared_without_its_spaces():
    assert note_in_node(typed=("16.12.2026", "14:00:00", "  Hall A "))["hidden"]
    assert not note_in_node(typed=("16.12.2026", "14:00:00", "Hall B"))["hidden"]


def test_a_place_stored_with_spaces_is_not_changed_by_a_save(admin_client):
    s = a_session_with_families()
    Session.objects.filter(pk=s.pk).update(place="  Hall A ")  # from a shell or an import
    html = admin_client.get(change_url(s), **EN).content.decode()
    assert input_value(html, "place") == "Hall A"
    assert 'data-saved-place="Hall A"' in note_of(html)
    s.refresh_from_db()
    response = save(admin_client, s, place=input_value(html, "place"), max_people=2, picture_focus="middle")
    assert response.status_code == 302 and mail.outbox == []
    assert len(texts_of(response)) == 1
    with translation_en():
        assert LogEntry.objects.get().get_change_message() == "No fields changed."


def test_a_session_never_stores_spaces_around_its_place():
    s = make_session(place="  Hall A \t")
    assert Session.objects.get(pk=s.pk).place == "Hall A"
    s.place = " Hall B "
    s.save(update_fields=["place"])
    assert Session.objects.get(pk=s.pk).place == "Hall B"


# Ruling 885: a long reason wraps.

def test_a_long_reason_can_wrap_inside_the_notice():
    from tests.test_design import SITE_CSS, css_rule

    css = SITE_CSS.read_text(encoding="utf-8")
    assert "min-width: 0;" in css_rule(css, ".notice > div")  # the block beside the icon may shrink
    assert "overflow-wrap: anywhere;" in css_rule(css, ".cancel-reason")
