"""The theme editor's preview: the home page, live text and the cover."""
import re
from datetime import timedelta
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from django.test.utils import CaptureQueriesContext

from tests.factories import make_session
from tests.test_cover_home import set_cover
from theming.models import Appearance

pytestmark = pytest.mark.django_db
PREVIEW = "/admin/theming/appearance/preview/"
CHANGE = "/admin/theming/appearance/1/change/"
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
ROOT = Path(__file__).resolve().parent.parent
BLANK = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"


@pytest.fixture(autouse=True)
def _english(settings):
    settings.LANGUAGE_CODE = "en"
    cache.clear()


def get(client, **params):
    from tests.test_point_at_the_preview import unmarked  # round 65's marks are tested there
    response = client.get(PREVIEW, params, **EN)
    assert response.status_code == 200
    return unmarked(response.content.decode())


def cover_band(html):
    match = re.search(r'<div class="cover">(.*?)</div>', html, re.S)
    return match.group(1) if match else None


def test_default_page_is_home_with_the_first_three_upcoming_sessions(admin_client):
    for n in range(5):
        make_session(title=f"Evening {n}", starts_at=timezone.now() + timedelta(days=n + 1))
    html = get(admin_client)
    assert "<h1>Upcoming sessions</h1>" in html
    # «Evening 0»: a word and a short number, kept together (Ruling 3605).
    assert [f"Evening\u00a0{n}" in html for n in range(5)] == [True, True, True, False, False]
    assert "Spielnachmittag" not in html


def test_the_list_is_one_query(admin_client):
    for n in range(5):
        make_session(title=f"Evening {n}", starts_at=timezone.now() + timedelta(days=n + 1))
    admin_client.get(PREVIEW, **EN)  # sessions and the admin user's own queries warm up
    with CaptureQueriesContext(connection) as home:
        get(admin_client)
    with CaptureQueriesContext(connection) as session:
        get(admin_client, page="session")
    on_sessions = [q for q in home.captured_queries if 'FROM "signups_session"' in q["sql"]]
    assert len(on_sessions) == 1 and "LIMIT 3" in on_sessions[0]["sql"]
    # Plus one for the cards' categories (round 24).
    assert len(home.captured_queries) == len(session.captured_queries) + 2


def test_cards_show_their_categories_but_there_is_no_row(admin_client):
    from signups.models import Category

    toddlers, parents = Category.objects.create(name="Toddlers"), Category.objects.create(name="Parents")
    make_session(title="Gym").categories.add(toddlers)
    make_session(title="Talk").categories.add(parents)
    html = get(admin_client)
    assert 'role="listitem">Toddlers</span>' in html and 'role="listitem">Parents</span>' in html
    assert "category-row" not in html and "category-chip" not in html
    html = get(admin_client, page="session")  # the sample session has none (and is not saved)
    assert "Spielnachmittag" in html and 'class="categories"' not in html


def test_no_sessions_shows_the_empty_notice(admin_client):
    html = get(admin_client)
    assert "There are no upcoming sessions at the moment." in html


@pytest.mark.parametrize("page", ["", "nonsense", "HOME", "<script>"])
def test_unknown_page_is_home(admin_client, page):
    html = get(admin_client, page=page)
    assert "<h1>Upcoming sessions</h1>" in html and "<script>" not in html


def test_session_page_shows_the_sample_session(admin_client):
    html = get(admin_client, page="session")
    assert "Spielnachmittag" in html and "Gemeinschaftsraum" in html
    assert "<h1>Upcoming sessions</h1>" not in html


def test_live_club_name_reaches_header_title_and_footer(admin_client):
    for page in ("home", "session"):
        html = get(admin_client, page=page, club_name="Chess <Club>")
        assert "Chess &lt;Club&gt;</title>" in html
        assert '<span>Chess &lt;Club&gt;</span>' in html
        assert "<p><span>Chess &lt;Club&gt;</span> <a" in html
        assert "Chess <Club>" not in html


def test_club_name_is_cut_to_100_and_empty_falls_back(admin_client, settings):
    html = get(admin_client, club_name="x" * 150)
    assert "<span>" + "x" * 100 + "</span>" in html
    html = get(admin_client, club_name="")
    assert f"<title>{settings.CLUB_NAME}</title>" in html


