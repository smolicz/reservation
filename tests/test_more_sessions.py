"""Round 39: more sessions on the session page (Rulings 495-505, 516-523)."""
import re
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest
from django.db import connection
from django.template import engines
from django.template.loader import render_to_string
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups import views
from signups.models import Category, Session
from tests.factories import make_picture, make_session, make_signup
from tests.test_appearance_admin import set_appearance

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "signups/templates/signups"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


# --- one shared row (Ruling 516) -----------------------------------------------------------

# The home list's <li> contents before round 39, kept only here: the home page must render
# byte for byte as it did with them. Since round 81 with nobreak on the title and the place, as
# the shared row has them (Ruling 3605); the load renders nothing.
OLD_ROW = """\
{% load typography %}    <a class="card session-card" href="{% url 'session_detail' session.public_id %}">
      {% include "signups/_date_tile.html" with when=session.starts_at vt_name=session.public_id %}
      <span class="session-text">
        <strong>{{ session.title|nobreak }}</strong>
        <span class="meta">{% include "signups/icons/clock.svg" %}<span>{{ session.starts_at|time_range:session.ends_at }}</span></span>
        <span class="meta">{% include "signups/icons/pin.svg" %}<span>{{ session.place|nobreak }}</span></span>
        {% include "signups/_category_labels.html" with labels=session.categories.all card=True %}
        {% include "signups/_session_chips.html" %}
      </span>
      {% if theme.layout == "cards" %}{% if session.pic_at %}<img class="session-thumb" src="{{ session.pic_url }}"{% if session.pic_large_w > session.pic_w %} srcset="{{ session.pic_url }} {{ session.pic_w }}w, {{ session.pic_large_url }} {{ session.pic_large_w }}w" sizes="(min-width: 55rem) min(20.75rem, calc((100vw - 4rem) / 3)), (min-width: 37rem) calc((100vw - 3rem) / 2), calc(100vw - 2rem)"{% endif %} alt="" width="{{ session.pic_w }}" height="{{ session.pic_h }}"{% if not forloop.parentloop.first or forloop.counter > 3 %} loading="lazy" decoding="async"{% endif %} style="object-position:{{ session.pic_position }};view-transition-name:pic-{{ session.public_id }};view-transition-class:session-picture">{% else %}<span class="session-panel" aria-hidden="true"></span>{% endif %}{% elif session.pic_at %}<img class="session-thumb" src="{{ session.pic_url }}" alt="" width="{{ session.pic_w }}" height="{{ session.pic_h }}" loading="lazy" decoding="async" style="object-position:{{ session.pic_position }};view-transition-name:pic-{{ session.public_id }};view-transition-class:session-picture">{% endif %}
    </a>
"""
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')
# The list's <li> line in home.html; round 53 gives it an id with the month overview (Ruling 913),
# round 65 its mark in the editor's preview (Ruling 2123).
LI = ('  <li{% if overview %} id="s-{{ session.public_id }}"{% endif %}{% if preview_mode %} data-pick="cards" '
      'data-pick-label="{% translate \'Cards\' %}"{% endif %}>\n')


def old_home_source():
    """Today's home.html with the list's <li> contents as they were before the shared row."""
    source = (TEMPLATES / "home.html").read_text()
    start = source.index(LI) + len(LI)
    end = source.index("  </li>\n", start)
    return source[:start] + OLD_ROW + source[end:]


def home_now_and_before(client, query=""):
    """The home page as served, and as the old row renders it from the same context."""
    before = {}
    real = views.render

    def spy(request, template_name, context=None, *args, **kwargs):
        old = engines["django"].from_string(old_home_source())
        before["html"] = old.render(context, request)
        return real(request, template_name, context, *args, **kwargs)

    with mock.patch.object(views, "render", spy):
        response = client.get("/" + query, **EN)
    assert response.status_code == 200
    return CSRF.sub("", response.content.decode()), CSRF.sub("", before["html"])


