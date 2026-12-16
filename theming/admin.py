from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils import timezone, translation
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_safe

from signups.forms import SignupForm
from signups.links import SignupUrls
from signups.messages import CONFIRM, render_html_email
from signups.models import Session, Signup
from theming.forms import AppearanceForm
from theming.models import Appearance
from theming.palette import normalize_hex
from theming.presets import PRESETS
from theming.theme import theme_from

LOOK = ("accent", "background", "font", "corners")
_CHOICES = {
    "background": Appearance.Background.values,
    "font": Appearance.Font.values,
    "corners": Appearance.Corners.values,
}


def _look_of(appearance: Appearance) -> dict:
    return {name: getattr(appearance, name) for name in LOOK}


def preview_appearance(params) -> Appearance:
    """An unsaved copy of the saved appearance with the valid ``params`` applied."""
    saved = Appearance.load()
    preview = Appearance(
        **_look_of(saved),
        club_name=saved.club_name,
        welcome_text=saved.welcome_text,
        logo_type=saved.logo_type,  # enough for the logo's URL; no bytes needed
        updated_at=saved.updated_at,
    )
    try:
        preview.accent = normalize_hex(params.get("accent", ""))
    except ValueError:
        pass  # keep the saved colour
    for name, allowed in _CHOICES.items():
        if params.get(name) in allowed:
            setattr(preview, name, params[name])
    return preview


def _sample_session() -> Session:
    starts_at = (timezone.localtime() + timedelta(days=3)).replace(
        hour=14, minute=0, second=0, microsecond=0
    )
    return Session(
        title="Spielnachmittag",
        place="Gemeinschaftsraum",
        starts_at=starts_at,
        ends_at=starts_at.replace(hour=16),
        fee_text="CHF 5",
        max_people=20,
        public_id="preview",
    )


def preview_context(theme, mode: str) -> dict:
    """What ``signups/session_detail.html`` needs, for a sample session."""
    return {
        "session": _sample_session(),
        "state": "open",
        "places_left": 7,
        "places_taken": 13,
        "capacity_percent": 65,
        "form": SignupForm(),
        "send_error": None,
        "theme": theme,
        "theme_css": theme.css_for_mode(mode),
        "preview_mode": mode,
    }


@require_safe
@xframe_options_sameorigin
def preview_view(request):
    theme = theme_from(preview_appearance(request.GET))
    mode = "dark" if request.GET.get("mode") == "dark" else "light"
    return render(request, "signups/session_detail.html", preview_context(theme, mode))


@require_safe
@xframe_options_sameorigin
def email_preview_view(request):
    """The confirmation email for a sample sign-up, with links that go nowhere."""
    theme = theme_from(preview_appearance(request.GET))
    context = {
        "session": _sample_session(),
        "signup": Signup(name="Anna", adults=2, children=1),
        "urls": SignupUrls("#", "#", "#"),
        "club_name": theme.club_name,
    }
    with translation.override(settings.LANGUAGE_CODE):
        _subject, html = render_html_email(CONFIRM, context, theme, theme.logo_url)
    return HttpResponse(html.strip())


@admin.register(Appearance)
class AppearanceAdmin(admin.ModelAdmin):
    form = AppearanceForm
    readonly_fields = ["current_logo"]
    save_on_top = True

    def get_fields(self, request, obj=None):
        logo = ["logo_upload"]
        if obj is not None and obj.logo_type:
            logo = ["current_logo", "logo_upload", "remove_logo"]
        return [*LOOK, *logo, "club_name", "welcome_text"]

    @admin.display(description=_("Current logo"))
    def current_logo(self, obj):
        return format_html(
            '<img src="{}" alt="{}" height="48">', theme_from(obj).logo_url, _("Current logo")
        )

    def get_urls(self):
        return [
            path(
                "preview/",
                self.admin_site.admin_view(self.preview),
                name="theming_appearance_preview",
            ),
            path(
                "preview/email/",
                self.admin_site.admin_view(self.email_preview),
                name="theming_appearance_email_preview",
            ),
        ] + super().get_urls()

    def _require_view_or_change(self, request):
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied

    def preview(self, request):
        self._require_view_or_change(request)
        return preview_view(request)

    def email_preview(self, request):
        self._require_view_or_change(request)
        return email_preview_view(request)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        self._require_view_or_change(request)
        appearance = Appearance.load()
        return redirect("admin:theming_appearance_change", appearance.pk)

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        preview_url = reverse("admin:theming_appearance_preview")
        look = _look_of(obj)  # never None: there is no add page
        context["presets"] = PRESETS
        email_url = reverse("admin:theming_appearance_email_preview")
        context["previews"] = [
            {
                "mode": mode,
                "label": label,
                "title": title,
                "base_url": base_url,
                "url": f"{base_url}?{urlencode({**look, **extra})}",
                "css_class": css_class,
                "sandbox": sandbox,
            }
            for mode, label, title, base_url, extra, css_class, sandbox in (
                ("light", _("Light mode"), _("Preview, light mode"), preview_url,
                 {"mode": "light"}, "", None),
                ("dark", _("Dark mode"), _("Preview, dark mode"), preview_url,
                 {"mode": "dark"}, "", None),
                ("light", _("Email"), _("Preview, confirmation email"), email_url,
                 {}, "appearance-preview-email", "allow-same-origin"),
            )
        ]
        context["logo_url"] = theme_from(obj).logo_url
        return super().render_change_form(request, context, add, change, form_url, obj)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        look_changed = {"accent", "background"} & set(form.changed_data)
        if look_changed and theme_from(obj).light.adjusted:
            messages.info(
                request,
                _("Your colour was made a little darker for links, so that text stays readable."),
            )
