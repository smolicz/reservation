"""Round 53: a month at a glance (Rulings 900-923; §4 binds; the code review's 1464, §6)."""
import importlib
import re
from html import unescape
from io import StringIO
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.management import call_command
from django.utils import timezone, translation
from django.utils.formats import date_format

from tests.test_appearance_admin import CHANGE_URL, form_data, set_appearance
from theming.admin import preview_appearance
from theming.forms import AppearanceForm
from theming.models import LOOK, Appearance, EarlierLook, PlannedLook, SavedStyle
from theming.theme import Theme, current_theme, theme_from

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "theming/static/theming/appearance-admin.js"
LABEL = "Show a month overview"
HELP = "Above the list, a small calendar for each month with sessions. A day with a session leads to it."
PREVIEW_URL = "/admin/theming/appearance/preview/"
EMAIL_PREVIEW_URL = PREVIEW_URL + "email/"
# Re-pinned by Ruling 1726 (round 61): look2/, the edge last; by Ruling 3926 (round 84): look3/, the buttons last;
# by Ruling 4338 (round 88): look4/, the headings' style last.
DEFAULT_CODE = "look4/1f6f5c/-/plain/standard/same/soft/soft/none/light/none/list/standard/auto/straight/filled/standard"


# --- the setting (Rulings 900, 915; plan task 1) -----------------------------------------------

def test_the_field_is_a_tick_that_starts_off():
    field = Appearance._meta.get_field("month_overview")
    assert field.get_internal_type() == "BooleanField" and field.default is False
    with translation.override("en"):
        assert str(field.verbose_name) == LABEL
        assert str(field.help_text) == HELP
    assert Appearance.load().month_overview is False


def test_the_field_follows_the_look_in_the_model():
    names = [field.name for field in Appearance._meta.concrete_fields]
    assert names.index("month_overview") == names.index("dark_mode") + 1


def test_the_migration_adds_the_one_field():
    migration = importlib.import_module("theming.migrations.0022_month_overview").Migration
    assert migration.dependencies == [("theming", "0021_plannedlook")]
    (operation,) = migration.operations
    assert (type(operation).__name__, operation.model_name, operation.name) == (
        "AddField", "appearance", "month_overview")
    assert operation.field.default is False
    assert (operation.field.verbose_name, operation.field.help_text) == (LABEL, HELP)


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


def test_it_is_not_part_of_the_look():
    """A page setting, like the notice (Ruling 900): no stored look keeps it."""
    assert "month_overview" not in LOOK
    for model in (EarlierLook, SavedStyle, PlannedLook):
        assert "month_overview" not in [field.name for field in model._meta.get_fields()]


def test_the_theme_carries_it_after_the_motion():
    names = list(Theme.__dataclass_fields__)
    assert names[names.index("motion") + 1] == "month_overview"
    assert Theme.__dataclass_fields__["month_overview"].default is False
    assert theme_from(Appearance()).month_overview is False
    assert theme_from(Appearance(month_overview=True)).month_overview is True
    assert current_theme().month_overview is False
    set_appearance(month_overview=True)
    assert current_theme().month_overview is True


def test_a_planned_look_keeps_the_clubs_own_choice():
    """A plan changes only the look (Ruling 810): the overview stays as the club set it."""
    set_appearance(month_overview=True)
    today = timezone.localdate()
    PlannedLook.objects.create(name="Winter", starts_on=today, ends_on=today, layout="cards")
    theme = current_theme()
    assert theme.layout == "cards" and theme.month_overview is True


# --- the editor (Ruling 915) -------------------------------------------------------------------

def editor(client):
    response = client.get(CHANGE_URL, **EN)
    assert response.status_code == 200
    return response.content.decode()


def test_the_form_has_it_right_after_the_look():
    fields = AppearanceForm.Meta.fields
    assert tuple(fields[:len(LOOK)]) == LOOK
    assert fields[len(LOOK)] == "month_overview"


def test_the_home_page_section_has_it_after_the_layout(admin_client):
    Appearance.load()
    html = editor(admin_client)
    rows = re.findall(r'<div class="form-row[^"]*\bfield-(\w+)', html)
    assert rows[rows.index("layout") + 1] == "month_overview"
    tick = re.search(r'<input type="checkbox" name="month_overview"[^>]*>', html).group(0)
    assert "checked" not in tick
    assert f'<label class="vCheckboxLabel" for="id_month_overview">{LABEL}</label>' in html
    assert HELP in html


def test_the_editor_saves_the_tick_without_an_earlier_look(admin_client):
    Appearance.load()
    assert admin_client.post(CHANGE_URL, form_data(month_overview="on")).status_code == 302
    assert Appearance.objects.get().month_overview is True
    assert not EarlierLook.objects.exists()  # not a change of look
    assert admin_client.post(CHANGE_URL, form_data()).status_code == 302
    assert Appearance.objects.get().month_overview is False
    assert not EarlierLook.objects.exists()


def test_a_saved_style_does_not_carry_it(admin_client):
    Appearance.load()
    data = form_data(month_overview="on", save_style_as="Summer", layout="cards")
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    style = SavedStyle.objects.get()
    assert style.layout == "cards" and not hasattr(style, "month_overview")
    # Its button sets the look's fields only: the tick stays as it is.
    html = editor(admin_client)
    assert "data-month_overview" not in html and "data-layout=\"cards\"" in html


def test_a_pasted_code_leaves_the_tick_alone(admin_client):
    set_appearance(month_overview=True)
    other = "look1/e4572e/2e86ab/tinted/classic/modern/round/bold/rise/colour/confetti/cards/larger/on"
    data = form_data(apply_code=other, month_overview="on")
    assert admin_client.post(CHANGE_URL, data).status_code == 302
    appearance = Appearance.objects.get()
    assert appearance.layout == "cards" and appearance.month_overview is True


@pytest.mark.parametrize("tick", [False, True])
def test_the_look_code_is_the_same_with_the_overview_on_or_off(admin_client, tick):
    set_appearance(month_overview=tick)
    code = re.search(r'<input type="text" class="look-code" value="([^"]+)"', editor(admin_client)).group(1)
    assert code == DEFAULT_CODE


# --- the preview (Ruling 915) ------------------------------------------------------------------

def test_the_preview_follows_the_parameter():
    assert preview_appearance({}).month_overview is False
    assert preview_appearance({"month_overview": "1"}).month_overview is True
    set_appearance(month_overview=True)
    assert preview_appearance({}).month_overview is True  # the saved tick
    assert preview_appearance({"month_overview": "0"}).month_overview is False
    for odd in ("", "on", "true", "2"):
        assert preview_appearance({"month_overview": odd}).month_overview is True, odd
    assert Appearance.objects.get().month_overview is True  # nothing saved


def preview_sources(html):
    sources = [unescape(src) for src in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(PREVIEW_URL + "?")]
    emails = [parse_qs(urlsplit(src).query) for src in sources if src.startswith(EMAIL_PREVIEW_URL + "?")]
    assert len(pages) == 2 and len(emails) == 1
    return pages, emails[0]


@pytest.mark.parametrize("tick, sent", [(False, "0"), (True, "1")])
def test_the_previews_open_with_the_saved_tick(admin_client, tick, sent):
    set_appearance(month_overview=tick)
    pages, email = preview_sources(editor(admin_client))
    assert all(query["month_overview"] == [sent] for query in pages)
    assert "month_overview" not in email


