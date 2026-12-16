"""The rules of signing up. Views and the admin call these; nothing else writes status."""
import enum
import logging
from dataclasses import dataclass
from datetime import datetime

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from modules.loader import get_identity, get_notifier, get_payments
from modules.notifications import NotificationError
from signups import messages
from signups.models import Session, Signup, queue_order
from signups.reminders import reminder_opens_at

MAX_PARTY = 20

logger = logging.getLogger("signups")


class SignupClosed(Exception):
    """The session has started or was cancelled."""


class NotEnoughPlaces(Exception):
    """The party does not fit into the places that are left."""


class ConfirmOutcome(enum.Enum):
    CONFIRMED = "confirmed"
    ALREADY_CONFIRMED = "already_confirmed"
    FULL = "full"
    CLOSED = "closed"
    WAITING = "waiting"


def normalise_email(email: str) -> str:
    return email.strip().lower()


def _lock(signup: Signup) -> Session:
    """Lock the session row and reload the sign-up. Call inside a transaction."""
    session = Session.objects.select_for_update().get(pk=signup.session_id)
    signup.refresh_from_db()
    signup.session = session
    return session


def moves_up_automatically() -> bool:
    """True when the payment module lets a freed place go to the waiting list by itself."""
    return bool(getattr(get_payments(), "moves_up_waiting_list", False))


def _too_big(session: Session, size: int) -> bool:
    """A party bigger than the whole session could never get a place, so it never waits."""
    return session.max_people is not None and size > session.max_people


def _fits(session: Session, signup: Signup, size: int | None = None) -> bool:
    left = session.places_left(exclude=signup)
    return left is None or (signup.party_size if size is None else size) <= left


def fits_now(signup: Signup) -> bool:
    """The party fits into the places left right now (for pages and messages)."""
    return _fits(signup.session, signup)


def would_wait(signup: Signup) -> bool:
    """Confirming now would put the party on the waiting list: it fits into the
    session, but not into the places left."""
    return not _too_big(signup.session, signup.party_size) and not fits_now(signup)


def _give_place(signup: Signup, now) -> None:
    """Confirm the sign-up. Coming back after a late cancellation clears the flag
    but keeps the original confirmation time, so cancelling once more is late again."""
    if not (signup.late_cancel and signup.confirmed_at):
        signup.confirmed_at = now
    signup.status = Signup.Status.CONFIRMED
    signup.late_cancel = False
    signup.waiting_since = None
    signup.cancelled_at = None
    # A family just told it has a place needs no reminder on top, once the window is open.
    signup.reminded_at = now if now >= reminder_opens_at(signup.session) else None
    signup.save(
        update_fields=[
            "status", "confirmed_at", "late_cancel", "waiting_since", "cancelled_at",
            "reminded_at",
        ]
    )


def _join_waiting_list(signup: Signup, now) -> None:
    """Put the sign-up at the end of the queue. A late flag stays until it moves up."""
    signup.status = Signup.Status.WAITING
    if signup.waiting_since is None:
        signup.waiting_since = now
    signup.cancelled_at = None
    signup.save(update_fields=["status", "waiting_since", "cancelled_at"])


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


def confirm_signup(signup, now=None, *, waiting_list=False, give_place=True) -> ConfirmOutcome:
    """Confirm a pending or waiting sign-up when its party fits.

    A party that does not fit joins the waiting list with ``waiting_list=True``
    (the confirmation link), else the outcome is FULL (a payment module after a
    payment). One already waiting stays waiting either way.

    ``give_place=False`` treats a party that fits like one that does not: the
    confirmation link passes it when it did not ask the payment module, so a
    place that frees meanwhile is never given without the checkout (Ruling 52).
    """
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            return ConfirmOutcome.CLOSED
        if signup.status not in (Signup.Status.PENDING, Signup.Status.WAITING):
            return ConfirmOutcome.ALREADY_CONFIRMED
        if _too_big(session, signup.party_size):
            return ConfirmOutcome.FULL
        if give_place and _fits(session, signup):
            _give_place(signup, now)
            return ConfirmOutcome.CONFIRMED
        if signup.status == Signup.Status.WAITING:
            return ConfirmOutcome.WAITING
        if waiting_list:
            _join_waiting_list(signup, now)
            return ConfirmOutcome.WAITING
        return ConfirmOutcome.FULL


def cancel_signup(signup, now=None) -> int:
    """Deregister, or leave the waiting list. Returns the number of failed emails.

    Recorded as late only if it was confirmed before the cutoff. Leaving the
    waiting list is never late, and keeps a late flag from before.
    """
    now = now or timezone.now()
    moved = []
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        if signup.status == Signup.Status.CANCELLED:
            return 0
        was_confirmed = signup.status == Signup.Status.CONFIRMED
        if signup.status != Signup.Status.WAITING:
            signup.late_cancel = bool(
                was_confirmed
                and signup.confirmed_at is not None
                and signup.confirmed_at < session.cutoff_at <= now
            )
        signup.status = Signup.Status.CANCELLED
        signup.cancelled_at = now
        signup.waiting_since = None
        signup.save(update_fields=["status", "cancelled_at", "late_cancel", "waiting_since"])
        if was_confirmed:
            moved = move_up(session, now)
    return send_moved_up(moved)


