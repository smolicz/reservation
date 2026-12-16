from theming.models import EarlierLook, normalise_heading
from theming.palette import normalize_hex

LOOK = ("accent", "second_colour", "background", "font", "heading_font", "corners", "header",
        "pattern", "layout", "text_size", "dark_mode")
KEEP = 6


def _clean(look: dict) -> dict:
    """The look's fields, the colours normalised (a blank second colour stays blank) and the
    heading font in its one spelling."""
    values = {name: look[name] for name in LOOK}
    try:
        values["accent"] = normalize_hex(values["accent"])
    except ValueError:
        pass
    second = (values["second_colour"] or "").strip()
    try:
        values["second_colour"] = normalize_hex(second) if second else ""
    except ValueError:
        pass
    values["heading_font"] = normalise_heading(values["font"], values["heading_font"])
    return values


def record_earlier_look(old: dict, new: dict, now) -> None:
    """Keep ``old`` (the look being replaced by ``new``) as an earlier look.

    An entry equal to ``old`` is replaced, so it moves to the top; entries equal to
    ``new`` are dropped, since that look is current; only the six newest stay."""
    old, new = _clean(old), _clean(new)
    EarlierLook.objects.filter(**old).delete()
    EarlierLook.objects.filter(**new).delete()
    EarlierLook.objects.create(**old, used_until=now)
    stale = list(EarlierLook.objects.values_list("pk", flat=True)[KEEP:])
    EarlierLook.objects.filter(pk__in=stale).delete()
