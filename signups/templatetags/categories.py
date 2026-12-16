from django import template

from signups.categories import in_shown_order

register = template.Library()


@register.filter
def shown_order(categories):
    """A session's categories in the order pages show them (Ruling 296)."""
    return in_shown_order(categories or ())
