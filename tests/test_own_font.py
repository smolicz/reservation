"""Round 95, a font of your own: the organiser uploads one font file for the headings (Rulings
5001-5012; the builder check's 5021-5039 bind over them, the main session's 5040-5043 over both).

docs/superpowers/specs/2026-12-17-a-font-of-your-own-design.md
"""
import io
import string

import pytest
from PIL import ImageFont

from tests.fontfile import make_ttf, woff

# The letters every uploaded font must draw (Ruling 5026), and a few more the files carry.
REQUIRED = string.ascii_uppercase + string.ascii_lowercase + "ÄÖÜäöü" + string.digits
ALL = REQUIRED + " «»–—’?!&ÉéÈèÀàÇç"


# --- the fixtures (Ruling 5039) ---------------------------------------------------------------

@pytest.mark.parametrize("signature", [b"\x00\x01\x00\x00", b"true"])
def test_a_generated_truetype_file_and_its_woff_open_in_freetype(signature):
    ttf = make_ttf(ALL, family="Probe Sans", signature=signature)
    assert ttf[:4] == signature
    for data in (ttf, woff(ttf)):
        font = ImageFont.truetype(io.BytesIO(data), 64)
        assert font.getname() == ("Probe Sans", "Regular")
        assert font.getbbox("Ä")[2] > 0
    assert woff(ttf)[:4] == b"wOFF" and len(woff(ttf)) < len(ttf)


def test_a_wide_font_draws_wider():
    narrow = ImageFont.truetype(io.BytesIO(make_ttf(ALL)), 100)
    wide = ImageFont.truetype(io.BytesIO(make_ttf(ALL, advance=1400)), 100)
    assert (narrow.getlength("Aa"), wide.getlength("Aa")) == (120, 280)