def test_after_a_failed_save_the_previews_open_with_the_typed_tick(admin_client):
    Appearance.load()
    response = admin_client.post(CHANGE_URL, form_data(month_overview="on", accent="nonsense"), **EN)
    assert response.status_code == 200
    pages, _email = preview_sources(response.content.decode())
    assert all(query["month_overview"] == ["1"] for query in pages)
    assert Appearance.objects.get().month_overview is False


def test_the_script_sends_the_tick_and_follows_it_at_once():
    script = SCRIPT.read_text(encoding="utf-8")
    assert "const month = form.elements.month_overview; // not a look (Ruling 900)" in script
    # Always 1 or 0, to the two page previews only, as the logo's tick (Ruling 915).
    pages_only = script[script.index('if (!frame.hasAttribute("data-fit-height")) {\n      params.set("page"'):]
    pages_only = pages_only[:pages_only.index("\n    }\n")]
    assert '\n      params.set("month_overview", month.checked ? "1" : "0");' in pages_only
    assert script.count('"month_overview"') == 1
    assert '\n  month.addEventListener("change", reloadPreviews);\n' in script
    # Not a look: styles, earlier looks and ready-made styles leave it.
    assert 'const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];' in script
    assert len(SCRIPT.read_bytes()) <= 17600  # Ruling 4241 raised it to 17600 (Ruling 3052d to 17550, Ruling 3002 to 17500, Ruling 2365 to 17000); Ruling 1807 (Rulings 915, 1425 and 1347 before)


# --- the overview's data (Rulings 901, 902, 912, 914, 918, 919, 922; plan task 2) --------------

from datetime import date, datetime, timedelta  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

from signups.models import Category  # noqa: E402
from signups.month import month_overview  # noqa: E402
from signups.views import upcoming_sessions  # noqa: E402
from tests.factories import make_session  # noqa: E402

ZURICH = ZoneInfo("Europe/Zurich")
TODAY = date(2030, 1, 1)  # before every session below, unless a test says otherwise


@pytest.fixture
def zurich(settings):
    settings.TIME_ZONE = "Europe/Zurich"


def at(month, day, hour=15, minute=0, year=2030):
    return datetime(year, month, day, hour, minute, tzinfo=ZURICH)


def overview(today=TODAY):
    return month_overview(upcoming_sessions(timezone.now()), today)


def days(month):
    """The month's own days, by date."""
    return {day.date: day for week in month.weeks for day in week if day.in_month}


def day_of(found, when):
    return next(days(month)[when] for month in found.months if month.first == when.replace(day=1))


def test_no_sessions_no_overview():
    assert month_overview([], TODAY) is None
    assert overview() is None


@pytest.mark.parametrize("count", [1, 2, 3])
def test_one_calendar_per_month_with_a_session(zurich, count):
    for month in range(count):
        make_session(title=f"In {month + 3}", starts_at=at(month + 3, 10))
        make_session(title=f"Also in {month + 3}", starts_at=at(month + 3, 20))
    found = overview()
    assert [month.first for month in found.months] == [date(2030, month + 3, 1) for month in range(count)]
    assert found.cut is False


def test_at_most_three_months_and_the_cut_is_said(zurich):
    for month in (5, 3, 9, 4):  # made out of order: the months come in date order
        make_session(starts_at=at(month, 10))
    found = overview()
    assert [month.first for month in found.months] == [date(2030, 3, 1), date(2030, 4, 1), date(2030, 5, 1)]
    assert found.cut is True


def test_a_month_without_sessions_between_two_is_left_out(zurich):
    make_session(starts_at=at(3, 10))
    make_session(starts_at=at(6, 10))
    assert [month.first for month in overview().months] == [date(2030, 3, 1), date(2030, 6, 1)]


def test_weeks_are_monday_first_with_the_names_of_django(zurich):
    make_session(starts_at=at(3, 10))
    with translation.override("de"):
        found = overview()
    for week in found.months[0].weeks:
        assert [day.date.weekday() for day in week] == [0, 1, 2, 3, 4, 5, 6]
    assert found.weekdays == (("Mo", "Montag"), ("Di", "Dienstag"), ("Mi", "Mittwoch"), ("Do", "Donnerstag"),
                              ("Fr", "Freitag"), ("Sa", "Samstag"), ("So", "Sonntag"))
    with translation.override("en"):
        assert overview().weekdays[0] == ("Mon", "Monday") and overview().weekdays[6] == ("Sun", "Sunday")


def test_a_month_that_starts_on_a_sunday_and_ends_on_a_monday(zurich):
    """September 2030: the first row holds six days of August, the last six of October."""
    make_session(starts_at=at(9, 1))
    make_session(starts_at=at(9, 30))
    (month,) = overview().months
    first, last = month.weeks[0], month.weeks[-1]
    assert [day.in_month for day in first] == [False] * 6 + [True]
    assert first[6].date == date(2030, 9, 1) and first[6].anchor
    assert [day.in_month for day in last] == [True] + [False] * 6
    assert last[0].date == date(2030, 9, 30) and last[0].anchor
    assert len(month.weeks) == 6


def test_days_outside_the_month_are_empty_even_with_a_session(zurich):
    """31 January and 1 February 2030 share a week: each shows only in its own month's calendar."""
    end = make_session(starts_at=at(1, 31))
    start = make_session(starts_at=at(2, 1))
    january, february = overview().months
    outside = [day for week in january.weeks for day in week if day.date == date(2030, 2, 1)]
    assert outside and not outside[0].in_month and not outside[0].sessions and not outside[0].anchor
    outside = [day for week in february.weeks for day in week if day.date == date(2030, 1, 31)]
    assert outside and not outside[0].in_month and not outside[0].sessions and not outside[0].anchor
    assert days(january)[date(2030, 1, 31)].anchor == f"s-{end.public_id}"
    assert days(february)[date(2030, 2, 1)].anchor == f"s-{start.public_id}"


def test_a_day_leads_to_its_first_session_and_names_them_all(zurich):
    evening = make_session(title="Laternen basteln", starts_at=at(12, 17, 18))
    morning = make_session(title="Waldnachmittag mit Feuerstelle", starts_at=at(12, 17, 10))
    with translation.override("de"):
        day = day_of(overview(), date(2030, 12, 17))
    assert day.sessions == (morning, evening)  # in time order
    assert day.anchor == f"s-{morning.public_id}"
    assert day.label == "Dienstag, 17. Dezember: Waldnachmittag mit Feuerstelle; Laternen basteln"
    with translation.override("en"):
        day = day_of(overview(), date(2030, 12, 17))
    assert day.label == "Tuesday, December 17: Waldnachmittag mit Feuerstelle; Laternen basteln"


def test_titles_are_joined_by_semicolons_since_a_title_can_hold_a_comma(zurich):
    make_session(title="Wald, Feuer und Wurst", starts_at=at(12, 17, 10))
    make_session(title="Singen", starts_at=at(12, 17, 14))
    assert day_of(overview(), date(2030, 12, 17)).label.endswith(": Wald, Feuer und Wurst; Singen")


def test_a_day_without_sessions_has_no_link(zurich):
    make_session(starts_at=at(12, 17))
    day = day_of(overview(), date(2030, 12, 18))
    assert (day.sessions, day.anchor, day.label, day.dots) == ((), "", "", ())


