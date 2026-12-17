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
from django.utils import translation  # noqa: E402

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
    """Ruling 2926 (round 74): an end on the next day names its weekday, held on by a no-break space."""
    start = datetime(2027, 3, 6, 22, 0, tzinfo=ZURICH)
    with translation.override("en"):
        assert in_template(start, start + timedelta(hours=3)) == joined("22:00", "Sun\u00a001:00")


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
    assert when.endswith(" ·\u00a0" + joined("14:00", "16:00")) and when.count("\u2060") == 2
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
    # Since Ruling 2930 a no-break space follows the dot, so the dot never ends a line.
    po = PO.read_text(encoding="utf-8")
    entry = (
        '#. Translators: the date line of the session in the spotlight on the home page, e.g. '
        '"Saturday, 19 December 2026 · 10:00–11:30".\n'
        "#, python-format\n"
        'msgid "%(weekday)s, %(day)s ·\u00a0%(times)s"\n'
        'msgstr "%(weekday)s, %(day)s ·\u00a0%(times)s"\n'
    )
    assert po.count(entry) == 1
    assert 'msgid "%(weekday)s, %(day)s · %(start)s–%(end)s"\n' not in po
    assert 'msgid "%(weekday)s, %(day)s · %(times)s"\n' not in po
    template = (ROOT / "signups/templates/signups/_spotlight.html").read_text(encoding="utf-8")
    assert "{{ weekday }}, {{ day }} ·\u00a0{{ times }}{% endblocktranslate %}" in template


def test_the_spotlights_date_line_in_german(client, settings):
    settings.LANGUAGE_CODE = "de"
    a_session(title="Sommerfest", spotlight=True, starts_at=later(6, 20, 14), ends_at=later(6, 20, 17))
    html = client.get("/", HTTP_ACCEPT_LANGUAGE="de").content.decode()
    when = re.search(r'<span class="spotlight-when" id="spotlight-when">([^<]*)</span>', spot(html)).group(1)
    assert re.fullmatch(r"\w+, \d{1,2}\. \w+ \d{4} ·\u00a014:00\u2060–\u206017:00", when), when

# --- the sign-up bar (Rulings 627-630, 721-727) --------------------------------------------

BAR_CSS = ROOT / "signups/static/signups/signup-bar.css"
SHEET = '<link rel="stylesheet" href="/static/signups/signup-bar.css">'
WRAPPER = '<div class="before-signup">'


def bar_css():
    return BAR_CSS.read_text(encoding="utf-8")


def every_state():
    from django.utils import timezone

    now = timezone.now().replace(microsecond=0)
    full = a_session(title="Full", max_people=2, description="Bring a snack.")
    make_signup(full, adults=1, children=1)
    return {
        "open": a_session(title="Open", description="Bring a snack."),
        "full": full,
        "unlimited": a_session(title="Unlimited", max_people=None, description="Bring a snack."),
        "closed": make_session(title="Closed", starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(hours=1),
                               description="Bring a snack.", max_people=10),
        "over": make_session(title="Over", starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1),
                             description="Bring a snack."),
        "cancelled": a_session(title="Cancelled", cancelled_at=now, description="Bring a snack."),
    }


def main_of(html):
    return re.search(r"<main[^>]*>(.*)</main>", html, re.S).group(1)


def wrapper_of(html):
    """The wrapper's contents: from its start to its own closing tag."""
    start = html.index(WRAPPER) + len(WRAPPER)
    depth, at = 1, start
    for tag in re.finditer(r"<(/?)div\b[^>]*>", html[start:]):
        depth += -1 if tag.group(1) else 1
        if depth == 0:
            at = start + tag.start()
            break
    return html[start:at], html[at + len("</div>"):]