def a_programme(spotlight=False):
    """Sessions in two months at least: pictures and none, categories (more than three on
    one), every chip (day word, example, places left, full), the first month longer than
    three."""
    now = timezone.now().replace(microsecond=0)
    colours = ["orange", "green", "", "blue"]
    cats = [Category.objects.create(name=name, order=n, colour=colour)
            for n, (name, colour) in enumerate(zip(["Toddlers", "Crafts", "Music", "Outdoors"], colours))]
    soon = make_session(title="Soon", starts_at=now + timedelta(hours=2), max_people=10, spotlight=spotlight)
    soon.categories.set(cats[:1])
    make_picture(soon)
    make_signup(soon)
    example = make_session(title="Example", starts_at=now + timedelta(days=1), is_example=True)
    make_picture(example, size=(600, 400))
    full = make_session(title="Full", starts_at=now + timedelta(days=2), max_people=2)
    make_signup(full, adults=1, children=1)
    full.categories.set(cats[1:3])
    for days in (3, 4):
        make_picture(make_session(title=f"Day {days}", starts_at=now + timedelta(days=days), max_people=8))
    later = make_session(title="Later", starts_at=now + timedelta(days=70))
    later.categories.set(cats)
    make_picture(later)
    make_session(title="Last", starts_at=now + timedelta(days=71), place="Hall <B>")


def test_the_home_list_includes_the_shared_row():
    source = (TEMPLATES / "home.html").read_text()
    li = source[source.index(LI):source.index("  </li>\n")]
    assert '{% include "signups/_session_row.html"' in li and "session-card" not in li
    row = (TEMPLATES / "_session_row.html").read_text()
    # The partial reads only what it is given: never the theme, never the outer loop.
    assert "theme" not in row.split("{% endcomment %}")[-1]
    assert "forloop" not in row


@pytest.mark.parametrize("layout", ["list", "cards"])
@pytest.mark.parametrize("spotlight", [False, True])
def test_the_home_page_is_byte_identical(client, layout, spotlight):
    set_appearance(layout=layout, pattern="dots")
    a_programme(spotlight=spotlight)
    now, before = home_now_and_before(client)
    assert now == before
    assert now.count('class="card session-card"') >= 6
    assert "chip-neutral" in now and "chip-wait" in now and "chip-free" in now and "chip-soon" in now
    assert 'role="listitem"><span aria-hidden="true">+1</span>' in now
    if layout == "cards":  # both the eager and the lazy branch are taken
        thumbs = re.findall(r'<img class="session-thumb"[^>]*>', now)
        assert any("loading" not in img for img in thumbs)
        assert any('loading="lazy"' in img for img in thumbs)
        assert 'class="session-panel"' in now
    else:
        assert all('loading="lazy"' in img for img in re.findall(r'<img class="session-thumb"[^>]*>', now))


@pytest.mark.parametrize("layout", ["list", "cards"])
def test_a_chosen_category_and_an_empty_programme_are_byte_identical(client, layout):
    set_appearance(layout=layout)
    a_programme()
    now, before = home_now_and_before(client, "?category=crafts")
    assert now == before and "<strong>Full</strong>" in now and "<strong>Soon</strong>" not in now
    now, before = home_now_and_before(client, "?category=nothing")
    assert now == before


# --- choosing the sessions (Rulings 495, 496, 519, 520) -----------------------------------

def titles(sessions):
    return [session.title for session in sessions]


def soon(days=0, hours=0, **overrides):
    starts_at = timezone.now().replace(microsecond=0) + timedelta(days=days, hours=hours)
    return make_session(starts_at=starts_at, **overrides)


def test_three_at_most_by_date_and_never_the_own_session():
    own = soon(days=2, title="Own")
    for days in (5, 1, 4, 3):
        soon(days=days, title=f"Day {days}")
    now = timezone.now()
    assert titles(views.more_sessions(own, now)) == ["Day 1", "Day 3", "Day 4"]
    assert titles(views.more_sessions(own, now, limit=10)) == ["Day 1", "Day 3", "Day 4", "Day 5"]


def test_never_cancelled_started_or_ended():
    now = timezone.now().replace(microsecond=0)
    own = soon(days=1, title="Own")
    soon(days=2, title="Cancelled", cancelled_at=now)
    make_session(title="Under way", starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(hours=1))
    make_session(title="Over", starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1))
    make_session(title="Starts now", starts_at=now, ends_at=now + timedelta(hours=1))
    soon(days=3, title="Next")
    assert titles(views.more_sessions(own, now)) == ["Next"]


def test_upcoming_is_relative_to_the_given_now():
    own = soon(days=1, title="Own")
    soon(days=2, title="Day 2")
    soon(days=4, title="Day 4")
    assert titles(views.more_sessions(own, timezone.now() + timedelta(days=3))) == ["Day 4"]


