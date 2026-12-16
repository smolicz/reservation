"""Round 39: more sessions on the session page (Rulings 495-505, 516-523)."""
import re
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest
from django.db import connection
from django.template import engines
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from signups import views
from signups.models import Category
from tests.factories import make_picture, make_session, make_signup
from tests.test_appearance_admin import set_appearance

pytestmark = pytest.mark.django_db
ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "signups/templates/signups"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}


# --- one shared row (Ruling 516) -----------------------------------------------------------

# The home list's <li> contents before round 39, kept only here: the home page must render
# byte for byte as it did with them.
OLD_ROW = """\
    <a class="card session-card" href="{% url 'session_detail' session.public_id %}">
      {% include "signups/_date_tile.html" with when=session.starts_at vt_name=session.public_id %}
      <span class="session-text">
        <strong>{{ session.title }}</strong>
        <span class="meta">{% include "signups/icons/clock.svg" %}<span>{{ session.starts_at|date:"H:i" }}–{{ session.ends_at|date:"H:i" }}</span></span>
        <span class="meta">{% include "signups/icons/pin.svg" %}<span>{{ session.place }}</span></span>
        {% include "signups/_category_labels.html" with labels=session.categories.all card=True %}
        {% include "signups/_session_chips.html" %}
      </span>
      {% if theme.layout == "cards" %}{% if session.pic_at %}<img class="session-thumb" src="{{ session.pic_url }}"{% if session.pic_large_w > session.pic_w %} srcset="{{ session.pic_url }} {{ session.pic_w }}w, {{ session.pic_large_url }} {{ session.pic_large_w }}w" sizes="(min-width: 55rem) min(20.75rem, calc((100vw - 4rem) / 3)), (min-width: 37rem) calc((100vw - 3rem) / 2), calc(100vw - 2rem)"{% endif %} alt="" width="{{ session.pic_w }}" height="{{ session.pic_h }}"{% if not forloop.parentloop.first or forloop.counter > 3 %} loading="lazy" decoding="async"{% endif %} style="object-position:{{ session.pic_position }};view-transition-name:pic-{{ session.public_id }};view-transition-class:session-picture">{% else %}<span class="session-panel" aria-hidden="true"></span>{% endif %}{% elif session.pic_at %}<img class="session-thumb" src="{{ session.pic_url }}" alt="" width="{{ session.pic_w }}" height="{{ session.pic_h }}" loading="lazy" decoding="async" style="object-position:{{ session.pic_position }};view-transition-name:pic-{{ session.public_id }};view-transition-class:session-picture">{% endif %}
    </a>
"""
CSRF = re.compile(r'name="csrfmiddlewaretoken" value="[^"]+"')


def old_home_source():
    """Today's home.html with the list's <li> contents as they were before the shared row."""
    source = (TEMPLATES / "home.html").read_text()
    start = source.index("  <li>\n") + len("  <li>\n")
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
    colours = ["orange", "teal", "", "blue"]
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
    li = source[source.index("  <li>\n"):source.index("  </li>\n")]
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
    assert "chip-neutral" in now and "chip-wait" in now and "chip-ok" in now and "chip-soon" in now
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
    music = Category.objects.create(name="Music", colour="teal")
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
