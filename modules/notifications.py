"""How a message reaches a person. Built in: email."""
import smtplib
from dataclasses import dataclass

from django.conf import settings
from django.core.mail import send_mail


@dataclass(frozen=True)
class Message:
    kind: str
    subject: str
    body: str  # plain text
    html: str = ""  # optional HTML version of the body; notifiers may ignore it


class NotificationError(Exception):
    """The message could not be delivered to the sending service."""


class Notifier:
    """Base class. Subclass it and name the subclass in NOTIFIER_BACKEND."""

    def send(self, signup, message: Message) -> None:
        raise NotImplementedError


class EmailNotifier(Notifier):
    def send(self, signup, message: Message) -> None:
        if not signup.email:
            return
        try:
            send_mail(
                message.subject, message.body, settings.DEFAULT_FROM_EMAIL, [signup.email],
                html_message=message.html or None,
            )
        except (smtplib.SMTPException, OSError) as exc:
            raise NotificationError(str(exc)) from exc
