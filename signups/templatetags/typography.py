"""Lines that break well (Ruling 3605): ``nobreak`` keeps a title's or a place's parts together.

A no-break space goes before a dash between words («Sommerlager – Anmeldung», also a typed
« - »), so the dash ends a line rather than starting one, and between a word and a short number
after it («Saal 2», «Raum 12»; not a year, «Fest 2026»). The character itself, not the entity,
as signups/_people.html has it (Ruling 2950g). For what a page or the HTML email shows; never for
<title>, the calendar, the plain-text email or shared text, which keep the words as typed."""
import re

from django import template
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe

register = template.Library()

NBSP = "\u00a0"
# Escaping first changes nothing here: an escaped character ends with «;», never a letter, and
# the dashes and digits are left as they are.
BEFORE_DASH = re.compile(r" (?=[–—-] )")
BEFORE_NUMBER = re.compile(r"(?<=[^\W\d_]) (?=\d{1,3}\b)")


@register.filter(is_safe=True)
def nobreak(value):
    text = conditional_escape(value)
    return mark_safe(BEFORE_NUMBER.sub(NBSP, BEFORE_DASH.sub(NBSP, text)))
