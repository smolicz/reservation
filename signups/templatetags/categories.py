from django import template
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from signups.categories import drawn_labels, in_shown_order
from signups.models import COLOUR_HEX, SIGN_KEYS
from theming.palette import contrast

register = template.Library()


@register.filter
def shown_order(categories):
    """A session's categories in the order pages show them (Ruling 296)."""
    return in_shown_order(categories or ())


@register.filter
def drawn(categories, card):
    """`labels|drawn:card`: the labels drawn, all of them or a card's first few (Ruling 2062)."""
    return drawn_labels(categories or (), card)


@register.filter
def left_over(categories, card):
    """`labels|left_over:card`: how many labels a card leaves to its «+N» (Ruling 2062)."""
    categories = list(categories or ())
    return len(categories) - len(drawn_labels(categories, card))


def colour_dot(hex_colour: str) -> str:
    """The round dot before a category's name, or "" for no colour (Rulings 430, 431).

    `hex_colour` comes from COLOUR_HEX, never from a stored value. The name says it all;
    the dot is hidden from screen readers."""
    if not hex_colour:
        return ""
    return format_html('<i class="dot" aria-hidden="true" style="background:{}"></i>', hex_colour)


def ink_on(hex_colour: str) -> str:
    """The sign's ink on a disc of a COLOUR_HEX colour: "#000" or "#fff", whichever has the
    higher contrast (Rulings 2004, 2021). Any other value is refused."""
    if hex_colour not in COLOUR_HEX.values():
        raise ValueError(f"Not a category colour: {hex_colour!r}")
    return "#000" if contrast(hex_colour, "#000000") >= contrast(hex_colour, "#ffffff") else "#fff"


def sign_svg(key: str) -> str:
    """The sign alone, drawn in the text's colour, or "" for none (Rulings 2003, 2030).

    The paint and a size of 1em are on the <svg>, so it stays a small line drawing where
    signs.css is not linked; `<use>` passes them to the drawing in signs.svg."""
    key = SIGN_KEYS.get(key, "")
    if not key:
        return ""
    return format_html(
        '<svg class="sign" width="1em" height="1em" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
        '<use href="{}#sign-{}"/></svg>',
        static("signups/signs.svg"), key,
    )


def category_badge(category) -> str:
    """The category's sign: in a disc of its colour with the ink that reads best on it, or
    alone without a colour; "" without a sign (Ruling 2004). Hidden from screen readers:
    the name next to it says it all."""
    sign = sign_svg(category.sign_key)
    hex_colour = category.colour_hex
    if not sign or not hex_colour:
        return sign
    return format_html(
        '<i class="sign-disc" aria-hidden="true" style="background:{};color:{}">{}</i>',
        hex_colour, ink_on(hex_colour), sign,
    )


@register.simple_tag
def category_dot(category):
    """`{% category_dot category %}`: on the line of its name, the category's badge when it
    has a sign, else its dot, as before (Ruling 2022)."""
    return category_badge(category) or colour_dot(category.colour_hex)


@register.simple_tag
def day_dot(hex_colour):
    """`{% day_dot colour %}`: a session's dot in the month overview (Ruling 914), in its
    category's colour or, for None, the club colour that month.css gives `.dot-club`."""
    return colour_dot(hex_colour) or mark_safe('<i class="dot dot-club" aria-hidden="true"></i>')