def test_welcome_text_is_live_and_escaped(admin_client):
    Appearance.load()
    Appearance.objects.update(welcome_text="Saved welcome")
    cache.clear()
    html = get(admin_client, welcome_text="Hi <script>alert(1)</script>")
    assert "Hi &lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert" not in html
    assert "Saved welcome" not in html
    assert "w" * 1000 in get(admin_client, welcome_text="w" * 1200)
    assert "w" * 1001 not in get(admin_client, welcome_text="w" * 1200)


def test_empty_welcome_text_hides_the_saved_one(admin_client):
    Appearance.load()
    Appearance.objects.update(welcome_text="Saved welcome")
    cache.clear()
    assert "Saved welcome" in get(admin_client)
    assert "Saved welcome" not in get(admin_client, welcome_text="")


def test_cover_focus_moves_the_crop(admin_client):
    set_cover(cover_focus="top")
    assert "object-position: center top" in cover_band(get(admin_client))
    assert "object-position: center bottom" in cover_band(get(admin_client, cover_focus="bottom"))
    assert "object-position: center top" in cover_band(get(admin_client, cover_focus="sideways"))


def test_cover_none_hides_the_band(admin_client):
    set_cover()
    assert cover_band(get(admin_client)) is not None
    html = get(admin_client, cover="none")
    assert cover_band(html) is None and "welcome-over-cover" not in html


def test_cover_new_renders_the_transparent_placeholder(admin_client):
    set_cover(cover_focus="top")
    img = cover_band(get(admin_client, cover="new", cover_focus="bottom"))
    assert f'src="{BLANK}"' in img and "srcset" not in img
    assert "object-position: center bottom" in img
    assert "width=\"640\"" in img and "height=\"240\"" in img
    # With no saved cover too: a file chosen for the first time.
    Appearance.objects.update(cover_width=0, cover_height=0)
    cache.clear()
    assert BLANK in cover_band(get(admin_client, cover="new"))


def test_cover_other_values_show_the_saved_cover(admin_client):
    set_cover()
    img = cover_band(get(admin_client, cover="<x>"))
    assert "/brand/cover/small.jpg?v=" in img and "srcset" in img


def test_the_preview_never_loads_picture_bytes(admin_client):
    set_cover()
    Appearance.objects.update(logo=b"\x89PNG", logo_type="image/png")
    cache.clear()
    for params in ({}, {"cover": "new"}, {"page": "session"}, {"cover": "none"}):
        cache.clear()
        with CaptureQueriesContext(connection) as queries:
            html = get(admin_client, **params)
        sql = " ".join(q["sql"] for q in queries.captured_queries)
        assert "cover_large" not in sql and "cover_small\"" not in sql.replace("cover_small_", "")
        assert '"theming_appearance"."logo"' not in sql
        assert "/brand/logo?v=" in html


def test_preview_appearance_copies_facts_not_bytes(admin_client):
    from theming.admin import preview_appearance
    set_cover(cover_focus="bottom")
    cache.clear()
    saved = Appearance.load()
    preview = preview_appearance({})
    for name in ("cover_width", "cover_height", "cover_small_width", "cover_small_height", "cover_focus"):
        assert getattr(preview, name) == getattr(saved, name) != (0 if name != "cover_focus" else "")
    assert preview.cover_large is None and preview.cover_small is None


