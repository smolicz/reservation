"""Round 38: a notice from the club (Rulings 481-494 and 506-515; §6 binds)."""
import importlib
from datetime import date, datetime, timezone as dt_timezone
from io import StringIO
from zoneinfo import ZoneInfo

import pytest
from django.core.management import call_command
from django.utils import timezone, translation

from signups import demo
from tests.test_appearance_admin import CHANGE_URL, EN, form_data, set_appearance
from theming.forms import AppearanceForm
from theming.history import LOOK
from theming.models import Appearance, EarlierLook, SavedStyle
from theming.theme import current_theme, theme_from

pytestmark = pytest.mark.django_db
ZURICH = ZoneInfo("Europe/Zurich")
TEXT_LABEL = "Notice"
TEXT_HELP = ("One short line shown at the top of every page, for example “Summer break until "
             "12 August”. Leave empty for none.")
UNTIL_LABEL = "Show until"
UNTIL_HELP = "Optional. The notice disappears by itself after this day."
BREAK = "Summer break until 12 August"
LAST_DAY = date(2026, 8, 12)


def at_zurich(monkeypatch, *moment):
    """Freeze "now" at a Zurich time (as UTC, like Django's own)."""
    now = datetime(*moment, tzinfo=ZURICH).astimezone(dt_timezone.utc)
    monkeypatch.setattr(timezone, "now", lambda: now)
    return now


# --- the fields and the migration (Ruling 481) ------------------------------------------------

def test_the_fields():
    text = Appearance._meta.get_field("notice_text")
    until = Appearance._meta.get_field("notice_until")
    assert text.get_internal_type() == "CharField"
    assert (text.max_length, text.blank, text.null, text.default) == (160, True, False, "")
    assert until.get_internal_type() == "DateField"
    assert (until.blank, until.null) == (True, True)
    with translation.override("en"):
        assert (str(text.verbose_name), str(text.help_text)) == (TEXT_LABEL, TEXT_HELP)
        assert (str(until.verbose_name), str(until.help_text)) == (UNTIL_LABEL, UNTIL_HELP)


def test_a_new_row_has_no_notice():
    appearance = Appearance.load()
    assert (appearance.notice_text, appearance.notice_until) == ("", None)


def test_the_migration_follows_the_saved_styles():
    migration = importlib.import_module("theming.migrations.0016_notice").Migration
    assert migration.dependencies == [("theming", "0015_savedstyle")]
    assert [(op.model_name, op.name) for op in migration.operations] == [
        ("appearance", "notice_text"), ("appearance", "notice_until")]


