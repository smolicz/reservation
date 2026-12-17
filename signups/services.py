"""The rules of signing up. Views and the admin call these; nothing else writes status."""
import enum
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext, ngettext

from modules.loader import get_identity, get_notifier, get_payments
from modules.notifications import NotificationError
from signups import messages
from signups.models import Session, SessionNote, Signup, queue_order
from signups.reminders import reminder_opens_at

MAX_PARTY = 20
NOTE_REPEAT_WINDOW = timedelta(minutes=10)
# How long a request refused while the same note's emails still go out (a double click)
# waits for their outcome, so it can repeat it: the browser shows only the second answer.
NOTE_OUTCOME_WAIT = 15  # seconds

logger = logging.getLogger("signups")


class SignupClosed(Exception):
    """The session has started or was cancelled."""


class NotEnoughPlaces(Exception):
    """The party does not fit into the places that are left."""


class NoteAlreadySent(Exception):
    """Every family the note is for got the same text a moment ago (a double click or a reload).

    ``note`` is the latest send that reached them; the message repeats its outcome (Ruling
    251). When they got it over several sends (the confirmed families, then the waiting
    ones), ``families`` counts them all, and the message says that instead."""

    def __init__(self, note: SessionNote, families: int | None = None):
        super().__init__(note.pk)
        self.note = note
        self.families = families
        self.sent_at = note.sent_at

    @property
    def failed(self) -> int:
        """The families that send did not reach, once its outcome is known."""
        return 0 if self.families is not None or self.note.sending else self.note.failed

    def __str__(self) -> str:
        note = self.note
        time_sent = f"{timezone.localtime(note.sent_at):%H:%M}"
        if self.families is not None:
            return ngettext(
                "This note was already sent at %(time)s to %(n)d family.",
                "This note was already sent at %(time)s to %(n)d families.",
                self.families,
            ) % {"time": time_sent, "n": self.families}
        if note.sending:  # still going out after the wait: no outcome to repeat yet
            return gettext("This note was already sent at %(time)s.") % {"time": time_sent}
        if note.failed:
            return ngettext(
                "This note was already sent at %(time)s to %(reached)d of %(n)d family.",
                "This note was already sent at %(time)s to %(reached)d of %(n)d families.",
                note.recipients,
            ) % {"time": time_sent, "reached": note.recipients - note.failed, "n": note.recipients}
        return ngettext(
            "This note was already sent at %(time)s to %(n)d family.",
            "This note was already sent at %(time)s to %(n)d families.",
            note.recipients,
        ) % {"time": time_sent, "n": note.recipients}


class NoteCountChanged(Exception):
    """The families a note goes to changed after the organiser saw how many they are."""

    def __init__(self, count: int):
        super().__init__(count)
        self.count = count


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


def too_big(session: Session, size: int) -> bool:
    """A party bigger than the whole session could never get a place, so it never waits:
    confirming it answers FULL. Public, so a page promises nothing confirm_signup refuses
    (Ruling 4461a)."""
    return session.max_people is not None and size > session.max_people


def _fits(session: Session, signup: Signup, size: int | None = None) -> bool:
    left = session.places_left(exclude=signup)
    return left is None or (signup.party_size if size is None else size) <= left


def fits_now(signup: Signup) -> bool:
    """The party fits into the places left right now (for pages and messages)."""
    return _fits(signup.session, signup)


def has_waiting(session: Session) -> bool:
    """Someone is on the session's waiting list (for the question before deregistering)."""
    return session.signups.filter(status=Signup.Status.WAITING).exists()


def places_left_if_waiting(session: Session, size: int, exclude: Signup | None = None) -> int | None:
    """The places left when a party of ``size`` confirming now would go on the waiting list,
    None when it would not: the session has a maximum, the party is no bigger than it, and it
    does not fit the places left, ``exclude``'s own places counted as free (Ruling 4422). The
    number lets a page say «full» only at 0 (Ruling 4561a). One SUM query; none without a maximum."""
    if session.max_people is None or too_big(session, size):
        return None
    left = session.places_left(exclude=exclude)
    return left if size > left else None


def party_would_wait(session: Session, size: int, exclude: Signup | None = None) -> bool:
    """A party of ``size`` confirming now would go on the waiting list (Ruling 4422)."""
    return places_left_if_waiting(session, size, exclude=exclude) is not None


def would_wait(signup: Signup) -> bool:
    """Confirming now would put the party on the waiting list: it fits into the
    session, but not into the places left."""
    return party_would_wait(signup.session, signup.party_size, exclude=signup)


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


