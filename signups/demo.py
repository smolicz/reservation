"""A sample club week, so a new installation can be tried in a minute."""
from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone, translation
from django.utils.translation import gettext as _

from signups import demo_pictures
from signups.models import Category, Session, Signup, category_key
from signups.pictures import process, save_picture
from theming.models import BLOB_FIELDS, Appearance


class ExamplesExist(Exception):
    """The database already has sessions; examples are never mixed into real data."""


def _at(day: date, hour: int, minute: int = 0) -> datetime:
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def _next_saturday(today: date) -> date:
    return today + timedelta(days=(5 - today.weekday()) % 7 or 7)


def _session(day, start, end, *, picture, **values) -> Session:
    session = Session.objects.create(
        starts_at=_at(day, *start), ends_at=_at(day, *end), is_example=True, **values
    )
    # The drawings only decorate, so they have no description.
    save_picture(session, process(demo_pictures.draw(picture)))
    return session


def _signup(session, name, adults, children, status=Signup.Status.CONFIRMED, *,
            confirmed_at=None, cancelled_at=None, waiting_since=None, late=False, no_show=False,
            manual=False, answer=""):
    first, last = name.lower().split()
    if status == Signup.Status.CONFIRMED:
        confirmed_at = confirmed_at or session.starts_at - timedelta(days=5)
    return Signup.objects.create(
        session=session, name=name, email="" if manual else f"{first}.{last}@example.org",
        adults=adults, children=children, status=status, manual=manual,
        confirmed_at=confirmed_at, cancelled_at=cancelled_at, waiting_since=waiting_since,
        late_cancel=late, no_show=no_show, answer=answer,
    )


def _category(name: str, order: int, colour: str, sign: str) -> Category:
    """The club's own category of that name (any spelling), with its own colour and sign, else
    a new one marked as an example (Rulings 435, 2029)."""
    return Category.objects.get_or_create(
        name_key=category_key(name),
        defaults={"name": name, "order": order, "colour": colour, "sign": sign, "is_example": True},
    )[0]


