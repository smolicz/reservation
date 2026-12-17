import re

import pytest
from django.contrib.auth.models import Permission, User
from django.contrib.messages import get_messages
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups import demo
from signups.models import Session, Signup
from tests.factories import make_session, make_signup
from theming.models import Appearance, EarlierLook

EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
DE = {"HTTP_ACCEPT_LANGUAGE": "de"}
INDEX = "/admin/"
REMOVE = "admin:signups_session_remove_examples"
HIDE = "admin:signups_first_steps_hide"
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


def staff_client(client, *codenames, appearance=True):
    user = User.objects.create_user("helper", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    if appearance:
        user.user_permissions.add(Permission.objects.get(codename="change_appearance"))
    client.force_login(user)
    return client


def page(client):
    response = client.get(INDEX, **EN)
    assert response.status_code == 200
    return response.content.decode()


def card(client):
    html = page(client)
    return html.split('aria-labelledby="first-steps-heading"', 1)[1].split("</section>", 1)[0] \
        if "first-steps-heading" in html else None


def save_appearance(**values):
    row = Appearance.load()
    for key, value in values.items():
        setattr(row, key, value)
    row.save()


def progress(html):
    return re.search(r"(\d+) of (\d+) done", html).groups()


def test_fresh_install_shows_three_open_steps(admin_client):
    html = card(admin_client)
    assert html is not None and "First steps" in html
    assert progress(html) == ("0", "3")
    assert "Remove the examples" not in html
    assert "Give the club its name" in html and "Add your first session" in html


def test_name_step(admin_client):
    save_appearance(club_name="   ")
    assert progress(card(admin_client)) == ("0", "3")
    save_appearance(club_name="Sonnenberg Families")
    assert progress(card(admin_client)) == ("1", "3")


def test_name_step_done_by_the_name_from_setup(admin_client, settings):
    # Ruling 191: CLUB_NAME set in the environment counts, the field stays blank.
    settings.CLUB_NAME = "Familienzentrum"
    assert Appearance.load().club_name == ""
    assert progress(card(admin_client)) == ("1", "3")


def test_name_step_open_with_the_built_in_name_and_a_blank_field(admin_client, settings):
    from config.settings import DEFAULT_CLUB_NAME

    assert DEFAULT_CLUB_NAME == "Verein"
    settings.CLUB_NAME = DEFAULT_CLUB_NAME
    assert progress(card(admin_client)) == ("0", "3")


def test_name_field_placeholder_shows_the_name_in_use(admin_client, settings):
    settings.CLUB_NAME = "Familienzentrum"
    response = admin_client.get(reverse("admin:theming_appearance_changelist"), follow=True, **EN)
    assert re.search(r'<input[^>]*name="club_name"[^>]*placeholder="Familienzentrum"', response.content.decode())


@pytest.mark.parametrize(
    "values",
    [{"accent": "#112233"}, {"background": "tinted"}, {"font": "rounded"}, {"corners": "round"},
     {"header": "colour"}, {"pattern": "dots"}, {"layout": "cards"}, {"dark_mode": "off"},
     {"dark_mode": "on"},  # round 40: always dark
     {"text_size": "larger"},  # round 30: counts like the layout and dark mode (§8.8)
     {"logo_type": "image/png"}],
)
def test_look_step_done_by_each_change(admin_client, values):
    save_appearance(**values)
    assert progress(card(admin_client)) == ("1", "3")


def test_look_step_default_accent_spelled_differently_is_not_a_change(admin_client):
    save_appearance(accent="#1F6F5C")
    assert progress(card(admin_client)) == ("0", "3")


def test_look_step_done_by_an_earlier_look(admin_client):
    EarlierLook.objects.create(
        accent="#112233", background="plain", font="standard", corners="soft",
        header="light", dark_mode="auto", used_until=timezone.now(),
    )
    assert progress(card(admin_client)) == ("1", "3")


def appearance_log_entry(user, flag):
    from django.contrib.admin.models import LogEntry
    from django.contrib.contenttypes.models import ContentType

    return LogEntry.objects.create(
        user=user, content_type=ContentType.objects.get_for_model(Appearance),
        object_id="1", object_repr="Appearance", action_flag=flag,
    )


def test_look_step_done_by_an_own_cover_picture(admin_client):
    save_appearance(cover_width=1200, cover_is_sample=False)
    assert progress(card(admin_client)) == ("1", "3")


def test_look_step_not_done_by_a_sample_cover_picture(admin_client):
    save_appearance(cover_width=1200, cover_is_sample=True)
    assert progress(card(admin_client)) == ("0", "3")


@pytest.mark.parametrize("flag", [1, 2])  # ADDITION, CHANGE
def test_look_step_done_once_the_appearance_was_saved_in_the_admin(admin_client, flag):
    user = User.objects.get(is_superuser=True)
    appearance_log_entry(user, flag)
    assert progress(card(admin_client)) == ("1", "3")


def test_look_step_not_done_by_other_log_entries(admin_client):
    from django.contrib.admin.models import ADDITION, DELETION, LogEntry
    from django.contrib.contenttypes.models import ContentType

    user = User.objects.get(is_superuser=True)
    appearance_log_entry(user, DELETION)
    LogEntry.objects.create(user=user, content_type=ContentType.objects.get_for_model(Session),
                            object_id="1", object_repr="x", action_flag=ADDITION)
    assert progress(card(admin_client)) == ("0", "3")


def test_the_log_is_only_asked_when_nothing_cheaper_decided(admin_client):
    def log_queries():
        with CaptureQueriesContext(connection) as ctx:
            page(admin_client)
        return [q for q in ctx.captured_queries if "django_admin_log" in q["sql"] and "SELECT 1" in q["sql"]]

    page(admin_client)  # warm caches
    assert len(log_queries()) == 1  # nothing decided: the log is read
    save_appearance(accent="#112233")
    assert log_queries() == []  # the look decided
    save_appearance(accent="#1f6f5c", cover_width=1200, cover_is_sample=False)
    assert log_queries() == []  # the cover decided


def test_sample_cover_is_not_a_look(admin_client):
    demo.create_examples()
    assert progress(card(admin_client)) == ("0", "4")


def test_first_session_step(admin_client):
    make_session(is_example=True)
    assert progress(card(admin_client)) == ("0", "4")
    make_session(title="Ours", cancelled_at=timezone.now())
    assert progress(card(admin_client)) == ("1", "4")


def test_examples_step_listed_only_while_examples_exist(admin_client):
    make_session(is_example=True)
    html = card(admin_client)
    assert "Remove the examples" in html
    assert reverse(REMOVE) in html
    Session.objects.all().delete()
    assert "Remove the examples" not in card(admin_client)


def test_done_step_shows_check_and_hidden_prefix(admin_client):
    save_appearance(club_name="Sonnenberg Families")
    html = card(admin_client)
    assert ">Done:</span>" in html
    assert 'aria-hidden="true"' in html
    assert "<ol" in html


def test_card_gone_when_all_done(admin_client):
    save_appearance(club_name="Sonnenberg Families", accent="#112233")
    make_session()
    assert card(admin_client) is None


def test_card_needs_both_permissions(client):
    staff_client(client, "view_session", "add_session", appearance=False)
    assert card(client) is None
    client.logout()
    User.objects.all().delete()
    staff_client(client, "view_session", appearance=True)
    assert card(client) is None


def test_card_for_a_user_with_both_permissions(client):
    staff_client(client, "view_session", "add_session")
    assert card(client) is not None


def test_hide_is_post_only_and_hides(admin_client):
    assert admin_client.get(reverse(HIDE)).status_code == 405
    assert card(admin_client) is not None
    response = admin_client.post(reverse(HIDE))
    assert response.status_code == 302 and response["Location"] == reverse("admin:index")
    assert card(admin_client) is None


def test_hiding_says_what_happened(admin_client):
    response = admin_client.post(reverse(HIDE), follow=True, **EN)
    assert "The first steps are hidden until you next sign in." in response.content.decode()


def test_hide_form_in_card_posts_with_csrf(admin_client):
    html = card(admin_client)
    assert f'action="{reverse(HIDE)}"' in html and 'method="post"' in html
    assert "csrfmiddlewaretoken" in html


def test_hide_needs_login(client):
    response = client.post(reverse(HIDE))
    assert response.status_code == 302 and "login" in response["Location"]


def count_queries(client):
    with CaptureQueriesContext(connection) as ctx:
        page(client)
    return len(ctx)


def test_card_costs_at_most_three_queries(admin_client):
    make_session(is_example=True)
    count_queries(admin_client)  # warm the permission and content type caches
    shown = count_queries(admin_client)
    admin_client.post(reverse(HIDE))
    count_queries(admin_client)
    hidden = count_queries(admin_client)
    assert 0 < shown - hidden <= 3


def test_tag_returns_none_for_anonymous_like_user_without_perms(rf):
    from signups.templatetags.organiser import first_steps

    user = User.objects.create_user("plain", password="x", is_staff=True)
    request = rf.get("/admin/")
    request.session = {}
    assert first_steps(user, request) is None


# remove examples

def examples_with_signups():
    demo.create_examples()
    return Session.objects.filter(is_example=True).count(), Signup.objects.count()


def test_remove_page_shows_counts_titles_and_cover(admin_client):
    sessions, signups = examples_with_signups()
    response = admin_client.get(reverse(REMOVE), **EN)
    html = response.content.decode()
    assert response.status_code == 200
    assert f"Remove the {sessions} example sessions and their sign-ups?" in html
    assert f"{signups} sign-ups are removed too." in html
    assert "Parent-and-child gym" in html
    assert "The sample cover picture is removed too." in html
    # The demo's sign-ups use example.org, a reserved domain: no warning (Ruling 171).
    assert "have an email address" not in html
    assert "Yes, remove the examples" in html and "Cancel" in html


@pytest.mark.parametrize("email,warned", [
    ("anna.muster@gmail.com", True),
    ("person@example.ch", True),  # a real domain, not a reserved one
    ("eltern@example.org", False),
    ("eltern@EXAMPLE.com", False),
    ("eltern@example.net", False),
    ("eltern@verein.example", False),
    ("eltern@schule.test", False),
    ("eltern@nirgends.invalid", False),
])
def test_only_addresses_outside_the_reserved_example_domains_warn(admin_client, email, warned):
    """Ruling 171: sign-ups at the reserved example domains (RFC 2606) cannot come from
    real families, so the demo's own sign-ups do not raise the warning."""
    examples_with_signups()
    make_signup(Session.objects.filter(is_example=True).first(), email=email)
    html = admin_client.get(reverse(REMOVE), **EN).content.decode()
    assert ("have an email address" in html) is warned


def test_remove_page_singular(admin_client):
    s = make_session(is_example=True)
    make_signup(s, email="")
    html = admin_client.get(reverse(REMOVE), **EN).content.decode()
    assert "Remove the 1 example session and its sign-ups?" in html
    assert "1 sign-up is removed too." in html
    assert "have an email address" not in html
    assert "sample cover" not in html


def test_remove_page_without_appearance_permission_says_nothing_of_cover(client):
    examples_with_signups()
    staff_client(client, "view_session", "delete_session", appearance=False)
    html = client.get(reverse(REMOVE), **EN).content.decode()
    assert "sample cover" not in html


def test_post_removes_examples_and_cover_but_keeps_real_data(admin_client):
    examples_with_signups()
    real = make_session(title="Real one")
    make_signup(real)
    response = admin_client.post(reverse(REMOVE), **EN)
    assert response.status_code == 302 and response["Location"] == reverse("admin:index")
    assert list(Session.objects.all()) == [real]
    assert Signup.objects.count() == 1
    assert Appearance.objects.defer("cover_large", "cover_small", "logo").get(pk=1).cover_width == 0
    assert "Removed 5 example sessions." in [str(m) for m in get_messages(response.wsgi_request)]


def test_post_message_singular(admin_client):
    make_session(is_example=True)
    response = admin_client.post(reverse(REMOVE), **EN)
    assert "Removed 1 example session." in [str(m) for m in get_messages(response.wsgi_request)]


def test_post_without_appearance_permission_keeps_the_cover(client):
    examples_with_signups()
    staff_client(client, "view_session", "delete_session", appearance=False)
    client.post(reverse(REMOVE), **EN)
    assert not Session.objects.filter(is_example=True).exists()
    assert Appearance.objects.defer("cover_large", "cover_small", "logo").get(pk=1).cover_width > 0


def test_remove_needs_delete_permission(client):
    make_session(is_example=True)
    staff_client(client, "view_session", "change_session")
    assert client.get(reverse(REMOVE)).status_code == 403
    assert client.post(reverse(REMOVE)).status_code == 403
    assert Session.objects.filter(is_example=True).exists()


def test_remove_needs_login(client):
    response = client.get(reverse(REMOVE))
    assert response.status_code == 302 and "login" in response["Location"]


def test_get_without_examples_redirects_with_info(admin_client):
    make_session()
    response = admin_client.get(reverse(REMOVE), **EN)
    assert response.status_code == 302 and response["Location"] == reverse("admin:index")
    assert "There are no example sessions." in [str(m) for m in get_messages(response.wsgi_request)]


def test_remove_all_examples_cover_false_keeps_it():
    demo.create_examples()
    count, cover = demo.remove_all_examples(cover=False)
    assert (count, cover) == (5, False)
    assert Appearance.objects.defer("cover_large", "cover_small", "logo").get(pk=1).cover_is_sample


def test_change_form_hint_links_to_remove_view(admin_client):
    demo.create_examples()
    gym = Session.objects.get(title="Parent-and-child gym")
    html = admin_client.get(reverse("admin:signups_session_change", args=[gym.pk]), **EN).content.decode()
    assert reverse(REMOVE) in html and "demo --remove" not in html


def test_german(admin_client):
    demo.create_examples()
    html = admin_client.get(INDEX, **DE).content.decode()
    assert "Erste Schritte" in html
    assert "von 4 erledigt" in html
    assert "Dem Verein einen Namen geben" in html
    html = admin_client.get(reverse(REMOVE), **DE).content.decode()
    assert "Beispielanlässe und ihre Anmeldungen entfernen?" in html
    assert "Dabei werden" in html and "Anmeldungen entfernt." in html
    assert "Ja, Beispiele entfernen" in html and "Abbrechen" in html
    # "Start" is the admin's own word for its home page.
    assert '>Start</a>' in html


def test_examples_step_needs_delete_permission(client):
    staff_client(client, "view_session", "add_session")
    make_session(is_example=True)
    html = card(client)
    assert reverse(REMOVE) not in page(client)
    assert progress(html) == ("0", "3")
    assert "Remove the examples" not in html


def test_step_order_and_done_class(admin_client):
    make_session(is_example=True)
    save_appearance(club_name="Sonnenberg Families")
    html = card(admin_client)
    titles = ["Give the club its name", "Make it look like your club",
              "Add your first session", "Remove the examples"]
    positions = [html.index(t) for t in titles]
    assert positions == sorted(positions)
    assert re.search(r'<li class="fs-done"[^>]*>(?:(?!</li>).)*Give the club its name', html, re.S)
    assert html.count("fs-done") == 1
    assert '<ol role="list"' in html
    # Ruling 196: each link is named by its own id plus its step title.
    assert 'id="fs-link-look"' in html
    assert 'aria-labelledby="fs-link-look fs-title-look"' in html
    assert "aria-describedby" not in html


def test_hide_without_csrf_token_is_refused():
    from django.test import Client

    user = User.objects.create_user("boss2", password="x", is_staff=True, is_superuser=True)
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    assert client.post(reverse(HIDE)).status_code == 403


def test_breadcrumb_sessions_is_plain_text_without_view_permission(client):
    make_session(is_example=True)
    staff_client(client, "delete_session")
    html = client.get(reverse(REMOVE), **EN).content.decode()
    crumbs = html.split('class="breadcrumbs"', 1)[1].split("</div>", 1)[0]
    assert "Sessions" in crumbs and "<a href=\"/admin/signups/session/\"" not in crumbs


# Ruling 194: the tick and both progress fills use the link colour, which stays visible in the dark admin.

def _index_css():
    from pathlib import Path

    html = (Path(__file__).resolve().parent.parent / "theming/templates/admin/index.html").read_text()
    return html


def _glance_css():
    from pathlib import Path

    return (Path(__file__).resolve().parent.parent / "signups/static/signups/admin-glance.css").read_text()


@pytest.mark.parametrize("css, selector, colour", [
    (_index_css, ".first-steps .fs-check", "var(--link-fg)"),
    (_index_css, ".first-steps .fs-bar span", "var(--link-fg)"),
    # «Demnächst»'s fill bar moved to the sheet the lists share, unscoped (round 48, Ruling 779);
    # since round 90 it is Django's grey, and amber or violet when few or no places are left (Ruling 4505).
    (_glance_css, ".cu-bar span", "var(--body-quiet-color)"),
])
def test_tick_and_progress_fills_use_the_link_colour_or_the_grey(css, selector, colour):
    """The first steps' tick and bar the link colour, «Demnächst»'s bar the grey; never --primary
    (renamed for the grey bar, Ruling 4561e)."""
    rule = re.search(re.escape(selector) + r"\{([^}]*)\}", css()).group(1)
    assert colour in rule and "var(--primary)" not in rule


def test_the_link_colour_is_visible_against_the_track_for_every_preset():
    from theming.palette import build_palettes, contrast
    from theming.presets import PRESETS
    from theming.theme import admin_links

    for preset in PRESETS:
        for tinted in (False, True):
            for coloured in (False, True):
                light, dark = build_palettes(preset["accent"], tinted, coloured)
                light_link, dark_link = admin_links(light, dark)
                assert contrast(light_link, "#f8f8f8") >= 3, preset["key"]  # --darkened-bg, light admin
                assert contrast(dark_link, "#212121") >= 3, preset["key"]  # --darkened-bg, dark admin
