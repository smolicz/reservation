import re
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path

import pytest
from django.utils import timezone

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance, staff_client
from theming.admin import LOOK
from theming.history import record_earlier_look
from theming.models import Appearance, EarlierLook

pytestmark = pytest.mark.django_db
SCRIPT = (Path(__file__).resolve().parent.parent / "theming/static/theming/appearance-admin.js").read_text()
BASE = {"accent": "#1f6f5c", "background": "plain", "font": "standard",
        "corners": "soft", "header": "light", "dark_mode": "auto"}
BERRY = {**BASE, "accent": "#a23b72", "font": "rounded", "header": "colour"}
NOW = datetime(2026, 12, 16, 6, 12, tzinfo=dt_timezone.utc)


def look(**changes):
    return {**BASE, **changes}


def entries():
    return list(EarlierLook.objects.values(*LOOK))


@pytest.fixture(autouse=True)
def appearance():
    return Appearance.load()


@pytest.fixture
def frozen(monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: NOW)
    return NOW


# --- model and helper -------------------------------------------------------

def test_record_stores_the_outgoing_look_with_the_time():
    record_earlier_look(BASE, BERRY, NOW)
    (entry,) = EarlierLook.objects.all()
    assert {name: getattr(entry, name) for name in LOOK} == BASE
    assert entry.used_until == NOW


def test_record_normalises_the_accent():
    record_earlier_look(look(accent="#ABC"), BERRY, NOW)
    assert EarlierLook.objects.get().accent == "#aabbcc"


def test_a_look_that_exists_moves_to_the_top_without_a_copy():
    old = NOW - timedelta(days=3)
    EarlierLook.objects.create(**BASE, used_until=old)
    EarlierLook.objects.create(**look(font="classic"), used_until=old + timedelta(days=1))
    record_earlier_look(BASE, BERRY, NOW)
    assert EarlierLook.objects.count() == 2
    top = EarlierLook.objects.first()
    assert top.font == "standard" and top.used_until == NOW


def test_entries_equal_to_the_new_look_are_dropped():
    EarlierLook.objects.create(**BERRY, used_until=NOW - timedelta(days=1))
    record_earlier_look(BASE, BERRY, NOW)
    assert entries() == [BASE]


def test_only_the_six_newest_are_kept_and_ties_go_by_id():
    for number in range(6):
        EarlierLook.objects.create(**look(accent=f"#00000{number}"), used_until=NOW)
    record_earlier_look(look(accent="#ffffff"), BERRY, NOW)
    kept = [e["accent"] for e in entries()]
    assert len(kept) == 6
    assert kept[0] == "#ffffff"  # newest id first on equal times
    assert "#000000" not in kept  # the oldest id lost the tie


def test_the_order_is_newest_first():
    EarlierLook.objects.create(**look(accent="#111111"), used_until=NOW - timedelta(days=2))
    EarlierLook.objects.create(**look(accent="#222222"), used_until=NOW - timedelta(days=1))
    assert [e["accent"] for e in entries()] == ["#222222", "#111111"]


def test_a_model_save_normalises_the_accent():
    entry = EarlierLook.objects.create(**look(accent="#ABCDEF"), used_until=NOW)
    assert entry.accent == "#abcdef"


# --- save_model ---------------------------------------------------------------

def test_a_save_that_changes_the_look_records_the_old_one(admin_client, frozen):
    admin_client.post(CHANGE_URL, form_data(accent="#a23b72", font="rounded"))
    assert entries() == [BASE]
    assert EarlierLook.objects.get().used_until == NOW


def test_a_dark_mode_change_alone_records(admin_client):
    admin_client.post(CHANGE_URL, form_data(dark_mode="off"))
    assert entries() == [BASE]


def test_a_content_only_save_records_nothing(admin_client):
    admin_client.post(CHANGE_URL, form_data(club_name="Chess", welcome_text="Hello"))
    assert Appearance.objects.get().club_name == "Chess"
    assert EarlierLook.objects.count() == 0


def test_hex_spelling_alone_records_nothing(admin_client):
    set_appearance(accent="#aabbcc")
    admin_client.post(CHANGE_URL, form_data(accent="#ABC"))
    admin_client.post(CHANGE_URL, form_data(accent="#AABBCC"))
    assert EarlierLook.objects.count() == 0


