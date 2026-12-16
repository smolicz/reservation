from django.contrib import admin, messages
from django.contrib.admin.widgets import AdminSplitDateTime
from django.forms.models import BaseInlineFormSet
from django.utils import timezone
from django.utils.text import capfirst, format_lazy
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from signups import services
from signups.links import session_url
from signups.models import Session, Signup
from signups.sharing import share_text, whatsapp_url


def _prepare_for_save(signup: Signup, is_new: bool) -> None:
    """Keep the timestamps in step with a status an organiser set by hand."""
    now = timezone.now()
    if is_new:
        signup.manual = True
    if signup.status == Signup.Status.CONFIRMED and signup.confirmed_at is None:
        signup.confirmed_at = now
    if signup.status == Signup.Status.CANCELLED and signup.cancelled_at is None:
        signup.cancelled_at = now
    if signup.status != Signup.Status.CANCELLED:
        signup.cancelled_at = None


def _warn_failed(request, failed: int) -> None:
    if failed:
        messages.warning(
            request,
            ngettext(
                "%(count)d email could not be sent. Please tell that person yourself.",
                "%(count)d emails could not be sent. Please tell those people yourself.",
                failed,
            )
            % {"count": failed},
        )


class ConfirmedByDefaultMixin:
    """Sign-ups an organiser types in are confirmed unless they say otherwise."""

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "status":
            kwargs.setdefault("initial", Signup.Status.CONFIRMED)
        return super().formfield_for_choice_field(db_field, request, **kwargs)


class NamedFieldsMixin:
    """Names the boxes Django shows without a <label>, so screen readers can say them.

    The date/time widget writes "Date:" and "Time:" as plain text, and a tabular
    inline has only column headings; each box gets its field's label instead.
    """

    name_every_field = False

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field is None:
            return None
        label = capfirst(db_field.verbose_name)
        if isinstance(field.widget, AdminSplitDateTime):
            date, time = field.widget.widgets
            date.attrs["aria-label"] = format_lazy(_("{field}, date"), field=label)
            time.attrs["aria-label"] = format_lazy(_("{field}, time"), field=label)
        elif self.name_every_field:
            field.widget.attrs.setdefault("aria-label", label)
        return field


class SignupFormSet(BaseInlineFormSet):
    def add_fields(self, form, index):
        super().add_fields(form, index)
        if "DELETE" in form.fields:  # the "Delete?" column: a heading, no label
            form.fields["DELETE"].widget.attrs["aria-label"] = _("Delete")


class SignupInline(NamedFieldsMixin, ConfirmedByDefaultMixin, admin.TabularInline):
    name_every_field = True  # a table row: column headings only, no labels
    model = Signup
    formset = SignupFormSet
    fields = ["name", "email", "adults", "children", "status", "late_cancel", "no_show"]
    extra = 0


@admin.register(Session)
class SessionAdmin(NamedFieldsMixin, admin.ModelAdmin):
    list_display = ["title", "starts_at", "place", "headcount_display", "max_people", "is_live"]
    search_fields = ["title", "place"]
    date_hierarchy = "starts_at"
    fields = [
        "title", "description", "place", "starts_at", "ends_at", "fee_text",
        "max_people", "cutoff_hours", "headcount_display", "cancelled_at",
    ]
    readonly_fields = ["headcount_display", "cancelled_at"]
    inlines = [SignupInline]
    actions = ["cancel_sessions"]

    @admin.display(description=_("headcount"))
    def headcount_display(self, obj):
        if obj is None or obj.pk is None:
            return "–"
        adults, children = obj.headcount()
        return _("%(adults)d adults + %(children)d children = %(total)d") % {
            "adults": adults, "children": children, "total": adults + children,
        }

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        if obj is not None and obj.pk is not None:
            # After a failed save, obj holds the typed values; share only what members will see.
            saved = Session.objects.get(pk=obj.pk) if request.method == "POST" else obj
            context["share_cancelled"] = saved.is_cancelled
            if not saved.is_cancelled:
                text = share_text(saved)
                context["share_link"] = session_url(saved)
                context["share_text"] = text
                context["share_whatsapp"] = whatsapp_url(text)
        return super().render_change_form(request, context, add, change, form_url, obj)

    @admin.display(description=_("taking place"), boolean=True)
    def is_live(self, obj):
        return not obj.is_cancelled

    def get_urls(self):
        from django.urls import path

        from signups.attendance import attendance_view
        from signups.penalties import penalties_view
        from signups.poster import poster_view, qr_view

        return [
            path("penalties/", self.admin_site.admin_view(penalties_view), name="signups_penalties"),
            path(
                "<int:pk>/attendance/",
                self.admin_site.admin_view(attendance_view),
                name="signups_session_attendance",
            ),
            path(
                "<int:pk>/poster/",
                self.admin_site.admin_view(poster_view),
                name="signups_session_poster",
            ),
            path("<int:pk>/qr.png", self.admin_site.admin_view(qr_view), name="signups_session_qr"),
        ] + super().get_urls()

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)  # sessions with sign-ups are cancelled, not deleted
        return actions

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.signups.exists():
            return False
        return super().has_delete_permission(request, obj)

    def save_formset(self, request, form, formset, change):
        for signup in formset.save(commit=False):
            _prepare_for_save(signup, is_new=signup.pk is None)
            signup.save()
        for removed in formset.deleted_objects:
            removed.delete()
        formset.save_m2m()

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        changed = {"starts_at", "place"} & set(form.changed_data)
        if change and changed and not form.instance.is_cancelled:
            _warn_failed(request, services.session_changed(form.instance))

    @admin.action(description=_("Cancel selected sessions"))
    def cancel_sessions(self, request, queryset):
        failed = sum(services.cancel_session(session) for session in queryset)
        _warn_failed(request, failed)
        messages.success(request, _("The selected sessions were cancelled."))


@admin.register(Signup)
class SignupAdmin(ConfirmedByDefaultMixin, admin.ModelAdmin):
    list_display = [
        "name", "email", "session", "adults", "children", "status",
        "late_cancel", "no_show", "manual",
    ]
    list_filter = ["status", "late_cancel", "no_show", "manual", "session"]
    search_fields = ["name", "email"]
    fields = ["session", "name", "email", "adults", "children", "status", "late_cancel", "no_show"]
    actions = ["mark_no_show", "clear_no_show"]

    def save_model(self, request, obj, form, change):
        _prepare_for_save(obj, is_new=not change)
        super().save_model(request, obj, form, change)

    @admin.action(description=_("Mark as no-show"))
    def mark_no_show(self, request, queryset):
        queryset.update(no_show=True)

    @admin.action(description=_("Clear no-show"))
    def clear_no_show(self, request, queryset):
        queryset.update(no_show=False)
