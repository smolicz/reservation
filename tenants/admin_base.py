"""The back office: one admin site, every tenant sees only its own rows."""
from django.contrib import admin
from django.contrib.admin import RelatedOnlyFieldListFilter
from django.contrib.admin.forms import AdminAuthenticationForm
from django.utils.translation import gettext_lazy as _

from tenants import access
from tenants.models import Membership


class SalonLoginForm(AdminAuthenticationForm):
    """Only the salon's own team (and platform superusers) sign in at its address.

    Anyone else gets the same answer as for a wrong password, so the form does not tell
    whether the password was right, and no session is opened where it gives no access.
    """

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_superuser:
            return
        tenant = getattr(self.request, "tenant", None)
        if tenant is None or not Membership.objects.filter(user=user, tenant=tenant).exists():
            raise self.get_invalid_login_error()


class ReservationAdminSite(admin.AdminSite):
    site_header = _("Back office")
    site_title = _("Back office")
    index_title = _("Overview")
    login_form = SalonLoginForm

    def has_permission(self, request):
        return access.role(request) is not None

    def each_context(self, request):
        context = super().each_context(request)
        tenant = getattr(request, "tenant", None)
        if tenant is not None:
            context["site_header"] = tenant.name
        return context


def _scope_field(db_field, request, kwargs):
    related = db_field.related_model
    if related is not None and hasattr(related, "tenant_path"):
        base = kwargs.get("queryset")
        if base is None:  # an empty queryset given on purpose must stay empty
            base = related._default_manager.all()
        kwargs["queryset"] = access.scoped(base, getattr(request, "tenant", None))


class TenantScopedMixin:
    """Admin behaviour for rows that belong to a tenant.

    Querysets, choices of related fields and permissions all follow
    request.tenant and the user's role there. Set ``roles`` to the roles that
    may use the model; ``readonly_roles`` may only look.
    """

    roles = access.MANAGERS
    readonly_roles = frozenset()

    def _role(self, request):
        if getattr(request, "tenant", None) is None:
            return None
        return access.role(request)

    def get_queryset(self, request):
        return access.scoped(super().get_queryset(request), getattr(request, "tenant", None))

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        _scope_field(db_field, request, kwargs)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        _scope_field(db_field, request, kwargs)
        return super().formfield_for_manytomany(db_field, request, **kwargs)

    def has_module_permission(self, request):
        return self._role(request) in self.roles | self.readonly_roles

    def has_view_permission(self, request, obj=None):
        return self._role(request) in self.roles | self.readonly_roles

    def has_add_permission(self, request, *args):
        return self._role(request) in self.roles

    def has_change_permission(self, request, obj=None):
        return self._role(request) in self.roles

    def has_delete_permission(self, request, obj=None):
        return self._role(request) in self.roles


class TenantScopedAdmin(TenantScopedMixin, admin.ModelAdmin):
    def get_actions(self, request):
        """Bulk actions change rows, so roles that may only look get none.

        Django checks an action's permission only when it declares
        allowed_permissions; this makes "read-only" hold for every action.
        """
        if self._role(request) not in self.roles:
            return {}
        return super().get_actions(request)

    def save_model(self, request, obj, form, change):
        if getattr(obj, "tenant_path", None) == "tenant":
            obj.tenant = request.tenant
        super().save_model(request, obj, form, change)

    def get_list_filter(self, request):
        """Filters on related rows offer only this tenant's rows."""
        result = []
        for item in super().get_list_filter(request):
            if isinstance(item, str):
                field = self.model._meta.get_field(item.split("__")[0]) if "__" not in item else None
                if field is not None and field.is_relation:
                    item = (item, RelatedOnlyFieldListFilter)
            result.append(item)
        return result

    def get_form(self, request, obj=None, change=False, **kwargs):
        form = super().get_form(request, obj, change, **kwargs)
        # Model validation (unique-per-tenant checks, cross-tenant checks) needs the tenant.
        tenant = getattr(request, "tenant", None)
        original_init = form.__init__

        def __init__(self, *args, **kw):
            original_init(self, *args, **kw)
            if getattr(self.instance, "tenant_path", None) == "tenant" and tenant is not None:
                self.instance.tenant = tenant

        form.__init__ = __init__
        return form


class TenantScopedInline(TenantScopedMixin):
    """Use together with admin.TabularInline or admin.StackedInline."""

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        tenant = getattr(request, "tenant", None)
        form = formset.form
        original_init = form.__init__

        def __init__(self, *args, **kw):
            original_init(self, *args, **kw)
            if getattr(self.instance, "tenant_path", None) == "tenant" and tenant is not None:
                self.instance.tenant = tenant

        form.__init__ = __init__
        return formset
