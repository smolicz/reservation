"""Services, team, opening hours, bookings, reviews and gift vouchers of a salon."""
import copy
import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.http import urlencode
from django.utils.translation import gettext_lazy as _

from tenants.images import SafeImageField, upload_to
from tenants.models import FormSafeClean, Tenant, color_validator
from tenants.texts import localized, texts_field

WEEKDAYS = [
    (0, _("Monday")), (1, _("Tuesday")), (2, _("Wednesday")), (3, _("Thursday")),
    (4, _("Friday")), (5, _("Saturday")), (6, _("Sunday")),
]
MONEY = {"max_digits": 9, "decimal_places": 2, "validators": [MinValueValidator(Decimal("0"))]}
ALL_WEEKDAYS = "0123456"
weekdays_validator = RegexValidator(r"^[0-6]{0,7}$", _("Choose weekdays."))


def weekdays_text(days: str) -> str:
    """"01234" → "Mon, Tue, Wed, Thu, Fri" in the active language."""
    from django.utils.dates import WEEKDAYS_ABBR

    return ", ".join(str(WEEKDAYS_ABBR[int(d)]) for d in sorted(set(days)) if d.isdigit() and int(d) < 7)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def new_voucher_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I to misread
    raw = "".join(secrets.choice(alphabet) for _ in range(16))
    return "-".join(raw[i : i + 4] for i in range(0, 16, 4))


def _same_tenant(owner, field: str, other) -> None:
    if other is not None and owner.tenant_id and other.tenant_id != owner.tenant_id:
        raise ValidationError({field: _("Choose an entry of this salon.")})


class TenantOwned(FormSafeClean, models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, editable=False)
    tenant_path = "tenant"

    class Meta:
        abstract = True


class ServiceCategory(TenantOwned):
    name = models.CharField(_("name"), max_length=120)
    description = models.CharField(_("description"), max_length=300, blank=True)
    texts = texts_field()
    position = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        verbose_name = _("service category")
        verbose_name_plural = _("service categories")
        ordering = ["position", "name"]

    def __str__(self) -> str:
        return self.name


class Resource(TenantOwned):
    """A room or a piece of equipment that only so many bookings can use at once (a laser, a cabin)."""

    class Kind(models.TextChoices):
        ROOM = "room", _("room")
        EQUIPMENT = "equipment", _("equipment")

    name = models.CharField(_("name"), max_length=120)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.EQUIPMENT)
    capacity = models.PositiveSmallIntegerField(
        _("how many at once"), default=1, validators=[MinValueValidator(1), MaxValueValidator(50)],
    )
    position = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        verbose_name = _("room or equipment")
        verbose_name_plural = _("rooms and equipment")
        ordering = ["position", "name"]

    def __str__(self) -> str:
        return self.name


class Service(TenantOwned):
    category = models.ForeignKey(
        ServiceCategory, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="services", verbose_name=_("category"),
    )
    name = models.CharField(_("name"), max_length=160)
    description = models.TextField(_("description"), blank=True)
    texts = texts_field()
    duration_minutes = models.PositiveSmallIntegerField(
        _("duration (minutes)"), default=30, validators=[MinValueValidator(5), MaxValueValidator(720)],
    )
    buffer_minutes = models.PositiveSmallIntegerField(
        _("break afterwards (minutes)"), default=0, validators=[MaxValueValidator(240)],
        help_text=_("Time to clean up; customers do not see it."),
    )
    preparation_minutes = models.PositiveSmallIntegerField(
        _("preparation beforehand (minutes)"), default=0, validators=[MaxValueValidator(240)],
        help_text=_("The team member gets ready before the customer's time; customers do not see it."),
    )
    standby_minutes = models.PositiveSmallIntegerField(
        _("standby time (minutes)"), default=0, validators=[MaxValueValidator(600)],
        help_text=_("Time within the service when the team member is free, for example while colour takes. "
                    "Other customers can be booked then if the salon allows it."),
    )
    standby_after_minutes = models.PositiveSmallIntegerField(
        _("standby time starts after (minutes)"), default=0, validators=[MaxValueValidator(720)],
    )
    workers_needed = models.PositiveSmallIntegerField(
        _("team members needed"), default=1, validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text=_("For example 2 for a massage with four hands. They are all taken for the whole booking."),
    )
    price = models.DecimalField(_("price"), **MONEY)
    price_is_from = models.BooleanField(
        _("price is a starting price"), default=False, help_text=_("Shown as “from CHF …”."),
    )
    online_bookable = models.BooleanField(_("bookable online"), default=True)
    weekdays = models.CharField(
        _("bookable online on"), max_length=7, default=ALL_WEEKDAYS, validators=[weekdays_validator],
    )
    require_prepayment = models.BooleanField(
        _("paid online when booked"), default=False,
        help_text=_("Bookings with this service are paid online in advance. Needs an online payment provider."),
    )
    is_active = models.BooleanField(_("offered"), default=True)
    position = models.PositiveSmallIntegerField(_("order"), default=0)
    resources = models.ManyToManyField(
        Resource, blank=True, related_name="services", verbose_name=_("needs room or equipment"),
        help_text=_("A booking uses these for its whole time; others needing them wait."),
    )

    #: The chosen variant, on a copy made by with_option(); never saved.
    option = None
    #: Set on a copy whose length or price was adjusted for a team member or a time (salon.pricing); never saved.
    adjusted = False
    #: Set on a copy describing an existing booking: its length stays as booked.
    as_booked = False
    #: Set on a copy that is part of a bundle (salon.availability.chosen): the bundle option, whose price holds.
    bundle_option = None
    #: On a copy: the service's own name, before the variant was added to it.
    own_name = ""

    class Meta:
        verbose_name = _("service")
        verbose_name_plural = _("services")
        ordering = ["category__position", "position", "name"]

    def __str__(self) -> str:
        return self.name

    def clean(self):
        _same_tenant(self, "category", self.category)
        if self.standby_minutes and self.duration_minutes is not None and self.standby_after_minutes is not None:
            if self.standby_after_minutes + self.standby_minutes > self.duration_minutes:
                raise ValidationError({"standby_minutes": _("The standby time must lie within the service's duration.")})

    def with_option(self, option):
        """This service as booked with one of its variants: a copy with the variant's name, length and price."""
        choice = copy.copy(self)
        choice.option = option
        choice.own_name = self.own_name or self.name
        if option is not None:
            choice.name = f"{self.name} – {option.name}"
            choice.duration_minutes = option.duration_minutes
            choice.price = option.price
            choice.price_is_from = False
            if option.standby_minutes is not None:
                choice.standby_minutes = option.standby_minutes
        return choice

    @property
    def shown_part_name(self) -> str:
        """The name in the visitor's language, with the chosen variant."""
        name = localized(self, "name", base=self.own_name or self.name)
        return f"{name} – {localized(self.option, 'name')}" if self.option is not None else name

    @property
    def shown_name(self) -> str:
        """The name in the visitor's language, with the chosen variant and the bundle it belongs to."""
        if self.bundle_option is not None:
            return f"{self.shown_part_name} ({self.bundle_option.shown_name})"
        return self.shown_part_name

    @property
    def lowest_price(self):
        """The price shown in lists: the cheapest variant if there are variants."""
        options = list(self.options.all())
        return min((o.price for o in options), default=self.price)

    @property
    def duration_range(self) -> tuple[int, int]:
        options = list(self.options.all())
        if not options:
            return self.duration_minutes, self.duration_minutes
        return min(o.duration_minutes for o in options), max(o.duration_minutes for o in options)

    @property
    def choice_key(self) -> str:
        """How this choice travels in links: the service, or service.variant."""
        if self.bundle_option is not None:
            return self.bundle_option.choice_key
        return f"{self.pk}.{self.option.pk}" if self.option is not None else str(self.pk)

    def offered_on(self, day) -> bool:
        return str(day.weekday()) in self.weekdays

    def save(self, *args, **kwargs):
        if self.option is not None or self.adjusted or self.as_booked or self.bundle_option is not None:
            raise ValueError("A service with a chosen variant is a copy for booking and cannot be saved.")
        super().save(*args, **kwargs)


