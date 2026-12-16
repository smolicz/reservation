import io

from django import forms
from django.conf import settings
from django.contrib.admin.widgets import AdminEmailInputWidget, AdminTextareaWidget, AdminTextInputWidget
from django.core.validators import MaxLengthValidator
from django.db import connection
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from PIL import Image

from signups.groups import LabelWithId, NamedBoxes
from signups.pictures import PictureError, ProcessedPicture, process_upload
from theming.links import MAX_LENGTH, MAX_LINKS, is_web_address
from theming.logo import MAX_LOGO_BYTES, sniff_image_type
from theming.models import LOOK, Appearance, SavedStyle, normalise_heading, style_key

MAX_LOGO_SIDE = 4096  # pixels; a logo is drawn at 512 at most
MAX_STYLES = 6  # the limit's message says "six" (Ruling 390)
HEADER_ERRORS = (OSError, ValueError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning)


class SecondColourInput(forms.TextInput):
    """The text box and, after it, the button that empties it (Ruling 284): with the
    picker shown it is the only way to clear the field. Hidden until the editor's script
    makes it work."""

    def render(self, name, value, attrs=None, renderer=None):
        return format_html(
            '{}<button type="button" class="appearance-second-none" hidden>{}</button>',
            super().render(name, value, attrs, renderer), _("No second colour"),
        )


class OneLineField(forms.CharField):
    """Text on one line: line breaks and runs of spaces folded into one space, before the
    length is checked, so the 160 count what is kept (Rulings 482, 491)."""

    def to_python(self, value):
        return " ".join(super().to_python(value).split())


