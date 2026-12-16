from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from signups.categories import in_shown_order

register = template.Library()


@register.filter
def shown_order(categories):
    """A session's categories in the order pages show them (Ruling 296)."""
    return in_shown_order(categories or ())


def colour_dot(hex_colour: str) -> str:
    """The round dot before a category's name, or "" for no colour (Rulings 430, 431).

    `hex_colour` comes from COLOUR_HEX, never from a stored value. The name says it all;
    the dot is hidden from screen readers."""
    if not hex_colour:
        return ""
    return format_html('<i class="dot" aria-hidden="true" style="background:{}"></i>', hex_colour)


@register.simple_tag
def category_dot(category):
    """`{% category_dot category %}`: the category's dot, on the line of its name."""
    return colour_dot(category.colour_hex)


@register.simple_tag
def day_dot(hex_colour):
    """`{% day_dot colour %}`: a session's dot in the month overview (Ruling 914), in its
    category's colour or, for None, the club colour that month.css gives `.dot-club`."""
    return colour_dot(hex_colour) or mark_safe('<i class="dot dot-club" aria-hidden="true"></i>')
