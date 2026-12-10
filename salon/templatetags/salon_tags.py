from decimal import Decimal

from django import template
from django.utils.translation import gettext as _

register = template.Library()


@register.simple_tag
def needs_card(tenant) -> bool:
    """Online bookings at this salon are secured with a saved card."""
    from salon.booking import needs_card_guarantee

    return tenant is not None and needs_card_guarantee(tenant)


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


@register.filter
def without_lang(path: str) -> str:
    """The address without ?lang=…, so the language switch is not undone by the address it returns to."""
    base, _sep, query = path.partition("?")
    kept = [part for part in query.split("&") if part and not part.startswith("lang=")]
    return base + ("?" + "&".join(kept) if kept else "")


@register.filter
def weekdays(days) -> str:
    """"01234" → "Mon, Tue, Wed, Thu, Fri"."""
    from salon.models import weekdays_text

    return weekdays_text(str(days or ""))


@register.filter
def get_item(mapping, key):
    """mapping[key] in a template, or None."""
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.filter
def tr(obj, field: str) -> str:
    """The salon's text in the visitor's language: {{ service|tr:"name" }}."""
    from tenants.texts import localized

    if obj is None:
        return ""
    return localized(obj, field)
