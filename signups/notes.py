"""A note to the families of a session: who gets it and when it may be written (Rulings 198-205)."""
from signups.models import Session, Signup, queue_order

MAX_NOTE_LENGTH = 1000


def normalise_note(text: str) -> str:
    """One spelling for a note: "\\n" line breaks and no space at either end.

    Browsers send a textarea's line breaks as "\\r\\n"; each counts as one character,
    and a resent note compares equal to the first."""
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def note_allowed(session: Session, now) -> bool:
    """A note may be written until the session ends: during it, it can still help.

    Decides both the link on the session page and whether the note page exists."""
    return not session.is_cancelled and now < session.ends_at


def note_recipients(session: Session, include_waiting: bool) -> tuple[list[Signup], list[Signup]]:
    """The confirmed sign-ups (and the waiting ones, when asked), confirmed first, each
    part in queue order: (those with an email address, those without one)."""
    statuses = [Signup.Status.CONFIRMED]
    if include_waiting:
        statuses.append(Signup.Status.WAITING)
    signups = sorted(
        session.signups.filter(status__in=statuses).order_by(*queue_order()),
        key=lambda signup: signup.status != Signup.Status.CONFIRMED,  # stable: keeps the queue order
    )
    for signup in signups:
        signup.session = session
    return [s for s in signups if s.email], [s for s in signups if not s.email]
