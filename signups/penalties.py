"""Organiser view: who cancelled late or did not turn up."""
import csv

from django.contrib import admin
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext as _

from signups import services

_FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def _safe_cell(value: str) -> str:
    """Stop a spreadsheet from running a typed-in name as a formula."""
    return "'" + value if value.startswith(_FORMULA_STARTS) else value


def penalties_view(request):
    if request.tenant is None:
        raise Http404
    rows = services.penalty_rows(request.tenant)
    if request.GET.get("format") == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="penalties.csv"'
        response.write("\ufeff")  # lets Excel recognise UTF-8
        writer = csv.writer(response, delimiter=";")  # what Excel expects in Switzerland
        writer.writerow(["name", "email", "session", "date", "kind"])
        for row in rows:
            writer.writerow([
                _safe_cell(row.name),
                _safe_cell(row.email),
                _safe_cell(row.session_title),
                timezone.localtime(row.session_starts_at).strftime("%Y-%m-%d %H:%M"),
                row.kind,
            ])
        return response
    context = {
        **admin.site.each_context(request),
        "title": _("Late cancellations and no-shows"),
        "rows": rows,
    }
    return render(request, "admin/signups/penalties.html", context)