class AppearanceForm(forms.ModelForm):
    logo_upload = forms.FileField(
        label=_("Logo"),
        required=False,
        help_text=_("PNG, JPEG or WebP, at most 300 KB."),
        widget=forms.FileInput(attrs={"accept": "image/png,image/jpeg,image/webp"}),
    )
    remove_logo = forms.BooleanField(label=_("Remove logo"), required=False)
    cover_upload = forms.FileField(
        label=_("Cover picture"),
        required=False,
        help_text=_(
            "JPEG, PNG or WebP, up to 20 MB. It is shown across the top of the home page. "
            "It is made smaller and its location data is removed. Everyone with the link "
            "sees it: choose a picture without recognisable children, or ask their parents first."
        ),
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
    )
    cover_focus = forms.ChoiceField(
        label=_("Focus"),
        choices=Appearance.CoverFocus.choices,
        required=False,  # empty means unchanged
        help_text=_("Which part stays visible when the picture is cropped."),
    )
    remove_cover = forms.BooleanField(label=_("Remove cover picture"), required=False)
    # Not part of the appearance: save_styles() keeps them apart (Rulings 389-391, 398, 399).
    save_style_as = forms.CharField(
        label=_("Save this look as a style"),
        required=False,
        help_text=_(
            "Give it a name, such as “Summer” or “Christmas market”. It is saved with the look "
            "when you save this page and appears under “Your styles” at the top. Saving a name "
            "you already used replaces that style. Up to six."
        ),
    )
    remove_styles = forms.ModelMultipleChoiceField(
        label=_("Remove styles"),
        queryset=SavedStyle.objects.none(),  # the styles of the moment, set per form
        required=False,
        widget=NamedBoxes,  # one group, named by the label (Ruling 524)
    )

    class Meta:
        model = Appearance
        fields = [
            "accent", "second_colour", "background", "font", "heading_font", "corners", "card_style",
            "motion", "header", "pattern", "layout", "text_size", "dark_mode", "logo_alone", "club_name",
            "welcome_text", "notice_text", "notice_until", "contact_email", "links",
        ]
        field_classes = {"notice_text": OneLineField}
        # The email box as wide as a web address box: the admin's 20em cut a club address off.
        # So is the notice's, for a line of up to 160 characters.
        widgets = {"second_colour": SecondColourInput, "links": AdminTextareaWidget(attrs={"rows": 3}),
                   "contact_email": AdminEmailInputWidget(attrs={"class": "vURLField"}),
                   "notice_text": AdminTextInputWidget(attrs={"class": "vURLField"})}
        help_texts = {
            "font": _(
                "Standard uses each device's own letters. The others come with the site, "
                "so every family sees the same letters."
            ),
            "accent": _(
                "Pages in dark mode use a lighter shade of this colour where needed, "
                "so that text stays readable."
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._cover_focus_before = self.instance.cover_focus
        self.fields["cover_focus"].initial = self._cover_focus_before
        self.fields["remove_styles"].queryset = SavedStyle.objects.all()
        self.fields["remove_styles"].bound_field_class = LabelWithId
        self.style_refused = ""  # a name save_styles had no room for (Ruling 525)
        # The name in use while the field is blank.
        if "club_name" in self.fields:  # a view-only user's form has no editable fields
            self.fields["club_name"].widget.attrs["placeholder"] = settings.CLUB_NAME
        if "links" in self.fields:
            # The lines as typed, so an error names the line the organiser sees (§7.8).
            self.fields["links"].strip = False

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
        try:
            with Image.open(io.BytesIO(data)) as header:  # the header only: no decoding
                width, height = header.size
        except HEADER_ERRORS:
            width = height = 0  # not ours to judge; drawing falls back to the letter
        if width > MAX_LOGO_SIDE or height > MAX_LOGO_SIDE:
            raise forms.ValidationError(
                _("This logo is too large: at most 4096 × 4096 pixels. Please save it smaller."),
                code="too_many_pixels",
            )
        return data, content_type

    def clean_links(self) -> str:
        """At most three http or https addresses, one per line, blank lines dropped and each
        line stripped (Rulings 361, 376). An error names the line, counted as typed."""
        kept, errors = [], []
        for number, line in enumerate(self.cleaned_data.get("links", "").splitlines(), start=1):
            line = line.strip()
            if not line:
                continue
            kept.append(line)
            if len(line) > MAX_LENGTH:
                errors.append(forms.ValidationError(
                    _("Line %(number)s is too long: at most 200 characters."),
                    code="too_long", params={"number": number},
                ))
            elif not is_web_address(line):
                errors.append(forms.ValidationError(
                    _("Line %(number)s is not a web address."),
                    code="not_a_web_address", params={"number": number},
                ))
        if len(kept) > MAX_LINKS:
            errors.insert(0, forms.ValidationError(
                _("At most three links, one per line."), code="too_many"
            ))
        if errors:
            raise forms.ValidationError(errors)
        return "\n".join(kept)

    def clean_save_style_as(self) -> str:
        """The name with its inner runs of spaces collapsed, then checked for length (Ruling
        398); "" (also for a name made only of spaces) means no style."""
        name = " ".join(self.cleaned_data.get("save_style_as", "").split())
        if name:
            MaxLengthValidator(SavedStyle._meta.get_field("name").max_length)(name)
        return name

    def clean_cover_upload(self) -> ProcessedPicture | None:
        upload = self.cleaned_data.get("cover_upload")
        if not upload:
            return None
        # The admin view has usually processed it already, before its transaction.
        result = getattr(upload, "processed", None) or process_upload(upload)
        if isinstance(result, PictureError):
            raise forms.ValidationError(str(result), code=result.code)
        return result

    def clean(self):
        cleaned = super().clean()
        # One spelling of each look (§8.8): the text font as heading font is "same".
        if cleaned.get("font") and cleaned.get("heading_font"):
            cleaned["heading_font"] = normalise_heading(cleaned["font"], cleaned["heading_font"])
        if cleaned.get("cover_upload") and cleaned.get("remove_cover"):
            self.add_error(
                "cover_upload",
                forms.ValidationError(
                    _("Choose a new cover picture or remove it, not both."), code="both"
                ),
            )
        self._check_room_for_the_style(cleaned)
        return cleaned

    def _check_room_for_the_style(self, cleaned) -> None:
        """At most six styles (Rulings 390, 403): the ticked ones count as gone, so a name
        that is ticked and typed again counts as new; replacing a kept one is always allowed."""
        name = cleaned.get("save_style_as")
        if not name:
            return
        _hold_the_styles()
        removed = [style.pk for style in cleaned.get("remove_styles") or []]
        if not _room_for(name, removed):
            self.add_error("save_style_as", forms.ValidationError(
                _("You already have six styles. Remove one to save another."), code="too_many"
            ))

    def save_styles(self, appearance: Appearance) -> tuple[str, list[str]]:
        """Remove the ticked styles, then keep ``appearance``'s look under the typed name,
        replacing a style of that name in its place (Rulings 389, 391, 403). Call it once the
        appearance is saved, so the look is the one stored. Returns the name saved ("" for
        none) and the names removed, for the messages (Ruling 406)."""
        removed = list(self.cleaned_data.get("remove_styles") or [])
        SavedStyle.objects.filter(pk__in=[style.pk for style in removed]).delete()
        name = self.cleaned_data.get("save_style_as", "")
        if name and not _room_for(name):
            # Another save took the last place since the check (Ruling 525): keep six.
            self.style_refused, name = name, ""
        if name:
            SavedStyle.objects.update_or_create(
                name_key=style_key(name),
                defaults={"name": name, **{field: getattr(appearance, field) for field in LOOK}},
            )
        return name, [style.name for style in removed]

    def _apply_cover(self, appearance: Appearance) -> None:
        data = self.cleaned_data
        # The admin's model form has already copied the typed focus onto the instance.
        focus = data.get("cover_focus") or self._cover_focus_before
        appearance.cover_focus = focus
        if data.get("cover_upload"):
            appearance.set_cover(data["cover_upload"])  # also clears the sample flag
        elif data.get("remove_cover"):
            appearance.set_cover(None)
        elif focus != self._cover_focus_before:
            appearance.cover_is_sample = False

    def save(self, commit=True):
        appearance = super().save(commit=False)
        new_logo = self.cleaned_data.get("logo_upload")
        if new_logo:
            appearance.logo, appearance.logo_type = new_logo
        elif self.cleaned_data.get("remove_logo"):
            appearance.logo, appearance.logo_type = None, ""
        self._apply_cover(appearance)
        if commit:
            appearance.save()
            self._save_m2m()
        return appearance


def _room_for(name: str, removed=()) -> bool:
    """Room for a style of this name: under six kept, or one of that name to replace."""
    kept = SavedStyle.objects.exclude(pk__in=list(removed))
    return kept.count() < MAX_STYLES or kept.filter(name_key=style_key(name)).exists()


def _hold_the_styles() -> None:
    """Two organisers saving at once count the styles one after the other (Ruling 525): the
    appearance row's lock, held until the admin's transaction ends. SQLite ignores it (its
    write transactions already take the whole database); outside a transaction there is
    nothing to hold, so nothing is asked for."""
    if not connection.get_autocommit():
        list(Appearance.objects.select_for_update().filter(pk=1).values_list("pk", flat=True))