@pytest.mark.parametrize("count, shown", [(1, 1), (3, 3), (5, 3)])
def test_one_dot_per_session_at_most_three(zurich, count, shown):
    for hour in range(count):
        make_session(title=f"Session {hour}", starts_at=at(12, 17, 9 + hour))
    day = day_of(overview(), date(2030, 12, 17))
    assert len(day.sessions) == count and len(day.dots) == shown
    assert day.label.count(";") == count - 1  # every title is named, also beyond the third dot


def test_a_dot_is_the_first_coloured_category_or_the_club_colour(zurich):
    plain = Category.objects.create(name="Alle", order=0)
    orange = Category.objects.create(name="Basteln", order=1, colour="orange")
    sky = Category.objects.create(name="Draussen", order=2, colour="sky")
    make_session(title="Coloured", starts_at=at(12, 17, 9)).categories.add(sky, plain, orange)
    make_session(title="Plain only", starts_at=at(12, 17, 10)).categories.add(plain)
    make_session(title="None", starts_at=at(12, 17, 11))
    assert day_of(overview(), date(2030, 12, 17)).dots == ("#E69F00", None, None)


def test_today_past_days_and_a_session_under_way_since_yesterday(zurich):
    """Ruling 1464 (amends 919): a session under way since yesterday counts on today, so
    yesterday is quiet like every day before today, and today leads to it."""
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)
    start = timezone.make_aware(datetime.combine(yesterday, datetime.min.time().replace(hour=10)))
    running = make_session(title="Lager", starts_at=start, ends_at=start + timedelta(days=3))
    # Today has one too, which began after the camp.
    heute = make_session(title="Heute", starts_at=timezone.make_aware(datetime.combine(today, datetime.min.time())),
                         ends_at=start + timedelta(days=3))
    found = month_overview(upcoming_sessions(timezone.now()), today)
    assert found.months[0].first == today.replace(day=1)
    day = day_of(found, today)
    assert day.today and not day.past and not day.quiet
    assert day.sessions == (running, heute) and day.anchor == f"s-{running.public_id}"
    earlier = [d for month in found.months for d in days(month).values() if d.date < today]
    assert all(d.past and d.quiet and not d.anchor and not d.sessions for d in earlier)
    later = [d for month in found.months for d in days(month).values() if d.date > today]
    assert not any(d.past or d.quiet or d.today for d in later)


# Ruling 1464: «today» is Monday 16 December 2030 in these.
MONDAY_16 = date(2030, 12, 16)


def a_season_course(**extra):
    """A course since September that runs until March: under way on every «today» below."""
    return make_session(title="Saisonkurs", starts_at=at(9, 5, 9), ends_at=at(3, 29, 12, year=2031), **extra)


def test_a_session_under_way_since_an_earlier_month_takes_no_calendar(zurich):
    """The review's case: the course from September took one of the three calendars and cut
    February. It counts on today, so the calendars are December, January and February."""
    course = a_season_course()
    make_session(title="Dez", starts_at=at(12, 19, 10))
    make_session(title="Jan", starts_at=at(1, 9, 10, year=2031))
    make_session(title="Feb", starts_at=at(2, 13, 10, year=2031))
    with translation.override("de"):
        found = overview(MONDAY_16)
    assert [month.first for month in found.months] == [date(2030, 12, 1), date(2031, 1, 1), date(2031, 2, 1)]
    assert found.cut is False
    today = day_of(found, MONDAY_16)
    assert today.today and today.sessions == (course,) and today.anchor == f"s-{course.public_id}"
    assert today.label == "Montag, 16. Dezember: Saisonkurs" and today.dots == (None,)
    assert all(d.quiet and not d.anchor for d in days(found.months[0]).values() if d.date < MONDAY_16)


def test_today_leads_to_the_session_under_way_first_then_names_its_own(zurich):
    """Today's link goes to the first of its sessions in the list's order, which is time order:
    a session under way began before today's own, and of two under way, the one that began first."""
    course = a_season_course()
    camp = make_session(title="Lager", starts_at=at(12, 14, 10), ends_at=at(12, 20, 16))
    own = make_session(title="Singen", starts_at=at(12, 16, 9))
    with translation.override("en"):
        today = day_of(overview(MONDAY_16), MONDAY_16)
    assert today.sessions == (course, camp, own) and today.anchor == f"s-{course.public_id}"
    assert today.label == "Monday, December 16: Saisonkurs; Lager; Singen"


def test_a_session_under_way_on_its_own_gives_todays_month(zurich):
    """With nothing else to show, the overview is today's month, never September."""
    course = a_season_course()
    (month,) = overview(MONDAY_16).months
    assert month.first == date(2030, 12, 1)
    assert [d.date for d in days(month).values() if d.anchor] == [MONDAY_16]
    assert day_of(overview(MONDAY_16), MONDAY_16).anchor == f"s-{course.public_id}"


def test_a_session_that_starts_today_or_later_keeps_its_own_day(zurich):
    """Only one that began before today moves: today's and later ones stay on their days."""
    later = make_session(title="Wald", starts_at=at(12, 17, 10))
    early = make_session(title="Früh", starts_at=at(12, 16, 0, 15))
    found = overview(MONDAY_16)
    assert day_of(found, MONDAY_16).sessions == (early,)
    assert day_of(found, date(2030, 12, 17)).sessions == (later,)


def test_days_are_local_around_zurich_midnight(zurich):
    """00:30 on 1 February in Zurich is still 31 January in UTC; 23:30 on 31 January is not."""
    late = make_session(title="Late", starts_at=at(1, 31, 23, 30))
    early = make_session(title="Early", starts_at=at(2, 1, 0, 30))
    assert early.starts_at.astimezone(ZoneInfo("UTC")).day == 31
    found = overview()
    assert [month.first for month in found.months] == [date(2030, 1, 1), date(2030, 2, 1)]
    assert day_of(found, date(2030, 1, 31)).sessions == (late,)
    assert day_of(found, date(2030, 2, 1)).sessions == (early,)


# --- the page (Rulings 903, 904, 906, 913, 916, 917, 920, 921; plan task 3) --------------------

from django.db import connection  # noqa: E402
from django.template.loader import render_to_string  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402

from tests.test_card_style import EDGE, masked, rules  # noqa: E402

MONTH_CSS = ROOT / "signups/static/signups/month.css"
SITE_CSS = ROOT / "signups/static/signups/site.css"
SHEET = re.compile(r'<link rel="stylesheet" href="[^"]*/signups/month\.css">')
MONTH_TAG = re.compile(r'<script src="[^"]*/signups/month\.js" defer></script>')  # Ruling 2226
BOX = re.compile(r'<section class="card month-box" aria-labelledby="month-overview-heading">.*?</section>', re.S)
CUT = "More months are in the list below."
SITE_CSS_SHA256 = "11c36723a4a09893b771d7966b5ca8e92143ddca29d98fb892905089ce077633"  # as round 52 left it


def home(client, query=None, **extra):
    response = client.get("/", query or {}, **{**EN, **extra})
    assert response.status_code == 200
    return response.content.decode()


def box(html):
    found = BOX.findall(html)
    assert len(found) <= 1
    return found[0] if found else None


def a_programme(spotlight_first=True):
    """Fixed sessions far ahead: two in March, one in April, the spotlight first or second."""
    make_session(title="Basteln", place="Raum 1", starts_at=at(3, 14), public_id="month01",
                 spotlight=spotlight_first)
    make_session(title="Waldtag", place="Wald", starts_at=at(3, 16), public_id="month02",
                 spotlight=not spotlight_first)
    make_session(title="Singen", place="Saal", starts_at=at(4, 23), public_id="month03")