def test_sessions_sharing_a_category_come_first_then_the_rest_each_by_date():
    toddlers, crafts, music = (Category.objects.create(name=name) for name in ("Toddlers", "Crafts", "Music"))
    own = soon(days=1, title="Own")
    own.categories.set([toddlers, crafts])
    soon(days=2, title="Plain")
    soon(days=3, title="Music").categories.set([music])
    soon(days=9, title="Crafts").categories.set([crafts])
    soon(days=5, title="Toddlers and music").categories.set([toddlers, music])
    now = timezone.now()
    assert titles(views.more_sessions(own, now)) == ["Toddlers and music", "Crafts", "Plain"]
    assert titles(views.more_sessions(own, now, limit=4)) == ["Toddlers and music", "Crafts", "Plain", "Music"]


def test_a_session_without_categories_orders_by_date_only():
    music = Category.objects.create(name="Music")
    own = soon(days=1, title="Own")
    soon(days=4, title="Music").categories.set([music])
    soon(days=2, title="Plain")
    soon(days=3, title="Plain too")
    assert titles(views.more_sessions(own, timezone.now())) == ["Plain", "Plain too", "Music"]


def test_the_given_categories_are_used_without_asking_again(django_assert_num_queries):
    music = Category.objects.create(name="Music")
    own = soon(days=1, title="Own")
    own.categories.set([music])
    soon(days=2, title="Plain")
    soon(days=3, title="Music").categories.set([music])
    with django_assert_num_queries(2):  # the list and its categories
        chosen = views.more_sessions(own, timezone.now(), categories=[music])
    assert titles(chosen) == ["Music", "Plain"]


def test_none_found_is_empty():
    own = soon(days=1, title="Own")
    assert views.more_sessions(own, timezone.now()) == []
    soon(days=-3, title="Past")  # its page shows the upcoming ones: there are none
    assert views.more_sessions(own, timezone.now()) == []


def test_an_over_or_cancelled_page_still_finds_the_upcoming_ones():
    now = timezone.now().replace(microsecond=0)
    over = make_session(title="Over", starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1))
    cancelled = soon(days=1, title="Cancelled", cancelled_at=now)
    soon(days=2, title="Next")
    assert titles(views.more_sessions(over, now)) == ["Next"]
    assert titles(views.more_sessions(cancelled, now)) == ["Next"]


def session_url(session):
    return reverse("session_detail", args=[session.public_id])


def test_the_page_gets_them_in_its_context(client):
    own = soon(days=1, title="Own")
    soon(days=2, title="Next")
    response = client.get(session_url(own), **EN)
    assert titles(response.context["more_sessions"]) == ["Next"]


def test_the_session_page_asks_the_database_at_most_eight_times(client):
    music = Category.objects.create(name="Music", colour="green")
    own = soon(days=1, title="Own", max_people=10)
    own.categories.set([music])
    make_signup(own)
    make_picture(own)
    for days in range(2, 7):
        other = soon(days=days, title=f"Day {days}", max_people=5)
        other.categories.set([music])
        make_picture(other)
    client.get(session_url(own), **EN)  # the appearance is read once per process
    with CaptureQueriesContext(connection) as queries:
        assert client.get(session_url(own), **EN).status_code == 200
    assert len(queries.captured_queries) <= 8
    category_queries = [q["sql"] for q in queries.captured_queries if 'FROM "signups_category"' in q["sql"]]
    assert len(category_queries) == 2  # the page's own, once, and the list's


def test_a_sign_up_that_redirects_never_chooses_them(client):
    own = soon(days=1, title="Own")
    soon(days=2, title="Next")
    data = {"name": "Anna", "email": "anna@example.ch", "adults": "1", "children": "0", "website": "x"}
    with mock.patch.object(views, "more_sessions") as chosen:
        response = client.post(session_url(own), data, **EN)
    assert response.status_code == 302 and not chosen.called


# --- the section (Rulings 497-499, 501-505, 517, 518, 521, 522) ---------------------------

SECTION = re.compile(r'<section class="more-sessions" aria-labelledby="more-heading">(.*?)</section>', re.S)
ALL = '<p class="way-on"><a href="/">All sessions</a></p>'
SEE = '<p class="way-on"><a href="/">See upcoming sessions</a></p>'
CONTACT = '<p class="hint">Questions? Write to the club:'


def page(client, session, **extra):
    response = client.get(session_url(session), **{**EN, **extra})
    assert response.status_code == 200
    return response.content.decode()


def section(html):
    found = SECTION.search(html)
    return found.group(1) if found else None


def main(html):
    return re.search(r"<main[^>]*>(.*)</main>", html, re.S).group(1)


