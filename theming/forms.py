from django import forms
from django.conf import settings
from django.contrib.admin.widgets import (
    AdminDateWidget, AdminEmailInputWidget, AdminTextareaWidget, AdminTextInputWidget,
)
from django.core.validators import MaxLengthValidator
from django.db import connection
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from signups.groups import LabelWithId, NamedBoxes
from signups.pictures import PictureError, ProcessedPicture, process_upload
from theming import own_font
from theming.links import MAX_LENGTH, MAX_LINKS, is_web_address
from theming.logo import MAX_LOGO_BYTES, logo_needs_plate_on_dark, logo_size, sniff_image_type
from theming.look_code import read_look_code
from theming.models import LOOK, Appearance, PlannedLook, SavedStyle, normalise_heading, style_key
from theming.plans import make_plan, plan_label

MAX_LOGO_SIDE = 4096  # pixels; a logo is drawn at 512 at most
MAX_STYLES = 6  # the limit's message says "six" (Ruling 390)
MAX_PLANS = 6  # as many as the styles; the message says "six" (Ruling 809)
MAX_MISSING_SHOWN = 10  # the letters a font lacks, named in its error, then «…» (Ruling 5026)
PLAN_FIELDS = ("plan_style", "plan_from", "plan_until")
# The editor shows these only when there is something to choose or remove (Rulings 401, 834);
# its page leaves out the ones it does not show (Ruling 972).
OPTIONAL_FIELDS = ("remove_styles", *PLAN_FIELDS, "remove_plans")


class SecondColourInput(forms.TextInput):
    """The text box and, after it, the button that empties it (Ruling 284): with the
    picker shown it is the only way to clear the field. Hidden until the editor's script
    makes it work."""

    def render(self, name, value, attrs=None, renderer=None):
        return format_html(
            '{}<button type="button" class="appearance-second-none" hidden>{}</button>',
            super().render(name, value, attrs, renderer), _("No second colour"),
        )


# Translators: the choice «Your own font» in «Font for headings» while no font file is stored. It
# is hidden, but a pasted code or a saved style can still choose it.
OWN_FONT_NONE_UPLOADED = pgettext_lazy("font for headings", "Your own font (none uploaded)")
# The look's choices drawn as cards, each with a sample (Ruling 4901), in the form's order.
CARD_FIELDS = ("background", "font", "heading_font", "heading_style", "corners", "card_style", "buttons",
               "pattern", "edge")


class ChoiceCards(forms.RadioSelect):
    """A look's choice as radio cards (Rulings 4903, 4921): one `role="radiogroup"` named by the
    admin's own label (with ChoiceCardsField) and described by the help, a card per choice with
    its sample, which choices.css draws. The radios are native: Tab reaches the chosen one and the
    arrows choose. The help's id is on the group, not on each radio. Like a select, it shows (and
    posts) its first choice when the value is none of them, as one this version does not know."""

    template_name = "theming/widgets/choice_cards.html"
    option_template_name = "theming/widgets/choice_card.html"
    use_fieldset = False  # so the bound field names the help, which goes on the group

    def get_context(self, name, value, attrs):
        attrs = dict(attrs or {})
        described = attrs.pop("aria-describedby", None)
        context = super().get_context(name, value, attrs)
        context["widget"]["describedby"] = described
        options = [option for _group, group_options, _index in context["widget"]["optgroups"]
                   for option in group_options]
        if options and not any(option["selected"] for option in options):
            options[0]["selected"] = True
            options[0]["attrs"]["checked"] = True
        return context


class HeadingFontCards(ChoiceCards):
    """«Font for headings» with «Your own font» always among its cards, hidden while no file is
    stored (Rulings 5029, 4943): look-code.js and the editor's style buttons set only a value that
    has a radio. A hidden card's radio cannot be focused and the arrows skip it. Without a file it
    says so (Ruling 5061b); not disabled, which would keep its value from being posted. Chosen
    without a file, it is saved as «Same as the text» with a message (Ruling 5028)."""

    own_stored = False

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        own_missing = value == Appearance.HeadingFont.OWN and not self.own_stored
        option = super().create_option(name, value, OWN_FONT_NONE_UPLOADED if own_missing else label,
                                       selected, index, subindex, attrs)
        option["card_hidden"] = own_missing
        return option


