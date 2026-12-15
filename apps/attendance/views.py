import calendar
from datetime import date

from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views import View

from apps.accounts.roles import Role, VIEW_WITH_TEACHER
from apps.audit.services import log_action
from apps.core.mixins import RoleRequiredMixin
from apps.core.permissions import current_year, sections_for
from apps.enrollment.models import Enrollment

from .models import Attendance, AttStatus


def _can_write(user, section):
    if user.role == Role.SUPERADMIN:
        return True
    if user.role in (Role.TEACHER, Role.STAFF):
        return user.role == Role.STAFF or sections_for(user).filter(pk=section.pk).exists()
    return False


class DailyAttendance(RoleRequiredMixin, View):
    """Registro rápido: por defecto todos 'Asistió'; se marca solo las excepciones."""
    roles = VIEW_WITH_TEACHER

    def _ctx(self, request):
        sections = sections_for(request.user)
        sid = request.GET.get("section") or request.POST.get("section")
        d = parse_date(request.GET.get("date") or request.POST.get("date") or "") or timezone.localdate()
        ctx = {"sections": sections, "date": d, "sel_section": sid or "", "statuses": AttStatus.choices,
               "today": timezone.localdate()}
        section = sections.filter(pk=sid).first() if sid else None
        if section:
            enrs = list(Enrollment.objects.filter(section=section, status="ACTIVA").select_related("student")
                        .order_by("student__paternal_surname", "student__first_name"))
            existing = {a.enrollment_id: a for a in Attendance.objects.filter(enrollment__in=enrs, date=d)}
            rows = [{"enrollment": e, "att": existing.get(e.pk)} for e in enrs]
            ctx.update(section=section, rows=rows, registered=len(existing),
                       can_write=_can_write(request.user, section) and d <= timezone.localdate())
        return ctx

    def get(self, request):
        return render(request, "attendance/daily.html", self._ctx(request))

    def post(self, request):
        ctx = self._ctx(request)
        if "rows" not in ctx or not ctx["can_write"]:
            messages.error(request, "No puede registrar asistencia para esta sección o fecha.")
            return redirect(request.path)
        valid = {k for k, _ in AttStatus.choices}
        with transaction.atomic():
            for row in ctx["rows"]:
                e = row["enrollment"]
                st = request.POST.get(f"st_{e.pk}", "P")
                if st not in valid:
                    continue
                Attendance.objects.update_or_create(
                    enrollment=e, date=ctx["date"],
                    defaults={"status": st, "observation": request.POST.get(f"ob_{e.pk}", "")[:200],
                              "recorded_by": request.user})
        log_action(request.user, "ATTENDANCE", None, f"{ctx['section'].label} · {ctx['date']}: {len(ctx['rows'])} registros")
        messages.success(request, "Asistencia guardada.")
        return redirect(f"{request.path}?section={ctx['section'].pk}&date={ctx['date']}")


class MonthlyAttendance(RoleRequiredMixin, View):
    roles = VIEW_WITH_TEACHER

    def get(self, request):
        sections = sections_for(request.user)
        today = timezone.localdate()
        try:
            year = int(request.GET.get("year", today.year))
            month = int(request.GET.get("month", today.month))
            date(year, month, 1)
        except ValueError:
            year, month = today.year, today.month
        sid = request.GET.get("section")
        ctx = {"sections": sections, "sel_section": sid or "", "year": year, "month": month,
               "months": list(enumerate(["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
                                         "Setiembre", "Octubre", "Noviembre", "Diciembre"], 1))}
        section = sections.filter(pk=sid).first() if sid else None
        if section:
            ndays = calendar.monthrange(year, month)[1]
            enrs = list(Enrollment.objects.filter(section=section, status="ACTIVA").select_related("student")
                        .order_by("student__paternal_surname", "student__first_name"))
            att = Attendance.objects.filter(enrollment__in=enrs, date__year=year, date__month=month)
            m = {(a.enrollment_id, a.date.day): a.status for a in att}
            rows = []
            for e in enrs:
                cells = [m.get((e.pk, d), "") for d in range(1, ndays + 1)]
                rows.append({"student": e.student, "cells": cells,
                             "P": cells.count("P"), "T": cells.count("T"), "F": cells.count("F"), "J": cells.count("J")})
            ctx.update(section=section, days=list(range(1, ndays + 1)), rows=rows)
        return render(request, "attendance/monthly.html", ctx)