def request_signup(session, *, name, email, adults, children, answer=None, now=None):
    """Start a sign-up, or re-send the right link if this email is already known.

    ``answer`` is the answer to the session's question; None when the form had no box. A
    pending sign-up sent again takes the new name, numbers and answer; without a box it
    keeps its answer. A confirmed, waiting or cancelled one only gets its link: nothing of it
    changes (Rulings 1624, 1650e); a cancelled one's carries the numbers (Ruling 2922).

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
                    session=session, name=name, email=email, adults=adults, children=children,
                    answer=answer or "",
                )
            created = True
        except IntegrityError:  # the same email arrived twice at the same moment
            signup = session.signups.get(email=email)

    if signup.status == Signup.Status.PENDING:
        if not created:
            signup.name, signup.adults, signup.children = name, adults, children
            fields = ["name", "adults", "children"]
            if answer is not None:
                signup.answer = answer
                fields.append("answer")
            signup.save(update_fields=fields)
        get_identity().start(signup)
    else:
        # A deregistered family is sent to the form to sign up again, with the numbers it
        # just typed (Rulings 2901b, 2922).
        rejoin = (adults, children) if signup.status == Signup.Status.CANCELLED else None
        get_notifier().send(signup, messages.build_message(messages.MANAGE_LINK, signup, rejoin=rejoin))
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
        if too_big(session, signup.party_size):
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


def rejoin_signup(
    signup, now=None, *, adults: int | None = None, children: int | None = None,
    answer: str | None = None,
) -> Signup.Status:
    """Undo a deregistration: a place when the party fits, else the end of the
    waiting list. Returns the new status.

    Only a sign-up that had a place before comes straight back. One that never
    had a place returns to PENDING: the confirmation link gives it a place, and
    takes the payment first (Ruling 51). Getting a place clears the late flag;
    on the waiting list or unconfirmed it stays until then.

    ``adults``, ``children`` and ``answer``, when given, are the form's: written with the
    new status, so a party too big writes nothing; None keeps what is there, as an old
    tab's post without numbers sends (Ruling 2921). A larger party that had a place gets
    it without a new checkout, as ``change_numbers`` gives it (Ruling 2931).
    """
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        if signup.status != Signup.Status.CANCELLED:
            return Signup.Status(signup.status)
        given = {
            name: value
            for name, value in (("adults", adults), ("children", children), ("answer", answer))
            if value is not None
        }
        size = given.get("adults", signup.adults) + given.get("children", signup.children)
        if too_big(session, size):
            raise NotEnoughPlaces
        if given:
            for name, value in given.items():
                setattr(signup, name, value)
            signup.save(update_fields=list(given))
        if signup.confirmed_at is None:
            signup.status = Signup.Status.PENDING
            signup.cancelled_at = None
            signup.save(update_fields=["status", "cancelled_at"])
        elif _fits(session, signup):
            _give_place(signup, now)
        else:
            _join_waiting_list(signup, now)
        return Signup.Status(signup.status)


def change_numbers(signup, adults: int, children: int, now=None, *, answer: str | None = None) -> int:
    """Change the party. Returns the number of failed emails: a smaller party
    lets waiting families move up (a waiting party that got smaller may be one).

    ``answer``, when given, is written with the numbers (Ruling 1626). A cancelled sign-up
    is left as it is, numbers and answer: an old tab sent after deregistering writes
    nothing (Ruling 1665)."""
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        if signup.status == Signup.Status.CANCELLED:
            return 0
        new_size = adults + children
        if new_size > signup.party_size:
            # Never past the whole session while waiting for a place (Rulings 4461g, 5103).
            if signup.status in (Signup.Status.PENDING, Signup.Status.WAITING) and too_big(session, new_size):
                raise NotEnoughPlaces
            if signup.status == Signup.Status.CONFIRMED and not _fits(session, signup, new_size):
                raise NotEnoughPlaces
        signup.adults, signup.children = adults, children
        fields = ["adults", "children"]
        if answer is not None:
            signup.answer = answer
            fields.append("answer")
        signup.save(update_fields=fields)
        moved = move_up(session, now)
    return send_moved_up(moved)


def change_answer(signup, answer: str, now=None) -> None:
    """Change only the answer to the session's question (Ruling 1626): the numbers stay, so
    nobody moves up and nobody is emailed. Only while the session is open, as the numbers,
    and never for a cancelled sign-up, which keeps its answer as it is (Ruling 1665)."""
    now = now or timezone.now()
    with transaction.atomic():
        session = _lock(signup)
        if not session.is_open(now):
            raise SignupClosed
        if signup.status == Signup.Status.CANCELLED:
            return
        signup.answer = answer
        signup.save(update_fields=["answer"])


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


def attending(session):
    """The sign-ups told when a session changes or is called off: confirmed and waiting,
    in sign-up order (Ruling 658). Those without an email address are among them; the
    organiser tells them. Unconfirmed sign-ups never hear of it (Ruling 715).

    The emails, the cancel page and the change note all count from this, so the number
    shown never disagrees with the emails sent."""
    return session.signups.filter(status__in=[Signup.Status.CONFIRMED, Signup.Status.WAITING])


def normalise_reason(text: str) -> str:
    """The reason for calling off on one line: no space at either end, runs of spaces,
    tabs and line breaks as one space (Ruling 661)."""
    return " ".join(text.split())


def _notify_attending(session, kind: str) -> int:
    """Send a message to every confirmed or waiting sign-up. Returns how many sends failed."""
    notifier = get_notifier()
    failed = 0
    for signup in attending(session):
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


def cancel_session(session, now=None, *, reason: str = "") -> int:
    """Call the session off, with the organiser's reason, if any. Returns the number of
    failed emails.

    One guarded update stores the time and the reason before any email is built, so each
    email carries the reason (Ruling 703). When another request called the session off
    first, nothing changes and nothing is sent, and ``session`` is left as it was: the
    caller can tell that it was not this call."""
    if session.is_cancelled:
        return 0
    now = now or timezone.now()
    reason = normalise_reason(reason)
    with transaction.atomic():
        claimed = Session.objects.filter(pk=session.pk, cancelled_at__isnull=True).update(
            cancelled_at=now, cancel_reason=reason
        )
        if not claimed:
            return 0
        session.signups.update(late_cancel=False, no_show=False, arrived_at=None)  # Ruling 688
        # The time and place as stored: a Save may have changed them since the caller
        # read the session (Ruling 880). The time and the reason called off come with it.
        session.refresh_from_db()
    return _notify_attending(session, messages.SESSION_CANCELLED)


def send_note(
    session, text: str, include_waiting: bool, user, now=None, *, expected: int | None = None
) -> SessionNote:
    """Email the organiser's note to every family it is for, one email each (Ruling 205).

    A family that got the same text from this session in the last ten minutes is left out
    (Ruling 251): a double click or a reload sends nothing twice, a note that reached
    nobody can be sent again at once, and ticking the waiting list afterwards reaches the
    waiting families only. When nobody is left, NoteAlreadySent says what that send did.
    The note is stored, holding every family it is for, before the first email goes out,
    and its outcome is stored whatever happens while they go out (Ruling 254).
    With ``expected``, the families are counted again under the lock, and a different
    number raises NoteCountChanged before anything is stored or sent (Ruling 201).
    Returns the stored note.
    """
    # notes imports this module for its view, so this comes in here.
    from signups.notes import normalise_note, note_families

    now = now or timezone.now()
    text = normalise_note(text)
    with transaction.atomic():
        # The lock keeps a second request out until this one has stored its note. On
        # SQLite select_for_update does nothing: there the guard relies on
        # transaction_mode=IMMEDIATE (config/settings.py), which takes the write lock
        # as the transaction begins.
        locked = Session.objects.select_for_update().get(pk=session.pk)
        families = note_families(locked, text, include_waiting, now)
        refused = families.refusal()
        if refused is None:
            if expected is not None and len(families.to_send) != expected:
                raise NoteCountChanged(len(families.to_send))
            note = SessionNote.objects.create(
                session=locked, text=text, include_waiting=include_waiting,
                recipients=len(families.to_send), sent_at=now,
                sent_by=user, sent_by_name=user.get_username() if user else "",
                reached=[signup.pk for signup in families.to_send], sending=True,
            )
    if refused is not None:
        # Outside the transaction, so the first request can store its outcome meanwhile.
        _with_outcome(refused.note)
        raise refused
    reached = []
    try:
        notifier = get_notifier()
        for signup in families.to_send:
            try:
                notifier.send(signup, messages.build_message(messages.NOTE, signup, note=text))
            except NotificationError:
                logger.warning("Could not send the note for sign-up %s.", signup.pk)
            except Exception:
                # Not the sender's usual failure: keep its traceback, and go on with the others.
                logger.exception("Could not send the note for sign-up %s.", signup.pk)
            else:
                reached.append(signup.pk)
    finally:
        got_it = set(reached)
        note.reached = reached
        note.not_reached = [signup.pk for signup in families.to_send if signup.pk not in got_it]
        note.failed = len(note.not_reached)
        note.sending = False
        note.save(update_fields=["reached", "not_reached", "failed", "sending"])
    return note


def _with_outcome(note: SessionNote) -> None:
    """Reload the note once its emails have gone out, or as it stands after NOTE_OUTCOME_WAIT."""
    deadline = time.monotonic() + NOTE_OUTCOME_WAIT
    while note.sending and time.monotonic() < deadline:
        time.sleep(0.1)
        note.refresh_from_db()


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
