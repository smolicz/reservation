"""Round 60, task 1: the question on the session, the answer on the sign-up, the admin and
the purge (Rulings 1602, 1603, 1606, 1613, 1621, 1625, 1627, 1628, 1632, 1650a-1650c)."""
import importlib
import json
import re
from datetime import datetime, time, timedelta
from io import StringIO

import pytest
from django.contrib.admin.models import LogEntry
from django.core.management import call_command
from django.db import connection, models
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone, translation

from signups.admin import COPIED_FIELDS, SignupAdmin, SignupInline
from signups.models import Session, Signup
from tests.factories import make_session, make_signup
from tests.test_admin import EN, change_url, session_post

pytestmark = pytest.mark.django_db
SECRET = "Nut allergy, carries an EpiPen"


def ago(**delta):
    return timezone.now() - timedelta(**delta)


def ending(end) -> Session:
    """A session of two hours that ends at this moment."""
    return make_session(starts_at=end - timedelta(hours=2), ends_at=end, question="Allergies?")


def ended(**delta) -> Session:
    """A session of two hours that ended this long ago."""
    return ending(ago(**delta).replace(microsecond=0))


def midnight():
    """The start of today on the club's clock."""
    return timezone.make_aware(datetime.combine(timezone.localdate(), time.min))


def ended_today() -> Session:
    """Over, ending as today began: its answers are kept until tonight (Ruling 1663)."""
    return ending(midnight())


def ended_yesterday() -> Session:
    """Ending a second before today began: its answers have expired (Ruling 1663)."""
    return ending(midnight() - timedelta(seconds=1))


# ---- the fields (Rulings 1602, 1603, 1613, 1625, 1632) ----

def test_the_question_on_the_session():
    field = Session._meta.get_field("question")
    assert isinstance(field, models.CharField) and not isinstance(field, models.TextField)
    assert (field.max_length, field.blank, field.default) == (200, True, "")
    with translation.override("en"):
        assert str(field.verbose_name) == "question for families"
        assert str(field.help_text) == (
            "Optional. Families can answer it when they sign up, for example about allergies. "
            "Answers are deleted the day after the session."
        )
    assert make_session().question == ""


def test_the_answer_on_the_signup():
    field = Signup._meta.get_field("answer")
    assert isinstance(field, models.TextField)
    assert (field.max_length, field.blank, field.default) == (500, True, "")
    with translation.override("en"):
        assert str(field.verbose_name) == "answer"
    assert make_signup(make_session()).answer == ""


def test_the_migration_is_0016_adds_both_fields_and_nothing_else():
    migration = importlib.import_module("signups.migrations.0016_session_question_signup_answer").Migration
    assert migration.dependencies == [("signups", "0015_signup_arrived_at")]
    added = sorted((op.model_name, op.name, op.field.default) for op in migration.operations)
    assert added == [("session", "question", ""), ("signup", "answer", "")]
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


# ---- when answers expire (Ruling 1627) ----

def test_answers_expire_at_the_midnight_after_the_end():
    # Ruling 1663 (was 24 hours after the end): at the end of the session's day, local time.
    s = make_session()
    the_day_after = timezone.make_aware(datetime.combine(timezone.localdate(s.ends_at) + timedelta(days=1), time.min))
    assert not s.answers_expired(now=s.ends_at)
    assert not s.answers_expired(now=the_day_after - timedelta(seconds=1))
    assert s.answers_expired(now=the_day_after)
    assert s.answers_expired(now=s.ends_at + timedelta(days=30))


def test_answers_expired_reads_the_clock_without_a_moment():
    assert not ended_today().answers_expired()
    assert ended_yesterday().answers_expired()
    assert not make_session().answers_expired()


def test_a_called_off_session_expires_like_any_other():
    s = ended_yesterday()
    Session.objects.filter(pk=s.pk).update(cancelled_at=s.starts_at - timedelta(days=1))
    s.refresh_from_db()
    assert s.answers_expired() and not ended_today().answers_expired()


