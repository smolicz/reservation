"""Callbacks from the online payment provider."""
from django.http import HttpResponse, HttpResponseBadRequest
from django.http.request import RawPostDataException
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from modules.loader import get_payments
from salon import booking as rules
from salon.models import CardGuarantee, Payment


@csrf_exempt  # authenticated by the provider's signature instead
@require_POST
def webhook(request):
    try:
        body = request.body
    except RawPostDataException:  # a form upload, already read for the request checks; the provider sends JSON
        return HttpResponseBadRequest()
    if len(body) > 256_000:
        return HttpResponseBadRequest()
    result = get_payments().parse_webhook(request)
    if result is None or not result.provider_ref:
        return HttpResponseBadRequest()
    if result.setup_ref:
        guarantee = CardGuarantee.objects.filter(provider_ref=result.provider_ref).select_related("tenant").first()
        if guarantee is not None and result.account is not None and result.account != (guarantee.tenant.payment_account or ""):
            guarantee = None  # saved with another account than the salon's
        if guarantee is not None:
            rules.card_saved(guarantee, result.setup_ref)
        return HttpResponse("ok", content_type="text/plain")
    payment = Payment.objects.filter(provider_ref=result.provider_ref).select_related("tenant").first()
    if payment is not None and result.account is not None and result.account != (payment.tenant.payment_account or ""):
        payment = None  # paid to another account than the salon's
    if payment is not None and result.paid:
        rules.payment_received(payment, result.amount_minor, result.currency)
    return HttpResponse("ok", content_type="text/plain")
