"""The reminder the day before the deregistration deadline."""
import logging
from datetime import timedelta

from django.utils import timezone

from modules.loader import get_notifier
from modules.notifications import NotificationError
from signups import messages
from signups.models import Session, Signup

logger = logging.getLogger("signups")

LEAD = timedelta(hours=24)


def reminder_opens_at(session):
    """The reminder window is [opens_at, cutoff_at): the last 24 hours before the deadline."""
    return session.cutoff_at - LEAD


def due_reminders(now) -> list[Signup]:
    """Confirmed sign-ups with an email, not yet reminded, in a session whose window is open.

    Two queries: the candidate sessions, then their sign-ups (with the session attached)."""
    sessions = {
        s.pk: s
        for s in Session.objects.filter(cancelled_at__isnull=True, is_example=False, starts_at__gt=now)
        if reminder_opens_at(s) <= now < s.cutoff_at
    }
    if not sessions:
        return []
    signups = list(
        Signup.objects.filter(
            session_id__in=list(sessions), status=Signup.Status.CONFIRMED, reminded_at__isnull=True
        ).exclude(email="").order_by("session__starts_at", "pk")
    )
    for signup in signups:
        signup.session = sessions[signup.session_id]
    return signups


def send_reminders(now=None, dry_run=False) -> tuple[int, int]:
    """Send the due reminders. Returns (sent, failed)."""
    now = now or timezone.now()
    due = due_reminders(now)
    if dry_run:
        return len(due), 0
    if not due:
        return 0, 0
    notifier = get_notifier()
    sent = failed = 0
    for signup in due:
        # Claim first, so that overlapping runs send once.
        claimed = Signup.objects.filter(
            pk=signup.pk, reminded_at__isnull=True, status=Signup.Status.CONFIRMED,
            session__cancelled_at__isnull=True,
        ).update(reminded_at=now)
        if not claimed:
            continue
        # The session may have changed since the selection: re-read it, and build the email from it.
        session = Session.objects.get(pk=signup.session_id)
        signup.session = session
        if session.is_cancelled or not reminder_opens_at(session) <= now < session.cutoff_at:
            _release(signup, now)
            continue
        try:
            notifier.send(signup, messages.build_message(messages.REMINDER, signup))
        except NotificationError as exc:
            _release(signup, now)
            failed += 1
            logger.warning("Could not send the reminder for sign-up %s: %s", signup.pk, exc)
        except Exception:
            _release(signup, now)
            raise
        else:
            sent += 1
    return sent, failed


def _release(signup, now) -> None:
    """Undo our claim only; a reset by an organiser's change in between stays."""
    Signup.objects.filter(pk=signup.pk, reminded_at=now).update(reminded_at=None)
