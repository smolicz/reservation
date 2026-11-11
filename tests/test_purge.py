from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from signups.models import Session, Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db


def ago(days):
    return timezone.now() - timedelta(days=days)


def test_purge(capsys):
    old = make_session(starts_at=ago(366), ends_at=ago(366))
    recent = make_session(starts_at=ago(364), ends_at=ago(364))
    make_signup(old)
    make_signup(recent)
    call_command("purge_old_signups")
    assert Signup.objects.filter(session=old).count() == 0
    assert Signup.objects.filter(session=recent).count() == 1
    assert Session.objects.count() == 2
    assert "Deleted 1 sign-ups." in capsys.readouterr().out


def test_purge_honours_the_retention_setting(settings):
    settings.SIGNUP_RETENTION_DAYS = 30
    s = make_session(starts_at=ago(40), ends_at=ago(40))
    make_signup(s)
    call_command("purge_old_signups")
    assert Signup.objects.count() == 0