class ServiceOption(models.Model):
    """One way to have a service, with its own length and price (for example with or without massage)."""

    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="options", verbose_name=_("service"))
    name = models.CharField(_("variant"), max_length=120)
    texts = texts_field()
    duration_minutes = models.PositiveSmallIntegerField(
        _("duration (minutes)"), validators=[MinValueValidator(5), MaxValueValidator(720)],
    )
    price = models.DecimalField(_("price"), **MONEY)
    standby_minutes = models.PositiveSmallIntegerField(
        _("standby time (minutes)"), null=True, blank=True, validators=[MaxValueValidator(600)],
        help_text=_("Leave empty to use the service's."),
    )
    position = models.PositiveSmallIntegerField(_("order"), default=0)
    tenant_path = "service__tenant"

    class Meta:
        verbose_name = _("variant")
        verbose_name_plural = _("variants")
        ordering = ["position", "price", "pk"]

    def __str__(self) -> str:
        return f"{self.service.name} – {self.name}"


class PriceRule(FormSafeClean, models.Model):
    """A different price at certain times, for example less in quiet hours ("dynamic pricing")."""

    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="price_rules", verbose_name=_("service"))
    weekdays = models.CharField(_("on"), max_length=7, default="01234", validators=[weekdays_validator])
    starts = models.TimeField(_("from"))
    ends = models.TimeField(_("until"))
    percent = models.SmallIntegerField(
        _("price change (%)"), validators=[MinValueValidator(-90), MaxValueValidator(200)],
        help_text=_("For example −20 for 20% less, 10 for 10% more."),
    )
    tenant_path = "service__tenant"

    class Meta:
        verbose_name = _("price at certain times")
        verbose_name_plural = _("prices at certain times")
        ordering = ["pk"]

    def __str__(self) -> str:
        return f"{weekdays_text(self.weekdays)} {self.starts:%H:%M}–{self.ends:%H:%M}: {self.percent:+d} %"

    def clean(self):
        if self.starts is not None and self.ends is not None and self.starts >= self.ends:
            raise ValidationError(_("The end must be after the start."))
        if self.percent == 0:
            raise ValidationError({"percent": _("Enter a change other than 0.")})

    def applies(self, weekday: int, at) -> bool:
        """For a booking starting on this weekday at this local time."""
        return str(weekday) in self.weekdays and self.starts <= at < self.ends


class Employee(TenantOwned):
    name = models.CharField(_("name"), max_length=120)
    title = models.CharField(_("job title"), max_length=120, blank=True)
    bio = models.TextField(_("about"), blank=True)
    photo = SafeImageField(_("photo"), upload_to=upload_to, blank=True)
    services = models.ManyToManyField(Service, blank=True, related_name="employees", verbose_name=_("services"))
    email = models.EmailField(_("email"), blank=True, help_text=_("Receives a copy of their bookings."))
    is_active = models.BooleanField(_("works here"), default=True)
    bookable_online = models.BooleanField(_("bookable online"), default=True)
    color = models.CharField(_("calendar colour"), max_length=7, default="#1f6f5c", validators=[color_validator])
    position = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        verbose_name = _("team member")
        verbose_name_plural = _("team")
        ordering = ["position", "name"]

    def __str__(self) -> str:
        return self.name


