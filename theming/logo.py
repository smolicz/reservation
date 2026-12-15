"""Checks for the uploaded club logo."""

MAX_LOGO_BYTES = 300 * 1024


def sniff_image_type(data: bytes) -> str | None:
    """Return the MIME type of a PNG, JPEG or WebP file from its first bytes."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None
