"""Selling gift vouchers."""
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from modules.loader import get_payments
from salon import messages
from salon.models import Payment, Voucher

AMOUNTS = [Decimal(v) for v in ("50", "100", "150", "200")]
MIN_AMOUNT, MAX_AMOUNT = Decimal("10"), Decimal("1000")


def order(tenant, *, amount, buyer_name, buyer_email, recipient_name="", message="", now=None) -> Voucher:
    now = now or timezone.now()
    valid_until = timezone.localtime(now, tenant.zone).date() + timedelta(days=tenant.voucher_valid_days)
    return Voucher.objects.create(
        tenant=tenant, amount=amount, buyer_name=buyer_name, buyer_email=buyer_email.strip().lower(),
        recipient_name=recipient_name, message=message, valid_until=valid_until, sold_online=True,
    )


def start_payment(voucher, return_url: str) -> str:
    payment = Payment.objects.create(
        tenant=voucher.tenant, voucher=voucher, amount=voucher.amount, currency=voucher.tenant.currency
    )
    return get_payments().start(payment, return_url)


def activate(voucher, now=None) -> bool:
    """The voucher was paid: make it valid and send the code. Returns True when it changed."""
    now = now or timezone.now()
    with transaction.atomic():
        locked = Voucher.objects.select_for_update().get(pk=voucher.pk)
        if locked.status != Voucher.Status.PENDING:
            return False
        locked.status = Voucher.Status.ACTIVE
        locked.balance = locked.amount
        locked.paid_at = now
        locked.save(update_fields=["status", "balance", "paid_at"])
    voucher.refresh_from_db()
    if voucher.buyer_email:
        messages.send(
            messages.Recipient(voucher.buyer_email), messages.VOUCHER_ISSUED, voucher.tenant, quiet=True,
            voucher=voucher,
        )
    return True
