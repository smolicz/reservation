import re
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.utils import timezone

from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance, staff_client
from tests.test_look_thumb import picture
from theming.admin import LOOK
from theming.history import record_earlier_look
from theming.models import CACHE_KEY, CACHE_SECONDS, Appearance, EarlierLook
from theming.thumbs import look_thumb

pytestmark = pytest.mark.django_db
SCRIPT = (Path(__file__).resolve().parent.parent / "theming/static/theming/appearance-admin.js").read_text()
BASE = {"accent": "#1f6f5c", "background": "plain", "font": "standard",
        "corners": "soft", "header": "light", "dark_mode": "auto", "pattern": "none",
        "layout": "list", "second_colour": "", "heading_font": "same", "text_size": "standard",
        "card_style": "soft", "motion": "none", "edge": "straight", "buttons": "filled",
        "heading_style": "standard"}
BERRY = {**BASE, "accent": "#a23b72", "font": "rounded", "header": "colour"}
MODERN = {**BASE, "accent": "#a23b72", "font": "modern", "header": "colour"}  # no preset
LAKE = {**BASE, "accent": "#1d5fa8", "font": "modern", "header": "colour"}  # the Lake preset
NOW = datetime(2026, 12, 16, 6, 12, tzinfo=dt_timezone.utc)
ZURICH = ZoneInfo("Europe/Zurich")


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
    # Created from the highest id down, so creation order cannot stand in for the id order.
    for pk in range(66, 60, -1):
        EarlierLook.objects.create(pk=pk, **look(accent=f"#0000{pk}"), used_until=NOW)
    record_earlier_look(look(accent="#ffffff"), BERRY, NOW)
    kept = [e["accent"] for e in entries()]
    assert kept == ["#ffffff", "#000066", "#000065", "#000064", "#000063", "#000062"]


def test_equal_times_list_the_higher_id_first():
    # SQLite happens to scan the time index backwards, which gives the same order by
    # luck; the declared ordering is what other databases rely on, so pin it too.
    assert EarlierLook._meta.ordering == ["-used_until", "-id"]
    for pk in (3, 9, 5):
        EarlierLook.objects.create(pk=pk, **look(accent=f"#00000{pk}"), used_until=NOW)
    assert [e["accent"] for e in entries()] == ["#000009", "#000005", "#000003"]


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


def test_the_stored_look_is_read_fresh_not_from_the_cache(admin_client):
    Appearance.load()  # warms the cache with the first look
    Appearance.objects.filter(pk=1).update(accent="#112233", font="classic")  # the cache is stale now
    admin_client.post(CHANGE_URL, form_data(accent="#a23b72"))
    (entry,) = EarlierLook.objects.all()
    assert (entry.accent, entry.font) == ("#112233", "classic")


def test_a_recorded_look_posted_back_in_capitals_leaves_no_duplicate(admin_client):
    # Ruling 154: the form keeps the colour as typed until the model saves it, so the
    # entry equal to the new look is found only with the colour normalised.
    admin_client.post(CHANGE_URL, form_data(**BERRY))  # records BASE
    admin_client.post(CHANGE_URL, form_data(accent="#445566"))  # records Berry as "#a23b72"
    assert [e["accent"] for e in entries()] == ["#a23b72", "#1f6f5c"]
    admin_client.post(CHANGE_URL, form_data(**{**BERRY, "accent": "#A23B72"}))
    assert entries() == [look(accent="#445566"), BASE]


def test_going_back_and_forth_keeps_each_look_once_newest_first(admin_client):
    a, b = form_data(), form_data(accent="#a23b72", font="rounded")
    for data in (b, a, b):
        admin_client.post(CHANGE_URL, data)
    # Now B is current; A is the one earlier look. One more step: A again.
    admin_client.post(CHANGE_URL, a)
    assert [(e["accent"], e["font"]) for e in entries()] == [("#a23b72", "rounded")]
    admin_client.post(CHANGE_URL, form_data(accent="#445566"))
    assert [e["accent"] for e in entries()] == ["#1f6f5c", "#a23b72"]
    admin_client.post(CHANGE_URL, b)
    assert [e["accent"] for e in entries()] == ["#445566", "#1f6f5c"]


