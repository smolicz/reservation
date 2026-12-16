"""Copying a session into a pre-filled add form (Rulings 172-177)."""
import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import Permission, User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups import services
from signups.copying import copy_dates, next_start
from signups.models import Category, Session, SessionPicture
from tests.factories import jpeg_bytes, make_picture, make_session, make_signup
from tests.test_admin import change_url, session_post

ZURICH = ZoneInfo("Europe/Zurich")
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ADD = "admin:signups_session_add"


def zurich(*args) -> datetime:
    """A Zurich wall time, given in UTC as the database returns it.

    (Python adds to and compares datetimes of one zone by wall time, which would
    hide the very mistake these tests are for.)"""
    return datetime(*args, tzinfo=ZURICH).astimezone(UTC)


NOW = zurich(2026, 12, 16, 12, 0)  # a Wednesday
PIN = "https://maps.app.goo.gl/sonnenberg"


@pytest.fixture
def frozen(monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    return NOW


@pytest.fixture
def admin(frozen, client, admin_user):
    client.force_login(admin_user)  # after the freeze, so the login is not from the future
    return client


def staff(client, *codenames):
    user = User.objects.create_user("organiser", password="unused", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="signups", codename__in=codenames)
    )
    client.force_login(user)
    return client


def source_session(**overrides):
    """Last Wednesday's playgroup, with every field the copy takes."""
    values = {
        "title": "Spielgruppe Sonnenberg",
        "description": "Bring indoor shoes.",
        "place": "Sonnenberg hall",
        "map_link": PIN,
        "fee_text": "CHF 5 per child",
        "max_people": 12,
        "cutoff_hours": 48,
        "question": "Allergies, or anything we should know?",  # Ruling 1602
        "starts_at": zurich(2026, 12, 9, 9, 30),
        "ends_at": zurich(2026, 12, 9, 11, 0),
    }
    values.update(overrides)
    return make_session(**values)


def copy_url(source_or_value) -> str:
    value = getattr(source_or_value, "pk", source_or_value)
    return f"{reverse(ADD)}?copy_from={value}"


def copy_post(source, **changes):
    """What the pre-filled add form sends back when the organiser saves it as it is."""
    start = next_start(source.starts_at, timezone.now())
    end = timezone.localtime(start + (source.ends_at - source.starts_at))
    start = timezone.localtime(start)
    data = session_post(
        source, map_link=source.map_link, max_people=source.max_people or "",
        starts_at_0=start.date(), starts_at_1=start.time(), ends_at_0=end.date(), ends_at_1=end.time(),
    )
    picture = SessionPicture.objects.filter(session=source).first()
    if picture is not None:
        data |= {"picture_description": picture.description, "picture_focus": picture.focus}
    data.update(changes)
    return data


def the_copy(source) -> Session:
    return Session.objects.exclude(pk=source.pk).get()


def form_of(response):
    assert response.status_code == 200
    return response.context["adminform"].form


# --- the date rule (Ruling 174, §8.4) ------------------------------------------------

@pytest.mark.parametrize(
    ("source", "now", "expected"),
    [
        # Last Wednesday becomes next Wednesday, same time.
        (zurich(2026, 12, 9, 10, 0), zurich(2026, 12, 16, 12, 0), zurich(2026, 12, 23, 10, 0)),
        # Today's start is still to come: today it is.
        (zurich(2026, 12, 9, 10, 0), zurich(2026, 12, 16, 8, 0), zurich(2026, 12, 16, 10, 0)),
        # Last year's Monday becomes the next Monday from today.
        (zurich(2025, 12, 8, 14, 30), zurich(2026, 12, 16, 12, 0), zurich(2026, 12, 21, 14, 30)),
        # A session still to come moves one week on, never zero.
        (zurich(2026, 12, 30, 10, 0), zurich(2026, 12, 16, 12, 0), zurich(2027, 1, 6, 10, 0)),
    ],
    ids=["last-week", "later-today", "last-year", "future-source"],
)
def test_the_copy_starts_on_the_next_matching_weekday(source, now, expected):
    assert next_start(source, now) == expected


def test_a_start_exactly_now_is_not_in_the_future():
    source = zurich(2026, 12, 9, 10, 0)
    assert next_start(source, zurich(2026, 12, 16, 10, 0)) == zurich(2026, 12, 23, 10, 0)


def test_the_local_time_survives_the_end_of_summer_time():
    # Summer time ended on 25 October 2026: 10:00 is 08:00 UTC before, 09:00 after.
    new = next_start(zurich(2026, 10, 24, 10, 0), zurich(2026, 10, 26, 9, 0))
    assert new == zurich(2026, 10, 31, 10, 0)
    assert new.astimezone(UTC).hour == 9 and new.astimezone(ZURICH).hour == 10


