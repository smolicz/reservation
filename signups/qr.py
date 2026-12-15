"""QR codes for a session link: always black on white, error correction M or better."""
import io

import segno
from django.utils.safestring import SafeString, mark_safe

QUIET_ZONE = 4  # modules of white around the code


def _code(data: str) -> segno.QRCode:
    # M is the floor: segno raises the level when that keeps the same size.
    return segno.make(data, error="m", micro=False)


def qr_svg(data: str) -> SafeString:
    """Inline SVG with a 4-module quiet zone, sized by CSS (class ``qr``).

    Safe to mark safe: segno writes only path data. The encoded text never
    appears in the markup, which is why no title or description is passed.
    """
    return mark_safe(_code(data).svg_inline(
        scale=1, border=QUIET_ZONE, omitsize=True, dark="#000", light="#fff", svgclass="qr",
    ))


def qr_modules(data: str) -> int:
    """Modules across the code itself, without the quiet zone."""
    return _code(data).symbol_size(scale=1, border=0)[0]


def qr_png(data: str) -> bytes:
    buffer = io.BytesIO()
    _code(data).save(buffer, kind="png", scale=10, border=QUIET_ZONE, dark="#000", light="#fff")
    return buffer.getvalue()
