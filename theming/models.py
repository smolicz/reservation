from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from theming.palette import normalize_hex

CACHE_KEY = "theming.appearance"
CACHE_SECONDS = 60


def _invalid_colour():
    return ValidationError(
        _("Enter a colour as six hex digits, for example #1f6f5c."),
        code="invalid_colour",
    )


def validate_colour(value):
    try:
        normalize_hex(value)
    except ValueError:
        raise _invalid_colour() from None


class Appearance(models.Model):
    """The club's look. There is only ever one row (pk 1)."""

    class Background(models.TextChoices):
        PLAIN = "plain", _("Plain")
        TINTED = "tinted", _("Tinted")

    class Font(models.TextChoices):
        STANDARD = "standard", _("Standard")
        ROUNDED = "rounded", _("Rounded")
        CLASSIC = "classic", _("Classic")

    class Corners(models.TextChoices):
        SQUARE = "square", _("Square")
        SOFT = "soft", _("Soft")
        ROUND = "round", _("Round")

    accent = models.CharField(
        _("Club colour"), max_length=7, default="#1f6f5c", validators=[validate_colour]
    )
    background = models.CharField(
        _("Background"), max_length=10, choices=Background, default=Background.PLAIN
    )
    font = models.CharField(
        _("Font"), max_length=10, choices=Font, default=Font.STANDARD
    )
    corners = models.CharField(
        _("Corners"), max_length=10, choices=Corners, default=Corners.SOFT
    )
    club_name = models.CharField(_("Club name"), max_length=100, blank=True)
    welcome_text = models.TextField(_("Welcome text"), max_length=1000, blank=True)
    logo = models.BinaryField(null=True, editable=False)
    logo_type = models.CharField(max_length=20, blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("appearance")
        verbose_name_plural = _("appearance")

    def __str__(self):
        return str(_("Appearance"))

    def save(self, *args, **kwargs):
        self.pk = 1
        try:
            self.accent = normalize_hex(self.accent)
        except ValueError:
            raise ValidationError({"accent": _invalid_colour()}) from None
        self.club_name = self.club_name.strip()
        super().save(*args, **kwargs)
        cache.delete(CACHE_KEY)

    @classmethod
    def load(cls) -> "Appearance":
        appearance = cache.get(CACHE_KEY)
        if appearance is None:
            appearance, _created = cls.objects.get_or_create(pk=1)
            cache.set(CACHE_KEY, appearance, CACHE_SECONDS)
        return appearance