def test_the_local_time_survives_the_start_of_summer_time():
    # Summer time starts on 28 March 2027: 10:00 is 09:00 UTC before, 08:00 after.
    new = next_start(zurich(2027, 3, 27, 10, 0), zurich(2027, 3, 29, 9, 0))
    assert new == zurich(2027, 4, 3, 10, 0)
    assert new.astimezone(UTC).hour == 8 and new.astimezone(ZURICH).hour == 10


def test_a_time_the_clocks_skip_gives_a_start_without_error():
    # 02:30 on 28 March 2027 does not exist in Zurich; the copy starts an hour later.
    source = zurich(2027, 3, 21, 2, 30)
    new = next_start(source, zurich(2027, 3, 22, 9, 0))
    assert new == source + timedelta(weeks=1)
    assert new.astimezone(ZURICH).strftime("%Y-%m-%d %H:%M") == "2027-03-28 03:30"


def test_the_start_is_aware():
    new = next_start(zurich(2026, 12, 9, 10, 0), zurich(2026, 12, 16, 12, 0))
    assert new.tzinfo is not None


def test_a_week_in_which_the_session_already_starts_is_skipped():
    # Ruling 235: copying twice, or copying when the next one exists, proposed a duplicate.
    source = zurich(2026, 12, 9, 10, 0)
    next_week, week_after = zurich(2026, 12, 23, 10, 0), zurich(2026, 12, 30, 10, 0)
    assert next_start(source, NOW, {next_week}) == week_after
    assert next_start(source, NOW, {next_week, week_after}) == zurich(2027, 1, 6, 10, 0)
    assert next_start(source, NOW, {week_after}) == next_week  # a later one does not matter
    assert next_start(source, NOW, {zurich(2026, 12, 23, 14, 0)}) == next_week  # nor another time


def test_copy_dates_name_the_first_week_skipped():
    source = (zurich(2026, 12, 9, 10, 0), zurich(2026, 12, 9, 12, 0))
    taken = {zurich(2026, 12, 23, 10, 0), zurich(2026, 12, 30, 10, 0)}
    assert copy_dates(*source, NOW, taken) == (
        zurich(2027, 1, 6, 10, 0), zurich(2027, 1, 6, 12, 0), zurich(2026, 12, 23, 10, 0),
    )
    assert copy_dates(*source, NOW) == (zurich(2026, 12, 23, 10, 0), zurich(2026, 12, 23, 12, 0), None)


def test_a_stay_over_the_end_of_summer_time_keeps_its_end_time():
    # Ruling 238: Fri 17:00 to Sun 15:00 over the night summer time ended (25 October 2026)
    # is 47 hours long; a week on, the same length ended at 16:00.
    start, end, _taken = copy_dates(
        zurich(2026, 10, 23, 17, 0), zurich(2026, 10, 25, 15, 0), zurich(2026, 10, 26, 9, 0),
    )
    assert (start, end) == (zurich(2026, 10, 30, 17, 0), zurich(2026, 11, 1, 15, 0))


def test_a_stay_copied_into_the_night_of_the_clock_change_keeps_its_end_time():
    start, end, _taken = copy_dates(
        zurich(2026, 10, 16, 17, 0), zurich(2026, 10, 18, 15, 0), zurich(2026, 10, 19, 9, 0),
    )
    assert (start, end) == (zurich(2026, 10, 23, 17, 0), zurich(2026, 10, 25, 15, 0))
    assert end - start == timedelta(hours=47)


def test_an_end_the_clock_would_put_before_the_start_keeps_the_length():
    # 02:50 summer time to 02:10 winter time is 20 minutes; a week on, 02:10 comes first.
    source_start = datetime(2026, 10, 25, 2, 50, tzinfo=ZURICH).astimezone(UTC)
    source_end = datetime(2026, 10, 25, 2, 10, fold=1, tzinfo=ZURICH).astimezone(UTC)
    assert source_end - source_start == timedelta(minutes=20)
    start, end, _taken = copy_dates(source_start, source_end, zurich(2026, 10, 26, 9, 0))
    assert start == zurich(2026, 11, 1, 2, 50) and end == start + timedelta(minutes=20)


# --- the pre-filled add form (Rulings 172, 173, §8.2, §8.3) --------------------------