# --- the row ------------------------------------------------------------------

def page(client):
    return client.get(CHANGE_URL, **EN).content.decode()


def row_buttons(html):
    section = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    return re.findall(r"<button[^>]*>.*?</button>", section[section.index("Recently used"):], re.S)


def labels(client):
    """Each button's visible label: the text before the hidden colour and the date."""
    return [re.search(r'class="appearance-preset-label">(.*?)\s*<(?:span|small)', button, re.S).group(1)
            for button in row_buttons(page(client))]


def test_no_entries_no_row(admin_client):
    html = page(admin_client)
    assert "Recently used" not in html
    assert "Ready-made styles" in html


def test_the_row_has_one_button_per_other_look(admin_client, frozen):
    set_appearance(**BERRY)
    EarlierLook.objects.create(**BASE, used_until=NOW - timedelta(hours=2))
    EarlierLook.objects.create(**BERRY, used_until=NOW - timedelta(hours=1))  # the current look
    html = page(admin_client)
    section = html[html.index('id="appearance-presets"'):html.index("</section>", html.index('id="appearance-presets"'))]
    assert ">Recently used</h3>" in section
    after = section[section.index("Recently used"):]
    buttons = re.findall(r"<button[^>]*>.*?</button>", after, re.S)
    assert len(buttons) == 1
    button = buttons[0]
    for name, value in BASE.items():
        assert f'data-{name}="{value}"' in button
    assert 'class="appearance-preset"' in button
    # BASE is the Forest preset exactly (Ruling 152): its name, not "Standard · Light".
    assert "Standard · Light header" not in button
    # The hidden colour carries its own comma, so the text content reads
    # "Forest, colour #1F6F5C until 16 Dec, 05:12".
    assert ('Forest<span class="visually-hidden">, colour #1F6F5C</span> '
            "<small>until 16 Dec, 05:12</small>") in button
    # The look's picture, where the round dot of its colour was (round 69, Ruling 2524).
    assert picture(look_thumb(BASE)) + '<span class="appearance-preset-label">Forest<span' in button
    assert "--thumb-accent:#1f6f5c;" in button
    assert "<small>until 16 Dec, 05:12</small>" in button  # 04:12 UTC is 05:12 in Zurich


def test_a_look_without_a_valid_colour_is_drawn_in_the_default_colour(admin_client):
    # Round 69 (Ruling 2522): as the pages would show it, never the stored value.
    EarlierLook.objects.create(**look(accent="red;x"), used_until=timezone.now())
    html = page(admin_client)
    assert "background:red" not in html
    (button,) = row_buttons(html)
    assert picture(look_thumb(BASE)) in button and "red" not in button.split(">", 1)[1]
    assert "visually-hidden" not in button  # no colour to name


def test_the_label_and_date_are_left_aligned(admin_client):
    EarlierLook.objects.create(**BERRY, used_until=timezone.now())
    html = page(admin_client)
    # Round 34 lets a long name wrap anywhere (Ruling 407).
    assert ".appearance-preset-label{text-align:start;overflow-wrap:anywhere}" in html
    assert 'class="appearance-preset-label"' in html


def test_the_date_carries_the_year_outside_this_one(admin_client, frozen):
    EarlierLook.objects.create(**BERRY, used_until=datetime(2025, 3, 4, 9, 5, tzinfo=dt_timezone.utc))
    assert "until 4 Mar 2025, 10:05" in page(admin_client)


