"""Small helpers that build model rows for tests."""
import io
import itertools
from datetime import timedelta

from django.utils import timezone

from PIL import Image

from signups.models import Session, SessionPicture, Signup
from signups.pictures import process, save_picture

_counter = itertools.count(1)


def make_session(**overrides) -> Session:
    starts_at = overrides.pop("starts_at", (timezone.now() + timedelta(days=7)).replace(microsecond=0))
    values = {
        "title": "Play afternoon",
        "place": "Community hall",
        "starts_at": starts_at,
        "ends_at": starts_at + timedelta(hours=2),
    }
    values.update(overrides)
    return Session.objects.create(**values)


def make_signup(session: Session, **overrides) -> Signup:
    n = next(_counter)
    values = {
        "name": f"Person {n}",
        "email": f"person{n}@example.ch",
        "adults": 1,
        "children": 1,
        "status": Signup.Status.CONFIRMED,
    }
    values.update(overrides)
    if values["status"] == Signup.Status.CONFIRMED and "confirmed_at" not in values:
        values["confirmed_at"] = timezone.now()
    if values["status"] == Signup.Status.WAITING and "waiting_since" not in values:
        values["waiting_since"] = timezone.now()
    return Signup.objects.create(session=session, **values)


def jpeg_bytes(size=(1200, 800), colour="#2a9d8f", **save_kwargs) -> bytes:
    """A plain JPEG made in memory (extra keyword arguments go to `Image.save`)."""
    out = io.BytesIO()
    Image.new("RGB", size, colour).save(out, format="JPEG", **save_kwargs)
    return out.getvalue()


def make_picture(session: Session, size=(1200, 800), **overrides) -> SessionPicture:
    """Give the session a picture, made the way an upload is."""
    return save_picture(session, process(jpeg_bytes(size)), **overrides)
