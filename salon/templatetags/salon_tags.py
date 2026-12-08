from decimal import Decimal

from django import template
from django.utils.translation import gettext as _

register = template.Library()


@register.filter
def stars(value) -> str:
    try:
        n = round(float(value))
    except (TypeError, ValueError):
        return ""
    n = min(max(n, 0), 5)
    return "★" * n + "☆" * (5 - n)


@register.simple_tag
def price(amount, tenant, is_from=False) -> str:
    if amount is None:
        return ""
    amount = Decimal(amount)
    text = f"{tenant.currency} {amount:.2f}".replace(".00", ".–")
    return _("from %(price)s") % {"price": text} if is_from else text


@register.filter
def duration(minutes) -> str:
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        return ""
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return _("%(h)d h %(m)d min") % {"h": hours, "m": rest}
    if hours:
        return _("%(h)d h") % {"h": hours}
    return _("%(m)d min") % {"m": rest}
