"""Round 60, task 3: the answer on the family's manage page and on the list at the door
(Rulings 1604, 1607, 1608, 1610, 1626, 1627, 1629, 1634, 1635, 1650g-1650j)."""
import re
from datetime import datetime, time, timedelta

import pytest
from django.core import mail
from django.db import connection
from django.templatetags.static import static
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups import services
from signups.forms import ManageForm
from signups.models import Session, Signup
from tests.factories import make_session, make_signup

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
QUESTION = "Allergies, or anything we should know?"
SECRET = "Peanut allergy, carries an EpiPen"
SHEET = f'<link rel="stylesheet" href="{static("signups/answer.css")}">'
CONFIRMED, WAITING, PENDING, CANCELLED = (
    Signup.Status.CONFIRMED, Signup.Status.WAITING, Signup.Status.PENDING, Signup.Status.CANCELLED,
)


def manage_url(signup):
    return reverse("manage", args=[signup.token])


def manage(client, signup):
    response = client.get(manage_url(signup), **EN)
    assert response.status_code == 200
    return response


def update(client, signup, **values):
    data = {"action": "update", "adults": signup.adults, "children": signup.children, **values}
    return client.post(manage_url(signup), data, **EN)


def fresh(signup) -> Signup:
    return Signup.objects.get(pk=signup.pk)


def started(**values) -> Session:
    return make_session(starts_at=timezone.now() - timedelta(minutes=30), question=QUESTION, **values)


def ending(end) -> Session:
    return make_session(starts_at=end - timedelta(hours=2), ends_at=end, question=QUESTION)


def midnight():
    """The start of today on the club's clock."""
    return timezone.make_aware(datetime.combine(timezone.localdate(), time.min))


def ended_today() -> Session:
    """Over, ending as today began: its answers are kept until tonight (Ruling 1663)."""
    return ending(midnight())


def ended_yesterday() -> Session:
    """Ending a second before today began: its answers have expired (Ruling 1663)."""
    return ending(midnight() - timedelta(seconds=1))


# ---- the form (Ruling 1626) ----

def test_the_manage_form_asks_only_when_the_session_does():
    assert list(ManageForm().fields) == ["adults", "children"]
    assert list(ManageForm(session=make_session()).fields) == ["adults", "children"]
    form = ManageForm(session=make_session(question=QUESTION))
    assert list(form.fields) == ["adults", "children", "answer"]
    assert form.fields["answer"].label == QUESTION


# ---- the box on the manage page (Rulings 1604, 1626, 1650h) ----

@pytest.mark.parametrize("status", [CONFIRMED, WAITING, PENDING])
def test_the_box_holds_the_answer_under_the_numbers(client, status):
    signup = make_signup(make_session(question=QUESTION), status=status, answer="Nuts\nand milk")
    html = manage(client, signup).content.decode()
    box = re.search(r'<div class="field answer">.*?</div>', html, re.S).group(0)
    assert '<label for="id_answer">Allergies, or anything we should know?</label>' in box
    assert (
        '<textarea name="answer" cols="40" rows="3" autocomplete="off" spellcheck="false" maxlength="500" '
        'aria-describedby="answer-help" id="id_answer">\nNuts\nand milk</textarea>'
    ) in box
    assert '<p class="hint" id="answer-help">Optional. Only the club&#x27;s organising team sees your answer' in box
    form = re.search(r'<form class="card" method="post" action="#numbers" novalidate>(.*?)</form>', html, re.S).group(1)
    assert form.index('<div class="numbers">') < form.index(box) < form.index('value="update"')
    assert "<h2>Change your sign-up</h2>" in html and "Change the numbers" not in html
    assert html.split("</head>")[0].count(SHEET) == 1


def test_without_a_question_the_page_is_as_before(client):
    signup = make_signup(make_session(), answer=SECRET)
    html = manage(client, signup).content.decode()
    assert "<h2>Change the numbers</h2>" in html
    assert "id_answer" not in html and "answer.css" not in html and SECRET not in html


