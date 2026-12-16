"""The admin's small links stay at least 24 × 24 px to tap (WCAG 2.2 target size)."""
import pytest

pytestmark = pytest.mark.django_db


def test_date_hierarchy_links_are_big_enough_to_tap(admin_client):
    html = admin_client.get("/admin/signups/session/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert ".toplinks a{display:inline-block;min-block-size:24px;line-height:24px}" in html


def test_wide_inline_tables_scroll_in_their_own_box(admin_client):
    """The sign-ups table on a session page is wider than the content column at 1280 px;
    it scrolls inside its group instead of making the whole page scroll sideways."""
    html = admin_client.get("/admin/signups/session/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert ".inline-group{overflow-x:auto}" in html


def test_links_in_help_text_are_underlined(admin_client):
    """Help text is in the quiet colour, so a link in it is told apart by its underline
    (WCAG 1.4.1, axe link-in-text-block)."""
    html = admin_client.get("/admin/signups/session/", HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert ".help a{text-decoration:underline}" in html
