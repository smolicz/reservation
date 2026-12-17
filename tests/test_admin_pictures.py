import re
from pathlib import Path

import pytest
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from signups.models import Session, SessionPicture
from tests.factories import jpeg_bytes, make_picture, make_session, make_signup
from tests.test_admin import EN, change_url, session_post

pytestmark = pytest.mark.django_db
ADD = "admin:signups_session_add"


def upload(name="photo.jpg", data=None):
    return SimpleUploadedFile(name, data or jpeg_bytes(), content_type="image/jpeg")


def new_post(**changes):
    s = make_session()
    data = session_post(s, title="Brand new", **changes)
    s.delete()
    return data


def test_add_page_has_picture_section_without_remove_or_preview(admin_client):
    body = admin_client.get(reverse(ADD), **EN).content.decode()
    for text in ("Picture", "Description of the picture", "Focus", "id_picture_upload",
                 'accept="image/jpeg,image/png,image/webp"', "Which part stays visible"):
        assert text in body
    assert "id_remove_picture" not in body
    assert "picture-frame" not in body and "admin-picture.js" not in body


def test_upload_on_add_page_creates_session_and_picture(admin_client):
    data = new_post(picture_upload=upload(), picture_description="Kids playing", picture_focus="top")
    r = admin_client.post(reverse(ADD), data, **EN)
    assert r.status_code == 302
    pic = SessionPicture.objects.get(session__title="Brand new")
    assert (pic.description, pic.focus, pic.small_width) == ("Kids playing", "top", 640)


def test_add_without_upload_makes_no_picture(admin_client):
    admin_client.post(reverse(ADD), new_post(picture_description="x"), **EN)
    assert Session.objects.filter(title="Brand new").exists()
    assert not SessionPicture.objects.exists()


def test_change_page_without_picture_has_no_remove_or_preview(admin_client):
    s = make_session()
    body = admin_client.get(change_url(s), **EN).content.decode()
    assert "id_picture_upload" in body
    assert "id_remove_picture" not in body
    assert "picture-frame" not in body and "admin-picture.js" not in body


def test_change_page_with_picture_shows_frames_script_and_remove(admin_client):
    s = make_session()
    make_picture(s, focus="bottom")
    body = admin_client.get(change_url(s), **EN).content.decode()
    # Two frames since round 91: a list row on a phone shows no picture (Rulings 4602, 4632).
    assert body.count('class="picture-frame') == 2
    for caption in ("On the session page", "In the list on larger screens"):
        assert caption in body
    assert "In the list on phones" not in body and "picture-frame-strip" not in body
    assert f"/s/{s.public_id}/picture/small.jpg?v=" in body
    assert "/picture/large.jpg" not in body
    assert "object-position: center bottom" in body
    assert 'alt=""' in body
    assert "admin-picture.js" in body and "id_remove_picture" in body


def test_change_page_never_reads_picture_bytes(admin_client):
    s = make_session()
    make_picture(s)
    with CaptureQueriesContext(connection) as ctx:
        assert admin_client.get(change_url(s), **EN).status_code == 200
    read = [q["sql"] for q in ctx.captured_queries if '"signups_sessionpicture"' in q["sql"]]
    assert len(read) == 1, read  # the form, fieldsets, previews and page share one answer
    assert '"small_width"' in read[0]
    assert not re.search(r'"signups_sessionpicture"\."(large|small)"', read[0]), read[0]


def test_failed_save_reads_the_picture_once(admin_client):
    s = make_session()
    make_picture(s)
    with CaptureQueriesContext(connection) as ctx:
        r = admin_client.post(change_url(s), session_post(s, picture_upload=upload(data=b"not a picture")), **EN)
    assert r.status_code == 200
    read = [q["sql"] for q in ctx.captured_queries if '"signups_sessionpicture"' in q["sql"]]
    assert len(read) == 1, read


def test_change_page_initial_values_come_from_picture(admin_client):
    s = make_session()
    make_picture(s, description="A hall", focus="top")
    body = admin_client.get(change_url(s), **EN).content.decode()
    assert 'value="A hall"' in body
    assert '<option value="top" selected>' in body