class MemberService(FormSafeClean, models.Model):
    """A team member takes a different time or price for a service ("dynamic duration")."""

    employee = models.ForeignKey(
        "Employee", on_delete=models.CASCADE, related_name="service_settings", verbose_name=_("team member"),
    )
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="member_settings", verbose_name=_("service"))
    option = models.ForeignKey(
        ServiceOption, on_delete=models.CASCADE, null=True, blank=True, related_name="+", verbose_name=_("variant"),
        help_text=_("Leave empty for the service and all its variants."),
    )
    duration_minutes = models.PositiveSmallIntegerField(
        _("duration (minutes)"), null=True, blank=True, validators=[MinValueValidator(5), MaxValueValidator(720)],
    )
    price = models.DecimalField(_("price"), null=True, blank=True, **MONEY)
    tenant_path = "service__tenant"

    class Meta:
        verbose_name = _("time or price for a team member")
        verbose_name_plural = _("times or prices for team members")
        constraints = [
            models.UniqueConstraint(fields=["employee", "service", "option"], name="one_setting_per_member_service_option"),
            models.UniqueConstraint(
                fields=["employee", "service"], condition=Q(option__isnull=True), name="one_setting_per_member_service",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.employee} – {self.service}"

    def clean(self):
        if self.service_id and self.employee_id and self.employee.tenant_id != self.service.tenant_id:
            raise ValidationError({"employee": _("Choose an entry of this salon.")})
        if self.option_id and self.option.service_id != self.service_id:
            raise ValidationError({"option": _("Choose a variant of this service.")})
        if self.duration_minutes is None and self.price is None:
            raise ValidationError(_("Enter a duration, a price or both."))


class WorkingHours(FormSafeClean, models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="working_hours")
    weekday = models.PositiveSmallIntegerField(_("weekday"), choices=WEEKDAYS)
    start = models.TimeField(_("from"))
    end = models.TimeField(_("until"))
    tenant_path = "employee__tenant"

    class Meta:
        verbose_name = _("working hours")
        verbose_name_plural = _("working hours")
        ordering = ["weekday", "start"]

    def __str__(self) -> str:
        return f"{self.get_weekday_display()} {self.start:%H:%M}–{self.end:%H:%M}"

    def clean(self):
        if self.start and self.end and self.start >= self.end:
            raise ValidationError(_("The end must be after the start."))


class Absence(FormSafeClean, models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="absences")
    starts_at = models.DateTimeField(_("from"))
    ends_at = models.DateTimeField(_("until"))
    reason = models.CharField(_("reason"), max_length=200, blank=True)
    tenant_path = "employee__tenant"

    class Meta:
        verbose_name = _("absence")
        verbose_name_plural = _("absences")
        ordering = ["-starts_at"]

    def __str__(self) -> str:
        return self.reason or str(_("absence"))

    def clean(self):
        if self.starts_at and self.ends_at and self.starts_at >= self.ends_at:
            raise ValidationError(_("The end must be after the start."))


class OpeningHours(TenantOwned):
    weekday = models.PositiveSmallIntegerField(_("weekday"), choices=WEEKDAYS)
    opens = models.TimeField(_("opens"))
    closes = models.TimeField(_("closes"))

    class Meta:
        verbose_name = _("opening hours")
        verbose_name_plural = _("opening hours")
        ordering = ["weekday", "opens"]

    def __str__(self) -> str:
        return f"{self.get_weekday_display()} {self.opens:%H:%M}–{self.closes:%H:%M}"

    def clean(self):
        if self.opens and self.closes and self.opens >= self.closes:
            raise ValidationError(_("Closing time must be after opening time."))


class Closure(TenantOwned):
    start_date = models.DateField(_("from"))
    end_date = models.DateField(_("until (inclusive)"))
    reason = models.CharField(_("reason"), max_length=200, blank=True, help_text=_("Shown to customers."))

    class Meta:
        verbose_name = _("closed day")
        verbose_name_plural = _("holidays and closed days")
        ordering = ["start_date"]

    def __str__(self) -> str:
        return f"{self.start_date:%d.%m.%Y}–{self.end_date:%d.%m.%Y}"

    def clean(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError(_("The end must not be before the start."))


class Customer(TenantOwned):
    name = models.CharField(_("name"), max_length=200)
    email = models.EmailField(_("email"), blank=True)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    notes = models.TextField(_("notes (only the team sees these)"), blank=True)
    marketing_ok = models.BooleanField(_("agrees to news by email"), default=False)
    created_at = models.DateTimeField(_("customer since"), auto_now_add=True)
    login_at = models.DateTimeField(null=True, blank=True, editable=False)
    # When the email address was first proven (a confirmation link or sign-in link was opened)
    # or the team entered the customer. Until then nothing typed into the booking form by
    # whoever used this address is copied onto the record.
    verified_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("customer")
        verbose_name_plural = _("customers")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "email"], condition=~Q(email=""), name="one_customer_per_email"
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} <{self.email}>" if self.email else self.name

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def clean(self):
        email = (self.email or "").strip().lower()
        if email and self.tenant_id:
            others = Customer.objects.filter(tenant_id=self.tenant_id, email=email).exclude(pk=self.pk)
            if others.exists():
                raise ValidationError({"email": _("A customer with this email exists already.")})

    @property
    def public_name(self) -> str:
        """First name and initial, as shown next to a review."""
        parts = self.name.split()
        if not parts:
            return ""
        return parts[0] + (f" {parts[-1][0]}." if len(parts) > 1 else "")


class LoyaltyEntry(TenantOwned):
    """Points a customer earned or used. Entries are never changed or deleted; a correction is a new entry."""

    class Kind(models.TextChoices):
        EARNED = "earned", _("earned with a visit")
        TAKEN_BACK = "taken_back", _("taken back (visit did not take place)")
        REDEEMED = "redeemed", _("used for money off")
        RETURNED = "returned", _("given back (booking cancelled)")
        ADJUSTED = "adjusted", _("corrected by the team")

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="loyalty_entries", verbose_name=_("customer"))
    booking = models.ForeignKey(
        "Booking", on_delete=models.SET_NULL, null=True, blank=True, related_name="loyalty_entries",
        verbose_name=_("booking"),
    )
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    points = models.IntegerField(_("points"))
    note = models.CharField(_("note"), max_length=200, blank=True)
    created_at = models.DateTimeField(_("date"), auto_now_add=True)

    class Meta:
        verbose_name = _("loyalty points")
        verbose_name_plural = _("loyalty points")
        ordering = ["-created_at", "-pk"]

    def __str__(self) -> str:
        return f"{self.points:+d}"


