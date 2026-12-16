"""Round 60, task 2: the box on the sign-up form, and where the answer never goes (Rulings
1601, 1603, 1605, 1614, 1622-1625, 1630, 1635, 1650d-1650g)."""
import re
from datetime import timedelta
from hashlib import sha256
from pathlib import Path

import pytest
from django.contrib.admin.models import LogEntry
from django.core import mail
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone, translation

from signups import mine, reminders, services
from signups.forms import SignupForm
from signups.models import Signup
from tests.factories import make_session, make_signup
from tests.test_failed_signup import SUMMARY, form_of, summary_of
from tests.test_mail_hint import in_page, needs_node

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
ADDRESS_JS = ROOT / "signups/static/signups/address.js"
ANSWER_CSS = ROOT / "signups/static/signups/answer.css"
SITE_CSS = ROOT / "signups/static/signups/site.css"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
FORM = dict(name="Anna", email="anna@example.ch", adults=1, children=1, website="")
QUESTION = "Allergies, or anything we should know?"
SECRET = "Peanut allergy, carries an EpiPen"
HELP = "Optional. Only the club's organising team sees your answer, and it is deleted the day after the session."
BOX = (
    '<div class="field answer"><label for="id_answer">Allergies, or anything we should know?</label>'
    '<textarea name="answer" cols="40" rows="3" autocomplete="off" spellcheck="false" maxlength="500" '
    'aria-describedby="answer-help" id="id_answer">\n</textarea>\n'
    f'        <p class="hint" id="answer-help">{HELP.replace("'", "&#x27;")}</p></div>'
)
SHEET = f'<link rel="stylesheet" href="{static("signups/answer.css")}">'


def url(s):
    return reverse("session_detail", args=[s.public_id])


def page(client, s) -> str:
    response = client.get(url(s), **EN)
    assert response.status_code == 200
    return response.content.decode()


def post(client, s, **changes):
    return client.post(url(s), {**FORM, **changes}, **EN)


def stored(email="anna@example.ch") -> Signup:
    return Signup.objects.get(email=email)


# ---- the form (Rulings 1622, 1625) ----

def test_without_a_session_or_a_question_the_form_has_no_answer():
    assert "answer" not in SignupForm().fields
    assert "answer" not in SignupForm(session=make_session()).fields
    assert list(SignupForm(session=make_session(question=QUESTION)).fields)[-1] == "answer"


def test_the_field_is_the_questions_and_optional():
    # English pinned: German is the default and has these words (Ruling 1661).
    field = SignupForm(session=make_session(question=QUESTION)).fields["answer"]
    with translation.override("en"):
        assert (field.label, field.max_length, field.required, str(field.help_text)) == (QUESTION, 500, False, HELP)


@pytest.mark.parametrize("typed, kept", [
    ("  Nuts  ", "Nuts"),
    (" \r\n \t ", ""),
    ("Nuts\r\nand milk\rand eggs", "Nuts\nand milk\nand eggs"),
])
def test_the_answer_is_kept_trimmed_with_plain_line_breaks(typed, kept):
    form = SignupForm({**FORM, "answer": typed}, session=make_session(question=QUESTION))
    assert form.is_valid() and form.cleaned_data["answer"] == kept


def test_500_characters_with_line_breaks_pass_and_501_do_not():
    s = make_session(question=QUESTION)
    fits = "a" * 250 + "\r\n" + "b" * 249  # 501 as posted, 500 as kept
    assert SignupForm({**FORM, "answer": fits}, session=s).is_valid()
    with translation.override("en"):  # Ruling 1661
        form = SignupForm({**FORM, "answer": "a" * 501}, session=s)
        assert not form.is_valid()
        assert form.errors["answer"] == ["Please shorten your answer to 500 characters (it has 501)."]


def test_without_a_question_a_posted_answer_is_ignored():
    form = SignupForm({**FORM, "answer": SECRET}, session=make_session())
    assert form.is_valid() and "answer" not in form.cleaned_data


