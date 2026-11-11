"""Absolute links, as they appear in emails and in the organiser area."""
from dataclasses import dataclass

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
