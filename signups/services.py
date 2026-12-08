"""The rules of signing up. Views and the admin call these; nothing else writes status."""
import enum
from dataclasses import dataclass
from datetime import datetime

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from modules.loader import get_identity, get_notifier
from modules.notifications import NotificationError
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


def cancel_signup(signup, now=None) -> None:
    """Deregister. Recorded as late only if it was confirmed before the cutoff."""
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        if signup.status == Signup.Status.CANCELLED:
            return
        was_confirmed = signup.status == Signup.Status.CONFIRMED
        signup.late_cancel = bool(
            was_confirmed
            and signup.confirmed_at is not None
            and signup.confirmed_at < session.cutoff_at <= now
        )
        signup.status = Signup.Status.CANCELLED
        signup.cancelled_at = now
        signup.save(update_fields=["status", "cancelled_at", "late_cancel"])


def rejoin_signup(signup, now=None) -> None:
    """Undo a deregistration. Coming back clears the late flag."""
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        if signup.status != Signup.Status.CANCELLED:
            return
        left = session.places_left(exclude=signup)
        if left is not None and signup.party_size > left:
            raise NotEnoughPlaces
        signup.status = Signup.Status.CONFIRMED
        if not signup.late_cancel:
            # Undoing a late cancellation keeps the original sign-up time, so
            # cancelling once more is late again rather than wiped clean.
            signup.confirmed_at = now
        signup.cancelled_at = None
        signup.late_cancel = False
        signup.save(update_fields=["status", "confirmed_at", "cancelled_at", "late_cancel"])


def change_numbers(signup, adults: int, children: int, now=None) -> None:
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        new_size = adults + children
        if signup.status == Signup.Status.CONFIRMED and new_size > signup.party_size:
            left = session.places_left(exclude=signup)
            if left is not None and new_size > left:
                raise NotEnoughPlaces
        signup.adults, signup.children = adults, children
        signup.save(update_fields=["adults", "children"])


def _notify_confirmed(session, kind: str) -> int:
    """Send a message to every confirmed sign-up. Returns how many sends failed."""
    notifier = get_notifier()
    failed = 0
    for signup in session.signups.filter(status=Signup.Status.CONFIRMED):
        signup.session = session
        try:
            notifier.send(signup, messages.build_message(kind, signup))
        except NotificationError:
            failed += 1
    return failed


def session_changed(session) -> int:
    """Call after the time or place changed. Returns the number of failed emails."""
    session.signups.filter(late_cancel=True).update(late_cancel=False)
    return _notify_confirmed(session, messages.SESSION_CHANGED)


def cancel_session(session, now=None) -> int:
    """Call the session off. Returns the number of failed emails."""
    if session.is_cancelled:
        return 0
    session.cancelled_at = now or timezone.now()
    session.save(update_fields=["cancelled_at"])
    session.signups.update(late_cancel=False, no_show=False)
    return _notify_confirmed(session, messages.SESSION_CANCELLED)


@dataclass(frozen=True)
class PenaltyRow:
    name: str
    email: str
    session_title: str
    session_starts_at: datetime
    kind: str  # "late" or "no_show"


def penalty_rows(tenant) -> list[PenaltyRow]:
    """Late cancellations and no-shows of one tenant, newest session first. One row per flag."""
    flagged = (
        Signup.objects.filter(session__tenant=tenant)
        .filter(Q(late_cancel=True) | Q(no_show=True))
        .filter(session__cancelled_at__isnull=True)
        .select_related("session")
        .order_by("-session__starts_at", "name")
    )
    rows = []
    for signup in flagged:
        for flag, kind in ((signup.late_cancel, "late"), (signup.no_show, "no_show")):
            if flag:
                rows.append(
                    PenaltyRow(
                        name=signup.name,
                        email=signup.email,
                        session_title=signup.session.title,
                        session_starts_at=signup.session.starts_at,
                        kind=kind,
                    )
                )
    return rows
