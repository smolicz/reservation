import re
from pathlib import Path

import pytest
from django.contrib.auth.models import Permission, User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext

from signups.pictures import process
from tests.factories import jpeg_bytes
from tests.test_appearance_admin import CHANGE_URL, EN, form_data
from tests.test_cover import selected_blobs
from tests.test_pictures import gps_exif
from theming.models import Appearance
from theming.theme import current_theme

pytestmark = pytest.mark.django_db
BOTH = "Choose a new cover picture or remove it, not both."
INPUTS = ("cover_upload", "cover_focus", "remove_cover", "logo_upload", "remove_logo", "heading_font_upload",
          "remove_heading_font")  # round 95 (Ruling 5028)


@pytest.fixture(autouse=True)
def the_row():
    Appearance.load()  # the change page belongs to the one row
    cache.clear()


def upload(data=None, name="cover.jpg"):
    return SimpleUploadedFile(name, data or jpeg_bytes((1600, 600)), content_type="image/jpeg")


def stored() -> Appearance:
    return Appearance.objects.get(pk=1)


def with_cover(**fields) -> Appearance:
    appearance = Appearance.objects.get_or_create(pk=1)[0]
    appearance.set_cover(process(jpeg_bytes((1600, 600))))
    for name, value in fields.items():
        setattr(appearance, name, value)
    appearance.save()
    cache.clear()
    return appearance


def post(client, **changes):
    return client.post(CHANGE_URL, form_data(**changes), **EN)


def test_an_uploaded_cover_is_stored_without_location_data(admin_client):
    data = jpeg_bytes((3000, 1000), exif=gps_exif())
    assert b"Exif" in data
    assert post(admin_client, cover_upload=upload(data)).status_code == 302
    appearance = stored()
    assert (appearance.cover_width, appearance.cover_small_width) == (1600, 640)
    assert appearance.cover_height and appearance.cover_small_height
    assert b"Exif" not in bytes(appearance.cover_large)
    assert b"Exif" not in bytes(appearance.cover_small)
    cover = current_theme().cover
    assert cover.large_url.startswith("/brand/cover/large.jpg")
    assert admin_client.get(cover.small_url).status_code == 200


@pytest.mark.parametrize(
    "bad, message",
    [
        (b"not a picture", "Choose a JPEG, PNG or WebP picture."),
        (jpeg_bytes((100, 100)), "at least 480 × 270 pixels"),
    ],
)
def test_a_bad_cover_is_an_error_on_the_field_and_changes_nothing(admin_client, bad, message):
    with_cover(club_name="Before")
    before = bytes(stored().cover_large)
    response = post(admin_client, cover_upload=upload(bad), accent="#aa3300", club_name="After")
    assert response.status_code == 200
    assert message in response.content.decode()
    after = stored()
    assert (bytes(after.cover_large), after.accent, after.club_name) == (before, "#1f6f5c", "Before")


def test_an_oversize_cover_is_refused_before_reading(admin_client, monkeypatch):
    from signups import pictures

    monkeypatch.setattr(pictures, "MAX_UPLOAD_BYTES", 10)
    monkeypatch.setattr(pictures, "process", lambda data: pytest.fail("processed"))
    response = post(admin_client, cover_upload=upload(), club_name="After")
    assert response.status_code == 200
    assert "at most 20 MB" in response.content.decode()
    assert stored().club_name == "" and stored().cover_width == 0


def test_a_new_cover_together_with_remove_is_an_error(admin_client):
    with_cover()
    before = bytes(stored().cover_large)
    response = post(admin_client, cover_upload=upload(), remove_cover="on", club_name="After")
    assert response.status_code == 200
    assert BOTH in response.content.decode()
    after = stored()
    assert (bytes(after.cover_large), after.club_name) == (before, "")


def test_a_bad_upload_with_remove_shows_only_the_picture_error(admin_client):
    with_cover()
    body = post(admin_client, cover_upload=upload(b"nope"), remove_cover="on").content.decode()
    assert "Choose a JPEG, PNG or WebP picture." in body
    assert BOTH not in body


def test_remove_clears_every_cover_field_and_the_sample_flag(admin_client):
    with_cover(cover_is_sample=True)
    assert post(admin_client, remove_cover="on").status_code == 302
    after = stored()
    assert after.cover_large is None and after.cover_small is None
    assert (after.cover_width, after.cover_height) == (0, 0)
    assert (after.cover_small_width, after.cover_small_height) == (0, 0)
    assert after.cover_is_sample is False
    assert current_theme().cover is None
    assert admin_client.get("/brand/cover/small.jpg").status_code == 404


def test_a_new_focus_alone_keeps_the_bytes_and_clears_the_sample_flag(admin_client):
    with_cover(cover_is_sample=True)
    before = bytes(stored().cover_large)
    assert post(admin_client, cover_focus="top").status_code == 302
    after = stored()
    assert (after.cover_focus, after.cover_is_sample, bytes(after.cover_large)) == ("top", False, before)
    assert current_theme().cover.position == "center top"


def test_the_same_focus_keeps_the_sample_flag(admin_client):
    with_cover(cover_is_sample=True)
    assert post(admin_client, cover_focus="middle").status_code == 302
    assert stored().cover_is_sample is True


