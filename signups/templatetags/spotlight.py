from django import template

register = template.Library()


@register.filter
def one_line(text):
    """The text with its line breaks and runs of spaces folded into single spaces, so the
    spotlight's start of a description counts and shows only words (Ruling 459)."""
    return " ".join(str(text).split())
