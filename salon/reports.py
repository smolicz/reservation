"""Figures and CSV downloads for the back office."""
import csv
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal

from django.http import HttpResponse
from django.utils import timezone

from salon import pricing
from salon.models import Booking, BookingItem, Customer
from signups.penalties import _safe_cell


def _by_member(booking, amount) -> list[tuple[str, Decimal]]:
    """Who earned what of a booking: when team members take turns, shared by the prices of their services."""
    items = [i for i in booking.items.all() if i.employee is not None] if booking.split else []
    if not items:
        return [(booking.employee.name, amount)]
    out: dict[str, Decimal] = {}
    for item, part in zip(items, pricing.shares(amount, [i.price for i in items])):
        out[item.employee.name] = out.get(item.employee.name, Decimal("0")) + part
    return list(out.items())


def yearly(tenant, year: int) -> dict:
    zone = tenant.zone
    start = datetime(year, 1, 1, tzinfo=zone)
    end = datetime(year + 1, 1, 1, tzinfo=zone)
    bookings = Booking.objects.filter(tenant=tenant, starts_at__gte=start, starts_at__lt=end).select_related(
        "employee").prefetch_related("items__employee")
    months = {m: {"month": m, "bookings": 0, "visited": 0, "no_show": 0, "cancelled": 0, "revenue": Decimal("0")} for m in range(1, 13)}
    by_employee = defaultdict(lambda: {"bookings": 0, "revenue": Decimal("0")})
    for b in bookings:
        row = months[timezone.localtime(b.starts_at, zone).month]
        row["bookings"] += 1
        if b.status == Booking.Status.COMPLETED:
            row["visited"] += 1
            row["revenue"] += b.total - b.discount
            for name, amount in _by_member(b, b.total - b.discount):
                by_employee[name]["revenue"] += amount
        elif b.status == Booking.Status.NO_SHOW:
            row["no_show"] += 1
        elif b.status == Booking.Status.CANCELLED:
            row["cancelled"] += 1
        if b.status != Booking.Status.CANCELLED:
            for name, _amount in _by_member(b, Decimal("0")):
                by_employee[name]["bookings"] += 1
    services = Counter(
        BookingItem.objects.filter(booking__in=bookings.exclude(status=Booking.Status.CANCELLED)).values_list("name", flat=True)
    )
    totals = {k: sum(r[k] for r in months.values()) for k in ("bookings", "visited", "no_show", "cancelled", "revenue")}
    return {
        "months": list(months.values()),
        "totals": totals,
        "employees": sorted(by_employee.items()),
        "services": services.most_common(15),
        "new_customers": Customer.objects.filter(tenant=tenant, created_at__gte=start, created_at__lt=end).count(),
        "currency": tenant.currency,
    }


def _csv_response(filename: str):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("﻿")
    return response, csv.writer(response, delimiter=";")


def bookings_csv(queryset):
    response, writer = _csv_response("bookings.csv")
    writer.writerow(["start", "end", "customer", "email", "phone", "team member", "services", "status", "price", "discount", "points", "voucher", "due"])
    for b in queryset.select_related("customer", "employee", "tenant").prefetch_related("items"):
        zone = b.tenant.zone
        writer.writerow([
            timezone.localtime(b.starts_at, zone).strftime("%Y-%m-%d %H:%M"),
            timezone.localtime(b.ends_at, zone).strftime("%Y-%m-%d %H:%M"),
            _safe_cell(b.customer.name), _safe_cell(b.customer.email), _safe_cell(b.customer.phone),
            _safe_cell(b.employee.name), _safe_cell(b.service_names()), b.status,
            b.total, b.discount, b.loyalty_amount, b.voucher_amount, b.amount_due,
        ])
    return response


def customers_csv(queryset):
    response, writer = _csv_response("customers.csv")
    writer.writerow(["name", "email", "phone", "news by email", "customer since"])
    for c in queryset:
        writer.writerow([
            _safe_cell(c.name), _safe_cell(c.email), _safe_cell(c.phone), "yes" if c.marketing_ok else "no",
            timezone.localtime(c.created_at).strftime("%Y-%m-%d"),
        ])
    return response


def sales_csv(queryset):
    response, writer = _csv_response("receipts.csv")
    writer.writerow(["receipt", "date", "items", "total", "gift voucher", "paid", "paid by", "status"])
    for sale in queryset.select_related("tenant").prefetch_related("lines").order_by("number"):
        writer.writerow([
            sale.number, timezone.localtime(sale.created_at, sale.tenant.zone).strftime("%Y-%m-%d %H:%M"),
            _safe_cell(", ".join(
                line.description if line.quantity == 1 else f"{line.description} × {line.quantity}"
                for line in sale.lines.all()
            )),
            sale.total, sale.voucher_amount, sale.amount_paid, sale.method, sale.status,
        ])
    return response