def test_a_cancelled_signup_shows_no_answer_as_text_but_the_box_to_sign_up_again(client):
    # Ruling 2921: «Sign up again» asks for the numbers and the answer, which starts with the
    # earlier one (it was no box at all before).
    signup = make_signup(make_session(question=QUESTION), status=CANCELLED, answer=SECRET)
    html = manage(client, signup).content.decode()
    assert "answer-given" not in html and SHEET in html
    box = re.search(r'<section id="rejoin">.*?<textarea name="answer"[^>]*>\s*(.*?)</textarea>', html, re.S)
    assert box.group(1) == SECRET


def test_changing_only_the_answer_writes_only_the_answer(client):
    # Free places and a waiting family that fits: a change of numbers would move it up.
    s = make_session(question=QUESTION, max_people=10)
    signup = make_signup(s, adults=1, children=1)
    waiting = make_signup(s, status=WAITING, adults=1, children=0)
    with CaptureQueriesContext(connection) as captured:
        response = update(client, signup, answer="  Gluten\r\nfree ")
    assert response.status_code == 302 and response.url == manage_url(signup) + "?saved=1#saved"
    assert fresh(signup).answer == "Gluten\nfree"
    updates = [q["sql"] for q in captured.captured_queries if q["sql"].startswith("UPDATE")]
    assert len(updates) == 1 and updates[0].startswith('UPDATE "signups_signup" SET "answer" = ')
    assert fresh(waiting).status == WAITING and mail.outbox == []


def test_the_saved_notice_after_the_answer_stays_as_it_is(client):
    signup = make_signup(make_session(question=QUESTION), adults=2, children=1)
    response = client.get(manage_url(signup) + "?saved=1", **EN)
    assert "Saved: " in response.content.decode()


def test_changing_the_numbers_writes_the_answer_with_them(client):
    s = make_session(question=QUESTION, max_people=3)
    signup = make_signup(s, adults=2, children=1)
    waiting = make_signup(s, status=WAITING, adults=1, children=0)
    response = update(client, signup, children=0, answer=SECRET)
    assert response.status_code == 302
    saved = fresh(signup)
    assert (saved.adults, saved.children, saved.answer) == (2, 0, SECRET)
    assert fresh(waiting).status == CONFIRMED  # moved up as before
    assert len(mail.outbox) == 1 and "Peanut" not in mail.outbox[0].body


def test_clearing_the_box_clears_the_answer(client):
    signup = make_signup(make_session(question=QUESTION), answer=SECRET)
    assert update(client, signup, answer="   ").status_code == 302
    assert fresh(signup).answer == ""


def test_a_failed_change_of_numbers_saves_no_answer(client):
    s = make_session(question=QUESTION, max_people=2)
    signup = make_signup(s, adults=1, children=1, answer="Nuts")
    response = update(client, signup, adults=2, answer=SECRET)
    assert response.status_code == 200
    html = response.content.decode()
    assert "There are not enough places left for that many people." in html
    assert fresh(signup).answer == "Nuts"
    assert f"\n{SECRET}</textarea>" in html  # the box keeps what was typed


def test_too_long_is_an_error_at_the_box(client):
    signup = make_signup(make_session(question=QUESTION), answer="Nuts")
    response = update(client, signup, answer="a" * 501)
    assert response.status_code == 200
    html = response.content.decode()
    assert re.search(r"<title>Error: Your sign-up", html)
    assert 'aria-describedby="id_answer_error answer-help" aria-invalid="true" id="id_answer"' in html
    assert '<ul class="errorlist" id="id_answer_error"><li>Please shorten your answer to 500 characters (it has 501).</li></ul>' in html
    assert fresh(signup).answer == "Nuts"


def test_without_a_question_a_save_never_writes_the_answer(client):
    # Ruling 1626: removing the question does not blank the answers on the next save.
    signup = make_signup(make_session(max_people=10), adults=1, children=1, answer=SECRET)
    assert update(client, signup, children=2, answer="").status_code == 302
    saved = fresh(signup)
    assert (saved.children, saved.answer) == (2, SECRET)