COPIED = {
    "title": "Spielgruppe Sonnenberg",
    "description": "Bring indoor shoes.",
    "place": "Sonnenberg hall",
    "map_link": PIN,
    "fee_text": "CHF 5 per child",
    "max_people": 12,
    "cutoff_hours": 48,
    "question": "Allergies, or anything we should know?",
    "starts_at": zurich(2026, 12, 23, 9, 30),
    "ends_at": zurich(2026, 12, 23, 11, 0),
    "categories": [],
}


@pytest.mark.django_db
def test_the_add_form_is_filled_in_from_the_source(admin):
    source = source_session()
    make_picture(source, description="Children painting", focus="top")
    r = admin.get(copy_url(source), **EN)
    assert form_of(r).initial == {
        **COPIED, "picture_description": "Children painting", "picture_focus": "top",
    }
    body = r.content.decode()
    assert 'value="Spielgruppe Sonnenberg"' in body
    assert 'name="starts_at_0" value="2026-12-23"' in body
    assert 'name="starts_at_1" value="09:30"' in body
    assert 'name="ends_at_1" value="11:00"' in body
    assert 'value="Children painting"' in body and '<option value="top" selected>' in body


@pytest.mark.django_db
def test_nothing_else_is_copied(admin):
    source = source_session(cancelled_at=NOW - timedelta(days=1), is_example=True)
    form = form_of(admin.get(copy_url(source), **EN))
    assert form.initial == COPIED  # no picture: no picture fields either
    assert form.instance.public_id != source.public_id
    assert form.instance.cancelled_at is None and not form.instance.is_example


@pytest.mark.django_db
def test_the_copy_keeps_the_local_time_and_the_length_across_summer_time(admin, monkeypatch):
    source = source_session(starts_at=zurich(2026, 10, 24, 10, 0), ends_at=zurich(2026, 10, 24, 12, 0))
    monkeypatch.setattr(timezone, "now", lambda: zurich(2026, 10, 26, 9, 0))
    initial = form_of(admin.get(copy_url(source), **EN)).initial
    assert initial["starts_at"] == zurich(2026, 10, 31, 10, 0)
    assert initial["ends_at"] == zurich(2026, 10, 31, 12, 0)


@pytest.mark.django_db
def test_a_stay_over_the_clock_change_keeps_its_end_on_the_form(admin, monkeypatch):
    source = source_session(starts_at=zurich(2026, 10, 23, 17, 0), ends_at=zurich(2026, 10, 25, 15, 0))
    monkeypatch.setattr(timezone, "now", lambda: zurich(2026, 10, 26, 9, 0))
    body = admin.get(copy_url(source), **EN).content.decode()
    assert 'name="ends_at_0" value="2026-11-01"' in body
    assert 'name="ends_at_1" value="15:00"' in body


def playgroup_on(*day):
    """The same playgroup as the source, on another Wednesday."""
    start = zurich(*day, 9, 30)
    return make_session(title="Spielgruppe Sonnenberg", starts_at=start, ends_at=start + timedelta(minutes=90))


@pytest.mark.django_db
def test_the_copy_skips_a_week_the_session_already_has(admin):
    source = source_session()
    playgroup_on(2026, 12, 23)
    r = admin.get(copy_url(source), **EN)
    initial = form_of(r).initial
    assert (initial["starts_at"], initial["ends_at"]) == (zurich(2026, 12, 30, 9, 30), zurich(2026, 12, 30, 11, 0))
    assert TAKEN.format("Wed, Dec. 23, 2026", "Wed, Dec. 30, 2026") in r.content.decode()


@pytest.mark.django_db
def test_copying_the_next_one_when_the_one_after_exists(admin):
    playgroup_on(2026, 12, 30)
    source = playgroup_on(2026, 12, 23)
    assert form_of(admin.get(copy_url(source), **EN)).initial["starts_at"] == zurich(2027, 1, 6, 9, 30)


@pytest.mark.django_db
def test_copying_twice_proposes_the_week_after(admin):
    source = source_session()
    assert admin.post(copy_url(source), copy_post(source), **EN).status_code == 302
    initial = form_of(admin.get(copy_url(source), **EN)).initial
    assert initial["starts_at"] == zurich(2026, 12, 30, 9, 30)


@pytest.mark.django_db
def test_a_cancelled_one_another_title_or_another_time_takes_no_week(admin):
    source = source_session()
    cancelled = playgroup_on(2026, 12, 23)
    Session.objects.filter(pk=cancelled.pk).update(cancelled_at=NOW)
    make_session(title="Waldspielgruppe", starts_at=zurich(2026, 12, 23, 9, 30))
    make_session(title="Spielgruppe Sonnenberg", starts_at=zurich(2026, 12, 23, 14, 0))
    r = admin.get(copy_url(source), **EN)
    assert form_of(r).initial["starts_at"] == zurich(2026, 12, 23, 9, 30)
    assert "already exists" not in r.content.decode()


