"""Small helpers that build model rows for tests."""
import itertools
from datetime import timedelta

from django.utils import timezone

from signups.models import Session, Signup
from tenants.resolve import default_tenant

_counter = itertools.count(1)


def make_session(**overrides) -> Session:
    starts_at = overrides.pop("starts_at", (timezone.now() + timedelta(days=7)).replace(microsecond=0))
    values = {
        "tenant": overrides.pop("tenant", None) or default_tenant(),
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
    return Signup.objects.create(session=session, **values)
