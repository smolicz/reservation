"""How a message reaches a person. Built in: email."""
import smtplib
from dataclasses import dataclass

from django.conf import settings
from django.core.mail import EmailMultiAlternatives


@dataclass(frozen=True)
class Message:
    kind: str
    subject: str
    body: str  # plain text
    html: str = ""  # optional HTML version of the body; notifiers may ignore it
    reply_to: str = ""  # the club's address for replies, or "" for none; notifiers may ignore it


class NotificationError(Exception):
    """The message could not be delivered to the sending service."""


class Notifier:
    """Base class. Subclass it and name the subclass in NOTIFIER_BACKEND."""

    def send(self, signup, message: Message) -> None:
        raise NotImplementedError


def send_mail(subject, body, from_email, recipient_list, *, html_message=None, reply_to=""):
    """Django's send_mail with a Reply-To header when ``reply_to`` is set (Ruling 365). The
    From stays the server's: sending as the club's own domain would fail SPF and DKIM."""
    email = EmailMultiAlternatives(
        subject, body, from_email, recipient_list, reply_to=[reply_to] if reply_to else None,
    )
    if html_message:
        email.attach_alternative(html_message, "text/html")
    return email.send()


class EmailNotifier(Notifier):
    def send(self, signup, message: Message) -> None:
        if not signup.email:
            return
        try:
            send_mail(
                message.subject, message.body, settings.DEFAULT_FROM_EMAIL, [signup.email],
                html_message=message.html or None, reply_to=message.reply_to,
            )
        except (smtplib.SMTPException, OSError) as exc:
            raise NotificationError(str(exc)) from exc