class PromoCode(TenantOwned):
    code = models.CharField(_("code"), max_length=40)
    description = models.CharField(_("description"), max_length=200, blank=True)
    percent_off = models.PositiveSmallIntegerField(
        _("discount in percent"), null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    amount_off = models.DecimalField(_("discount as amount"), null=True, blank=True, **MONEY)
    valid_from = models.DateField(_("valid from"), null=True, blank=True)
    valid_until = models.DateField(_("valid until"), null=True, blank=True)
    max_uses = models.PositiveIntegerField(_("may be used how often"), null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("promo code")
        verbose_name_plural = _("promo codes")
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], name="one_promo_code_per_tenant")]

    def __str__(self) -> str:
        return self.code

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def clean(self):
        if (self.percent_off is None) == (self.amount_off is None):
            raise ValidationError(_("Give either a percentage or an amount."))
        code = (self.code or "").strip().upper()
        if self.tenant_id and PromoCode.objects.filter(tenant_id=self.tenant_id, code=code).exclude(pk=self.pk).exists():
            raise ValidationError({"code": _("This code exists already.")})

    def uses(self) -> int:
        """Bookings that count against max_uses; unconfirmed ones only while their hold lasts."""
        return self.bookings.filter(Booking.blocking()).count()

    def usable(self, day) -> bool:
        if not self.is_active:
            return False
        if self.valid_from and day < self.valid_from:
            return False
        if self.valid_until and day > self.valid_until:
            return False
        return self.max_uses is None or self.uses() < self.max_uses

    def discount(self, total: Decimal) -> Decimal:
        if self.percent_off is not None:
            value = (total * Decimal(self.percent_off) / 100).quantize(Decimal("0.05"))
        else:
            value = self.amount_off or Decimal("0")
        return min(value, total)


