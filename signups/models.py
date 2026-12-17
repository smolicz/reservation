import re
import secrets
import unicodedata
from datetime import UTC, datetime, time, timedelta

from urllib.parse import quote, urlencode

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, URLValidator
from django.db import IntegrityError, models, transaction
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy


def new_public_id() -> str:
    return secrets.token_urlsafe(6)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def answers_cutoff(now=None) -> datetime:
    """The start of today on the club's clock (TIME_ZONE): the answers of a session that
    ended before it have expired (Rulings 1606, 1627, 1663).

    An answer is kept to the end of the local day on which its session ends. From midnight
    no page shows it, and the purge, run daily at 03:15 (README), clears it that morning:
    the day after the session, as the privacy page says. Session.answers_expired and the
    purge both ask this, so they never disagree about a moment."""
    return timezone.make_aware(datetime.combine(timezone.localdate(now or timezone.now()), time.min))


def queue_order() -> tuple:
    """The waiting list's order, for `.order_by(*queue_order())`: who joined first.

    A waiting sign-up without a joining time counts from when it was made, so the
    order never depends on where a database sorts empty values."""
    return (Coalesce("waiting_since", "created_at"), "pk")


class Session(models.Model):
    """One event people sign up for."""

    public_id = models.CharField(max_length=16, unique=True, default=new_public_id, editable=False)
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    place = models.CharField(_("place"), max_length=200)
    map_link = models.URLField(
        _("map link"), max_length=500, blank=True,
        validators=[URLValidator(schemes=["http", "https"])],
        help_text=_(
            "Optional. A link to the exact meeting point, for example a pin you shared from "
            "your map app. Without it, “Open map” searches for the place on Google Maps."
        ),
    )
    starts_at = models.DateTimeField(_("starts at"))
    ends_at = models.DateTimeField(_("ends at"))
    fee_text = models.CharField(
        _("admission fee"), max_length=200, blank=True,
        help_text=_("Shown as text, for example “CHF 5 per child, paid on arrival”."),
    )
    max_people = models.PositiveIntegerField(
        _("maximum number of people"), null=True, blank=True,
        validators=[MinValueValidator(1)],
        help_text=_("Adults plus children. Leave empty for no limit."),
    )
    cutoff_hours = models.PositiveIntegerField(
        _("cancellation cutoff (hours)"), default=24,
        help_text=_(
            "Deregistering later than this many hours before the start is recorded as late. "
            "Families who already had their reminder are not told about a change."
        ),
    )
    # One optional question for the families, such as allergies (Rulings 1601, 1602). Their
    # answers are the organising team's only and kept to the end of the session's day
    # (answers_cutoff).
    question = models.CharField(
        _("question for families"), max_length=200, blank=True, default="",
        help_text=_(
            "Optional. Families can answer it when they sign up, for example about allergies. "
            "Answers are deleted the day after the session."
        ),
    )
    cancelled_at = models.DateTimeField(_("cancelled at"), null=True, blank=True, editable=False)
    # The organiser's words when calling it off, in the email and on the families' pages
    # (Rulings 661, 705). Set once with cancelled_at and never edited: the families have read it.
    cancel_reason = models.TextField(_("reason for calling off"), blank=True, max_length=300, editable=False)
    is_example = models.BooleanField(_("example"), default=False, editable=False)
    categories = models.ManyToManyField(
        "Category", blank=True, related_name="sessions", verbose_name=_("categories")
    )
    # Shown large on the home page while it is the earliest ticked one to come (Rulings 454, 468).
    spotlight = models.BooleanField(
        _("show in the spotlight"), default=False,
        help_text=_("The next session ticked like this appears large at the top of the home page, above the list."),
    )

    class Meta:
        verbose_name = _("session")
        verbose_name_plural = _("sessions")
        ordering = ["-starts_at"]

    def __str__(self) -> str:
        return f"{self.title} ({timezone.localtime(self.starts_at):%d.%m.%Y %H:%M})"

    def save(self, *args, **kwargs):
        # The admin's box strips the place, so a stored one never carries spaces either:
        # else the box would show it "changed" on every Save (Ruling 883).
        if self.place:
            self.place = self.place.strip()
        super().save(*args, **kwargs)

    def clean(self):
        # Every admin form (add, change, copy) checks it; sessions made in code are not
        # checked (Ruling 309).
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": _("The end must be after the start.")})

    @property
    def cutoff_at(self):
        return self.starts_at.astimezone(UTC) - timedelta(hours=self.cutoff_hours)

    @property
    def is_cancelled(self) -> bool:
        return self.cancelled_at is not None

    @property
    def map_href(self) -> str:
        """Where "Open map" goes: the organiser's link, else a Google Maps search; "" for none."""
        if self.is_cancelled:
            return ""
        # Only links the admin would accept; a value written another way (a shell, a
        # fixture, .update()) never reaches an href with another scheme.
        if self.map_link.lower().startswith(("https://", "http://")):
            return self.map_link
        if self.is_example:
            return ""
        query = urlencode({"api": "1", "query": self.place}, quote_via=quote)
        return f"https://www.google.com/maps/search/?{query}"

    def has_started(self, now=None) -> bool:
        return (now or timezone.now()) >= self.starts_at

    def has_taken_place(self, now=None) -> bool:
        """Over: from then on it can no longer be called off. One under way still can,
        a snow day noticed five minutes in (Ruling 702)."""
        return (now or timezone.now()) >= self.ends_at

    @property
    def is_off(self) -> bool:
        """Called off or over: its date tile turns grey (Rulings 4503, 4523)."""
        return self.is_cancelled or self.has_taken_place()

    def is_open(self, now=None) -> bool:
        """True while people may still sign up, change or deregister."""
        return not self.is_cancelled and not self.has_started(now)

    def answers_expired(self, now=None) -> bool:
        """True from the midnight after the local day on which the session ends: no page
        shows an answer any more, whether or not the purge has cleared it yet (Rulings 1627,
        1663). A called-off session too."""
        return self.ends_at < answers_cutoff(now)

    def headcount(self) -> tuple[int, int]:
        """Confirmed (adults, children)."""
        totals = self.signups.filter(status=Signup.Status.CONFIRMED).aggregate(
            adults=Sum("adults"), children=Sum("children")
        )
        return totals["adults"] or 0, totals["children"] or 0

    def places_left(self, exclude=None) -> int | None:
        """Free places, or None when there is no limit. Never negative."""
        if self.max_people is None:
            return None
        confirmed = self.signups.filter(status=Signup.Status.CONFIRMED)
        if exclude is not None and exclude.pk:
            confirmed = confirmed.exclude(pk=exclude.pk)
        totals = confirmed.aggregate(adults=Sum("adults"), children=Sum("children"))
        taken = (totals["adults"] or 0) + (totals["children"] or 0)
        return max(self.max_people - taken, 0)


