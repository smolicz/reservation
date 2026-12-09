"""Callbacks from the online payment provider."""
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from modules.loader import get_payments
from salon import booking as rules
from salon.models import Payment


@csrf_exempt  # authenticated by the provider's signature instead
@require_POST
def webhook(request):
    if len(request.body) > 256_000:
        return HttpResponseBadRequest()
    result = get_payments().parse_webhook(request)
    if result is None:
        return HttpResponseBadRequest()
    payment = Payment.objects.filter(provider_ref=result.provider_ref).select_related("tenant").first()
    if payment is not None and result.account is not None and result.account != (payment.tenant.payment_account or ""):
        payment = None  # paid to another account than the salon's
    if payment is not None and result.paid:
        rules.payment_received(payment, result.amount_minor, result.currency)
    return HttpResponse("ok", content_type="text/plain")