class Booking(TenantOwned):
    class Status(models.TextChoices):
        PENDING = "pending", _("not yet confirmed")
        CONFIRMED = "confirmed", _("confirmed")
        COMPLETED = "completed", _("visited")
        NO_SHOW = "no_show", _("did not turn up")
        CANCELLED = "cancelled", _("cancelled")

    class Source(models.TextChoices):
        ONLINE = "online", _("online")
        STAFF = "staff", _("entered by the team")

    class Payment(models.TextChoices):
        AT_SALON = "at_salon", _("pay at the salon")
        OPEN = "open", _("waiting for online payment")
        PAID = "paid", _("paid online")
        REFUNDED = "refunded", _("refunded")

    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="bookings", verbose_name=_("customer"))
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="bookings", verbose_name=_("team member"))
    #: Team members take turns: each service has its own (BookingItem.employee), who is busy only for it.
    split = models.BooleanField(_("a team member per service"), default=False, editable=False)
    starts_at = models.DateTimeField(_("start"))
    ends_at = models.DateTimeField(_("end"))
    blocked_until = models.DateTimeField(editable=False)
    # The team member is taken from busy_from (preparation) until blocked_until (clean-up), except in
    # the standby times: [from, to) in minutes after starts_at, free when the salon books others then.
    prep_minutes = models.PositiveSmallIntegerField(default=0, editable=False)
    busy_from = models.DateTimeField(editable=False, db_index=True)
    standby = models.JSONField(default=list, editable=False)
    helpers = models.ManyToManyField(
        Employee, blank=True, related_name="helping", verbose_name=_("also with"), editable=False,
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING)
    source = models.CharField(_("booked"), max_length=10, choices=Source.choices, default=Source.ONLINE)
    note = models.TextField(_("message from the customer"), blank=True)
    staff_note = models.TextField(_("internal note"), blank=True)
    total = models.DecimalField(_("price"), default=Decimal("0"), **MONEY)
    discount = models.DecimalField(_("discount"), default=Decimal("0"), **MONEY)
    voucher_amount = models.DecimalField(_("paid with gift voucher"), default=Decimal("0"), **MONEY)
    package_amount = models.DecimalField(_("covered by a package"), default=Decimal("0"), **MONEY)
    loyalty_amount = models.DecimalField(_("paid with points"), default=Decimal("0"), **MONEY)
    payment = models.CharField(_("payment"), max_length=10, choices=Payment.choices, default=Payment.AT_SALON)
    # The online step of this booking saves a card instead of taking a payment (see CardGuarantee).
    card_guarantee = models.BooleanField(_("secured with a card"), default=False, editable=False)
    promo = models.ForeignKey(
        PromoCode, on_delete=models.SET_NULL, null=True, blank=True, related_name="bookings", verbose_name=_("promo code"),
    )
    hold_until = models.DateTimeField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(_("booked at"), auto_now_add=True)
    confirmed_at = models.DateTimeField(_("confirmed at"), null=True, blank=True, editable=False)
    cancelled_at = models.DateTimeField(_("cancelled at"), null=True, blank=True, editable=False)
    cancelled_by_salon = models.BooleanField(default=False, editable=False)
    reminder_sent_at = models.DateTimeField(null=True, blank=True, editable=False)
    review_requested_at = models.DateTimeField(null=True, blank=True, editable=False)
    # What was typed into the form for this booking. It is copied onto the customer only
    # once the email address is proven, so a stranger using someone's address changes nothing.
    contact_name = models.CharField(_("name given"), max_length=200, blank=True, editable=False)
    contact_phone = models.CharField(_("phone given"), max_length=40, blank=True, editable=False)
    wants_news = models.BooleanField(default=False, editable=False)
    email_verified_at = models.DateTimeField(null=True, blank=True, editable=False)
    customer_moves = models.PositiveSmallIntegerField(default=0, editable=False)
    # Pseudonym of the network an online booking came from (see signups.ratelimit.client_key),
    # so one network cannot hold many times at once.
    client = models.CharField(max_length=32, blank=True, editable=False, db_index=True)
    client_wide = models.CharField(max_length=32, blank=True, editable=False, db_index=True)

    class Meta:
        verbose_name = _("booking")
        verbose_name_plural = _("bookings")
        ordering = ["-starts_at"]
        indexes = [models.Index(fields=["employee", "starts_at"]), models.Index(fields=["tenant", "starts_at"])]

    def __str__(self) -> str:
        return f"{self.customer.name}, {timezone.localtime(self.starts_at):%d.%m.%Y %H:%M}"

    @property
    def amount_due(self) -> Decimal:
        return max(
            self.total - self.package_amount - self.discount - self.voucher_amount - self.loyalty_amount, Decimal("0"),
        )

    @property
    def cancel_deadline(self):
        return self.starts_at - timedelta(hours=self.tenant.cancel_hours)

    def save(self, *args, **kwargs):
        # busy_from follows the start, whichever way the start was changed.
        self.busy_from = self.starts_at - timedelta(minutes=self.prep_minutes)
        fields = kwargs.get("update_fields")
        if fields is not None and {"starts_at", "prep_minutes"} & set(fields):
            kwargs["update_fields"] = list(set(fields) | {"busy_from"})
        super().save(*args, **kwargs)

    def turns(self) -> list[tuple]:
        """When team members take turns: (team member, start, end, services) for each turn, in order."""
        out, at = [], self.starts_at
        for item in self.items.all():
            end = at + timedelta(minutes=item.duration_minutes)
            if out and out[-1][0] == item.employee:
                out[-1] = (item.employee, out[-1][1], end, out[-1][3] + [item.name])
            else:
                out.append((item.employee, at, end, [item.name]))
            at = end
        return out

    def busy_parts(self, standby_free: bool) -> list[tuple]:
        """When the booking takes its team members: preparation to clean-up, without the standby
        times if the salon books others then."""
        parts = [(self.busy_from, self.blocked_until)]
        if not standby_free:
            return parts
        for start, end in self.standby or []:
            gap_start = self.starts_at + timedelta(minutes=start)
            gap_end = self.starts_at + timedelta(minutes=end)
            parts = [
                piece for p_start, p_end in parts
                for piece in ((p_start, min(p_end, gap_start)), (max(p_start, gap_end), p_end)) if piece[0] < piece[1]
            ]
        return parts

    def is_upcoming(self, now=None) -> bool:
        return self.status in (self.Status.PENDING, self.Status.CONFIRMED) and self.starts_at > (now or timezone.now())

    def customer_may_change(self, now=None) -> bool:
        return self.is_upcoming(now) and (now or timezone.now()) < self.cancel_deadline

    MAX_CUSTOMER_MOVES = 3

    def customer_may_move(self, now=None) -> bool:
        return self.customer_may_change(now) and self.customer_moves < self.MAX_CUSTOMER_MOVES

    @property
    def display_name(self) -> str:
        return self.contact_name or self.customer.name

    def service_names(self) -> str:
        return ", ".join(item.name for item in self.items.all())

    @classmethod
    def blocking(cls, now=None):
        """Bookings that occupy their time: everything except cancelled and expired holds."""
        now = now or timezone.now()
        return Q(status__in=[cls.Status.CONFIRMED, cls.Status.COMPLETED, cls.Status.NO_SHOW]) | Q(
            status=cls.Status.PENDING, hold_until__gt=now
        )


class BookingItem(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="items")
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, related_name="+")
    option = models.ForeignKey(ServiceOption, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    package_pass = models.ForeignKey(
        "PackagePass", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name=_("covered by package"),
    )
    name = models.CharField(_("service"), max_length=300)
    duration_minutes = models.PositiveSmallIntegerField(_("duration (minutes)"))
    price = models.DecimalField(_("price"), **MONEY)
    price_is_from = models.BooleanField(default=False)
    position = models.PositiveSmallIntegerField(default=0)
    # Only when team members take turns (Booking.split): who does this service, and when they are
    # busy for their turn (preparation to clean-up; the same for the services of one turn).
    employee = models.ForeignKey(
        Employee, on_delete=models.PROTECT, null=True, blank=True, related_name="booked_items",
        verbose_name=_("team member"), editable=False,
    )
    busy_from = models.DateTimeField(null=True, blank=True, editable=False)
    blocked_until = models.DateTimeField(null=True, blank=True, editable=False)
    tenant_path = "booking__tenant"

    class Meta:
        verbose_name = _("service")
        verbose_name_plural = _("services")
        ordering = ["position"]

    def __str__(self) -> str:
        return self.name


class Review(TenantOwned):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="review", editable=False)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, editable=False, related_name="reviews")
    author = models.CharField(_("shown as"), max_length=120, editable=False)
    rating = models.PositiveSmallIntegerField(
        _("stars"), validators=[MinValueValidator(1), MaxValueValidator(5)], editable=False,
    )
    rating_staff = models.PositiveSmallIntegerField(
        _("team"), null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)], editable=False,
    )
    rating_ambience = models.PositiveSmallIntegerField(
        _("ambience"), null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)], editable=False,
    )
    would_return = models.BooleanField(_("would come again"), null=True, blank=True, editable=False)
    comment = models.TextField(_("comment"), blank=True, max_length=2000, editable=False)
    created_at = models.DateTimeField(_("written at"), auto_now_add=True)
    is_published = models.BooleanField(_("shown on the page"), default=True)
    is_pinned = models.BooleanField(
        _("pinned"), default=False, help_text=_("Pinned reviews are shown first."),
    )
    reply = models.TextField(_("our reply"), blank=True, max_length=2000)
    replied_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("review")
        verbose_name_plural = _("reviews")
        ordering = ["-is_pinned", "-created_at"]

    def __str__(self) -> str:
        return f"{self.rating}★ {self.author}"