# ---- the session page (Rulings 1601, 1614, 1622, 1623, 1630) ----

def test_the_box_sits_under_the_numbers_with_its_help(client):
    html = form_of(page(client, make_session(question=QUESTION)))
    assert BOX in html
    assert html.index('<div class="numbers">') < html.index(BOX) < html.index('<div class="hp"')


def test_the_sheet_is_linked_before_the_motion_sheet_only_where_the_box_shows(client):
    from tests.test_card_style import set_appearance

    set_appearance(motion="fade")
    html = page(client, make_session(question=QUESTION))
    head = html.split("</head>")[0]
    assert head.count(SHEET) == 1
    assert head.index(SHEET) < head.index(static("signups/motion.css"))
    assert head.index(static("signups/site.css")) < head.index(SHEET)
    assert SHEET not in page(client, make_session())
    started = make_session(question=QUESTION, starts_at=timezone.now() - timedelta(minutes=5))
    assert SHEET not in page(client, started) and "id_answer" not in page(client, started)


def test_without_a_question_the_page_has_no_trace_of_the_box(client):
    html = page(client, make_session())
    assert "id_answer" not in html and "answer-help" not in html and "answer.css" not in html


def test_the_question_and_the_answer_are_escaped(client):
    s = make_session(question='<script>alert("q")</script>')
    html = page(client, s)
    assert '<label for="id_answer">&lt;script&gt;alert(&quot;q&quot;)&lt;/script&gt;</label>' in html
    assert '<script>alert("q")' not in html
    response = post(client, s, email="", answer="<script>alert(1)</script>")
    body = response.content.decode()
    assert "&lt;script&gt;alert(1)&lt;/script&gt;</textarea>" in body and "<script>alert(1)" not in body


def test_the_full_session_asks_too(client):
    s = make_session(question=QUESTION, max_people=2)
    make_signup(s, adults=1, children=1)
    assert BOX in page(client, s)
    assert post(client, s, answer=SECRET).status_code == 302
    assert stored().answer == SECRET


def test_the_sheet_gives_the_box_the_text_inputs_look():
    css = ANSWER_CSS.read_text(encoding="utf-8")
    assert len(css.encode()) < 1000
    for rule in ("width: 100%", "min-height: 3rem", "font-size: 1.0625rem", "background: var(--card)",
                 "border: 1.5px solid var(--border)", "border-radius: calc(var(--radius) * .8)"):
        assert rule in css, rule
    assert '.answer textarea[aria-invalid="true"] { border-color: var(--bad); }' in css


def test_site_css_is_untouched():
    # Ruling 921 pins its bytes elsewhere; the box's style is a sheet of its own (Ruling 1630).
    assert "textarea" not in SITE_CSS.read_text(encoding="utf-8")


# ---- errors (Rulings 1603, 1614, 1622) ----

def test_the_answer_is_in_the_summary_only_when_too_long_and_last(client):
    s = make_session(question=QUESTION)
    html = post(client, s, name="", answer="a" * 501, adults=0, children=0).content.decode()
    links = re.findall(r'<li><a href="#(id_\w+)">(.*?)</a></li>', summary_of(html))
    assert links == [
        ("id_name", "Please enter your name."),
        ("id_adults", "Please enter at least one person."),
        ("id_answer", "Please shorten your answer to 500 characters (it has 501)."),
    ]
    html = post(client, s, name="", answer="").content.decode()
    assert "id_answer" not in summary_of(html)


def test_the_length_error_is_announced_like_the_others(client):
    html = post(client, make_session(question=QUESTION), answer="a" * 501).content.decode()
    assert form_of(html).lstrip().startswith(SUMMARY)
    assert (
        '<textarea name="answer" cols="40" rows="3" autocomplete="off" spellcheck="false" maxlength="500" '
        'aria-describedby="id_answer_error answer-help" aria-invalid="true" id="id_answer">'
    ) in html
    assert (
        '<ul class="errorlist" id="id_answer_error"><li>Please shorten your answer to 500 characters '
        '(it has 501).</li></ul>\n        <p class="hint" id="answer-help">'
    ) in html