@pytest.fixture
def zurich_client(monkeypatch, client, admin_user):
    """Freeze "now" at a Zurich time (as UTC, like Django's own), then log in."""
    def at(*moment):
        now = datetime(*moment, tzinfo=ZURICH).astimezone(dt_timezone.utc)
        monkeypatch.setattr(timezone, "now", lambda: now)
        client.force_login(admin_user)  # after the freeze: a session from today would have expired
        return client
    return at


def test_the_year_follows_zurich_not_utc(zurich_client):
    # Ruling 154: noon on 1 Jan 2027 in Zurich; the entry is 00:30 that day in Zurich,
    # still 31 Dec 2026 in UTC: no year.
    client = zurich_client(2027, 1, 1, 12, 0)
    EarlierLook.objects.create(**BERRY, used_until=datetime(2026, 12, 31, 23, 30, tzinfo=dt_timezone.utc))
    assert "<small>until 1 Jan, 00:30</small>" in page(client)


def test_a_different_zurich_year_shows_the_year(zurich_client):
    # 00:30 on 1 Jan 2027 in Zurich (still 2026 in UTC); the entry is 23:00 on 31 Dec 2026.
    client = zurich_client(2027, 1, 1, 0, 30)
    EarlierLook.objects.create(**BERRY, used_until=datetime(2026, 12, 31, 22, 0, tzinfo=dt_timezone.utc))
    assert "<small>until 31 Dec 2026, 23:00</small>" in page(client)


def test_a_font_that_is_gone_shows_its_raw_key(admin_client):
    EarlierLook.objects.create(**look(font="comic", accent="#a23b72"), used_until=timezone.now())
    html = page(admin_client)
    assert "Font: comic" in html and 'data-font="comic"' in html  # Ruling 4810 (round 93)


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


def test_the_row_reads_the_saved_look_fresh_not_from_the_cache(admin_client):
    # Ruling 153: a read between the save's cache clear and its commit can put the
    # replaced look back in the cache; the row must still offer it.
    stale = Appearance.load()  # the first look
    admin_client.post(CHANGE_URL, form_data(**BERRY))  # records the first look
    cache.set(CACHE_KEY, stale, CACHE_SECONDS)
    assert Appearance.load().accent == "#1f6f5c"  # the cache holds the replaced look
    html = page(admin_client)
    assert "Recently used" in html
    (button,) = row_buttons(html)
    assert 'data-accent="#1f6f5c"' in button


# --- what the buttons say (Ruling 152) ------------------------------------------

def test_a_look_that_differs_only_in_dark_mode_says_so(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "dark_mode": "off"}, used_until=timezone.now())
    assert labels(admin_client) == ["Always light"]  # only what differs from the saved look (Ruling 4810)


def test_every_button_names_each_field_that_differs_in_order(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "background": "tinted", "corners": "round"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "accent": "#445566", "dark_mode": "off",
                                  "second_colour": "#e07a2e"},
                               used_until=now - timedelta(hours=1))
    # Ruling 4810 (round 93): each names what it does differently from the saved look, in
    # _EARLIER_ORDER; the colour is in the picture and, hidden, in the words.
    assert labels(admin_client) == [
        "Tinted background · Round corners",
        "Second colour #E07A2E · Always light",
    ]


def test_a_value_the_row_shares_but_the_current_look_does_not_is_named(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "corners": "square", "font": "classic"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "square"}, used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Font: Classic · Square corners", "Square corners"]  # Ruling 4810


def test_a_look_equal_to_a_preset_carries_its_name(admin_client):
    set_appearance(**LAKE)
    now = timezone.now()
    EarlierLook.objects.create(**BASE, used_until=now)  # Forest exactly
    EarlierLook.objects.create(**look(dark_mode="off"), used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**look(font="classic"), used_until=now - timedelta(hours=2))
    # A colour written from code in capitals still matches: it is compared normalised.
    EarlierLook.objects.filter(dark_mode="off").update(accent="#1F6F5C")
    assert labels(admin_client) == [
        "Forest",  # nothing a style leaves out differs from the saved look (Ruling 4810)
        "Forest · Always light",  # dark mode is never part of a preset
        "Light header · Font: Classic",  # one field off: not Forest
    ]