def test_no_migration_is_missing():
    call_command("makemigrations", "theming", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.django_db(transaction=True)
def test_rows_saved_before_the_migration_have_no_notice():
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate(targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    old = migrate([("theming", "0015_savedstyle")])
    try:
        old.get_model("theming", "Appearance").objects.all().delete()
        old.get_model("theming", "Appearance").objects.create(pk=1, club_name="Verein Nord")
        migrate([("theming", "0016_notice")])
        assert list(Appearance.objects.values_list("club_name", "notice_text", "notice_until")) == [
            ("Verein Nord", "", None)]
    finally:
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


# --- the notice is content, not part of the look (Ruling 489) ---------------------------------

def test_the_notice_is_not_part_of_the_look():
    assert "notice_text" not in LOOK and "notice_until" not in LOOK
    for model in (EarlierLook, SavedStyle):
        names = [field.name for field in model._meta.get_fields()]
        assert "notice_text" not in names and "notice_until" not in names


# --- when it shows (Rulings 483, 506) ---------------------------------------------------------

def test_the_theme_has_no_notice_by_default():
    assert current_theme().notice == ""


def test_the_theme_carries_the_stripped_text():
    set_appearance(notice_text=f"  {BREAK}  ")
    assert current_theme().notice == BREAK


def test_a_text_of_spaces_is_no_notice():
    set_appearance(notice_text="   ")
    assert current_theme().notice == ""


@pytest.mark.parametrize("moment, until, shown", [
    # Late on the last day in Zurich: still shown.
    ((2026, 8, 12, 23, 59), LAST_DAY, True),
    # Just after midnight in Zurich (still 12 August in UTC): gone.
    ((2026, 8, 13, 0, 1), LAST_DAY, False),
    # The day before the last day, and a day after it.
    ((2026, 8, 11, 0, 1), LAST_DAY, True),
    ((2026, 8, 14, 12, 0), LAST_DAY, False),
    # Without a last day it never goes by itself.
    ((2026, 8, 13, 0, 1), None, True),
    ((2030, 1, 1, 0, 1), None, True),
])
def test_the_last_day_is_the_clubs_day(monkeypatch, moment, until, shown):
    set_appearance(notice_text=BREAK, notice_until=until)
    at_zurich(monkeypatch, *moment)
    assert current_theme().notice == (BREAK if shown else "")


@pytest.mark.parametrize("days, shown", [(-1, False), (0, True), (1, True)])
def test_yesterday_hidden_today_and_tomorrow_shown(monkeypatch, days, shown):
    at_zurich(monkeypatch, 2026, 8, 12, 0, 30)  # 11 August in UTC
    set_appearance(notice_text=BREAK, notice_until=date(2026, 8, 12 + days))
    assert current_theme().notice == (BREAK if shown else "")


def test_it_goes_at_midnight_without_a_save_or_a_query(monkeypatch, django_assert_num_queries):
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    at_zurich(monkeypatch, 2026, 8, 12, 23, 59)
    assert current_theme().notice == BREAK  # the row is cached now
    at_zurich(monkeypatch, 2026, 8, 13, 0, 0)
    with django_assert_num_queries(0):
        assert current_theme().notice == ""


def test_the_text_and_date_stay_on_the_row_when_hidden(monkeypatch):
    appearance = set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    at_zurich(monkeypatch, 2026, 9, 1, 12, 0)
    assert theme_from(appearance).notice == ""
    stored = Appearance.objects.get()
    assert (stored.notice_text, stored.notice_until) == (BREAK, LAST_DAY)


# --- the form (Rulings 482, 491) --------------------------------------------------------------

def notice_form(**changes):
    form = AppearanceForm(data=form_data(**changes), instance=Appearance.load())
    with translation.override("en"):
        form.is_valid()
        errors = [str(message) for message in form.errors.get("notice_text", [])]
    return form, errors


def test_the_form_has_both_fields_after_the_welcome_text():
    fields = AppearanceForm.Meta.fields
    start = fields.index("welcome_text")
    assert fields[start:start + 3] == ["welcome_text", "notice_text", "notice_until"]


def test_line_breaks_and_runs_of_spaces_are_folded():
    form, errors = notice_form(notice_text="  Summer break\r\nuntil   12\tAugust \n")
    assert errors == [] and form.cleaned_data["notice_text"] == BREAK


def test_160_characters_are_kept_and_161_refused():
    form, errors = notice_form(notice_text="x" * 160)
    assert errors == [] and form.cleaned_data["notice_text"] == "x" * 160
    form, errors = notice_form(notice_text="x" * 161)
    assert errors == ["Ensure this value has at most 160 characters (it has 161)."]


def test_the_length_is_counted_after_folding():
    folded = "a" * 80 + " " + "b" * 79
    form, errors = notice_form(notice_text="a" * 80 + "\r\n\r\n  " + "b" * 79)
    assert errors == [] and form.cleaned_data["notice_text"] == folded


def test_the_box_holds_160_characters():
    widget = AppearanceForm().fields["notice_text"].widget
    assert widget.attrs["maxlength"] == "160"


def test_an_empty_notice_and_no_date_are_fine():
    form, errors = notice_form(notice_text="  \r\n ", notice_until="")
    assert errors == [] and form.is_valid(), form.errors
    assert (form.cleaned_data["notice_text"], form.cleaned_data["notice_until"]) == ("", None)


def test_a_date_in_the_past_is_allowed():
    form, errors = notice_form(notice_text=BREAK, notice_until="2020-01-31")
    assert errors == [] and form.is_valid(), form.errors
    assert form.cleaned_data["notice_until"] == date(2020, 1, 31)


# --- styles, earlier looks and the examples leave it (Rulings 489, 494, 515) ------------------

NOTICE = {"notice_text": BREAK, "notice_until": "2026-08-12"}
BERRY = {"accent": "#a23b72", "font": "rounded", "header": "colour", "background": "tinted",
         "corners": "round"}


def notice_of_the_row():
    row = Appearance.objects.get()
    return row.notice_text, row.notice_until


def test_saving_a_style_leaves_the_notice_and_keeps_none_in_the_style(admin_client):
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    response = admin_client.post(CHANGE_URL, form_data(save_style_as="Summer", **NOTICE), **EN)
    assert response.status_code == 302
    assert notice_of_the_row() == (BREAK, LAST_DAY)
    style = SavedStyle.objects.get()
    assert not hasattr(style, "notice_text") and not hasattr(style, "notice_until")


def test_going_back_to_an_earlier_look_leaves_the_notice(admin_client):
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    # Berry, then back to the first look, as the earlier look's button and Save do it.
    assert admin_client.post(CHANGE_URL, form_data(**BERRY, **NOTICE)).status_code == 302
    assert EarlierLook.objects.count() == 1
    assert admin_client.post(CHANGE_URL, form_data(**NOTICE)).status_code == 302
    row = Appearance.objects.get()
    assert (row.accent, row.font) == ("#1f6f5c", "standard")
    assert notice_of_the_row() == (BREAK, LAST_DAY)


def test_add_and_remove_examples_leave_the_notice(settings):
    settings.LANGUAGE_CODE = "en"
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    demo.create_examples()
    assert notice_of_the_row() == (BREAK, LAST_DAY)
    assert Appearance.objects.get().cover_is_sample  # the examples did save the row
    assert demo.remove_examples() == 5
    assert notice_of_the_row() == (BREAK, LAST_DAY)
    assert demo.remove_all_examples(cover=False, categories=False) == (0, False)
    assert notice_of_the_row() == (BREAK, LAST_DAY)


def test_examples_never_set_a_notice(settings):
    settings.LANGUAGE_CODE = "en"
    Appearance.load()
    demo.create_examples()
    assert notice_of_the_row() == ("", None)


# --- the band on the members' pages (Rulings 484, 485, 508) -----------------------------------

import re  # noqa: E402
from dataclasses import replace  # noqa: E402
from pathlib import Path  # noqa: E402

from django.template.loader import get_template, render_to_string  # noqa: E402
from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402
from django.utils.translation import gettext  # noqa: E402

from signups.models import Signup  # noqa: E402
from tests.factories import make_session, make_signup  # noqa: E402
from theming.palette import build_palettes, contrast, mix  # noqa: E402
from theming.presets import PRESETS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BASE_TEMPLATE = ROOT / "signups/templates/signups/base.html"
SITE_CSS = ROOT / "signups/static/signups/site.css"
INFO_ICON = (ROOT / "signups/templates/signups/icons/info.svg").read_text(encoding="utf-8").strip()
BAND = f'<section class="notice-band" aria-label="Notice from the club"><p>{INFO_ICON}<span>{BREAK}</span></p></section>'


def bands(html):
    return re.findall(r'<section class="notice-band".*?</section>', html, re.S)


def member_pages(client):
    """Every kind of members' page that extends the base, in English."""
    session = make_session()
    signup = make_signup(session)
    pending = make_signup(session, status=Signup.Status.PENDING)
    csrf_client = Client(enforce_csrf_checks=True)
    expired = csrf_client.post(
        reverse("session_detail", args=[session.public_id]),
        {"name": "Anna", "email": "anna@example.ch", "adults": "1", "children": "0"}, **EN)
    pages = {
        "home": client.get("/", **EN),
        "session": client.get(reverse("session_detail", args=[session.public_id]), **EN),
        "sent": client.get(reverse("signup_sent", args=[session.public_id]), **EN),
        "confirm result": client.get(reverse("confirm", args=[pending.token]), **EN),
        "manage": client.get(reverse("manage", args=[signup.token]), **EN),
        "privacy": client.get(reverse("privacy"), **EN),
        "not found": client.get("/s/nope/", **EN),
        "expired form": expired,
    }
    statuses = {name: response.status_code for name, response in pages.items()}
    assert statuses == {**{name: 200 for name in pages}, "not found": 404, "expired form": 403}
    assert "This page does not exist" in pages["not found"].content.decode()
    assert "The form has expired" in pages["expired form"].content.decode()
    return {name: response.content.decode() for name, response in pages.items()}


def test_every_members_page_shows_the_band_right_after_the_header(client):
    set_appearance(notice_text=BREAK)
    for name, html in member_pages(client).items():
        assert bands(html) == [BAND], name
        after_header = html[html.index("</header>") + len("</header>"):]
        assert after_header.lstrip().startswith(BAND), name
        assert html.index(BAND) < html.index("<main"), name


def test_without_a_notice_no_page_has_a_band_and_the_header_is_followed_as_before(client):
    for name, html in member_pages(client).items():
        assert "notice-band" not in html and "Notice from the club" not in html, name
        # Nothing but the cover block's empty line between them, as before this round.
        assert html[html.index("</header>") + len("</header>"):html.index("<main")] == "\n  \n  ", name


def test_a_notice_after_its_last_day_shows_on_no_page(client, monkeypatch):
    set_appearance(notice_text=BREAK, notice_until=LAST_DAY)
    at_zurich(monkeypatch, 2026, 8, 13, 0, 1)
    for name, html in member_pages(client).items():
        assert "notice-band" not in html and BREAK not in html, name


def test_the_band_comes_before_the_cover(client):
    from tests.test_reach_the_club import give_a_cover

    give_a_cover()
    set_appearance(notice_text=BREAK)
    html = client.get("/", **EN).content.decode()
    assert html.index("</header>") < html.index(BAND) < html.index('<div class="cover">')


def test_the_text_is_escaped_on_one_paragraph(client):
    set_appearance(notice_text='<b>Hall closed</b> & "gym" moved')
    html = client.get("/", **EN).content.decode()
    (band,) = bands(html)
    assert "<b>" not in band
    assert "<span>&lt;b&gt;Hall closed&lt;/b&gt; &amp; &quot;gym&quot; moved</span>" in band
    assert band.count("<p>") == 1 and "<br" not in band and "<a " not in band


def test_the_region_is_labelled_and_never_announced(client):
    set_appearance(notice_text=BREAK)
    (band,) = bands(client.get("/", **EN).content.decode())
    assert band.startswith('<section class="notice-band" aria-label="Notice from the club">')
    assert "aria-live" not in band and "role=" not in band
    # The icon only decorates.
    assert 'aria-hidden="true"' in INFO_ICON and 'class="icon"' in INFO_ICON


def test_the_label_is_translated():
    source = BASE_TEMPLATE.read_text(encoding="utf-8")
    assert "aria-label=\"{% translate 'Notice from the club' %}\"" in source
    set_appearance(notice_text=BREAK)
    with translation.override("de"):
        expected = gettext("Notice from the club")
    html = Client().get("/", HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert f'<section class="notice-band" aria-label="{expected}">' in html


def test_the_500_page_has_no_band():
    set_appearance(notice_text=BREAK)
    with translation.override("en"):
        html = get_template("500.html").render()
    assert "notice-band" not in html and BREAK not in html


def test_in_the_preview_the_band_is_inert_like_the_header(rf):
    theme = replace(current_theme(), notice=BREAK)
    with translation.override("en"):
        html = render_to_string("404.html", {"theme": theme, "preview_mode": "light"}, request=rf.get("/"))
    assert re.search(r'<header class="site-header"[^>]*\binert>', html)
    (band,) = bands(html)
    assert band.startswith('<section class="notice-band" aria-label="Notice from the club" inert>')


# --- not in the organiser area, emails, feeds, programme, poster or share picture (Ruling 484) --

def test_the_organiser_area_has_no_band(admin_client):
    set_appearance(notice_text=BREAK)
    session = make_session()
    for path in ("/admin/", "/admin/signups/session/", f"/admin/signups/session/{session.pk}/change/",
                 "/admin/signups/session/programme/", f"/admin/signups/session/{session.pk}/poster/"):
        response = admin_client.get(path, **EN)
        assert response.status_code == 200, path
        html = response.content.decode()
        assert "notice-band" not in html and BREAK not in html, path


def test_the_calendar_feeds_have_no_notice(client):
    set_appearance(notice_text=BREAK)
    session = make_session()
    for path in (reverse("club_calendar"), reverse("session_calendar", args=[session.public_id])):
        response = client.get(path, **EN)
        assert response.status_code == 200 and BREAK not in response.content.decode(), path


def test_no_email_carries_the_notice(settings):
    from signups import messages
    from tests.test_email_html import DEFAULT_NOTE, KINDS, fixed_signup

    settings.LANGUAGE_CODE = "en"
    set_appearance(notice_text=BREAK)
    signup = fixed_signup()
    for kind in KINDS:
        message = messages.build_message(kind, signup, note=DEFAULT_NOTE)
        assert BREAK not in message.subject + message.body + message.html, kind
        assert "notice-band" not in message.html, kind


def test_the_share_picture_is_drawn_without_the_notice():
    from signups import link_card
    from signups.pictures import card_version

    session = make_session()
    theme = current_theme()
    version = card_version(session, theme)
    with_notice = replace(theme, notice=BREAK)
    assert card_version(session, with_notice) == version
    assert link_card.card_bytes(session, with_notice, version) == link_card.card_bytes(session, theme, version)


# --- its look (Rulings 486, 509-512) ----------------------------------------------------------

EXTREMES = ("#ffe066", "#1f1f1f", "#ffffff", "#000000", "#ff0000", "#0000ff")


def every_palette():
    for accent in [preset["accent"] for preset in PRESETS] + list(EXTREMES):
        for tinted in (False, True):
            for coloured_header in (False, True):
                light, dark = build_palettes(accent, tinted=tinted, coloured_header=coloured_header)
                yield (accent, tinted, coloured_header, "light"), light
                yield (accent, tinted, coloured_header, "dark"), dark


def test_the_text_reads_on_the_band_in_every_style_light_and_dark():
    lowest = 21.0
    for case, palette in every_palette():
        band = mix(palette.accent, palette.card, 0.12)  # color-mix(in srgb, --accent 12%, --card)
        assert contrast(palette.text, band) >= 4.5, case
        assert contrast(palette.link, band) >= 3, case  # the icon, a non-text element
        lowest = min(lowest, contrast(palette.text, band))
    assert lowest >= 9  # Ruling 510: the builder found 9.27:1 at the lowest


def css():
    return SITE_CSS.read_text(encoding="utf-8")


def rule(selector, text):
    found = re.search(r"(?:^|\n)" + re.escape(selector) + r" \{([^}]*)\}", text)
    assert found, selector
    return " ".join(found.group(1).split())


def test_the_band_lines_up_with_the_page_column():
    assert rule(".site-header, .notice-band, main, .site-footer", css()) == \
        "padding-inline: max(1rem, (100% - var(--col)) / 2);"


def test_the_band_rules():
    band = rule(".notice-band", css())
    assert "padding-block: .6rem;" in band
    assert "border-block-end: 1px solid var(--border);" in band
    # Ruling 515b: 16 px, a step below the page's 17 px, as small as running text goes here.
    assert "font-size: 1rem;" in band
    # The plain card first, for browsers without color-mix (the cards.css pattern).
    assert "background: var(--card); background: color-mix(in srgb, var(--accent) 12%, var(--card));" in band
    assert "padding" not in band.replace("padding-block: .6rem;", "")  # the column's rule gives the inline
    assert rule(".notice-band p", css()) == "display: flex; gap: .5rem; margin: 0;"
    assert rule(".notice-band .icon", css()) == "margin-top: .2em; color: var(--link);"


def test_a_long_word_cannot_widen_the_page():
    """Ruling 515c: the text may shrink below its longest word, and the page's break-word then
    breaks it; anywhere stays for addresses, which have no words (test_design)."""
    assert rule(".notice-band span", css()) == "min-width: 0;"
    assert "overflow-wrap: break-word" in rule("body", css())
    assert "overflow-wrap" not in rule(".notice-band", css())


def test_print_hides_it():
    print_block = css()[css().index("@media print {"):]
    hidden = re.search(r"\n  ([^{]*) \{ display: none; \}", print_block).group(1)
    assert ".notice-band" in [name.strip() for name in hidden.split(",")]


def test_forced_colours_need_no_rule_of_its_own():
    """Ruling 515a: forced colours draw the band on Canvas with a CanvasText line by themselves
    (its tint is a background colour and its line a border colour, both of which they replace),
    so the 19800 cap keeps no bytes for a rule that would say the same."""
    band = rule(".notice-band", css())
    assert "background-image" not in band and "gradient" not in band and "forced-color-adjust" not in band
    assert "notice-band" not in "".join(re.findall(r"@media \(forced-colors: active\)[^\n]*", css()))


def test_site_css_stays_under_the_raised_cap():
    assert SITE_CSS.stat().st_size < 19800  # Ruling 514
