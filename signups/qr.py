"""QR codes for a session link: always black on white, error correction M."""
import io

import segno
from django.utils.safestring import SafeString, mark_safe


def _code(data: str) -> segno.QRCode:
    # segno raises the level by default when the code would keep its size;
    # the spec asks for exactly M.
    return segno.make(data, error="m", micro=False, boost_error=False)


def qr_svg(data: str) -> SafeString:
    """Inline SVG with a 4-module quiet zone, sized by CSS (class ``qr``).

    Safe to mark safe: segno writes only path data. The encoded text never
    appears in the markup, which is why no title or description is passed.
    """
    return mark_safe(_code(data).svg_inline(
        scale=1, border=4, omitsize=True, dark="#000", light="#fff", svgclass="qr",
    ))


def qr_png(data: str) -> bytes:
    buffer = io.BytesIO()
    _code(data).save(buffer, kind="png", scale=10, border=4, dark="#000", light="#fff")
    return buffer.getvalue()
