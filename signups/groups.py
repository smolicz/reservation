"""A group of boxes named by its field's label (Ruling 300), for any form of the organiser
area: the session's categories, a category's colour, the styles to remove (Ruling 524)."""
from django import forms
from django.forms import BoundField


class LabelWithId(BoundField):
    """A field whose label has an id, `<id>_label`, for its group of boxes to be named by."""

    def label_tag(self, contents=None, attrs=None, label_suffix=None, tag=None):
        if self.auto_id:
            attrs = {**(attrs or {}), "id": f"{self.auto_id}_label"}
        return super().label_tag(contents, attrs, label_suffix, tag)


class NamedBoxes(forms.CheckboxSelectMultiple):
    """Tick boxes in one `role="group"`, named by the field's label (with `LabelWithId`)."""

    template_name = "signups/widgets/category_boxes.html"