class GalleryImage(TenantOwned):
    image = SafeImageField(_("picture"), upload_to=upload_to)
    caption = models.CharField(_("caption"), max_length=200, blank=True)
    position = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        verbose_name = _("picture")
        verbose_name_plural = _("pictures")
        ordering = ["position", "pk"]

    def __str__(self) -> str:
        return self.caption or self.image.name


class Voucher(TenantOwned):
    class Status(models.TextChoices):
        PENDING = "pending", _("not yet paid")
        ACTIVE = "active", _("valid")
        VOID = "void", _("cancelled")

    class Design(models.TextChoices):
        GIFT = "gift", _("gift")
        FLOWERS = "flowers", _("flowers")
        BIRTHDAY = "birthday", _("birthday")
        LOVE = "love", _("love")
        WINTER = "winter", _("winter")
        CHRISTMAS = "christmas", _("Christmas")

    code = models.CharField(_("code"), max_length=24, unique=True, default=new_voucher_code, editable=False)
    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    amount = models.DecimalField(_("value"), max_digits=9, decimal_places=2, validators=[MinValueValidator(Decimal("1"))])
    balance = models.DecimalField(_("remaining value"), default=Decimal("0"), editable=False, **MONEY)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING)
    buyer_name = models.CharField(_("bought by"), max_length=200, blank=True)
    buyer_email = models.EmailField(_("email of the buyer"), blank=True)
    recipient_name = models.CharField(_("for"), max_length=200, blank=True)
    message = models.TextField(_("personal message"), blank=True, max_length=500)
    design = models.CharField(_("design"), max_length=10, choices=Design.choices, default=Design.GIFT)
    valid_until = models.DateField(_("valid until"))
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    paid_at = models.DateTimeField(_("paid at"), null=True, blank=True, editable=False)
    sold_online = models.BooleanField(default=False, editable=False)

    class Meta:
        verbose_name = _("gift voucher")
        verbose_name_plural = _("gift vouchers")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.code

    def usable(self, day) -> bool:
        return self.status == self.Status.ACTIVE and self.balance > 0 and day <= self.valid_until


class WaitlistEntry(TenantOwned):
    """Someone who would like a time on a fully booked day, and is told by email when one frees up."""

    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    name = models.CharField(_("name"), max_length=200)
    email = models.EmailField(_("email"))
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    day = models.DateField(_("day"))
    services = models.CharField(_("services"), max_length=200, editable=False)  # choice keys, as in booking links
    service_names = models.CharField(_("services"), max_length=600)
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, null=True, blank=True, related_name="+", verbose_name=_("team member"),
    )
    created_at = models.DateTimeField(_("added at"), auto_now_add=True)
    confirmed_at = models.DateTimeField(_("email confirmed at"), null=True, blank=True, editable=False)
    notified_at = models.DateTimeField(_("told about a free time at"), null=True, blank=True, editable=False)
    client = models.CharField(max_length=32, blank=True, editable=False, db_index=True)

    class Meta:
        verbose_name = _("waiting list entry")
        verbose_name_plural = _("waiting list")
        ordering = ["day", "created_at"]

    def __str__(self) -> str:
        return f"{self.day:%d.%m.%Y} · {self.service_names}"

    @property
    def book_query(self) -> str:
        """The booking page for these services and this day, as in the booking links."""
        params = [("s", key) for key in self.services.split(",") if key]
        params += [("e", self.employee_id or "any"), ("d", self.day.isoformat())]
        return urlencode(params)

    def __str__(self) -> str:
        return f"{self.day:%d.%m.%Y} {self.service_names}"


class Bundle(TenantOwned):
    """Several services booked together at one price, for example "Manicure & Pedicure".

    A bundle has one or more options (for example without or with polish); each option names its
    services and its price. Booked, an option becomes its services, with the price shared out.
    """

    category = models.ForeignKey(
        ServiceCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="bundles",
        verbose_name=_("category"),
    )
    name = models.CharField(_("name"), max_length=120)
    description = models.TextField(_("description"), blank=True, max_length=1000)
    is_active = models.BooleanField(_("offered"), default=True)
    position = models.PositiveSmallIntegerField(_("order"), default=0)
    texts = texts_field()

    class Meta:
        verbose_name = _("bundle")
        verbose_name_plural = _("bundles")
        ordering = ["position", "name"]

    def __str__(self) -> str:
        return self.name

    def clean(self):
        _same_tenant(self, "category", self.category)


class BundleOption(FormSafeClean, models.Model):
    """One way to book a bundle: its services and its price."""

    bundle = models.ForeignKey(Bundle, on_delete=models.CASCADE, related_name="options", verbose_name=_("bundle"))
    name = models.CharField(
        _("option"), max_length=120, blank=True, help_text=_("For example \"with polish\". May stay empty if there is one option."),
    )
    price = models.DecimalField(_("price"), **MONEY)
    position = models.PositiveSmallIntegerField(_("order"), default=0)
    texts = texts_field()
    tenant_path = "bundle__tenant"

    class Meta:
        verbose_name = _("bundle option")
        verbose_name_plural = _("bundle options")
        ordering = ["position", "price", "pk"]

    def __str__(self) -> str:
        return f"{self.bundle.name} – {self.name}" if self.name else self.bundle.name

    @property
    def shown_name(self) -> str:
        """As __str__, in the visitor's language."""
        bundle = localized(self.bundle, "name")
        return f"{bundle} – {localized(self, 'name')}" if self.name else bundle

    @property
    def choice_key(self) -> str:
        return f"b{self.pk}"


