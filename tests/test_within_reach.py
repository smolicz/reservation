"""Round 44: within reach (Rulings 627-638, 717-732; §4 wins where they differ)."""
import re
from pathlib import Path

import pytest

from tests.test_design import css_rule

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
SITE_CSS = ROOT / "signups/static/signups/site.css"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


def site_css():
    return SITE_CSS.read_text(encoding="utf-8")


# --- room in site.css, and the small CSS fixes (Rulings 717-720) ---------------------------

def test_site_css_keeps_its_cap():
    """Ruling 717: the cap does not move; comments made the room."""
    assert SITE_CSS.stat().st_size <= 20200


def test_the_header_comment_still_says_what_the_file_is():
    head = site_css()[:site_css().index("*/")]
    assert head.startswith("/* Member pages.")
    assert "theming.theme" in head and "data-mode" in head and "light" in head


def test_a_chip_never_hyphenates():
    """Ruling 720: a chip wraps at its spaces, never inside a word (the body hyphenates)."""
    chip = re.search(r"\n\.chip \{(.*?)\}", site_css(), re.S).group(1)
    assert "-webkit-hyphens: manual;" in chip
    assert re.search(r"(?<!-)hyphens: manual;", chip)


def test_a_category_separator_ends_a_line_and_never_starts_one():
    """Ruling 719: the dot follows the previous label, so the space after it is the break."""
    css = site_css()
    rule = css_rule(css, ".category-label:not(:last-child)::after")
    assert 'content: "·"; content: "·" / "";' in rule  # screen readers skip it
    assert "padding: 0 .15em 0 .4em;" in rule  # mirrored: the space now follows the dot
    assert not re.search(r"\.category-label[^{,]*::before", css)
    assert ".category-label + .category-label" not in css


def test_the_way_on_is_a_real_target_everywhere():
    """Ruling 718: no .more-sessions prefix, so the cancelled and over pages' link grows too."""
    css = site_css()
    assert "margin-top: 1rem;" in css_rule(css, ".way-on")
    link = css_rule(css, ".way-on a")
    assert "display: inline-block;" in link and "padding-block: .6rem;" in link
    assert ".more-sessions .way-on" not in css


# --- times that never split (Rulings 633, 729) -------------------------------------------

from datetime import UTC, datetime, timedelta  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

from django.core import mail  # noqa: E402
from django.db import connection  # noqa: E402
from django.template import Context, Template  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402
from django.urls import reverse  # noqa: E402

from signups.templatetags import daywords  # noqa: E402
from tests.factories import make_picture, make_session, make_signup  # noqa: E402
from tests.test_appearance_admin import set_appearance  # noqa: E402
from tests.test_spotlight import home, later, spot  # noqa: E402

ZURICH = ZoneInfo("Europe/Zurich")
JOINED = "\u2060–\u2060"  # WORD JOINER, EN DASH, WORD JOINER


def joined(start, end):
    return f"{start}{JOINED}{end}"


def in_template(start, end):
    return Template("{% load daywords %}{{ start|time_range:end }}").render(Context({"start": start, "end": end}))


def test_the_filter_holds_the_dash_to_both_times():
    start = datetime(2027, 3, 6, 14, 0, tzinfo=ZURICH)
    assert in_template(start, start + timedelta(hours=2, minutes=30)) == "14:00\u2060–\u206016:30"
    assert set(daywords.time_range(start, start + timedelta(hours=1))) <= set("0123456789:–\u2060")


def test_the_filter_shows_both_times_in_zurich_time():
    assert daywords.register.filters["time_range"].expects_localtime is True
    start = datetime(2027, 3, 6, 13, 0, tzinfo=UTC)  # 14:00 in Zurich (winter time)
    assert in_template(start, datetime(2027, 3, 6, 15, 30, tzinfo=UTC)) == joined("14:00", "16:30")
    summer = datetime(2027, 7, 3, 8, 15, tzinfo=UTC)  # 10:15 in Zurich (summer time)
    assert in_template(summer, summer + timedelta(minutes=45)) == joined("10:15", "11:00")


def test_the_filter_runs_past_midnight():
    start = datetime(2027, 3, 6, 22, 0, tzinfo=ZURICH)
    assert in_template(start, start + timedelta(hours=3)) == joined("22:00", "01:00")


