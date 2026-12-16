"""Ruling 890: the no-show step's button keeps its count as families are ticked."""
from pathlib import Path

import pytest

from tests.factories import make_signup
from tests.test_admin import EN
from tests.test_at_the_door import FETCH, started, url

pytestmark = pytest.mark.django_db
SCRIPT = Path(__file__).resolve().parent.parent / "signups/static/signups/attendance.js"


def test_a_tick_answers_with_the_steps_new_label(admin_client):
    s = started()
    lina, bert = make_signup(s), make_signup(s)
    data = admin_client.post(url(s), {"signup": lina.pk, "arrived": "1"}, **FETCH).json()
    assert data["step"] == "Mark everyone without “Here” as did not turn up (1 family)"
    assert data["absent"] == 1
    data = admin_client.post(url(s), {"signup": bert.pk, "arrived": "1"}, **FETCH).json()
    assert (data["step"], data["absent"]) == ("Everyone is here – nothing to mark", 0)
    data = admin_client.post(url(s), {"signup": bert.pk, "arrived": "0"}, **FETCH).json()
    assert (data["step"], data["absent"]) == (
        "Mark everyone without “Here” as did not turn up (1 family)", 1
    )


def test_the_label_is_the_same_as_the_page_draws(admin_client):
    s = started()
    lina = make_signup(s)
    make_signup(s)
    data = admin_client.post(url(s), {"signup": lina.pk, "arrived": "1"}, **FETCH).json()
    html = admin_client.get(url(s), **EN).content.decode()
    assert f">{data['step']}</button>" in html


def test_the_script_puts_the_label_on_the_step_and_disables_it_at_zero():
    text = SCRIPT.read_text()
    assert ".attendance-no-shows button" in text
    assert "step.textContent = data.step" in text and "step.disabled = !data.absent" in text
    assert SCRIPT.stat().st_size <= 2000  # Ruling 975
