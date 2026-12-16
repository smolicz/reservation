"""The admin's small links stay at least 24 × 24 px to tap (WCAG 2.2 target size)."""
import pytest

pytestmark = pytest.mark.django_db


def test_date_hierarchy_links_are_big_enough_to_tap(admin_client):
    html = admin_client.get("/admin/signups/session/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert ".toplinks a{display:inline-block;min-block-size:24px;line-height:24px}" in html
