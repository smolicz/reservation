from datetime import datetime, timedelta
from io import StringIO

import pytest
from django.core import mail
from django.core.management import CommandError, call_command
from django.urls import reverse
from django.utils import timezone

from signups import demo
from signups.links import session_url
from signups.models import Session, Signup
from signups.services import penalty_rows
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"


def by_title(title):
    return Session.objects.get(title=title)


def test_creates_five_marked_sessions_in_english():
    made = demo.create_examples()
    assert len(made) == 5 and Session.objects.filter(is_example=True).count() == 5
    assert {s.title for s in made} == {
        "Parent-and-child gym", "Forest afternoon with campfire", "Lantern crafting",
        "Playground meet-up", "Children's flea market",
    }
    assert mail.outbox == []


def test_states_of_the_five():
    demo.create_examples()
    now = timezone.now()
    assert by_title("Children's flea market").is_cancelled
    assert by_title("Playground meet-up").starts_at < now
    forest = by_title("Forest afternoon with campfire")
    assert forest.places_left() == 0 and forest.max_people == 15
    waiting = forest.signups.filter(status=Signup.Status.WAITING, waiting_since__isnull=False)
    assert waiting.count() == 1
    assert by_title("Lantern crafting").max_people is None


def test_full_session_page_and_home_chip(client):
    demo.create_examples()
    forest = by_title("Forest afternoon with campfire")
    page = client.get(reverse("session_detail", args=[forest.public_id]), **EN).content.decode()
    assert "This session is full." in page and 'name="email"' in page
    assert "Full, waiting list open" in client.get("/", **EN).content.decode()


def test_gym_is_next_saturday_at_ten():
    demo.create_examples()
    gym = by_title("Parent-and-child gym")
    start = timezone.localtime(gym.starts_at)
    assert start.weekday() == 5 and (start.hour, start.minute) == (10, 0)
    assert gym.starts_at > timezone.now()
    assert timezone.localtime(gym.ends_at).hour == 11
    assert gym.max_people == 20


def test_gym_is_a_week_later_when_today_is_saturday():
    now = timezone.make_aware(datetime(2027, 1, 9, 8, 0))  # a Saturday
    demo.create_examples(now)
    start = timezone.localtime(by_title("Parent-and-child gym").starts_at)
    assert start.date() == datetime(2027, 1, 16).date()


def test_other_offsets():
    now = timezone.make_aware(datetime(2027, 1, 12, 8, 0))
    demo.create_examples(now)
    day = lambda t: timezone.localtime(by_title(t).starts_at)  # noqa: E731
    assert day("Forest afternoon with campfire").date() == datetime(2027, 1, 22).date()
    assert day("Forest afternoon with campfire").hour == 14
    assert day("Lantern crafting").date() == datetime(2027, 2, 2).date()
    assert day("Playground meet-up").date() == datetime(2026, 12, 29).date()
    assert day("Children's flea market").date() == datetime(2027, 1, 26).date()


def test_gym_signups():
    demo.create_examples()
    gym = by_title("Parent-and-child gym")
    confirmed = gym.signups.filter(status=Signup.Status.CONFIRMED)
    assert confirmed.count() == 4 and sum(s.party_size for s in confirmed) == 13
    assert gym.signups.filter(status=Signup.Status.PENDING).count() == 1
    gone = gym.signups.get(status=Signup.Status.CANCELLED)
    assert gone.cancelled_at is not None and gone.late_cancel is False


def test_lantern_has_manual_signup_without_email():
    demo.create_examples()
    lantern = by_title("Lantern crafting")
    assert lantern.signups.filter(status=Signup.Status.CONFIRMED).count() == 3
    manual = lantern.signups.get(manual=True)
    assert manual.email == ""


def test_cancelled_session_has_two_confirmed():
    demo.create_examples()
    market = by_title("Children's flea market")
    assert market.cancelled_at is not None
    assert market.signups.filter(status=Signup.Status.CONFIRMED).count() == 2


def test_names_unique_within_session_and_confirmed_have_timestamp():
    demo.create_examples()
    for s in Session.objects.all():
        names = list(s.signups.values_list("name", flat=True))
        assert len(names) == len(set(names))
    for su in Signup.objects.filter(status=Signup.Status.CONFIRMED):
        assert su.confirmed_at is not None
    for su in Signup.objects.exclude(manual=True):
        assert su.email.endswith("@example.org")


def test_penalties_exactly_two_rows_from_the_past_session():
    demo.create_examples()
    rows = [r for r in penalty_rows() if r.session_title == "Playground meet-up"]
    assert sorted(r.kind for r in rows) == ["late", "no_show"]
    assert len(penalty_rows()) == 2
    past = by_title("Playground meet-up")
    assert past.signups.filter(status=Signup.Status.CONFIRMED).count() >= 3


def test_refuses_when_a_session_exists_and_changes_nothing():
    real = make_session()
    with pytest.raises(demo.ExamplesExist):
        demo.create_examples()
    assert list(Session.objects.all()) == [real]


def test_remove_leaves_real_sessions():
    demo.create_examples()
    real = make_session(title="Real")
    su = make_signup(real)
    assert demo.remove_examples() == 5
    assert list(Session.objects.all()) == [real] and list(Signup.objects.all()) == [su]
    assert Signup.objects.count() == 1


def test_command_prints_links_then_refuses_then_removes():
    out = StringIO()
    call_command("demo", stdout=out)
    for s in Session.objects.all():
        assert session_url(s) in out.getvalue()
    assert "--remove" in out.getvalue()
    with pytest.raises(CommandError):
        call_command("demo")
    out = StringIO()
    call_command("demo", "--remove", stdout=out)
    assert "5" in out.getvalue() and Session.objects.count() == 0
    call_command("demo", stdout=StringIO())
    assert Session.objects.count() == 5


