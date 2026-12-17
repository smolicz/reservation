"""A look seen on a phone before it is saved (round 54).

The link carries a look code (round 52) and the moment it ends, signed with the site's secret
key: ``{"c": code, "u": until}``, ``until`` in whole seconds since 1970 (Ruling 1024). Nothing is
stored (Ruling 1002). The token holds its own end, so ``timezone.now`` decides, as it does
everywhere else, and the cookie ends with the link."""
import math
from datetime import datetime, timezone as dt_timezone
from typing import NamedTuple

from django.conf import settings
from django.core import signing
from django.urls import reverse
from django.utils import timezone
from django.utils.cache import patch_cache_control, patch_vary_headers
from django.utils.formats import date_format
from django.utils.safestring import SafeString

from theming.look_code import read_look_code

LOOK_PREVIEW_HOURS = 48
COOKIE = "look_preview"
SALT = "theming.look-preview"

# The band's styles, after the page's own in its <style> (Ruling 1027): the same in every look,
# dark grey with white text and an edge, so no preview's colours reach it (Ruling 1007). It
# lines up with the header. The link follows the words, so on a phone the band takes as few
# lines as it can; its padding makes it a 44 px target and its negative margins keep its line
# as tall as the others, and the band's padding is the same, so the target stays inside it
# (1.5em is the line). It prints, in black on white with its edge: browsers leave backgrounds
# off paper, and «End preview» means nothing there (Ruling 1040d).
# Focused, the words turn dark on white, inside their own line: a ring round the 44 px
# target would cover the line above (Ruling 1044).
BAND_CSS = SafeString(
    ".look-preview-band{min-height:44px;padding:calc(22px - .75em) max(1rem,(100% - var(--col))/2);"
    "border-block-end:1px solid #5c5c5c;background:#1b1b1b;color:#fff;"
    'font:.875rem/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}'
    ".look-preview-band p{margin:0}"
    ".look-preview-band a{display:inline-block;padding-block:calc(22px - .75em);"
    "margin-block:calc(.75em - 22px);color:#fff;font-weight:700}"
    ".look-preview-band a:focus-visible{outline:2px solid transparent;background:#fff;"
    "background-clip:content-box;color:#1b1b1b}"
    "@media print{.look-preview-band{border:1px solid #000;background:#fff;color:#000}"
    ".look-preview-band a{display:none}}"
)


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
    look: dict  # the sixteen LOOK values, as read_look_code gives them (an older code's headings standard)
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


def preview_link(token: str) -> str:
    """The link's whole address: the site's own, as the families' links are, never the address
    the organiser happens to use (Ruling 1024)."""
    return settings.SITE_URL + reverse("look_preview", args=[token])


def cookie_seconds(until: int, now=None) -> int:
    """The cookie's ``max_age``: what the link has left, so cookie and link end together,
    rounded up, so a live link's cookie never ends at once (Ruling 1003)."""
    return max(0, math.ceil(seconds_left(until, now)))


def keep_from_caches(response) -> None:
    """A page in a preview's look, or one that sets or deletes the cookie, is this browser's
    alone: no cache keeps it (Rulings 1005, 1030, 1040c)."""
    patch_cache_control(response, private=True, no_store=True)
    patch_vary_headers(response, ("Cookie",))


def wear(response, request, token: str, until: int) -> None:
    """Sets the cookie: HttpOnly, SameSite=Lax, Secure when the request is or the site's
    address is https, as for the session's cookie (Rulings 1003, 1045)."""
    secure = request.is_secure() or settings.SESSION_COOKIE_SECURE
    response.set_cookie(COOKIE, token, max_age=cookie_seconds(until), path="/",
                        secure=secure, httponly=True, samesite="Lax")
    keep_from_caches(response)


def forget(response) -> None:
    """Deletes the cookie, with the path and SameSite it is set with (Ruling 1023)."""
    response.delete_cookie(COOKIE, path="/", samesite="Lax")
    keep_from_caches(response)
