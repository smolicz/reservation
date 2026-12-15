from django import forms
from django.utils.translation import gettext_lazy as _

from theming.logo import MAX_LOGO_BYTES, sniff_image_type
from theming.models import Appearance


class AppearanceForm(forms.ModelForm):
    logo_upload = forms.FileField(
        label=_("Logo"),
        required=False,
        help_text=_("PNG, JPEG or WebP, at most 300 KB."),
        widget=forms.FileInput(attrs={"accept": "image/png,image/jpeg,image/webp"}),
    )
    remove_logo = forms.BooleanField(label=_("Remove logo"), required=False)

    class Meta:
        model = Appearance
        fields = ["accent", "background", "font", "corners", "club_name", "welcome_text"]
        help_texts = {
            "accent": _(
                "Pages in dark mode use a lighter shade of this colour where needed, "
                "so that text stays readable."
            ),
        }

    def clean_logo_upload(self) -> tuple[bytes, str] | None:
        """Return the new logo as (bytes, MIME type), checked by its first bytes."""
        upload = self.cleaned_data.get("logo_upload")
        if not upload:
            return None
        too_large = forms.ValidationError(
            _("The logo can be at most 300 KB."), code="too_large"
        )
        if upload.size > MAX_LOGO_BYTES:
            raise too_large
        data = upload.read(MAX_LOGO_BYTES + 1)
        if len(data) > MAX_LOGO_BYTES:
            raise too_large
        content_type = sniff_image_type(data)
        if content_type is None:
            raise forms.ValidationError(
                _("Please choose a PNG, JPEG or WebP picture."), code="wrong_type"
            )
        return data, content_type

    def save(self, commit=True):
        appearance = super().save(commit=False)
        new_logo = self.cleaned_data.get("logo_upload")
        if new_logo:
            appearance.logo, appearance.logo_type = new_logo
        elif self.cleaned_data.get("remove_logo"):
            appearance.logo, appearance.logo_type = None, ""
        if commit:
            appearance.save()
            self._save_m2m()
        return appearance
