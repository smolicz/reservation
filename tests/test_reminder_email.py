"""The reminder email: subject, deadline in the club's time zone, theme, privacy."""
import datetime as dt

import pytest
from django.urls import reverse

from signups import messages
from signups.models import Session
from tests.test_email_html import ZURICH, Tags, english, fixed_signup, set_appearance  # noqa: F401

pytestmark = pytest.mark.django_db


def test_german_subject_renders_with_the_title(settings):
    settings.LANGUAGE_CODE = "de"
    message = messages.build_message(messages.REMINDER, fixed_signup())
    assert "Play afternoon" in message.subject
    assert message.html.startswith("<!DOCTYPE html>")


def test_deadline_is_shown_in_the_club_time_zone(english):
    # 00:30 Zurich is 23:30 UTC of the day before; the deadline is a day earlier
    # still, and must be written as the Zurich clock reads, not as UTC.
    signup = fixed_signup()
    starts = dt.datetime(2027, 3, 13, 0, 30, tzinfo=ZURICH)
    Session.objects.filter(pk=signup.session.pk).update(
        starts_at=starts, ends_at=starts + dt.timedelta(hours=2), cutoff_hours=24,
    )
    signup.refresh_from_db()
    message = messages.build_message(messages.REMINDER, signup)
    sentence = ("If you cannot come, please deregister by Friday, March 12, 2027, 00:30, "
                "so the next family can have the place:")
    assert sentence in message.body
    assert sentence in message.html


def test_deadline_follows_the_cutoff_hours(english):
    signup = fixed_signup()
    Session.objects.filter(pk=signup.session.pk).update(cutoff_hours=48)
    signup.refresh_from_db()
    message = messages.build_message(messages.REMINDER, signup)
    assert "please deregister by Thursday, March 4, 2027, 14:00," in message.body


def test_button_wears_the_club_colour(english):
    set_appearance(accent="#a23b72")
    html = messages.build_message(messages.REMINDER, fixed_signup()).html
    [button] = Tags(html).buttons()
    assert button["text"].strip() == "Change or deregister"
    assert "background:#a23b72" in html


def test_privacy_page_mentions_the_one_reminder(client, settings):
    settings.LANGUAGE_CODE = "en"
    response = client.get(reverse("privacy"))
    assert "Before a session you have a place in, we send you one reminder." in response.content.decode()