# ---- the session's form (Rulings 1602, 1621) ----

def test_the_question_is_last_in_places_and_fee(admin_client):
    response = admin_client.get(change_url(make_session()), **EN)
    with translation.override("en"):
        groups = [(str(name), list(options["fields"])) for name, options in response.context["adminform"].fieldsets]
    assert groups[2] == ("Places and fee", ["max_people", "fee_text", "question"])
    assert [name for name, _fields in groups] == ["What and where", "When", "Places and fee", "Picture"]
    html = response.content.decode()
    assert '<label for="id_question">Question for families:</label>' in html
    assert '<input type="text" name="question" class="vTextField" maxlength="200"' in html
    assert "Answers are deleted the day after the session." in html


def test_the_question_is_saved_from_the_form(admin_client):
    s = make_session()
    response = admin_client.post(change_url(s), session_post(s, question="  Allergies?  "), **EN)
    assert response.status_code == 302
    assert Session.objects.get(pk=s.pk).question == "Allergies?"


def test_copy_and_repeat_take_the_question():
    assert COPIED_FIELDS[-1] == "question"


def test_a_copys_add_form_has_the_question(admin_client):
    source = make_session(question="Allergies, or anything we should know?")
    response = admin_client.get(f"{reverse('admin:signups_session_add')}?copy_from={source.pk}", **EN)
    assert response.context["adminform"].form.initial["question"] == "Allergies, or anything we should know?"
    assert 'value="Allergies, or anything we should know?"' in response.content.decode()


# ---- the sign-up table on the session page (Rulings 1604, 1627, 1634, 1650a, 1650b) ----

def answer_row(index, signup, **changes):
    """A row of the sign-up table as the browser posts it, with the answer box."""
    loaded = {
        "name": signup.name, "email": signup.email, "adults": signup.adults,
        "children": signup.children, "status": signup.status,
        "late_cancel": signup.late_cancel, "no_show": signup.no_show, "answer": signup.answer,
    }
    shown = {"id": signup.pk, "session": signup.session_id, **loaded, **changes}
    data = {f"signups-{index}-{k}": v for k, v in shown.items() if v is not False}
    data.update({f"initial-signups-{index}-{k}": v for k, v in loaded.items()})
    return data


def with_rows(data, *rows):
    data.update({"signups-TOTAL_FORMS": len(rows), "signups-INITIAL_FORMS": len(rows)})
    for one in rows:
        data.update(one)
    return data


def inline_fields(response) -> list[str]:
    [inline] = response.context["inline_admin_formsets"]
    return list(inline.formset.form.base_fields)


def test_the_table_has_the_answer_last_when_the_session_asks(admin_client):
    s = make_session(question="Allergies?")
    signup = make_signup(s, answer=SECRET)
    response = admin_client.get(change_url(s), **EN)
    assert inline_fields(response)[-1] == "answer"
    html = response.content.decode()
    assert f'name="signups-0-answer" cols="40" rows="2" class="vLargeTextField" maxlength="500" aria-label="Answer"' in html
    assert f">\n{SECRET}</textarea>" in html
    assert signup.pk


def test_without_a_question_or_an_answer_the_table_is_as_before(admin_client):
    s = make_session()
    make_signup(s)
    response = admin_client.get(change_url(s), **EN)
    assert "answer" not in inline_fields(response)
    assert "signups-0-answer" not in response.content.decode()
    assert SignupInline.fields[:7] == ["name", "email", "adults", "children", "status", "late_cancel", "no_show"]


def test_with_the_question_removed_the_answers_stay_editable(admin_client):
    # Ruling 1634: the organisers can clear them in the table.
    s = make_session()
    signup = make_signup(s, answer=SECRET)
    response = admin_client.get(change_url(s), **EN)
    assert inline_fields(response)[-1] == "answer"
    data = with_rows(session_post(s), answer_row(0, signup, answer=""))
    assert admin_client.post(change_url(s), data, **EN).status_code == 302
    assert Signup.objects.get(pk=signup.pk).answer == ""