def test_upload_on_change_page_replaces_picture(admin_client):
    s = make_session()
    old = make_picture(s, size=(1200, 800), description="old", focus="top")
    new = jpeg_bytes((900, 900), "#e76f51")
    r = admin_client.post(change_url(s), session_post(s, picture_upload=upload(data=new), picture_description="new"), **EN)
    assert r.status_code == 302
    pic = SessionPicture.objects.get(session=s)
    assert pic.description == "new" and pic.focus == "top"  # empty focus means unchanged
    assert pic.width == 900 and pic.updated_at > old.updated_at
    assert SessionPicture.objects.count() == 1


def test_remove_deletes_picture(admin_client):
    s = make_session()
    make_picture(s)
    r = admin_client.post(change_url(s), session_post(s, remove_picture="on"), **EN)
    assert r.status_code == 302
    assert not SessionPicture.objects.filter(session=s).exists()


def test_upload_and_remove_together_keeps_the_upload(admin_client):
    s = make_session()
    make_picture(s, size=(1200, 800))
    new = jpeg_bytes((900, 900))
    admin_client.post(change_url(s), session_post(s, remove_picture="on", picture_upload=upload(data=new)), **EN)
    assert SessionPicture.objects.get(session=s).width == 900


def test_description_and_focus_only_update_leaves_updated_at(admin_client):
    s = make_session()
    pic = make_picture(s)
    before = SessionPicture.objects.get(pk=pic.pk)
    r = admin_client.post(
        change_url(s), session_post(s, picture_description="New words", picture_focus="bottom"), **EN
    )
    assert r.status_code == 302
    after = SessionPicture.objects.get(session=s)
    assert (after.description, after.focus) == ("New words", "bottom")
    assert after.updated_at == before.updated_at
    assert bytes(after.small) == bytes(before.small)


def test_a_form_without_the_description_keeps_it(admin_client):
    """A caller that leaves the field out means "unchanged", as with the focus."""
    s = make_session()
    make_picture(s, description="A hall", focus="top")
    data = session_post(s, picture_focus="bottom")
    data.pop("picture_description", None)
    assert admin_client.post(change_url(s), data, **EN).status_code == 302
    after = SessionPicture.objects.get(session=s)
    assert (after.description, after.focus) == ("A hall", "bottom")


def test_a_new_upload_without_the_description_field_keeps_it(admin_client):
    s = make_session()
    make_picture(s, description="A hall", focus="top")
    data = session_post(s, picture_upload=upload(data=jpeg_bytes((900, 900), "#e76f51")))
    data.pop("picture_description", None)
    data.pop("picture_focus", None)
    assert admin_client.post(change_url(s), data, **EN).status_code == 302
    after = SessionPicture.objects.get(session=s)
    assert (after.description, after.focus, after.width) == ("A hall", "top", 900)


def test_an_emptied_description_is_saved_empty(admin_client):
    s = make_session()
    make_picture(s, description="A hall")
    assert admin_client.post(change_url(s), session_post(s, picture_description=""), **EN).status_code == 302
    assert SessionPicture.objects.get(session=s).description == ""


def test_description_and_focus_without_picture_are_ignored(admin_client):
    s = make_session()
    r = admin_client.post(change_url(s), session_post(s, picture_description="x", picture_focus="top"), **EN)
    assert r.status_code == 302
    assert not SessionPicture.objects.exists()


def test_bad_file_shows_error_and_saves_nothing(admin_client):
    s = make_session()
    bad = SimpleUploadedFile("x.jpg", b"this is not a picture", content_type="image/jpeg")
    r = admin_client.post(change_url(s), session_post(s, title="Changed title", picture_upload=bad), **EN)
    assert r.status_code == 200
    assert "Choose a JPEG, PNG or WebP picture." in r.content.decode()
    assert "errorlist" in r.content.decode()
    s.refresh_from_db()
    assert s.title == "Play afternoon"
    assert not SessionPicture.objects.exists()


def test_bad_file_on_add_page_saves_no_session(admin_client):
    bad = SimpleUploadedFile("x.jpg", b"nope", content_type="image/jpeg")
    r = admin_client.post(reverse(ADD), new_post(picture_upload=bad), **EN)
    assert r.status_code == 200
    assert not Session.objects.filter(title="Brand new").exists()


def test_too_small_picture_error_is_shown(admin_client):
    s = make_session()
    small = upload(data=jpeg_bytes((100, 100)))
    r = admin_client.post(change_url(s), session_post(s, picture_upload=small), **EN)
    assert "at least 480 × 270 pixels" in r.content.decode()


