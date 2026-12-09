"""The till: sales at the counter, their receipts, and each day's totals."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Max
from django.utils import timezone
from django.utils.translation import gettext

from salon import booking as rules
from salon.models import Booking, Product, Sale, SaleLine, Voucher, VoucherUse


# Amounts are stored with at most 9 digits (MONEY): a total must stay below this.
MAX_TOTAL = Decimal("10000000")


class TillError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


@dataclass
class Item:
    description: str
    unit_price: Decimal
    quantity: int = 1
    product: Product | None = None


def _day_bounds(tenant, day: date):
    start = datetime.combine(day, time(0, 0), tzinfo=tenant.zone)
    return start, start + timedelta(days=1)


def visits_to_settle(tenant, day: date | None = None):
    """The day's visits that are paid at the salon and have no receipt yet."""
    day = day or timezone.localtime(timezone.now(), tenant.zone).date()
    start, end = _day_bounds(tenant, day)
    return (
        Booking.objects.filter(
            tenant=tenant, starts_at__gte=start, starts_at__lt=end, payment=Booking.Payment.AT_SALON,
            status__in=[Booking.Status.CONFIRMED, Booking.Status.COMPLETED],
        )
        .exclude(sales__status=Sale.Status.PAID)
        .select_related("customer")
        .prefetch_related("items")
        .order_by("starts_at")
    )


def sell(
    tenant, *, items, method, booking=None, voucher_code: str = "", voucher_amount: Decimal | None = None,
    cash_given: Decimal | None = None, user=None, now=None,
) -> Sale:
    """Ring up a sale: a visit of today and/or items. Takes products out of stock, takes the gift
    voucher's part off its value and marks the visit as visited. Raises TillError, changing nothing."""
    now = now or timezone.now()
    if method not in Sale.Method.values:
        raise TillError(gettext("Choose how it was paid."))
    lines = list(items)
    with transaction.atomic():
        rules._lock_tenant(tenant)
        if booking is not None:
            booking = visits_to_settle(tenant, timezone.localtime(now, tenant.zone).date()).filter(pk=booking.pk).first()
            if booking is None:
                raise TillError(gettext("This visit is not today or already has a receipt."))
            lines.insert(0, Item(booking.service_names(), booking.amount_due))
        if not lines:
            raise TillError(gettext("Add at least one item."))
        for item in lines:
            if item.quantity < 1 or item.unit_price < 0:
                raise TillError(gettext("This is not possible."))
            if item.product is None:
                continue
            if item.product.tenant_id != tenant.pk:
                raise TillError(gettext("This is not possible."))
            taken = Product.objects.filter(pk=item.product.pk, stock__gte=item.quantity).update(
                stock=F("stock") - item.quantity
            )
            if not taken and Product.objects.filter(pk=item.product.pk, stock__isnull=False).exists():
                raise TillError(gettext("Not enough %(name)s in stock.") % {"name": item.product.name})
        total = sum((item.unit_price * item.quantity for item in lines), Decimal("0"))
        if total >= MAX_TOTAL:
            raise TillError(gettext("The total is too high."))

        voucher, from_voucher = None, Decimal("0")
        if voucher_code:
            try:
                voucher = rules.find_voucher(tenant, voucher_code, timezone.localtime(now, tenant.zone).date(), lock=True)
            except rules.BookingError:
                raise TillError(gettext("This gift voucher code is not valid or has no value left.")) from None
            from_voucher = min(voucher.balance, total) if voucher_amount is None else voucher_amount
            if from_voucher > voucher.balance:
                raise TillError(gettext("More than the remaining value."))
            if from_voucher > total:
                raise TillError(gettext("More than the total."))
        due = total - from_voucher
        if method != Sale.Method.CASH:
            cash_given = None
        elif cash_given is not None and cash_given < due:
            raise TillError(gettext("Less cash than the amount to pay."))

        number = (Sale.objects.filter(tenant=tenant).aggregate(n=Max("number"))["n"] or 0) + 1
        sale = Sale.objects.create(
            tenant=tenant, number=number, booking=booking, customer=booking.customer if booking else None,
            total=total, voucher=voucher if from_voucher else None, voucher_amount=from_voucher, method=method,
            cash_given=cash_given, created_by=user if user is not None and user.is_authenticated else None,
        )
        SaleLine.objects.bulk_create([
            SaleLine(sale=sale, product=item.product, description=item.description[:200], quantity=item.quantity,
                     unit_price=item.unit_price)
            for item in lines
        ])
        if from_voucher:
            voucher.balance -= from_voucher
            voucher.save(update_fields=["balance"])
            VoucherUse.objects.create(
                voucher=voucher, amount=from_voucher, note=gettext("receipt %(number)s") % {"number": number},
            )
        if booking is not None and booking.status == Booking.Status.CONFIRMED:
            rules.set_visit_status(booking, Booking.Status.COMPLETED)
    return sale


def cancel(sale, user=None, now=None) -> bool:
    """Cancel a receipt: the products go back into stock and the gift voucher gets its value back.
    The receipt stays, marked as cancelled. False if it was already cancelled."""
    now = now or timezone.now()
    with transaction.atomic():
        rules._lock_tenant(sale.tenant)
        sale = Sale.objects.select_for_update().get(pk=sale.pk)
        if sale.status != Sale.Status.PAID:
            return False
        for line in sale.lines.filter(product__isnull=False):
            Product.objects.filter(pk=line.product_id, stock__isnull=False).update(stock=F("stock") + line.quantity)
        if sale.voucher_id and sale.voucher_amount:
            voucher = Voucher.objects.select_for_update().get(pk=sale.voucher_id)
            voucher.balance += sale.voucher_amount
            voucher.save(update_fields=["balance"])
            VoucherUse.objects.create(
                voucher=voucher, amount=-sale.voucher_amount,
                note=gettext("receipt %(number)s cancelled") % {"number": sale.number},
            )
        sale.status = Sale.Status.CANCELLED
        sale.cancelled_at = now
        sale.cancelled_by = user if user is not None and user.is_authenticated else None
        sale.save(update_fields=["status", "cancelled_at", "cancelled_by"])
    return True


def day_report(tenant, day: date) -> dict:
    """The day's receipts and totals, for the cash count at closing time."""
    start, end = _day_bounds(tenant, day)
    sales = list(
        Sale.objects.filter(tenant=tenant, created_at__gte=start, created_at__lt=end)
        .select_related("created_by").prefetch_related("lines").order_by("created_at")
    )
    paid = [s for s in sales if s.status == Sale.Status.PAID]
    by_method = {value: Decimal("0") for value in Sale.Method.values}
    for sale in paid:
        by_method[sale.method] += sale.amount_paid
    products = defaultdict(lambda: {"quantity": 0, "amount": Decimal("0")})
    for sale in paid:
        for line in sale.lines.all():
            if line.product_id:
                products[line.description]["quantity"] += line.quantity
                products[line.description]["amount"] += line.amount
    return {
        "sales": sales,
        "count": len(paid),
        "cancelled": [s for s in sales if s.status == Sale.Status.CANCELLED],
        "total": sum((s.total for s in paid), Decimal("0")),
        "vouchers": sum((s.voucher_amount for s in paid), Decimal("0")),
        "methods": [(label, by_method[value]) for value, label in Sale.Method.choices],
        "cash": by_method[Sale.Method.CASH],
        "products": sorted(products.items()),
        "currency": tenant.currency,
    }