@pytest.mark.parametrize("state", ["open", "full", "unlimited", "closed", "over", "cancelled"])
def test_the_wrapper_is_there_in_every_state_after_the_heading_and_its_notices(client, state):
    session = every_state()[state]
    html = main_of(page(client, session))
    assert html.count(WRAPPER) == 1
    inside, after = wrapper_of(html)
    before = html[:html.index(WRAPPER)]
    assert "</h1>" in before and '<div class="facts">' not in before
    assert inside.lstrip().startswith('<div class="facts">')  # first the facts
    assert "Bring a snack." in inside  # the description
    assert "<form" not in inside and 'id="signup"' not in inside
    if state in ("cancelled", "over", "closed"):
        notice = {"cancelled": "This session has been cancelled.", "over": "This session has taken place.",
                  "closed": "Sign-up for this session is closed."}[state]
        assert notice in before and notice not in inside
    if state in ("open", "full", "unlimited", "closed"):
        assert 'class="add-to-calendar"' in inside


def test_the_wrapper_holds_the_capacity_and_ends_above_the_card_that_explains_the_full_session(client):
    """Ruling 4432: the full session's sentence left the wrapper for the card, under its heading."""
    html = main_of(page(client, every_state()["full"]))
    inside, after = wrapper_of(html)
    assert 'class="capacity"' in inside
    assert inside.index('class="capacity"') < inside.index('class="button signup-bar"')
    assert "This session is full." not in inside and 'class="notice"' not in inside
    assert re.match(r'\s*<section class="card" id="signup"', after)
    assert re.search(r'<h2 id="signup-heading">Waiting list</h2>\s*<p>This session is full\. ', after)
    assert after.count("This session is full.") == 1


def test_an_open_page_without_an_example_has_the_wrapper_and_the_facts_under_its_heading(client):
    html = main_of(page(client, every_state()["open"]))
    assert re.search(r'</h1>\s*<div class="before-signup">\s*<div class="facts">', html)


BAR = re.compile(r'<a class="button signup-bar" href="#signup">([^<]*)</a>')
# The dot keeps with the places that follow it: a no-break space after it (Rulings 2930, 2952f).


@pytest.mark.parametrize("state, label", [
    ("open", "Sign up ·&nbsp;10 places left"),
    ("unlimited", "Sign up"),
    ("full", "Join the waiting list"),
])
def test_the_bar_is_the_wrappers_last_child_with_its_label(client, state, label):
    html = main_of(page(client, every_state()[state]))
    inside, _after = wrapper_of(html)
    assert BAR.findall(html) == [label]
    assert BAR.search(inside) and inside.rstrip().endswith("</a>")  # last, just above the form


def test_one_place_left_is_singular(client):
    session = a_session(max_people=3)
    make_signup(session, adults=1, children=1)
    assert BAR.findall(page(client, session)) == ["Sign up ·&nbsp;1 place left"]


def test_the_bar_in_german(client, settings):
    settings.LANGUAGE_CODE = "de"
    states = every_state()
    de = {"HTTP_ACCEPT_LANGUAGE": "de"}
    assert BAR.findall(page(client, states["open"], **de)) == ["Anmelden ·&nbsp;Noch 10 Plätze frei"]
    assert BAR.findall(page(client, states["unlimited"], **de)) == ["Anmelden"]
    assert BAR.findall(page(client, states["full"], **de)) == ["Auf die Warteliste setzen"]


@pytest.mark.parametrize("state", ["closed", "over", "cancelled"])
def test_no_bar_and_no_sheet_without_a_form(client, state):
    html = page(client, every_state()[state])
    assert "signup-bar" not in html and SHEET not in html


@pytest.mark.parametrize("state", ["open", "full"])
def test_the_sheet_is_linked_after_site_css_only_with_the_bar(client, state):
    html = page(client, every_state()[state])
    head = html[:html.index("</head>")]
    assert head.count(SHEET) == 1
    assert head.index('href="/static/signups/site.css"') < head.index(SHEET)
    assert "signup-bar" not in html[html.index("</head>"):].replace('class="button signup-bar"', "", 1)


def test_the_flag_is_computed_in_the_view(client):
    states = every_state()
    for state, shown in [("open", True), ("full", True), ("unlimited", True), ("closed", False),
                         ("over", False), ("cancelled", False)]:
        response = client.get(reverse("session_detail", args=[states[state].public_id]), **EN)
        assert response.context["show_signup_bar"] is shown, state


def test_the_editors_preview_has_no_bar_and_no_sheet(admin_client):
    from tests.test_preview_home import get as get_preview

    html = get_preview(admin_client, mode="light", page="session")
    assert WRAPPER in html and 'id="signup"' in html  # the open sample, with its form
    assert "signup-bar" not in html