def test_oversize_file_is_refused_before_reading(admin_client, monkeypatch):
    from signups import pictures

    monkeypatch.setattr(pictures, "MAX_UPLOAD_BYTES", 10)
    monkeypatch.setattr(
        pictures, "process", lambda data: pytest.fail("a file over the limit must not be processed")
    )
    s = make_session()
    r = admin_client.post(change_url(s), session_post(s, picture_upload=upload()), **EN)
    assert r.status_code == 200
    assert "at most 20 MB" in r.content.decode()


@pytest.mark.django_db(transaction=True)
def test_the_picture_is_processed_before_the_save_transaction_opens(admin_client, monkeypatch):
    """SQLite takes its write lock when the transaction begins (IMMEDIATE), so Pillow's
    work inside it would make every member's sign-up wait, or fail after 5 seconds."""
    from signups import pictures

    real, seen = pictures.process, []

    def watched(data):
        seen.append(connection.in_atomic_block)
        return real(data)

    monkeypatch.setattr(pictures, "process", watched)
    s = make_session()
    r = admin_client.post(change_url(s), session_post(s, picture_upload=upload()), **EN)
    assert r.status_code == 302
    assert seen == [False]
    assert SessionPicture.objects.filter(session=s).exists()
    r = admin_client.post(change_url(s), session_post(s, picture_upload=upload(data=b"nope")), **EN)
    assert seen == [False, False]
    assert "Choose a JPEG, PNG or WebP picture." in r.content.decode()


def test_an_upload_without_permission_is_not_processed(client, monkeypatch):
    from django.contrib.auth.models import Permission, User

    from signups import pictures

    monkeypatch.setattr(pictures, "process", lambda data: pytest.fail("processed"))
    viewer = User.objects.create_user("viewer", password="x", is_staff=True)
    viewer.user_permissions.add(Permission.objects.get(codename="view_session", content_type__app_label="signups"))
    client.force_login(viewer)
    s = make_session()
    r = client.post(change_url(s), session_post(s, picture_upload=upload()), **EN)
    assert r.status_code == 403


def test_view_only_organisers_see_the_previews_but_no_picture_fields(client):
    from django.contrib.auth.models import Permission, User

    viewer = User.objects.create_user("viewer", password="x", is_staff=True)
    viewer.user_permissions.add(Permission.objects.get(codename="view_session", content_type__app_label="signups"))
    client.force_login(viewer)
    s = make_session()
    make_picture(s, description="A hall")
    body = client.get(change_url(s), **EN).content.decode()
    assert "picture-previews" in body
    for absent in ("Picture upload", "Picture description", "Picture focus", "Remove picture", ">None<"):
        assert absent not in body, absent
    plain = make_session()
    assert "picture-previews" not in client.get(change_url(plain), **EN).content.decode()


def test_the_focus_preview_also_follows_the_choice_shown_on_load():
    """After a failed save the browser shows the chosen focus; the frames must agree."""
    script = Path(__file__).resolve().parent.parent / "signups/static/signups/admin-picture.js"
    text = script.read_text()
    assert re.search(r"addEventListener\(\"change\", (\w+)\)", text)
    name = re.search(r"addEventListener\(\"change\", (\w+)\)", text).group(1)
    assert re.search(rf"\n\s*{name}\(\);", text)


def test_picture_changes_send_no_mail(admin_client):
    s = make_session()
    make_signup(s)
    for changes in (
        {"picture_upload": upload()},
        {"picture_description": "d", "picture_focus": "top"},
        {"picture_upload": upload(data=jpeg_bytes((900, 900)))},
        {"remove_picture": "on"},
    ):
        r = admin_client.post(change_url(s), session_post(s, **changes), **EN)
        assert r.status_code == 302
    assert mail.outbox == []


def test_time_change_still_mails_alongside_a_picture(admin_client):
    s = make_session()
    make_signup(s)
    admin_client.post(change_url(s), session_post(s, place="Hall B", picture_upload=upload()), **EN)
    assert len(mail.outbox) == 1


def test_script_is_small():
    script = Path(__file__).resolve().parent.parent / "signups/static/signups/admin-picture.js"
    assert 0 < script.stat().st_size < 1024
