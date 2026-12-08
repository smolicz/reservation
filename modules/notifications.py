"""How a message reaches a person. Built in: email."""
import smtplib
from dataclasses import dataclass

from django.conf import settings
from email.utils import formataddr, parseaddr

from django.core.mail import EmailMessage


def _sender(name: str) -> str:
    address = parseaddr(settings.DEFAULT_FROM_EMAIL)[1] or settings.DEFAULT_FROM_EMAIL
    name = " ".join(name.split())  # no line breaks in a header
    return formataddr((name, address)) if name else settings.DEFAULT_FROM_EMAIL


@dataclass(frozen=True)
class Message:
    kind: str
    subject: str
    body: str
    sender_name: str = ""
    reply_to: str = ""


class NotificationError(Exception):
    """The message could not be delivered to the sending service."""


class Notifier:
    """Base class. Subclass it and name the subclass in NOTIFIER_BACKEND."""

    def send(self, recipient, message: Message) -> None:
        """Deliver a message to anything with an ``email`` attribute (a sign-up, a customer)."""
        raise NotImplementedError


class EmailNotifier(Notifier):
    def send(self, recipient, message: Message) -> None:
        if not recipient.email:
            return
        try:
            EmailMessage(
                subject=message.subject,
                body=message.body,
                from_email=_sender(message.sender_name),
                to=[recipient.email],
                reply_to=[message.reply_to] if message.reply_to else None,
            ).send()
        except (smtplib.SMTPException, OSError) as exc:
            raise NotificationError(str(exc)) from exc
