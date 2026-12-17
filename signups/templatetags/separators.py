from django import template
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter(needs_autoescape=True)
def dot_keeps_with_next(text, autoescape=True):
    """``text|dot_keeps_with_next``: a no-break space after each « · » of an HTML line, so the
    line breaks only before the dot (Ruling 2930). For a translated line whose dot is inside its
    msgid, e.g. the emails' «Adults: 1 · Children: 2», which the text emails share: the
    translation stays as it is (Ruling 2952f)."""
    text = conditional_escape(text) if autoescape else text
    return mark_safe(text.replace(" · ", " ·&nbsp;"))
