"""Who the data belongs to.

A tenant is one business (a salon, a club) with its own services, staff,
bookings and customers. One deployment serves one tenant
(``TENANCY_MODE=single``, installed at the client's premises) or many
(``TENANCY_MODE=multi``, one host name per tenant).
"""
import re
import zoneinfo
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from tenants.images import SafeImageField, upload_to
from tenants.texts import texts_field

slug_validator = RegexValidator(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$",
    _("Use lower-case letters, digits and hyphens; it becomes part of the address."),
)
color_validator = RegexValidator(r"^#[0-9a-fA-F]{6}$", _("Use a colour like #1f6f5c."))
_HOST_RE = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")

RESERVED_SLUGS = {"www", "admin", "api", "static", "media", "mail", "app", "platform"}


def timezone_choices():
    return [(name, name) for name in sorted(zoneinfo.available_timezones()) if "/" in name]


def validate_host(value: str) -> None:
    if not _HOST_RE.match(value):
        raise ValidationError(_("Enter a host name such as booking.example.ch."))


def validate_slug(value: str) -> None:
    slug_validator(value)
    if value in RESERVED_SLUGS:
        raise ValidationError(_("This name is reserved."))


def validate_social_url(value: str) -> None:
    if value and not value.startswith("https://"):
        raise ValidationError(_("Enter an address starting with https://"))



VOUCHER_MIN, VOUCHER_MAX = Decimal("10"), Decimal("1000")
DEFAULT_VOUCHER_AMOUNTS = "50, 100, 150, 200"


def parse_voucher_amounts(value: str) -> list[Decimal]:
    """The gift voucher amounts a salon offers, from "50, 75, 100": whole amounts, smallest first."""
    parts = [part.strip() for part in value.split(",") if part.strip()]
    if not parts or len(parts) > 6 or any(not re.fullmatch(r"\d{1,4}", part) for part in parts):
        raise ValidationError(_("Enter up to six whole amounts, separated by commas."))
    amounts = sorted({Decimal(part) for part in parts})
    if amounts[0] < VOUCHER_MIN or amounts[-1] > VOUCHER_MAX:
        raise ValidationError(
            _("Each amount must be between %(low)s and %(high)s."), params={"low": VOUCHER_MIN, "high": VOUCHER_MAX},
        )
    return amounts


def validate_voucher_amounts(value: str) -> None:
    parse_voucher_amounts(value)


class FormSafeClean:
    """Errors that clean() ties to a field the checking form leaves out are shown at the top of the form.

    A model form passes the fields it does not show as ``exclude``. Django refuses to attach an error to a
    field the form lacks and fails with a server error instead, for example on a list page that edits
    only a few columns of a row that has become invalid in another column.
    """

    def full_clean(self, exclude=None, validate_unique=True, validate_constraints=True):
        try:
            super().full_clean(exclude=exclude, validate_unique=validate_unique, validate_constraints=validate_constraints)
        except ValidationError as error:
            if not exclude or not hasattr(error, "error_dict"):
                raise
            shown = {}
            for field, messages in error.error_dict.items():
                shown.setdefault(NON_FIELD_ERRORS if field in exclude else field, []).extend(messages)
            raise ValidationError(shown) from None


