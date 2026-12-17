from datetime import datetime, timedelta, timezone as dt_timezone

import pytest
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext

from signups.models import SessionPicture
from signups.pictures import picture_version, process
from theming.models import Appearance, version_of
from theming.theme import COVER_POSITIONS, current_theme, theme_from
from tests.factories import jpeg_bytes

pytestmark = pytest.mark.django_db

BLOBS = ("logo", "cover_large", "cover_small", "heading_font_file")  # the club's own font too (Ruling 5060c)


@pytest.fixture(autouse=True)
def english(settings):
    settings.LANGUAGE_CODE = "en"


@pytest.fixture
def processed():
    return process(jpeg_bytes((1600, 600)))


def with_cover(processed, **fields) -> Appearance:
    appearance = Appearance.objects.get_or_create(pk=1)[0]
    appearance.set_cover(processed)
    for name, value in fields.items():
        setattr(appearance, name, value)
    appearance.save()
    cache.clear()
    return appearance


def selected_blobs(queries) -> set[str]:
    """Blob columns that any captured SELECT reads."""
    found = set()
    for query in queries:
        sql = query["sql"]
        if not sql.startswith("SELECT"):
            continue
        selected = sql.split(" FROM ")[0]
        found.update(name for name in BLOBS if f'"{name}"' in selected)
    return found


def test_set_cover_sets_every_cover_field(processed):
    appearance = Appearance()
    appearance.set_cover(processed, sample=True)
    assert appearance.cover_large == processed.large
    assert appearance.cover_small == processed.small
    assert (appearance.cover_width, appearance.cover_height) == (processed.width, processed.height)
    assert (appearance.cover_small_width, appearance.cover_small_height) == (
        processed.small_width, processed.small_height,
    )
    assert appearance.cover_is_sample is True


def test_set_cover_none_clears_every_cover_field_and_keeps_the_focus(processed):
    appearance = Appearance(cover_focus="top")
    appearance.set_cover(processed, sample=True)
    appearance.set_cover(None)
    assert appearance.cover_large is None and appearance.cover_small is None
    assert (appearance.cover_width, appearance.cover_height) == (0, 0)
    assert (appearance.cover_small_width, appearance.cover_small_height) == (0, 0)
    assert appearance.cover_is_sample is False
    assert appearance.cover_focus == "top"


def test_set_cover_defaults_to_no_sample(processed):
    appearance = Appearance()
    appearance.set_cover(processed)
    assert appearance.cover_is_sample is False


def test_saving_the_loaded_copy_keeps_the_cover(processed):
    with_cover(processed)
    loaded = Appearance.load()
    loaded.club_name = "Neuer Name"
    loaded.save()
    stored = Appearance.objects.get(pk=1)
    assert stored.cover_large == processed.large
    assert stored.cover_small == processed.small
    assert stored.cover_width == processed.width
    assert stored.cover_small_height == processed.small_height


@pytest.mark.parametrize("warm", [False, True])
def test_home_page_never_selects_blobs(client, processed, warm):
    appearance = with_cover(processed)
    appearance.logo, appearance.logo_type = b"<svg/>", "image/svg+xml"
    appearance.save()
    cache.clear()
    if warm:
        client.get("/")
    with CaptureQueriesContext(connection) as queries:
        assert client.get("/").status_code == 200
    assert selected_blobs(queries) == set()


def test_cold_load_is_one_query_without_blobs(processed):
    with_cover(processed)
    with CaptureQueriesContext(connection) as queries:
        Appearance.load()
    assert selected_blobs(queries) == set()
    assert len([q for q in queries if q["sql"].startswith("SELECT")]) == 1


def test_two_saves_in_one_second_give_different_versions(monkeypatch):
    from django.utils import timezone

    base = datetime(2026, 12, 16, 10, 0, 0, tzinfo=dt_timezone.utc)
    versions = []
    for offset in (100, 200):
        monkeypatch.setattr(timezone, "now", lambda offset=offset: base + timedelta(microseconds=offset))
        appearance = Appearance.objects.get_or_create(pk=1)[0]
        appearance.save()
        versions.append(version_of(Appearance.objects.get(pk=1).updated_at))
    assert versions[0] != versions[1]