def test_a_post_without_cover_fields_keeps_the_cover(admin_client):
    with_cover(cover_is_sample=True, cover_focus="bottom")
    before = bytes(stored().cover_large)
    assert post(admin_client, club_name="Renamed").status_code == 302
    after = stored()
    assert (after.club_name, bytes(after.cover_large), after.cover_focus) == ("Renamed", before, "bottom")
    assert after.cover_is_sample is True


def test_an_upload_with_a_focus_uses_it_and_clears_the_sample_flag(admin_client):
    with_cover(cover_is_sample=True)
    assert post(admin_client, cover_upload=upload(), cover_focus="bottom").status_code == 302
    after = stored()
    assert (after.cover_focus, after.cover_is_sample) == ("bottom", False)


def test_an_upload_keeps_the_stored_focus_when_none_is_sent(admin_client):
    with_cover(cover_focus="top")
    assert post(admin_client, cover_upload=upload()).status_code == 302
    assert stored().cover_focus == "top"


@pytest.mark.django_db(transaction=True)
def test_the_cover_is_processed_before_the_save_transaction_opens(admin_client, monkeypatch):
    from signups import pictures

    real, seen = pictures.process, []

    def watched(data):
        seen.append(connection.in_atomic_block)
        return real(data)

    monkeypatch.setattr(pictures, "process", watched)
    assert post(admin_client, cover_upload=upload()).status_code == 302
    assert seen == [False]
    assert stored().cover_width
    response = post(admin_client, cover_upload=upload(b"nope"))
    assert seen == [False, False]
    assert "Choose a JPEG, PNG or WebP picture." in response.content.decode()


def viewer(client, *codenames):
    user = User.objects.create_user("viewer", password="x", is_staff=True)
    user.user_permissions.add(
        *Permission.objects.filter(content_type__app_label="theming", codename__in=codenames)
    )
    client.force_login(user)
    return client


def test_view_only_organisers_see_the_previews_but_no_inputs(client):
    with_cover()
    body = viewer(client, "view_appearance").get(CHANGE_URL, **EN).content.decode()
    assert "cover-frame" in body and "On wide screens" in body and "On phones" in body
    for name in INPUTS:
        assert f'name="{name}"' not in body, name
    assert ">None<" not in body
    Appearance.objects.update(cover_width=0)
    cache.clear()
    assert "cover-frame" not in client.get(CHANGE_URL, **EN).content.decode()


def test_an_upload_by_a_view_only_organiser_is_not_processed(client, monkeypatch):
    from signups import pictures

    Appearance.load()
    monkeypatch.setattr(pictures, "process", lambda data: pytest.fail("processed"))
    response = post(viewer(client, "view_appearance"), cover_upload=upload())
    assert response.status_code == 403


def test_an_organiser_who_may_change_sees_the_cover_fields(admin_client):
    body = admin_client.get(CHANGE_URL, **EN).content.decode()
    for name in ("cover_upload", "cover_focus", "logo_upload"):
        assert f'name="{name}"' in body
    assert 'accept="image/jpeg,image/png,image/webp"' in body
    assert "Cover picture" in body and "up to 20 MB" in body
    for absent in ("remove_cover", "cover-frame", "admin-picture.js"):
        assert absent not in body
    with_cover()
    body = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert 'name="remove_cover"' in body and "Remove cover picture" in body
    assert 'name="cover_focus"' in body


def test_the_previews_show_the_small_file_with_the_focus(admin_client):
    with_cover(cover_focus="top")
    body = admin_client.get(CHANGE_URL, **EN).content.decode()
    small = current_theme().cover.small_url
    assert body.count(f'src="{small}"') == 2
    assert body.count("object-position: center top") == 2
    assert "Open the home page" in body and 'target="_blank"' in body and 'rel="noopener"' in body
    assert "aspect-ratio: 4.5 / 1" in body or "aspect-ratio:4.5 / 1" in body
    assert "2.9 / 1" in body


def test_the_script_is_included_with_the_data_attributes_only_when_there_is_a_cover(admin_client):
    body = admin_client.get(CHANGE_URL, **EN).content.decode()
    assert "admin-picture.js" not in body
    with_cover()
    body = admin_client.get(CHANGE_URL, **EN).content.decode()
    tag = re.search(r"<script[^>]*admin-picture\.js[^>]*>", body).group(0)
    assert 'data-focus="id_cover_focus"' in tag
    assert 'data-frames=".cover-frame img"' in tag


def test_the_change_page_selects_no_picture_bytes(admin_client):
    with_cover()
    with CaptureQueriesContext(connection) as queries:
        assert admin_client.get(CHANGE_URL, **EN).status_code == 200
    assert selected_blobs(queries) == set()


def test_the_script_stays_small_and_reads_its_options_from_data_attributes():
    text = (Path(__file__).resolve().parent.parent / "signups/static/signups/admin-picture.js").read_text()
    assert len(text.encode()) < 1024
    assert "document.currentScript.dataset" in text
    assert "id_picture_focus" in text and ".picture-frame img" in text


def test_an_empty_focus_means_unchanged(admin_client):
    with_cover(cover_focus="top", cover_is_sample=True)
    assert post(admin_client, cover_focus="").status_code == 302
    after = stored()
    assert (after.cover_focus, after.cover_is_sample) == ("top", True)