def test_off_the_page_has_no_overview_no_ids_and_no_sheet(client, zurich):
    a_programme()
    html = home(client)
    assert "month-box" not in html and 'id="s-' not in html and "month.css" not in html


@pytest.mark.parametrize("layout", ["list", "cards"])
@pytest.mark.parametrize("spotlight_first", [True, False])
def test_on_the_page_differs_only_by_the_overview_the_ids_and_the_sheet(client, zurich, layout,
                                                                         spotlight_first):
    """Ruling 913: off, every page is as before (the golden pages keep their hashes); on, it
    gains only the overview, the ids, the stylesheet link and, with two months, the script's
    tag (Ruling 2226)."""
    a_programme(spotlight_first)
    set_appearance(layout=layout, motion="fade")
    off = masked(home(client))
    set_appearance(month_overview=True)
    on = masked(home(client))
    assert box(on) and len(SHEET.findall(on)) == 1 and len(MONTH_TAG.findall(on)) == 1
    ids = re.findall(r' id="s-[\w-]+"', on)
    assert len(ids) == 3  # each shown session once: the rows, and the spotlight when the list leaves it out
    stripped = re.sub(r' id="s-[\w-]+"', "", MONTH_TAG.sub("", SHEET.sub("", BOX.sub("", on))))
    assert stripped == off


def test_the_ids_are_on_the_rows_and_on_the_spotlight_the_list_leaves_out(client, zurich):
    a_programme(spotlight_first=True)
    set_appearance(month_overview=True)
    html = home(client)
    assert '<div class="card spotlight-card" id="s-month01">' in html
    assert '<li id="s-month02">' in html and '<li id="s-month03">' in html
    overview = box(html)
    assert overview.index('href="#s-month01"') < overview.index('href="#s-month02"') \
        < overview.index('href="#s-month03"')


def test_a_session_under_way_since_an_earlier_month_keeps_its_row_and_today_leads_to_it(client, zurich):
    """Ruling 1464 on the page: the list shows the course as before, in its own month; the
    overview starts at today's month, and today's number leads to the course's row."""
    now = timezone.localtime()
    started = now - timedelta(days=100)
    make_session(title="Saisonkurs", starts_at=started, ends_at=now + timedelta(days=100), public_id="course1")
    set_appearance(month_overview=True)
    html = home(client)
    assert '<li id="s-course1">' in html  # its row, unchanged
    overview = box(html)
    with translation.override("en"):
        assert re.findall(r"<caption>([^<]*)</caption>", overview)[0] == date_format(now, "F Y")
    links = re.findall(r'<a href="#s-(\w+)"( aria-current="date")?>(\d+) ', overview)
    assert links == [("course1", ' aria-current="date"', str(now.day))]


def test_a_spotlight_the_list_keeps_has_no_id(client, zurich):
    a_programme(spotlight_first=False)
    set_appearance(month_overview=True)
    html = home(client)
    assert '<div class="card spotlight-card">' in html
    assert all(f'<li id="s-month0{n}">' in html for n in (1, 2, 3))


def test_a_page_whose_only_session_is_the_spotlight_shows_the_overview(client, zurich):
    make_session(title="Basteln", starts_at=at(3, 14), public_id="only01", spotlight=True)
    set_appearance(month_overview=True)
    html = home(client)
    assert "<li" not in html.split('class="spotlight')[1].split("</main>")[0]  # the list is empty
    assert '<div class="card spotlight-card" id="s-only01">' in html
    assert 'href="#s-only01"' in box(html)


def test_the_box_comes_after_the_spotlight_and_before_the_list(client, zurich):
    a_programme(spotlight_first=False)
    set_appearance(month_overview=True)
    html = home(client)
    assert html.index('class="spotlight') < html.index("month-box") < html.index('<h2 class="month">')


def test_the_session_page_never_carries_the_rows_ids(client, zurich):
    """The ids are home.html's, never _session_row.html's, which the session page shares."""
    a_programme()
    set_appearance(month_overview=True)
    response = client.get("/s/month01/", **EN)
    assert response.status_code == 200
    html = response.content.decode()
    assert "Waldtag" in html and 'id="s-' not in html and "month.css" not in html
    assert "id=" not in (ROOT / "signups/templates/signups/_session_row.html").read_text()


def test_the_stylesheet_only_with_an_overview_and_before_the_motion_sheet(client, zurich):
    set_appearance(month_overview=True, motion="rise", layout="cards")
    assert "month.css" not in home(client)  # ticked, but nothing to show
    a_programme()
    html = home(client)
    sheets = re.findall(r'<link rel="stylesheet" href="[^"]*/signups/(\w+)\.css">', html)
    # status.css (Ruling 3521), then lines.css (Ruling 3605) right after site.css on every themed
    # page (Ruling 3653a).
    assert sheets == ["site", "status", "lines", "cards", "spotlight", "month", "motion"]  # motion stays last (Ruling 642)


def test_the_query_count_is_the_same_on_and_off(client, zurich):
    a_programme()
    for n in range(6):  # distinct titles: dates of a kind would share a card (round 63, Ruling 1950m)
        make_session(title=f"Session {n}", starts_at=at(5 + n % 3, 1 + n)).categories.add(
            Category.objects.get_or_create(name=f"Kat {n % 2}", colour="orange")[0])

    def count():
        home(client)  # the cache warms up
        with CaptureQueriesContext(connection) as queries:
            home(client)
        return len(queries.captured_queries)

    off = count()
    set_appearance(month_overview=True)
    assert count() == off


@pytest.mark.parametrize("sessions", [1, 10])
def test_on_the_home_page_keeps_its_query_pin(client, django_assert_max_num_queries, sessions):
    """test_member_pages pins at most 7 with a cold cache; the overview adds none (Ruling 908)."""
    set_appearance(month_overview=True)
    for n in range(sessions):
        make_session(max_people=10, starts_at=timezone.now() + timedelta(days=1 + n))
    with django_assert_max_num_queries(7):
        assert "month-box" in home(client)


def test_the_calendar_in_english(client, zurich):
    orange = Category.objects.create(name="Basteln", colour="orange")
    make_session(title="Wald, Feuer", starts_at=at(12, 17, 10), public_id="dec01").categories.add(orange)
    make_session(title="Singen", starts_at=at(12, 17, 15), public_id="dec02")
    set_appearance(month_overview=True)
    overview = box(home(client))
    assert '<h2 class="vh" id="month-overview-heading">Month overview</h2>' in overview
    assert '<table class="month-grid">' in overview and "<caption>December 2030</caption>" in overview
    assert ('<th scope="col"><span aria-hidden="true">Mon</span><span class="vh">Monday</span></th>'
            in overview)
    assert ('<td><a href="#s-dec01">17 <span class="vh">Tuesday, December 17: Wald, Feuer; Singen</span>'
            '<span class="dots"><i class="dot" aria-hidden="true" style="background:#E69F00"></i>'
            '<i class="dot dot-club" aria-hidden="true"></i></span></a></td>') in overview
    assert "<td><span>18</span></td>" in overview  # a coming day without sessions
    assert re.findall(r"<td></td>", overview)  # December 2030 starts on a Sunday
    assert CUT not in overview


def test_the_calendar_in_german(client, zurich):
    make_session(title="Waldnachmittag", starts_at=at(12, 17, 10), public_id="dec01")
    set_appearance(month_overview=True)
    overview = box(home(client, HTTP_ACCEPT_LANGUAGE="de"))
    assert "<caption>Dezember 2030</caption>" in overview
    assert '<th scope="col"><span aria-hidden="true">Mo</span><span class="vh">Montag</span></th>' in overview
    assert '<a href="#s-dec01">17 <span class="vh">Dienstag, 17. Dezember: Waldnachmittag</span>' in overview