@pytest.mark.django_db
def test_no_week_skipped_no_word_about_it(admin):
    assert "already exists" not in admin.get(copy_url(source_session()), **EN).content.decode()


@pytest.mark.django_db
def test_the_taken_note_escapes_the_title(admin):
    title = "<b>Lantern</b> & co"
    source = source_session(title=title)
    make_session(title=title, starts_at=zurich(2026, 12, 23, 9, 30))
    body = admin.get(copy_url(source), **EN).content.decode()
    assert "«&lt;b&gt;Lantern&lt;/b&gt; &amp; co» already exists on Wed, Dec. 23, 2026" in body
    assert "<b>Lantern</b>" not in body


@pytest.mark.django_db
def test_a_value_in_the_address_still_wins(admin):
    source = source_session()
    initial = form_of(admin.get(copy_url(source) + "&title=Lantern+workshop", **EN)).initial
    assert initial["title"] == "Lantern workshop" and initial["place"] == "Sonnenberg hall"
    assert "copy_from" not in initial


@pytest.mark.django_db
def test_without_add_permission_the_add_page_is_refused(client, frozen):
    source = source_session()
    r = staff(client, "view_session", "change_session").get(copy_url(source), **EN)
    assert r.status_code == 403


@pytest.mark.django_db
def test_add_without_view_or_change_opens_an_empty_form(client, frozen):
    source = source_session()
    r = staff(client, "add_session").get(copy_url(source), **EN)
    assert form_of(r).initial == {}
    assert "Spielgruppe" not in r.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize("codename", ["view_session", "change_session"])
def test_add_with_view_or_change_copies(client, frozen, codename):
    source = source_session()
    r = staff(client, "add_session", codename).get(copy_url(source), **EN)
    assert form_of(r).initial == COPIED


JUNK = {
    "empty": lambda pk: "",
    "word": lambda pk: "abc",
    "negative": lambda pk: f"-{pk}",
    "plus": lambda pk: f"+{pk}",
    "space": lambda pk: f" {pk}",
    "decimal": lambda pk: f"{pk}.0",
    "newline": lambda pk: f"{pk}\n",
    "other-digits": lambda pk: str(pk).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")),
    "too-long": lambda pk: "9" * 19,
}


@pytest.mark.django_db
@pytest.mark.parametrize("junk", JUNK.values(), ids=JUNK.keys())
def test_a_bad_copy_from_opens_an_empty_form(admin, junk):
    source = source_session()
    r = admin.get(reverse(ADD), {"copy_from": junk(source.pk)}, **EN)
    assert form_of(r).initial == {}


@pytest.mark.django_db
def test_an_unknown_session_opens_an_empty_form(admin):
    source = source_session()
    assert form_of(admin.get(copy_url(source.pk + 1000), **EN)).initial == {}


@pytest.mark.django_db
def test_copy_from_on_a_change_page_changes_nothing(admin):
    source = source_session()
    other = make_session(title="Other session")
    url = reverse("admin:signups_session_change", args=[other.pk]) + f"?copy_from={source.pk}"
    form = form_of(admin.get(url, **EN))
    assert form.instance == other and form["title"].value() == "Other session"


def add_page_queries(client, url):
    with CaptureQueriesContext(connection) as ctx:
        assert client.get(url, **EN).status_code == 200
    return [q["sql"] for q in ctx.captured_queries]


@pytest.mark.django_db
def test_a_copy_costs_one_query_plus_the_picture_facts(admin):
    source = source_session()
    make_picture(source)
    add_page_queries(admin, reverse(ADD))  # warm the caches
    plain = add_page_queries(admin, reverse(ADD))
    copy = add_page_queries(admin, copy_url(source))
    assert len(copy) == len(plain) + 4, copy  # the source, its categories, its picture's facts, the weeks taken
    pictures = [sql for sql in copy if '"signups_sessionpicture"' in sql]
    assert len(pictures) == 1 and '"small_width"' in pictures[0]
    assert '"signups_sessionpicture"."large"' not in pictures[0]
    assert '"signups_sessionpicture"."small"' not in pictures[0]
    # One query for the weeks taken, however many copies exist (Ruling 235).
    for week in range(2, 8):
        playgroup_on(*(timezone.localdate(source.starts_at) + timedelta(weeks=week)).timetuple()[:3])
    assert len(add_page_queries(admin, copy_url(source))) == len(copy)
    junk = add_page_queries(admin, reverse(ADD) + "?copy_from=abc")
    assert len(junk) == len(plain)