def test_each_button_names_its_colour_for_screen_readers(admin_client):
    # Ruling 4810: with another difference; a look apart only in its colour shows it instead.
    now = timezone.now()
    EarlierLook.objects.create(**look(accent="#a23b72", corners="round"), used_until=now)
    EarlierLook.objects.create(**look(accent="#445566", corners="round"), used_until=now - timedelta(hours=1))
    first, second = row_buttons(page(admin_client))
    assert '<span class="visually-hidden">, colour #A23B72</span>' in first
    assert '<span class="visually-hidden">, colour #445566</span>' in second
    assert labels(admin_client) == ["Round corners", "Round corners"]
    # The admin's own stylesheet hides the text from sight.
    assert ".visually-hidden {" in Path(finders.find("admin/css/base.css")).read_text()


# --- round 93: only what differs from the saved look (Rulings 4810, 4830) ----------------------

def test_the_order_runs_from_the_largest_areas_down():
    """Ruling 4810: its own tuple; with the colour, named alone, it covers every look field."""
    from theming.admin import _EARLIER_ORDER
    assert _EARLIER_ORDER == ("header", "background", "font", "heading_font", "heading_style", "card_style",
                              "buttons", "corners", "second_colour", "pattern", "edge", "layout", "text_size",
                              "dark_mode", "motion")
    assert set(_EARLIER_ORDER) | {"accent"} == set(LOOK) and len(_EARLIER_ORDER) == len(LOOK) - 1


def test_a_style_s_look_is_its_name_and_the_others_name_only_their_own_differences(admin_client):
    """A style's name alone (Rulings 393, 404); each other row against the saved look only."""
    from theming.models import SavedStyle
    set_appearance(**MODERN)
    SavedStyle.objects.create(name="Summer", **{**BASE, "accent": "#e4572e", "pattern": "dots"})
    now = timezone.now()
    EarlierLook.objects.create(**{**BASE, "accent": "#e4572e", "pattern": "dots"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "corners": "round"}, used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**MODERN, "dark_mode": "off"}, used_until=now - timedelta(hours=2))
    assert labels(admin_client) == ["Summer", "Round corners", "Always light"]


def test_a_preset_is_followed_by_at_most_two_of_what_it_does_not_set(admin_client):
    """Ruling 4861f: after a style's name at most two settings, then how many more, so the label
    keeps to two lines in German at 390 px (measured in test_preview_shows)."""
    set_appearance(**LAKE)
    now = timezone.now()
    EarlierLook.objects.create(**{**BASE, "heading_style": "large", "card_style": "bold", "buttons": "outlined",
                                  "pattern": "dots"}, used_until=now)
    EarlierLook.objects.create(**{**BASE, "heading_style": "large", "card_style": "bold", "buttons": "outlined"},
                               used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**BASE, "heading_style": "large", "card_style": "bold"},
                               used_until=now - timedelta(hours=2))
    EarlierLook.objects.create(**{**BASE, "motion": "rise"}, used_until=now - timedelta(hours=3))
    EarlierLook.objects.create(**BASE, used_until=now - timedelta(hours=4))
    assert labels(admin_client) == ["Forest · Large headings · Bold cards · and 2 more settings",
                                    "Forest · Large headings · Bold cards · and 1 more setting",
                                    "Forest · Large headings · Bold cards", "Forest · Rise", "Forest"]


