from django import forms
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group
from django.db import models, transaction
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from tenants import access
from tenants.models import Domain, Membership, Tenant
from tenants.texts import text_field_names, texts_form

User = get_user_model()

TRANSLATED = ["tagline", "description", "important_info"]
PROFILE_FIELDSETS = [
    (_("Profile"), {"fields": [
        "name", "category", "tagline", "description", "logo", "cover", "color",
    ]}),
    (_("Address and contact"), {"fields": [
        "street", "postal_code", "city", "country", "latitude", "longitude",
        "phone", "email", "notify_email", "whatsapp", "website", "instagram", "facebook", "tiktok",
    ]}),
    (_("Good to know"), {"fields": ["important_info", "languages", "amenities", "payment_info"]}),
    (_("Online booking"), {"fields": [
        "booking_enabled", "show_prices", "currency", "time_zone", "language", "slot_minutes",
        "flexible_slots", "gap_filter", "consider_standby", "min_notice_minutes", "max_advance_days", "hold_minutes", "cancel_hours", "cancellation_policy",
        "offer_online_payment", "require_prepayment", "reminder_hours", "ask_for_reviews", "review_approval",
        "waitlist_enabled",
    ]}),
    (_("Missed appointments"), {"fields": ["card_guarantee", "no_show_fee_percent", "late_cancel_fee_percent"]}),
    (_("Loyalty points"), {"fields": [
        "loyalty_enabled", "loyalty_points_per_chf", "loyalty_reward_points", "loyalty_reward_amount",
    ]}),
    (_("Gift vouchers"), {"fields": ["vouchers_enabled", "voucher_valid_days", "voucher_amounts"]}),
    (_("Legal pages"), {"fields": ["imprint", "privacy_policy", "terms"]}),
    (_("In other languages"), {
        "fields": text_field_names(TRANSLATED),
        "description": _("Your texts in the other languages of the page. Where one is empty, the main text is shown."),
        "classes": ["collapse"],
    }),
]
PLATFORM_ONLY_FIELDS = ["slug", "is_active", "payment_account"]


class SuperuserOnlyMixin:
    def has_module_permission(self, request):
        return access.role(request) == access.SUPERUSER

    has_view_permission = has_add_permission = has_change_permission = has_delete_permission = (
        lambda self, request, obj=None: access.role(request) == access.SUPERUSER
    )


class DomainInline(admin.TabularInline):
    model = Domain
    extra = 0


class PlatformMembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    raw_id_fields = ["user"]


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    """Superusers manage every tenant; owners and managers edit their own profile."""

    form = texts_form(Tenant, TRANSLATED)

    list_display = ["name", "slug", "city", "is_active", "address"]
    search_fields = ["name", "slug", "city"]
    formfield_overrides = {models.URLField: {"assume_scheme": "https"}}  # links must be https anyway
    list_filter = ["is_active"]

    def _is_superuser(self, request):
        return access.role(request) == access.SUPERUSER

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if self._is_superuser(request) and (request.tenant is None or settings.TENANCY_MODE != "multi"):
            return qs
        if request.tenant is None:
            return qs.none()
        return qs.filter(pk=request.tenant.pk)

    def get_fieldsets(self, request, obj=None):
        if self._is_superuser(request):
            return [(_("Platform"), {"fields": PLATFORM_ONLY_FIELDS})] + PROFILE_FIELDSETS
        return PROFILE_FIELDSETS

    def get_inlines(self, request, obj):
        if self._is_superuser(request):
            return [DomainInline, PlatformMembershipInline] if settings.TENANCY_MODE == "multi" else [
                PlatformMembershipInline
            ]
        return []

    def has_module_permission(self, request):
        return access.role(request) in access.MANAGERS

    def has_view_permission(self, request, obj=None):
        return access.role(request) in access.MANAGERS

    def has_change_permission(self, request, obj=None):
        return access.role(request) in access.MANAGERS

    def has_add_permission(self, request):
        return self._is_superuser(request) and settings.TENANCY_MODE == "multi"

    def has_delete_permission(self, request, obj=None):
        return self._is_superuser(request) and settings.TENANCY_MODE == "multi"

    @admin.display(description=_("address"))
    def address(self, obj):
        url = obj.base_url + "/"
        return format_html('<a href="{}" rel="noopener">{}</a>', url, url)