# --- categories (Ruling 226, round 24 §8.9) -----------------------------------------

def ticked(body) -> list[str]:
    return re.findall(r'<input type="checkbox" name="categories" value="(\d+)"[^>]*\schecked', body)


@pytest.mark.django_db
def test_copy_takes_categories(admin):
    source = source_session()
    toddlers = Category.objects.create(name="Toddlers", order=1)
    family = Category.objects.create(name="Whole family", order=2)
    Category.objects.create(name="Parents", order=3)
    source.categories.add(family, toddlers)
    r = admin.get(copy_url(source), **EN)
    assert sorted(form_of(r).initial["categories"]) == sorted([toddlers.pk, family.pk])
    assert ticked(r.content.decode()) == [str(toddlers.pk), str(family.pk)]
    data = copy_post(source, categories=[toddlers.pk, family.pk])
    assert admin.post(copy_url(source), data, **EN).status_code == 302
    assert list(the_copy(source).categories.all()) == [toddlers, family]
    assert list(source.categories.all()) == [toddlers, family]


@pytest.mark.django_db
def test_copy_unchanged_categories_not_changed(admin):
    source = source_session()
    toddlers, family = Category.objects.create(name="Toddlers"), Category.objects.create(name="Family")
    source.categories.add(toddlers, family)
    # A missing title keeps the form on the page, so its changed_data can be read.
    both = copy_post(source, title="", categories=[toddlers.pk, family.pk])
    unchanged = form_of(admin.post(copy_url(source), both, **EN))
    assert "title" in unchanged.changed_data and "categories" not in unchanged.changed_data
    one_less = copy_post(source, title="", categories=[family.pk])
    one_less = form_of(admin.post(copy_url(source), one_less, **EN))
    assert "categories" in one_less.changed_data
    assert Session.objects.count() == 1


# --- the note, the preview and the map link (Ruling 175, §8.5, §8.6, §8.8) ---------

NOTE = (
    "Copy of «Spielgruppe Sonnenberg» (Wed, Dec. 9, 2026). "
    "Check the date and the details, then save."
)
PICTURE_TOO = "The picture is copied too."
TAKEN = "«Spielgruppe Sonnenberg» already exists on {}, so {} is proposed."
# Ruling 236: an info box like Django's messages, not grey help text.
BOX = '<ul class="messagelist copy-note"><li class="info">{}</li></ul>'
DROPPED = "The place changed, so the map link to the old meeting point was removed."


@pytest.mark.django_db
def test_the_note_names_the_source_and_its_date(admin):
    body = admin.get(copy_url(source_session()), **EN).content.decode()
    assert BOX.format(NOTE) in body
    assert PICTURE_TOO not in body
    assert 'class="help' not in body[: body.index("<form ")]


@pytest.mark.django_db
def test_the_note_is_above_the_form(admin):
    body = admin.get(copy_url(source_session()), **EN).content.decode()
    main = body.index('<div id="content-main">')
    assert main < body.index(BOX.format(NOTE)) < body.index('<form ', main)


@pytest.mark.django_db
def test_the_note_says_which_week_was_taken(admin):
    source = source_session()
    make_picture(source)
    playgroup_on(2026, 12, 23)
    body = admin.get(copy_url(source), **EN).content.decode()
    taken = TAKEN.format("Wed, Dec. 23, 2026", "Wed, Dec. 30, 2026")
    assert BOX.format(f"{NOTE} {taken} {PICTURE_TOO}") in body


@pytest.mark.django_db
def test_the_note_says_the_picture_is_copied_too(admin):
    source = source_session()
    make_picture(source)
    body = admin.get(copy_url(source), **EN).content.decode()
    assert BOX.format(f"{NOTE} {PICTURE_TOO}") in body