def test_version_of_counts_microseconds():
    moment = datetime(2026, 1, 1, 0, 0, 1, 5, tzinfo=dt_timezone.utc)
    assert version_of(moment) == int(moment.timestamp()) * 1_000_000 + 5
    assert version_of(None) == 0
    assert picture_version(moment) == str(version_of(moment))


def test_theme_has_no_cover_by_default():
    assert current_theme().cover is None


@pytest.mark.parametrize("focus", ["top", "middle", "bottom"])
def test_theme_cover_carries_urls_sizes_and_position(processed, focus):
    with_cover(processed, cover_focus=focus)
    appearance = Appearance.load()
    cover = theme_from(appearance).cover
    version = version_of(appearance.updated_at)
    assert cover.large_url == f"/brand/cover/large.jpg?v={version}"
    assert cover.small_url == f"/brand/cover/small.jpg?v={version}"
    assert (cover.width, cover.height) == (processed.width, processed.height)
    assert (cover.small_width, cover.small_height) == (processed.small_width, processed.small_height)
    assert cover.position == COVER_POSITIONS[focus]


def test_cover_positions_agree_with_session_pictures():
    assert set(COVER_POSITIONS) == {choice.value for choice in Appearance.CoverFocus}
    for focus, position in COVER_POSITIONS.items():
        assert position == SessionPicture.position_of(focus)


def test_cover_focus_labels():
    assert [str(label) for _value, label in Appearance.CoverFocus.choices] == ["Top", "Middle", "Bottom"]


@pytest.mark.parametrize("size", ["large", "small"])
def test_cover_url_serves_the_stored_bytes(client, processed, size):
    version = version_of(with_cover(processed).updated_at)
    response = client.get(f"/brand/cover/{size}.jpg?v={version}")
    assert response.status_code == 200
    assert response["Content-Type"] == "image/jpeg"
    assert response.content == getattr(processed, size)
    assert response["Cache-Control"] == "public, max-age=31536000, immutable"
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Content-Security-Policy"] == "default-src 'none'"


@pytest.mark.parametrize("query", ["", "?v=1", "?v=x"])
def test_cover_url_with_a_stale_version_is_not_kept(client, processed, query):
    with_cover(processed)
    response = client.get(f"/brand/cover/large.jpg{query}")
    assert response.status_code == 200
    assert response["Cache-Control"] == "no-cache"


def test_cover_url_head_has_no_body(client, processed):
    with_cover(processed)
    response = client.head("/brand/cover/small.jpg")
    assert response.status_code == 200
    assert response.content == b""


def test_cover_url_rejects_post(client, processed):
    with_cover(processed)
    assert client.post("/brand/cover/large.jpg").status_code == 405


@pytest.mark.parametrize("size", ["large", "small"])
def test_cover_url_is_404_without_a_cover(client, size):
    assert client.get(f"/brand/cover/{size}.jpg").status_code == 404
    Appearance.objects.get_or_create(pk=1)
    assert client.get(f"/brand/cover/{size}.jpg").status_code == 404


@pytest.mark.parametrize("size", ["large", "small"])
def test_cover_url_is_404_after_the_cover_is_removed(client, processed, size):
    appearance = with_cover(processed)
    appearance.set_cover(None)
    appearance.save()
    assert client.get(f"/brand/cover/{size}.jpg").status_code == 404


@pytest.mark.parametrize("size", ["large", "small"])
def test_cover_url_selects_only_its_own_blob(client, processed, size):
    with_cover(processed)
    with CaptureQueriesContext(connection) as queries:
        assert client.get(f"/brand/cover/{size}.jpg").status_code == 200
    assert selected_blobs(queries) == {f"cover_{size}"}
