"""«My sign-ups» (round 56): every sign-up of one address for a session still to come."""
import hashlib
import hmac
import logging

from django.conf import settings

from modules.loader import get_notifier
from modules.notifications import NotificationError
from signups import messages
from signups.models import Signup
from signups.services import normalise_email

# The most sign-ups one email lists; a last line counts the rest (Ruling 1214).
MOST = 30

logger = logging.getLogger("signups")


def address_key(address: str) -> str:
    """The address in the coded form the rate limit keeps (Ruling 1221): an HMAC with the
    site's secret, since a plain hash of an address can be guessed. Spelled as stored."""
    message = normalise_email(address).encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def coming_signups(address: str, now) -> tuple[list[Signup], int]:
    """The address's sign-ups for sessions that have not started, are not called off and
    are no examples, leaving out cancelled ones, by the session's start (Rulings 1211-1213).

    Gives the first MOST and how many more there are. At most MOST + 1 rows are read;
    only when there are more does one COUNT tell how many (Ruling 1240a)."""
    found = (
        Signup.objects.filter(
            email=normalise_email(address),
            session__starts_at__gt=now,
            session__cancelled_at__isnull=True,
            session__is_example=False,
        )
        .exclude(status=Signup.Status.CANCELLED)
        .select_related("session")
        .order_by("session__starts_at", "pk")
    )
    rows = list(found[: MOST + 1])
    if len(rows) <= MOST:
        return rows, 0
    # Never below none: a sign-up cancelled between the two reads (Ruling 1243).
    return rows[:MOST], max(found.count() - MOST, 0)


def send_coming(address: str, now, lang: str) -> None:
    """Email the address its sign-ups to come, in ``lang``, when it has any (Rulings 1205, 1216).

    The email goes through the notifier to the first sign-up, so to the stored spelling. A
    failed send is logged without the address and without the error's text, which can name
    it (Ruling 1240k); the page answers the same either way (Ruling 1203)."""
    signups, more = coming_signups(address, now)
    if not signups:
        return
    message = messages.build_my_signups(signups, more, lang)
    try:
        get_notifier().send(signups[0], message)
    except NotificationError as error:
        cause = type(error.__cause__ or error).__name__
        logger.warning("Could not send the my-sign-ups email (%s).", cause)