def row(html, session):
    """The session's row: the link and what is in it, with its white space folded."""
    found = re.search(rf'<a class="card session-card" href="{session_url(session)}">.*?</a>', html, re.S)
    return re.sub(r"\s+", " ", found.group(0)) if found else None


def every_state():
    """A session in each state, and two upcoming others for their pages to show."""
    now = timezone.now().replace(microsecond=0)
    full = soon(days=1, title="Full", max_people=2)
    make_signup(full, adults=1, children=1)
    pages = {
        "open": soon(days=1, title="Open"),
        "full": full,
        "closed": make_session(title="Closed", starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(hours=1)),
        "over": make_session(title="Over", starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1)),
        "cancelled": soon(days=2, title="Cancelled", cancelled_at=now),
    }
    soon(days=5, title="Later")
    return pages


def test_the_section_has_its_heading_the_rows_and_the_way_to_all_sessions(client):
    music = Category.objects.create(name="Music", colour="green")
    own = soon(days=1, title="Own")
    other = soon(days=2, title="Songs & <games>", place="Hall 2", max_people=10)
    other.categories.set([music])
    part = section(page(client, own))
    assert part.strip().startswith('<h2 id="more-heading">More sessions</h2>')
    assert '<ul class="session-list" role="list">' in part and part.count("<li>") == 1
    assert row(part, other) is not None
    # A row's tile has no transition name (Ruling 577): only the clicked one may fly.
    assert '<time datetime="' in part and 'class="date-tile">' in part
    assert "view-transition-name" not in part
    # «Hall 2» kept together (Ruling 3605).
    assert "<strong>Songs &amp; &lt;games&gt;</strong>" in part and "<span>Hall\u00a02</span>" in part
    assert '<span class="category-label" role="listitem"><i class="dot"' in part and "Music" in part
    assert part.strip().endswith(ALL)


def test_a_row_is_the_home_lists_row_without_its_transition_name(client):
    """Round 80 (Ruling 3523, reversing 518): with the home list's chips too."""
    music = Category.objects.create(name="Music", colour="green")
    own = soon(days=1, title="Own")
    other = soon(days=3, title="Songs", max_people=10)
    other.categories.set([music])
    on_home = row(client.get("/", **EN).content.decode(), other)
    assert '<span class="chip chip-free">' in on_home
    name = f' style="view-transition-name:date-{other.public_id}"'
    assert on_home.count(name) == 1  # Ruling 577: the home list's tile keeps its name
    assert row(page(client, own), other) == on_home.replace(name, "")


def test_the_rows_are_always_the_list_and_never_load_the_picture_cards(client):
    set_appearance(layout="cards", pattern="dots")
    own = soon(days=1, title="Own")
    make_picture(own)
    other = soon(days=2, title="Other")
    make_picture(other)
    soon(days=3, title="No picture")
    html = page(client, own)
    part = section(html)
    assert '<ul class="session-list" role="list">' in part and "session-cards" not in part
    assert "session-panel" not in part and "cards.css" not in html


def test_the_rows_show_no_picture(client):
    own = soon(days=1, title="Own")
    other = soon(days=2, title="Other")
    make_picture(other)
    html = page(client, own)
    assert row(html, other) is not None
    assert "session-thumb" not in section(html) and "<img" not in section(html)
    assert f"pic-{other.public_id}" not in html


def test_the_rows_show_the_home_lists_chips(client):
    """Round 80 (Ruling 3523, reversing 518): the day word, Example and whether there is room,
    as on the home page, so a full session does not look open."""
    own = soon(days=3, title="Own")
    example = soon(hours=2, title="An example", is_example=True, max_people=10)
    full = soon(days=1, title="Full", max_people=2)
    make_signup(full, adults=1, children=1)
    home = client.get("/", **EN).content.decode()
    assert "chip-soon" in row(home, example) and "chip-wait" in row(home, full)
    part = section(page(client, own))
    assert titles_in(part) == ["An example", "Full"]
    for other in (example, full):
        name = f' style="view-transition-name:date-{other.public_id}"'
        assert row(part, other) == row(home, other).replace(name, "")
    assert part.count('<span class="chip chip-neutral">') == 1 and "<span>Example</span>" in row(part, example)
    assert '<span class="chip chip-wait">' in row(part, full) and "Full, waiting list open" in row(part, full)


def titles_in(html):
    return re.findall(r"<strong>(.*?)</strong>", html)