def test_the_editors_preview_has_no_box(admin_client):
    from tests.test_preview_home import get as get_preview

    html = get_preview(admin_client, mode="light", page="session")
    assert "id_answer" not in html and "answer.css" not in html


# ---- saving (Ruling 1624) ----

def test_a_new_signup_keeps_its_answer(client):
    s = make_session(question=QUESTION)
    assert post(client, s, answer="  Nuts\r\nand milk ").status_code == 302
    assert stored().answer == "Nuts\nand milk"


def test_spaces_only_is_no_answer(client):
    assert post(client, make_session(question=QUESTION), answer="   ").status_code == 302
    assert stored().answer == ""


def test_without_a_question_a_posted_answer_is_not_saved(client):
    assert post(client, make_session(), answer=SECRET).status_code == 302
    assert stored().answer == ""


def test_the_pending_resend_updates_the_answer(client):
    s = make_session(question=QUESTION)
    post(client, s, answer="Nuts")
    assert post(client, s, name="Anna M.", answer=SECRET).status_code == 302
    assert (stored().name, stored().answer) == ("Anna M.", SECRET)
    assert post(client, s, answer="").status_code == 302
    assert stored().answer == ""


def test_the_pending_resend_without_the_box_leaves_the_answer(client):
    # Ruling 1650e: the question was removed meanwhile; nothing was asked, nothing changes.
    s = make_session(question=QUESTION)
    post(client, s, answer=SECRET)
    s.question = ""
    s.save()
    assert post(client, s, name="Anna M.", answer="").status_code == 302
    assert (stored().name, stored().answer) == ("Anna M.", SECRET)


@pytest.mark.parametrize("status", [Signup.Status.CONFIRMED, Signup.Status.WAITING])
def test_a_confirmed_or_waiting_signup_asked_again_keeps_its_answer(client, status):
    s = make_session(question=QUESTION)
    make_signup(s, email="anna@example.ch", status=status, answer=SECRET)
    assert post(client, s, answer="Something else").status_code == 302
    assert stored().answer == SECRET
    assert [m.subject for m in mail.outbox] and "Something else" not in mail.outbox[0].body


def test_request_signup_without_an_answer_keeps_the_pending_one():
    s = make_session(question=QUESTION)
    services.request_signup(s, name="Anna", email="anna@example.ch", adults=1, children=0, answer=SECRET)
    services.request_signup(s, name="Anna", email="anna@example.ch", adults=2, children=0)
    assert (stored().adults, stored().answer) == (2, SECRET)


# ---- never in the browser's storage (Rulings 1624, 1650f) ----

def test_address_js_remembers_the_four_fields_only():
    js = ADDRESS_JS.read_text(encoding="utf-8")
    assert 'var FIELDS = ["name", "email", "adults", "children"];' in js
    assert "answer" not in js and "localStorage" not in js


@needs_node
def test_a_sent_form_with_an_answer_keeps_none_of_it_in_the_tab():
    result = in_page("""
        inputs.answer = target({ value: "Peanut allergy" });
        load();
        inputs.name.value = "Anna"; field.value = "anna@example.ch";
        pressSignUp();
        return sessionStorage.getItem("signup:abc");
    """)
    assert '"email":"anna@example.ch"' in result and "Peanut" not in result and "answer" not in result


def test_the_box_asks_the_browser_to_keep_nothing(client):
    html = page(client, make_session(question=QUESTION))
    assert 'autocomplete="off" spellcheck="false"' in html


def test_a_page_sent_back_with_an_answer_is_kept_by_no_cache(client):
    s = make_session(question=QUESTION)
    response = post(client, s, email="", answer=SECRET)
    assert response.status_code == 200 and SECRET in response.content.decode()
    assert "no-store" in response["Cache-Control"] and "private" in response["Cache-Control"]
    blank = post(client, s, email="", answer="")
    assert "no-store" not in blank.get("Cache-Control", "")
    assert "no-store" not in client.get(url(s), **EN).get("Cache-Control", "")