def test_today_and_past_days():
    """Rendered from the data, so the days are fixed: «today» is 16 December 2030."""
    make_session(title="Singen", starts_at=at(12, 17, 10), public_id="dec01")
    with translation.override("en"):
        found = month_overview(upcoming_sessions(timezone.now()), date(2030, 12, 16))
        html = render_to_string("signups/_month_overview.html", {"overview": found})
    assert '<td><span aria-current="date">16</span></td>' in html
    assert '<td class="past"><span>15</span></td>' in html and '<td class="past"><span>1</span></td>' in html
    assert html.count('class="past"') == 15
    with translation.override("en"):
        found = month_overview(upcoming_sessions(timezone.now()), date(2030, 12, 17))
        html = render_to_string("signups/_month_overview.html", {"overview": found})
    assert '<td><a href="#s-dec01" aria-current="date">17 <span class="vh">' in html


def test_the_category_filter_gives_its_own_months(client, zurich):
    crafts, songs = Category.objects.create(name="Basteln"), Category.objects.create(name="Singen")
    Category.objects.create(name="Leer")  # exists, but no session has it
    make_session(starts_at=at(3, 14), public_id="cat01").categories.add(crafts)
    make_session(starts_at=at(5, 14), public_id="cat02").categories.add(songs)
    set_appearance(month_overview=True)
    crafts_box = box(home(client, {"category": "basteln"}))
    assert "March 2030" in crafts_box and "May 2030" not in crafts_box and "#s-cat02" not in crafts_box
    songs_box = box(home(client, {"category": "singen"}))
    assert "May 2030" in songs_box and "March 2030" not in songs_box
    html = home(client, {"category": "leer"})
    assert box(html) is None and "month.css" not in html  # a chosen category with none: no overview
    every = box(home(client, {"category": "unknown"}))
    assert "March 2030" in every and "May 2030" in every


def test_cut_months_are_said_after_the_last_calendar(client, zurich):
    for month in (3, 4, 5, 6):
        make_session(title=f"In {month}", starts_at=at(month, 14))
    set_appearance(month_overview=True)
    html = home(client)
    overview = box(html)
    assert overview.count('<table class="month-grid">') == 3 and "June 2030" not in overview
    assert overview.rindex("</table>") < overview.index(f'<p class="hint">{CUT}</p>')
    assert "In\u00a06" in html  # the list still shows it, «In 6» kept together (Ruling 3605)


# --- the editor's preview (Rulings 907, 912) ---------------------------------------------------

def preview_page(client, **params):
    """The editor's home preview without round 65's marks, which are tested there: the box's is
    Ruling 2161's, and the BOX pattern is the real page's opening tag (Ruling 2228)."""
    from tests.test_point_at_the_preview import unmarked

    response = client.get(PREVIEW_URL, params, **EN)
    assert response.status_code == 200
    return unmarked(response.content.decode())


def test_the_preview_shows_the_overview_when_ticked(admin_client, zurich):
    for n in range(5):
        make_session(title=f"Abend {n}", starts_at=at(3, 10 + n), public_id=f"prev0{n}")
    html = preview_page(admin_client, month_overview="1")
    overview = box(html)
    # The same first three as the list.
    assert [f'href="#s-prev0{n}"' in overview for n in range(5)] == [True, True, True, False, False]
    assert SHEET.search(html)
    html = preview_page(admin_client, month_overview="0")
    assert box(html) is None and not SHEET.search(html) and 'id="s-' not in html


def test_the_preview_without_sessions_has_no_overview(admin_client):
    html = preview_page(admin_client, month_overview="1")
    assert box(html) is None and "There are no upcoming sessions at the moment." in html


# --- month.css (Rulings 903, 905, 906, 917, 920, 921) ------------------------------------------

def month_css():
    return MONTH_CSS.read_text(encoding="utf-8")


def test_the_sheet_stays_within_its_cap():
    assert 0 < MONTH_CSS.stat().st_size <= 3200  # Ruling 3602 (2400 by Ruling 2208, 1800 before)