def category_key(name: str) -> str:
    """The name as uniqueness reads it: "Ältere  Kinder" and "ältere kinder" are one name.

    NFC, so an "Ä" typed as "A" plus its dots counts as "Ä"; runs of spaces as one, none
    around; then casefolded, which (unlike SQLite's LOWER()) folds every letter (Ruling 291)."""
    return " ".join(unicodedata.normalize("NFC", name).split()).casefold()


# A category's colour (Rulings 408, 409, 431): seven of the Okabe-Ito colours, which stay
# apart for the common colour-vision deficiencies and in grey; black reads as text. Pages
# take the colour from COLOUR_HEX, never from the stored value.
COLOUR_CHOICES = [
    ("", _("No colour")),
    ("orange", _("Orange")),
    ("sky", _("Sky blue")),
    ("green", _("Green")),
    ("yellow", _("Yellow")),
    ("blue", _("Blue")),
    ("red", _("Red")),
    ("purple", _("Purple")),
]
COLOUR_HEX = {
    "orange": "#E69F00",
    "sky": "#56B4E9",
    "green": "#009E73",
    "yellow": "#F0E442",
    "blue": "#0072B2",
    "red": "#D55E00",
    "purple": "#CC79A7",
}

# A category's sign (Rulings 2001, 2002): twelve line drawings of our own, in signs.svg. The
# labels say what an organiser would use the sign for. Pages build the markup from SIGN_KEYS,
# never from the stored value.
SIGN_CHOICES = [
    ("", _("No sign")),
    # Translators: the pictures an organiser can put before a category's name.
    ("ball", pgettext_lazy("category sign", "Ball")),
    ("brush", pgettext_lazy("category sign", "Brush")),
    ("note", pgettext_lazy("category sign", "Music")),
    ("leaf", pgettext_lazy("category sign", "Leaf")),
    ("book", pgettext_lazy("category sign", "Book")),
    ("pram", pgettext_lazy("category sign", "Pram")),
    ("waves", pgettext_lazy("category sign", "Water")),
    ("pot", pgettext_lazy("category sign", "Cooking")),
    ("flask", pgettext_lazy("category sign", "Science")),
    ("puzzle", pgettext_lazy("category sign", "Games")),
    ("tent", pgettext_lazy("category sign", "Tent")),
    ("star", pgettext_lazy("category sign", "Star")),
]
SIGN_KEYS = {key: key for key, _label in SIGN_CHOICES if key}


