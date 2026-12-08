"""Uploaded pictures: checked, size-limited and re-encoded before they are stored.

Re-encoding drops anything that is not pixels (metadata, trailing data, a
script hidden after the image) and fixes the file type, so the web server can
never be tricked into serving an upload as HTML or SVG.
"""
import io
import secrets

from django import forms
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import models
from django.utils.translation import gettext_lazy as _
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 2400
# Pictures larger than this are refused. (Pillow itself only warns up to twice
# MAX_IMAGE_PIXELS, so reencode() checks the size explicitly as well.)
MAX_PIXELS = 40_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS

_OUTPUT = {"PNG": ("PNG", "png"), "GIF": ("PNG", "png")}  # everything else becomes JPEG


def upload_to(instance, filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    if ext not in {"jpg", "png"}:
        ext = "jpg"
    return f"img/{secrets.token_urlsafe(18)}.{ext}"


def reencode(upload) -> SimpleUploadedFile:
    """Return a clean JPEG or PNG copy of an uploaded picture, or raise ValidationError."""
    if upload.size > settings.MAX_UPLOAD_BYTES:
        raise forms.ValidationError(
            _("The picture is too large (at most %(mb)d MB).") % {"mb": settings.MAX_UPLOAD_BYTES // 1_000_000}
        )
    try:
        upload.seek(0)
        with Image.open(upload) as probe:
            probe.verify()
        upload.seek(0)
        with Image.open(upload) as image:
            if image.format not in {"JPEG", "PNG", "GIF", "WEBP"}:
                raise forms.ValidationError(_("Upload a JPEG, PNG, GIF or WebP picture."))
            if image.width * image.height > MAX_PIXELS:
                raise forms.ValidationError(_("This file is not a picture we can use."))
            fmt, ext = _OUTPUT.get(image.format, ("JPEG", "jpg"))
            image = ImageOps.exif_transpose(image)
            image.thumbnail((MAX_SIDE, MAX_SIDE))
            if fmt == "JPEG":
                image = image.convert("RGB")
            elif image.mode not in {"RGB", "RGBA", "L", "LA"}:
                image = image.convert("RGBA")
            out = io.BytesIO()
            image.save(out, format=fmt, optimize=True, **({"quality": 85} if fmt == "JPEG" else {}))
    except forms.ValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise forms.ValidationError(_("This file is not a picture we can use.")) from exc
    content_type = "image/png" if fmt == "PNG" else "image/jpeg"
    return SimpleUploadedFile(f"upload.{ext}", out.getvalue(), content_type=content_type)


class SafeImageFormField(forms.ImageField):
    def clean(self, data, initial=None):
        value = super().clean(data, initial)
        if value and value is not initial and hasattr(value, "read") and not getattr(value, "_committed", False):
            return reencode(value)
        return value


class SafeImageField(models.ImageField):
    def formfield(self, **kwargs):
        kwargs.setdefault("form_class", SafeImageFormField)
        return super().formfield(**kwargs)
