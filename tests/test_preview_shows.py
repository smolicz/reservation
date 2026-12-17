"""Round 93: the preview shows what you change (Rulings 4801-4812; the builder check, 4821-4839,
binds over them, and the main session's 4840-4842 over both; built 4860a...)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from tests.factories import make_session
from tests.test_cover_home import set_cover
from tests.test_previews_follow_the_form import in_chromium, needs_chromium

pytestmark = pytest.mark.django_db


# --- a large cover leaves room for a session (Rulings 4811, 4831) --------------------------------

COVER_AT = r"""
const found = {};
for (const [width, height] of data.sizes) {
  await page.setViewportSize({ width, height });
  await page.goto(base + "/");
  await page.evaluate(() => document.fonts.ready);
  found[width + "x" + height] = await page.evaluate(() => {
    const first = document.querySelector(".spotlight-card, .session-card");
    return { cover: document.querySelector(".cover-tall").getBoundingClientRect().height,
      first: first.getBoundingClientRect().top };
  });
}
return found;
"""


@needs_chromium
@pytest.mark.django_db(transaction=True)
def test_a_large_cover_is_at_most_half_the_screen(live_server, admin_client):
    """Ruling 4831: 50 % of the screen's height, not 70 %, so at 1280 x 800 the first session's
    card starts in the first screen; phones in portrait and tall screens keep their height."""
    set_cover(cover_style="tall", club_name="FC Sonnenberg", welcome_text="Willkommen!")
    make_session(title="Waldtag", starts_at=timezone.now() + timedelta(days=3), spotlight=True)
    make_session(title="Basteln", starts_at=timezone.now() + timedelta(days=4))
    sizes = [[1280, 800], [1440, 900], [390, 844], [1920, 1080], [844, 390]]
    seen = in_chromium(live_server, admin_client, COVER_AT, sizes=sizes)
    assert round(seen["1280x800"]["cover"]) == 400 and seen["1280x800"]["first"] <= 720
    assert round(seen["1440x900"]["cover"]) == 450 and seen["1440x900"]["first"] <= 900 - 80
    assert round(seen["390x844"]["cover"]) == 234  # 60vw wins
    assert round(seen["1920x1080"]["cover"]) == 540
    assert round(seen["844x390"]["cover"]) == 195