def test_change_form_urls_carry_page_and_text(admin_client):
    Appearance.load()
    Appearance.objects.update(club_name="Chess Club", welcome_text="Hello & welcome")
    html = admin_client.get(CHANGE, **EN).content.decode()
    sources = [unescape(s) for s in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    pages = [parse_qs(urlsplit(s).query) for s in sources if "/email/" not in s]
    assert len(pages) == 2
    for query in pages:
        assert query["page"] == ["home"]
        assert query["club_name"] == ["Chess Club"]
        assert query["welcome_text"] == ["Hello & welcome"]
    (email,) = [parse_qs(urlsplit(s).query) for s in sources if "/email/" in s]
    assert email["club_name"] == ["Chess Club"]
    assert "page" not in email and "welcome_text" not in email


def test_page_switch_is_hidden_and_made_of_buttons(admin_client):
    Appearance.load()
    html = admin_client.get(CHANGE, **EN).content.decode()
    group = re.search(r'<div class="appearance-page-switch"[^>]*>(.*?)</div>', html, re.S)
    assert group
    opening = re.search(r'<div class="appearance-page-switch"[^>]*>', html).group(0)
    assert 'role="group"' in opening and " hidden" in opening and "aria-labelledby=" in opening
    buttons = re.findall(r"<button[^>]*>", group.group(1))
    assert len(buttons) == 2 and all('type="button"' in b for b in buttons)
    assert 'aria-pressed="true"' in buttons[0] and 'aria-pressed="false"' in buttons[1]
    assert "Home page" in group.group(1) and "Session page" in group.group(1)
    label_id = re.search(r'aria-labelledby="([^"]+)"', opening).group(1)
    assert re.search(rf'id="{label_id}"[^>]*>Show<', html)
    assert 'type="radio"' not in group.group(1)


def test_view_only_organiser_still_gets_previews(client):
    from tests.test_appearance_admin import staff_client
    Appearance.load()
    staff = staff_client(client, "view_appearance")
    assert "<h1>Upcoming sessions</h1>" in get(staff)
    assert get(staff, page="session", club_name="Chess")


def test_gunicorn_accepts_long_preview_urls():
    assert "--limit-request-line 8190" in (ROOT / "entrypoint.sh").read_text()


# --- Round 7 review follow-ups ------------------------------------------------

def frame_queries(html):
    sources = [unescape(s) for s in re.findall(r'<iframe[^>]*\ssrc="([^"]+)"', html)]
    return [s for s in sources if "/email/" not in s]


def test_change_form_urls_carry_the_cover_focus(admin_client):
    Appearance.load()
    Appearance.objects.update(cover_focus="bottom")
    html = admin_client.get(CHANGE, **EN).content.decode()
    for source in frame_queries(html):
        assert parse_qs(urlsplit(source).query)["cover_focus"] == ["bottom"]


def test_change_form_leaves_out_a_welcome_text_too_long_for_a_url(admin_client):
    # 900 CJK characters are 8100 characters once percent-encoded (Ruling 49).
    Appearance.load()
    Appearance.objects.update(club_name="Chess Club", welcome_text="漢" * 900)
    html = admin_client.get(CHANGE, **EN).content.decode()
    for source in frame_queries(html):
        assert len(source) <= 8000
        query = parse_qs(urlsplit(source).query)
        assert "welcome_text" not in query and query["club_name"] == ["Chess Club"]


def test_change_form_keeps_a_welcome_text_that_fits(admin_client):
    Appearance.load()
    Appearance.objects.update(welcome_text="w" * 1000)
    html = admin_client.get(CHANGE, **EN).content.decode()
    for source in frame_queries(html):
        assert parse_qs(urlsplit(source).query)["welcome_text"] == ["w" * 1000]


def test_live_text_is_trimmed_as_saving_trims_it(admin_client):
    html = get(admin_client, welcome_text="Willkommen!\r\n\r\n", club_name="  Chess  ")
    assert "<p>Willkommen!</p>" in html
    assert "Chess" in html and "  Chess  " not in html
    Appearance.objects.update(welcome_text="")
    cache.clear()
    assert 'class="card welcome' not in get(admin_client, welcome_text=" \n \n ")


def test_page_switch_works_for_view_only_organisers_too():
    # The switch is wired before the script stops for want of look fields.
    script = (ROOT / "theming/static/theming/appearance-admin.js").read_text()
    assert script.index("appearance-page-switch") < script.index("form.elements.logo_upload")


def test_previews_follow_a_remove_tick_restored_after_a_failed_save():
    script = (ROOT / "theming/static/theming/appearance-admin.js").read_text()
    # The logo's remove tick too (Ruling 3050c).
    assert re.search(r"if \(remove\?\.checked \|\| removeLogo\?\.checked\) \{?\s*reloadPreviews\(\);", script)
