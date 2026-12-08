"""Absolute links, as they appear in emails and in the organiser area."""
from dataclasses import dataclass

from django.urls import reverse


@dataclass(frozen=True)
class SignupUrls:
    confirm: str
    manage: str
    session: str


def session_url(session) -> str:
    return session.tenant.absolute(reverse("session_detail", args=[session.public_id]))


def signup_urls(signup) -> SignupUrls:
    return SignupUrls(
        confirm=signup.session.tenant.absolute(reverse("confirm", args=[signup.token])),
        manage=signup.session.tenant.absolute(reverse("manage", args=[signup.token])),
        session=session_url(signup.session),
    )
