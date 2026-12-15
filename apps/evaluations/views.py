from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render
from django.views import View

from apps.academics.models import Area, Period
from apps.accounts.roles import ACADEMIC_WRITE, Role, VIEW_WITH_TEACHER
from apps.audit.services import log_action
from apps.core.mixins import RoleRequiredMixin
from apps.core.permissions import current_year, sections_for
from apps.enrollment.models import Enrollment
from apps.teachers.models import TeachingAssignment

from .models import AreaConclusion, Evaluation, Level


def can_edit_section_area(user, section, area):
    if user.role == Role.SUPERADMIN:
        return True
    if user.role != Role.TEACHER:
        return False
    qs = TeachingAssignment.objects.filter(teacher__user=user, section=section, is_active=True)
    return qs.filter(area__isnull=True).exists() or qs.filter(area=area).exists()


class EvaluationGrid(RoleRequiredMixin, View):
    roles = VIEW_WITH_TEACHER

    def _ctx(self, request):
        year = current_year()
        sections = sections_for(request.user, year)
        periods = Period.objects.filter(academic_year=year) if year else Period.objects.none()
        areas = Area.objects.prefetch_related("competencies")
        sid, pid, aid = (request.GET.get(k) or request.POST.get(k) for k in ("section", "period", "area"))
        ctx = {"sections": sections, "periods": periods, "areas": areas, "year": year,
               "sel": {"section": sid or "", "period": pid or "", "area": aid or ""}, "levels": Level.choices}
        if sid and pid and aid:
            section = sections.filter(pk=sid).first()
            period = periods.filter(pk=pid).first()
            area = areas.filter(pk=aid).first()
            if section and period and area:
                enrs = list(Enrollment.objects.filter(section=section, status="ACTIVA")
                            .select_related("student").order_by("student__paternal_surname", "student__first_name"))
                comps = list(area.competencies.all())
                ev = {(e.enrollment_id, e.competency_id): e.level for e in
                      Evaluation.objects.filter(enrollment__in=enrs, period=period, competency__in=comps)}
                cc = {c.enrollment_id: c.text for c in
                      AreaConclusion.objects.filter(enrollment__in=enrs, period=period, area=area)}
                rows = [{"enrollment": e, "cells": [(c, ev.get((e.pk, c.pk), "")) for c in comps],
                         "conclusion": cc.get(e.pk, "")} for e in enrs]
                ctx.update(section=section, period=period, area=area, rows=rows, comps=comps,
                           can_edit=can_edit_section_area(request.user, section, area))
        return ctx

    def get(self, request):
        return render(request, "evaluations/grid.html", self._ctx(request))

    def post(self, request):
        ctx = self._ctx(request)
        if "rows" not in ctx or not ctx["can_edit"]:
            messages.error(request, "No tiene permiso para registrar evaluaciones en esta sección/área.")
            return redirect(request.path)
        valid = {k for k, _ in Level.choices}
        n = 0
        with transaction.atomic():
            for row in ctx["rows"]:
                e = row["enrollment"]
                for comp, _old in row["cells"]:
                    val = request.POST.get(f"lv_{e.pk}_{comp.pk}", "")
                    if val in valid:
                        Evaluation.objects.update_or_create(
                            enrollment=e, competency=comp, period=ctx["period"],
                            defaults={"level": val, "recorded_by": request.user})
                        n += 1
                    elif val == "":
                        Evaluation.objects.filter(enrollment=e, competency=comp, period=ctx["period"]).delete()
                txt = request.POST.get(f"cc_{e.pk}", "").strip()
                if txt:
                    AreaConclusion.objects.update_or_create(
                        enrollment=e, area=ctx["area"], period=ctx["period"], defaults={"text": txt})
                else:
                    AreaConclusion.objects.filter(enrollment=e, area=ctx["area"], period=ctx["period"]).delete()
        log_action(request.user, "EVALUATE", None,
                   f"{ctx['section'].label} · {ctx['area']} · {ctx['period'].name}: {n} calificaciones")
        messages.success(request, f"Evaluaciones guardadas ({n} calificaciones registradas).")
        q = f"?section={ctx['section'].pk}&period={ctx['period'].pk}&area={ctx['area'].pk}"
        return redirect(request.path + q)
