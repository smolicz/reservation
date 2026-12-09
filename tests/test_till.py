"""The till: products, receipts with a visit, a gift voucher and cash, cancelling, and the day's takings."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from salon import till
from salon.models import Booking, BookingItem, Product, Sale, Voucher, VoucherUse
from tenants.models import Membership
from tests.salon_factories import make_customer, make_member, make_salon, make_tenant

pytestmark = pytest.mark.django_db
EN = {"HTTP_ACCEPT_LANGUAGE": "en"}
TILL = "/admin/salon/sale/till/"


def today_at(tenant, hour):
    day = timezone.localtime(timezone.now(), tenant.zone).date()
    return datetime.combine(day, time(hour, 0), tzinfo=tenant.zone)


def visit_today(tenant, service, employee, hour=10, **fields):
    start = today_at(tenant, hour)
    booking = Booking.objects.create(
        tenant=tenant, customer=make_customer(tenant, name="Eva"), employee=employee, starts_at=start,
        ends_at=start + timedelta(hours=1), blocked_until=start + timedelta(hours=1), total=service.price,
        **{"status": Booking.Status.CONFIRMED, **fields},
    )
    BookingItem.objects.create(booking=booking, service=service, name=service.name, duration_minutes=60, price=service.price)
    return booking


def voucher(tenant, amount="50", **fields):
    return Voucher.objects.create(
        tenant=tenant, amount=Decimal(amount), balance=Decimal(amount), status=Voucher.Status.ACTIVE,
        valid_until=date.today() + timedelta(days=30), **fields,
    )


def post(**fields):
    data = {
        "line-TOTAL_FORMS": "4", "line-INITIAL_FORMS": "0", "line-MIN_NUM_FORMS": "0", "line-MAX_NUM_FORMS": "20",
        "method": "cash",
    }
    data.update({k: str(v) for k, v in fields.items()})
    return data


def staff_client(tenant, role=Membership.Role.STAFF):
    c = Client()
    c.force_login(make_member(tenant, role=role))
    return c


def test_a_sale_of_products_takes_them_out_of_stock_and_prints_a_receipt(admin_client):
    tenant, *_ = make_salon()
    shampoo = Product.objects.create(tenant=tenant, name="Shampoo", price=Decimal("24.50"), stock=5)
    comb = Product.objects.create(tenant=tenant, name="Comb", price=Decimal("8"))  # stock not counted
    r = admin_client.post(TILL, post(**{
        "line-0-product": shampoo.pk, "line-0-quantity": 2, "line-1-product": comb.pk, "cash_given": "100",
    }))
    sale = Sale.objects.get()
    assert r.status_code == 302 and r.url == reverse("admin:salon_sale_change", args=[sale.pk])
    assert sale.number == 1 and sale.total == Decimal("57.00") and sale.method == Sale.Method.CASH
    assert [(line.description, line.quantity, line.unit_price) for line in sale.lines.all()] == [
        ("Shampoo", 2, Decimal("24.50")), ("Comb", 1, Decimal("8.00")),
    ]
    shampoo.refresh_from_db()
    comb.refresh_from_db()
    assert shampoo.stock == 3 and comb.stock is None
    page = admin_client.get(r.url, **EN).content.decode()
    assert "2 × Shampoo" in page and "57.00" in page and "43.00" in page  # the change from 100


def test_receipt_numbers_count_up_per_salon():
    a, *_ = make_salon()
    b = make_tenant()
    for tenant in (a, a, b):
        till.sell(tenant, items=[till.Item("Styling", Decimal("30"))], method=Sale.Method.CARD)
    assert sorted(Sale.objects.filter(tenant=a).values_list("number", flat=True)) == [1, 2]
    assert list(Sale.objects.filter(tenant=b).values_list("number", flat=True)) == [1]


def test_not_enough_in_stock_saves_nothing(admin_client):
    tenant, *_ = make_salon()
    oil = Product.objects.create(tenant=tenant, name="Oil", price=Decimal("30"), stock=1)
    comb = Product.objects.create(tenant=tenant, name="Comb", price=Decimal("8"), stock=4)
    r = admin_client.post(TILL, post(**{
        "line-0-product": comb.pk, "line-1-product": oil.pk, "line-1-quantity": 2,
    }), **EN)
    assert r.status_code == 200 and "Not enough Oil in stock." in r.content.decode()
    assert not Sale.objects.exists()
    assert Product.objects.get(pk=comb.pk).stock == 4  # the comb went back with the rest


def test_a_visit_is_paid_once_and_marked_as_visited(admin_client):
    tenant, cut, colour, anna, ben = make_salon()
    booking = visit_today(tenant, cut, anna)
    form = admin_client.get(TILL).context["form"]
    assert list(form.fields["booking"].queryset) == [booking]
    r = admin_client.post(TILL, post(booking=booking.pk, method="card"))
    sale = Sale.objects.get()
    assert r.status_code == 302 and sale.booking == booking and sale.customer == booking.customer
    assert sale.total == Decimal("80.00") and sale.lines.get().description == "Haircut"
    booking.refresh_from_db()
    assert booking.status == Booking.Status.COMPLETED
    # Paid: no longer offered, and a second receipt for it is refused.
    assert not admin_client.get(TILL).context["form"].fields["booking"].queryset.exists()
    r = admin_client.post(TILL, post(booking=booking.pk))
    assert r.status_code == 200 and Sale.objects.count() == 1


def test_only_todays_visits_paid_at_the_salon_are_offered(admin_client):
    tenant, cut, colour, anna, ben = make_salon()
    visit_today(tenant, cut, anna, 9, payment=Booking.Payment.PAID)
    visit_today(tenant, cut, ben, 11, status=Booking.Status.CANCELLED)
    tomorrow = visit_today(tenant, cut, anna, 12)
    Booking.objects.filter(pk=tomorrow.pk).update(starts_at=tomorrow.starts_at + timedelta(days=1))
    assert not till.visits_to_settle(tenant).exists()
    with pytest.raises(till.TillError):
        till.sell(tenant, items=[], booking=tomorrow, method=Sale.Method.CASH)


def test_a_gift_voucher_pays_part_and_gets_it_back_when_the_receipt_is_cancelled(admin_client):
    tenant, *_ = make_salon()
    gift = voucher(tenant, "50")
    mask = Product.objects.create(tenant=tenant, name="Mask", price=Decimal("35"), stock=3)
    r = admin_client.post(TILL, post(**{
        "line-0-product": mask.pk, "line-0-quantity": 2, "voucher_code": gift.code.replace("-", "").lower(),
        "method": "twint",
    }))
    sale = Sale.objects.get()
    assert r.status_code == 302
    assert sale.voucher == gift and sale.voucher_amount == Decimal("50") and sale.amount_paid == Decimal("20")
    gift.refresh_from_db()
    assert gift.balance == 0 and gift.uses.get().amount == Decimal("50")

    r = admin_client.post(reverse("admin:salon_sale_cancel", args=[sale.pk]))
    assert r.status_code == 302
    sale.refresh_from_db()
    gift.refresh_from_db()
    assert sale.status == Sale.Status.CANCELLED and sale.cancelled_at is not None
    assert gift.balance == Decimal("50") and [u.amount for u in gift.uses.all()] == [Decimal("50"), Decimal("-50")]
    assert Product.objects.get(pk=mask.pk).stock == 3
    assert till.cancel(sale) is False  # once only
    assert Voucher.objects.get(pk=gift.pk).balance == Decimal("50")


def test_voucher_amounts_are_checked():
    tenant, *_ = make_salon()
    gift = voucher(tenant, "20")
    other = voucher(make_tenant(), "100")
    item = [till.Item("Styling", Decimal("60"))]
    for code, amount in [(gift.code, Decimal("25")), (other.code, None), ("NOPE-NOPE-NOPE-NOPE", None)]:
        with pytest.raises(till.TillError):
            till.sell(tenant, items=item, method=Sale.Method.CARD, voucher_code=code, voucher_amount=amount)
    with pytest.raises(till.TillError):
        till.sell(tenant, items=[till.Item("Comb", Decimal("8"))], method=Sale.Method.CARD, voucher_code=gift.code,
                  voucher_amount=Decimal("10"))
    assert not Sale.objects.exists() and not VoucherUse.objects.exists()
    sale = till.sell(tenant, items=item, method=Sale.Method.CARD, voucher_code=gift.code, voucher_amount=Decimal("15"))
    assert sale.amount_paid == Decimal("45") and Voucher.objects.get(pk=gift.pk).balance == Decimal("5")


def test_too_little_cash_is_refused_and_change_only_for_cash():
    tenant, *_ = make_salon()
    item = [till.Item("Styling", Decimal("60"))]
    with pytest.raises(till.TillError):
        till.sell(tenant, items=item, method=Sale.Method.CASH, cash_given=Decimal("50"))
    card = till.sell(tenant, items=item, method=Sale.Method.CARD, cash_given=Decimal("100"))
    assert card.cash_given is None and card.change is None
    with pytest.raises(till.TillError):
        till.sell(tenant, items=[], method=Sale.Method.CASH)
    with pytest.raises(till.TillError):
        till.sell(tenant, items=item, method="bitcoin")


def test_a_total_too_large_to_store_is_refused(admin_client):
    tenant, *_ = make_salon()
    big = Product.objects.create(tenant=tenant, name="Chair", price=Decimal("9999999.99"))
    r = admin_client.post(TILL, post(**{"line-0-product": big.pk, "line-0-quantity": 99, "item": "x", "item_price": "9999999.99"}), **EN)
    assert r.status_code == 200 and "The total is too high." in r.content.decode()
    assert not Sale.objects.exists()


def test_an_other_item_needs_a_name_and_a_price(admin_client):
    tenant, *_ = make_salon()
    r = admin_client.post(TILL, post(item="Fringe trim"))
    assert r.status_code == 200 and r.context["form"].errors["item_price"]
    r = admin_client.post(TILL, post(item_price="15"))
    assert r.status_code == 200 and r.context["form"].errors["item"]
    r = admin_client.post(TILL, post(item="Fringe trim", item_price="15"))
    assert r.status_code == 302 and Sale.objects.get().total == Decimal("15")


def test_staff_sell_and_see_receipts_but_only_managers_cancel():
    tenant, *_ = make_salon()
    c = staff_client(tenant)
    r = c.post(TILL, post(item="Fringe trim", item_price="15"))
    sale = Sale.objects.get()
    assert r.status_code == 302 and sale.created_by is not None
    page = c.get(reverse("admin:salon_sale_change", args=[sale.pk]), **EN).content.decode()
    assert "Fringe trim" in page and "Cancel this receipt" not in page
    assert c.post(reverse("admin:salon_sale_cancel", args=[sale.pk])).status_code == 403
    r = c.post("/admin/salon/sale/", {"action": "cancel_sales", "_selected_action": [sale.pk]})
    assert Sale.objects.get().status == Sale.Status.PAID
    assert c.get("/admin/salon/sale/day/").status_code == 200
    assert c.post(reverse("admin:salon_sale_delete", args=[sale.pk]), {"post": "yes"}).status_code == 403
    assert Sale.objects.exists()
    # Products are for managers to change; staff only look.
    assert c.get("/admin/salon/product/add/").status_code == 403
    manager = staff_client(tenant, Membership.Role.MANAGER)
    r = manager.post("/admin/salon/sale/", {"action": "cancel_sales", "_selected_action": [sale.pk]})
    assert r.status_code == 302 and Sale.objects.get().status == Sale.Status.CANCELLED


def test_cancelling_needs_a_post():
    tenant, *_ = make_salon()
    sale = till.sell(tenant, items=[till.Item("Styling", Decimal("30"))], method=Sale.Method.CASH)
    manager = staff_client(tenant, Membership.Role.MANAGER)
    assert manager.get(reverse("admin:salon_sale_cancel", args=[sale.pk])).status_code == 405
    assert Sale.objects.get().status == Sale.Status.PAID


def test_the_days_takings_add_up_by_payment_method(admin_client):
    tenant, *_ = make_salon()
    gift = voucher(tenant, "10")
    till.sell(tenant, items=[till.Item("A", Decimal("30"))], method=Sale.Method.CASH)
    till.sell(tenant, items=[till.Item("B", Decimal("45"))], method=Sale.Method.CARD, voucher_code=gift.code)
    gone = till.sell(tenant, items=[till.Item("C", Decimal("99"))], method=Sale.Method.CASH)
    till.cancel(gone)
    report = till.day_report(tenant, timezone.localtime(timezone.now(), tenant.zone).date())
    assert report["count"] == 2 and report["total"] == Decimal("75") and report["vouchers"] == Decimal("10")
    assert [amount for _label, amount in report["methods"]] == [Decimal("30"), Decimal("35"), 0, 0]  # cash, card, TWINT, other
    assert report["cash"] == Decimal("30") and report["cancelled"] == [gone]
    page = admin_client.get("/admin/salon/sale/day/", **EN).content.decode()
    assert "75.00" in page and "35.00" in page
    assert admin_client.get("/admin/salon/sale/day/?date=junk").status_code == 200
    assert admin_client.get("/admin/salon/sale/day/?date=1900-01-01").status_code == 200


def test_receipts_download_as_csv_without_formulas(admin_client):
    tenant, *_ = make_salon()
    sale = till.sell(tenant, items=[till.Item("=HYPERLINK(1)", Decimal("30"))], method=Sale.Method.CASH)
    r = admin_client.post("/admin/salon/sale/", {"action": "export_csv", "_selected_action": [sale.pk]})
    text = r.content.decode()
    assert r["Content-Type"].startswith("text/csv") and "'=HYPERLINK(1)" in text


@pytest.fixture
def two_salons():
    cache.clear()
    with override_settings(TENANCY_MODE="multi", PLATFORM_DOMAIN="example.test", ALLOWED_HOSTS=["*"], PLATFORM_SCHEME="https"):
        a = make_salon(make_tenant(slug="alpha", name="Alpha Hair"))
        b = make_salon(make_tenant(slug="beta", name="Beta Nails"))
        yield a, b


def test_a_salon_never_sees_or_sells_another_salons_products_visits_or_receipts(two_salons):
    (a, cut_a, _, anna_a, _), (b, cut_b, _, anna_b, _) = two_salons
    theirs = Product.objects.create(tenant=b, name="Their oil", price=Decimal("30"), stock=5)
    their_visit = visit_today(b, cut_b, anna_b)
    their_sale = till.sell(b, items=[till.Item("X", Decimal("10"))], method=Sale.Method.CASH)
    c = Client(HTTP_HOST="alpha.example.test", secure=True)
    c.force_login(make_member(a, role=Membership.Role.OWNER))
    form = c.get(TILL).context["form"]
    assert not form.fields["booking"].queryset.exists()
    r = c.post(TILL, post(**{"line-0-product": theirs.pk, "booking": their_visit.pk}))
    assert r.status_code == 200 and Sale.objects.filter(tenant=a).count() == 0
    assert Product.objects.get(pk=theirs.pk).stock == 5
    assert c.get(reverse("admin:salon_sale_change", args=[their_sale.pk])).status_code == 404
    assert c.post(reverse("admin:salon_sale_cancel", args=[their_sale.pk])).status_code == 404
    assert c.get("/admin/salon/sale/").context["cl"].result_count == 0
    with pytest.raises(till.TillError):
        till.sell(a, items=[till.Item("Their oil", Decimal("30"), 1, theirs)], method=Sale.Method.CASH)