class NewMemberForm(forms.ModelForm):
    username = forms.CharField(label=_("user name"), max_length=150)
    email = forms.EmailField(label=_("email"), required=False)
    password = forms.CharField(label=_("password"), widget=forms.PasswordInput, strip=False)

    class Meta:
        model = Membership
        fields = ["role"]

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(_("This user name is taken. Choose another one."))
        return username

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        if password:
            candidate = User(username=cleaned.get("username", ""), email=cleaned.get("email", ""))
            try:
                password_validation.validate_password(password, candidate)
            except forms.ValidationError as exc:
                self.add_error("password", exc)
        return cleaned


class ChangeMemberForm(forms.ModelForm):
    new_password = forms.CharField(
        label=_("new password"), widget=forms.PasswordInput, strip=False, required=False,
        help_text=_("Leave empty to keep the current password."),
    )

    class Meta:
        model = Membership
        fields = ["role"]

    def clean_new_password(self):
        password = self.cleaned_data["new_password"]
        if password:
            password_validation.validate_password(password, self.instance.user)
        return password


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    """Owners give their team access to the back office of their own salon."""

    list_display = ["user", "role", "tenant"]

    def _platform(self, request):
        return access.role(request) == access.SUPERUSER and (
            request.tenant is None or settings.TENANCY_MODE != "multi"
        )

    def get_queryset(self, request):
        qs = super().get_queryset(request).select_related("user", "tenant")
        if self._platform(request):
            return qs
        if request.tenant is None:
            return qs.none()
        return qs.filter(tenant=request.tenant)

    def get_list_display(self, request):
        return self.list_display if self._platform(request) else ["user", "role"]

    def get_form(self, request, obj=None, change=False, **kwargs):
        if self._platform(request):
            kwargs["fields"] = ["tenant", "user", "role"]
            return super().get_form(request, obj, change, **kwargs)
        kwargs["form"] = ChangeMemberForm if obj else NewMemberForm
        # Always a list: on a read-only page (an owner's own access) Django excludes these fields.
        kwargs["fields"] = self.get_fields(request, obj)
        return super().get_form(request, obj, change, **kwargs)

    def get_fields(self, request, obj=None):
        if self._platform(request):
            return ["tenant", "user", "role"]
        if obj is None:
            return ["username", "email", "password", "role"]
        if not self.has_change_permission(request, obj):
            return ["role"]  # shown read-only
        if self._may_set_password(request, obj):
            return ["role", "new_password"]
        return ["role"]

    def get_readonly_fields(self, request, obj=None):
        return []

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            kwargs["widget"] = admin.widgets.ForeignKeyRawIdWidget(db_field.remote_field, self.admin_site)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    @staticmethod
    def _may_set_password(request, obj):
        """Only for people who belong to this salon alone and hold no platform rights."""
        user = obj.user
        return not user.is_superuser and not user.memberships.exclude(tenant=obj.tenant).exists()

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        if self._platform(request):
            if not obj.user.is_staff:
                obj.user.is_staff = True
                obj.user.save(update_fields=["is_staff"])
            return super().save_model(request, obj, form, change)
        obj.tenant = request.tenant
        if not change:
            user = User(username=form.cleaned_data["username"], email=form.cleaned_data["email"], is_staff=True)
            user.set_password(form.cleaned_data["password"])
            user.save()
            obj.user = user
        elif form.cleaned_data.get("new_password") and self._may_set_password(request, obj):
            obj.user.set_password(form.cleaned_data["new_password"])
            obj.user.save(update_fields=["password"])
        super().save_model(request, obj, form, change)

    def delete_model(self, request, obj):
        user = obj.user
        super().delete_model(request, obj)
        if not user.is_superuser and not user.memberships.exists():
            user.is_active = False
            user.save(update_fields=["is_active"])

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            self.delete_model(request, obj)

    def _allowed(self, request):
        return access.role(request) in access.OWNERS and (request.tenant is not None or self._platform(request))

    def has_module_permission(self, request):
        return self._allowed(request)

    def has_view_permission(self, request, obj=None):
        return self._allowed(request)

    def has_add_permission(self, request):
        return self._allowed(request)

    def has_change_permission(self, request, obj=None):
        if obj is not None and obj.user_id == request.user.id and not request.user.is_superuser:
            return False  # nobody demotes themselves by accident
        return self._allowed(request)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.user_id == request.user.id and not request.user.is_superuser:
            return False
        return self._allowed(request)


# Users and groups are platform-wide: only superusers see them.
admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class PlatformUserAdmin(SuperuserOnlyMixin, UserAdmin):
    pass


@admin.register(Group)
class PlatformGroupAdmin(SuperuserOnlyMixin, GroupAdmin):
    pass
