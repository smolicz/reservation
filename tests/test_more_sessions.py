"""Round 39: more sessions on the session page (Rulings 495-505, 516-523)."""
import re
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest
from django.template import engines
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