class ChoiceCardsField(LabelWithId):
    """A choice drawn as cards (Ruling 4921): its label has an id, which names the group, and no
    `for` (a radio group has nothing to point it at); its help keeps its id, which the admin
    prints only for a field with an id for its label."""

    @property
    def id_for_label(self):
        return self.auto_id


class PasteCodeInput(AdminTextInputWidget):
    """The paste box and, right after it, an empty live region where look-code.js says what a
    pasted code did (Ruling 866): there from the start, so screen readers follow it."""

    def render(self, name, value, attrs=None, renderer=None):
        return format_html('{}<span class="help look-code-note" role="status"></span>',
                           super().render(name, value, attrs, renderer))


class OneLineField(forms.CharField):
    """Text on one line: line breaks and runs of spaces folded into one space, before the
    length is checked, so the 160 count what is kept (Rulings 482, 491)."""

    def to_python(self, value):
        return " ".join(super().to_python(value).split())


def two_years_after(day):
    """The same day two years on; the 29th of February becomes the 28th (Ruling 970)."""
    try:
        return day.replace(year=day.year + 2)
    except ValueError:
        return day.replace(year=day.year + 2, day=28)


class GoneIsFine:
    """Tick boxes whose ticked rows may be gone by the time the page is saved: removed on
    another page, or a plan that ended while this one was open. They are gone either way, so
    they are left out rather than refused; a refusal would name a box the page may no longer
    show (Ruling 972). A key that is no number, or too long for one, is left out too."""

    def clean(self, value):
        if not isinstance(value, (list, tuple)):
            return self.queryset.none()
        keys = [key for key in map(str, value) if key.isdigit() and len(key) <= 18]
        return self.queryset.filter(pk__in=keys)


class StyleBoxes(GoneIsFine, forms.ModelMultipleChoiceField):
    pass


class PlanBoxes(GoneIsFine, forms.ModelMultipleChoiceField):
    """The plans of today and later as tick boxes, each named by its name and days, today's
    marked as running (Rulings 813, 836)."""

    def label_from_instance(self, obj):
        return plan_label(obj, timezone.localdate())