def test_the_filter_writes_no_html():
    start = datetime(2027, 3, 6, 9, 5, tzinfo=ZURICH)
    shown = daywords.time_range(start, start + timedelta(hours=1))
    assert not set(shown) & set("<>&\"'") and shown == joined("09:05", "10:05")


def a_session(**overrides):
    values = dict(title="Gym", place="Hall", starts_at=later(3, 6, 14), ends_at=later(3, 6, 16), max_people=10)
    return make_session(**{**values, **overrides})


def page(client, session, **extra):
    response = client.get(reverse("session_detail", args=[session.public_id]), **{**EN, **extra})
    assert response.status_code == 200
    return response.content.decode()


def test_the_rows_time_is_joined(client):
    a_session()
    html = home(client)
    assert f"<span>{joined('14:00', '16:00')}</span>" in html
    assert "14:00–16:00" not in html


def test_the_facts_time_is_joined_on_the_session_confirm_and_manage_pages(client):
    session = a_session()
    signup = make_signup(session)
    pending = make_signup(session, status="pending")
    for html in (
        page(client, session),
        client.get(reverse("manage", args=[signup.token]), **EN).content.decode(),
        client.get(reverse("confirm", args=[pending.token]), **EN).content.decode(),
    ):
        facts = html[html.index('<div class="facts">'):html.index("</dl>")]
        assert f"<span>{joined('14:00', '16:00')}</span>" in facts


def test_the_spotlights_date_line_is_joined(client):
    party = a_session(title="Summer party", spotlight=True)
    when = re.search(r'<span class="spotlight-when" id="spotlight-when">([^<]*)</span>', spot(home(client))).group(1)
    assert when.endswith(" · " + joined("14:00", "16:00")) and when.count("\u2060") == 2
    assert party.title not in when


def test_the_title_the_description_and_the_share_line_stay_plain(client):
    html = page(client, a_session())
    head = html[:html.index("</head>")]
    assert "\u2060" not in head and "14:00–16:00 · Hall" in head  # the meta description
    share = re.search(r'data-text="([^"]*)"', html).group(1)
    assert "14:00–16:00 · Hall" in share and "\u2060" not in share


def test_emails_the_calendar_file_and_the_programme_stay_plain(client, admin_client):
    from django.utils import timezone

    soon = (timezone.localtime() + timedelta(days=3)).replace(hour=14, minute=0, second=0, microsecond=0)
    session = a_session(starts_at=soon, ends_at=soon + timedelta(hours=2))  # in the programme's weeks
    data = {"name": "Anna", "email": "anna@example.ch", "adults": "1", "children": "1", "website": ""}
    assert client.post(reverse("session_detail", args=[session.public_id]), data, **EN).status_code == 302
    (message,) = mail.outbox
    bodies = [message.body] + [content for content, _type in getattr(message, "alternatives", [])]
    assert any("14:00–16:00" in body for body in bodies)
    assert not any("\u2060" in body for body in bodies)
    ics = client.get(reverse("session_calendar", args=[session.public_id])).content.decode()
    assert "\u2060" not in ics
    programme = admin_client.get("/admin/signups/session/programme/", **EN).content.decode()
    assert "14:00–16:00" in programme and "\u2060" not in programme


# --- the fee in lists (Rulings 631, 728) -------------------------------------------------

def fee_line(text, label="Admission fee"):
    return re.compile(
        r'<span class="meta"><svg class="icon"[^>]*><path d="M2 9a3 3 0 0 1 0 6[^"]*"/>.*?</svg>'
        rf'<span><span class="vh">{label}: </span>{re.escape(text)}</span></span>', re.S)


def row_of(html, session):
    href = reverse("session_detail", args=[session.public_id])
    return re.search(rf'<a class="card session-card" href="{href}">.*?</a>', html, re.S).group(0)


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_a_row_shows_the_fee_between_the_place_and_the_categories(client, layout):
    from signups.models import Category

    set_appearance(layout=layout)
    session = a_session(fee_text="CHF 5 per child & <adult>")
    session.categories.add(Category.objects.create(name="Toddlers"))
    make_picture(session)
    row = row_of(home(client), session)
    fee = fee_line("CHF 5 per child &amp; &lt;adult&gt;").search(row)
    assert fee
    assert row.index("<span>Hall</span>") < fee.start() < row.index('class="categories"')
    assert 'aria-hidden="true"' in fee.group(0)  # the ticket is decoration