def test_home_chip_only_on_examples(client):
    demo.create_examples()
    body = client.get("/", **EN).content.decode()
    assert body.count("Example</span>") == 4  # gym, forest, lantern are listed; the lantern also in the spotlight
    Session.objects.all().delete()
    make_session(title="Real")
    assert "Example" not in client.get("/", **EN).content.decode()


def test_session_page_notice_only_on_examples(client):
    demo.create_examples()
    gym = by_title("Parent-and-child gym")
    body = client.get(reverse("session_detail", args=[gym.public_id]), **EN).content.decode()
    assert "data-example" in body and "nothing takes place" in body
    real = make_session(title="Real")
    body = client.get(reverse("session_detail", args=[real.public_id]), **EN).content.decode()
    assert "data-example" not in body


def test_admin_change_form_hint(admin_client):
    demo.create_examples()
    gym = by_title("Parent-and-child gym")
    url = reverse("admin:signups_session_change", args=[gym.pk])
    body = admin_client.get(url, **EN).content.decode()
    assert reverse("admin:signups_session_remove_examples") in body
    assert "demo --remove" not in body
    gym.is_example = False
    gym.save()
    body = admin_client.get(url, **EN).content.decode()
    assert reverse("admin:signups_session_remove_examples") not in body


def test_remove_message_counts_one_session_in_the_singular():
    demo.create_examples()
    Session.objects.exclude(title="Parent-and-child gym").delete()
    out = StringIO()
    call_command("demo", "--remove", stdout=out)
    assert "Removed 1 example session." in out.getvalue()


def test_home_card_chips_share_one_row(client):
    demo.create_examples()
    body = client.get("/", **EN).content.decode()
    gym_card = body.split("Parent-and-child gym", 1)[1].split("</a>", 1)[0]
    row = gym_card.split('<span class="chips">', 1)[1]
    assert "chip-neutral" in row and "chip-free" in row


# ---- Drawn pictures (round 4) ----

def test_every_example_has_a_drawn_picture():
    from signups.models import SessionPicture

    demo.create_examples()
    pictures = SessionPicture.objects.select_related("session")
    assert pictures.count() == 5
    for picture in pictures:
        assert picture.session.is_example
        assert bytes(picture.large).startswith(b"\xff\xd8\xff")
        assert bytes(picture.small).startswith(b"\xff\xd8\xff")
        assert (picture.width, picture.height) == (1600, 900)
        assert (picture.small_width, picture.small_height) == (640, 360)
        assert picture.description == ""  # the drawings only decorate


def test_each_example_gets_its_own_drawing():
    from signups.models import SessionPicture

    demo.create_examples()
    assert len({bytes(p.small) for p in SessionPicture.objects.all()}) == 5


def test_drawings_are_the_same_every_time():
    from signups import demo_pictures

    for kind in demo_pictures.SCENES:
        assert demo_pictures.draw(kind) == demo_pictures.draw(kind)


def test_remove_takes_the_pictures_too():
    from signups.models import SessionPicture
    from tests.factories import make_picture

    demo.create_examples()
    real = make_session(title="Real one")
    kept = make_picture(real)
    demo.remove_examples()
    assert Session.objects.get() == real
    assert list(SessionPicture.objects.values_list("pk", flat=True)) == [kept.pk]


def cover_row():
    from theming.models import BLOB_FIELDS, Appearance

    return Appearance.objects.defer(*BLOB_FIELDS).get_or_create(pk=1)[0]


def test_create_examples_adds_a_sample_cover_to_an_empty_club():
    demo.create_examples()
    row = cover_row()
    assert (row.cover_width, row.cover_height) == (1600, 600) and row.cover_is_sample
    assert row.cover_small_width and row.cover_small_height
    from theming.models import Appearance

    assert Appearance.objects.only("cover_large", "cover_small").get(pk=1).cover_large


def test_create_examples_keeps_the_clubs_own_cover():
    from signups.pictures import process
    from tests.factories import jpeg_bytes
    from theming.models import Appearance

    own = Appearance.objects.create(pk=1)
    own.set_cover(process(jpeg_bytes((1200, 500), "#ff0000")))
    own.save()
    before = Appearance.objects.only("cover_large").get(pk=1).cover_large
    demo.create_examples()
    row = cover_row()
    assert not row.cover_is_sample and row.cover_width == 1200
    assert Appearance.objects.only("cover_large").get(pk=1).cover_large == before
    demo.remove_examples()
    assert cover_row().cover_width == 1200


def test_remove_examples_removes_the_sample_cover_only():
    demo.create_examples()
    assert demo.remove_examples() == 5
    row = cover_row()
    assert row.cover_width == 0 and not row.cover_is_sample
    from theming.models import Appearance

    assert not Appearance.objects.only("cover_large").get(pk=1).cover_large


def test_command_prints_the_sample_cover_line_only_when_it_removed_one():
    call_command("demo", stdout=StringIO())
    out = StringIO()
    call_command("demo", "--remove", stdout=out)
    assert "Removed 5 example sessions." in out.getvalue()
    assert "Removed the sample cover picture." in out.getvalue()
    out = StringIO()
    call_command("demo", "--remove", stdout=out)
    assert "Removed 0 example sessions." in out.getvalue()
    assert "cover" not in out.getvalue()
    assert cover_row().cover_width == 0