def test_an_answer_given_by_phone_is_typed_into_the_table(admin_client):
    s = make_session(question="Allergies?")
    signup = make_signup(s)
    data = with_rows(session_post(s, question="Allergies?"), answer_row(0, signup, answer="  Gluten\r\nand nuts  "))
    response = admin_client.post(change_url(s), data, **EN)
    assert response.status_code == 302
    assert Signup.objects.get(pk=signup.pk).answer == "Gluten\nand nuts"


def test_the_table_checks_the_length_with_line_breaks_counted_once(admin_client):
    s = make_session(question="Allergies?")
    signup = make_signup(s)
    fits = "a" * 249 + "\r\n" + "b" * 250  # 501 characters as posted, 500 as kept
    data = with_rows(session_post(s, question="Allergies?"), answer_row(0, signup, answer=fits))
    assert admin_client.post(change_url(s), data, **EN).status_code == 302
    assert len(Signup.objects.get(pk=signup.pk).answer) == 500
    signup.refresh_from_db()
    data = with_rows(session_post(s, question="Allergies?"), answer_row(0, signup, answer="c" * 501))
    response = admin_client.post(change_url(s), data, **EN)
    assert response.status_code == 200
    assert "Ensure this value has at most 500 characters (it has 501)." in response.content.decode()


def test_once_expired_the_table_leaves_the_answer_out(admin_client):
    s = ended_yesterday()
    make_signup(s, answer=SECRET)
    response = admin_client.get(change_url(s), **EN)
    assert "answer" not in inline_fields(response)
    assert SECRET not in response.content.decode()


def expire(s) -> None:
    """Move the session's end to before today began, as if the day had passed."""
    end = midnight() - timedelta(hours=1)
    Session.objects.filter(pk=s.pk).update(ends_at=end, starts_at=end - timedelta(hours=2))


def test_a_page_loaded_before_the_expiry_cannot_write_the_answer_back(admin_client):
    s = ended_today()
    signup = make_signup(s, answer=SECRET)
    stale = with_rows(session_post(s, question="Allergies?"), answer_row(0, signup, name="Renamed"))
    # The day passes and the purge clears the answer while the page is open.
    expire(s)
    call_command("purge_old_signups", stdout=StringIO())
    assert admin_client.post(change_url(s), stale, **EN).status_code == 302
    saved = Signup.objects.get(pk=signup.pk)
    assert (saved.name, saved.answer) == ("Renamed", "")


@pytest.fixture
def purged_behind_the_page(monkeypatch):
    """The purge clears the answers after the page's save read the sign-up, before it writes."""
    from signups import admin as signup_admin

    original = signup_admin._prepare_for_save

    def purge_then_prepare(signup, is_new):
        Signup.objects.update(answer="")
        original(signup, is_new)

    monkeypatch.setattr(signup_admin, "_prepare_for_save", purge_then_prepare)


def test_an_expired_answer_read_by_the_save_is_never_written(admin_client, purged_behind_the_page):
    s = ended_yesterday()
    signup = make_signup(s, answer=SECRET)
    data = with_rows(session_post(s, question="Allergies?"), answer_row(0, signup, name="Renamed"))
    assert admin_client.post(change_url(s), data, **EN).status_code == 302
    saved = Signup.objects.get(pk=signup.pk)
    assert (saved.name, saved.answer) == ("Renamed", "")


# ---- the sign-up's own page (Rulings 1604, 1627, 1650a, 1650b) ----

def signup_page(signup):
    return reverse("admin:signups_signup_change", args=[signup.pk])


def answer_post(signup, **changes):
    loaded = {
        "session": signup.session_id, "name": signup.name, "email": signup.email,
        "adults": signup.adults, "children": signup.children, "status": signup.status,
        "late_cancel": signup.late_cancel, "no_show": signup.no_show, "answer": signup.answer,
    }
    data = {k: v for k, v in {**loaded, **changes}.items() if v is not False}
    data.update({f"initial-{k}": v for k, v in loaded.items()})
    return data