def create_examples(now: datetime | None = None) -> list[Session]:
    """Create the five example sessions. Raises ExamplesExist if any session exists."""
    now = timezone.localtime(now or timezone.now())
    today = now.date()
    with translation.override(settings.LANGUAGE_CODE), transaction.atomic():
        if Session.objects.exists():
            raise ExamplesExist
        # Never replace a club's own cover; the row is read without the pictures' bytes.
        appearance = Appearance.objects.defer(*BLOB_FIELDS).get_or_create(pk=1)[0]
        if appearance.cover_width == 0:
            appearance.set_cover(process(demo_pictures.draw_cover()), sample=True)
            appearance.save()
        cancelled, pending, waiting = (
            Signup.Status.CANCELLED, Signup.Status.PENDING, Signup.Status.WAITING
        )
        # Three in use, so the home page shows its row of categories, with their colours and signs.
        toddlers = _category(_("Toddlers"), 1, "orange", "pram")
        school_children = _category(_("School children"), 2, "sky", "book")
        whole_family = _category(_("Whole family"), 3, "green", "star")

        gym = _session(
            _next_saturday(today), (10, 0), (11, 30), max_people=20, picture="gym",
            title=_("Parent-and-child gym"), place=_("School gym Sonnenberg"),
            fee_text=_("CHF 5 per family, paid on arrival"),
            description=_("Climbing, balancing and running games for children and their parents. "
                          "Please bring indoor shoes."),
            # A question families answer, seen in a first look: on a session to come, whose
            # answers the purge leaves (Rulings 1611, 1631).
            question=_("Allergies, or anything we should know?"),
        )
        gym.categories.add(toddlers, whole_family)
        # Translators: an example family's answer to «Allergies, or anything we should know?».
        _signup(gym, "Anna Meier", 2, 1, answer=_("Lukas is allergic to nuts."))
        _signup(gym, "Luca Brunner", 1, 2)
        # Translators: an example family's answer to «Allergies, or anything we should know?».
        _signup(gym, "Sara Keller", 2, 2, answer=_("We bring a pram for the little one."))
        _signup(gym, "Noah Huber", 2, 1)
        _signup(gym, "Mia Schneider", 1, 1, pending)
        _signup(gym, "Elias Weber", 2, 1, cancelled, cancelled_at=now - timedelta(days=2),
                confirmed_at=now - timedelta(days=4))

        forest = _session(
            today + timedelta(days=10), (14, 0), (17, 0), max_people=15, picture="forest",
            title=_("Forest afternoon with campfire"), place=_("Forest hut at the Weiher"),
            fee_text=_("Free"),
            description=_("We walk to the forest hut, light a campfire and grill sausages. "
                          "Dress for the weather."),
        )
        forest.categories.add(whole_family)
        _signup(forest, "Lea Fischer", 2, 2)
        _signup(forest, "Jonas Graf", 2, 3)
        _signup(forest, "Nina Baumann", 1, 2)
        _signup(forest, "David Frei", 2, 1)
        _signup(forest, "Lena Widmer", 1, 2, waiting, waiting_since=now - timedelta(days=2))

        # In the spotlight, so a new installation shows it at once; the third coming, so
        # it is in the list too (Ruling 466).
        lantern = _session(
            today + timedelta(weeks=3), (14, 0), (16, 30), picture="lanterns",
            title=_("Lantern crafting"), place=_("Family centre, craft room"),
            fee_text=_("CHF 3 per child for material"),
            description=_("We make lanterns from paper and wire for the lantern walk."),
            spotlight=True,
        )
        lantern.categories.add(school_children)
        _signup(lantern, "Laura Moser", 1, 2)
        _signup(lantern, "Tim Steiner", 1, 1)
        _signup(lantern, "Lina Roth", 2, 1, manual=True)

        past = _session(
            today - timedelta(weeks=2), (15, 0), (17, 0), picture="playground",
            title=_("Playground meet-up"), place=_("Playground Lindenhof"),
            description=_("Free play and a chat for parents."),
        )
        _signup(past, "Leon Wyss", 1, 2, no_show=True)
        _signup(past, "Emma Gerber", 1, 1, cancelled, late=True,
                confirmed_at=past.starts_at - timedelta(days=6),
                cancelled_at=past.starts_at - timedelta(hours=5))
        _signup(past, "Ben Kunz", 2, 1)
        _signup(past, "Anna Meier", 1, 1)

        market = _session(
            today + timedelta(weeks=2), (10, 0), (14, 0), picture="market",
            title=_("Children's flea market"), place=_("Schoolyard Sonnenberg"),
            description=_("Children sell toys and books they no longer use."),
            cancelled_at=now - timedelta(days=1),
        )
        _signup(market, "Sara Keller", 1, 2)
        _signup(market, "Noah Huber", 1, 1)

        return [gym, forest, lantern, past, market]


def remove_all_examples(*, cover: bool = True, categories: bool = True) -> tuple[int, bool]:
    """Delete the example sessions (and, by cascade, their sign-ups), unless ``categories``
    is false the example categories no real session uses and, unless ``cover`` is false, the
    sample cover, which only counts while it is still the sample. Example categories a real
    session uses stay as the club's own (Ruling 299). Returns (sessions, cover removed)."""
    with transaction.atomic():
        sessions = Session.objects.filter(is_example=True)
        count = sessions.count()
        sessions.delete()
        Category.objects.filter(is_example=True, sessions__isnull=False).update(is_example=False)
        if categories:
            Category.objects.filter(is_example=True, sessions__isnull=True).delete()
        removed = False
        if cover:
            appearance = Appearance.objects.defer(*BLOB_FIELDS).get_or_create(pk=1)[0]
            removed = appearance.cover_is_sample
            if removed:
                appearance.set_cover(None)
                appearance.save()
    return count, removed


def remove_examples() -> int:
    """Remove the examples. Returns the session count."""
    return remove_all_examples()[0]
