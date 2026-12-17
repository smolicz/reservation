"""A look as one line of text, to pass on to another club or site (round 52).

``look4/`` and the sixteen ``LOOK`` values in their order, joined by ``/``: the colours as six
lower-case hex digits without ``#`` (``-`` for no second colour), the choices as stored, the
same in every language (Ruling 860). Computed, never stored (Ruling 862). Reading is forgiving
with the wrapping a message or an email adds and strict with the content (Rulings 861, 873).
A ``look3/`` code, from before the headings' style, holds the first fifteen values and is read
with standard headings (Ruling 4338); a ``look2/`` code, from before the buttons' style, holds
the first fourteen and is read with filled buttons too (Ruling 3926); a ``look1/`` code, from
before the header's edge, holds the first thirteen and is read with the straight edge as well
(Ruling 1708). A later version writes ``look5/`` and this one refuses it rather than drop a
setting."""
import re

from theming.models import LOOK, Appearance, normalise_look

PREFIX = "look4/"
# The codes of earlier versions and what each lacks, appended when read: round 84's fifteen values
# without the headings' style (Ruling 4338), round 61's fourteen without the buttons too (Ruling
# 3926), round 52's thirteen without the edge as well (Ruling 1708).
OLD_PREFIXES = {"look3/": ("standard",), "look2/": ("filled", "standard"),
                "look1/": ("straight", "filled", "standard")}
COLOURS = ("accent", "second_colour")
# The values this version offers, as the model offers them: a new choice is read and written at once.
CHOICES = {
    name: tuple(value for value, _label in Appearance._meta.get_field(name).choices)
    for name in LOOK if name not in COLOURS
}
# Exactly six digits (Ruling 872): normalize_hex also takes three, a code does not.
_COLOUR = re.compile(r"#?([0-9a-f]{6})")
# What a messenger or an email may put around a code (Rulings 861, 873).
_INVISIBLE = "​﻿"
_QUOTES = "\"'“”‘’„‚«»"
_AFTER = ".,;"


def look_code(values: dict) -> str:
    """The code of ``values`` (a look), or "" when a value is not one this version offers or
    not a colour: a code its own reader would refuse is never shown (Ruling 872)."""
    look = normalise_look(values)
    parts = []
    for name in LOOK:
        value = look[name]
        if name == "second_colour" and value == "":
            parts.append("-")
        elif name in COLOURS:
            match = _COLOUR.fullmatch(str(value))
            if not match:
                return ""
            parts.append(match.group(1))
        elif value in CHOICES[name]:
            parts.append(value)
        else:
            return ""
    return PREFIX + "/".join(parts)


def read_look_code(text: str) -> dict:
    """The look a code holds, keyed by ``LOOK``, the colours as ``#rrggbb`` and the heading font
    in its one spelling, as ``normalise_look`` gives it. Raises ``ValueError`` for anything that
    is not a whole code of this version."""
    text = "".join(str(text).split())
    text = "".join(ch for ch in text if ch not in _INVISIBLE)
    text = text.lstrip(_QUOTES).rstrip(_QUOTES + _AFTER).lower()
    if text.startswith(PREFIX):
        parts = text[len(PREFIX):].split("/")
    elif text[:6] in OLD_PREFIXES:
        parts = [*text[6:].split("/"), *OLD_PREFIXES[text[:6]]]
    else:
        raise ValueError("not a look code of this version")
    if len(parts) != len(LOOK):
        raise ValueError("a look code has sixteen values, or fewer after look1/, look2/ and look3/")
    look = {}
    for name, part in zip(LOOK, parts):
        if name == "second_colour" and part == "-":
            look[name] = ""
        elif name in COLOURS:
            match = _COLOUR.fullmatch(part)
            if not match:
                raise ValueError(f"{name} is not a colour")
            look[name] = "#" + match.group(1)
        elif part in CHOICES[name]:
            look[name] = part
        else:
            raise ValueError(f"{name} is not a value this version offers")
    return normalise_look(look)