def test_the_signups_page_has_the_answer_last(admin_client):
    signup = make_signup(make_session(question="Allergies?"), answer=SECRET)
    response = admin_client.get(signup_page(signup), **EN)
    form = response.context["adminform"].form
    assert list(form.base_fields)[-1] == "answer"
    html = response.content.decode()
    assert '<label for="id_answer">Answer:</label>' in html
    assert 'name="answer" cols="40" rows="2" class="vLargeTextField" maxlength="500" id="id_answer"' in html
    assert SignupAdmin.fields[-1] == "answer"


def test_the_signups_page_saves_the_answer(admin_client):
    signup = make_signup(make_session(question="Allergies?"))
    response = admin_client.post(signup_page(signup), answer_post(signup, answer=SECRET), **EN)
    assert response.status_code == 302
    assert Signup.objects.get(pk=signup.pk).answer == SECRET


def test_the_signups_page_without_a_question_or_an_answer_has_no_box(admin_client):
    signup = make_signup(make_session())
    response = admin_client.get(signup_page(signup), **EN)
    assert "answer" not in response.context["adminform"].form.base_fields
    assert "id_answer" not in response.content.decode()
    add = admin_client.get(reverse("admin:signups_signup_add"), **EN)
    assert "answer" not in add.context["adminform"].form.base_fields


def test_once_expired_the_signups_page_leaves_the_answer_out(admin_client):
    signup = make_signup(ended_yesterday(), answer=SECRET)
    response = admin_client.get(signup_page(signup), **EN)
    assert "answer" not in response.context["adminform"].form.base_fields
    assert SECRET not in response.content.decode()


def test_a_signups_page_loaded_before_the_expiry_cannot_write_the_answer_back(admin_client):
    s = ended_today()
    signup = make_signup(s, answer=SECRET)
    stale = answer_post(signup, name="Renamed")
    expire(s)
    assert admin_client.post(signup_page(signup), stale, **EN).status_code == 302
    # Not yet purged: the stored answer stays as it was, and nothing wrote it.
    saved = Signup.objects.get(pk=signup.pk)
    assert (saved.name, saved.answer) == ("Renamed", SECRET)
    signup.refresh_from_db()
    Signup.objects.filter(pk=signup.pk).update(answer="")
    assert admin_client.post(signup_page(signup), answer_post(signup, name="Again"), **EN).status_code == 302
    assert Signup.objects.get(pk=signup.pk).answer == ""


def test_an_expired_answer_read_by_the_pages_save_is_never_written(admin_client, purged_behind_the_page):
    signup = make_signup(ended_yesterday(), answer=SECRET)
    assert admin_client.post(signup_page(signup), answer_post(signup, name="Renamed"), **EN).status_code == 302
    saved = Signup.objects.get(pk=signup.pk)
    assert (saved.name, saved.answer) == ("Renamed", "")


def test_a_viewer_reads_the_answer_escaped_with_its_line_breaks(client):
    from django.contrib.auth.models import Permission, User

    viewer = User.objects.create_user("viewer", password="unused", is_staff=True)
    viewer.user_permissions.add(*Permission.objects.filter(codename__in=["view_signup", "view_session"]))
    client.force_login(viewer)
    signup = make_signup(make_session(question="<b>Q</b>"), answer="<script>alert(1)</script>\nline two")
    html = client.get(signup_page(signup), **EN).content.decode()
    assert "&lt;script&gt;alert(1)&lt;/script&gt;<br>line two" in html
    assert "<script>alert(1)" not in html


# ---- the history (Ruling 1605) ----

def change_messages() -> str:
    return " ".join(f"{entry.object_repr} {entry.change_message} {entry.get_change_message()}"
                    for entry in LogEntry.objects.all())