def test_the_answer_is_escaped_in_the_box(client):
    signup = make_signup(make_session(question="<i>Q</i>"), answer="</textarea><script>alert(1)</script>")
    html = manage(client, signup).content.decode()
    assert "&lt;/textarea&gt;&lt;script&gt;alert(1)&lt;/script&gt;</textarea>" in html
    assert "<script>alert(1)" not in html and '<label for="id_answer">&lt;i&gt;Q&lt;/i&gt;</label>' in html


def test_the_change_is_closed_once_the_session_has_started(client):
    signup = make_signup(started(), answer="Nuts")
    response = update(client, signup, answer=SECRET)
    assert response.status_code == 200  # the page as it is, changed no more
    assert fresh(signup).answer == "Nuts"
    with pytest.raises(services.SignupClosed):
        services.change_answer(fresh(signup), SECRET)


# ---- the answer as text once the page cannot be changed (Rulings 1626, 1627, 1634) ----

GIVEN = (
    '<dl class="answer-given"><dt>Allergies, or anything we should know?</dt>'
    "<dd>Nuts<br>and &lt;b&gt;milk&lt;/b&gt;</dd></dl>"
)


@pytest.mark.parametrize("status", [CONFIRMED, WAITING, PENDING])
def test_after_the_start_the_answer_shows_as_text(client, status):
    signup = make_signup(started(), status=status, answer="Nuts\nand <b>milk</b>")
    html = manage(client, signup).content.decode()
    assert GIVEN in html and "id_answer" not in html
    assert html.split("</head>")[0].count(SHEET) == 1


def test_a_called_off_session_shows_the_answer_as_text(client):
    s = make_session(question=QUESTION)
    signup = make_signup(s, answer="Nuts\nand <b>milk</b>")
    services.cancel_session(s)
    html = manage(client, fresh(signup)).content.decode()
    assert GIVEN in html and "id_answer" not in html


def test_no_answer_as_text_for_a_cancelled_signup_or_an_empty_answer(client):
    s = started()
    assert "answer-given" not in manage(client, make_signup(s, status=CANCELLED, answer=SECRET)).content.decode()
    html = manage(client, make_signup(s)).content.decode()
    assert "answer-given" not in html and "answer.css" not in html


def test_with_the_question_removed_the_family_no_longer_sees_it(client):
    # Ruling 1634.
    s = started()
    signup = make_signup(s, answer=SECRET)
    Session.objects.filter(pk=s.pk).update(question="")
    assert SECRET not in manage(client, signup).content.decode()
    open_one = make_signup(make_session(), answer=SECRET)
    assert SECRET not in manage(client, open_one).content.decode()


def test_the_answer_is_gone_from_the_page_a_day_after_the_session(client):
    assert "Peanut" in manage(client, make_signup(ended_today(), answer=SECRET)).content.decode()
    html = manage(client, make_signup(ended_yesterday(), answer=SECRET)).content.decode()
    assert "Peanut" not in html and "answer-given" not in html


# ---- no cache keeps it (Ruling 1650g) ----

def test_a_manage_page_with_an_answer_is_kept_by_no_cache(client):
    with_box = manage(client, make_signup(make_session(question=QUESTION), answer=SECRET))
    as_text = manage(client, make_signup(started(), answer=SECRET))
    for response in (with_box, as_text):
        assert "no-store" in response["Cache-Control"] and "private" in response["Cache-Control"]
    empty = manage(client, make_signup(make_session(question=QUESTION)))
    assert "no-store" not in empty.get("Cache-Control", "")
    typed = update(client, make_signup(make_session(question=QUESTION)), answer="a" * 501)
    assert "no-store" in typed["Cache-Control"]


# ---- the list at the door (Rulings 1604, 1610, 1629, 1635, 1650i, 1650j) ----

