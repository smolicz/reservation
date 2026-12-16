"""The fonts the server draws with (§8.3): one public loader for the share picture
and the home-screen icons."""
import pytest

from signups import share_picture
from theming import fonts
from theming.models import Appearance
from theming.theme import FONT_FACES


@pytest.mark.parametrize("key,stem", [
    ("rounded", "nunito"),
    ("classic", "literata"),
    ("modern", "figtree"),
    ("legible", "atkinson-hyperlegible-next"),
    ("standard", "figtree"),  # each device's own letters: the server stands in with Figtree
    ("gone", "figtree"),  # a value from a newer version
    ("", "figtree"),
])
def test_stem_for_every_font_choice(key, stem):
    assert fonts.stem_for(key) == stem


def test_every_choice_has_its_files():
    for key in Appearance.Font.values:
        for subset in ("latin", "latin-ext"):
            assert (fonts.FONT_DIR / f"{fonts.stem_for(key)}-{subset}-wght-normal.woff2").is_file()
    assert set(FONT_FACES) < set(Appearance.Font.values)


def ink_width(font, text):
    box = font.getmask(text).getbbox()
    return box[2] - box[0]


@pytest.mark.parametrize("stem", sorted({face[1] for face in FONT_FACES.values()}))
def test_load_sets_the_weight(stem):
    regular = fonts.load(stem, "latin", 200, 400)
    bold = fonts.load(stem, "latin", 200, 700)
    assert ink_width(bold, "W") > ink_width(regular, "W")
    assert fonts.load(stem, "latin", 200, 700) is bold  # cached


def test_subset_of():
    assert fonts.subset_of("A") == "latin"
    assert fonts.subset_of("Ł") == "latin-ext"
    assert fonts.subset_of("Ж") is None
    assert fonts.subset_of("日") is None


def test_font_runs():
    assert fonts.font_runs("Łódź") == [("latin-ext", "Ł"), ("latin", "ód"), ("latin-ext", "ź")]


def test_the_share_picture_uses_the_same_loader():
    # One copy of the font code (Ruling 128).
    assert share_picture._font is fonts.load
    assert share_picture.font_runs is fonts.font_runs
    assert share_picture.FONT_DIR == fonts.FONT_DIR