def test_the_history_names_the_field_never_the_answer(admin_client):
    s = make_session(question="Allergies?")
    signup = make_signup(s)
    data = with_rows(session_post(s, question="Allergies?"), answer_row(0, signup, answer=SECRET))
    assert admin_client.post(change_url(s), data, **EN).status_code == 302
    signup.refresh_from_db()
    assert admin_client.post(signup_page(signup), answer_post(signup, answer=SECRET + " too"), **EN).status_code == 302
    new = {
        "signups-1-name": "By phone", "signups-1-email": "", "signups-1-adults": 1,
        "signups-1-children": 0, "signups-1-status": "confirmed", "signups-1-answer": "Lactose " + SECRET,
        "signups-1-session": s.pk,
    }
    signup.refresh_from_db()
    data = with_rows(session_post(s, question="Allergies?"), answer_row(0, signup), new)
    data["signups-INITIAL_FORMS"] = 1
    assert admin_client.post(change_url(s), data, **EN).status_code == 302
    assert Signup.objects.filter(answer="Lactose " + SECRET).exists()
    messages = change_messages()
    assert LogEntry.objects.count() == 3
    assert "Nut allergy" not in messages and "EpiPen" not in messages and "Lactose" not in messages
    entries = [json.loads(entry.change_message) for entry in LogEntry.objects.order_by("pk")]
    assert {"changed": {"name": "sign-up", "object": str(signup), "fields": ["Answer"]}} in entries[0]
    assert {"added": {"name": "sign-up", "object": "By phone (1+0)"}} in entries[2]
    assert entries[1] == [{"changed": {"fields": ["Answer"]}}]


# ---- the purge (Rulings 1606, 1628) ----

def purge() -> list[str]:
    out = StringIO()
    call_command("purge_old_signups", stdout=out)
    return out.getvalue().splitlines()


def test_the_purge_clears_the_answers_of_sessions_that_ended_before_today():
    old = ended_yesterday()
    gone = [make_signup(old, answer=SECRET), make_signup(old, answer="x", status=Signup.Status.CANCELLED),
            make_signup(old, answer="y", status=Signup.Status.WAITING)]
    make_signup(old)  # no answer
    recent = ended_today()
    kept = make_signup(recent, answer=SECRET)
    coming = make_signup(make_session(question="Allergies?"), answer=SECRET)
    assert purge() == ["Cleared 3 answers.", "Deleted 0 sign-ups."]
    assert [Signup.objects.get(pk=s.pk).answer for s in gone] == ["", "", ""]
    assert Signup.objects.get(pk=kept.pk).answer == SECRET and Signup.objects.get(pk=coming.pk).answer == SECRET
    assert Signup.objects.filter(session=old).count() == 4  # the sign-ups stay for the year
    assert purge() == ["Cleared 0 answers.", "Deleted 0 sign-ups."]


def test_the_purge_clears_with_one_update_of_the_rows_with_an_answer_then_deletes():
    old = ended_yesterday()
    make_signup(old, answer=SECRET)
    ancient = ended(days=400)
    make_signup(ancient, answer=SECRET)
    make_signup(ancient)
    with CaptureQueriesContext(connection) as captured:
        lines = purge()
    assert lines == ["Cleared 2 answers.", "Deleted 2 sign-ups."]
    statements = [q["sql"] for q in captured.captured_queries if not q["sql"].startswith(("SAVEPOINT", "RELEASE"))]
    updates = [sql for sql in statements if sql.startswith("UPDATE")]
    assert len(updates) == 1 and '"answer"' in updates[0]
    assert re.search(r'NOT \((U0|"signups_signup")\."answer" = \'\'\)', updates[0])  # only the rows with one
    first_delete = next(i for i, sql in enumerate(statements) if sql.startswith("DELETE"))
    assert statements.index(updates[0]) < first_delete


def test_the_purge_says_deleted_word_for_word_as_before(capsys):
    make_signup(ended(days=400))
    call_command("purge_old_signups")
    assert capsys.readouterr().out == "Cleared 0 answers.\nDeleted 1 sign-ups.\n"