class BundlePart(FormSafeClean, models.Model):
    """A service in a bundle option, with its variant if it has variants."""

    option = models.ForeignKey(BundleOption, on_delete=models.CASCADE, related_name="parts", verbose_name=_("bundle option"))
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="+", verbose_name=_("service"))
    service_option = models.ForeignKey(
        ServiceOption, on_delete=models.CASCADE, null=True, blank=True, related_name="+", verbose_name=_("variant"),
        help_text=_("Leave empty if the service has no variants."),
    )
    position = models.PositiveSmallIntegerField(_("order"), default=0)
    tenant_path = "option__bundle__tenant"

    class Meta:
        verbose_name = _("service in the bundle")
        verbose_name_plural = _("services in the bundle")
        ordering = ["position", "pk"]

    def __str__(self) -> str:
        return f"{self.service.name} – {self.service_option.name}" if self.service_option else self.service.name

    def clean(self):
        if not self.service_id or not self.option_id:
            return
        if self.service.tenant_id != self.option.bundle.tenant_id:
            raise ValidationError({"service": _("Choose an entry of this salon.")})
        if self.service_option is not None and self.service_option.service_id != self.service_id:
            raise ValidationError({"service_option": _("Choose a variant of this service.")})
        if self.service_option is None and self.service.options.exists():
            raise ValidationError({"service_option": _("Choose which variant the bundle includes.")})


class Package(TenantOwned):
    """An offer of several sessions of one service at a price (for example 6 laser sessions)."""

    name = models.CharField(_("name"), max_length=160)
    description = models.TextField(_("description"), blank=True, max_length=1000)
    texts = texts_field()
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="packages", verbose_name=_("service"))
    option = models.ForeignKey(
        ServiceOption, on_delete=models.PROTECT, null=True, blank=True, related_name="packages",
        verbose_name=_("variant"), help_text=_("Leave empty if the service has no variants."),
    )
    sessions = models.PositiveSmallIntegerField(
        _("number of sessions"), validators=[MinValueValidator(2), MaxValueValidator(50)],
    )
    price = models.DecimalField(_("price"), max_digits=9, decimal_places=2, validators=[MinValueValidator(Decimal("1"))])
    valid_months = models.PositiveSmallIntegerField(
        _("valid for (months)"), default=12, validators=[MinValueValidator(1), MaxValueValidator(60)],
    )
    sold_online = models.BooleanField(_("sold online"), default=True)
    is_active = models.BooleanField(_("offered"), default=True)
    position = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        verbose_name = _("package")
        verbose_name_plural = _("packages")
        ordering = ["position", "name"]

    def __str__(self) -> str:
        return self.name

    def clean(self):
        if self.service_id:  # without one the form shows its own error at the field
            _same_tenant(self, "service", self.service)
        if self.option is not None and self.service_id and self.option.service_id != self.service_id:
            raise ValidationError({"option": _("Choose a variant of this service.")})
        if self.service_id and self.option is None and self.service.options.exists():
            raise ValidationError({"option": _("Choose which variant the package is for.")})

    @property
    def regular_price(self) -> Decimal:
        single = self.option.price if self.option is not None else self.service.price
        return single * self.sessions

    @property
    def savings_percent(self) -> int:
        regular = self.regular_price
        if regular <= self.price:
            return 0
        return int((regular - self.price) * 100 / regular)

    def covers(self, item_service, item_option) -> bool:
        """Does a booked service (with its variant) count as one session of this package?"""
        if item_service is None or item_service.pk != self.service_id:
            return False
        return self.option_id is None or (item_option is not None and item_option.pk == self.option_id)


class PackagePass(TenantOwned):
    """A package someone bought: a code worth a number of sessions."""

    class Status(models.TextChoices):
        PENDING = "pending", _("not yet paid")
        ACTIVE = "active", _("valid")
        VOID = "void", _("cancelled")

    package = models.ForeignKey(Package, on_delete=models.PROTECT, related_name="passes", verbose_name=_("package"))
    code = models.CharField(_("code"), max_length=24, unique=True, default=new_voucher_code, editable=False)
    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING)
    sessions = models.PositiveSmallIntegerField(_("sessions"), editable=False)
    remaining = models.PositiveSmallIntegerField(_("sessions left"), default=0, editable=False)
    price = models.DecimalField(_("price"), max_digits=9, decimal_places=2, editable=False)
    buyer_name = models.CharField(_("bought by"), max_length=200, blank=True)
    buyer_email = models.EmailField(_("email of the buyer"), blank=True)
    valid_until = models.DateField(_("valid until"))
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    paid_at = models.DateTimeField(_("paid at"), null=True, blank=True, editable=False)
    sold_online = models.BooleanField(default=False, editable=False)

    class Meta:
        verbose_name = _("sold package")
        verbose_name_plural = _("sold packages")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.code

    def usable(self, day) -> bool:
        return self.status == self.Status.ACTIVE and self.remaining > 0 and day <= self.valid_until


class PackageUse(models.Model):
    package_pass = models.ForeignKey(PackagePass, on_delete=models.CASCADE, related_name="uses")
    booking = models.ForeignKey(
        "Booking", on_delete=models.SET_NULL, null=True, blank=True, related_name="package_uses",
    )
    sessions = models.SmallIntegerField(_("sessions"))
    note = models.CharField(_("note"), max_length=200, blank=True)
    created_at = models.DateTimeField(_("at"), auto_now_add=True)
    tenant_path = "package_pass__tenant"

    class Meta:
        verbose_name = _("use of a package")
        verbose_name_plural = _("uses of packages")
        ordering = ["created_at"]