def test_the_headings_stay_in_order(client):
    own = soon(days=1, title="Own")
    soon(days=2, title="Other")
    headings = re.findall(r"<h([1-6])[^>]*>(.*?)</h\1>", main(page(client, own)), re.S)
    assert headings == [("1", "Own"), ("2", "Sign up"), ("2", "More sessions")]
    # Round 63: «Other dates» comes first, after the facts (Ruling 1905).
    # Weeks from the first date itself: a series needs the same time of day, and a clock second
    # can tick between two calls of soon().
    for weeks in (1, 2):
        make_session(starts_at=own.starts_at + timedelta(weeks=weeks), title="Own")
    headings = re.findall(r"<h([1-6])[^>]*>(.*?)</h\1>", main(page(client, own)), re.S)
    assert headings == [("1", "Own"), ("2", "Other dates"), ("2", "Sign up"), ("2", "More sessions")]


def test_the_section_ends_main_in_every_state_after_the_form_and_the_contact_line(client):
    set_appearance(contact_email="club@example.ch")
    for state, own in every_state().items():
        html = page(client, own)
        assert section(html) is not None, state
        inside = main(html)
        assert inside.rstrip().endswith("</section>"), state
        assert inside.index(CONTACT) < inside.index('<section class="more-sessions"'), state
        if state in ("open", "full"):
            assert inside.index('<p class="rule">') < inside.index('<section class="more-sessions"'), state


def test_on_cancelled_and_over_pages_the_section_replaces_the_old_link(client):
    for state, own in every_state().items():
        html = page(client, own)
        assert ALL in html and SEE not in html, state


def test_without_others_the_old_link_stays_and_there_is_no_section(client):
    now = timezone.now().replace(microsecond=0)
    over = make_session(title="Over", starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=1))
    cancelled = soon(days=2, title="Cancelled", cancelled_at=now)
    for own in (over, cancelled):
        html = page(client, own)
        assert SEE in html and "more-sessions" not in html and "All sessions" not in html


def test_only_the_pages_own_session_has_transition_names(client):
    """Ruling 577: a name on a row's tile would match the same session's tile on the home
    list or on its own page, so every session shown on both pages would fly, not only the
    one clicked. The rows carry none; the page's own picture and tile keep theirs."""
    own = soon(days=1, title="Own")
    make_picture(own)
    others = [soon(days=days, title=f"Day {days}") for days in (2, 3, 4)]
    for other in others:
        make_picture(other)
    html = page(client, own)
    assert section(html).count("<li>") == 3
    names = re.findall(r"view-transition-name:([^;\"]+)", html)
    assert sorted(names) == sorted([f"pic-{own.public_id}", f"date-{own.public_id}"])


def test_a_row_leads_to_its_session_page(client):
    own = soon(days=1, title="Own")
    other = soon(days=2, title="Other")
    html = page(client, own)
    assert f'<a class="card session-card" href="{session_url(other)}">' in section(html)
    assert "<h1>Other</h1>" in page(client, other)


def test_not_in_the_editors_preview(admin_client):
    from theming.admin import preview_context
    from theming.theme import current_theme

    soon(days=1, title="Upcoming")
    html = admin_client.get("/admin/theming/appearance/preview/", {"page": "session"}, **EN).content.decode()
    assert "more-sessions" not in html and "More sessions" not in html
    context = preview_context(current_theme(), "light")
    assert "more_sessions" not in context
    # Even given some, a preview never shows them (Ruling 521).
    upcoming = list(Session.objects.all())
    html = render_to_string("signups/session_detail.html", {**context, "more_sessions": upcoming})
    assert "more-sessions" not in html


def test_the_sent_and_confirm_pages_are_unchanged(client):
    own = soon(days=1, title="Own")
    soon(days=2, title="Other")
    sent = client.get(reverse("signup_sent", args=[own.public_id]), **EN).content.decode()
    confirm = client.get(reverse("confirm", args=[make_signup(own).token]), **EN)
    assert confirm.status_code == 200
    for html in (sent, confirm.content.decode()):
        assert "more-sessions" not in html and "More sessions" not in html


def test_hidden_in_print():
    css = (ROOT / "signups/static/signups/site.css").read_text()
    block = re.search(r"@media print \{(.*?)\n\}", css, re.S).group(1)
    hidden = re.search(r"([^{}]*)\{ display: none; \}", block).group(1)
    assert ".more-sessions" in [part.strip() for part in hidden.split(",")]