@pytest.mark.django_db
def test_the_date_in_the_note_follows_the_language(admin):
    body = admin.get(copy_url(source_session()), HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert "(Mi, 9. Dezember 2026)" in body


@pytest.mark.django_db
def test_the_note_escapes_the_title(admin):
    body = admin.get(copy_url(source_session(title="<b>Lantern</b> & co")), **EN).content.decode()
    assert "«&lt;b&gt;Lantern&lt;/b&gt; &amp; co»" in body
    assert "<b>Lantern</b>" not in body


@pytest.mark.django_db
def test_no_note_without_a_copy(admin):
    source = source_session()
    change = reverse("admin:signups_session_change", args=[source.pk])
    for url in (reverse(ADD), copy_url("abc"), copy_url(source.pk + 1000), f"{change}?copy_from={source.pk}"):
        assert "copy-note" not in admin.get(url, **EN).content.decode(), url


@pytest.mark.django_db
def test_the_add_form_previews_the_source_picture_and_offers_remove(admin):
    source = source_session()
    make_picture(source, focus="bottom")
    r = admin.get(copy_url(source), **EN)
    body = r.content.decode()
    assert body.count('class="picture-frame') == 3
    assert f"/s/{source.public_id}/picture/small.jpg?v=" in body
    assert "object-position: center bottom" in body
    assert "admin-picture.js" in body
    _name, picture = r.context["adminform"].fieldsets[3]
    assert picture["fields"] == [
        "picture_previews", "picture_upload", "picture_description", "picture_focus", "remove_picture",
    ]


@pytest.mark.django_db
def test_a_source_without_a_picture_shows_no_preview_or_remove(admin):
    body = admin.get(copy_url(source_session()), **EN).content.decode()
    assert "id_picture_upload" in body
    for absent in ("picture-frame", "id_remove_picture", "admin-picture.js"):
        assert absent not in body, absent


@pytest.mark.django_db
def test_a_copy_for_a_new_place_drops_the_old_pin(admin):
    # Ruling 135 on a copy (§8.6): the forest pin must not follow the session to the gym.
    source = source_session()
    r = admin.post(copy_url(source), copy_post(source, place="Turnhalle"), follow=True, **EN)
    assert the_copy(source).map_link == ""
    assert DROPPED in r.content.decode()
    source.refresh_from_db()
    assert source.map_link == PIN


@pytest.mark.django_db
def test_a_copy_for_a_new_place_with_a_new_pin_keeps_the_new_pin(admin):
    source = source_session()
    new_pin = "https://maps.app.goo.gl/turnhalle"
    data = copy_post(source, place="Turnhalle", map_link=new_pin)
    r = admin.post(copy_url(source), data, follow=True, **EN)
    assert the_copy(source).map_link == new_pin and DROPPED not in r.content.decode()


@pytest.mark.django_db
def test_a_copy_for_the_same_place_keeps_the_pin(admin):
    source = source_session()
    r = admin.post(copy_url(source), copy_post(source, title="Other title"), follow=True, **EN)
    assert the_copy(source).map_link == PIN and DROPPED not in r.content.decode()


@pytest.mark.django_db
def test_a_session_typed_in_from_scratch_keeps_its_pin(admin):
    source = source_session()
    data = copy_post(source, title="Brand new", place="Turnhalle")
    r = admin.post(reverse(ADD), data, follow=True, **EN)
    assert Session.objects.get(title="Brand new").map_link == PIN and DROPPED not in r.content.decode()


# --- saving (Rulings 173, 175, 177, §8.1, §8.7) -------------------------------------

def picture_columns(picture):
    return (
        bytes(picture.large), bytes(picture.small),
        picture.width, picture.height, picture.small_width, picture.small_height,
    )


@pytest.mark.django_db
def test_saving_a_copy_makes_a_new_session_with_a_link_of_its_own(admin):
    source = source_session(cancelled_at=NOW - timedelta(days=3), is_example=True)
    make_signup(source)
    make_signup(source, status="waiting")
    r = admin.post(copy_url(source), copy_post(source), follow=True, **EN)
    assert "was added successfully" in r.content.decode()
    new = the_copy(source)
    fields = {name: getattr(new, name) for name in COPIED if name != "categories"}
    assert {**fields, "categories": list(new.categories.all())} == COPIED
    assert new.public_id != source.public_id
    assert new.cancelled_at is None and not new.is_example
    assert not new.signups.exists() and source.signups.count() == 2
    assert mail.outbox == []


@pytest.mark.django_db
def test_continue_editing_shows_the_copys_own_share_panel(admin, settings):
    settings.SITE_URL = "https://club.example"
    source = source_session()
    r = admin.post(copy_url(source), copy_post(source, _continue="1"), follow=True, **EN)
    new = the_copy(source)
    assert r.redirect_chain[-1][0] == reverse("admin:signups_session_change", args=[new.pk])
    body = r.content.decode()
    assert f"https://club.example/s/{new.public_id}/" in body
    assert f"/s/{source.public_id}/" not in body
    assert "copy-note" not in body


@pytest.mark.django_db
def test_the_picture_is_copied_with_both_sizes(admin):
    source = source_session()
    make_picture(source, description="Children painting", focus="top")
    assert admin.post(copy_url(source), copy_post(source), **EN).status_code == 302
    original = SessionPicture.objects.get(session=source)
    copied = SessionPicture.objects.get(session=the_copy(source))
    assert picture_columns(copied) == picture_columns(original)
    assert (copied.description, copied.focus) == ("Children painting", "top")


@pytest.mark.django_db
def test_the_forms_description_and_focus_win(admin):
    source = source_session()
    make_picture(source, description="Children painting", focus="top")
    data = copy_post(source, picture_description="Lanterns in the dark", picture_focus="bottom")
    assert admin.post(copy_url(source), data, **EN).status_code == 302
    copied = SessionPicture.objects.get(session=the_copy(source))
    assert (copied.description, copied.focus) == ("Lanterns in the dark", "bottom")
    original = SessionPicture.objects.get(session=source)
    assert (original.description, original.focus) == ("Children painting", "top")


@pytest.mark.django_db
def test_a_form_without_the_picture_words_keeps_the_sources(admin):
    source = source_session()
    make_picture(source, description="Children painting", focus="top")
    data = copy_post(source, picture_description="", picture_focus="")
    data.pop("picture_description")
    assert admin.post(copy_url(source), data, **EN).status_code == 302
    copied = SessionPicture.objects.get(session=the_copy(source))
    assert (copied.description, copied.focus) == ("Children painting", "top")


@pytest.mark.django_db
def test_an_emptied_description_is_copied_empty(admin):
    source = source_session()
    make_picture(source, description="Children painting")
    assert admin.post(copy_url(source), copy_post(source, picture_description=""), **EN).status_code == 302
    assert SessionPicture.objects.get(session=the_copy(source)).description == ""


@pytest.mark.django_db
def test_an_uploaded_picture_wins(admin):
    source = source_session()
    make_picture(source, size=(1200, 800), description="Children painting")
    upload = SimpleUploadedFile("new.jpg", jpeg_bytes((900, 900), "#e76f51"), content_type="image/jpeg")
    data = copy_post(source, picture_upload=upload, picture_description="New one")
    assert admin.post(copy_url(source), data, **EN).status_code == 302
    copied = SessionPicture.objects.get(session=the_copy(source))
    assert (copied.width, copied.description) == (900, "New one")
    assert SessionPicture.objects.get(session=source).width == 1200


@pytest.mark.django_db
def test_remove_picture_wins(admin):
    source = source_session()
    make_picture(source)
    assert admin.post(copy_url(source), copy_post(source, remove_picture="on"), **EN).status_code == 302
    assert not SessionPicture.objects.filter(session=the_copy(source)).exists()
    assert SessionPicture.objects.filter(session=source).exists()


@pytest.mark.django_db
def test_a_source_picture_deleted_meanwhile_leaves_the_copy_without(admin):
    source = source_session()
    make_picture(source)
    data = copy_post(source)
    assert "picture-frame" in admin.get(copy_url(source), **EN).content.decode()
    SessionPicture.objects.filter(session=source).delete()
    assert admin.post(copy_url(source), data, **EN).status_code == 302
    assert the_copy(source).title == "Spielgruppe Sonnenberg"
    assert not SessionPicture.objects.exists()


@pytest.mark.django_db
def test_a_source_deleted_meanwhile_saves_what_the_form_held(admin):
    source = source_session()
    make_picture(source)
    data, url = copy_post(source), copy_url(source)
    source.delete()
    assert admin.post(url, data, **EN).status_code == 302
    assert Session.objects.get().title == "Spielgruppe Sonnenberg"
    assert not SessionPicture.objects.exists()


@pytest.mark.django_db
def test_without_view_or_change_a_post_copies_no_picture(client, frozen):
    source = source_session()
    make_picture(source)
    r = staff(client, "add_session").post(copy_url(source), copy_post(source, title="Typed in"), **EN)
    assert r.status_code == 302
    assert not SessionPicture.objects.filter(session__title="Typed in").exists()


@pytest.mark.django_db
def test_a_copy_without_a_picture_saves_none(admin):
    source = source_session()
    assert admin.post(copy_url(source), copy_post(source), **EN).status_code == 302
    assert not SessionPicture.objects.exists()


@pytest.mark.django_db
def test_a_failed_save_keeps_the_note_and_the_preview(admin):
    source = source_session()
    make_picture(source)
    r = admin.post(copy_url(source), copy_post(source, title=""), **EN)
    body = r.content.decode()
    assert r.status_code == 200 and "errorlist" in body
    assert f"{NOTE} {PICTURE_TOO}" in body
    assert body.count('class="picture-frame') == 3 and "id_remove_picture" in body
    # The form posts back to the same address, so ?copy_from= stays (§8.1).
    form_tag = body[body.index("<form ", body.index('id="content"')):]
    form_tag = form_tag[: form_tag.index(">")]
    assert 'id="session_form"' in form_tag and "action=" not in form_tag
    assert Session.objects.count() == 1


@pytest.mark.django_db
def test_save_and_add_another_opens_a_plain_add_form(admin):
    source = source_session()
    r = admin.post(copy_url(source), copy_post(source, _addanother="1"), **EN)
    assert r.status_code == 302 and r.url == reverse(ADD)
    assert Session.objects.count() == 2


@pytest.mark.django_db
def test_saving_a_copy_reads_the_source_once_and_its_bytes_once(admin):
    source = source_session()
    make_picture(source)
    data = copy_post(source)
    with CaptureQueriesContext(connection) as ctx:
        assert admin.post(copy_url(source), data, **EN).status_code == 302
    sql = [q["sql"] for q in ctx.captured_queries]
    by_pk = f'"signups_session"."id" = {source.pk}'
    sources = [q for q in sql if q.startswith("SELECT") and by_pk in q and "signups_sessionpicture" not in q]
    assert len(sources) == 1, sources
    source_pictures = [
        q for q in sql
        if q.startswith("SELECT") and f'"session_id" = {source.pk}' in q and "signups_sessionpicture" in q
    ]
    assert len(source_pictures) == 2, source_pictures  # the facts, then the bytes to copy
    assert len([q for q in source_pictures if '"signups_sessionpicture"."large"' in q]) == 1


@pytest.mark.django_db(transaction=True)
def test_the_picture_is_copied_in_the_saves_transaction(admin, monkeypatch):
    source = source_session()
    make_picture(source)

    def fail(session):
        raise RuntimeError("after the picture, inside the transaction")

    monkeypatch.setattr(services, "move_up", fail)
    with pytest.raises(RuntimeError):
        admin.post(copy_url(source), copy_post(source), **EN)
    assert Session.objects.count() == 1 and SessionPicture.objects.count() == 1


# --- the "Copy" links (Ruling 176, §8.9) --------------------------------------------

def copy_link(session) -> str:
    # Ruling 237: "Copy" alone, next to "Share", read as copying to the clipboard.
    return f'<a href="{reverse(ADD)}?copy_from={session.pk}">Copy session</a>'


def object_tools(body) -> str:
    tools = body[body.index('<ul class="object-tools">'):]
    return tools[: tools.index("</ul>")]


@pytest.mark.django_db
def test_the_change_page_offers_copy(admin):
    source = source_session()
    tools = object_tools(admin.get(change_url(source), **EN).content.decode())
    assert f"<li>{copy_link(source)}</li>" in tools
    assert tools.index("Print attendance list") < tools.index(">Copy session<") < tools.index("History")


@pytest.mark.django_db
def test_cancelled_and_example_sessions_offer_copy_too(admin):
    source = source_session(cancelled_at=NOW - timedelta(days=3), is_example=True)
    assert copy_link(source) in admin.get(change_url(source), **EN).content.decode()


@pytest.mark.django_db
def test_the_add_page_offers_no_copy(admin):
    source = source_session()
    for url in (reverse(ADD), copy_url(source)):
        body = admin.get(url, **EN).content.decode()
        assert ">Copy session</a>" not in body and ">Copy</a>" not in body, url


@pytest.mark.django_db
def test_view_and_add_permission_see_copy_on_the_read_only_page(client, frozen):
    source = source_session()
    body = staff(client, "view_session", "add_session").get(change_url(source), **EN).content.decode()
    assert copy_link(source) in body


@pytest.mark.django_db
def test_without_add_permission_there_is_no_copy(client, frozen):
    source = source_session()
    upcoming = make_session(title="Next playgroup", starts_at=NOW + timedelta(days=2))
    client = staff(client, "change_session")
    assert ">Copy session</a>" not in client.get(change_url(source), **EN).content.decode()
    start_page = client.get("/admin/", **EN).content.decode()
    assert "Next playgroup" in start_page
    assert f"copy_from={upcoming.pk}" not in start_page and ">Copy</a>" not in start_page


@pytest.mark.django_db
def test_each_coming_up_row_offers_copy(admin):
    upcoming = make_session(title="Next playgroup", starts_at=NOW + timedelta(days=2))
    body = admin.get("/admin/", **EN).content.decode()
    assert (
        f'<a href="{reverse(ADD)}?copy_from={upcoming.pk}" aria-describedby="cu-title-{upcoming.pk}">Copy</a>'
        in body
    )
