"""A salon's own texts in other languages (tagline, description, service names and so on).

Each model that has such texts keeps them in ``texts``: {"fr": {"name": "…"}, …}. The main field holds the
salon's own text and is shown in every language that has none of its own.
"""
from django import forms
from django.conf import settings
from django.db import models
from django.utils import translation
from django.utils.translation import gettext_lazy as _


def texts_field():
    return models.JSONField(_("in other languages"), default=dict, blank=True, editable=False)


def localized(obj, field: str, base=None, lang: str | None = None) -> str:
    """The text in the visitor's language, or the salon's own text."""
    lang = (lang or translation.get_language() or "")[:2]
    texts = getattr(obj, "texts", None)
    value = (texts.get(lang) or {}).get(field) if isinstance(texts, dict) and isinstance(texts.get(lang), dict) else None
    if isinstance(value, str) and value.strip():
        return value
    return getattr(obj, field) if base is None else base


def text_field_names(fields) -> list[str]:
    return [f"text_{code}_{name}" for code, _label in settings.LANGUAGES for name in fields]


def texts_form(model, fields, base=forms.ModelForm):
    """A model form with a field per language for each of ``fields``, kept in the model's ``texts``."""
    attrs = {}
    for code, language in settings.LANGUAGES:
        for name in fields:
            field = model._meta.get_field(name)
            long = isinstance(field, models.TextField)
            attrs[f"text_{code}_{name}"] = forms.CharField(
                label=f"{field.verbose_name} ({language})", required=False,
                max_length=field.max_length or 5000,
                widget=forms.Textarea(attrs={"rows": 3}) if long else forms.TextInput(),
                help_text=_("Leave empty to show the main text in this language."),
            )

    def __init__(self, *args, **kwargs):
        base.__init__(self, *args, **kwargs)
        texts = self.instance.texts if isinstance(self.instance.texts, dict) else {}
        for code, _language in settings.LANGUAGES:
            for name in fields:
                own = texts.get(code) if isinstance(texts.get(code), dict) else {}
                self.initial.setdefault(f"text_{code}_{name}", own.get(name, ""))

    def clean(self):
        cleaned = base.clean(self)
        texts = {}
        for code, _language in settings.LANGUAGES:
            for name in fields:
                value = (cleaned.get(f"text_{code}_{name}") or "").strip()
                if value:
                    texts.setdefault(code, {})[name] = value
        self.instance.texts = texts
        return cleaned

    attrs.update({"__init__": __init__, "clean": clean})
    return type(f"{model.__name__}TextsForm", (base,), attrs)