# ---- never in an email (Ruling 1605) ----

def everything_sent() -> str:
    parts = []
    for message in mail.outbox:
        parts += [message.subject, message.body]
        parts += [content for content, _type in getattr(message, "alternatives", [])]
    return "\n".join(parts)


def test_no_email_holds_the_answer(client, settings):
    settings.LANGUAGE_CODE = "en"
    # Within the reminder's window: the deadline is in six hours.
    s = make_session(question=QUESTION, max_people=4, starts_at=timezone.now() + timedelta(hours=30))
    # The confirmation, and the link again for a sign-up already there.
    assert post(client, s, answer=SECRET).status_code == 302
    anna = stored()
    client.get(reverse("confirm", args=[anna.token]))
    assert stored().status == Signup.Status.CONFIRMED and stored().answer == SECRET
    assert post(client, s, answer=SECRET).status_code == 302
    # A waiting family that moves up, and one that is reminded.
    leaving = make_signup(s, adults=1, children=0, answer=SECRET)
    reminded = make_signup(s, adults=1, children=0, answer=SECRET)
    waiting = make_signup(s, status=Signup.Status.WAITING, adults=1, children=0, answer=SECRET + " (waiting)")
    services.cancel_signup(leaving)
    assert Signup.objects.get(pk=waiting.pk).status == Signup.Status.CONFIRMED
    # The reminder, a note, «My sign-ups», a changed time, the calling off.
    assert reminders.send_reminders() == (1, 0) and reminded.email in [m.to[0] for m in mail.outbox]
    services.send_note(s, "Bring indoor shoes.", include_waiting=True, user=None)
    mine.send_coming("anna@example.ch", timezone.now(), "en")
    services.session_changed(s)
    services.cancel_session(s, reason="Snow")
    assert len(mail.outbox) == 1 + 1 + 1 + 1 + 3 + 1 + 3 + 3
    sent = everything_sent()
    assert "Peanut" not in sent and "EpiPen" not in sent and QUESTION not in sent


def test_the_moved_up_email_holds_no_answer(settings):
    settings.LANGUAGE_CODE = "en"
    s = make_session(question=QUESTION, max_people=2)
    leaving = make_signup(s, adults=2, children=0, answer=SECRET)
    waiting = make_signup(s, status=Signup.Status.WAITING, adults=1, children=0, answer=SECRET)
    services.cancel_signup(leaving)
    assert Signup.objects.get(pk=waiting.pk).status == Signup.Status.CONFIRMED
    assert len(mail.outbox) == 1 and "Peanut" not in everything_sent()


# ---- never in the history (Ruling 1605) ----

def test_signing_up_writes_no_history(client):
    s = make_session(question=QUESTION)
    post(client, s, answer=SECRET)
    client.get(reverse("confirm", args=[stored().token]))
    assert not LogEntry.objects.exists()


# ---- byte for byte (Ruling 1623) ----

def test_without_a_question_the_page_is_as_before(client, settings):
    """The same page with the box's template code in and with a question removed again."""
    from tests.test_card_style import EN as CARD_EN, a_fixed_programme, masked, set_appearance

    settings.TIME_ZONE = "Europe/Zurich"
    a_fixed_programme()
    set_appearance(club_name="Spielgruppe", welcome_text="Willkommen!", notice_text="Sommerpause",
                   layout="list", dark_mode="off", card_style="soft")
    before = masked(client.get("/s/cardstyle01/", **CARD_EN).content.decode())
    from signups.models import Session

    Session.objects.filter(public_id="cardstyle01").update(question=QUESTION)
    asked = masked(client.get("/s/cardstyle01/", **CARD_EN).content.decode())
    assert asked != before
    Session.objects.filter(public_id="cardstyle01").update(question="")
    after = masked(client.get("/s/cardstyle01/", **CARD_EN).content.decode())
    assert sha256(after.encode()).digest() == sha256(before.encode()).digest()