class Category(models.Model):
    """The club's own word for a kind of session or its audience: "Toddlers", "Crafts".

    Families choose one in the row on the home page (Rulings 221-228)."""

    name = models.CharField(_("name"), max_length=40)
    # Made from the name once, never changed: links people shared keep working.
    slug = models.SlugField(max_length=50, unique=True, editable=False)
    order = models.SmallIntegerField(_("Order"), default=0, help_text=_("Lower numbers come first."))
    is_example = models.BooleanField(default=False, editable=False)
    # category_key(name), set on every save. Casefolding can make it longer than the name.
    name_key = models.CharField(max_length=200, unique=True, editable=False)
    # A dot in this colour before the name; the name stays the meaning (WCAG 1.4.1).
    colour = models.CharField(_("colour"), max_length=10, blank=True, default="", choices=COLOUR_CHOICES)
    # A small picture before the name, in the colour's disc if there is one (Rulings 2001-2004).
    sign = models.CharField(_("sign"), max_length=20, blank=True, default="", choices=SIGN_CHOICES)

    class Meta:
        verbose_name = _("category")
        verbose_name_plural = _("categories")
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name

    @property
    def colour_hex(self) -> str:
        """The colour as "#RRGGBB", or "" for none and for a key this version does not know."""
        return COLOUR_HEX.get(self.colour, "")

    @property
    def sign_key(self) -> str:
        """The sign's key from the fixed twelve, or "" for none and for a key this version does
        not know (Ruling 2022)."""
        return SIGN_KEYS.get(self.sign, "")

    def _key_fits_name(self) -> bool:
        """Whether `name_key` belongs to the name: its key, or the `<key>#<pk>` the name-key
        migration gave a later duplicate (kept, for an organiser to merge by hand)."""
        key = category_key(self.name)
        return self.name_key == key or bool(re.fullmatch(re.escape(key) + r"#[0-9]+#*", self.name_key))

    def validate_unique(self, exclude=None):
        # The key's own check, but named at the name box, and only where there is one:
        # the list edits the order alone.
        errors = {}
        try:
            super().validate_unique(exclude=exclude)
        except ValidationError as error:
            errors = error.update_error_dict(errors)
        if "name" not in (exclude or ()) and "name" not in errors:
            if Category.objects.filter(name_key=category_key(self.name)).exclude(pk=self.pk).exists():
                errors["name"] = [ValidationError(
                    _("A category with this name already exists."), code="unique"
                )]
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self._key_fits_name():
            self.name_key = category_key(self.name)
        if kwargs.get("update_fields") is not None and "name" in kwargs["update_fields"]:
            kwargs["update_fields"] = {*kwargs["update_fields"], "name_key"}
        if self.slug:
            return super().save(*args, **kwargs)
        # slugify drops "ß", which German writes "ss" where it cannot be used (Ruling 295).
        base = slugify(self.name.replace("ß", "ss").replace("ẞ", "SS")) or "category"
        for number in range(1, 1000):
            suffix = f"-{number}" if number > 1 else ""
            self.slug = base[: 50 - len(suffix)].rstrip("-") + suffix
            if Category.objects.filter(slug=self.slug).exists():
                continue
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                # Another save took this slug meanwhile: try the next. Else (the name) give up.
                if not Category.objects.filter(slug=self.slug).exists():
                    self.slug = ""
                    raise
        self.slug = ""
        raise IntegrityError("No free slug for this category.")