class AppearanceForm(forms.ModelForm):
    logo_upload = forms.FileField(
        label=_("Logo"),
        required=False,
        help_text=_("PNG, JPEG or WebP, at most 300 KB."),
        widget=forms.FileInput(attrs={"accept": "image/png,image/jpeg,image/webp"}),
    )
    remove_logo = forms.BooleanField(label=_("Remove logo"), required=False)
    # The club's own font for the headings (Rulings 5001, 5028): checked once, here, in Ruling 5024's
    # order; kept like the logo. The extensions only: browsers know no common type for all four.
    heading_font_upload = forms.FileField(
        # Translators: the editor's field to upload the club's own font file for the headings.
        label=_("Your own font"),
        required=False,
        # Translators: help under «Your own font» in the editor.
        help_text=_("For the headings only. WOFF2, WOFF, TTF or OTF, at most 400 KB. Upload only a font "
                    "whose licence allows its use on a website."),
        widget=forms.FileInput(attrs={"accept": ".woff2,.woff,.ttf,.otf"}),
    )
    # Translators: a tick box in the editor that removes the club's own font for the headings.
    remove_heading_font = forms.BooleanField(label=_("Remove your own font"), required=False)
    cover_upload = forms.FileField(
        label=_("Cover picture"),
        required=False,
        help_text=_(
            "JPEG, PNG or WebP, up to 20 MB. It is shown on the home page. "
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
    # Saved exactly like the focus (Ruling 1421): a select, and empty means unchanged.
    cover_style = forms.ChoiceField(
        label=_("How the picture sits"),
        choices=Appearance.CoverStyle.choices,
        required=False,
        help_text=_("On a phone, “Beside the welcome text” puts the picture above the text."),
    )
    # Saved exactly like how the picture sits (Ruling 1809): empty means unchanged.
    cover_tint = forms.ChoiceField(
        label=_("Colours of the picture"),
        choices=Appearance.CoverTint.choices,
        required=False,
        help_text=_("Drawn by the browser: the file stays as it is, and link previews show it as taken."),
    )
    remove_cover = forms.BooleanField(label=_("Remove cover picture"), required=False)
    # The welcome text's, saved like the cover's choices (Ruling 2724): empty means unchanged.
    welcome_style = forms.ChoiceField(
        label=Appearance._meta.get_field("welcome_style").verbose_name,
        choices=Appearance.WelcomeStyle.choices,
        required=False,
        help_text=Appearance._meta.get_field("welcome_style").help_text,
    )
    # The session pictures' colours, saved like the cover's tint (Ruling 4232): empty means unchanged.
    session_tint = forms.ChoiceField(
        label=Appearance._meta.get_field("session_tint").verbose_name,
        choices=Appearance.CoverTint.choices,
        required=False,
        help_text=Appearance._meta.get_field("session_tint").help_text,
    )
    # A look passed on as one line (Rulings 866, 876): a readable code is taken over in
    # __init__, so every check, changed_data and a re-shown form see it. Never stored.
    apply_code = forms.CharField(
        label=_("Paste a code"),
        required=False,
        max_length=400,  # the raw text, with room for any wrapping (Ruling 879)
        help_text=_("Paste a code to take over its look. It is kept only when you save."),
        widget=PasteCodeInput(attrs={"class": "vURLField", "autocomplete": "off", "spellcheck": "false"}),
    )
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
    remove_styles = StyleBoxes(
        label=_("Remove styles"),
        queryset=SavedStyle.objects.none(),  # the styles of the moment, set per form
        required=False,
        widget=NamedBoxes,  # one group, named by the label (Ruling 524)
    )
    # A saved style for a stretch of days (Rulings 813, 834): not part of the appearance
    # either; save_plans() keeps them, after save_styles().
    plan_style = forms.ChoiceField(
        label=_("Plan for a while"),
        required=False,
        help_text=_("The site shows this style on these days and then goes back to the look above by itself."),
    )
    # Translators: the label of the first day a saved style is planned for, under «Plan for a while».
    plan_from = forms.DateField(label=_("First day"), required=False, widget=AdminDateWidget)  # Ruling 3025
    # Translators: the label of the last day a saved style is planned for, under «Plan for a while».
    plan_until = forms.DateField(label=_("Last day"), required=False, widget=AdminDateWidget)  # as the errors say
    remove_plans = PlanBoxes(
        label=_("Remove plans"),
        queryset=PlannedLook.objects.none(),  # the plans of today and later, set per form
        required=False,
        widget=NamedBoxes,
    )

    class Meta:
        model = Appearance
        fields = [
            "accent", "second_colour", "background", "font", "heading_font", "corners", "card_style",
            "motion", "header", "pattern", "layout", "text_size", "dark_mode", "edge", "buttons", "heading_style",
            "month_overview", "celebrate", "logo_alone",
            "club_name", "welcome_text", "notice_text", "notice_until", "contact_email", "links",
        ]
        field_classes = {"notice_text": OneLineField}
        # The email box as wide as a web address box: the admin's 20em cut a club address off.
        # So is the notice's, for a line of up to 160 characters.
        widgets = {"second_colour": SecondColourInput, **dict.fromkeys(CARD_FIELDS, ChoiceCards),
                   "heading_font": HeadingFontCards,
                   "links": AdminTextareaWidget(attrs={"rows": 3}),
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
        if self.is_bound and "apply_code" in self.fields:
            self._take_over_a_pasted_look()
        self._cover_focus_before = self.instance.cover_focus
        self.fields["cover_focus"].initial = self._cover_focus_before
        self._cover_style_before = self.instance.cover_style
        self.fields["cover_style"].initial = self._cover_style_before
        self._cover_tint_before = self.instance.cover_tint
        self.fields["cover_tint"].initial = self._cover_tint_before
        self._welcome_style_before = self.instance.welcome_style
        self.fields["welcome_style"].initial = self._welcome_style_before
        self._session_tint_before = self.instance.session_tint
        self.fields["session_tint"].initial = self._session_tint_before
        for name in CARD_FIELDS:
            if name in self.fields:  # a view-only user's form has none
                self.fields[name].bound_field_class = ChoiceCardsField
        if "remove_styles" in self.fields:  # the admin leaves out what it does not show (Ruling 972)
            self.fields["remove_styles"].queryset = SavedStyle.objects.all()
            self.fields["remove_styles"].bound_field_class = LabelWithId
        self.style_refused = ""  # a name save_styles had no room for (Ruling 525)
        # The styles to plan, read once when first needed; the editor's rows use the same list,
        # so a page still reads the styles' names twice (Ruling 834).
        self._styles = None
        if "plan_style" in self.fields:
            self.fields["plan_style"].choices = self._style_choices
        if "remove_plans" in self.fields:
            self.fields["remove_plans"].queryset = PlannedLook.objects.filter(ends_on__gte=timezone.localdate())
            self.fields["remove_plans"].bound_field_class = LabelWithId
        self.plan_refused = ""  # a style save_plans could not plan after all (Ruling 834)
        # The name in use while the field is blank.
        # Whether the club has a font of its own (Rulings 5028, 5029): the stored row's, never the post's.
        self.has_own_font = bool(self.instance.heading_font_type)
        self.own_font_missing = False  # "own" chosen with no file: saved as "same", and the editor says so
        if "heading_font" in self.fields:
            self.fields["heading_font"].widget.own_stored = self.has_own_font
        if "club_name" in self.fields:  # a view-only user's form has no editable fields
            self.fields["club_name"].widget.attrs["placeholder"] = settings.CLUB_NAME
        if "second_colour" in self.fields:
            # The pages use the club colour while the second is empty, as its swatch shows (Ruling 3028).
            self.fields["second_colour"].widget.attrs["placeholder"] = _("Club colour")
        if "links" in self.fields:
            # The lines as typed, so an error names the line the organiser sees (§7.8).
            self.fields["links"].strip = False

    def _take_over_a_pasted_look(self) -> None:
        """A readable code in the paste field replaces the posted look fields, before anything
        reads them (Ruling 876): a bad posted field loses its error, an omitted second colour is
        the code's, and changed_data, the change log and a re-shown form see the pasted look.
        The request's own data is left alone; an unreadable code leaves the data as posted."""
        field = self.fields["apply_code"]
        text = field.to_python(self.data.get(self.add_prefix("apply_code")))
        if len(text) > field.max_length:
            return  # refused by the field's own length check, counted as it counts
        try:
            look = read_look_code(text)
        except ValueError:
            return  # clean_apply_code says so, if there is anything to say
        data = self.data.copy()
        for name in LOOK:
            data[self.add_prefix(name)] = look[name]
        self.data = data

    @property
    def styles(self) -> list[SavedStyle]:
        """The club's saved styles, oldest first: never cached (Ruling 405), read once per form."""
        if self._styles is None:
            self._styles = list(SavedStyle.objects.all())
        return self._styles

    def _style_choices(self) -> list[tuple[str, str]]:
        # Translators: the empty choice of «Plan for a while», before a saved style is chosen.
        return [("", _("Choose a style")), *((str(style.pk), style.name) for style in self.styles)]  # Ruling 3026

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
        # The header only, no decoding; the same reading as the stored height (Ruling 3327). One
        # it cannot read is not ours to judge: drawing falls back to the letter.
        width, height = logo_size(data) or (0, 0)
        if width > MAX_LOGO_SIDE or height > MAX_LOGO_SIDE:
            raise forms.ValidationError(
                _("This logo is too large: at most 4096 × 4096 pixels. Please save it smaller."),
                code="too_many_pixels",
            )
        return data, content_type

    def clean_heading_font_upload(self) -> tuple[bytes, str, str] | None:
        """The new heading font as (bytes, type, name), or None without an upload: the first of
        Ruling 5024's checks that fails is the field's one error, in plain words (Ruling 5037)."""
        upload = self.cleaned_data.get("heading_font_upload")
        if not upload:
            return None
        try:
            return own_font.read_upload(upload)
        except own_font.Refused as refused:
            if refused.code == "too_large":
                raise forms.ValidationError(
                    # Translators: an error under «Your own font» in the editor.
                    _("The font can be at most 400 KB. A WOFF2 file of the same font is usually much smaller."),
                    code="too_large",
                ) from None
            if refused.code == "missing_letters":
                shown = refused.missing[:MAX_MISSING_SHOWN]
                characters = " ".join(shown) + (" …" if len(refused.missing) > len(shown) else "")
                raise forms.ValidationError(
                    # Translators: an error under «Your own font» in the editor; %(characters)s are the
                    # letters and digits the font lacks, such as «Ä Ö Ü ä ö ü», at most ten and then «…».
                    _("This font is missing these characters: %(characters)s"),
                    code="missing_letters", params={"characters": characters},
                ) from None
            raise forms.ValidationError(
                # Translators: an error under «Your own font» in the editor, for a file that is no font
                # file the site takes (also a font collection or a damaged file).
                _("Please choose a font file: WOFF2, WOFF, TTF or OTF."), code="not_a_font",
            ) from None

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

    def clean_apply_code(self) -> str:
        """Always empty, so the field is never shown filled after a save: a readable code was
        taken over in __init__. Anything else in it is the one message (Ruling 861)."""
        text = self.cleaned_data.get("apply_code", "")
        if text:
            try:
                read_look_code(text)
            except ValueError:
                raise forms.ValidationError(
                    _("The site cannot read this code. Please paste the whole code."), code="unreadable"
                ) from None
        return ""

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
        self._choose_the_own_font(cleaned)
        if cleaned.get("cover_upload") and cleaned.get("remove_cover"):
            self.add_error(
                "cover_upload",
                forms.ValidationError(
                    _("Choose a new cover picture or remove it, not both."), code="both"
                ),
            )
        self._check_room_for_the_style(cleaned)
        self._check_the_plan(cleaned)
        return cleaned

    def _choose_the_own_font(self, cleaned) -> None:
        """Ruling 5028: a valid upload chooses the file, whatever else is posted, and wins over the
        remove tick. Removing the chosen file falls back to «Same as the text». «Your own font»
        posted with no file kept or coming (a pasted code, a style or a plan from elsewhere) is saved
        as «Same as the text» too, and the editor says why. Here, before the instance is built, so
        the change of look is recorded as any other."""
        if "heading_font" not in cleaned:
            return
        own = Appearance.HeadingFont.OWN
        if cleaned.get("heading_font_upload"):
            cleaned["heading_font"] = own
        elif cleaned["heading_font"] == own and cleaned.get("remove_heading_font"):
            cleaned["heading_font"] = Appearance.HeadingFont.SAME
        elif cleaned["heading_font"] == own and not self.has_own_font:
            cleaned["heading_font"] = Appearance.HeadingFont.SAME
            self.own_font_missing = True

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

    def _check_the_plan(self, cleaned) -> None:
        """A style, a first and a last day, or none of them (Ruling 813). The last day neither
        before the first nor in the past (Rulings 809, 835); a style not being removed in the
        same post (Ruling 834); no day shared with a kept plan, and at most six kept. The plans
        ticked for removal count as gone, and so do those that have ended."""
        given = [name for name in PLAN_FIELDS if cleaned.get(name) or name in self._errors]
        if not given:
            return
        if len(given) < len(PLAN_FIELDS):
            missing = next(name for name in PLAN_FIELDS if name not in given)
            self.add_error(missing, forms.ValidationError(
                _("Choose a style, a first and a last day."), code="incomplete"))
            return
        if any(name in self._errors for name in PLAN_FIELDS):
            return  # an unknown style or an unreadable day says so on its own field
        style, first, last = (cleaned[name] for name in PLAN_FIELDS)
        if last < first:
            self.add_error("plan_until", forms.ValidationError(
                _("The last day is before the first."), code="before_first"))
            return
        if last < timezone.localdate():
            self.add_error("plan_until", forms.ValidationError(_("The last day is in the past."), code="past"))
            return
        if last > two_years_after(timezone.localdate()):
            # A plan is for a while: the club's own look is the one for good (Ruling 970).
            self.add_error("plan_until", forms.ValidationError(
                _("The last day can be at most two years ahead."), code="too_far"))
            return
        if style in {str(removed.pk) for removed in cleaned.get("remove_styles") or []}:
            self.add_error("plan_style", forms.ValidationError(
                _("This style is being removed."), code="being_removed"))
            return
        _hold_the_styles()  # the same lock as the styles' count (Ruling 525)
        removed = [plan.pk for plan in cleaned.get("remove_plans") or []]
        other = _overlapping(first, last, removed)
        if other is not None:
            self.add_error("plan_from", forms.ValidationError(
                _("This overlaps “%(name)s”."), code="overlap", params={"name": other.name}))
        if not _room_for_a_plan(removed):
            self.add_error("plan_style", forms.ValidationError(
                _("Up to six plans. Remove one first."), code="too_many"))

    def save_plans(self) -> tuple[str, list[str]]:
        """Remove the ticked plans and those that have ended, then plan the chosen style for
        its days, as the style stands after save_styles(): a style replaced in this post is
        planned with its new look (Ruling 834). Call it right after save_styles(). The count
        and the days are checked again, as save_styles() does: a plan saved meanwhile wins.
        Returns the name planned ("" for none) and the names of the ticked plans removed, for
        the messages; ended plans go without a word (Ruling 813)."""
        removed = list(self.cleaned_data.get("remove_plans") or [])
        PlannedLook.objects.filter(pk__in=[plan.pk for plan in removed]).delete()
        PlannedLook.objects.filter(ends_on__lt=timezone.localdate()).delete()
        chosen, first, last = (self.cleaned_data.get(name) for name in PLAN_FIELDS)
        name = ""
        if chosen and first and last:
            style = SavedStyle.objects.filter(pk=chosen).first()
            if style is None or not _room_for_a_plan() or _overlapping(first, last) is not None:
                self.plan_refused = style.name if style else dict(self._style_choices()).get(chosen, "")
            else:
                name = make_plan(style, first, last).name
        return name, [plan.name for plan in removed]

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
        # How any cover sits, not a choice about this picture: the sample stays one (Ruling 1440a).
        appearance.cover_style = data.get("cover_style") or self._cover_style_before
        appearance.cover_tint = data.get("cover_tint") or self._cover_tint_before  # the same (Ruling 1809)
        appearance.welcome_style = data.get("welcome_style") or self._welcome_style_before  # Ruling 2724
        appearance.session_tint = data.get("session_tint") or self._session_tint_before  # Ruling 4232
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
            appearance.logo_dark_plate = logo_needs_plate_on_dark(new_logo[0])  # Ruling 3222
            appearance.logo_height = (logo_size(new_logo[0]) or (0, 0))[1]  # Ruling 3327
        elif self.cleaned_data.get("remove_logo"):
            appearance.logo, appearance.logo_type, appearance.logo_dark_plate = None, "", None
            appearance.logo_height = 0
        # A new font wins over the remove tick, as a new logo does (Ruling 5028).
        new_font = self.cleaned_data.get("heading_font_upload")
        if new_font:
            appearance.heading_font_file, appearance.heading_font_type, appearance.heading_font_name = new_font
        elif self.cleaned_data.get("remove_heading_font"):
            appearance.heading_font_file, appearance.heading_font_type, appearance.heading_font_name = None, "", ""
        self._apply_cover(appearance)
        if commit:
            appearance.save()
            self._save_m2m()
        return appearance


def _room_for(name: str, removed=()) -> bool:
    """Room for a style of this name: under six kept, or one of that name to replace."""
    kept = SavedStyle.objects.exclude(pk__in=list(removed))
    return kept.count() < MAX_STYLES or kept.filter(name_key=style_key(name)).exists()


def _kept_plans(removed=()):
    """The plans that stay: those of today and later, less the ``removed`` ones (Ruling 834)."""
    return PlannedLook.objects.filter(ends_on__gte=timezone.localdate()).exclude(pk__in=list(removed))


def _overlapping(first, last, removed=()) -> PlannedLook | None:
    """The first kept plan sharing a day with ``first`` to ``last``, if any (Ruling 809)."""
    return _kept_plans(removed).filter(starts_on__lte=last, ends_on__gte=first).first()


def _room_for_a_plan(removed=()) -> bool:
    return _kept_plans(removed).count() < MAX_PLANS


def _hold_the_styles() -> None:
    """Two organisers saving at once count the styles one after the other (Ruling 525): the
    appearance row's lock, held until the admin's transaction ends. SQLite ignores it (its
    write transactions already take the whole database); outside a transaction there is
    nothing to hold, so nothing is asked for."""
    if not connection.get_autocommit():
        list(Appearance.objects.select_for_update().filter(pk=1).values_list("pk", flat=True))