def test_three_or_more_differences_name_two_and_the_number_of_the_rest(admin_client):
    """Ruling 4863 (built in round 94, 4961f): every label names at most two settings before «and N
    more», with or without a style's name, so it keeps to two lines in German at 390 px."""
    set_appearance(**MODERN)
    now = timezone.now()
    four = {**MODERN, "header": "light", "background": "tinted", "font": "classic", "corners": "round"}
    EarlierLook.objects.create(**four, used_until=now)
    EarlierLook.objects.create(**{**four, "accent": "#445566", "motion": "fade"}, used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**MODERN, "font": "classic", "text_size": "larger", "edge": "wave"},
                               used_until=now - timedelta(hours=2))
    assert labels(admin_client) == ["Light header · Tinted background · and 2 more settings",
                                    "Light header · Tinted background · and 3 more settings",
                                    "Font: Classic · Wavy edge · and 1 more setting"]


def test_a_look_apart_only_in_its_colour_shows_the_colour(admin_client):
    """Ruling 4810: visible, today's words with a capital, and no longer hidden as well."""
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "accent": "#1a7f5a"}, used_until=timezone.now())
    assert labels(admin_client) == ["Colour #1A7F5A"]
    (button,) = row_buttons(page(admin_client))
    assert "visually-hidden" not in button
    assert '<span class="appearance-preset-label">Colour #1A7F5A <small>' in button


def test_a_look_apart_only_in_its_second_colour_names_it_and_hides_the_club_colour(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "second_colour": "#e07a2e"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "accent": "#445566", "second_colour": "#E07A2E"},
                               used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["Second colour #E07A2E", "Second colour #E07A2E"]
    first, second = row_buttons(page(admin_client))
    assert '<span class="visually-hidden">, colour #A23B72</span>' in first
    assert '<span class="visually-hidden">, colour #445566</span>' in second


def test_the_heading_font_is_compared_in_its_one_spelling(admin_client):
    set_appearance(**MODERN)
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "accent": "#A23B72", "heading_font": "modern"}, used_until=now)  # the saved look
    EarlierLook.objects.create(**{**MODERN, "heading_font": "modern", "corners": "round"},
                               used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**MODERN, "heading_font": "classic"}, used_until=now - timedelta(hours=2))
    EarlierLook.objects.create(**{**MODERN, "font": "classic", "heading_font": "modern"},
                               used_until=now - timedelta(hours=3))
    # Ruling 4861g: the last one's headings are drawn in Modern, as the saved look's are (its
    # text font): headings that look the same are not a difference.
    assert labels(admin_client) == ["Round corners", "Headings: Classic", "Font: Classic"]


def test_headings_that_look_the_same_are_not_a_difference(admin_client):
    """Ruling 4861g: for the label only, the heading font is compared as drawn, "same" meaning the
    text font. Both "same" over two text fonts stays unnamed: the font is named, and the setting did
    not change (as test_a_value_the_row_shares_but_the_current_look_does_not_is_named pins)."""
    set_appearance(**{**MODERN, "heading_font": "classic"})  # Modern text, Classic headings
    now = timezone.now()
    EarlierLook.objects.create(**{**MODERN, "font": "classic", "heading_font": "classic"}, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "font": "classic", "heading_font": "modern"},
                               used_until=now - timedelta(hours=1))
    EarlierLook.objects.create(**{**MODERN, "corners": "round"}, used_until=now - timedelta(hours=2))
    assert labels(admin_client) == [
        "Font: Classic",  # Classic headings, as now
        "Font: Classic · Headings: Modern",  # Modern headings: they look different
        "Same font for headings · Round corners",  # Modern headings, the text font
    ]


def test_a_font_this_version_does_not_know_is_named_as_stored(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "font": "comic"}, used_until=timezone.now())
    assert labels(admin_client) == ["Font: comic"]


# --- the script ---------------------------------------------------------------