class Tenant(FormSafeClean, models.Model):
    """One business and its public profile."""

    slug = models.CharField(
        _("short name"), max_length=63, unique=True, validators=[validate_slug],
        help_text=_("In multi-tenant mode the salon is reachable at this name followed by the platform domain."),
    )
    name = models.CharField(_("name"), max_length=200)
    is_active = models.BooleanField(_("active"), default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Profile, as shown on the public page.
    tagline = models.CharField(_("tagline"), max_length=200, blank=True)
    texts = texts_field()  # tagline, description and important information in other languages
    description = models.TextField(_("about us"), blank=True)
    category = models.CharField(
        _("kind of business"), max_length=100, blank=True,
        help_text=_("For example: hair salon, beauty salon, barber, nail studio, massage."),
    )
    street = models.CharField(_("street and number"), max_length=200, blank=True)
    postal_code = models.CharField(_("postal code"), max_length=20, blank=True)
    city = models.CharField(_("city"), max_length=100, blank=True)
    country = models.CharField(_("country"), max_length=100, blank=True, default="Schweiz")
    latitude = models.DecimalField(
        _("latitude"), max_digits=9, decimal_places=6, null=True, blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        _("longitude"), max_digits=9, decimal_places=6, null=True, blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    email = models.EmailField(_("email"), blank=True, help_text=_("Shown to customers."))
    notify_email = models.EmailField(
        _("email for new bookings"), blank=True,
        help_text=_("Receives a message for every booking, change and cancellation."),
    )
    website = models.URLField(_("website"), blank=True, validators=[validate_social_url])
    instagram = models.URLField(_("Instagram"), blank=True, validators=[validate_social_url])
    facebook = models.URLField(_("Facebook"), blank=True, validators=[validate_social_url])
    tiktok = models.URLField(_("TikTok"), blank=True, validators=[validate_social_url])
    whatsapp = models.CharField(
        _("WhatsApp number"), max_length=20, blank=True,
        validators=[RegexValidator(r"^\+[1-9][0-9 ]{6,18}$", _("Enter the number with the country code, for example +41 79 123 45 67."))],
        help_text=_("With the country code, for example +41 79 123 45 67."),
    )
    important_info = models.TextField(
        _("important information"), blank=True, max_length=2000,
        help_text=_("Shown in a box at the top of the page, for example about parking or what to bring."),
    )
    languages = models.CharField(_("languages spoken"), max_length=200, blank=True)
    amenities = models.TextField(
        _("amenities"), blank=True,
        help_text=_("One per line, for example: Wi-Fi, wheelchair accessible, parking."),
    )
    payment_info = models.CharField(
        _("payment methods"), max_length=200, blank=True,
        help_text=_("For example: cash, cards, TWINT."),
    )
    logo = SafeImageField(_("logo"), upload_to=upload_to, blank=True)
    cover = SafeImageField(_("cover picture"), upload_to=upload_to, blank=True)
    color = models.CharField(_("colour"), max_length=7, default="#1f6f5c", validators=[color_validator])

    # Booking rules.
    booking_enabled = models.BooleanField(_("online booking open"), default=True)
    show_prices = models.BooleanField(_("show prices"), default=True)
    currency = models.CharField(_("currency"), max_length=3, default="CHF")
    time_zone = models.CharField(_("time zone"), max_length=64, default="Europe/Zurich", choices=timezone_choices)
    language = models.CharField(_("language of emails"), max_length=8, choices=settings.LANGUAGES, default="de")
    slot_minutes = models.PositiveSmallIntegerField(
        _("time grid (minutes)"), default=15, validators=[MinValueValidator(5), MaxValueValidator(120)],
    )
    flexible_slots = models.BooleanField(
        _("flexible start times"), default=False,
        help_text=_("Besides the times on the grid, offer the time right after a booking ends and the time "
                    "that ends right when the next one begins, so no gap is left."),
    )
    gap_filter = models.CharField(
        _("free times shown"), max_length=16, default="all",
        choices=[
            ("all", _("all free times")),
            ("no_short_gaps", _("only times that leave no gap too short for any service")),
        ],
    )
    consider_standby = models.BooleanField(
        _("book others in standby time"), default=False,
        help_text=_("A team member's standby time within a service (for example while colour takes) can be "
                    "booked for other customers."),
    )
    min_notice_minutes = models.PositiveIntegerField(
        _("minimum notice (minutes)"), default=60, validators=[MaxValueValidator(60 * 24 * 30)],
    )
    max_advance_days = models.PositiveSmallIntegerField(
        _("bookable up to (days ahead)"), default=90, validators=[MinValueValidator(1), MaxValueValidator(730)],
    )
    cancel_hours = models.PositiveSmallIntegerField(
        _("free cancellation until (hours before)"), default=24, validators=[MaxValueValidator(24 * 30)],
    )
    cancellation_policy = models.TextField(_("cancellation policy"), blank=True)
    hold_minutes = models.PositiveSmallIntegerField(
        _("unconfirmed bookings are held for (minutes)"), default=30,
        validators=[MinValueValidator(5), MaxValueValidator(24 * 60)],
    )
    offer_online_payment = models.BooleanField(
        _("customers may pay online in advance"), default=False,
        help_text=_("Confirmed bookings show a “Pay online” button. Only takes effect when an online payment provider is set up."),
    )
    require_prepayment = models.BooleanField(
        _("payment in advance required"), default=False,
        help_text=_("Only takes effect when an online payment provider is set up."),
    )
    reminder_hours = models.PositiveSmallIntegerField(
        _("reminder (hours before)"), default=24, validators=[MaxValueValidator(24 * 14)],
        help_text=_("0 sends no reminders."),
    )
    ask_for_reviews = models.BooleanField(_("ask for a review after the visit"), default=True)
    review_approval = models.BooleanField(
        _("check new reviews before they are shown"), default=True,
        help_text=_("New reviews stay hidden until you tick “shown on the page” in the back office."),
    )
    waitlist_enabled = models.BooleanField(
        _("waiting list"), default=True,
        help_text=_("Customers can ask to be told by email when a time frees up on a fully booked day."),
    )
    card_guarantee = models.BooleanField(
        _("secure online bookings with a card"), default=False,
        help_text=_(
            "Customers save a card when they book; nothing is charged then. A fee below can be charged to it "
            "for a missed appointment or a late cancellation. Needs an online payment provider."
        ),
    )
    no_show_fee_percent = models.PositiveSmallIntegerField(
        _("fee for a missed appointment (% of the price)"), default=0, validators=[MaxValueValidator(100)],
    )
    late_cancel_fee_percent = models.PositiveSmallIntegerField(
        _("fee for a late cancellation (% of the price)"), default=0, validators=[MaxValueValidator(100)],
        help_text=_("For cancellations after the free cancellation time."),
    )
    loyalty_enabled = models.BooleanField(
        _("loyalty points"), default=False,
        help_text=_("Customers collect points for every visit and get money off once they have enough."),
    )
    loyalty_points_per_chf = models.PositiveSmallIntegerField(
        _("points per franc spent"), default=1, validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    loyalty_reward_points = models.PositiveIntegerField(
        _("points for a reward"), default=100, validators=[MinValueValidator(10), MaxValueValidator(100000)],
    )
    loyalty_reward_amount = models.DecimalField(
        _("reward (money off)"), max_digits=8, decimal_places=2, default=Decimal("10"),
        validators=[MinValueValidator(Decimal("1")), MaxValueValidator(Decimal("1000"))],
    )
    vouchers_enabled = models.BooleanField(_("sell gift vouchers"), default=True)
    voucher_valid_days = models.PositiveSmallIntegerField(
        _("gift vouchers valid for (days)"), default=730, validators=[MinValueValidator(30)],
    )
    voucher_amounts = models.CharField(
        _("gift voucher amounts to choose from"), max_length=40, default=DEFAULT_VOUCHER_AMOUNTS,
        validators=[validate_voucher_amounts],
        help_text=_("Up to six whole amounts, separated by commas. Buyers can also enter another amount."),
    )
    # Legal pages. Left empty, a short default text built from the details above is shown.
    imprint = models.TextField(_("imprint"), blank=True, max_length=5000, help_text=_("Company name, owner, address, UID number."))
    privacy_policy = models.TextField(_("privacy policy"), blank=True, max_length=20000)
    terms = models.TextField(_("terms and conditions"), blank=True, max_length=20000)
    payment_account = models.CharField(
        _("payment account"), max_length=100, blank=True,
        help_text=_("Account at the payment provider that receives this salon's payments (for example acct_…)."),
        validators=[RegexValidator(r"^[A-Za-z0-9_]*$")],
    )

    class Meta:
        verbose_name = _("salon")
        verbose_name_plural = _("salons")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def clean(self):
        if self.card_guarantee and not (self.no_show_fee_percent or self.late_cancel_fee_percent):
            raise ValidationError({"card_guarantee": _("Set a fee for missed appointments or late cancellations.")})

    @property
    def zone(self) -> zoneinfo.ZoneInfo:
        return zoneinfo.ZoneInfo(self.time_zone)

    @property
    def voucher_amount_choices(self) -> list[Decimal]:
        try:
            return parse_voucher_amounts(self.voucher_amounts)
        except ValidationError:
            return parse_voucher_amounts(DEFAULT_VOUCHER_AMOUNTS)

    @property
    def host(self) -> str:
        """The host name links in emails point to."""
        if settings.TENANCY_MODE != "multi":
            return settings.SITE_HOST
        primary = self.domains.filter(is_primary=True).first()
        if primary:
            return primary.domain
        return f"{self.slug}.{settings.PLATFORM_DOMAIN}"

    @property
    def base_url(self) -> str:
        """Absolute address of the tenant's site, never taken from the request."""
        if settings.TENANCY_MODE != "multi":
            return settings.SITE_URL
        return f"{settings.PLATFORM_SCHEME}://{self.host}"

    def absolute(self, path: str) -> str:
        return self.base_url + path

    @property
    def whatsapp_url(self) -> str:
        digits = "".join(c for c in self.whatsapp if c.isdigit())
        return f"https://wa.me/{digits}" if digits else ""

    @property
    def is_new(self) -> bool:
        """Shown with a “New” badge for the first three months."""
        return self.created_at is not None and timezone.now() - self.created_at < timedelta(days=90)

    @property
    def address_line(self) -> str:
        place = " ".join(p for p in (self.postal_code, self.city) if p)
        return ", ".join(p for p in (self.street, place) if p)

    @property
    def amenity_list(self) -> list[str]:
        return [line.strip() for line in self.amenities.splitlines() if line.strip()]

    @property
    def map_url(self) -> str:
        if self.latitude is not None and self.longitude is not None:
            return (
                "https://www.openstreetmap.org/?mlat="
                f"{self.latitude}&mlon={self.longitude}#map=17/{self.latitude}/{self.longitude}"
            )
        if self.address_line:
            from urllib.parse import quote

            return "https://www.openstreetmap.org/search?query=" + quote(f"{self.address_line}, {self.country}")
        return ""


class Domain(FormSafeClean, models.Model):
    """An extra host name for a tenant, for example the salon's own domain."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="domains")
    domain = models.CharField(_("host name"), max_length=253, unique=True, validators=[validate_host])
    is_primary = models.BooleanField(_("use in emailed links"), default=False)

    class Meta:
        verbose_name = _("domain")
        verbose_name_plural = _("domains")
        constraints = [
            models.UniqueConstraint(
                fields=["tenant"], condition=models.Q(is_primary=True), name="one_primary_domain_per_tenant"
            )
        ]

    def __str__(self) -> str:
        return self.domain

    def save(self, *args, **kwargs):
        self.domain = self.domain.strip().lower().rstrip(".")
        super().save(*args, **kwargs)

    def clean(self):
        domain = (self.domain or "").strip().lower()
        platform = getattr(settings, "PLATFORM_DOMAIN", "")
        if platform and (domain == platform or domain.endswith("." + platform)):
            raise ValidationError({"domain": _("Addresses under the platform domain are assigned automatically.")})


class Membership(models.Model):
    """Gives a user access to one tenant's back office."""

    class Role(models.TextChoices):
        OWNER = "owner", _("owner (everything)")
        MANAGER = "manager", _("manager (everything except team access)")
        STAFF = "staff", _("staff (calendar, bookings, customers and the till)")

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(_("role"), max_length=10, choices=Role.choices, default=Role.STAFF)

    class Meta:
        verbose_name = _("back-office access")
        verbose_name_plural = _("back-office access")
        constraints = [models.UniqueConstraint(fields=["tenant", "user"], name="one_membership_per_user_and_tenant")]

    def __str__(self) -> str:
        return f"{self.user} @ {self.tenant} ({self.get_role_display()})"
