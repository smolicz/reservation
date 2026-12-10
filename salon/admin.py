from datetime import date, datetime, time, timedelta

from django import forms
from django.contrib import admin, messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext, pgettext
from django.utils.translation import gettext_lazy as _

from salon import availability, loyalty, packages, reports, vouchers
from tenants.texts import text_field_names, texts_form
from salon import booking as rules
from salon.models import (
    WEEKDAYS, Absence, Booking, BookingItem, Bundle, BundleOption, BundlePart, Closure, Customer, Employee,
    GalleryImage, LoyaltyEntry, MemberService, OpeningHours, Package, PackagePass, PackageUse, Payment, PriceRule,
    PromoCode, Resource, Review, Service, ServiceCategory, ServiceOption, Voucher, VoucherUse, WaitlistEntry,
    WorkingHours,
)
from signups.models import Signup
from tenants import access
from tenants.admin_base import TenantScopedAdmin, TenantScopedInline

ERRORS = {
    rules.SLOT_TAKEN: _("The team member already has a booking or is absent at that time."),
    rules.TOO_LATE: _("Too late to change."),
    rules.CLOSED: _("Online booking is closed."),
    rules.BAD_PROMO: _("This promo code is not valid."),
    rules.BAD_VOUCHER: _("This gift voucher code is not valid or has no value left."),
    rules.BAD_PACKAGE: _("This package code is not valid, has no sessions left or is for other services."),
    rules.NOT_ALLOWED: _("This is not possible."),
    rules.TOO_MANY: _("Too many unconfirmed bookings."),
    rules.LIMIT: _("This is not possible."),
    rules.PAY_EXPIRED: _("Too late to change."),
    rules.TOO_OFTEN: _("Too late to change."),
}


class WeekdaysField(forms.MultipleChoiceField):
    """Weekdays stored as digits ("01234" = Monday to Friday), chosen with checkboxes."""

    widget = forms.CheckboxSelectMultiple

    def __init__(self, **kwargs):
        for key in ("max_length", "empty_value"):
            kwargs.pop(key, None)
        super().__init__(choices=[(str(n), label) for n, label in WEEKDAYS], **kwargs)

    def prepare_value(self, value):
        return list(value) if isinstance(value, str) else value

    def clean(self, value):
        return "".join(sorted(set(super().clean(value))))


class WeekdaysMixin:
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "weekdays":
            return WeekdaysField(label=db_field.verbose_name, help_text=db_field.help_text, initial=db_field.default)
        return super().formfield_for_dbfield(db_field, request, **kwargs)


class PriceRuleInline(WeekdaysMixin, TenantScopedInline, admin.TabularInline):
    model = PriceRule
    extra = 0
    fields = ["weekdays", "starts", "ends", "percent"]
    verbose_name_plural = _("prices at certain times (optional: for example less in quiet hours)")


