"""The share picture draws only characters its font has (Ruling 162)."""
import pytest
from django.core.cache import cache
from PIL import Image, ImageDraw

from signups import share_picture
from signups.share_picture import clean_text, share_picture_png, texts_for
from tests.factories import make_session
from theming import fonts
from theming.models import Appearance
from theming.theme import FONT_FACES

STEMS = sorted({face[1] for face in FONT_FACES.values()})
TITLE = "Eltern‑Kind Neu‼️"  # a non-breaking hyphen, "‼" and the emoji selector


def test_the_standard_stand_in_drops_its_boxes():
    assert clean_text(TITLE) == "Eltern-Kind Neu!!"


@pytest.mark.parametrize("stem", STEMS)
def test_clean_text_for_each_font(stem):
    assert clean_text(TITLE, stem) == "Eltern-Kind Neu!!"
    assert clean_text("Eltern‐Abend ⁉ 5 ‰ † Ende", stem) == "Eltern-Abend !? 5 Ende"
    assert clean_text("ﬁt", stem) == "fit"  # a ligature no file has: its compatibility form
    assert clean_text("Ƈolor", stem) == "olor"  # no form the font has: left out
    assert clean_text("„Zäme“ – 5 € …", stem) == "„Zäme“ – 5 € …"


@pytest.mark.django_db
@pytest.mark.parametrize("stem", STEMS)
def test_texts_are_cleaned_for_the_given_font(stem):
    texts = texts_for(make_session(title=TITLE, place="Saal ‼"), stem)
    assert texts.title == "Eltern-Kind Neu!!"
    assert texts.place == "Saal !!"


def mask_of(font, char):
    left, top, right, bottom = font.getbbox(char)
    mask = Image.new("L", (right - left + 4, bottom - top + 4), 0)
    ImageDraw.Draw(mask).text((2 - left, 2 - top), char, font=font, fill=255)
    box = mask.getbbox()
    return (box and mask.crop(box).size, box and mask.crop(box).tobytes())


@pytest.mark.django_db
@pytest.mark.parametrize("key", ["rounded", "classic", "modern", "legible"])
def test_a_drawn_picture_has_no_missing_glyph_box(settings, monkeypatch, key):
    settings.LANGUAGE_CODE = "de"
    Appearance.objects.get_or_create(pk=1)
    Appearance.objects.filter(pk=1).update(font=key, club_name="Zäme‼ Verein")
    cache.clear()
    drawn = []
    real = share_picture._draw_line

    def spy(draw, x, baseline, text, stem, *args, **kwargs):
        drawn.append((text, stem))
        return real(draw, x, baseline, text, stem, *args, **kwargs)

    monkeypatch.setattr(share_picture, "_draw_line", spy)
    share_picture_png(make_session(title=TITLE, place="Saal‐Nord"))
    stem = fonts.stem_for(key)
    assert {line_stem for _text, line_stem in drawn} == {stem}
    lines = [text for text, _stem in drawn]
    assert "Eltern-Kind Neu!!" in " ".join(lines)
    assert "Saal-Nord" in lines and "Zäme!! Verein" in lines
    for text in lines:
        for subset, run in fonts.font_runs(text):
            font = fonts.load(stem, subset, 64, 400)
            missing = mask_of(font, "")
            for char in run:
                assert mask_of(font, char) != missing, (text, char)