def door_url(s):
    return reverse("admin:signups_session_attendance", args=[s.pk])


def door(client, s) -> str:
    response = client.get(door_url(s), **EN)
    assert response.status_code == 200
    return response.content.decode()


def name_cell(html, name) -> str:
    return re.search(r'<td class="name">' + re.escape(name) + r"(.*?)</td>", html, re.S).group(1)


def test_each_answer_is_under_the_name_with_the_question_once_above(admin_client):
    s = make_session(question=QUESTION)
    make_signup(s, name="Anna", answer="Nuts\nand <b>milk</b>")
    make_signup(s, name="Bert")
    make_signup(s, name="Wanda", status=WAITING, answer="Waiting answer")
    make_signup(s, name="Pia", status=PENDING, answer="Pending answer")
    html = door(admin_client, s)
    assert name_cell(html, "Anna") == '<div class="answer">Nuts<br>and &lt;b&gt;milk&lt;/b&gt;</div>'
    assert name_cell(html, "Bert") == ""
    assert html.count(QUESTION) == 1
    assert html.index('<p class="answers-question">' + QUESTION + "</p>") < html.index('<table class="attendance-table')
    # Only confirmed families are on the list (Ruling 1629).
    assert "Waiting answer" not in html and "Pending answer" not in html


def test_no_question_above_the_table_when_nobody_answered(admin_client):
    s = make_session(question=QUESTION)
    make_signup(s, name="Bert")
    make_signup(s, name="Wanda", status=WAITING, answer="Waiting answer")
    html = door(admin_client, s)
    assert QUESTION not in html and '<p class="answers-question">' not in html and '<div class="answer">' not in html


def test_with_the_question_removed_the_heading_says_answers(admin_client):
    s = make_session()
    make_signup(s, name="Anna", answer=SECRET)
    html = door(admin_client, s)
    assert '<p class="answers-question">Answers</p>' in html
    assert name_cell(html, "Anna") == f'<div class="answer">{SECRET}</div>'


def test_a_changed_question_shows_as_it_is_now(admin_client):
    s = make_session(question="Old question?")
    make_signup(s, name="Anna", answer=SECRET)
    Session.objects.filter(pk=s.pk).update(question=QUESTION)
    html = door(admin_client, s)
    assert "Old question?" not in html and f'<p class="answers-question">{QUESTION}</p>' in html


def test_the_question_above_the_table_is_escaped(admin_client):
    s = make_session(question='<script>alert("q")</script>')
    make_signup(s, name="Anna", answer="<script>alert(1)</script>")
    html = door(admin_client, s)
    assert '<p class="answers-question">&lt;script&gt;alert(&quot;q&quot;)&lt;/script&gt;</p>' in html
    assert '<div class="answer">&lt;script&gt;alert(1)&lt;/script&gt;</div>' in html


def test_the_list_shows_nothing_of_the_answers_a_day_after_the_session(admin_client):
    s = ended_yesterday()
    make_signup(s, name="Anna", answer=SECRET)
    html = door(admin_client, s)
    assert "Peanut" not in html and QUESTION not in html and '<p class="answers-question">' not in html
    recent = ended_today()
    make_signup(recent, name="Bea", answer=SECRET)
    assert "Peanut" in door(admin_client, recent)


def test_the_answer_wraps_and_prints(admin_client):
    s = make_session(question=QUESTION)
    make_signup(s, name="Anna", answer=SECRET)
    html = door(admin_client, s)
    [style] = [block for block in re.findall(r"<style>(.*?)</style>", html, re.S) if ".attendance-table" in block]
    assert ".attendance-table .name{overflow-wrap:anywhere}" in style
    printed = style.split("@media print{", 1)[1]
    hidden = printed.split("{display:none !important}")[0]
    assert ".answer" not in hidden and "answers-question" not in hidden
    assert ".attendance-table .answer{margin-top:4px;color:var(--body-quiet-color)}" in style
    assert ".attendance-table .answer{color:#000}" in printed  # black on paper