class VoucherUse(models.Model):
    voucher = models.ForeignKey(Voucher, on_delete=models.CASCADE, related_name="uses")
    booking = models.ForeignKey(Booking, on_delete=models.SET_NULL, null=True, blank=True, related_name="voucher_uses")
    amount = models.DecimalField(_("amount"), max_digits=9, decimal_places=2)
    note = models.CharField(_("note"), max_length=200, blank=True)
    created_at = models.DateTimeField(_("at"), auto_now_add=True)
    tenant_path = "voucher__tenant"

    class Meta:
        verbose_name = _("use of a gift voucher")
        verbose_name_plural = _("uses of gift vouchers")
        ordering = ["created_at"]


class Payment(TenantOwned):
    """One online payment attempt for a booking, a gift voucher or a package."""

    class Status(models.TextChoices):
        OPEN = "open", _("open")
        PAID = "paid", _("paid")
        FAILED = "failed", _("failed")

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, null=True, blank=True, related_name="payments")
    voucher = models.ForeignKey(Voucher, on_delete=models.CASCADE, null=True, blank=True, related_name="payments")
    package_pass = models.ForeignKey(
        PackagePass, on_delete=models.CASCADE, null=True, blank=True, related_name="payments",
    )
    amount = models.DecimalField(_("amount"), **MONEY)
    currency = models.CharField(max_length=3)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN)
    # A fee for a missed appointment or a late cancellation, charged to a saved card.
    is_fee = models.BooleanField(_("fee"), default=False, editable=False)
    provider_ref = models.CharField(max_length=200, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("online payment")
        verbose_name_plural = _("online payments")
        ordering = ["-created_at"]

    def description(self) -> str:
        """What is being paid for, as shown at the checkout (never a voucher or package code)."""
        from django.utils import translation
        from django.utils.translation import gettext

        if self.booking_id:
            if self.is_fee:
                with translation.override(self.tenant.language):
                    if self.booking.status == Booking.Status.NO_SHOW:
                        return gettext("Fee for a missed appointment")
                    return gettext("Fee for a late cancellation")
            return self.booking.service_names()
        if self.package_pass_id:
            return self.package_pass.package.name
        with translation.override(self.tenant.language):
            return gettext("Gift voucher")


class CardGuarantee(TenantOwned):
    """A card the customer saved to secure a booking. Nothing is charged when it is saved."""

    class Status(models.TextChoices):
        PENDING = "pending", _("waiting for the card")
        SAVED = "saved", _("card saved")

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="cards", verbose_name=_("booking"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING)
    provider_ref = models.CharField(max_length=200, blank=True, db_index=True)  # the provider's checkout
    customer_ref = models.CharField(max_length=200, blank=True)  # the customer at the provider
    setup_ref = models.CharField(max_length=200, blank=True)  # what the provider saved the card under
    created_at = models.DateTimeField(auto_now_add=True)
    saved_at = models.DateTimeField(_("saved at"), null=True, blank=True)

    class Meta:
        verbose_name = _("saved card")
        verbose_name_plural = _("saved cards")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.get_status_display()


class Product(TenantOwned):
    """Something sold at the counter, such as a care product."""

    name = models.CharField(_("name"), max_length=120)
    price = models.DecimalField(_("price"), **MONEY)
    stock = models.PositiveIntegerField(
        _("in stock"), null=True, blank=True, help_text=_("Leave empty if the stock is not counted."),
    )
    is_active = models.BooleanField(_("for sale"), default=True)

    class Meta:
        verbose_name = _("product")
        verbose_name_plural = _("products")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Sale(TenantOwned):
    """A receipt from the till. Receipts are never deleted: a mistake is cancelled, and stays listed."""

    class Method(models.TextChoices):
        CASH = "cash", _("cash")
        CARD = "card", _("card")
        TWINT = "twint", _("TWINT")
        OTHER = "other", _("other")

    class Status(models.TextChoices):
        PAID = "paid", _("paid")
        CANCELLED = "cancelled", _("cancelled")

    number = models.PositiveIntegerField(_("receipt number"), editable=False)
    booking = models.ForeignKey(
        Booking, on_delete=models.PROTECT, null=True, blank=True, related_name="sales", verbose_name=_("visit"),
        editable=False,
    )
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, null=True, blank=True, related_name="sales", verbose_name=_("customer"),
        editable=False,
    )
    total = models.DecimalField(_("total"), editable=False, **MONEY)
    voucher = models.ForeignKey(
        Voucher, on_delete=models.PROTECT, null=True, blank=True, related_name="sales", verbose_name=_("gift voucher"),
        editable=False,
    )
    voucher_amount = models.DecimalField(_("paid with gift voucher"), default=Decimal("0"), editable=False, **MONEY)
    method = models.CharField(_("paid by"), max_length=10, choices=Method.choices, editable=False)
    cash_given = models.DecimalField(_("cash given"), null=True, blank=True, editable=False, **MONEY)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PAID, editable=False)
    created_at = models.DateTimeField(_("at"), auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name=_("served by"), editable=False,
    )
    cancelled_at = models.DateTimeField(_("cancelled at"), null=True, blank=True, editable=False)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name=_("cancelled by"), editable=False,
    )

    class Meta:
        verbose_name = _("receipt")
        verbose_name_plural = _("till receipts")
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["tenant", "number"], name="sale_number_per_tenant")]

    def __str__(self) -> str:
        return f"#{self.number}"

    @property
    def amount_paid(self) -> Decimal:
        """What was paid by the payment method, after the gift voucher."""
        return self.total - self.voucher_amount

    @property
    def change(self) -> Decimal | None:
        if self.cash_given is None:
            return None
        return self.cash_given - self.amount_paid


class SaleLine(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    description = models.CharField(_("item"), max_length=200)
    quantity = models.PositiveSmallIntegerField(_("quantity"), default=1)
    unit_price = models.DecimalField(_("price each"), **MONEY)
    tenant_path = "sale__tenant"

    class Meta:
        verbose_name = _("receipt line")
        verbose_name_plural = _("receipt lines")
        ordering = ["pk"]

    @property
    def amount(self) -> Decimal:
        return self.unit_price * self.quantity