def test_after_a_failed_sign_up_the_bar_stays_in_the_markup_above_the_form(client):
    session = a_session()
    data = {"name": "", "email": "nope", "adults": "1", "children": "0", "website": ""}
    response = client.post(reverse("session_detail", args=[session.public_id]), data, **EN)
    html = response.content.decode()
    assert response.status_code == 200 and 'action="#signup"' in html
    assert BAR.findall(html) == ["Sign up ·&nbsp;10 places left"] and SHEET in html
    assert html.index('class="button signup-bar"') < html.index('<section class="card" id="signup"')


# --- the bar's sheet (Rulings 628, 629, 722-725) -------------------------------------------

def bar_block(query):
    css = bar_css()
    start = css.index(f"@media {query} {{")
    depth = 0
    for at in range(start, len(css)):
        depth += {"{": 1, "}": -1}.get(css[at], 0)
        if depth == 0 and css[at] == "}":
            return css[start:at + 1]
    raise AssertionError(query)


def in_block(block, selector):
    found = re.search(r"(?:^|[{\n])\s*" + re.escape(selector) + r" \{([^{}]*)\}", block)
    assert found, selector
    return found.group(1)


def test_the_sheet_is_small():
    from tests.test_a_list_that_is_a_list import RULED_BAR, squeezed

    assert len(BAR_CSS.read_bytes()) <= 1100  # Ruling 4626 (900 before, Ruling 629)
    # And it is the ruled sheet, whole, comments squeezed out: nothing added (Ruling 4661c).
    assert squeezed(bar_css()) == squeezed(RULED_BAR)


def test_below_48rem_the_bar_is_fixed_at_the_bottom():
    narrow = bar_block("(max-width: 47.99rem)")
    bar = in_block(narrow, ".signup-bar")
    # Fixed since round 91, inset like the column: hidden, it takes no room (Rulings 4606, 4626).
    assert "position: fixed;" in bar and "inset: auto max(1rem, (100% - var(--col)) / 2) 0;" in bar
    assert "z-index: 1;" in bar and "width: auto;" in bar and "sticky" not in bar
    # The button's radius on the top corners only, at most the card's: a pill's 999px would
    # round a two-line bar into a dome, its label over the page (Ruling 732b).
    assert "--r: min(var(--radius-button), var(--radius));" in bar
    assert "border-radius: var(--r) var(--r) 0 0;" in bar
    assert "box-shadow: 0 -2px 12px rgb(0 0 0 / .12);" in bar
    assert "env(safe-area-inset-bottom" in bar
    assert "margin" not in bar and "height:" not in bar.replace("min-height:", "")
    # No parking space above the form any more (Ruling 721's wrapper padding goes, 4606): the
    # footer keeps the page's end clear of the bar.
    assert ".before-signup" not in narrow
    assert "padding-bottom: calc(5rem + env(safe-area-inset-bottom));" in in_block(narrow, ".site-footer")
    # Nothing focused hides under the bar (Ruling 724).
    assert "scroll-padding-bottom: 5rem;" in in_block(narrow, "html")


def test_from_48rem_and_on_paper_there_is_no_bar():
    wide = bar_block("(min-width: 48rem), print")  # Ruling 725: the bar at 767px, none at 768px
    assert in_block(wide, ".signup-bar").strip() == "display: none;"


def test_the_focus_ring_is_the_header_links_on_the_accent():
    ring = in_block(bar_css(), ".signup-bar:focus-visible")
    assert "outline: 3px solid var(--on-accent);" in ring and "outline-offset: -.35rem;" in ring


def test_forced_colours_show_a_button_with_an_edge():
    forced = in_block(bar_block("(forced-colors: active)"), ".signup-bar")
    assert "color: ButtonText;" in forced and "background: ButtonFace;" in forced
    assert "border: 2px solid ButtonText;" in forced


def test_the_bar_takes_the_buttons_colours_and_site_css_does_not_grow_for_it():
    assert "signup-bar" not in site_css() and "before-signup" not in site_css()
    assert not re.search(r"--accent|#[0-9a-fA-F]{3,6}\b", bar_css())  # .button's own colours