def test_the_sheet_uses_the_themes_properties_only():
    css = re.sub(r"/\*.*?\*/", "", month_css(), flags=re.S)
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(|oklch\(", css)
    for name in set(re.findall(r"var\((--[\w-]+)", css)):
        assert name in ("--accent", "--accent-edge", "--card", "--text", "--muted", "--link", "--radius",
                        "--font", "--heading-font",
                        # The row's own fades (Ruling 3602), set in this sheet.
                        "--fl", "--fr", "--fade"), name


def test_the_grid_cells_and_dots():
    found = {selector: dict(declarations) for context, selector, declarations in rules(month_css()) if not context}
    assert found[".month-grid"]["table-layout"] == "fixed"
    assert found[".month-box"]["padding-inline"] == ".5rem"  # Ruling 917
    # The grid is the tables' row's, as the box's was (Ruling 2223).
    assert found[".months"]["display"] == "grid" and found[".months"]["gap"] == "1rem"
    assert "minmax(min(100%, 17rem), 1fr)" in found[".months"]["grid-template-columns"]
    assert found[".months"]["align-items"] == "start"  # a four-week month keeps its height
    assert found[".month-grid td > *"]["min-height"] == "3rem"  # the link fills its cell
    assert found[".dot-club"]["background"] == "var(--accent)"
    assert found[".month-grid .past"]["color"] == "var(--muted)"  # never opacity (Ruling 918)
    assert "opacity" not in month_css()
    # Ruling 3602: a bar along the top, no longer a ring like the focus ring.
    assert found['.month-grid [aria-current="date"]']["box-shadow"] == "inset 0 3px 0 var(--accent-edge)"


def test_a_target_is_outlined_and_clear_of_the_top():
    found = {selector: dict(declarations) for _context, selector, declarations in rules(month_css())}
    target = found[".session-list > li:target, .spotlight-card:target"]
    assert target["outline"] == "3px solid var(--accent-edge)"
    assert target["outline-offset"] == "3px" and target["border-radius"] == "var(--radius)"
    # 1rem of room (Ruling 920), plus the 1.25rem a row rises from: the browser aligns a row
    # where Rise starts it, then it rises (Ruling 924c).
    assert found[".session-list > li, .spotlight-card"]["scroll-margin-top"] == "2.25rem"


def test_on_paper_the_overview_is_hidden():
    assert ("@media print",) in {context for context, _selector, _declarations in rules(month_css())}
    assert [(selector, declarations) for context, selector, declarations in rules(month_css())
            if context == ("@media print",)] == [(".month-box", [("display", "none")])]


def test_no_rule_draws_a_cards_edge():
    """Ruling 572: the box is a card with the card style of round 41; this sheet leaves its edge."""
    for _context, selector, declarations in rules(month_css()):
        if "month-box" in selector or "spotlight-card" in selector:
            assert not [name for name, _value in declarations if EDGE.match(name)], selector


def test_site_css_is_unchanged():
    """Ruling 921: site.css has no room; the overview's rules are in month.css."""
    from hashlib import sha256

    assert SITE_CSS.stat().st_size == 20190
    assert sha256(SITE_CSS.read_bytes()).hexdigest() == SITE_CSS_SHA256


# --- months side by side on a phone (round 66, Rulings 2201-2210, 2221-2228) -------------------

ICONS = ROOT / "signups/templates/signups/icons"
NAV = re.compile(r'<div class="month-nav" hidden>.*?</div>', re.S)
ROW = re.compile(r'<div class="months">(.*?)</div>', re.S)


def icon(name):
    return (ICONS / f"{name}.svg").read_text(encoding="utf-8")


def months_of(count):
    """A session in each of ``count`` months, from March 2030."""
    for month in range(3, 3 + count):
        make_session(title=f"In {month}", starts_at=at(month, 14), public_id=f"row0{month}")


@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_the_tables_sit_in_a_row_inside_the_box(client, zurich, count):
    """Ruling 2202: one wrapper for the tables, after the heading (and the buttons) and before
    the hint; with one month too, since the wide grid is on it (Ruling 2223)."""
    months_of(count)
    set_appearance(month_overview=True)
    overview = box(home(client))
    row = ROW.findall(overview)
    assert len(row) == 1
    assert row[0].count('<table class="month-grid">') == min(count, 3) == overview.count("<table")
    assert overview.index("</h2>") < overview.index('<div class="months">')
    if count > 3:
        assert overview.index(row[0]) + len(row[0]) < overview.index('<p class="hint">')


@pytest.mark.parametrize("count", [2, 3])
def test_previous_and_next_with_two_or_three_months(client, zurich, count):
    """Rulings 2204, 2225, 2228: a hidden nav above the row, two stepper buttons, the words for
    screen readers and a chevron hidden from them."""
    months_of(count)
    set_appearance(month_overview=True)
    overview = box(home(client))
    assert NAV.findall(overview) == [
        '<div class="month-nav" hidden>'
        f'<button type="button" class="step">{icon("chevron-left")}<span class="vh">Previous month</span></button>'
        f'<button type="button" class="step">{icon("chevron-right")}<span class="vh">Next month</span></button>'
        '</div>'
    ]
    assert overview.index("</h2>") < overview.index("month-nav") < overview.index('<div class="months">')
    assert overview.startswith('<section class="card month-box" aria-labelledby="month-overview-heading">')


def test_the_chevrons_are_hidden_from_screen_readers():
    for name in ("chevron-left", "chevron-right"):
        svg = icon(name)
        assert svg.startswith('<svg class="icon" ') and 'aria-hidden="true"' in svg and 'focusable="false"' in svg


def test_one_month_has_no_buttons(client, zurich):
    months_of(1)
    set_appearance(month_overview=True)
    overview = box(home(client))
    assert "month-nav" not in overview and "<button" not in overview


def test_no_carousel_words_for_screen_readers(client, zurich):
    """Ruling 2206: no roledescription, no live region, nothing hidden but the chevrons and the
    weekdays' short names."""
    months_of(3)
    set_appearance(month_overview=True)
    overview = box(home(client))
    for word in ("aria-roledescription", "aria-live", "role=", "aria-hidden=\"false\""):
        assert word not in overview, word
    hidden = re.findall(r'<(\w+)[^>]*aria-hidden="true"', overview)
    assert set(hidden) == {"span", "i", "svg"} and hidden.count("svg") == 2


def test_the_preview_has_no_buttons(admin_client, zurich):
    """Ruling 2227: the preview's page is inert, so the buttons are left out on the server."""
    months_of(3)
    html = preview_page(admin_client, month_overview="1")
    overview = box(html)
    assert overview.count('<table class="month-grid">') == 3 and ROW.search(overview)
    assert "month-nav" not in overview and "<button" not in overview


@pytest.mark.parametrize("count, tags", [(0, 0), (1, 0), (2, 1), (3, 1), (4, 1)])
def test_the_script_only_with_two_months_or_more(client, zurich, count, tags):
    """Rulings 2207, 2226: month.js, deferred, in the scripts block right after the sheet, only
    when there are buttons for it."""
    months_of(count)
    set_appearance(month_overview=True)
    html = home(client)
    head = html[:html.index("</head>")]
    assert len(MONTH_TAG.findall(html)) == len(MONTH_TAG.findall(head)) == tags
    assert html.count("month.js") == tags
    if tags:
        assert re.search(SHEET.pattern + MONTH_TAG.pattern, head)


def test_no_script_without_the_overview(client, zurich):
    months_of(3)
    assert "month.js" not in home(client)


def test_the_preview_has_no_script(admin_client, zurich):
    """Ruling 2227: left out on the server, as motion.css is; the row's sheet stays."""
    months_of(3)
    html = preview_page(admin_client, month_overview="1")
    assert box(html) and SHEET.search(html) and "month.js" not in html


# --- month.css: the row (Rulings 2201-2203, 2208, 2222-2225) ----------------------------------

QUERY = "@container month (width < 35rem)"
NARROW_ROW = ".months:has(> :nth-child(2))"  # two months or more: one alone is as before (Ruling 2250c)
NARROW_MONTH = ".months > :not(:only-child)"


def found_rules(context=()):
    return {selector: dict(declarations) for found, selector, declarations in rules(month_css()) if found == context}


def test_the_box_is_the_container_and_the_grid_left_it():
    """Rulings 2222, 2223: the box is the query's container; its grid is its row's now, and
    the hint keeps its place with a margin."""
    found = found_rules()
    # Ruling 3602: a one-cell grid, the arrows over the months; the hint the row below.
    assert found[".month-box"] == {"container": "month / inline-size", "padding-inline": ".5rem", "display": "grid"}
    assert found[".month-box .hint"] == {"margin": "1rem .5rem 0", "grid-row": "2"}  # the gap it had in the grid
    assert "grid-column" not in month_css()


def test_the_buttons_wrapper():
    """Ruling 2225: the buttons are the steppers of site.css; the sheet only lines them up."""
    assert found_rules()[".month-nav"] == {"display": "flex", "justify-content": "end", "gap": ".5rem"}
    assert ".step" not in month_css()


def test_the_query_is_where_the_grid_takes_a_second_column():
    """Rulings 2201, 2222: 35rem is two 17rem months and the 1rem gap, on the box's content
    box; the query and the grid agree."""
    contexts = {context for context, _selector, _declarations in rules(month_css()) if context}
    assert contexts == {(QUERY,), ("@media (forced-colors: active)",), ("@media print",)}
    grid = found_rules()[".months"]
    month = float(re.search(r"minmax\(min\(100%, ([\d.]+)rem\), 1fr\)", grid["grid-template-columns"]).group(1))
    gap = float(re.fullmatch(r"([\d.]+)rem", grid["gap"]).group(1))
    assert float(re.search(r"width < ([\d.]+)rem", QUERY).group(1)) == 2 * month + gap


def test_the_query_is_in_rem_which_larger_text_scales():
    """Ruling 2222: rem in a container query follows the root, which larger text sizes, so the
    query moves with the grid's 17rem."""
    from theming.theme import LARGER_TEXT

    assert LARGER_TEXT.startswith("html{font-size:")
    assert re.findall(r"@container[^{]*", month_css()) == [QUERY + " "]
    assert re.fullmatch(r"@container month \(width < [\d.]+rem\)", QUERY)


def test_the_narrow_row():
    """Ruling 2202 as 2223 and 2224 amend it: a flex row that scrolls sideways and snaps to each
    month; a month a little narrower than the row so the next one peeks in."""
    found = found_rules((QUERY,))
    assert set(found) == {NARROW_ROW, NARROW_MONTH}
    assert found[NARROW_ROW] == {
        "display": "flex", "overflow-x": "auto", "scroll-snap-type": "x mandatory",
        "overscroll-behavior-x": "contain", "scrollbar-width": "thin",
        # Room for a day's focus ring, 3px and 2px off (Ruling 2224), the tables where they were.
        "padding": ".375rem", "margin-inline": "-.375rem", "scroll-padding-inline": ".375rem",
        # The words hidden in the days are placed absolutely: with the row as their containing
        # block they scroll and clip with it, and never widen the page (Ruling 2250g).
        "position": "relative",
        # Ruling 3602: the month cut at an edge fades out over what peeks in, at most 2rem.
        "--fade": "clamp(0px, min(14cqi, 100cqi - 17rem) - .625rem, 2rem)",
        "mask-image": "linear-gradient(to right, transparent, black var(--fl, 0px), "
                      "black calc(100% - var(--fr, 0px)), transparent)",
    }
    assert found[NARROW_MONTH] == {"flex": "0 0 max(86%, min(100%, 17rem))", "min-width": "0",
                                   "scroll-snap-align": "start"}
    # The grid's gap and align-items hold for the row too: the same element.
    assert found_rules()[".months"]["gap"] == "1rem" and found_rules()[".months"]["align-items"] == "start"


def test_the_scrollbar_is_never_hidden():
    """Ruling 2203."""
    css = month_css()
    assert "scrollbar-width: none" not in css and "::-webkit-scrollbar" not in css
    assert "overflow-x: hidden" not in css


# --- month.js (Rulings 2204, 2205, 2207, 2226) -------------------------------------------------

MONTH_JS = ROOT / "signups/static/signups/month.js"
# Every string the script may hold: selectors, attribute and event names, the media query and
# the scroll behaviours. Nothing a person reads: the words are in the page (Ruling 2207).
NOT_WORDS = {"use strict", ".month-box", ".months", ".month-nav", "button", "aria-disabled", "true",
             "(prefers-reduced-motion: reduce)", "auto", "smooth", "click", "onscrollend", "scrollend", "scroll",
             # Where the focus goes when the nav hides on it (the review, Ruling 2263).
             ":focus-within", "a[href]", "[href],button,input,select,textarea,[tabindex]"}


def month_js(comments=False):
    js = MONTH_JS.read_text(encoding="utf-8")
    return js if comments else re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S)


def test_the_script_is_found_and_small():
    from django.contrib.staticfiles import finders

    assert finders.find("signups/month.js") == str(MONTH_JS)
    # Ruling 2266: 2262 said 1,700, for its own change; with 2263's focus move and the stop
    # without scrollend, 2,100 (2226 said 1,600, 2207 1,200).
    assert 0 < MONTH_JS.stat().st_size <= 2100


def test_the_script_holds_no_words():
    js = month_js()
    assert "'" not in js and "`" not in js  # every string in double quotes, so all are seen below
    assert set(re.findall(r'"([^"]*)"', js)) <= NOT_WORDS
    assert "textContent" not in js and "innerHTML" not in js and "aria-label" not in js


def test_the_script_finds_the_box_and_touches_nothing_else():
    js = month_js()
    assert re.findall(r"document\.\w+", js) == ["document.querySelectorAll"]
    assert 'document.querySelectorAll(".month-box")' in js
    assert '.querySelector(".months")' in js and '.querySelector(".month-nav")' in js
    assert "return;" in js or "continue;" in js  # a box without its row or buttons is left alone


def test_the_buttons_are_aria_disabled_at_the_ends_never_disabled():
    """Ruling 2205: a focused button that became disabled would drop the focus."""
    js = month_js()
    assert '"aria-disabled"' in js
    assert not re.search(r'\.disabled\b|"disabled"', js)


def test_the_script_scrolls_the_row_smoothly_unless_asked_not_to():
    """Rulings 2205, 2226: row.scrollTo, never scrollIntoView; instant for reduced motion."""
    js = month_js()
    assert "row.scrollTo({" in js and "scrollIntoView" not in js
    assert 'matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"' in js


def test_the_script_follows_the_rows_size_and_scroll():
    """Ruling 2204: shown only while the row overflows; Ruling 2205: the states follow a swipe,
    on scrollend where the browser has it, else on scroll once a frame."""
    js = month_js()
    assert "new ResizeObserver(" in js and ".observe(row)" in js
    assert "nav.hidden = " in js and "scrollWidth" in js and "clientWidth" in js
    assert '"onscrollend" in window' in js and '"scrollend"' in js and '"scroll"' in js
    assert "requestAnimationFrame(" in js


# --- month.js in node, on a stand-in row (the review, Rulings 2262, 2263, 2265) --------------

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")

# As tests/test_point_at_the_preview.py's in_page: a scenario sets up a box, loads the script,
# plays events and returns a result. Frames, timers and the row's smooth scroll run only when the
# scenario says so: frame() for the animation frames, wait() for the timers, glide() for one step
# of a smooth scroll and arrive() for its end.
ROW_PAGE = r"""
const MONTH_JS = process.argv[1];
const frames = [], timers = [], asked = [], observers = [];
let reduced = false, focused = null, goal = null, row, nav, back, ahead, outside;
function target(props) {
  const listeners = {};
  return Object.assign({
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
    fire(type, props) { (listeners[type] || []).forEach(fn => fn({ type, ...props })); },
    listening: () => Object.keys(listeners),
  }, props);
}
// An element: its tag, its attributes, and the elements in it in page order.
function element(tag, attributes = {}, kids = []) {
  const e = target({
    tag, kids, up: null, hidden: false,
    setAttribute(name, value) { attributes[name] = String(value); },
    removeAttribute(name) { delete attributes[name]; },
    hasAttribute: name => name in attributes,
    getAttribute: name => name in attributes ? attributes[name] : null,
    contains(other) { for (let o = other; o; o = o.up) if (o === e) return true; return false; },
    all: () => kids.flatMap(k => [k, ...k.all()]),
    // "tag", "[name]", "tag[name]", or a list of them; anything else is a mistake here.
    is: selector => selector.split(",").some(one => {
      const [, name, attribute] = one.trim().match(/^([a-z]*)(?:\[([a-z-]+)\])?$/) || [];
      if (name === undefined) throw new Error("selector " + one);
      return (!name || name === tag) && (!attribute || attribute in attributes) && !!(name || attribute);
    }),
    querySelector: selector => e.all().find(k => k.is(selector)) || null,
    querySelectorAll: selector => e.all().filter(k => k.is(selector)),
    matches(selector) {
      if (selector !== ":focus-within") throw new Error("matches " + selector);
      return e.contains(focused);
    },
    focus() { focused = e; },
  });
  kids.forEach(k => { k.up = e; });
  return e;
}
const link = () => element("a", { href: "#s-1" });
const day = () => element("span");
// A month: a table with its caption, days without a session, and a day link or none.
const month = (links, at) => Object.assign(
  element("table", {}, [element("caption"), day(), ...(links ? [link(), link()] : []), day()]), { offsetLeft: at });
global.window = target({});
global.requestAnimationFrame = fn => frames.push(fn);
global.setTimeout = (fn, ms) => timers.push({ fn, ms });
global.clearTimeout = id => { if (id) timers[id - 1] = null; };
global.matchMedia = query => ({ matches: query === "(prefers-reduced-motion: reduce)" && reduced });
global.ResizeObserver = window.ResizeObserver = class {
  constructor(fn) { observers.push(fn); }
  observe(seen) { if (seen !== row) throw new Error("observed another element"); }
};
// The box as at 390 px: months 300 px wide with the 16 px gap, after the row's 6 px padding, in a
// row 350 px wide; the last month's start lies past the end, so its scroll stops there.
function setup({ months = 3, width = 350, links = true, scrollend = true, extra = [] } = {}) {
  if (scrollend) window.onscrollend = null;
  const tables = Array.from({ length: months }, (_, n) => month(links, 6 + 316 * n));
  row = Object.assign(element("div", { class: "months" }, [...tables, ...extra]), {
    scrollLeft: 0, clientWidth: width, scrollWidth: Math.max(width, 6 + 316 * months - 16 + 6),
    scrollTo({ left, behavior }) {
      asked.push([left, behavior]);
      goal = Math.max(0, Math.min(left, row.scrollWidth - row.clientWidth));
      if (behavior == "auto") arrive();
    },
  });
  row.children = tables;
  back = element("button"); ahead = element("button");
  nav = element("div", { class: "month-nav" }, [back, ahead]);
  nav.hidden = true;
  outside = element("a", { href: "/" });
  const box = element("section", {}, [nav, row]);
  box.querySelector = s => ({ ".months": row, ".month-nav": nav })[s] || null;
  global.document = target({ querySelectorAll: s => s === ".month-box" ? [box] : [] });
  require(MONTH_JS);
  resize();
}
const resize = () => observers.forEach(fn => fn([]));
const frame = () => frames.splice(0).forEach(fn => fn(0));
const wait = () => timers.forEach((t, i) => { if (t) { timers[i] = null; t.fn(); } });
// A smooth scroll: one step a third of the way on, or its end; scrollend only where the browser has it.
const glide = () => { row.scrollLeft += Math.round((goal - row.scrollLeft) / 3); row.fire("scroll"); };
function arrive() {
  if (goal !== null) row.scrollLeft = goal;
  goal = null;
  row.fire("scroll");
  if ("onscrollend" in window) row.fire("scrollend");
}
// A swipe to ``x``.
const swipe = x => { goal = x; arrive(); };
const next = () => ahead.fire("click"), previous = () => back.fire("click");
const state = () => [row.scrollLeft, nav.hidden, back.getAttribute("aria-disabled"), ahead.getAttribute("aria-disabled")];
const result = (function () { SCENARIO })();
console.log(JSON.stringify(result));
"""


def on_a_row(scenario):
    """Run ``scenario`` (the body of a JS function) on the stand-in row; its return value."""
    out = subprocess.run(["node", "-e", ROW_PAGE.replace("SCENARIO", scenario), str(MONTH_JS)],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


@needs_node
@pytest.mark.parametrize("scrollend", [True, False])
def test_next_and_previous_go_to_the_start_of_the_month_after_and_before(scrollend):
    """Rulings 2205, 2250e: Next to the first month that starts after the row's position,
    Previous to the last that starts before it; the last month's scroll stops at the row's end."""
    assert on_a_row(f"setup({{ scrollend: {json.dumps(scrollend)} }});" + """
        const seen = [state()];
        for (const go of [next, next, previous, previous]) { go(); arrive(); frame(); wait(); seen.push(state()); }
        return [asked, seen];
    """) == [[[316, "smooth"], [632, "smooth"], [316, "smooth"], [0, "smooth"]],
             [[0, False, "true", None], [316, False, None, None], [594, False, None, "true"],
              [316, False, None, None], [0, False, "true", None]]]


@needs_node
def test_with_reduced_motion_the_row_jumps():
    assert on_a_row("""
        reduced = true; setup();
        next(); frame();
        return [asked, state()];
    """) == [[[316, "auto"]], [316, False, None, None]]


@needs_node
@pytest.mark.parametrize("scrollend", [True, False])
def test_aria_disabled_at_both_ends_and_in_the_middle_and_a_swipe_moves_it(scrollend):
    """Ruling 2205: at an end the button is aria-disabled and does nothing; the state follows a
    swipe too."""
    assert on_a_row(f"setup({{ scrollend: {json.dumps(scrollend)} }});" + """
        const seen = [state()];
        previous(); seen.push(asked.length);
        swipe(316); frame(); seen.push(state());
        swipe(594); frame(); seen.push(state());
        next(); seen.push(asked.length);
        swipe(0); frame(); seen.push(state());
        return seen;
    """) == [[0, False, "true", None], 0, [316, False, None, None], [594, False, None, "true"], 0,
             [0, False, "true", None]]


@needs_node
@pytest.mark.parametrize("months, width, hidden", [(3, 350, False), (2, 350, False), (3, 944, True), (3, 945, True),
                                                   (3, 943, True), (3, 942, False)])
def test_the_buttons_show_only_while_the_row_overflows(months, width, hidden):
    """Ruling 2204: 944 px holds the three months; with 2 px of slack, 942 overflows."""
    assert on_a_row(f"setup({{ months: {months}, width: {width} }}); return nav.hidden;") is hidden


@needs_node
@pytest.mark.parametrize("scrollend", [True, False])
def test_a_quick_second_click_steps_on_from_where_the_first_was_going(scrollend):
    """The review, Ruling 2262: a second click while the row still glides to the next month goes
    one month further, not to the same one again. Once the scroll has ended, at scrollend or
    where the browser has none once the row is still, a click steps from where the row is."""
    assert on_a_row(f"setup({{ scrollend: {json.dumps(scrollend)} }});" + """
        next(); glide(); next();
        const twice = asked.slice();
        arrive(); frame(); wait();
        const there = state();
        swipe(0); frame(); wait();
        next();
        return [twice, there, asked.at(-1)];
    """) == [[[316, "smooth"], [632, "smooth"]], [594, False, None, "true"], [316, "smooth"]]


@needs_node
def test_a_quick_previous_after_next_goes_back_from_where_next_was_going():
    """Ruling 2262: from the second month, Next then at once Previous lands on the second again."""
    assert on_a_row("""
        setup(); swipe(316); frame();
        next(); glide(); previous(); arrive(); frame();
        return [asked, state()];
    """) == [[[632, "smooth"], [316, "smooth"]], [316, False, None, None]]


@needs_node
@pytest.mark.parametrize("links, focus", [(True, "the first day link"), (False, "the first focusable")])
def test_when_the_nav_hides_on_a_focused_button_the_focus_goes_into_the_row(links, focus):
    """The review, Ruling 2263: turned wide, the row holds every month and the nav hides; the
    focus on its button would fall to the page. It goes to the row's first day link, or with none
    to the row's first element that takes the focus."""
    assert on_a_row(f"""
        setup({{ links: {json.dumps(links)}, extra: [element("button", {{ type: "button" }})] }});
        ahead.focus();
        row.clientWidth = row.scrollWidth; resize();
        const first = {json.dumps(links)} ? row.querySelector("a") : row.kids.at(-1);
        return [nav.hidden, focused === first, row.contains(focused)];
    """) == [True, True, True], focus


@needs_node
def test_when_the_nav_hides_with_the_focus_elsewhere_the_focus_stays():
    assert on_a_row("""
        setup(); outside.focus();
        row.clientWidth = row.scrollWidth; resize();
        const away = focused === outside;
        row.querySelector("a").focus();
        row.clientWidth = 350; resize(); row.clientWidth = row.scrollWidth; resize();
        return [nav.hidden, away, focused === row.querySelector("a")];
    """) == [True, True, True]