def rejoin_signup(signup, now=None) -> Signup.Status:
    """Undo a deregistration: a place when the party fits, else the end of the
    waiting list. Returns the new status.

    Only a sign-up that had a place before comes straight back. One that never
    had a place returns to PENDING: the confirmation link gives it a place, and
    takes the payment first (Ruling 51). Getting a place clears the late flag;
    on the waiting list or unconfirmed it stays until then.
    """
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        if signup.status != Signup.Status.CANCELLED:
            return Signup.Status(signup.status)
        if _too_big(session, signup.party_size):
            raise NotEnoughPlaces
        if signup.confirmed_at is None:
            signup.status = Signup.Status.PENDING
            signup.cancelled_at = None
            signup.save(update_fields=["status", "cancelled_at"])
        elif _fits(session, signup):
            _give_place(signup, now)
        else:
            _join_waiting_list(signup, now)
        return Signup.Status(signup.status)


def change_numbers(signup, adults: int, children: int, now=None) -> int:
    """Change the party. Returns the number of failed emails: a smaller party
    lets waiting families move up (a waiting party that got smaller may be one)."""
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        new_size = adults + children
        if new_size > signup.party_size:
            if signup.status == Signup.Status.WAITING and _too_big(session, new_size):
                raise NotEnoughPlaces
            if signup.status == Signup.Status.CONFIRMED and not _fits(session, signup, new_size):
                raise NotEnoughPlaces
        signup.adults, signup.children = adults, children
        signup.save(update_fields=["adults", "children"])
        moved = move_up(session, now)
    return send_moved_up(moved)


def move_up(session, now=None) -> list[Signup]:
    """Give free places to the waiting list, first who fits (Ruling 23).

    Locks the session row itself. Returns the sign-ups moved up; the caller
    sends them ``send_moved_up`` once its transaction has closed. Nobody moves
    while the session is not open, or when the payment module wants a payment.
    """
    if not moves_up_automatically():
        return []
    now = now or timezone.now()
    with transaction.atomic():
        locked = Session.objects.select_for_update().get(pk=session.pk)
        if not locked.is_open(now):
            return []
        waiting = list(locked.signups.filter(status=Signup.Status.WAITING).order_by(*queue_order()))
        if not waiting:
            return []
        left = locked.places_left()
        moved = []
        for signup in waiting:
            if left is not None and signup.party_size > left:
                continue  # keeps its place; a smaller party behind it may fit
            signup.session = locked
            _give_place(signup, now)
            moved.append(signup)
            if left is not None:
                left -= signup.party_size
        return moved


def send_moved_up(signups) -> int:
    """Tell each sign-up moved up that the place is theirs. Returns how many sends failed."""
    notifier = get_notifier()
    failed = 0
    for signup in signups:
        if not signup.email:
            continue
        try:
            notifier.send(signup, messages.build_message(messages.MOVED_UP, signup))
        except NotificationError:
            failed += 1
            logger.warning("Could not send the moved-up email for sign-up %s.", signup.pk)
    return failed


def _notify_attending(session, kind: str) -> int:
    """Send a message to every confirmed or waiting sign-up. Returns how many sends failed."""
    notifier = get_notifier()
    failed = 0
    for signup in session.signups.filter(
        status__in=[Signup.Status.CONFIRMED, Signup.Status.WAITING]
    ):
        signup.session = session
        try:
            notifier.send(signup, messages.build_message(kind, signup))
        except NotificationError:
            failed += 1
    return failed


def session_changed(session) -> int:
    """Call after the time or place changed. Returns the number of failed emails."""
    session.signups.filter(late_cancel=True).update(late_cancel=False)
    return _notify_attending(session, messages.SESSION_CHANGED)


def cancel_session(session, now=None) -> int:
    """Call the session off. Returns the number of failed emails."""
    if session.is_cancelled:
        return 0
    session.cancelled_at = now or timezone.now()
    session.save(update_fields=["cancelled_at"])
    session.signups.update(late_cancel=False, no_show=False)
    return _notify_attending(session, messages.SESSION_CANCELLED)


@dataclass(frozen=True)
class PenaltyRow:
    name: str
    email: str
    session_title: str
    session_starts_at: datetime
    kind: str  # "late" or "no_show"


def penalty_rows() -> list[PenaltyRow]:
    """Late cancellations and no-shows, newest session first. One row per flag."""
    flagged = (
        Signup.objects.filter(Q(late_cancel=True) | Q(no_show=True))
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
