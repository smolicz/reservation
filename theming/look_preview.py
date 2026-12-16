"""A look seen on a phone before it is saved (round 54).

The link carries a look code (round 52) and the moment it ends, signed with the site's secret
key: ``{"c": code, "u": until}``, ``until`` in whole seconds since 1970 (Ruling 1024). Nothing is
stored (Ruling 1002). The token holds its own end, so ``timezone.now`` decides, as it does
everywhere else, and the cookie ends with the link."""
from datetime import datetime, timezone as dt_timezone
from typing import NamedTuple

from django.core import signing
from django.utils import timezone
from django.utils.formats import date_format

from theming.look_code import read_look_code

LOOK_PREVIEW_HOURS = 48
COOKIE = "look_preview"
SALT = "theming.look-preview"


class NotAPreview(Exception):
    """A token that is not one of this site's preview links: a 404, or a bad cookie."""


class PreviewEnded(Exception):
    """A good link whose hours are over: a 410, or a bad cookie."""


def ends_at(until: int) -> datetime:
    return datetime.fromtimestamp(until, tz=dt_timezone.utc)


def when_words(until: int) -> str:
    """The end in the site's words for dates (Ruling 1028): «Fr, 18. Dezember 2026, 14:30»,
    «Fri, Dec. 18, 2026, 14:30», in the club's time zone and the active language."""
    local = timezone.localtime(ends_at(until))
    return ", ".join(date_format(local, part) for part in ("D", "DATE_FORMAT", "H:i"))


class Preview(NamedTuple):
    code: str  # as the link holds it
    look: dict  # the thirteen LOOK values, as read_look_code gives them
    until: int  # whole seconds since 1970

    @property
    def when(self) -> str:
        return when_words(self.until)


def seconds_left(until: int, now=None) -> float:
    return until - (now or timezone.now()).timestamp()


def make_token(code: str, now=None) -> tuple[str, int]:
    """A signed token for ``code`` that ends ``LOOK_PREVIEW_HOURS`` from ``now``, and that end."""
    until = int((now or timezone.now()).timestamp()) + LOOK_PREVIEW_HOURS * 60 * 60
    return signing.dumps({"c": code, "u": until}, salt=SALT), until


def read_token(token: str, now=None) -> Preview:
    """The preview ``token`` holds. Raises ``NotAPreview`` for a bad signature, a payload of
    another shape or a code this version cannot read, and ``PreviewEnded`` once its end has come,
    whatever its code (Ruling 1040b)."""
    try:
        data = signing.loads(token, salt=SALT)
    except (signing.BadSignature, ValueError):
        raise NotAPreview from None
    if not (isinstance(data, dict) and set(data) == {"c", "u"} and isinstance(data["c"], str)
            and type(data["u"]) is int):
        raise NotAPreview
    if seconds_left(data["u"], now) <= 0:
        raise PreviewEnded
    try:
        look = read_look_code(data["c"])
    except ValueError:
        raise NotAPreview from None
    return Preview(data["c"], look, data["u"])