def test_a_save_from_code_records_nothing():
    set_appearance(accent="#a23b72", font="rounded")
    assert EarlierLook.objects.count() == 0


def test_saving_back_to_a_recorded_look_leaves_no_hidden_slot(admin_client):
    admin_client.post(CHANGE_URL, form_data(accent="#a23b72", font="rounded", header="colour"))
    admin_client.post(CHANGE_URL, form_data())  # back to the first look
    assert entries() == [BERRY]  # the first look is current now; Berry is the one to go back to


def test_a_failed_save_records_nothing(admin_client):
    admin_client.post(CHANGE_URL, form_data(accent="nonsense", font="rounded"))
    assert EarlierLook.objects.count() == 0


def test_a_seventh_look_drops_the_oldest(admin_client):
    for number in range(8):
        admin_client.post(CHANGE_URL, form_data(accent=f"#00000{number}"))
    assert EarlierLook.objects.count() == 6


# --- the row ------------------------------------------------------------------

def page(client):
    return client.get(CHANGE_URL, **EN).content.decode()


def test_no_entries_no_row(admin_client):
    html = page(admin_client)
    assert "Recently used" not in html
    assert "Ready-made styles" in html


def test_the_row_has_one_button_per_other_look(admin_client, frozen):
    set_appearance(**BERRY)
    EarlierLook.objects.create(**BASE, used_until=NOW - timedelta(hours=2))
    EarlierLook.objects.create(**BERRY, used_until=NOW - timedelta(hours=1))  # the current look
    html = page(admin_client)
    section = html[html.index('id="appearance-presets"'):html.index("</section>")]
    assert ">Recently used</h3>" in section
    after = section[section.index("Recently used"):]
    buttons = re.findall(r"<button[^>]*>.*?</button>", after, re.S)
    assert len(buttons) == 1
    button = buttons[0]
    for name, value in BASE.items():
        assert f'data-{name}="{value}"' in button
    assert 'class="appearance-preset"' in button
    assert "Standard · Light" in button
    assert "<small>until 16 Dec, 05:12</small>" in button  # 04:12 UTC is 05:12 in Zurich


def test_the_date_carries_the_year_outside_this_one(admin_client, frozen):
    EarlierLook.objects.create(**BERRY, used_until=datetime(2025, 3, 4, 9, 5, tzinfo=dt_timezone.utc))
    assert "until 4 Mar 2025, 10:05" in page(admin_client)


def test_a_font_that_is_gone_shows_its_raw_key(admin_client):
    EarlierLook.objects.create(**look(font="comic", accent="#a23b72"), used_until=timezone.now())
    html = page(admin_client)
    assert "comic · Light" in html and 'data-font="comic"' in html


def test_view_only_users_see_no_row(client):
    EarlierLook.objects.create(**BERRY, used_until=timezone.now())
    staff_client(client, "view_appearance")
    assert "Recently used" not in client.get(CHANGE_URL, **EN).content.decode()


def test_the_row_comes_from_the_saved_look_not_a_failed_post(admin_client):
    EarlierLook.objects.create(**BERRY, used_until=timezone.now())
    response = admin_client.post(CHANGE_URL, form_data(accent="#a23b72", font="rounded",
                                                        header="colour", welcome_text="x" * 1001), **EN)
    assert response.status_code == 200
    assert 'data-accent="#a23b72"' in response.content.decode().split("Recently used")[1]


# --- the script ---------------------------------------------------------------

def test_one_handler_serves_both_rows_and_the_earlier_looks_carry_dark_mode():
    assert 'presets.querySelectorAll("button[data-accent]")' in SCRIPT
    assert "for (const name of looks) {\n          const value = button.dataset[name];" in SCRIPT
    assert "value === undefined" in SCRIPT
    assert re.search(r"name === \"accent\"", SCRIPT)
    assert "[...fields[name].options].some(" in SCRIPT
    handler = SCRIPT[SCRIPT.index("presets.querySelectorAll"):]
    assert handler.index("syncPicker()") < handler.index("syncNote()") < handler.index("reloadPreviews()")


def test_script_budget_is_twelve_kilobytes():
    assert len(SCRIPT.encode()) <= 12288
