"""A Django comment ``{# … #}`` ends on its own line; one split over two lines is printed on
the page as it stands (it was, once, on the Repeat page). Every template is checked."""
from pathlib import Path

import pytest

from tests.test_copy_session import admin, frozen, source_session  # noqa: F401 (fixtures)
from tests.test_repeat_session import make_form, repeat_url

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = sorted(
    path for app in ("signups", "theming", "config", "templates")
    for path in (ROOT / app).rglob("*.html") if (ROOT / app).exists()
)


def test_there_are_templates_to_check():
    assert len(TEMPLATES) > 20


@pytest.mark.parametrize("path", TEMPLATES, ids=lambda path: str(path.relative_to(ROOT)))
def test_every_comment_ends_on_its_own_line(path):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        rest = line
        while "{#" in rest:
            rest = rest[rest.index("{#") + 2:]
            assert "#}" in rest, f"{path.name}:{number}: a comment split over lines"
            rest = rest[rest.index("#}") + 2:]


@pytest.mark.django_db
def test_the_repeat_page_shows_no_comment(admin):
    body = admin.get(repeat_url(source_session(), every=1, until="2027-01-06")).content.decode()
    assert make_form(body)  # step 2 is there, where the comment was
    assert "{#" not in body and "#}" not in body
