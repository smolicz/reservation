"""The rules of signing up. Views and the admin call these; nothing else writes status."""
import enum

from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.loader import get_identity, get_notifier
from signups import messages
from signups.models import Session, Signup

MAX_PARTY = 20


class SignupClosed(Exception):
    """The session has started or was cancelled."""


class NotEnoughPlaces(Exception):
    """The party does not fit into the places that are left."""


class ConfirmOutcome(enum.Enum):
    CONFIRMED = "confirmed"
    ALREADY_CONFIRMED = "already_confirmed"
    FULL = "full"
    CLOSED = "closed"


def normalise_email(email: str) -> str:
    return email.strip().lower()


def _lock(signup: Signup) -> Session:
    """Lock the session row and reload the sign-up. Call inside a transaction."""
    session = Session.objects.select_for_update().get(pk=signup.session_id)
    signup.refresh_from_db()
    signup.session = session
    return session


def request_signup(session, *, name, email, adults, children, now=None):
    """Start a sign-up, or re-send the right link if this email is already known.

    Returns (signup, created). NotificationError from the sender propagates.
    """
    if not session.is_open(now):
        raise SignupClosed
    email = normalise_email(email)
    created = False
    signup = session.signups.filter(email=email).first()
    if signup is None:
        try:
            with transaction.atomic():
                signup = Signup.objects.create(
                    session=session, name=name, email=email, adults=adults, children=children
                )
            created = True
        except IntegrityError:  # the same email arrived twice at the same moment
            signup = session.signups.get(email=email)

    if signup.status == Signup.Status.PENDING:
        if not created:
            signup.name, signup.adults, signup.children = name, adults, children
            signup.save(update_fields=["name", "adults", "children"])
        get_identity().start(signup)
    else:
        get_notifier().send(signup, messages.build_message(messages.MANAGE_LINK, signup))
    return signup, created


def confirm_signup(signup, now=None) -> ConfirmOutcome:
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            return ConfirmOutcome.CLOSED
        if signup.status != Signup.Status.PENDING:
            return ConfirmOutcome.ALREADY_CONFIRMED
        left = session.places_left(exclude=signup)
        if left is not None and signup.party_size > left:
            return ConfirmOutcome.FULL
        signup.status = Signup.Status.CONFIRMED
        signup.confirmed_at = now
        signup.save(update_fields=["status", "confirmed_at"])
        return ConfirmOutcome.CONFIRMED