class Signup(models.Model):
    """One party's sign-up for one session."""

    class Status(models.TextChoices):
        PENDING = "pending", _("waiting for confirmation")
        CONFIRMED = "confirmed", _("confirmed")
        CANCELLED = "cancelled", _("deregistered")
        WAITING = "waiting", _("on the waiting list")

    session = models.ForeignKey(
        Session, on_delete=models.CASCADE, related_name="signups", verbose_name=_("session")
    )
    name = models.CharField(_("name"), max_length=200)
    email = models.EmailField(_("email"), blank=True)
    adults = models.PositiveSmallIntegerField(_("adults"), default=1)
    children = models.PositiveSmallIntegerField(_("children"), default=0)
    # The answer to the session's question (Rulings 1603, 1625): "\n" line breaks, no space at
    # either end. Possibly health information: never in an email, a feed or a public page,
    # never in the history, and cleared the day after the session (Rulings 1605, 1606, 1663).
    answer = models.TextField(_("answer"), max_length=500, blank=True, default="")
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PENDING
    )
    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    manual = models.BooleanField(_("entered by an organiser"), default=False, editable=False)
    late_cancel = models.BooleanField(_("late cancellation"), default=False)
    no_show = models.BooleanField(_("did not turn up"), default=False)
    # Ticked at the door on the attendance list (Ruling 671). Only the list writes it.
    arrived_at = models.DateTimeField(_("arrived at"), null=True, blank=True, editable=False)
    created_at = models.DateTimeField(_("signed up at"), auto_now_add=True)
    confirmed_at = models.DateTimeField(_("confirmed at"), null=True, blank=True, editable=False)
    cancelled_at = models.DateTimeField(_("deregistered at"), null=True, blank=True, editable=False)
    waiting_since = models.DateTimeField(
        _("on the waiting list since"), null=True, blank=True, editable=False
    )
    reminded_at = models.DateTimeField(
        _("reminder sent"), null=True, blank=True, editable=False,
        help_text=_(
            "Also set when the family got its place within a day of the deadline: "
            "no reminder is needed then."
        ),
    )

    class Meta:
        verbose_name = _("sign-up")
        verbose_name_plural = _("sign-ups")
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "email"],
                condition=~Q(email=""),
                name="one_signup_per_email_per_session",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.adults}+{self.children})"

    def save(self, *args, **kwargs):
        # One spelling per address, whoever typed it, so repeats are recognised.
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    @property
    def party_size(self) -> int:
        return self.adults + self.children

    def position(self) -> int | None:
        """The 1-based place on the session's waiting list, or None when not waiting."""
        if self.status != self.Status.WAITING:
            return None
        joined, _pk = queue_order()
        mine = self.waiting_since or self.created_at
        ahead = (
            Signup.objects.filter(session_id=self.session_id, status=self.Status.WAITING)
            .alias(joined=joined)
            .filter(Q(joined__lt=mine) | Q(joined=mine, pk__lt=self.pk))
            .count()
        )
        return ahead + 1


class SessionPicture(models.Model):
    """The one optional picture of a session, in two sizes.

    Its own table, so a query for sessions never reads the picture bytes."""

    class Focus(models.TextChoices):
        TOP = "top", _("Top")
        MIDDLE = "middle", _("Middle")
        BOTTOM = "bottom", _("Bottom")

    session = models.OneToOneField(Session, primary_key=True, related_name="picture", on_delete=models.CASCADE)
    large = models.BinaryField(_("large picture"))
    small = models.BinaryField(_("small picture"))
    width = models.PositiveIntegerField(_("width"))
    height = models.PositiveIntegerField(_("height"))
    small_width = models.PositiveIntegerField(_("small width"))
    small_height = models.PositiveIntegerField(_("small height"))
    focus = models.CharField(
        _("focus"), max_length=6, choices=Focus.choices, default=Focus.MIDDLE,
        help_text=_("Which part stays visible when the picture is cropped."),
    )
    description = models.CharField(
        _("description of the picture"), max_length=200, blank=True,
        help_text=_("For people who cannot see the picture. Leave empty if it only decorates."),
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("picture")
        verbose_name_plural = _("pictures")

    def __str__(self):
        return self.session.title

    @staticmethod
    def position_of(focus: str) -> str:
        """The CSS `object-position` that keeps the chosen part visible."""
        return {"top": "center top", "bottom": "center bottom"}.get(focus, "center")

    @property
    def object_position(self) -> str:
        return self.position_of(self.focus)


class SessionNote(models.Model):
    """A note an organiser emailed to the families of a session (Rulings 199-203, 251).

    Kept as the session's record and so a family gets the same text only once."""

    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="notes")
    text = models.TextField()  # normalised: "\n" line breaks, no space at either end
    include_waiting = models.BooleanField(default=False)
    recipients = models.PositiveIntegerField()  # the families it was sent to
    failed = models.PositiveIntegerField(default=0)  # of those, the sends that failed
    # The sign-ups it reached and those it did not, by id. While the emails go out, `reached`
    # holds every family the note is for, so a second request leaves them out; the outcome
    # replaces it when the sending ends. Notes from before these fields have both empty.
    reached = models.JSONField(default=list, blank=True)
    not_reached = models.JSONField(default=list, blank=True)
    sending = models.BooleanField(default=False)
    sent_at = models.DateTimeField(default=timezone.now)
    sent_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    sent_by_name = models.CharField(max_length=150, blank=True)  # kept when the user is deleted

    class Meta:
        # Named on the page that deletes a session (the only place the model shows).
        verbose_name = _("Note")
        verbose_name_plural = _("Notes sent")
        ordering = ["-sent_at", "-pk"]

    def __str__(self) -> str:
        return self.text.split("\n", 1)[0]
