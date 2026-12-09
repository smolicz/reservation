"""The till in the back office: products, the sale form, receipts and the day's takings."""
from datetime import date, timedelta
from decimal import Decimal

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.utils import unquote
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import path
from django.utils import timezone
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from salon import reports, till
from salon.models import Booking, Product, Sale
from tenants import access
from tenants.admin_base import TenantScopedAdmin

MONEY_FIELD = {"max_digits": 9, "decimal_places": 2}


@admin.register(Product)
class ProductAdmin(TenantScopedAdmin):
    roles = access.MANAGERS
    readonly_roles = frozenset({access.STAFF})
    list_display = ["name", "price", "stock", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name"]
    fields = ["name", "price", "stock", "is_active"]


class TillLineForm(forms.Form):
    product = forms.ModelChoiceField(Product.objects.none(), label=_("product"), required=False)
    quantity = forms.IntegerField(label=_("quantity"), min_value=1, max_value=99, initial=1, required=False)

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["product"]
        field.queryset = Product.objects.filter(tenant=tenant, is_active=True) if tenant else Product.objects.none()
        field.label_from_instance = lambda p: f"{p.name} ({p.price:.2f})"


TillLineFormSet = forms.formset_factory(TillLineForm, extra=4, max_num=20, absolute_max=20, validate_max=True)


class TillForm(forms.Form):
    booking = forms.ModelChoiceField(
        Booking.objects.none(), label=_("visit today"), required=False, empty_label=_("no visit"),
    )
    item = forms.CharField(
        label=_("other item"), max_length=200, required=False, help_text=_("For example a service without a booking."),
    )
    item_price = forms.DecimalField(label=_("its price"), required=False, min_value=0, **MONEY_FIELD)
    voucher_code = forms.CharField(label=_("gift voucher code"), max_length=30, required=False)
    voucher_amount = forms.DecimalField(
        label=_("from the gift voucher"), required=False, min_value=Decimal("0.01"),
        help_text=_("Leave empty to use as much of its value as needed."), **MONEY_FIELD,
    )
    method = forms.ChoiceField(
        label=_("paid by"), choices=Sale.Method.choices, initial=Sale.Method.CASH, widget=forms.RadioSelect,
    )
    cash_given = forms.DecimalField(
        label=_("cash given"), required=False, min_value=0, help_text=_("Cash only: the receipt shows the change."),
        **MONEY_FIELD,
    )

    def __init__(self, tenant, *args, **kwargs):
        super().__init__(*args, **kwargs)
        zone = tenant.zone
        field = self.fields["booking"]
        field.queryset = till.visits_to_settle(tenant)
        field.label_from_instance = lambda b: (
            f"{timezone.localtime(b.starts_at, zone):%H:%M} {b.display_name}: {b.service_names()} ({b.amount_due:.2f})"
        )

    def clean(self):
        data = super().clean()
        if data.get("item") and data.get("item_price") is None:
            self.add_error("item_price", _("Enter the price."))
        if data.get("item_price") is not None and not data.get("item"):
            self.add_error("item", _("Enter what was sold."))
        if data.get("voucher_amount") and not data.get("voucher_code"):
            self.add_error("voucher_code", _("Enter the gift voucher code."))
        return data


@admin.register(Sale)
class SaleAdmin(TenantScopedAdmin):
    """Receipts cannot be changed or deleted, only cancelled by a manager (see till.cancel)."""

    roles = access.EVERYONE
    list_display = ["number", "created_at", "items", "total", "voucher_amount", "method", "status"]
    list_display_links = ["number", "created_at"]
    list_filter = ["status", "method"]
    search_fields = ["customer__name", "lines__description"]
    date_hierarchy = "created_at"
    actions = ["cancel_sales", "export_csv"]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("lines")

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        if self._role(request) not in access.MANAGERS:
            actions.pop("cancel_sales", None)
        return actions

    @admin.display(description=_("items"))
    def items(self, obj):
        return ", ".join(line.description for line in obj.lines.all())

    @admin.action(description=_("Cancel the selected receipts"))
    def cancel_sales(self, request, queryset):
        if self._role(request) not in access.MANAGERS:
            raise PermissionDenied  # money and stock are for managers to correct
        count = sum(till.cancel(sale, request.user) for sale in queryset)
        messages.success(request, gettext("%(count)d receipts cancelled.") % {"count": count})

    @admin.action(description=_("Download as CSV"))
    def export_csv(self, request, queryset):
        return reports.sales_csv(queryset)

    def get_urls(self):
        return [
            path("till/", self.admin_site.admin_view(self.till_view), name="salon_sale_till"),
            path("day/", self.admin_site.admin_view(self.day_view), name="salon_sale_day"),
            path("<int:pk>/cancel/", self.admin_site.admin_view(require_POST(self.cancel_view)), name="salon_sale_cancel"),
        ] + super().get_urls()

    def _tenant_or_404(self, request):
        if request.tenant is None or self._role(request) is None:
            raise Http404
        return request.tenant

    def add_view(self, request, form_url="", extra_context=None):
        return redirect("admin:salon_sale_till")

    def till_view(self, request):
        tenant = self._tenant_or_404(request)
        if not self.has_add_permission(request):
            raise PermissionDenied
        data = request.POST if request.method == "POST" else None
        form = TillForm(tenant, data)
        lines = TillLineFormSet(data, prefix="line", form_kwargs={"tenant": tenant})
        if data is not None:
            valid = form.is_valid()
            valid = lines.is_valid() and valid
            if valid:
                cleaned = form.cleaned_data
                items = [
                    till.Item(f.cleaned_data["product"].name, f.cleaned_data["product"].price,
                              f.cleaned_data.get("quantity") or 1, f.cleaned_data["product"])
                    for f in lines.forms if f.cleaned_data.get("product")
                ]
                if cleaned["item"]:
                    items.append(till.Item(cleaned["item"], cleaned["item_price"]))
                try:
                    sale = till.sell(
                        tenant, items=items, method=cleaned["method"], booking=cleaned["booking"],
                        voucher_code=cleaned["voucher_code"], voucher_amount=cleaned["voucher_amount"],
                        cash_given=cleaned["cash_given"], user=request.user,
                    )
                except till.TillError as exc:
                    form.add_error(None, exc.message)
                else:
                    messages.success(request, gettext("Receipt %(number)s saved.") % {"number": sale.number})
                    return redirect("admin:salon_sale_change", sale.pk)
        context = {
            **self.admin_site.each_context(request),
            "title": gettext("Till"),
            "form": form,
            "lines": lines,
            "opts": self.model._meta,
        }
        return render(request, "admin/salon/sale/till.html", context)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        """The receipt, ready to print."""
        tenant = self._tenant_or_404(request)
        sale = self.get_object(request, unquote(object_id))
        if sale is None or not self.has_view_permission(request, sale):
            raise Http404
        context = {
            **self.admin_site.each_context(request),
            "title": gettext("Receipt %(number)s") % {"number": sale.number},
            "sale": sale,
            "lines": sale.lines.all(),
            "tenant": tenant,
            "may_cancel": sale.status == Sale.Status.PAID and self._role(request) in access.MANAGERS,
            "opts": self.model._meta,
        }
        return render(request, "admin/salon/sale/receipt.html", context)

    def cancel_view(self, request, pk):
        self._tenant_or_404(request)
        if self._role(request) not in access.MANAGERS:
            raise PermissionDenied
        sale = self.get_queryset(request).filter(pk=pk).first()
        if sale is None:
            raise Http404
        if till.cancel(sale, request.user):
            messages.success(request, gettext("Receipt %(number)s cancelled.") % {"number": sale.number})
        return redirect("admin:salon_sale_change", sale.pk)

    def day_view(self, request):
        tenant = self._tenant_or_404(request)
        today = timezone.localtime(timezone.now(), tenant.zone).date()
        try:
            day = date.fromisoformat(request.GET.get("date", ""))
        except ValueError:
            day = today
        if not date(2000, 1, 1) <= day <= date(2100, 12, 31):
            day = today
        context = {
            **self.admin_site.each_context(request),
            "title": gettext("Day's takings"),
            "day": day,
            "prev": day - timedelta(days=1),
            "next": day + timedelta(days=1),
            "report": till.day_report(tenant, day),
            "opts": self.model._meta,
        }
        return render(request, "admin/salon/sale/day.html", context)
