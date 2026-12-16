"""Absolute links, as they appear in emails and in the organiser area."""
from dataclasses import dataclass
from urllib.parse import quote

from django.conf import settings
from django.urls import reverse


@dataclass(frozen=True)
class SignupUrls:
    confirm: str
    manage: str
    session: str


def session_url(session) -> str:
    return f"{settings.SITE_URL}/s/{session.public_id}/"


def signup_urls(signup) -> SignupUrls:
    return SignupUrls(
        confirm=settings.SITE_URL + reverse("confirm", args=[signup.token]),
        manage=settings.SITE_URL + reverse("manage", args=[signup.token]),
        session=session_url(signup.session),
    )


@dataclass(frozen=True)
class ClubCalendarLinks:
    feed: str
    webcal: str
    google: str


def club_calendar_links(category=None) -> ClubCalendarLinks:
    """The club calendar's addresses, or one category's (Ruling 380): its slug never changes."""
    feed = settings.SITE_URL + reverse("club_calendar")
    if category is not None:
        feed += f"?category={quote(category.slug, safe='')}"
    rest = feed.partition("://")[2]
    return ClubCalendarLinks(
        feed=feed,
        webcal="webcal://" + rest,
        google="https://calendar.google.com/calendar/r?cid=" + quote("webcal://" + rest, safe=""),
    )
