"""Ruling 891: a remove box's label takes the width it needs, not the 160 px Django gives a
field's own label, so «Winterabend, 16. Dezember 2026 – 17. Dezember 2026 (läuft jetzt)»
is one or two lines, not five."""
import re

import pytest

from tests.test_appearance_admin import CHANGE_URL, set_appearance
from tests.test_look_for_a_season import a_style, day, on_the_13th, plan  # noqa: F401

pytestmark = pytest.mark.django_db
RULE = "#id_remove_styles label,#id_remove_plans label{width:auto;min-width:0}"


def test_the_editor_lets_the_box_labels_take_their_width(admin_client, on_the_13th):
    set_appearance()
    a_style("Sommer")
    plan("Advent", day(1), day(26))
    html = admin_client.get(CHANGE_URL).content.decode()
    assert any(RULE in style for style in re.findall(r"<style>(.*?)</style>", html, re.S))
    assert 'id="id_remove_plans"' in html and 'id="id_remove_styles"' in html