def test_one_handler_serves_both_rows_and_the_earlier_looks_carry_dark_mode():
    assert 'presets.querySelectorAll("button[data-accent]")' in SCRIPT
    assert "for (const name of looks) {\n          const value = button.dataset[name];" in SCRIPT
    assert "value === undefined" in SCRIPT
    assert re.search(r"name === \"accent\"", SCRIPT)
    assert "[...fields[name]].some(" in SCRIPT  # a select or a radio group, each its choices (Ruling 4922)
    handler = SCRIPT[SCRIPT.index("presets.querySelectorAll"):]
    assert handler.index("syncPicker()") < handler.index("syncNote()") < handler.index("reloadPreviews()")


def test_the_handler_keeps_its_guards():
    # Ruling 154: only a six-digit colour reaches the field, and a select or a radio group takes
    # only a value one of its choices has (Rulings 143, 4922).
    assert "const sixDigits = /^#[0-9a-f]{6}$/i;" in SCRIPT
    handler = SCRIPT[SCRIPT.index("presets.querySelectorAll"):]
    assert ('if (name === "accent") {\n            if (sixDigits.test(value)) {\n'
            "              fields.accent.value = value;\n            }") in handler
    assert "[...fields[name]].some((option) => option.value === value)) {\n" \
           "            fields[name].value = value;" in handler


def test_script_budget_is_fifteen_kilobytes():
    # Round 27 (the second colour's picker and suggestions) raised it from 12288.
    assert len(SCRIPT.encode()) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Rulings 915, 1425 and 1347 before)


def test_the_picture_keeps_its_shape_when_the_label_wraps():
    # Round 69: the look's picture in place of the round dot (Ruling 2524).
    css = (Path(__file__).resolve().parent.parent / "theming/static/theming/look-thumb.css").read_text()
    rule = re.search(r"\.look-thumb\{([^}]*)\}", css).group(1)
    assert "flex:none" in rule.split(";")


# --- round 23: the pattern ----------------------------------------------------

def test_a_new_pattern_alone_keeps_the_old_look(admin_client):
    admin_client.post(CHANGE_URL, form_data(pattern="dots"))
    assert entries() == [BASE]


def test_the_button_carries_the_pattern(admin_client):
    set_appearance(**BERRY)
    EarlierLook.objects.create(**look(pattern="waves"), used_until=timezone.now())
    (button,) = row_buttons(page(admin_client))
    assert 'data-pattern="waves"' in button


def test_a_look_that_differs_only_in_its_pattern_says_so(admin_client):
    set_appearance(**{**MODERN, "pattern": "dots"})
    now = timezone.now()
    EarlierLook.objects.create(**MODERN, used_until=now)
    EarlierLook.objects.create(**{**MODERN, "pattern": "confetti"}, used_until=now - timedelta(hours=1))
    assert labels(admin_client) == ["No pattern", "Confetti"]  # Ruling 4810


def test_the_pattern_is_named_only_when_patterns_differ(admin_client):
    set_appearance(**{**MODERN, "pattern": "waves"})
    EarlierLook.objects.create(**{**MODERN, "pattern": "waves", "corners": "round"},
                               used_until=timezone.now())
    assert labels(admin_client) == ["Round corners"]  # Ruling 4810


def test_the_pattern_comes_before_dark_mode(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "pattern": "waves", "dark_mode": "off"},
                               used_until=timezone.now())
    assert labels(admin_client) == ["Waves · Always light"]  # Ruling 4810


def test_a_preset_look_with_a_pattern_keeps_the_preset_name(admin_client):
    set_appearance(**BERRY)
    EarlierLook.objects.create(**look(pattern="dots"), used_until=timezone.now())  # Forest, dots
    assert labels(admin_client) == ["Forest · Dots"]


def test_a_pattern_this_version_does_not_know_is_shown_as_stored(admin_client):
    set_appearance(**MODERN)
    EarlierLook.objects.create(**{**MODERN, "pattern": "stripes"}, used_until=timezone.now())
    assert labels(admin_client) == ["stripes"]  # Ruling 4810
    (button,) = row_buttons(page(admin_client))
    assert 'data-pattern="stripes"' in button  # the script sets only a value the select offers