class MemberServiceInline(TenantScopedInline, admin.TabularInline):
    model = MemberService
    extra = 0
    fields = ["employee", "option", "duration_minutes", "price"]
    verbose_name_plural = _("times or prices for team members (optional: for example a junior takes longer)")

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "option":
            # Only this service's own variants.
            service_id = str((request.resolver_match.kwargs or {}).get("object_id") or "")
            kwargs["queryset"] = (
                ServiceOption.objects.filter(service_id=int(service_id)) if service_id.isdigit()
                else ServiceOption.objects.none()
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(TenantScopedAdmin):
    form = texts_form(ServiceCategory, ["name", "description"])
    list_display = ["name", "position"]
    list_editable = ["position"]


class ServiceOptionInline(TenantScopedInline, admin.TabularInline):
    model = ServiceOption
    form = texts_form(ServiceOption, ["name"])
    extra = 0
    fields = ["name", "duration_minutes", "price", "standby_minutes", "position", *text_field_names(["name"])]
    verbose_name_plural = _("variants (optional: each with its own duration and price; customers choose one)")


@admin.register(Service)
class ServiceAdmin(WeekdaysMixin, TenantScopedAdmin):
    form = texts_form(Service, ["name", "description"])
    list_display = ["name", "category", "duration_minutes", "price", "price_is_from", "online_bookable", "is_active", "position"]
    list_editable = ["price", "online_bookable", "is_active", "position"]
    list_filter = ["category", "is_active", "online_bookable"]
    search_fields = ["name"]
    filter_horizontal = ["resources"]
    inlines = [ServiceOptionInline, PriceRuleInline, MemberServiceInline]


class BundleOptionInline(TenantScopedInline, admin.TabularInline):
    model = BundleOption
    form = texts_form(BundleOption, ["name"])
    extra = 1
    fields = ["name", "price", "position", *text_field_names(["name"])]
    show_change_link = True
    verbose_name_plural = _("options (save, then open each option to add its services)")


@admin.register(Bundle)
class BundleAdmin(TenantScopedAdmin):
    list_display = ["name", "category", "is_active", "position"]
    list_editable = ["is_active", "position"]
    form = texts_form(Bundle, ["name", "description"])
    fields = ["name", "category", "description", "is_active", "position", *text_field_names(["name", "description"])]
    inlines = [BundleOptionInline]


class BundlePartInline(TenantScopedInline, admin.TabularInline):
    model = BundlePart
    extra = 2
    fields = ["service", "service_option", "position"]


@admin.register(BundleOption)
class BundleOptionAdmin(TenantScopedAdmin):
    """Reached from a bundle; not listed on its own."""

    form = texts_form(BundleOption, ["name"])
    fields = ["bundle", "name", "price", "position", *text_field_names(["name"])]
    inlines = [BundlePartInline]

    def has_module_permission(self, request):
        return False


@admin.register(Resource)
class ResourceAdmin(TenantScopedAdmin):
    list_display = ["name", "kind", "capacity", "position"]
    list_editable = ["capacity", "position"]


class WorkingHoursInline(TenantScopedInline, admin.TabularInline):
    model = WorkingHours
    extra = 0


class AbsenceInline(TenantScopedInline, admin.TabularInline):
    model = Absence
    extra = 0


@admin.register(Employee)
class EmployeeAdmin(TenantScopedAdmin):
    list_display = ["name", "title", "is_active", "bookable_online", "position"]
    list_editable = ["position"]
    filter_horizontal = ["services"]
    inlines = [WorkingHoursInline, AbsenceInline]
    fields = ["name", "title", "bio", "photo", "email", "services", "is_active", "bookable_online", "color", "position"]

    def get_fields(self, request, obj=None):
        return self.fields

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "color":
            kwargs["widget"] = forms.TextInput(attrs={"type": "color"})
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(Absence)
class AbsenceAdmin(TenantScopedAdmin):
    roles = access.MANAGERS
    list_display = ["employee", "starts_at", "ends_at", "reason"]
    list_filter = ["employee"]


@admin.register(OpeningHours)
class OpeningHoursAdmin(TenantScopedAdmin):
    list_display = ["weekday", "opens", "closes"]


@admin.register(Closure)
class ClosureAdmin(TenantScopedAdmin):
    list_display = ["start_date", "end_date", "reason"]


@admin.register(GalleryImage)
class GalleryImageAdmin(TenantScopedAdmin):
    list_display = ["thumb", "caption", "position"]
    list_editable = ["caption", "position"]

    @admin.display(description=_("picture"))
    def thumb(self, obj):
        return format_html('<img src="{}" alt="" width="80">', obj.image.url) if obj.image else "–"


class BookingInline(TenantScopedInline, admin.TabularInline):
    model = Booking
    fields = ["link", "employee", "status", "total"]
    readonly_fields = fields
    extra = 0
    can_delete = False
    roles = access.EVERYONE

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return self._role(request) in self.roles

    @admin.display(description=_("booking"))
    def link(self, obj):
        url = reverse("admin:salon_booking_change", args=[obj.pk])
        return format_html('<a href="{}">{}</a>', url, timezone.localtime(obj.starts_at).strftime("%d.%m.%Y %H:%M"))


class LoyaltyEntryInline(TenantScopedInline, admin.TabularInline):
    model = LoyaltyEntry
    fields = ["created_at", "points", "kind", "booking", "note"]
    readonly_fields = fields
    extra = 0
    can_delete = False
    roles = access.EVERYONE

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return self._role(request) in self.roles and request.tenant.loyalty_enabled


class CustomerForm(forms.ModelForm):
    give_reward = forms.BooleanField(
        label=_("give the loyalty reward at the salon now"), required=False,
        help_text=_("Takes the points for one reward; give the money off at the counter."),
    )
    points_correction = forms.IntegerField(
        label=_("correct the points"), required=False, min_value=-100000, max_value=100000,
        help_text=_("Points to add (or take away with a minus sign)."),
    )
    correction_note = forms.CharField(label=_("reason for the correction"), required=False, max_length=200)

    class Meta:
        model = Customer
        fields = ["name", "email", "phone", "notes", "marketing_ok"]

    def clean(self):
        data = super().clean()
        if data.get("points_correction") and not (data.get("correction_note") or "").strip():
            self.add_error("correction_note", _("Please give a reason."))
        return data


@admin.register(Customer)
class CustomerAdmin(TenantScopedAdmin):
    roles = access.EVERYONE
    list_display = ["name", "email", "phone", "visits", "created_at"]
    search_fields = ["name", "email", "phone"]
    form = CustomerForm
    readonly_fields = ["loyalty_points"]
    inlines = [BookingInline, LoyaltyEntryInline]
    actions = ["export_csv", "anonymise"]

    def get_fields(self, request, obj=None):
        fields = ["name", "email", "phone", "notes", "marketing_ok"]
        if obj is None or not request.tenant.loyalty_enabled:
            return fields
        fields += ["loyalty_points", "give_reward"]
        if self._role(request) in access.MANAGERS:
            fields += ["points_correction", "correction_note"]  # what a visit earns is for managers to change
        return fields

    @admin.display(description=_("loyalty points"))
    def loyalty_points(self, obj):
        return loyalty.balance(obj)

    @admin.display(description=_("visits"))
    def visits(self, obj):
        return obj.bookings.filter(status=Booking.Status.COMPLETED).count()

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.bookings.exists():
            return False  # keep the booking history; remove the personal data instead
        return self._role(request) in access.MANAGERS

    @admin.action(description=_("Download as CSV"))
    def export_csv(self, request, queryset):
        return reports.customers_csv(queryset)

    def save_model(self, request, obj, form, change):
        # Details the team enters are trusted (texts may go to this phone for bookings the team makes).
        if not change or {"phone", "email", "name"} & set(form.changed_data):
            obj.verified_at = obj.verified_at or timezone.now()
        super().save_model(request, obj, form, change)
        if not change or not request.tenant.loyalty_enabled:
            return
        data = form.cleaned_data
        correction = data.get("points_correction")
        if correction and self._role(request) in access.MANAGERS:
            loyalty.adjust(obj, correction, data.get("correction_note", "").strip())
        if data.get("give_reward") and not loyalty.redeem_at_counter(obj):
            messages.error(request, gettext("Not enough loyalty points for a reward."))

    @admin.action(description=_("Delete personal data (keeps anonymous booking history)"), permissions=["change"])
    def anonymise(self, request, queryset):
        if self._role(request) not in access.MANAGERS:
            raise Http404
        # Take the ids first: the selection may come from a search on the very fields wiped here.
        ids = list(queryset.values_list("pk", flat=True))
        emails = [e for e in Customer.objects.filter(pk__in=ids, tenant=request.tenant).values_list("email", flat=True) if e]
        with transaction.atomic():
            # A new login_at also makes any sign-in link sent earlier useless.
            count = Customer.objects.filter(pk__in=ids, tenant=request.tenant).update(
                name="–", email="", phone="", notes="", marketing_ok=False, login_at=timezone.now(),
            )
            Booking.objects.filter(customer_id__in=ids, tenant=request.tenant).update(
                note="", staff_note="", contact_name="", contact_phone="", wants_news=False,
            )
            Review.objects.filter(booking__customer_id__in=ids, tenant=request.tenant).update(author="–", comment="")
            for email in emails:
                Voucher.objects.filter(tenant=request.tenant, buyer_email__iexact=email).update(
                    buyer_name="", buyer_email="", message="",
                )
                PackagePass.objects.filter(tenant=request.tenant, buyer_email__iexact=email).update(
                    buyer_name="", buyer_email="",
                )
                Signup.objects.filter(session__tenant=request.tenant, email__iexact=email).update(name="–", email="")
                WaitlistEntry.objects.filter(tenant=request.tenant, email__iexact=email).delete()
            LoyaltyEntry.objects.filter(customer_id__in=ids, tenant=request.tenant).delete()
        messages.success(request, gettext("%(count)d customers anonymised.") % {"count": count})


class BookingItemInline(TenantScopedInline, admin.TabularInline):
    model = BookingItem
    fields = ["name", "duration_minutes", "price", "employee"]
    readonly_fields = fields
    extra = 0
    can_delete = False
    roles = access.EVERYONE

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return self._role(request) in self.roles


class NewBookingForm(forms.Form):
    customer = forms.ModelChoiceField(label=_("existing customer"), queryset=Customer.objects.none(), required=False)
    name = forms.CharField(label=_("or new customer: name"), max_length=200, required=False)
    email = forms.EmailField(label=_("email"), required=False)
    phone = forms.CharField(label=_("phone"), max_length=40, required=False)
    services = forms.MultipleChoiceField(label=_("services"), widget=forms.SelectMultiple(attrs={"size": 10}))
    employee = forms.ModelChoiceField(label=_("team member"), queryset=Employee.objects.none())
    day = forms.DateField(label=_("day"), widget=forms.DateInput(attrs={"type": "date"}))
    start = forms.TimeField(label=_("time"), widget=forms.TimeInput(attrs={"type": "time"}))
    note = forms.CharField(label=_("internal note"), required=False, widget=forms.Textarea(attrs={"rows": 2}))
    voucher_code = forms.CharField(label=_("gift voucher code"), max_length=24, required=False)
    package_code = forms.CharField(label=_("package code"), max_length=24, required=False)
    promo_code = forms.CharField(label=_("promo code"), max_length=40, required=False)

    def __init__(self, tenant, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        self.fields["customer"].queryset = Customer.objects.filter(tenant=tenant)
        self._choices = {}
        found = {}
        for service in Service.objects.filter(tenant=tenant, is_active=True).prefetch_related("options"):
            found[service.pk] = service
            options = list(service.options.all())
            for choice in [service.with_option(o) for o in options] or [service]:
                self._choices[choice.choice_key] = [choice]
        labels = {key: f"{c[0].name} ({c[0].duration_minutes} min)" for key, c in self._choices.items()}
        for option in availability.bundle_options(tenant):
            parts = availability.bundle_choices(option, found)
            if parts:
                self._choices[option.choice_key] = parts
                labels[option.choice_key] = f"{option} ({availability.total_minutes(parts)[0]} min)"
        self.fields["services"].choices = list(labels.items())
        self.fields["employee"].queryset = Employee.objects.filter(tenant=tenant, is_active=True)

    def clean_services(self):
        return [choice for key in self.cleaned_data["services"] for choice in self._choices[key]]

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("customer") and not cleaned.get("name"):
            raise forms.ValidationError(_("Choose a customer or enter a name."))
        if cleaned.get("services") and len(cleaned["services"]) > rules.MAX_SERVICES:
            raise forms.ValidationError(_("Too many services for one booking."))
        return cleaned

    def start_at(self) -> datetime:
        return datetime.combine(self.cleaned_data["day"], self.cleaned_data["start"], tzinfo=self.tenant.zone)


class BookingChangeForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["employee", "starts_at", "status", "payment", "staff_note"]

    def clean(self):
        cleaned = super().clean()
        booking = self.instance
        start, employee = cleaned.get("starts_at"), cleaned.get("employee")
        if start and employee and ({"starts_at", "employee"} & set(self.changed_data)):
            if booking.status not in (Booking.Status.PENDING, Booking.Status.CONFIRMED):
                raise forms.ValidationError(ERRORS[rules.NOT_ALLOWED])
            if booking.split:
                # Each service has its own team member: only the time moves, with the same team members.
                if "employee" in self.changed_data:
                    raise forms.ValidationError(
                        _("Each service of this booking has its own team member. Only the time can be changed here.")
                    )
                parts = list(zip([i.employee for i in booking.items.all()], availability.booked_choices(booking)))
                if availability.turns_conflict(
                    booking.tenant, availability.turns_at(start, parts), exclude_booking=booking,
                    services=[p[1] for p in parts],
                ):
                    raise forms.ValidationError(ERRORS[rules.SLOT_TAKEN])
                return cleaned
            form = availability.booking_shape(booking)
            if availability.conflicts(booking.tenant, employee, start, form, exclude_booking=booking):
                raise forms.ValidationError(ERRORS[rules.SLOT_TAKEN])
        return cleaned


@admin.register(Booking)
class BookingAdmin(TenantScopedAdmin):
    roles = access.EVERYONE
    list_display = ["starts_at", "customer", "services", "employee", "status", "price", "payment", "source"]
    list_filter = ["status", "employee", "source", "payment"]
    search_fields = ["customer__name", "customer__email", "customer__phone"]
    date_hierarchy = "starts_at"
    form = BookingChangeForm
    readonly_fields = [
        "customer", "contact_name", "contact_phone", "ends_at", "price_details", "note", "source", "created_at",
        "confirmed_at", "cancelled_at", "customer_link", "card", "also_with",
    ]
    fieldsets = [
        (None, {"fields": [
            "customer", "contact_name", "contact_phone", "employee", "also_with", "starts_at", "ends_at", "status",
        ]}),
        (_("Price"), {"fields": ["price_details", "payment", "card"]}),
        (_("Notes"), {"fields": ["note", "staff_note"]}),
        (_("History"), {"fields": ["source", "created_at", "confirmed_at", "cancelled_at", "customer_link"]}),
    ]
    inlines = [BookingItemInline]
    actions = ["mark_completed", "mark_no_show", "cancel_bookings", "cancel_for_customer", "charge_fee", "export_csv"]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("customer", "employee").prefetch_related("items", "helpers")

    def has_delete_permission(self, request, obj=None):
        return False  # bookings are cancelled, never deleted

    @admin.display(description=_("also with"))
    def also_with(self, obj):
        return ", ".join(str(m) for m in obj.helpers.all()) or "–"

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        if self._role(request) not in access.MANAGERS:
            actions.pop("charge_fee", None)
        return actions

    @admin.display(description=_("services"))
    def services(self, obj):
        return obj.service_names()

    @admin.display(description=_("price"))
    def price(self, obj):
        return f"{obj.amount_due:.2f}"

    @admin.display(description=_("price"))
    def price_details(self, obj):
        parts = [f"{obj.total:.2f}"]
        if obj.discount:
            parts.append(f"− {obj.discount:.2f} ({obj.promo})")
        if obj.package_amount:
            parts.append(f"− {obj.package_amount:.2f} " + gettext("package"))
        if obj.loyalty_amount:
            parts.append(f"− {obj.loyalty_amount:.2f} " + gettext("loyalty points"))
        if obj.voucher_amount:
            parts.append(f"− {obj.voucher_amount:.2f} " + gettext("gift voucher"))
        parts.append(f"= {obj.amount_due:.2f} {obj.tenant.currency}")
        return " ".join(parts)

    @admin.display(description=_("card"))
    def card(self, obj):
        saved = rules.saved_card(obj)
        parts = []
        if saved is not None:
            parts.append(gettext("saved on %(date)s") % {"date": timezone.localtime(saved.saved_at).strftime("%d.%m.%Y")})
        for fee in obj.payments.filter(is_fee=True):
            parts.append(f"{fee.description()}: {fee.currency} {fee.amount:.2f} ({fee.get_status_display()})")
        return " · ".join(parts) or "–"

    @admin.display(description=_("customer's page"))
    def customer_link(self, obj):
        url = reverse("salon:booking", args=[obj.token])
        return format_html('<a href="{}" rel="noopener">{}</a>', url, pgettext("link", "open"))

    def get_urls(self):
        return [
            path("new/", self.admin_site.admin_view(self.new_booking_view), name="salon_booking_new"),
            path("calendar/", self.admin_site.admin_view(self.calendar_view), name="salon_booking_calendar"),
            path("reports/", self.admin_site.admin_view(self.reports_view), name="salon_booking_reports"),
        ] + super().get_urls()

    def add_view(self, request, form_url="", extra_context=None):
        return redirect("admin:salon_booking_new")

    def save_model(self, request, obj, form, change):
        if not change:
            raise Http404
        original = Booking.objects.get(pk=obj.pk)
        moved = {"starts_at", "employee"} & set(form.changed_data)
        new_status = obj.status
        # Decided on the booking as it was, before any move in the same save.
        may_cancel = self._may_cancel(request, original)
        # Status changes go through the rules, so emails and gift vouchers follow.
        obj.status = original.status
        updates = {"staff_note": obj.staff_note}
        if self._role(request) in access.MANAGERS:
            updates["payment"] = obj.payment
        with transaction.atomic():
            Booking.objects.filter(pk=obj.pk).update(**updates)
        if moved and original.status in (Booking.Status.PENDING, Booking.Status.CONFIRMED):
            if not may_cancel:
                # Moving what has begun to a later day and then cancelling it would undo a visit.
                messages.error(request, ERRORS[rules.NOT_ALLOWED])
            else:
                try:
                    rules.reschedule_booking(original, obj.starts_at, employee=obj.employee, by_salon=True)
                except rules.BookingError as exc:
                    messages.error(request, ERRORS[exc.code])
        if new_status != original.status:
            self._set_status(request, Booking.objects.get(pk=obj.pk), new_status, may_cancel=may_cancel)
        obj.refresh_from_db()

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if self._role(request) not in access.MANAGERS:
            fields.append("payment")  # what was paid is for managers to record
        return fields

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if self._role(request) in access.MANAGERS:
            return fieldsets
        # The customer's page acts for the customer (cancel, move, review): not for every team member.
        return [(name, {**opts, "fields": [f for f in opts["fields"] if f != "customer_link"]}) for name, opts in fieldsets]

    def _may_cancel(self, request, booking) -> bool:
        """Cancelling gives gift voucher value back, so only managers may cancel what has begun."""
        return booking.starts_at > timezone.now() or self._role(request) in access.MANAGERS

    def _set_status(self, request, booking, status, may_cancel=None):
        if may_cancel is None:
            may_cancel = self._may_cancel(request, booking)
        try:
            if status == Booking.Status.CANCELLED:
                if not may_cancel:
                    raise rules.BookingError(rules.NOT_ALLOWED)
                rules.cancel_booking(booking, by_salon=True)
            elif status == Booking.Status.CONFIRMED and booking.status == Booking.Status.PENDING:
                rules.confirm_by_salon(booking)
            elif status in (Booking.Status.COMPLETED, Booking.Status.NO_SHOW) and booking.status in self.VISIT_STATES:
                rules.set_visit_status(booking, status)
            else:
                raise rules.BookingError(rules.NOT_ALLOWED)
        except rules.BookingError as exc:
            messages.error(request, ERRORS[exc.code])

    VISIT_STATES = [Booking.Status.CONFIRMED, Booking.Status.COMPLETED, Booking.Status.NO_SHOW]

    @admin.action(description=_("Mark as visited"))
    def mark_completed(self, request, queryset):
        for booking in queryset.filter(status__in=self.VISIT_STATES).select_related("tenant", "customer"):
            rules.set_visit_status(booking, Booking.Status.COMPLETED)

    @admin.action(description=_("Mark as did not turn up"))
    def mark_no_show(self, request, queryset):
        for booking in queryset.filter(status__in=self.VISIT_STATES).select_related("tenant", "customer"):
            rules.set_visit_status(booking, Booking.Status.NO_SHOW)

    @admin.action(description=_("Cancel and tell the customers"))
    def cancel_bookings(self, request, queryset):
        skipped = 0
        for booking in queryset:
            if not self._may_cancel(request, booking):
                skipped += 1
                continue
            try:
                rules.cancel_booking(booking, by_salon=True)
            except rules.BookingError:
                skipped += 1
        if skipped:
            messages.error(request, ERRORS[rules.NOT_ALLOWED])
        else:
            messages.success(request, gettext("The selected bookings were cancelled."))

    @admin.action(description=_("Cancel at the customer's request (counts as their cancellation)"))
    def cancel_for_customer(self, request, queryset):
        skipped = 0
        for booking in queryset:
            if not self._may_cancel(request, booking):
                skipped += 1
                continue
            try:
                rules.cancel_booking(booking, by_salon=True, asked_by_customer=True)
            except rules.BookingError:
                skipped += 1
        if skipped:
            messages.error(request, ERRORS[rules.NOT_ALLOWED])
        else:
            messages.success(request, gettext("The selected bookings were cancelled."))

    @admin.action(description=_("Charge the fee for a missed appointment or late cancellation to the saved card"))
    def charge_fee(self, request, queryset):
        if self._role(request) not in access.MANAGERS:
            raise Http404  # taking money is for managers
        results = {}
        for booking in queryset.select_related("tenant"):
            outcome = rules.charge_fee(booking)
            results[outcome] = results.get(outcome, 0) + 1
        if results.get("charged"):
            messages.success(request, gettext("%(count)d fees charged.") % {"count": results["charged"]})
        if results.get("declined"):
            messages.error(request, gettext("%(count)d cards were declined.") % {"count": results["declined"]})
        if results.get("already"):
            messages.warning(request, gettext("%(count)d already charged.") % {"count": results["already"]})
        if results.get("none"):
            messages.warning(request, gettext(
                "%(count)d without a fee: no saved card, not a missed appointment or late cancellation, or no fee set."
            ) % {"count": results["none"]})

    @admin.action(description=_("Download as CSV"))
    def export_csv(self, request, queryset):
        return reports.bookings_csv(queryset)

    # --- extra pages ---

    def _tenant_or_404(self, request):
        if request.tenant is None or access.role(request) is None:
            raise Http404
        return request.tenant

    def new_booking_view(self, request):
        tenant = self._tenant_or_404(request)
        initial = {}
        if request.GET.get("employee", "").isdigit():
            initial["employee"] = request.GET["employee"]
        try:
            if request.GET.get("start"):
                when = datetime.fromisoformat(request.GET["start"]).replace(tzinfo=tenant.zone)
                initial.update(day=when.date(), start=when.time())
        except ValueError:
            pass
        form = NewBookingForm(tenant, request.POST or None, initial=initial)
        if request.method == "POST" and form.is_valid():
            data = form.cleaned_data
            details = None
            if not data["customer"]:
                details = rules.CustomerDetails(data["name"], data["email"], data["phone"])
            elif data["phone"]:
                # A phone for this booking only (the customer's record stays as it is).
                details = rules.CustomerDetails(data["customer"].name, data["customer"].email, data["phone"])
            try:
                booking = rules.create_booking(
                    tenant, data["services"], form.start_at(), employee=data["employee"],
                    details=details, customer=data["customer"], by_staff=True,
                    promo_code=data["promo_code"], voucher_code=data["voucher_code"], package_code=data["package_code"],
                )
            except rules.BookingError as exc:
                form.add_error(None, ERRORS[exc.code])
            else:
                if data["note"]:
                    Booking.objects.filter(pk=booking.pk).update(staff_note=data["note"])
                messages.success(request, gettext("The booking was saved."))
                return redirect("admin:salon_booking_calendar")
        context = {
            **self.admin_site.each_context(request),
            "title": gettext("New booking"),
            "form": form,
            "opts": self.model._meta,
        }
        return render(request, "admin/salon/new_booking.html", context)

    def calendar_view(self, request):
        tenant = self._tenant_or_404(request)
        try:
            day = date.fromisoformat(request.GET.get("date", ""))
        except ValueError:
            day = timezone.localdate()
        if not date(2000, 1, 1) <= day <= date(2100, 12, 31):
            day = timezone.localdate()
        team = list(Employee.objects.filter(tenant=tenant, is_active=True))
        windows = availability.opening_windows(tenant, day)
        zone = tenant.zone
        first = min((w[0] for w in windows), default=datetime.combine(day, time(8, 0), tzinfo=zone))
        last = max((w[1] for w in windows), default=datetime.combine(day, time(19, 0), tzinfo=zone))
        day_start = datetime.combine(day, time(0, 0), tzinfo=zone)
        bookings = Booking.objects.filter(
            tenant=tenant, starts_at__lt=day_start + timedelta(days=1), ends_at__gt=day_start,
        ).exclude(status=Booking.Status.CANCELLED).select_related("customer", "employee").prefetch_related(
            "items__employee", "helpers",
        )
        first = min([first] + [b.starts_at for b in bookings])
        last = max([last] + [b.ends_at for b in bookings])
        first = first.replace(minute=0)
        minutes = int((last - first).total_seconds() // 60) + 60
        scale = 1.2  # pixels per minute
        columns = []
        for member in team:
            items = []
            for b in bookings:
                if b.split:  # team members take turns: each sees their own turns
                    for employee, start, end, names in b.turns():
                        if employee is not None and employee.pk == member.pk:
                            items.append({
                                "booking": b, "start": start, "end": end, "names": names,
                                "top": int((start - first).total_seconds() / 60 * scale),
                                "height": int(max((end - start).total_seconds() / 60 * scale, 18)),
                            })
                    continue
                helping = any(h.pk == member.pk for h in b.helpers.all())
                if b.employee_id != member.pk and not helping:
                    continue
                top = (b.starts_at - first).total_seconds() / 60 * scale
                height = max((b.ends_at - b.starts_at).total_seconds() / 60 * scale, 18)
                items.append({
                    "booking": b, "start": b.starts_at, "end": b.ends_at, "top": int(top), "height": int(height),
                    "helping": helping,
                })
            absences = Absence.objects.filter(employee=member, starts_at__lt=last, ends_at__gt=first)
            for a in absences:
                start, end = max(a.starts_at, first), min(a.ends_at, last)
                items.append({"absence": a, "top": int((start - first).total_seconds() / 60 * scale),
                              "height": int((end - start).total_seconds() / 60 * scale)})
            columns.append({"employee": member, "items": items})
        hours = []
        t = first
        while t <= last:
            hours.append({"label": timezone.localtime(t, zone).strftime("%H:%M"),
                          "top": int((t - first).total_seconds() / 60 * scale),
                          "iso": timezone.localtime(t, zone).strftime("%Y-%m-%dT%H:%M")})
            t += timedelta(hours=1)
        context = {
            **self.admin_site.each_context(request),
            "title": gettext("Calendar"),
            "day": day,
            "prev": day - timedelta(days=1),
            "next": day + timedelta(days=1),
            "columns": columns,
            "hours": hours,
            "height": int(minutes * scale),
            "closed": availability.is_closed(tenant, day),
            "opts": self.model._meta,
        }
        return render(request, "admin/salon/calendar.html", context)

    def reports_view(self, request):
        tenant = self._tenant_or_404(request)
        if access.role(request) not in access.MANAGERS:
            raise Http404
        try:
            year = int(request.GET.get("year", timezone.localdate().year))
        except ValueError:
            year = timezone.localdate().year
        year = min(max(year, 2000), 2100)
        context = {
            **self.admin_site.each_context(request),
            "title": gettext("Reports"),
            "year": year,
            "report": reports.yearly(tenant, year),
            "opts": self.model._meta,
        }
        return render(request, "admin/salon/reports.html", context)


@admin.register(Review)
class ReviewAdmin(TenantScopedAdmin):
    list_display = ["created_at", "author", "rating", "employee", "short_comment", "is_published", "is_pinned", "has_reply"]
    list_filter = ["rating", "is_published", "is_pinned", "employee"]
    readonly_fields = [
        "author", "rating", "rating_staff", "rating_ambience", "would_return", "employee", "comment", "created_at",
        "booking_link",
    ]
    fields = readonly_fields + ["is_published", "is_pinned", "reply"]

    def has_add_permission(self, request):
        return False  # reviews come from customers after a visit

    @admin.display(description=_("comment"))
    def short_comment(self, obj):
        return (obj.comment[:80] + "…") if len(obj.comment) > 80 else obj.comment

    @admin.display(description=_("replied"), boolean=True)
    def has_reply(self, obj):
        return bool(obj.reply)

    @admin.display(description=_("booking"))
    def booking_link(self, obj):
        url = reverse("admin:salon_booking_change", args=[obj.booking_id])
        return format_html('<a href="{}">{}</a>', url, obj.booking)

    def save_model(self, request, obj, form, change):
        if "reply" in form.changed_data:
            obj.replied_at = timezone.now() if obj.reply else None
        super().save_model(request, obj, form, change)


class VoucherUseInline(TenantScopedInline, admin.TabularInline):
    model = VoucherUse
    fields = ["created_at", "amount", "booking", "note"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class VoucherForm(forms.ModelForm):
    redeem = forms.DecimalField(
        label=_("redeem at the salon now"), required=False, min_value=0, decimal_places=2,
        help_text=_("Amount paid with this voucher at the counter."),
    )

    class Meta:
        model = Voucher
        fields = ["amount", "design", "recipient_name", "buyer_name", "buyer_email", "message", "valid_until", "status"]

    def clean_redeem(self):
        value = self.cleaned_data.get("redeem")
        if value and (self.instance.pk is None or value > self.instance.balance):
            raise forms.ValidationError(_("More than the remaining value."))
        if value and self.instance.status != Voucher.Status.ACTIVE:
            raise forms.ValidationError(_("The voucher is not valid."))
        return value

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if self.instance.pk and amount != self.instance.amount and self.instance.status != Voucher.Status.PENDING:
            raise forms.ValidationError(_("The value of a paid voucher cannot change."))
        return amount


@admin.register(Voucher)
class VoucherAdmin(TenantScopedAdmin):
    roles = access.MANAGERS
    readonly_roles = frozenset({access.STAFF})
    list_display = ["code", "amount", "balance", "status", "recipient_name", "buyer_name", "valid_until", "created_at"]
    list_filter = ["status"]
    search_fields = ["code", "buyer_name", "buyer_email", "recipient_name"]
    form = VoucherForm
    readonly_fields = ["code", "balance", "paid_at"]
    inlines = [VoucherUseInline]
    actions = ["mark_paid"]

    def get_fields(self, request, obj=None):
        fields = ["amount", "design", "recipient_name", "buyer_name", "buyer_email", "message", "valid_until", "status"]
        if obj is not None:
            return ["code", "balance", "paid_at"] + fields + ["redeem"]
        return fields

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        if request.tenant is not None:
            initial.setdefault(
                "valid_until", timezone.localdate() + timedelta(days=request.tenant.voucher_valid_days)
            )
            initial.setdefault("status", Voucher.Status.ACTIVE)
        return initial

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            if not change:
                obj.tenant = request.tenant
                if obj.status == Voucher.Status.ACTIVE:
                    obj.balance, obj.paid_at = obj.amount, timezone.now()
                obj.save()
                return
            locked = Voucher.objects.select_for_update().get(pk=obj.pk)
            if obj.status == Voucher.Status.ACTIVE and locked.status == Voucher.Status.PENDING:
                obj.balance, obj.paid_at = obj.amount, timezone.now()
            else:
                obj.balance = locked.balance
            redeem = form.cleaned_data.get("redeem")
            if redeem:
                if redeem > obj.balance:
                    messages.error(request, gettext("More than the remaining value."))
                    redeem = None
                else:
                    obj.balance -= redeem
            obj.save()
            if redeem:
                VoucherUse.objects.create(voucher=obj, amount=redeem, note=gettext("at the salon"))

    @admin.action(description=_("Mark as paid and send the code"), permissions=["change"])
    def mark_paid(self, request, queryset):
        count = sum(vouchers.activate(v) for v in queryset.filter(status=Voucher.Status.PENDING))
        messages.success(request, gettext("%(count)d vouchers activated.") % {"count": count})


@admin.register(Package)
class PackageAdmin(TenantScopedAdmin):
    roles = access.MANAGERS
    readonly_roles = frozenset({access.STAFF})
    list_display = ["name", "service", "option", "sessions", "price", "valid_months", "sold_online", "is_active", "position"]
    list_editable = ["sold_online", "is_active", "position"]
    form = texts_form(Package, ["name", "description"])
    fields = [
        "name", "description", "service", "option", "sessions", "price", "valid_months", "sold_online", "is_active",
        "position", *text_field_names(["name", "description"]),
    ]

    def has_delete_permission(self, request, obj=None):
        return False  # sold packages refer to it; switch "offered" off instead


class PackageUseInline(TenantScopedInline, admin.TabularInline):
    model = PackageUse
    fields = ["created_at", "sessions", "booking", "note"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class PackagePassForm(forms.ModelForm):
    use_now = forms.IntegerField(
        label=_("use sessions at the salon now"), required=False, min_value=1, max_value=50,
        help_text=_("Sessions used at the counter, for visits not booked with the code."),
    )

    class Meta:
        model = PackagePass
        fields = ["package", "buyer_name", "buyer_email", "valid_until", "status"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Read-only roles get the form without these fields.
        if self.instance.pk and "package" in self.fields:
            self.fields["package"].disabled = True
        if "valid_until" in self.fields:
            self.fields["valid_until"].required = False

    def clean_use_now(self):
        value = self.cleaned_data.get("use_now")
        if value and (self.instance.pk is None or self.instance.status != PackagePass.Status.ACTIVE):
            raise forms.ValidationError(_("The package is not valid."))
        if value and value > self.instance.remaining:
            raise forms.ValidationError(_("More sessions than are left."))
        return value


@admin.register(PackagePass)
class PackagePassAdmin(TenantScopedAdmin):
    roles = access.MANAGERS
    readonly_roles = frozenset({access.STAFF})
    list_display = ["code", "package", "remaining", "sessions", "status", "buyer_name", "valid_until", "created_at"]
    list_filter = ["status", "package"]
    search_fields = ["code", "buyer_name", "buyer_email"]
    form = PackagePassForm
    inlines = [PackageUseInline]
    actions = ["mark_paid"]

    def get_fields(self, request, obj=None):
        if obj is None:
            return ["package", "buyer_name", "buyer_email", "status"]
        return ["code", "package", "sessions", "remaining", "price", "paid_at", "buyer_name", "buyer_email",
                "valid_until", "status", "use_now"]

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        return fields + (["code", "sessions", "remaining", "price", "paid_at"] if obj is not None else [])

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial.setdefault("status", PackagePass.Status.ACTIVE)
        return initial

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            if not change:
                now = timezone.now()
                obj.tenant = request.tenant
                obj.sessions, obj.price = obj.package.sessions, obj.package.price
                obj.valid_until = packages.valid_until_for(obj.package, now)
                obj.buyer_email = obj.buyer_email.strip().lower()
                if obj.status == PackagePass.Status.ACTIVE:
                    obj.remaining, obj.paid_at = obj.sessions, now
                obj.save()
                return
            locked = PackagePass.objects.select_for_update().get(pk=obj.pk)
            obj.remaining, obj.paid_at, obj.sessions, obj.price = locked.remaining, locked.paid_at, locked.sessions, locked.price
            if obj.valid_until is None:
                obj.valid_until = locked.valid_until
            if obj.status == PackagePass.Status.ACTIVE and locked.status == PackagePass.Status.PENDING:
                obj.remaining, obj.paid_at = obj.sessions, timezone.now()
            use_now = form.cleaned_data.get("use_now")
            if use_now:
                if use_now > obj.remaining or obj.status != PackagePass.Status.ACTIVE:
                    messages.error(request, gettext("More sessions than are left."))
                    use_now = None
                else:
                    obj.remaining -= use_now
            obj.save()
            if use_now:
                PackageUse.objects.create(package_pass=obj, sessions=use_now, note=gettext("at the salon"))

    @admin.action(description=_("Mark as paid and send the code"), permissions=["change"])
    def mark_paid(self, request, queryset):
        count = sum(packages.activate(p) for p in queryset.filter(status=PackagePass.Status.PENDING))
        messages.success(request, gettext("%(count)d packages activated.") % {"count": count})


@admin.register(PromoCode)
class PromoCodeAdmin(TenantScopedAdmin):
    list_display = ["code", "description", "percent_off", "amount_off", "valid_from", "valid_until", "uses", "max_uses", "is_active"]
    list_filter = ["is_active"]


@admin.register(Payment)
class PaymentAdmin(TenantScopedAdmin):
    list_display = ["created_at", "amount", "currency", "status", "is_fee", "booking", "voucher", "package_pass"]
    list_filter = ["status", "is_fee"]
    readonly_fields = [
        "amount", "currency", "status", "is_fee", "booking", "voucher", "package_pass", "provider_ref", "created_at",
        "paid_at",
    ]
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(TenantScopedAdmin):
    """People waiting for a time on a fully booked day. They add themselves on the booking page."""

    roles = access.MANAGERS
    readonly_roles = frozenset({access.STAFF})
    list_display = ["day", "service_names", "employee", "name", "email", "phone", "confirmed", "notified_at"]
    list_filter = ["day", "employee"]
    search_fields = ["name", "email", "phone"]
    fields = ["day", "service_names", "employee", "name", "email", "phone", "created_at", "confirmed_at", "notified_at"]
    readonly_fields = fields

    @admin.display(boolean=True, description=_("email confirmed"))
    def confirmed(self, obj):
        return obj.confirmed_at is not None

    def has_add_permission(self, request, *args):
        return False

    def has_change_permission(self, request, obj=None):
        return False


from salon import admin_till  # noqa: E402,F401  (registers the till's pages)