def test_a_row_without_a_fee_has_no_fee_line(client):
    session = a_session()
    row = row_of(home(client), session)
    assert "Admission fee" not in row and "M2 9a3 3 0 0 1 0 6" not in row
    assert "Free" not in row  # never invented


def test_the_more_sessions_rows_show_the_fee(client):
    own = a_session(title="Own")
    other = a_session(title="Other", fee_text="CHF 5", starts_at=later(3, 8, 14), ends_at=later(3, 8, 16))
    html = page(client, own)
    more = html[html.index('<section class="more-sessions"'):]
    assert fee_line("CHF 5").search(row_of(more, other))


def test_the_spotlight_shows_the_fee_after_the_place(client):
    a_session(title="Summer party", spotlight=True, place="Village green", fee_text="CHF 10 a family",
              description="Bring a cake.")
    card = spot(home(client))
    fee = re.search(r'<span class="meta spotlight-place"><svg class="icon"[^>]*><path d="M2 9a3 3 0 0 1 0 6'
                    r'(?:(?!</svg>).)*</svg><span><span class="vh">Admission fee: </span>CHF 10 a family</span></span>',
                    card, re.S)
    assert fee and 'aria-hidden="true"' in fee.group(0)
    assert card.index("Village green") < fee.start() < card.index("Bring a cake.") < card.index('class="chips"')


def test_the_spotlight_without_a_fee_has_no_fee_line(client):
    a_session(title="Summer party", spotlight=True)
    card = spot(home(client))
    assert card.count('class="meta spotlight-place"') == 1 and "Admission fee" not in card


def test_the_fee_line_in_german(client, settings):
    settings.LANGUAGE_CODE = "de"
    session = a_session(fee_text="CHF 5")
    html = client.get("/", HTTP_ACCEPT_LANGUAGE="de").content.decode()
    assert fee_line("CHF 5", "Eintritt").search(row_of(html, session))


def test_the_fee_line_asks_the_database_nothing_more(client):
    for day in range(4):
        a_session(title=f"Day {day}", starts_at=later(3, 6 + day, 14), ends_at=later(3, 6 + day, 16))
    home(client)

    def queries():
        with CaptureQueriesContext(connection) as captured:
            home(client)
        return len(captured.captured_queries)

    without = queries()
    from signups.models import Session

    Session.objects.update(fee_text="CHF 5")
    assert queries() == without
    assert home(client).count('<span class="vh">Admission fee: </span>') == 4


# --- the spotlight's German (Ruling 731) -------------------------------------------------

PO = ROOT / "locale/de/LC_MESSAGES/django.po"


def test_the_spotlight_line_has_its_new_msgid_with_its_translators_comment():
    po = PO.read_text(encoding="utf-8")
    entry = (
        '#. Translators: the date line of the session in the spotlight on the home page, e.g. '
        '"Saturday, 19 December 2026 · 10:00–11:30".\n'
        "#, python-format\n"
        'msgid "%(weekday)s, %(day)s · %(times)s"\n'
        'msgstr "%(weekday)s, %(day)s · %(times)s"\n'
    )
    assert po.count(entry) == 1
    assert 'msgid "%(weekday)s, %(day)s · %(start)s–%(end)s"\n' not in po
    template = (ROOT / "signups/templates/signups/_spotlight.html").read_text(encoding="utf-8")
    assert "{{ weekday }}, {{ day }} · {{ times }}{% endblocktranslate %}" in template


def test_the_spotlights_date_line_in_german(client, settings):
    settings.LANGUAGE_CODE = "de"
    a_session(title="Sommerfest", spotlight=True, starts_at=later(6, 20, 14), ends_at=later(6, 20, 17))
    html = client.get("/", HTTP_ACCEPT_LANGUAGE="de").content.decode()
    when = re.search(r'<span class="spotlight-when" id="spotlight-when">([^<]*)</span>', spot(html)).group(1)
    assert re.fullmatch(r"\w+, \d{1,2}\. \w+ \d{4} · 14:00\u2060–\u206017:00", when), when

